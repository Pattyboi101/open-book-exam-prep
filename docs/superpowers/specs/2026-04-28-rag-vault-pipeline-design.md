# RAG Vault Pipeline — Design Spec

**Date:** 2026-04-28
**Author:** Patrick + Claude
**Status:** Design approved, awaiting implementation plan
**Target use:** ESGC (BI3152) + B&CB (BI3154) open-book exams, May 12+ 2026

---

## Goal

Replace the current single-pass `PPT → .docx` workflow with a three-layer pipeline that gives the LLM cross-corpus awareness when generating each lecture's printed open-book resource. The intermediate layer is a markdown knowledge vault (Obsidian-compatible) that doubles as a human-browsable revision tool.

**Headline outcome:** every printed binder page contains rich, specific, page-anchored cross-references to other lectures — because the model that wrote it could see the entire corpus, not just one PPT in isolation.

**Secondary outcome:** the vault itself is a study artifact. Browse the concept graph during revision, see which themes span lectures, identify weak nodes.

## Non-goals

- Not building exam-time tooling. Output is paper only.
- Not a general-purpose RAG service. This is a 2-module, ~30-lecture, 2-week build.
- Not embedding/retrieval-based. Corpus is small enough for whole-context stuffing; retrieval would underperform here.
- Not replacing `LECTURE_PROCESSING_PROMPT.md` for the .docx side. That prompt is battle-tested and kept as-is. We change *what's in context* for it, not its rules.

## Constraints

- Two distinct exams (ESGC, B&CB) with different scopes. Cross-references in the printed binder must stay within-module to avoid desaturating exam-relevant content.
- Lectures arrive incrementally (B&CB still trickling in).
- Pipeline must run autonomously: Patrick uploads PPTs/PDFs to `_LECTURES/`, runs one command, walks away, returns to a finished vault and printed-ready .docx files.
- Re-runs must preserve hand-written annotations.

---

## Architecture

Three layers, each independently re-runnable:

```
Open_Book_Exam_Prep/
├── Modules/
│   ├── ESGC/
│   │   ├── ESGC_LECTURES/        ← raw PPTs/PDFs (source of truth, untouched)
│   │   └── ESGC_Open_Book/       ← final .docx output
│   └── B&CB/
│       ├── BCB_LECTURES/
│       └── BCB_Open_Book/
├── ObsidianVault/                ← markdown knowledge layer
│   ├── lectures/
│   │   ├── ESGC_L01_Ecosystems.md
│   │   ├── BCB_L01_FreshwaterConservation.md
│   │   └── ...
│   ├── concepts/
│   │   ├── _index.md             ← controlled vocabulary
│   │   ├── trophic_cascade.md
│   │   └── ...
│   └── personal/                 ← Patrick's own notes, never touched by pipeline
├── pipeline/
│   ├── run.py                    ← single autonomous entry point
│   ├── stage1_extract.py
│   ├── stage2_concepts.py
│   ├── stage3_docx.py
│   ├── prompts/
│   │   ├── extraction.md
│   │   ├── concept_aggregation.md
│   │   └── docx_generation.md    ← thin wrapper around LECTURE_PROCESSING_PROMPT.md
│   └── state/
│       └── manifest.json         ← processed-files registry
├── LECTURE_PROCESSING_PROMPT.md  ← unchanged, used by stage 3
└── docs/superpowers/specs/...
```

### Layer 1 — Source

Raw PPTs/PDFs in `Modules/<MOD>/<MOD>_LECTURES/`. Pipeline never modifies these. Filenames may carry a `DONE_` prefix (current convention) but the pipeline tracks state via `manifest.json`, not filename heuristics.

### Layer 2 — Vault (markdown knowledge layer)

One `.md` per lecture, plus auto-generated concept pages. Obsidian-compatible (wiki links, frontmatter, aliases).

**Lecture file structure:**

```markdown
---
module: ESGC                    # or BCB
lecture_code: L03
title: Land Use Concepts
source_file: DONE_LandUse_Concepts_2025-26.pdf
extracted: 2026-04-28
---

# L03 — Land Use Concepts

<!-- AUTO-START -->
## Summary
[2-3 paragraph overview]

## Key concepts
- [[habitat fragmentation]]
- [[novel ecosystem]]
- [[edge effects]]
- ...

## Sections
### A. Drivers of land-use change
...

### B. Ecological consequences
...

## References to other lectures
- L05 (ESGC): habitat fragmentation revisited in invasion context
- L08 (ESGC): pollution interacts with land-use change
<!-- AUTO-END -->

## Personal notes
[Patrick's manual annotations — preserved across re-runs]
```

**Concept file structure** (note: `aliases` is always populated with the human-readable form so Obsidian wiki-links resolve correctly):

