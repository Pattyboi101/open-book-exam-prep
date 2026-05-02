# Open Book Exam Prep

[![tests](https://github.com/Pattyboi101/open-book-exam-prep/actions/workflows/test.yml/badge.svg)](https://github.com/Pattyboi101/open-book-exam-prep/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python: 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)

Turn lecture slides into an open-book exam binder plus AI-marked practice
papers. Subject-agnostic. Bring your own templates if the defaults don't
fit your discipline.

This started as one student's revision toolchain for two final-year
biology open-book exams. It is now a configurable pipeline you can point
at any course in any subject.

## What you get

For each course you configure:

- **A printed binder** — one .docx per lecture, plus a single combined
  .pdf compendium with a clickable Table of Contents. Optimised for
  fast retrieval under exam pressure: bolded trigger terms, decision
  trees, worked scenarios, cross-references.
- **Mock practice papers** — short-form + essay questions in your
  university's open-book voice, with outline answers and rubric notes
  in a sidecar key.
- **AI marking** — submit a typed attempt, get scored against your
  course's own rubric (configured in YAML), with per-criterion
  feedback and "what would push this to the next band" guidance.

## Quick start — paste this to your agent

If you have access to Claude Code, Cursor, Codex, or any other coding
agent, paste this. **No API key needed** — the agent does the LLM work
through its own session.

```
I want to use https://github.com/Pattyboi101/open-book-exam-prep to turn
my lecture slides into an open-book binder.

My course: <one-line description — e.g. "second-year analytical
chemistry, two modules, UK undergraduate level">.

The lecture sources are at <path on disk>, in <pptx/pdf/md> format.

Please:
1. Clone the repo into ~/open-book-exam-prep
2. Run `uv sync` to install dependencies
3. Use the setup-course skill in skills/setup-course/ to scaffold
   a course folder for me at content/<my-course-name>/
4. Populate course.yaml from the answers I give you
5. Copy my lecture sources into content/<my-course-name>/sources/<MODULE>/
6. Use the build-binder skill in skills/build-binder/ to produce the
   binder — you do the LLM work (extraction, concept synthesis,
   per-lecture .docx generation), the python helpers handle the
   deterministic parts
7. Run `python -m pipeline.build_compendium --course content/<my-course-name>`
   to render the combined PDF compendium (pure Python, no LLM)
8. Symlink skills/practice-paper/ into ~/.claude/skills/ so I can use
   /practice-paper to generate mock papers
```

The agent will read [`AGENTS.md`](AGENTS.md) on its way through to keep
itself oriented.

## Manual quick start

If you have an agent open already, the skill path needs no key:

```bash
git clone https://github.com/Pattyboi101/open-book-exam-prep
cd open-book-exam-prep
uv sync                  # or: pip install -e .

# Then ask your agent:
#   /build-binder examples/stem-marine-biology
# (or follow skills/build-binder/SKILL.md manually)

# Pure-Python compendium build (no LLM, no key):
python -m pipeline.build_compendium --course examples/stem-marine-biology

# Output lands in:
#   examples/stem-marine-biology/binder/MARINE/         (per-lecture .docx)
#   examples/stem-marine-biology/binder/Combined/       (compendium .docx + .pdf)
```

**Standalone (no agent) path** — if you'd rather run everything
headless via the Anthropic API directly, set `ANTHROPIC_API_KEY` and:

```bash
python -m pipeline.run --course examples/stem-marine-biology
```

Same outputs, but uses prompt caching for faster Stage 3 across all
lectures in one sweep. Use this if you're running unattended, scripting
CI, or have a 50+ lecture course and want maximum throughput.

To use it for your own course, copy the structure of `examples/` and
swap the content. See **Course folder contract** below, or use the
`setup-course` skill.

## Demo gallery

Two demonstration courses ship with the repo. Both are
**LLM-synthesised** from public-domain knowledge — no real lecturer's
slides are involved.

- [`examples/stem-marine-biology/`](examples/stem-marine-biology/) —
  STEM-mechanism style. 6 lectures (ocean stratification, coral
  bleaching, fisheries collapse, marine viruses, bioluminescence,
  microplastics). Inherits the default templates. Cardiff-style rubric.
- [`examples/humanities-philosophy/`](examples/humanities-philosophy/) —
  argument-driven humanities style. 6 lectures (Plato's Forms,
  Descartes' dualism, Hume on causation, Kant, Mill, Sartre/Camus).
  Custom templates (Argument Map, Counter-positions, Worked Critique)
  and a custom rubric (Argument 50% / Textual evidence 30% /
  Originality 20%).

The diff between these two `examples/` folders is the most concise
demonstration that the framework genuinely flexes across subject types.

Both demos are configured but not pre-rendered. Run either through your
agent with `/build-binder examples/stem-marine-biology` (no key
required) or via `python -m pipeline.run --course examples/stem-marine-biology`
if you've set `ANTHROPIC_API_KEY` for standalone use.

## Course folder contract

A "course" is a self-contained directory. Same shape for the demos and
for your own content:

```
<course-name>/
├── course.yaml         single config file (see schema below)
├── sources/            inputs you provide
│   └── <MODULE_CODE>/  one folder per module
│       ├── 01_intro.pptx
│       ├── 02_methods.pdf
│       └── 03_apps.md
├── templates/          optional overrides; absent files fall back to
│   │                   pipeline/templates/
│   ├── lecture_format.md
│   ├── question_style.md
│   └── rubric_prompt.md
├── vault/              pipeline output: extracted markdown per lecture
├── binder/             pipeline output: per-lecture .docx + compendium
├── papers/             practice-paper output: papers + keys + history
└── pipeline_state/     manifest, verification reports (gitignored)
```

Drop your lectures into `sources/<MODULE>/`, write a `course.yaml`,
and the pipeline does the rest. The `vault/`, `binder/`, `papers/`, and
`pipeline_state/` directories are created by the pipeline.

## `course.yaml` schema

The single source of truth for a course. See
[`docs/writing-rubrics.md`](docs/writing-rubrics.md) for full
explanation; here's a minimal annotated example:

```yaml
course:
  name: "Your Course Name"           # required
  university: "Your University"       # optional
  level: "Year 2 undergraduate"       # optional

modules:                              # required, ≥1 entry
  - code: ANALCHEM                    # uppercase, used as prefix in filenames
    display_name: "Analytical Chemistry"
    sources_dir: sources/ANALCHEM
    header_colour: "#1F6FB8"          # optional, displayed in the binder header
    subheader_colour: "#0E3D6F"

rubric:                               # required for practice-paper marking
  scale: 100                          # default 100
  bands:                              # optional; numeric-only output if absent
    - { name: "First",        min: 70 }
    - { name: "Upper Second", min: 60 }
  criteria:                           # required; weights must sum to scale
    - name: "Accuracy and evidence"
      weight: 60
      descriptor: "Coverage of mechanisms, methods, named examples..."
    - name: "Discussion and analysis"
      weight: 40
      descriptor: "Critique, comparison, evaluation..."

paper:                                # optional; controls practice-paper generation
  short_form: 3
  essay: 1
  target_minutes: 60
  no_repeat_within: 2                 # don't repeat lectures used in last N papers
```

## Writing your own templates

Three layers of customisation, in increasing depth:

1. **Just edit the rubric** in `course.yaml` — sufficient for most
   courses sharing a STEM-mechanism shape with the default template.
2. **Drop in template overrides** under `<course>/templates/` — copy
   one of the defaults from `pipeline/templates/` or one of the
   examples and tailor.
3. **Write a template from scratch** — see
   [`docs/writing-templates.md`](docs/writing-templates.md) for the
   contract a `lecture_format.md` template must satisfy.

## Architecture

[`docs/architecture.md`](docs/architecture.md) walks through the
five-stage pipeline. Brief version:

| Stage | Input | Output | Cost |
|-------|-------|--------|------|
| 1 Extraction | source files (.pptx/.pdf/.md) | `vault/lectures/*.md` | Claude multimodal, 1 call/lecture |
| 2 Concept aggregation | vault lectures | `vault/concepts/*.md` + `_index.md` | Claude, 1 call + 1 call/concept |
| 3 .docx generation | vault + lecture format template | `binder/<MODULE>/*.docx` | Claude, 1 call/lecture (cached corpus) |
| 4 Verification | vault vs source | `pipeline_state/verification/*.md` | Claude multimodal, 1 call/lecture |
| 5 Cross-ref validation | binder .docx | `pipeline_state/validation_report.md` | pure Python, no API calls |
| (extra) Compendium build | per-lecture .docx | `binder/Combined/*.docx + .pdf` | pure Python + LibreOffice headless |

Stages 1, 2, 3, 4 use the Anthropic API. Stages 5 and the compendium
build are local-only.

## Skills (no API key needed)

The repo ships three Claude Code skills at [`skills/`](skills/). All
three do their LLM work through your agent's session — no separate API
key. Install:

```bash
ln -s "$(pwd)/skills/build-binder"   ~/.claude/skills/build-binder
ln -s "$(pwd)/skills/practice-paper" ~/.claude/skills/practice-paper
ln -s "$(pwd)/skills/setup-course"   ~/.claude/skills/setup-course
```

Then in Claude Code:

- `/setup-course <name>` — scaffold a new course folder from a brief Q&A
- `/build-binder <course-path>` — run the full 5-stage binder build
  (extraction → concept aggregation → per-lecture .docx → cross-ref
  validation). Resumable: incremental on unchanged sources.
- `/practice-paper <course-path> <MODULE>` — generate a mock paper
- "mark it" / "ready to mark" / "grade this" — mark the most-recent
  pending paper

The skill reads everything from `course.yaml` and (optionally) your
`<course>/templates/question_style.md` and
`<course>/templates/rubric_prompt.md`. It works for any course
configured against this framework — not just the original Cardiff one.

If you don't use Claude Code, the skill's logic is documented in its
SKILL.md and can be re-implemented as a script or invoked through any
other agent that reads markdown skills.

## Status and disclaimers

- **Built by one student** for one revision season, then generalised
  for public use. Battle-tested against one specific Cardiff biology
  course; the humanities template ships as a "demonstrate the
  framework flexes" rather than as a battle-tested artefact.
- **AI-generated marks are not real marks.** The practice-paper skill
  marks against your `course.yaml` rubric in absolute terms. Real
  examiners often calibrate to cohort distribution. Treat marks as
  relative-to-self over time, not as predictions of real-exam outcomes.
- **No API key required if you're using an agent.** The skills in
  `skills/` (build-binder, practice-paper, setup-course) do the LLM
  work through your existing agent session — Claude Code, Cursor,
  Codex, etc. The standalone Python pipeline (`python -m pipeline.run`)
  is an alternative path that uses the Anthropic API directly and
  does need `ANTHROPIC_API_KEY` set; it's faster on big courses
  thanks to prompt caching, but most users won't need it.
- **Don't commit lecture material that isn't yours to share.** Almost
  all university lecture slides are copyrighted by the lecturer; the
  default `.gitignore` puts personal courses under `content/` and
  excludes that directory from version control.

## Contributing

The two areas that most need community contribution:

1. **More demo templates.** Law (case-based), pure mathematics
   (theorem/proof), medicine (clinical/diagnostic), engineering
   (design/analysis) all want their own `lecture_format.md` shape.
2. **Question-style guides.** The default + the humanities override
   are two starting points. More disciplines, more open-book voice
   patterns.

Open a PR with a new `examples/<discipline>/` folder following the
existing structure.

## Licence

MIT. See [LICENSE](LICENSE).
