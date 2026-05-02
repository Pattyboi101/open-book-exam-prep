"""Stage 3: render extracted-vault markdown to per-lecture .docx files.

For each module, build a module-scoped corpus (all lectures + filtered
concept pages), then call Claude to produce a JSON document for each
lecture, then render JSON → .docx via DocxWriter.
"""
from __future__ import annotations

import json
from pathlib import Path

import frontmatter
from pydantic import ValidationError

from pipeline.claude_client import ClaudeClient, CachedBlock
from pipeline.course import CourseConfig, ModuleConfig
from pipeline.docx_writer import DocxWriter
from pipeline.schemas import LectureDocument

PROMPT_PATH = Path(__file__).parent / "prompts" / "docx_generation.md"


def build_module_corpus(course: CourseConfig, module: str) -> str:
    """Concat all module-scoped lecture .md files + concept pages with module appearance."""
    parts = ["# MODULE CORPUS\n"]

    parts.append("## Lectures\n")
    for path in sorted(course.vault_lectures.glob(f"{module}_L*.md")):
        parts.append(f"\n### File: {path.name}\n")
        parts.append(path.read_text())
        parts.append("\n")

    parts.append("\n## Concepts (filtered to this module)\n")
    for path in sorted(course.vault_concepts.glob("*.md")):
        if path.name == "_index.md":
            continue
        post = frontmatter.loads(path.read_text())
        modules = post.get("modules", [])
        if module not in modules:
            continue
        parts.append(f"\n### File: {path.name}\n")
        parts.append(post.content)
        parts.append("\n")

    return "".join(parts)


def render_doc_to_docx(doc: LectureDocument, header_colour: str, subheader_colour: str, out_path: Path) -> None:
    w = DocxWriter(header_colour=header_colour, subheader_colour=subheader_colour)
    for b in doc.blocks:
        if b.type == "heading":
            w.add_heading(b.text, level=b.level)
        elif b.type == "paragraph":
            w.add_paragraph(b.text, bold=b.bold, italic=b.italic, colour=b.colour)
        elif b.type == "table":
            w.add_table(headers=b.headers, rows=b.rows)
        elif b.type == "decision_tree":
            w.add_table(
                headers=["Condition", "Outcome", "Explanation"],
                rows=b.rows,
            )
        elif b.type == "spacer":
            w.add_spacer()
    w.save(out_path)


def _strip_fences(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw.lstrip("`")
        if raw.rstrip().endswith("```"):
            raw = raw.rstrip()[:-3]
    return raw.strip()


def _parse_and_validate(raw: str) -> LectureDocument:
    cleaned = _strip_fences(raw)
    data = json.loads(cleaned)
    return LectureDocument.model_validate(data)


def generate_docx_for_lecture(
    course: CourseConfig,
    module: str,
    lecture_path: Path,
    corpus_block: str,
    base_prompt: str,
    client: ClaudeClient,
) -> Path:
    cfg: ModuleConfig = course.module(module)
    post = frontmatter.loads(lecture_path.read_text())
    code = post.get("lecture_code", "L??")

    system_prompt = PROMPT_PATH.read_text()
    user_msg = (
        f"Generate the .docx JSON for this lecture:\n\n"
        f"<this_lecture>\n{lecture_path.read_text()}\n</this_lecture>\n\n"
        f"Module: {module}. Header colour: {cfg.header_colour}. Subheader: {cfg.subheader_colour}."
    )

    cached = [
        CachedBlock(label="lecture_processing_rules", content=base_prompt),
        CachedBlock(label="module_corpus", content=corpus_block),
    ]

    raw = client.complete(
        system=system_prompt,
        user_message=user_msg,
        cached_blocks=cached,
        max_tokens=12000,
    )
    try:
        doc = _parse_and_validate(raw)
    except (json.JSONDecodeError, ValidationError) as e:
        print(f"  parse failed ({type(e).__name__}); retrying with feedback")
        retry_msg = (
            f"{user_msg}\n\n"
            f"Your previous output failed validation:\n{e}\n\n"
            "Output ONLY a valid JSON object matching the schema. No prose, no code fences."
        )
        raw = client.complete(
            system=system_prompt,
            user_message=retry_msg,
            cached_blocks=cached,
            max_tokens=12000,
        )
        doc = _parse_and_validate(raw)

    title_safe = doc.title.replace(" ", "_").replace("/", "-")
    out_name = f"{code}_{title_safe}.docx"
    out_path = course.module_binder_dir(module) / out_name
    render_doc_to_docx(
        doc,
        header_colour=cfg.header_colour,
        subheader_colour=cfg.subheader_colour,
        out_path=out_path,
    )
    return out_path


def run_stage3(course: CourseConfig, client: ClaudeClient, modules: list[str] | None = None) -> None:
    base_prompt = course.template_path("lecture_format.md").read_text()
    targets = modules or course.module_codes
    for module in targets:
        course.module_binder_dir(module).mkdir(parents=True, exist_ok=True)
        corpus = build_module_corpus(course, module)
        for lec_path in sorted(course.vault_lectures.glob(f"{module}_L*.md")):
            try:
                print(f"  generating .docx: {lec_path.name}")
                generate_docx_for_lecture(course, module, lec_path, corpus, base_prompt, client)
            except Exception as e:
                print(f"  FAILED {lec_path.name}: {e}")