```markdown
---
aliases: [trophic cascade, trophic cascades, Trophic Cascade]
tags: [ecology/dynamics]
modules: [ESGC]
---

# Trophic cascade

<!-- AUTO-START -->
## Definition
[1-2 sentence canonical definition]

## Appears in
- [[ESGC_L02_BiodiversityEcosystemProcesses]] §B — keystone species and cascade strength
- [[ESGC_L11_RiverRecovery]] §C — re-introduction effects on cascades
- ...

## Cross-lecture synthesis
[2-3 paragraph aggregation: how each lecture frames or uses this concept]
<!-- AUTO-END -->

## Personal notes
[Patrick's manual additions — preserved]
```

**Auto/manual zone discipline:** anything between `<!-- AUTO-START -->` and `<!-- AUTO-END -->` is owned by the pipeline and rewritten on each run. Anything outside those markers is preserved verbatim. The `personal/` folder is never touched at all.

### Layer 3 — Output

`.docx` files in `Modules/<MOD>/<MOD>_Open_Book/`. Format unchanged from current `LECTURE_PROCESSING_PROMPT.md` spec (6–8 A4 pages, fixed sections, page-code placeholders, module colour). What changes is the **input context**: instead of one PPT, the generator receives the lecture's vault `.md` + the full vault corpus + the prompt.

---

## Stage 1 — Extraction (PPT/PDF → vault .md)

For each unprocessed source file:

1. Send the PPT/PDF directly to Claude (multimodal — Claude reads slides as images, no fragile file-format parsing).
2. Prompt receives the current `concepts/_index.md` as a controlled vocabulary, instructing the model to reuse existing concept names where matching and propose new ones with explicit justification.
3. **After each lecture is extracted, regenerate `concepts/_index.md` from the current vault state.** This means subsequent lectures in the same run see the growing controlled vocabulary, rather than every first-run lecture being extracted in vocabulary isolation. Cheap (pure Python aggregation, no LLM call). Eliminates the bulk of canonicalisation drift before Stage 2 even runs.
4. Output: a single lecture `.md` file with `<!-- AUTO-START/END -->` markers.

**Hedging preservation + figure markers (extraction prompt rules):**
- Hedging language from slides ("evidence is mixed", "suggested", "may indicate") must be copied verbatim into the markdown — never smoothed into a single confident statement.
- Claims derived from figures/graphs (vs. slide text) are suffixed with `(fig)` so downstream consumers know they're interpretation, not authoritative slide content.
- Tentative claims (anything hedged in the source) get rendered as `*italic*` in the markdown so the Stage 3 .docx can render them visually distinct.

**Lecture code (`L##`) assignment.** Codes are assigned on first ingest and never change — this is what makes cross-refs (`see L07 §B`) stable across re-runs.

- On first run, source files in `Modules/<MOD>/<MOD>_LECTURES/` are sorted alphabetically (ignoring the `DONE_` prefix) and assigned `L01`, `L02`, ... in that order.
- The mapping is persisted in `pipeline/state/manifest.json` keyed by `(module, source_filename, content_hash)`.
- New files dropped in later get the next available code — never reused, never reshuffled.
- If Patrick wants a specific order (e.g., chronological by lecture date rather than alphabetical), he can edit the manifest before the first run; subsequent runs respect it.

**Re-run idempotency (Stage 1).** The pipeline skips re-extraction when:
- A `.md` exists for the source file, AND
- The source file's content hash matches the manifest entry.

Re-extraction triggers only on (a) hash mismatch (source file changed), or (b) `--force` flag. This protects any inline edits Patrick makes to the .md and avoids wasting tokens on unchanged sources. Stages 2 and 3 always re-run because they're cheap and concept relationships shift as the corpus grows.

**Concept-extraction rules** (in the extraction prompt):

- A term becomes a `[[concept]]` link only if (a) it plausibly spans 2+ lectures, **or** (b) it is an examinable abstraction (mechanism, process, named theory, ecological principle).
- Specific organisms, study citations, and one-off examples are NOT concepts. Tag them `#species`, `#study`, etc., but don't wiki-link.
- The substitution test: a term is a concept if substituting a different example leaves the surrounding sentence meaningful (`Cardinium` → instance of `[[endosymbiont]]`).
- Concept budget: **target ~15 per lecture, ceiling 20.** The target forces selectivity; the ceiling allows genuinely concept-dense lectures to keep their full concept set without silently dropping the tail.

**Idempotency:** if a lecture `.md` already exists, the stage merges the new `<!-- AUTO -->` block into the existing file, preserving any content outside markers. Tracked via `manifest.json` (source filename + content hash).

## Stage 2 — Concept aggregation

After all lectures in the current run are extracted:

