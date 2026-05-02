"""Stage 2: concept aggregation + canonicalisation.

Walks the course vault, captures excerpts around each [[concept]] link,
asks Claude to merge near-duplicate names, writes concept pages with
synthesis grounded in excerpts.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import frontmatter

from pipeline.claude_client import ClaudeClient
from pipeline.course import CourseConfig
from pipeline.markers import replace_auto_zone

PROMPT_PATH = Path(__file__).parent / "prompts" / "concept_aggregation.md"

_WIKI = re.compile(r"\[\[([^\[\]]+?)\]\]")


def _is_lecture_link(target: str, module_codes: list[str]) -> bool:
    """A link like ``ESGC_L01_x`` (module-prefixed) is a lecture link, not a concept."""
    for code in module_codes:
        if re.match(rf"^{re.escape(code)}_L\d", target):
            return True
    return False


def extract_wikilinks(text: str, module_codes: list[str] | None = None) -> set[str]:
    module_codes = module_codes or []
    out: set[str] = set()
    for raw in _WIKI.findall(text):
        target = raw.split("|", 1)[0].strip()
        if _is_lecture_link(target, module_codes):
            continue
        if "/" in target:
            continue
        out.add(target.lower())
    return out


def slug_for_concept(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


def _section_letter_for_link(text: str, link: str) -> str | None:
    """Find which §X section the link sits in (heuristic: nearest preceding section heading)."""
    pos = text.lower().find(f"[[{link.lower()}]]")
    if pos < 0:
        return None
    head = text[:pos]
    matches = list(re.finditer(r"^###\s+([A-Z])[.\):\s—-]", head, flags=re.MULTILINE))
    return matches[-1].group(1) if matches else None


def _excerpt_around_link(text: str, link: str, window: int = 200) -> str:
    """Up to ~window chars of text around the first occurrence of the link.

    Excerpts ground concept-page synthesis in real lecture content.
    """
    needle = f"[[{link}]]"
    pos = text.lower().find(needle.lower())
    if pos < 0:
        return ""
    half = window // 2
    start = max(0, pos - half)
    end = min(len(text), pos + len(needle) + half)
    return text[start:end].replace("\n", " ").strip()


def aggregate_appearances(
    lectures_dir: Path,
    module_codes: list[str] | None = None,
) -> dict[str, list[dict]]:
    """Walk vault/lectures and group every concept link by canonical (lowercased) name.

    Returns: ``{ concept_name: [ {module, code, lecture_filename, section, excerpt, display}, ... ] }``.

    ``display`` preserves the original case/spacing of the wiki-link as written
    (used to populate ``aliases:`` for Obsidian wiki-link resolution).
    """
    module_codes = module_codes or []
    out: dict[str, list[dict]] = defaultdict(list)
    for lec_path in sorted(lectures_dir.glob("*.md")):
        post = frontmatter.loads(lec_path.read_text())
        module = post.get("module", "?")
        code = post.get("lecture_code", "?")
        body = post.content
        for raw_link in _WIKI.findall(body):
            target = raw_link.split("|", 1)[0].strip()
            if _is_lecture_link(target, module_codes) or "/" in target:
                continue
            canon = target.lower()
            section = _section_letter_for_link(body, target) or "?"
            excerpt = _excerpt_around_link(body, target)
            out[canon].append({
                "module": module,
                "code": code,
                "lecture_filename": lec_path.stem,
                "section": section,
                "excerpt": excerpt,
                "display": target,
            })
    return dict(out)


def find_merge_candidates(aggs: dict[str, list[dict]], threshold: float = 0.85) -> list[tuple[str, str]]:
    """Pure-Python pre-filter for concept names likely to be the same."""
    import difflib
    names = sorted(aggs.keys())
    candidates: list[tuple[str, str]] = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ratio = difflib.SequenceMatcher(None, a, b).ratio()
            if ratio >= threshold or a + "s" == b or b + "s" == a:
                candidates.append((a, b))
    return candidates


def merge_near_duplicates(aggs: dict[str, list[dict]], client: ClaudeClient) -> dict[str, list[dict]]:
    """Ask Claude to confirm/reject each merge candidate; apply confirmed merges."""
    candidates = find_merge_candidates(aggs)
    if not candidates:
        return aggs
    candidate_block = "\n".join(f"- {a} | {b}" for a, b in candidates)
    system = (
        "You decide whether two concept names refer to the same concept (yes) or distinct concepts (no). "
        "Be conservative: only merge true variants (case, plural, hyphenation, abbreviations of the same idea). "
        "Output ONLY a JSON array of {\"a\": str, \"b\": str, \"merge\": bool} objects, one per candidate."
    )
    user = f"Candidates:\n{candidate_block}"
    raw = client.complete(system=system, user_message=user, max_tokens=2000)
    raw = raw.strip().strip("`")
    if raw.lower().startswith("json"):
        raw = raw[4:].lstrip()
    try:
        decisions = json.loads(raw)
    except json.JSONDecodeError:
        print("  WARN: merge decision JSON parse failed; skipping merge pass")
        return aggs

    merged = dict(aggs)
    for d in decisions:
        if not d.get("merge"):
            continue
        a, b = d["a"], d["b"]
        if a not in merged or b not in merged:
            continue
        canon, drop = (a, b) if len(a) <= len(b) else (b, a)
        merged[canon] = merged[canon] + merged[drop]
        del merged[drop]
    return merged


def write_concept_index(course: CourseConfig, aggs: dict[str, list[dict]]) -> None:
    course.vault_concepts.mkdir(parents=True, exist_ok=True)
    lines = ["# Concept index\n"]
    for name in sorted(aggs.keys()):
        modules = sorted({a["module"] for a in aggs[name]})
        lines.append(f"- [[{slug_for_concept(name)}]] — {name} ({', '.join(modules)})")
    (course.vault_concepts / "_index.md").write_text("\n".join(lines) + "\n")


def write_concept_pages(course: CourseConfig, aggs: dict[str, list[dict]], client: ClaudeClient) -> None:
    course.vault_concepts.mkdir(parents=True, exist_ok=True)
    system_prompt = PROMPT_PATH.read_text()
    for concept, appearances in sorted(aggs.items()):
        slug = slug_for_concept(concept)
        out_path = course.vault_concepts / f"{slug}.md"

        appearances_block_lines = []
        for a in appearances:
            appearances_block_lines.append(
                f"- module={a['module']}, code={a['code']}, file=[[{a['lecture_filename']}]], section=§{a['section']}\n"
                f"  excerpt: {a['excerpt']}"
            )
        user_msg = (
            f"Canonical concept: {concept}\n\n"
            f"<appearances>\n" + "\n".join(appearances_block_lines) + "\n</appearances>"
        )

        print(f"  concept page: {slug}.md ({len(appearances)} appearances)")
        body = client.complete(system=system_prompt, user_message=user_msg, max_tokens=2048)

        display_variants = sorted({a["display"] for a in appearances if a.get("display")})
        aliases = sorted(set(display_variants + [concept]))

        fm = {
            "concept": concept,
            "modules": sorted({a["module"] for a in appearances}),
            "aliases": aliases,
        }
        existing_text = out_path.read_text() if out_path.exists() else ""
        existing_post = frontmatter.loads(existing_text) if existing_text else None
        existing_body = existing_post.content if existing_post else ""
        new_body = replace_auto_zone(existing_body, body)
        post = frontmatter.Post(new_body, **fm)
        out_path.write_text(frontmatter.dumps(post))


def run_stage2(course: CourseConfig, client: ClaudeClient) -> None:
    aggs = aggregate_appearances(course.vault_lectures, course.module_codes)
    aggs = merge_near_duplicates(aggs, client)
    write_concept_index(course, aggs)
    write_concept_pages(course, aggs, client)
