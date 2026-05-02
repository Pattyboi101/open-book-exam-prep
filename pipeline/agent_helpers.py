"""CLI helpers for the agent-driven binder pipeline.

The build-binder skill drives the binder build through an agent's own
LLM session — no separate ANTHROPIC_API_KEY required. The agent does
the LLM work (extraction, concept synthesis, .docx-content generation,
verification); these helpers do the deterministic file-handling
parts the agent shouldn't generate textually.

Subcommands:
    list-sources         Print source paths for a module, one per line
    assign-code          Get or assign a stable L## code for a source
    write-vault          Wrap an agent-generated body in frontmatter and
                         write to <course>/vault/lectures/
    concept-aggregate    Walk vault, dump concept-appearance JSON
    write-concept-page   Wrap agent-generated synthesis in frontmatter
                         and write to <course>/vault/concepts/
    build-corpus         Concat module lectures + concept pages
    render-docx          Read JSON document spec from stdin, render .docx
    validate             Run Stage 5 cross-reference validator
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import frontmatter

from pipeline.concepts import aggregate_appearances, slug_for_concept
from pipeline.course import CourseConfig, load_course
from pipeline.docx_gen import render_doc_to_docx
from pipeline.manifest import Manifest
from pipeline.markers import replace_auto_zone
from pipeline.schemas import LectureDocument
from pipeline.validator import run_stage5


def _course(args) -> CourseConfig:
    return load_course(args.course)


def _hash_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()[:16]


# ---------- list-sources ----------

def cmd_list_sources(args) -> int:
    course = _course(args)
    cfg = course.module(args.module)
    if not cfg.sources_dir.exists():
        print(f"WARN: sources_dir does not exist: {cfg.sources_dir}", file=sys.stderr)
        return 1
    for p in sorted(cfg.sources_dir.iterdir()):
        if p.is_file() and not p.name.startswith("."):
            print(p)
    return 0


# ---------- assign-code ----------

def cmd_assign_code(args) -> int:
    """Look up or assign the L## code for a source filename. Idempotent.

    Outputs JSON: {code, hash, vault_path, skip_reason}.
    skip_reason is non-empty if the source is unchanged since last extraction.
    """
    course = _course(args)
    course.ensure_dirs()
    manifest = Manifest(course.manifest_path)

    source = Path(args.source)
    if not source.is_absolute():
        source = (course.root / source).resolve()
    if not source.exists():
        print(json.dumps({"error": f"source not found: {source}"}))
        return 1

    file_hash = _hash_file(source)
    skip = manifest.should_skip_extraction(args.module, source.name, file_hash)
    code = manifest.code_for(args.module, source.name) or manifest.register(
        args.module, source.name, file_hash
    )

    base = source.name.removeprefix("DONE_").rsplit(".", 1)[0].replace(" ", "_")
    vault_path = course.vault_lectures / f"{args.module}_{code}_{base}.md"

    print(json.dumps({
        "code": code,
        "hash": file_hash,
        "vault_path": str(vault_path),
        "skip_reason": "unchanged since last extraction" if skip else "",
    }))
    return 0


# ---------- write-vault ----------

def cmd_write_vault(args) -> int:
    """Wrap an agent-supplied body in frontmatter and write to vault/lectures/.

    Body comes from stdin (or --body). Preserves any AUTO/personal zones in
    an existing vault file.
    """
    course = _course(args)
    course.ensure_dirs()
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = (course.root / out_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    body = sys.stdin.read() if args.body == "-" else args.body
    if not body:
        print("ERROR: empty body", file=sys.stderr)
        return 1

    fm = {
        "module": args.module,
        "lecture_code": args.code,
        "source_file": args.source,
        "content_hash": args.hash,
    }
    existing_text = out_path.read_text() if out_path.exists() else ""
    existing_post = frontmatter.loads(existing_text) if existing_text else None
    existing_body = existing_post.content if existing_post else ""
    new_body = replace_auto_zone(existing_body, body)
    post = frontmatter.Post(new_body, **fm)
    out_path.write_text(frontmatter.dumps(post))
    print(f"wrote {out_path}")
    return 0


# ---------- concept-aggregate ----------

def cmd_concept_aggregate(args) -> int:
    """Walk the vault, output concept-appearance JSON.

    Output shape: {concept_name: [{module, code, lecture_filename, section, excerpt, display}, ...]}.
    The agent reads this to synthesise concept pages.
    """
    course = _course(args)
    if not course.vault_lectures.exists():
        print(json.dumps({}))
        return 0
    aggs = aggregate_appearances(course.vault_lectures, course.module_codes)
    out = {name: appearances for name, appearances in sorted(aggs.items())}
    print(json.dumps(out, indent=2))
    return 0


# ---------- write-concept-page ----------

def cmd_write_concept_page(args) -> int:
    course = _course(args)
    course.vault_concepts.mkdir(parents=True, exist_ok=True)

    body = sys.stdin.read() if args.body == "-" else args.body
    if not body:
        print("ERROR: empty body", file=sys.stderr)
        return 1

    slug = slug_for_concept(args.concept)
    out_path = course.vault_concepts / f"{slug}.md"
    modules = sorted(set(json.loads(args.modules))) if args.modules else []
    aliases = sorted(set(json.loads(args.aliases))) if args.aliases else [args.concept]

    fm = {
        "concept": args.concept,
        "modules": modules,
        "aliases": aliases,
    }
    existing_text = out_path.read_text() if out_path.exists() else ""
    existing_post = frontmatter.loads(existing_text) if existing_text else None
    existing_body = existing_post.content if existing_post else ""
    new_body = replace_auto_zone(existing_body, body)
    post = frontmatter.Post(new_body, **fm)
    out_path.write_text(frontmatter.dumps(post))
    print(f"wrote {out_path}")
    return 0


# ---------- write-concept-index ----------

def cmd_write_concept_index(args) -> int:
    """Regenerate the flat concept _index.md from the current vault state.

    Pure-python; agent calls this after writing/editing concept pages.
    """
    from pipeline.concepts import aggregate_appearances, write_concept_index
    course = _course(args)
    aggs = aggregate_appearances(course.vault_lectures, course.module_codes)
    write_concept_index(course, aggs)
    print(f"wrote {course.vault_concepts / '_index.md'}")
    return 0


# ---------- build-corpus ----------

def cmd_build_corpus(args) -> int:
    """Print the module corpus (all module lectures + module-tagged concepts) to stdout.

    The agent reads this once per module and uses it as cached context for
    docx generation. (When the agent generates the binder via its own
    session, there is no LLM-side cache_control — but the agent can keep
    the corpus in conversation context without re-reading.)
    """
    from pipeline.docx_gen import build_module_corpus
    course = _course(args)
    print(build_module_corpus(course, args.module))
    return 0


# ---------- render-docx ----------

def cmd_render_docx(args) -> int:
    """Read a JSON LectureDocument from stdin (or --file), render .docx."""
    course = _course(args)
    cfg = course.module(args.module)

    raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text()
    if raw.strip().startswith("```"):
        raw = raw.strip()
        raw = raw.split("\n", 1)[1] if "\n" in raw else raw
        if raw.rstrip().endswith("```"):
            raw = raw.rstrip()[:-3]
    data = json.loads(raw)
    doc = LectureDocument.model_validate(data)

    out_dir = course.module_binder_dir(args.module)
    out_dir.mkdir(parents=True, exist_ok=True)
    title_safe = doc.title.replace(" ", "_").replace("/", "-")
    out_path = out_dir / f"{doc.lecture_code}_{title_safe}.docx"
    render_doc_to_docx(
        doc,
        header_colour=cfg.header_colour,
        subheader_colour=cfg.subheader_colour,
        out_path=out_path,
    )
    print(f"wrote {out_path}")
    return 0


# ---------- validate ----------

def cmd_validate(args) -> int:
    """Run Stage 5 cross-reference validator."""
    course = _course(args)
    unresolved = run_stage5(course, modules=args.module.split(",") if args.module else None)
    return 1 if unresolved > 0 else 0


# ---------- entrypoint ----------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("list-sources", help="Print source paths for a module")
    p.add_argument("--course", required=True)
    p.add_argument("--module", required=True)
    p.set_defaults(func=cmd_list_sources)

    p = sub.add_parser("assign-code", help="Get/assign L## code for a source")
    p.add_argument("--course", required=True)
    p.add_argument("--module", required=True)
    p.add_argument("--source", required=True, help="Source filename (relative to module sources dir) or absolute path")
    p.set_defaults(func=cmd_assign_code)

    p = sub.add_parser("write-vault", help="Write a vault .md with frontmatter")
    p.add_argument("--course", required=True)
    p.add_argument("--module", required=True)
    p.add_argument("--code", required=True, help="Lecture code, e.g. L01")
    p.add_argument("--source", required=True, help="Original source filename")
    p.add_argument("--hash", required=True, help="Source content hash (16 hex)")
    p.add_argument("--out", required=True, help="Output path (relative to course root)")
    p.add_argument("--body", default="-", help="Body content; '-' means stdin")
    p.set_defaults(func=cmd_write_vault)

    p = sub.add_parser("concept-aggregate", help="Output concept-appearance JSON")
    p.add_argument("--course", required=True)
    p.set_defaults(func=cmd_concept_aggregate)

    p = sub.add_parser("write-concept-page", help="Write a concept page with frontmatter")
    p.add_argument("--course", required=True)
    p.add_argument("--concept", required=True)
    p.add_argument("--modules", default="", help="JSON array of module codes")
    p.add_argument("--aliases", default="", help="JSON array of alias strings")
    p.add_argument("--body", default="-", help="Body content; '-' means stdin")
    p.set_defaults(func=cmd_write_concept_page)

    p = sub.add_parser("write-concept-index", help="Regenerate concepts/_index.md")
    p.add_argument("--course", required=True)
    p.set_defaults(func=cmd_write_concept_index)

    p = sub.add_parser("build-corpus", help="Print concatenated module corpus to stdout")
    p.add_argument("--course", required=True)
    p.add_argument("--module", required=True)
    p.set_defaults(func=cmd_build_corpus)

    p = sub.add_parser("render-docx", help="Render a JSON LectureDocument to .docx")
    p.add_argument("--course", required=True)
    p.add_argument("--module", required=True)
    p.add_argument("--file", default="-", help="JSON file path; '-' means stdin")
    p.set_defaults(func=cmd_render_docx)

    p = sub.add_parser("validate", help="Run Stage 5 cross-reference validator")
    p.add_argument("--course", required=True)
    p.add_argument("--module", default=None, help="Comma-separated module codes (default: all)")
    p.set_defaults(func=cmd_validate)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
