# Architecture

## Five-stage pipeline

The pipeline turns lecture sources into a printed binder by passing
content through five stages, each with a clear input/output contract.
Stages 1-4 call the Anthropic API; Stage 5 and the compendium build
are local-only.

### Stage 1: Extraction

**Input:** files in `<course>/sources/<MODULE>/` (`.pptx`, `.pdf`,
`.md`, `.markdown`, `.txt`)
**Output:** `<course>/vault/lectures/<MODULE>_L<NN>_<title>.md`

For each source, Claude (multimodal for binary formats, plain text for
markdown) produces a structured markdown lecture with:

- A summary
- Wiki-link concept references (`[[concept name]]`)
- Section headings (`### A.`, `### B.`, …) — these letters are stable
  cross-reference anchors used downstream
- Hedged claims preserved verbatim, italicised
- Figure-derived claims marked with `(fig)`

The lecture code (`L01`, `L02`, …) is assigned by `pipeline/manifest.py`
on first ingestion and never reshuffled — content hashes track changes
so unchanged sources are skipped on re-runs.

### Stage 2: Concept aggregation + canonicalisation

**Input:** `<course>/vault/lectures/*.md`
**Output:** `<course>/vault/concepts/*.md` + `<course>/vault/concepts/_index.md`

Walks every lecture, captures excerpts around each `[[concept]]` link,
groups by canonical (lowercased) name. Pure-Python pre-filter finds
likely-duplicate names (plural, hyphen, case variants); Claude
confirms or rejects each merge.

For each canonical concept, Claude produces a synthesis page grounded
in the captured excerpts. Aliases populated for Obsidian wiki-link
resolution.

### Stage 3: .docx generation

**Input:** vault lectures + filtered concept pages + lecture-format
template
**Output:** `<course>/binder/<MODULE>/L<NN>_<title>.docx`

For each module, builds a module-scoped corpus (all module lectures +
concept pages where the module is in the appearance list). For each
lecture, Claude returns a JSON document matching `LectureDocument` in
`pipeline/schemas.py` — heading/paragraph/table/decision_tree/spacer
blocks. JSON is validated (Pydantic) and rendered to .docx by
`pipeline/docx_writer.py`.

The lecture-format template
(`<course>/templates/lecture_format.md` if present, else
`pipeline/templates/lecture_format.md`) is the binding contract for
the output's structure: section order, content rules, what gets
bolded, etc.

### Stage 4: Source-traceability verification

**Input:** vault lectures + matching source files
**Output:** `<course>/pipeline_state/verification/<lecture>.md`

For each extracted lecture, Claude audits the markdown against the
source slides/PDF/text and flags unsupported claims by severity
(`[HIGH]`, `[MED]`, `[LOW]`). The runner counts `[HIGH]` flags and
reports the total.

This is the audit pass — it does not modify the lecture, it just
produces a report. Treat HIGH flags as bugs to investigate.

### Stage 5: Cross-reference validation

**Input:** generated `.docx` files
**Output:** `<course>/pipeline_state/validation_report.md`

Pure Python (no LLM). Parses each `.docx` for the cross-reference
pattern `see L## §X "Title"` and verifies that:

1. `L##` resolves to a lecture in the same module's vault
2. `§X` resolves to an `### X.` section heading in that lecture's
   markdown

Any unresolved reference is reported. Non-zero unresolved count
returns exit 1 from `python -m pipeline.run`, suitable for CI gating.

### Compendium build (extra step, not numbered)

**Input:** per-lecture .docx files in `<course>/binder/<MODULE>/`
**Output:** `<course>/binder/Combined/<MODULE>_Open_Book_Compendium.{docx,pdf}`

For each module, builds a single combined .docx with title page,
clickable Table of Contents (right-aligned page numbers, dotted
leaders), and all lectures starting on a fresh page with a Heading 1
anchor. Two-pass build: pass 1 renders placeholder TOC, LibreOffice
converts to PDF, `pdftotext` extracts the page each lecture starts on,
pass 2 writes the real numbers. Final PDF is rendered via LibreOffice
headless.

Run separately with `python -m pipeline.build_compendium --course
<path>`.

## How `course.yaml` is plumbed through

`pipeline/course.py` defines `CourseConfig` — the single object that
carries everything course-specific (modules list, rubric, paper config,
template lookup, all path conventions). Every pipeline stage takes a
`CourseConfig` argument.

`load_course(path)` reads and validates `course.yaml`, raising
`CourseConfigError` with a descriptive message if anything is wrong.
Validation rules are listed in
[`docs/writing-rubrics.md`](writing-rubrics.md).

Path conventions are computed via methods on `CourseConfig`:
`vault_lectures`, `binder_dir`, `module_binder_dir(code)`,
`template_path(name)` (which looks in the course's `templates/` first
and falls back to `pipeline/templates/`), and so on. There are no
hardcoded paths in the pipeline modules.

## Why the corpus is module-scoped

A course can have multiple modules. Each module's binder is built from
a corpus that includes only that module's vault lectures plus concept
pages whose `modules:` frontmatter list contains that module. This
prevents Module A's binder from inadvertently citing Module B's
content.

Concepts that span modules (e.g. a foundational concept used in both)
will appear in both binders' corpus filters because they list both
modules in their frontmatter — so you don't lose cross-module
information, you just don't accidentally include the other module's
lecture-specific framing.

## Why `vault/` instead of `ObsidianVault/`

The intermediate markdown is browseable in Obsidian (it uses
wiki-links and concept pages with frontmatter aliases) but the layout
is independent of Obsidian. Calling it `vault/` honestly describes
its role — extracted intermediate representation — without implying
Obsidian dependency. If you want Obsidian to read it, just open
`<course>/vault/` as an Obsidian vault and it works.

## Skills

The repo ships two Claude Code skills:

- **practice-paper** (`skills/practice-paper/`) — generates and marks
  mock open-book exam papers. Reads `course.yaml` for everything
  course-specific. Render and extract scripts are subject-agnostic.
- **setup-course** (`skills/setup-course/`) — interactively scaffolds
  a new course folder.

Both work with any course configured against this framework. They are
markdown SKILL files plus small Python helpers; their full logic is
documented in the SKILL.md and can be transposed to any agent that
reads markdown skills.

## Where the prompts live

- `pipeline/prompts/extraction.md` — Stage 1 system prompt
- `pipeline/prompts/concept_aggregation.md` — Stage 2 concept-page synthesis
- `pipeline/prompts/docx_generation.md` — Stage 3 JSON-document generation
- `pipeline/prompts/verification.md` — Stage 4 source-traceability audit
- `pipeline/templates/lecture_format.md` — Stage 3 output spec (cached as user-message context)
- `pipeline/templates/question_style.md` — practice-paper question patterns
- `pipeline/templates/rubric_prompt.md` — practice-paper marking scaffold

The `prompts/` files are the system-prompt half of the pipeline calls
and are not user-facing. The `templates/` files are user-facing and
are the load-bearing customisation points.
