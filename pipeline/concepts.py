import json
import re
from collections import defaultdict
from pathlib import Path

import frontmatter

from pipeline.claude_client import ClaudeClient
from pipeline.config import VAULT_LECTURES, VAULT_CONCEPTS
from pipeline.markers import replace_auto_zone

PROMPT_PATH = Path(__file__).parent / "prompts" / "concept_aggregation.md"

# Match [[anything]] but exclude lecture-page wiki links which look like ESGC_L01_x or contain a slash
_WIKI = re.compile(r"\[\[([^\[\]]+?)\]\]")

def extract_wikilinks(text: str) -> set[str]:
    out = set()
    for raw in _WIKI.findall(text):
        target = raw.split("|", 1)[0].strip()
        # Skip lecture page links (pattern: MODULE_L## or contains module prefix + L)
        if re.match(r"^(ESGC|BCB)_L\d", target):
            continue
        # Skip filename-shaped tokens (underscores in casual concept names are unusual)
        if "/" in target:
            continue
        out.add(target.lower())
    return out

def slug_for_concept(name: str) -> str:
    s = name.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")

def _section_letter_for_link(text: str, link: str) -> str | None:
    """Find which §X section the link sits in (heuristic: nearest preceding section heading).

    Tolerant of multiple punctuation forms (`### A.`, `### A:`, `### A —`) so prompt drift
    doesn't silently break section anchors.
    """
    pos = text.lower().find(f"[[{link.lower()}]]")
    if pos < 0:
        return None
    head = text[:pos]
    matches = list(re.finditer(r"^###\s+([A-Z])[.\):\s—-]", head, flags=re.MULTILINE))
    return matches[-1].group(1) if matches else None

def _excerpt_around_link(text: str, link: str, window: int = 200) -> str:
    """Return up to ~window chars of text around the first occurrence of the link.

    Excerpts ground concept-page synthesis in real lecture content (C4 fix).
    """
    needle = f"[[{link}]]"
    pos = text.lower().find(needle.lower())
    if pos < 0:
        return ""
    half = window // 2
    start = max(0, pos - half)
    end = min(len(text), pos + len(needle) + half)
    return text[start:end].replace("\n", " ").strip()

def aggregate_appearances(lectures_dir: Path) -> dict[str, list[dict]]:
    """Walk vault/lectures and group every concept link by canonical (lowercased) name.

    Returns: { concept_name: [ {module, code, lecture_filename, section, excerpt, display} ... ] }

    `display` preserves the original case/spacing of the wiki-link as written (used to
    populate `aliases:` so [[Trophic Cascade]] in a lecture resolves to trophic-cascade.md).
    """
    out: dict[str, list[dict]] = defaultdict(list)
    for lec_path in sorted(lectures_dir.glob("*.md")):
        post = frontmatter.loads(lec_path.read_text())
        module = post.get("module", "?")
        code = post.get("lecture_code", "?")
        body = post.content
        # Capture both lowercased canonical and original-case display forms
        for raw_link in _WIKI.findall(body):
            target = raw_link.split("|", 1)[0].strip()
            if re.match(r"^(ESGC|BCB)_L\d", target) or "/" in target:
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
    """Find pairs of concept names likely to be the same concept (case/plural/hyphen variants).

    Pure Python; flags candidates for LLM confirmation. (C2 fix.)
    """
    import difflib
    names = sorted(aggs.keys())
    candidates: list[tuple[str, str]] = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            ratio = difflib.SequenceMatcher(None, a, b).ratio()
            # Always flag plurals and very-similar strings
            if ratio >= threshold or a + "s" == b or b + "s" == a:
                candidates.append((a, b))
    return candidates

def merge_near_duplicates(aggs: dict[str, list[dict]], client: ClaudeClient) -> dict[str, list[dict]]:
    """Ask Claude to confirm/reject each merge candidate; apply confirmed merges.

    Discarded variants survive in the canonical entry's appearances as `display` strings,
    which `write_concept_pages` then surfaces in the `aliases:` frontmatter.
    """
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
        print(f"  WARN: merge decision JSON parse failed; skipping merge pass")
        return aggs

    merged = dict(aggs)
    for d in decisions:
        if not d.get("merge"):
            continue
        a, b = d["a"], d["b"]
        if a not in merged or b not in merged:
            continue
        # Pick the shorter/lowercase form as canonical
        canon, drop = (a, b) if len(a) <= len(b) else (b, a)
        merged[canon] = merged[canon] + merged[drop]
        del merged[drop]
    return merged

def write_concept_index(aggs: dict[str, list[dict]]):
    VAULT_CONCEPTS.mkdir(parents=True, exist_ok=True)
    lines = ["# Concept index\n"]
    for name in sorted(aggs.keys()):
        modules = sorted({a["module"] for a in aggs[name]})
        lines.append(f"- [[{slug_for_concept(name)}]] — {name} ({', '.join(modules)})")
    (VAULT_CONCEPTS / "_index.md").write_text("\n".join(lines) + "\n")

def write_concept_pages(aggs: dict[str, list[dict]], client: ClaudeClient):
    VAULT_CONCEPTS.mkdir(parents=True, exist_ok=True)
    system_prompt = PROMPT_PATH.read_text()
    for concept, appearances in sorted(aggs.items()):
        slug = slug_for_concept(concept)
        out_path = VAULT_CONCEPTS / f"{slug}.md"

        # C4 fix: pass excerpts, not just metadata. Concept synthesis grounded in real content.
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

        # C3 fix: populate aliases with all observed display forms so [[Trophic Cascade]]
        # in a lecture resolves to trophic-cascade.md in Obsidian.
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

def run_stage2(client: ClaudeClient):
    aggs = aggregate_appearances(VAULT_LECTURES)
    aggs = merge_near_duplicates(aggs, client)  # C2 fix
    write_concept_index(aggs)
    write_concept_pages(aggs, client)
