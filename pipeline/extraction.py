"""Stage 1: extract per-lecture markdown from source slides/PDF/markdown notes.

Sources may be `.pptx`, `.pdf`, `.md`/`.markdown`. Markdown sources are sent
as plain text; binary sources (pptx, pdf) are sent as base64 documents to
Claude's multimodal API.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import frontmatter

from pipeline.claude_client import ClaudeClient
from pipeline.course import CourseConfig, ModuleConfig
from pipeline.manifest import Manifest
from pipeline.markers import replace_auto_zone

PROMPT_PATH = Path(__file__).parent / "prompts" / "extraction.md"

_TEXT_EXTS = {".md", ".markdown", ".txt"}


def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()[:16]


def load_concept_index(course: CourseConfig) -> str:
    index_path = course.vault_concepts / "_index.md"
    if not index_path.exists():
        return "(no concepts yet — propose new canonical names)"
    return index_path.read_text()


def vault_filename(module: str, code: str, source_filename: str) -> str:
    base = source_filename.removeprefix("DONE_")
    base = base.rsplit(".", 1)[0]
    base = base.replace(" ", "_")
    return f"{module}_{code}_{base}.md"


def extract_lecture(
    course: CourseConfig,
    module: str,
    source_path: Path,
    client: ClaudeClient,
    manifest: Manifest,
) -> Path | None:
    """Extract one lecture into the course's vault. Returns vault path on
    success, None if the source is unchanged and was skipped."""
    file_hash = hash_file(source_path)
    if manifest.should_skip_extraction(module, source_path.name, file_hash):
        print(f"  skip (unchanged): {source_path.name}")
        return None

    code = manifest.register(module, source_path.name, file_hash)
    out_name = vault_filename(module, code, source_path.name)
    out_path = course.vault_lectures / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)

    system_prompt = PROMPT_PATH.read_text()
    user_msg = (
        f"<concept_index>\n{load_concept_index(course)}\n</concept_index>\n\n"
        f"Lecture code: {code}\n"
        f"Module: {module}\n"
        f"Source filename: {source_path.name}\n\n"
        "Produce the structured markdown for this lecture."
    )

    print(f"  extracting: {source_path.name} -> {out_name}")

    if source_path.suffix.lower() in _TEXT_EXTS:
        # Markdown / plain-text source: inline the body, no document upload.
        text_body = source_path.read_text()
        user_msg = (
            f"{user_msg}\n\n"
            f"<source_text>\n{text_body}\n</source_text>"
        )
        body = client.complete(
            system=system_prompt,
            user_message=user_msg,
            max_tokens=8192,
        )
    else:
        body = client.complete(
            system=system_prompt,
            user_message=user_msg,
            document_path=source_path,
            max_tokens=8192,
        )

    fm = {
        "module": module,
        "lecture_code": code,
        "source_file": source_path.name,
        "content_hash": file_hash,
    }
    existing_text = out_path.read_text() if out_path.exists() else ""
    existing_post = frontmatter.loads(existing_text) if existing_text else None
    existing_body = existing_post.content if existing_post else ""

    new_body = replace_auto_zone(existing_body, body)
    post = frontmatter.Post(new_body, **fm)
    out_path.write_text(frontmatter.dumps(post))
    return out_path


def refresh_concept_index_from_vault(course: CourseConfig) -> None:
    """Walk vault/lectures, aggregate all [[concept]] links, write a flat _index.md.

    Imported lazily to avoid circular import; pure Python — no LLM call.
    """
    from pipeline.concepts import aggregate_appearances, write_concept_index
    aggs = aggregate_appearances(course.vault_lectures, course.module_codes)
    write_concept_index(course, aggs)


def extract_all(
    course: CourseConfig,
    module: str,
    client: ClaudeClient,
    manifest: Manifest,
) -> list[Path]:
    """Run Stage 1 sequentially for one module. After each lecture, refresh
    the concept index so the next lecture's extraction prompt sees the
    growing controlled vocabulary.
    """
    cfg: ModuleConfig = course.module(module)
    if not cfg.sources_dir.exists():
        print(f"  WARN: sources_dir does not exist: {cfg.sources_dir}")
        return []
    sources = sorted(
        (p for p in cfg.sources_dir.iterdir() if p.is_file() and not p.name.startswith(".")),
        key=lambda p: p.name.removeprefix("DONE_").lower(),
    )
    written: list[Path] = []
    for src in sources:
        try:
            result = extract_lecture(course, module, src, client, manifest)
            if result:
                written.append(result)
                refresh_concept_index_from_vault(course)
        except Exception as e:
            print(f"  FAILED {src.name}: {e}")
    return written
