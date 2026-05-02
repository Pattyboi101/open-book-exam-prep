# Open-source productization — Design

**Date:** 2026-05-02
**Author:** Patrick + Claude (brainstorming session)
**Status:** Draft for review (autonomous implementation greenlit)

## Purpose

Turn the existing Open Book Exam Prep pipeline (5 stages + compendium build + practice-paper skill) into a public GitHub repo that any student, at any university, in any subject, can use to convert lecture sources into an open-book exam binder plus AI-marked practice papers. Position as portfolio piece **and** a tool people use, not just a code drop.

## Audience and scope decisions (made during brainstorming)

| Decision | Choice | Rationale |
|---|---|---|
| Audience breadth | Any subject, any university, any LLM-using student | Strongest portfolio framing; only one audience worth doing well |
| Repo structure | Mono-repo with committed `examples/` + gitignored `content/` | Examples carry the thinking for portfolio viewers; `content/` covers lazy users |
| Format opinionation | BYO-template framework with strong reference templates | Single template can't cover law + physics + history; framework framing is honest |
| Practice-paper skill | Ships in repo, generalized to read course config | Most differentiated piece of the project; hiding it weakens the portfolio |
| Demo content | Two synthetic courses — STEM + humanities | Proves "any subject" claim by demonstration, not assertion |
| Source formats | `.pptx`, `.pdf`, `.md` | `.md` is generally useful and makes synthetic demos trivial to author |
| Distribution | Agent-friendly README + paste-able onboarding prompt | "Paste this to your agent" is the 2026 install story; CLI/PyPI later |

## Repo structure (top-level)

```
open-book-exam-prep/
├── README.md                  Agent-friendly; opens with paste-able setup prompt
├── AGENTS.md                  Short pointer for agents (Claude Code, Cursor, Codex, etc.)
├── LICENSE                    MIT
├── pyproject.toml             Package name `obep`
├── pipeline/                  Python package — refactored, no hardcoded modules
│   ├── config.py              Reads course.yaml; no hardcoded MODULES dict
│   ├── course.py              NEW — CourseConfig dataclass + loader + validator
│   ├── extraction.py          + .md source support added
│   ├── concepts.py
│   ├── docx_gen.py
│   ├── docx_writer.py
│   ├── verification.py
│   ├── validator.py
│   ├── build_compendium.py
│   ├── run.py                 Entrypoint: `python -m pipeline.run --course <path>`
│   ├── prompts/               LLM prompts (extraction, concept-merge, verification, docx-generation)
│   └── templates/             DEFAULT lecture format + question-style + rubric prompt templates
│       ├── lecture_format.md  Cardiff-style default (Decision Trees + Worked Scenarios)
│       ├── question_style.md  Open-book voice patterns (research-plan / advisory / priority / evaluate)
│       └── rubric_prompt.md   Marking-prompt scaffold (parameterized by course.yaml rubric)
├── skills/                    Claude Code skills shipped with the repo
│   ├── practice-paper/        Generalized; reads course.yaml
│   │   ├── SKILL.md
│   │   ├── render_paper.py
│   │   └── extract_attempt.py
│   └── setup-course/          Scaffolds a new course folder for the user
│       └── SKILL.md
├── examples/                  REAL demo courses, fully run, outputs committed
│   ├── stem-marine-biology/   Synthetic STEM course + STEM template + outputs (run end-to-end)
│   └── humanities-philosophy/ Synthetic humanities course + custom template + (deferred) outputs
├── content/                   Gitignored — Patrick's actual courses (and other users') live here
│   └── .gitkeep
├── docs/
│   ├── writing-templates.md   How to author your own lecture_format.md
│   ├── writing-rubrics.md     How to author rubric.criteria + question_style.md
│   ├── architecture.md        What each pipeline stage does
│   └── superpowers/           This spec + future plans (untouched layout)
└── tests/
```

## Course folder contract

