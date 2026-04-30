import base64
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from anthropic import Anthropic, APIStatusError, RateLimitError


@dataclass
class CachedBlock:
    label: str           # used for debugging only
    content: str


class ClaudeClient:
    def __init__(self, client: Any | None = None, model: str = "claude-opus-4-7", max_retries: int = 4):
        self.client = client or Anthropic()
        self.model = model
        self.max_retries = max_retries

    def complete(
        self,
        system: str,
        user_message: str,
        cached_blocks: list[CachedBlock] | None = None,
        document_path: str | Path | None = None,
        max_tokens: int = 8192,
    ) -> str:
        cached_blocks = cached_blocks or []

        # System prompt is built as multi-block list with cache_control on the cached parts.
        system_blocks: list[dict] = [{"type": "text", "text": system}]
        for cb in cached_blocks:
            system_blocks.append({
                "type": "text",
                "text": cb.content,
                "cache_control": {"type": "ephemeral"},
            })

        user_content: list[dict] = []
        if document_path is not None:
            path = Path(document_path)
            data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
            media_type = self._guess_media_type(path)
            user_content.append({
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": media_type,
                    "data": data,
                },
            })
        user_content.append({"type": "text", "text": user_message})

        for attempt in range(self.max_retries):
            try:
                resp = self.client.messages.create(
                    model=self.model,
                    max_tokens=max_tokens,
                    system=system_blocks,
                    messages=[{"role": "user", "content": user_content}],
                )
                return resp.content[0].text
            except RateLimitError:
                wait = 2 ** attempt
                time.sleep(wait)
            except APIStatusError as e:
                if 500 <= e.status_code < 600 and attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise
        raise RuntimeError("Claude client exceeded max retries")

    @staticmethod
    def _guess_media_type(path: Path) -> str:
        ext = path.suffix.lower()
        return {
            ".pdf": "application/pdf",
            ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            ".ppt": "application/vnd.ms-powerpoint",
            ".html": "text/html",
        }.get(ext, "application/octet-stream")
