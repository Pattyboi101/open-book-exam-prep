import hashlib
from pathlib import Path

import frontmatter

from pipeline.claude_client import ClaudeClient
from pipeline.config import MODULES, VAULT_LECTURES, VAULT_CONCEPTS
from pipeline.manifest import Manifest
from pipeline.markers import replace_auto_zone

PROMPT_PATH = Path(__file__).parent / "prompts" / "extraction.md"

def hash_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()[:16]

def load_concept_index() -> str:
    index_path = VAULT_CONCEPTS / "_index.md"
    if not index_path.exists():
        return "(no concepts yet — propose new canonical names)"
    return index_path.read_text()

def vault_filename(module: str, code: str, source_filename: str) -> str:
    base = source_filename.removeprefix("DONE_")
    base = base.rsplit(".", 1)[0]
    base = base.replace(" ", "_")
    return f"{module}_{code}_{base}.md"

def extract_lecture(
    module: str,
    source_path: Path,
    client: ClaudeClient,
    manifest: Manifest,
) -> Path | None:
    """Run Stage 1 on a single lecture. Returns vault .md path on success, None on skip."""
    file_hash = hash_file(source_path)
    if manifest.should_skip_extraction(module, source_path.name, file_hash):
        print(f"  skip (unchanged): {source_path.name}")
        return None

    code = manifest.register(module, source_path.name, file_hash)
    out_name = vault_filename(module, code, source_path.name)
    out_path = VAULT_LECTURES / out_name
    out_path.parent.mkdir(parents=True, exist_ok=True)

    system_prompt = PROMPT_PATH.read_text()
    user_msg = (
        f"<concept_index>\n{load_concept_index()}\n</concept_index>\n\n"
        f"Lecture code: {code}\n"
        f"Module: {module}\n"
        f"Source filename: {source_path.name}\n\n"
        "Produce the structured markdown for this lecture."
    )

    print(f"  extracting: {source_path.name} -> {out_name}")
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

def refresh_concept_index_from_vault():
    """Walk vault/lectures, aggregate all [[concept]] links, write a flat _index.md.

    Imported lazily to avoid a circular import (concepts.py imports from extraction).
    Pure Python — no LLM call. Cheap enough to run after every single extraction.
    """
    from pipeline.concepts import aggregate_appearances, write_concept_index
    aggs = aggregate_appearances(VAULT_LECTURES)
    write_concept_index(aggs)

def extract_all(module: str, client: ClaudeClient, manifest: Manifest) -> list[Path]:
    """Run Stage 1 sequentially. After each lecture, refresh the concept index so
    the next lecture's extraction prompt sees the growing controlled vocabulary.
    This is the bootstrap fix that prevents first-run vocabulary fragmentation.
    """
    cfg = MODULES[module]
    sources = sorted(
        (p for p in cfg.lectures_dir.iterdir() if p.is_file() and not p.name.startswith(".")),
        key=lambda p: p.name.removeprefix("DONE_").lower(),
    )
    written = []
    for src in sources:
        try:
            result = extract_lecture(module, src, client, manifest)
            if result:
                written.append(result)
                refresh_concept_index_from_vault()
        except Exception as e:
            print(f"  FAILED {src.name}: {e}")
    return written