A "course" is a self-contained directory. The pipeline operates on `--course <path>`. Examples and user content are structurally identical — examples just have outputs committed.

```
<course-name>/
├── course.yaml                Single config file (see schema below)
├── sources/                   Input lectures, one folder per module
│   └── <MODULE_CODE>/         e.g. ESGC/, ANATOMY101/, ...
│       ├── 01_intro.pptx
│       ├── 02_landuse.pdf
│       └── 03_cycles.md
├── templates/                 Optional overrides; absent files fall back to pipeline defaults
│   ├── lecture_format.md
│   ├── question_style.md
│   └── rubric_prompt.md
├── vault/                     Pipeline output: extracted markdown lectures + concept pages
│   ├── lectures/
│   ├── concepts/
│   └── personal/              Hand-edited notes preserved across re-runs
├── binder/                    Pipeline output: per-lecture .docx + combined compendium
│   ├── <MODULE_CODE>/
│   └── Combined/
├── papers/                    Practice-paper output: papers + keys + history
└── pipeline_state/            Manifest, verification reports — gitignored
```

## Course config schema (`course.yaml`)

```yaml
course:
  name: "Cardiff Final Year Zoology"          # required
  university: "Cardiff University"             # optional
  level: "Undergraduate Year 3 (FHEQ Level 6)" # optional
  description: |                               # optional
    Two open-book exams in May 2026: ESGC and B&CB.

modules:                                       # required, ≥1 entry
  - code: ESGC                                 # short code, used in filenames + skill args
    display_name: "Ecosystems, Sustainability & Global Change"
    full_code: "BI3152"                        # optional uni course code
    sources_dir: sources/ESGC                  # relative to course root
    header_colour: "#228B22"                   # optional, defaults to neutral grey
    subheader_colour: "#006400"

rubric:                                        # required for practice-paper marking
  scale: 100                                   # max mark; default 100
  bands:                                       # optional; if present, marking output classifies
    - { name: "First",          min: 70 }
    - { name: "Upper Second",   min: 60 }
    - { name: "Lower Second",   min: 50 }
    - { name: "Third",          min: 40 }
    - { name: "Fail",           min: 0  }
  criteria:                                    # required; weights must sum to scale
    - name: "Facts, evidence, principles"
      weight: 35
      descriptor: |
        Accuracy and coverage of lecture material — concepts, mechanisms,
        named examples, evidence base.
    - name: "Discussion, analysis, evaluation"
      weight: 55
      descriptor: |
        Going beyond recall: critique, synthesis, comparison, weighing
        alternatives, original thinking.
    - name: "Organisation"
      weight: 10
      descriptor: |
        Logical structure, terminology, signposting.

paper:                                         # optional; controls practice-paper generation
  short_form: 4                                # number of short-form questions per paper
  essay: 1                                     # number of essay questions
  target_minutes: 60                           # rough sitting time
  no_repeat_within: 2                          # don't repeat lectures used in last N papers per module

pipeline:                                      # all optional
  model: claude-opus-4-7
  prompt_caching: true
```

### Validation rules (enforced at load time)

- `modules` non-empty; codes unique within course; codes match `^[A-Z][A-Z0-9_]*$`
- `rubric.criteria` non-empty; weights sum to `rubric.scale` (default 100); weights non-negative
- `rubric.bands` (if present) cover `0 → scale`; sorted by `min` (descending in output)
- Every `modules[].sources_dir` resolves to an existing directory at run time
- `paper.short_form + paper.essay >= 1`
- Rubric descriptors warn (not fail) if >500 words each

## Template system

Two layers, both human-authored markdown:

### `pipeline/templates/` (defaults shipped with the package)