1. Walk the vault to find every unique `[[concept]]` link across all lecture files.
2. For each concept, gather every lecture file that links to it, **including a ~200-character excerpt of the surrounding text from each appearance**. The synthesis prompt must be grounded in actual lecture content, not just metadata — synthesis on metadata alone is a hallucination vector.
3. Run a **canonicalisation merge pass first** (before generating concept pages): use string similarity (e.g. `difflib.SequenceMatcher`) to find candidate near-duplicates, then ask Claude to confirm/reject each pair. Confirmed duplicates merge into one canonical node; the discarded variant is added to the canonical node's `aliases:` frontmatter.
4. Generate (or refresh) `concepts/<concept_slug>.md` with:
   - Canonical definition (grounded in the excerpts)
   - "Appears in" list with lecture + section anchor
   - Cross-lecture synthesis paragraph (grounded in the excerpts)
   - Frontmatter `aliases:` populated with the human-readable form so Obsidian wiki-links like `[[trophic cascade]]` resolve to `trophic-cascade.md`
5. Update `concepts/_index.md` with the canonical vocabulary and aliases.

## Stage 3 — .docx generation

For each lecture:

1. Build context: the lecture's own vault `.md` + **same-module-filtered corpus** (only same-module lecture `.md` files; concept pages filtered to drop appearances in other modules) + `LECTURE_PROCESSING_PROMPT.md`.
2. **Why filter at corpus level, not output level:** Patrick's "desaturation" constraint demands the ESGC binder be ignorant of B&CB content. Filtering at the prompt-instruction level is leaky — the model has seen the cross-module material and may still synthesise from it. Filtering the corpus at input time is the only reliable way.
3. Use **stable section anchors** for cross-refs in the format `see L07 §B "Decomposition cascades"`, where `§B` matches the `B.` core-content section letter from `LECTURE_PROCESSING_PROMPT.md`. The page code `[ L##P__ ]` placeholders at the top of each section remain unchanged — they're for binder navigation at print time, not cross-refs.
4. Output `.docx` to `Modules/<MOD>/<MOD>_Open_Book/L##_TopicName.docx`.
5. Verify the .docx is valid (zipfile structure + content-type check).

**JSON output discipline + retry.** Stage 3 asks the model for a JSON document describing block-by-block content. Any JSON parse failure (truncation at `max_tokens`, malformed character, unexpected wrapping) triggers a single retry where the failed output and parser error are fed back to the model with an explicit instruction to emit valid JSON only. A pydantic schema validates structure before rendering. Without this, expect 1-2 lectures out of 30 to fail rendering silently.

**Italic rendering for tentative claims.** Block schema includes an `italic: bool` flag on paragraph blocks. Stage 3 prompt instructs the model to set `italic: true` on any claim hedged in the vault content (carrying through the hedging-preservation discipline from Stage 1).

The existing format rules (6-8 pages, decision trees in IF→THEN, worked scenarios, exam pitfalls in red, etc.) are unchanged.

