"""Stage 4: source-traceability verification.

For each extracted lecture, ask Claude to audit the markdown against the
attached source file (PPT/PDF/MD) and flag unsupported claims by severity.
"""
from __future__ import annotations

from pathlib import Path

from pipeline.claude_client import ClaudeClient
from pipeline.course import CourseConfig
from pipeline.manifest import Manifest

PROMPT_PATH = Path(__file__).parent / "prompts" / "verification.md"

_TEXT_EXTS = {".md", ".markdown", ".txt"}


def verify_lecture(
    course: CourseConfig,
    lecture_path: Path,
    source_path: Path,
    client: ClaudeClient,
) -> Path:
    course.verification_dir.mkdir(parents=True, exist_ok=True)
    out_path = course.verification_dir / f"{lecture_path.stem}.md"

    system_prompt = PROMPT_PATH.read_text()

    if source_path.suffix.lower() in _TEXT_EXTS:
        user_msg = (
            f"<lecture_markdown>\n{lecture_path.read_text()}\n</lecture_markdown>\n\n"
            f"<source_text>\n{source_path.read_text()}\n</source_text>\n\n"
            "Audit the lecture markdown against the source text. Flag unsupported claims."
        )
        body = client.complete(
            system=system_prompt,
            user_message=user_msg,
            max_tokens=4000,
        )
    else:
        user_msg = (
            f"<lecture_markdown>\n{lecture_path.read_text()}\n</lecture_markdown>\n\n"
            "Audit this markdown against the attached source slides/PDF. Flag unsupported claims."
        )
        body = client.complete(
            system=system_prompt,
            user_message=user_msg,
            document_path=source_path,
            max_tokens=4000,
        )
    out_path.write_text(body)
    return out_path


def run_stage4(
    course: CourseConfig,
    client: ClaudeClient,
    manifest: Manifest,
    modules: list[str] | None = None,
) -> int:
    targets = modules or course.module_codes
    high_flags = 0
    for module in targets:
        cfg = course.module(module)
        for _, entry in manifest.all_lectures(module):
            source = cfg.sources_dir / entry.source_filename
            if not source.exists():
                continue
            matches = list(course.vault_lectures.glob(f"{module}_{entry.code}_*.md"))
            if not matches:
                continue
            lec_path = matches[0]
            try:
                report = verify_lecture(course, lec_path, source, client)
                content = report.read_text()
                high_flags += content.count("**[HIGH]**")
                print(f"  verified: {lec_path.name} -> {report.name}")
            except Exception as e:
                print(f"  FAILED verification {lec_path.name}: {e}")
    print(f"  total HIGH-severity flags: {high_flags}")
    return high_flags