- `lecture_format.md` — Cardiff/STEM-style by default: Quick Navigation table → Fundamentals Recap → modular Core Content (A, B, C…) → Decision Tree → Worked Scenario → Quick Exam Reference → Cross-References. Generalized so it doesn't mention zoology specifically; instead refers to "the lecture's subject matter."
- `question_style.md` — Open-book voice patterns: research-plan, advisory, priority list, resource allocation, critique-and-extend. Generalized examples (not anchored to ecology).
- `rubric_prompt.md` — Marking-prompt scaffold parameterized by `{criteria}`, `{bands}`, `{scale}`. Renders to a complete marking instruction at runtime.

### `<course>/templates/` (per-course overrides)

If a file exists in the course's templates dir, it replaces the default. Files are independent — a course can override `lecture_format.md` but inherit `question_style.md`. No partial-merge logic; clean override only.

## Pipeline refactor scope

Concrete file-level changes from current state:

| File | Change |
|---|---|
| `pipeline/config.py` | Drop hardcoded `MODULES` dict + Cardiff paths. Replace with module-level constants for *defaults* (model name, prompt-caching toggle). All path/module knowledge moves into `CourseConfig`. |
| `pipeline/course.py` | NEW. `CourseConfig` dataclass + `load_course(path) -> CourseConfig` + validation. All callers receive a `CourseConfig` instead of importing global `MODULES`. |
| `pipeline/manifest.py` | Now takes manifest path as constructor arg, not from global config. Per-course manifest at `<course>/pipeline_state/manifest.json`. |
| `pipeline/extraction.py` | Add `.md` source support — when source ext is `.md`/`.markdown`, load text directly instead of multimodal document upload. Hardcoded `VAULT_LECTURES` path replaced by `course.vault_dir / "lectures"`. |
| `pipeline/concepts.py` | All `VAULT_CONCEPTS` references parametrized; takes course config. |
| `pipeline/docx_gen.py` | `LECTURE_PROCESSING_PROMPT` resolution becomes: course's `templates/lecture_format.md` if present, else `pipeline/templates/lecture_format.md`. Module config (header colours, output dir) read from course. |
| `pipeline/docx_writer.py` | No path changes; takes header/subheader colours as args (already does). |
| `pipeline/verification.py` | Output dir parametrized to `<course>/pipeline_state/verification/`. |
| `pipeline/validator.py` | Path-walking parametrized to course's binder dir. |
| `pipeline/build_compendium.py` | Reads modules from course config; output dir = `<course>/binder/Combined/`. |
| `pipeline/run.py` | Argparse: `--course <path>` required. Loads CourseConfig, threads through all stages. |
| `pipeline/apply_critique_updates_esgc.py` | Cardiff-specific one-off; move to `examples/cardiff-zoology/scripts/` or delete. NOT a productized feature. |
| `LECTURE_PROCESSING_PROMPT.md` | Move into `pipeline/templates/lecture_format.md`. Generalize: replace "zoology student" with "student", remove subject-specific examples. |

### Tests

Existing tests in `tests/` use `manifest`, `markers`, `claude_client`, `concepts`, `docx_writer`, `validator`. Update to use a fixture course path in `tests/fixtures/tiny-course/` (3 lectures, fast). Tests stay unit-scope; full-pipeline run is exercised by the `examples/stem-marine-biology/` demo, not by unit tests.

## Practice-paper skill generalization

Current SKILL.md is heavily Cardiff-coupled: hardcoded ESGC/BCB, hardcoded `~/Open_Book_Exam_Prep` paths, hardcoded 35/55/10 rubric, hardcoded LEVEL-6 mark bands, hardcoded question style. Generalization plan:

### Argument shape

```
/practice-paper <course-path> <module-code>          # generate
/practice-paper <course-path> mark <paper-path>      # explicit mark
"mark it" / "grade this" / "ready to mark"           # mark most-recent pending
```

If the user is already inside a course directory (CWD == course root with course.yaml present), `<course-path>` can be elided.

### Skill behaviour driven by config