**Module colour codes (locked here so the pipeline doesn't need a manual decision):**

| Module | Colour | Hex (header / sub-header) |
|--------|--------|---------------------------|
| ESGC   | Green  | `#228B22` / `#006400`     |
| B&CB   | Blue   | `#1E5BA8` / `#0E3D6F`     |

These are baked into the Stage 3 prompt — no per-run prompts to the user.

---

## Stage 4 — Source-traceability verification (LLM-based)

Audits each generated lecture `.md` against its source PPT/PDF. For each lecture, send `(lecture .md, source file)` to Claude with the prompt:

> *"Identify every factual claim in the markdown not directly supported by the source. Output a list of claims, each tagged severity (high/med/low) plus the closest source-supporting line, or 'no support found'."*

Output is written to `pipeline/state/verification/<module>_<code>.md`. Patrick reviews these reports before printing the binder. High-severity unsupported claims block printing of that lecture until resolved.

This is the strongest defence against the worst hallucination case. Cost: marginal (~£3-5 added to total run cost).

## Stage 5 — Cross-reference validation (deterministic)

Pure Python, no LLM. After all `.docx` files are written:

1. Walk every `.docx` in `Modules/*/MOD_Open_Book/`.
2. Parse cross-reference strings matching `see L## §X "..."`.
3. For each ref, verify:
   - `L##` is a valid lecture code in the manifest for the same module
   - `§X` is a section letter that actually exists as `### X.` in the referenced lecture's vault `.md`
4. Report any unresolved refs to `pipeline/state/validation_report.md`.
5. Non-zero unresolved refs block declaring the run "successful" — Patrick gets a clear list of what needs regeneration.

This catches all fabricated cross-refs deterministically.

## Autonomous orchestration

Single entry point. Patrick drops files into `Modules/*/MOD_LECTURES/`, runs one command, walks away.

```bash
cd ~/Open_Book_Exam_Prep
python pipeline/run.py
```

Or with explicit module scope:

```bash
python pipeline/run.py --module ESGC
```

`run.py` behaviour:

1. Scan `Modules/*/MOD_LECTURES/` for source files not in `pipeline/state/manifest.json`.
2. For each new file: run Stage 1 (extraction), refreshing `concepts/_index.md` after each.
3. Once all extractions complete, run Stage 2 (canonicalisation merge + concept page generation) over the full vault.
4. Run Stage 3 (.docx generation) for every lecture (re-runs because concept refs may have shifted).
5. Run Stage 4 (source-traceability verification) per lecture; write reports.
6. Run Stage 5 (cross-reference validation); write report.
7. Write a run log to `pipeline/state/run_<timestamp>.log`.
8. Print a summary: lectures processed, concepts found, .docx generated, verification flags raised, unresolved cross-refs.

**Failure handling:** if any single lecture fails extraction, log the error and continue. The manifest only records successful processing, so the next run retries failures. Never write a half-baked `.md`.

**Re-run behaviour:** running with no new files re-runs Stage 2 and Stage 3 (cheap, since extraction is the expensive bit). This is how Patrick refreshes cross-refs after editing concept pages.

## Tech stack

- **Language:** Python 3.11+
- **Claude SDK:** `anthropic` Python SDK
- **Model:** `claude-opus-4-7` (1M context — stuffing the full corpus is fine)
- **Prompt caching:** mandatory. The vault corpus is the same across the 18+ Stage-3 calls, so cache the corpus block. Expected: 1× full read + N-1× cache hits. Cuts cost ~5×.
- **Dependencies:** `anthropic`, `python-frontmatter`, stdlib `zipfile`/`xml.etree` for .docx writing (matches current convention).

The claude-api skill should be referenced when implementing the SDK calls — it covers prompt caching patterns and Opus-4.7 specifics.

## Cost estimate

- Stage 1: ~30 lectures × ~30k tokens (slides + prompt) ≈ 900k input tokens, ~60k output. Mostly cached after first run.
- Stage 2: 1× full vault read per concept page × ~50 concepts ≈ aggressive caching makes this <500k effective input.
- Stage 3: 30 lectures × ~150k tokens corpus context = 4.5M input, but with caching: ~150k full read + 29× cache reads ≈ 1× full + cache discount. Output ~30 × ~6k = 180k.

Rough total: under £25 for a full corpus build. Cheap.

---

## Open design points

1. **Concept slug normalisation** — `trophic cascade` → `trophic_cascade.md` or `trophic-cascade.md`? Underscore is filesystem-safer; hyphen is Obsidian-conventional. *Default: hyphen.*
2. **Frontmatter schema validation** — strict pydantic models, or loose dict parsing? *Default: pydantic for safety.*
3. **What happens to the existing `Optimum_Structure/G3_open_book_research.docx` reference doc?** *Default: untouched, treated as inspiration material outside the pipeline.*
4. **Should `personal/` notes feed into Stage 3 context?** Could enrich the .docx with Patrick's own framings. *Default: no for v1 — keep personal zone fully isolated. Revisit if useful.*

---

## Out of scope for v1

- File-watcher daemon (manual `python pipeline/run.py` is enough).
- Web UI / dashboard.
- Embedding-based retrieval (corpus too small to benefit).
- Cross-module references in printed binders (deliberate — see desaturation constraint).
- LaTeX or PDF output formats (`.docx` only, matches current convention).

---

## Definition of done

1. Patrick can drop a new PPT into `Modules/ESGC/ESGC_LECTURES/`, run `python pipeline/run.py`, and walk away.
2. On return: a new `lectures/ESGC_L##_*.md` exists in the vault, concept pages are updated, and a printed-ready `.docx` is in `ESGC_Open_Book/`.
3. The .docx Cross-References section contains specific, anchored references to other ESGC lectures (e.g. "see L07 §B 'Decomposition cascades'"), and **all such references are validated by Stage 5 to resolve to real lectures + sections**.
4. Re-running the pipeline preserves all hand-written content in `personal/` and outside `<!-- AUTO -->` markers in concept pages.
5. The Obsidian vault opens cleanly, graph view renders, concept pages aggregate correctly, and `[[trophic cascade]]`-style wiki-links resolve to slug-named files via the `aliases:` frontmatter.
6. Stage 4 verification reports are written to `pipeline/state/verification/`, with high-severity unsupported claims surfaced in the run summary.
7. Stage 5 validation report exists; if non-empty, the orchestrator exits with non-zero status so the failure is visible.