| Old (hardcoded) | New (config-driven) |
|---|---|
| `cd ~/Open_Book_Exam_Prep && source .venv/bin/activate` | Detect course path from arg or CWD; document venv setup in SKILL.md as user prerequisite |
| `Questions/papers/` | `<course>/papers/` |
| `ObsidianVault/lectures/{module}_L*.md` | `<course>/vault/lectures/{module}_L*.md` |
| Hardcoded `BCB`/`ESGC` | Module codes from `course.yaml` modules list |
| Hardcoded 35/55/10 weights | `rubric.criteria` from course.yaml |
| Hardcoded LEVEL-6 mark bands | `rubric.bands` if present; else continuous numeric |
| Hardcoded research-plan / advisory style | `<course>/templates/question_style.md` (or pipeline default) |
| Hardcoded 4-5 lectures, 3 short + 1 essay | `paper.short_form` + `paper.essay` from course.yaml |
| Hardcoded "no repeats within last 2 papers" | `paper.no_repeat_within` from course.yaml |
| Hardcoded `MARKINGCRITERA.pdf` as marking source | rubric descriptors from course.yaml + `templates/rubric_prompt.md` |
| `B&CB` ↔ `BCB` normalization | Not needed — codes are defined in course.yaml as canonical |

### Renderer + extractor scripts

`render_paper.py` and `extract_attempt.py` mostly unchanged; minor edit: question type token is parameterized rather than hardcoded `short`/`essay` regex (so a course could in theory rename to `mcq`/`written` etc., though v1 sticks with `short`/`essay`).

### Marking output

Per-question table dynamically generated from rubric criteria — not hardcoded "Facts (35%) / Discussion (55%) / Organisation (10%)" headers. Each criterion gets its own block with name, weight, descriptor-derived guidance, score, and feedback.

## Demo content plan

### `examples/stem-marine-biology/`

- 6 synthetic lectures in `sources/MARINE/` as `.md` files
- Topics: Ocean stratification, Coral bleaching, Fisheries collapse, Marine viruses, Bioluminescence, Microplastics
- Style: STEM-mechanism — concepts, mechanisms, named examples, decision-relevant
- Templates: inherits all defaults (acts as "default settings" demo)
- `course.yaml`: 1 module, full Cardiff-style rubric (35/55/10) renamed for clarity
- Pipeline: **run end-to-end** — all 5 stages + compendium → committed to repo
- Practice paper: generate one, with key, **commit it** (no marked attempt; marking is a per-user activity)

### `examples/humanities-philosophy/`

- 6 synthetic lectures in `sources/PHIL/` as `.md` files
- Topics: Plato's Forms, Descartes' dualism, Hume on causation, Kant's categorical imperative, Mill on liberty, Existentialism
- Style: humanities — argument structure, source critique, counter-positions
- Templates: custom `lecture_format.md` (Argument Map → Key Texts → Counter-positions → Worked Critique → Cross-References) and `question_style.md` (defend-or-refute, compare-positions, source-critique, applied-ethics)
- `course.yaml`: 1 module, custom rubric (Argument 50% / Textual evidence 30% / Originality 20%)
- Pipeline: **content + config + templates committed; pipeline NOT run end-to-end in v1** (defer the run to save API spend; users can re-run themselves)
- README documents this explicitly: "stem-marine-biology has been run; humanities-philosophy is configured but not pre-run — `python -m pipeline.run --course examples/humanities-philosophy` to see it work"

### Why two demos with asymmetric "run" status

- One pre-run demo means the repo has a visible binder PDF on day one (portfolio impact)
- Two demos with diff'd templates prove the framework genuinely flexes (anti-portfolio-fakery)
- Pre-running both costs ~2× API time for limited additional portfolio impact — the second demo's *configured-and-readable* state already proves the framework claim; running it adds little

## Onboarding / README structure

The README is structured for agent consumption. Top of file is a paste-able onboarding prompt block. Sections in order:

1. **What this is** (one paragraph)
2. **Demo gallery** — links to the two `examples/` outputs (with screenshots/PDFs in repo)
3. **Quick start — paste this to your agent** — copy-pasteable prompt block, e.g.:
   ```
   I want to use https://github.com/<owner>/open-book-exam-prep to turn my
   lecture slides into an open-book binder. My course is <DESCRIBE>. The
   lectures are in <PATH>. Please clone the repo, run uv sync, scaffold a
   course folder for me at content/<my-course-name>/, populate course.yaml,
   copy my lectures into sources/, and run the pipeline. When that's done,
   install the practice-paper skill into ~/.claude/skills/.
   ```
4. **Manual quick start** — `git clone`, `uv sync`, `python -m pipeline.run --course examples/stem-marine-biology` to see it work; then walk-through of creating your own course
5. **Course folder contract** — link to detail
6. **course.yaml schema** — link to detail
7. **Writing your own templates** — link to docs/
8. **Practice-paper skill** — what it does + how to install (symlink instructions)
9. **Architecture** — link to docs/architecture.md
10. **Status / disclaimers** — built-by-one-student, AI-marked-marks-are-not-real-marks, BYO API key, ballpark API cost noted (e.g. "~$3-8 per 20-lecture binder run depending on lecture length")

`AGENTS.md` is shorter — explicitly written for an LLM agent to read first when invoked. Points at README sections, lists tool prerequisites (`uv`, `python>=3.11`, `libreoffice` for PDF rendering), explains the course-folder contract in 50 words, gives a one-paragraph "if user asks to set this up" recipe.

## Implementation phasing

Five phases, each independently committable and shippable:

### Phase 1: Pipeline refactor (config-driven)
- Add `pipeline/course.py` with `CourseConfig` + loader + validator
- Refactor `pipeline/config.py` and all callers to use `CourseConfig` (drop hardcoded `MODULES`)
- Add `--course` arg to `run.py`; thread through all stages
- Add `.md` source support to `extraction.py`
- Move `LECTURE_PROCESSING_PROMPT.md` → `pipeline/templates/lecture_format.md` (generalized)
- Create `pipeline/templates/question_style.md` (extracted from current practice-paper SKILL.md, generalized)
- Create `pipeline/templates/rubric_prompt.md`
- Update unit tests to use a fixture course
- **Validation**: `python -m pipeline.run --course <fixture>` runs without error

### Phase 2: Practice-paper generalization
- Copy `~/.claude/skills/practice-paper/` → `skills/practice-paper/` in repo
- Refactor SKILL.md to use `<course-path>` arg + read course.yaml for everything currently hardcoded
- Update `render_paper.py` and `extract_attempt.py` to be config-aware (minor changes)
- Add `skills/setup-course/SKILL.md` (scaffolds a new course folder)
- **Validation**: skill prompt review only (skill is prompt-driven, not unit-testable)

### Phase 3: Demo content
- Write `examples/stem-marine-biology/sources/MARINE/*.md` (6 lectures, Claude-authored)
- Write `examples/stem-marine-biology/course.yaml`
- (Templates inherited — no overrides)
- Run `python -m pipeline.run --course examples/stem-marine-biology` end-to-end
- Run practice-paper generate to produce one paper + key
- Commit all outputs (vault/, binder/, papers/)
- Write `examples/humanities-philosophy/sources/PHIL/*.md` (6 lectures, Claude-authored)
- Write `examples/humanities-philosophy/course.yaml`
- Write `examples/humanities-philosophy/templates/lecture_format.md` (humanities-style)
- Write `examples/humanities-philosophy/templates/question_style.md`
- (No pipeline run — see asymmetry rationale above)
- **Validation**: stem demo binder PDFs render; spot-check question quality

### Phase 4: README + AGENTS + docs
- Write top-level `README.md`, `AGENTS.md`, `LICENSE` (MIT)
- Write `docs/writing-templates.md`, `docs/writing-rubrics.md`, `docs/architecture.md`
- Add screenshots / sample PDF previews

### Phase 5: Polish + ship-readiness (deferred to Patrick)
- Final commit pass, repo cleanup
- `gh repo create <owner>/open-book-exam-prep --public --source=.` (Patrick fires this; not autonomous)
- Optional later: PyPI publish, Claude Code plugin manifest

## Out of scope for v1

- **Migration of Patrick's actual Cardiff content** into `content/cardiff-zoology/`. Patrick's existing `Modules/`, `ObsidianVault/`, `Questions/` at the repo root stay where they are. The new code can read them via a `course.yaml` placed at the repo root pointing at those paths. Patrick can migrate them to `content/cardiff-zoology/` at his leisure or never.
- **PyPI publishing** — pip install path is a follow-up. v1 ships as `git clone && uv sync`.
- **Claude Code plugin manifest** — for one-command install. Follow-up.
- **Live web demo** (e.g., a hosted page with sample binder + sample marked paper). Follow-up; biggest portfolio amplification but real infra cost.
- **Per-band per-criterion rubric descriptors** — over-engineered; defer until a real user asks.
- **Per-module template overrides within a single course** — edge case, defer.
- **Internationalization** (non-English LLM outputs).
- **Multiple-rubric A/B testing** in marking output.
- **Public GitHub repo creation** — Patrick fires `gh repo create` himself once happy with local state.

## Risks and mitigations

| Risk | Mitigation |
|---|---|
| Refactor breaks Patrick's existing pipeline mid-revision-season | Keep refactor on a branch; verify against fixture course before swapping main; Patrick's actual `Modules/` etc. only need a `course.yaml` written for them, no file moves |
| Generalized practice-paper skill regresses for Patrick | After repo's skill is generalized, replace `~/.claude/skills/practice-paper/` with a symlink to the repo's version; symlink is reversible |
| Synthetic humanities course feels weak / inauthentic | Frame in README as "configured demonstration of the framework, not a battle-tested template"; future contributors invited to refine |
| API spend on demo runs | Run only one demo end-to-end (STEM); document second as "configured but not pre-run"; Claude calls for STEM 6-lecture run estimated <$5 |
| Generated demo content includes anything plagiarized or misleading | Demos are LLM-synthesized from general knowledge; mark them clearly as synthetic in their `course.yaml.description`; no claims of academic accuracy |
| Patrick's user-level practice-paper at ~/.claude/skills/ conflicts with productized version mid-development | During Phase 2, work in repo's `skills/practice-paper/`; only swap user-level symlink at end of Phase 2 |
| Cardiff content (binder PDFs, lecturer slide derivatives) accidentally committed to public repo | `content/` is gitignored; Patrick's actual content stays at root for now and is not in `content/`; pre-push pass to verify no `Modules/` `ObsidianVault/` `Questions/` files are staged |

## Open questions / known unknowns

- **Demo repo size**: Pre-running the STEM demo will commit binder .docx + .pdf (each ~50-200 KB per file × 6 lectures × 2 formats + combined PDF ~500 KB). Repo size estimate: 5-15 MB after demos. Probably fine; if it grows past 50 MB we revisit Git LFS.
- **PDF rendering dependency**: `build_compendium.py` calls `libreoffice --headless` to render docx → PDF. Documented as a system dependency; if unavailable, pipeline still produces docx but skips combined-PDF step.
- **Anthropic API key requirement**: Tool requires `ANTHROPIC_API_KEY`. README is explicit about this; `.env.example` provided.

## Success criteria

A neutral observer who has never seen this project before can:

1. Clone the repo
2. Read the README in under 5 minutes
3. Run `python -m pipeline.run --course examples/stem-marine-biology` and get a fresh binder produced
4. Read `examples/stem-marine-biology/binder/...` and judge the output as plausible study material
5. Compare `examples/stem-marine-biology/` against `examples/humanities-philosophy/` and see that the framework genuinely supports different subjects (different templates, different rubrics, different question styles)
6. Paste the README's onboarding prompt to their preferred agent and end up with a configured course folder for their own subject within ~10 minutes

If all six are achievable, the productization is done.
