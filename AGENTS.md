# Notes for agents (Claude Code, Cursor, Codex, etc.)

You are reading this because a human asked you to set up the
**open-book-exam-prep** tool for them. This file is the briefest
possible orientation. The full README has more, but most of what you
need is here.

## What this tool does

Takes lecture sources (`.pptx`, `.pdf`, `.md`) and produces:

1. A printed open-book exam binder (one `.docx` per lecture + a combined PDF)
2. Mock practice papers with outline answers
3. AI marking of typed attempts against the user's own rubric

All driven by a single `course.yaml` per course.

## System prerequisites

Check these before doing anything else:

- **Python ≥ 3.11**: `python --version`
- **uv**: `which uv` (install via `curl -LsSf https://astral.sh/uv/install.sh | sh` if missing)
- **LibreOffice headless** (for PDF rendering, optional but recommended):
  `libreoffice --version`

**No API key required.** You (the agent) do the LLM work through your
own session via the `build-binder` skill (and `practice-paper` for
mock papers). The user does NOT need `ANTHROPIC_API_KEY` set.

(Exception: if the user explicitly wants the headless `python -m pipeline.run`
path for batch / CI / large-corpus prompt-caching reasons, that path
does require `ANTHROPIC_API_KEY`. Don't mention this option unless they
ask — most users want the agent path.)

## Course folder contract — memorise this

A course is a directory with this exact shape:

```
<course>/
├── course.yaml         (you'll write this)
├── sources/<MODULE>/   (lecture inputs)
├── templates/          (optional overrides)
├── vault/              (pipeline output)
├── binder/             (pipeline output)
├── papers/             (practice-paper output)
└── pipeline_state/     (manifest etc., gitignored)
```

The pipeline operates on a course path passed via `--course <path>`.
The path can be inside the repo (`content/my-course/`) or anywhere on
disk.

## The setup recipe (when a user asks you to set this up)

1. Clone the repo if not already cloned. Default location:
   `~/open-book-exam-prep`.
2. `cd` into it. Run `uv sync` to install Python deps.
3. Run the `setup-course` skill (in `skills/setup-course/`) — it walks
   through the user's course config interactively. If you can't run
   skills directly, follow its SKILL.md instructions yourself: ask the
   user for course name, modules, rubric preference, format style,
   then write `course.yaml` and the directory tree.
4. Help the user move their lecture sources into
   `<course>/sources/<MODULE>/`. The pipeline accepts `.pptx`, `.pdf`,
   and `.md` per file.
5. Validate: `python -c "from pipeline.course import load_course; load_course('<course>')"` — fix `course.yaml` errors and re-run.
6. Run the `build-binder` skill (in `skills/build-binder/`) — you do
   the LLM work (extraction, concept synthesis, per-lecture .docx
   generation) through your own session; the skill's python helpers
   in `pipeline/agent_helpers.py` handle deterministic file-handling.
   Takes ~minutes for a 6-lecture course in active conversation. No
   API key needed.
7. Build the combined PDFs (pure Python, no LLM):
   `python -m pipeline.build_compendium --course <course>`.
8. (Optional) Symlink the skills so they're discoverable as slash
   commands:
   ```bash
   ln -s "$(pwd)/skills/build-binder"   ~/.claude/skills/build-binder
   ln -s "$(pwd)/skills/practice-paper" ~/.claude/skills/practice-paper
   ln -s "$(pwd)/skills/setup-course"   ~/.claude/skills/setup-course
   ```
   Now `/build-binder`, `/practice-paper`, `/setup-course` work as
   slash commands in Claude Code.

## What to do when things go wrong

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `course.yaml` validation fails | weights don't sum, missing field | Read the error message — it names the offending field |
| `extraction failed` | source format issue or API failure | Check `pipeline_state/verification/` for partial output; rerun with `--module <code>` to retry just one module |
| Compendium PDF blank or wrong | `libreoffice` missing or pdftotext extraction failed | Install LibreOffice; rerun with `--skip-pdf` to at least get the .docx |
| `--module X` complains X not found | module code in args doesn't match `course.yaml` | Use the exact code string from `modules[].code` |
| Practice-paper skill says "module not found" | Course path wrong, or skill not symlinked into `~/.claude/skills/` | Symlink the skill; pass full course path as first arg |

## What NOT to do

- **Don't commit content under `content/`.** That directory is
  gitignored for good reason — it's where users put copyrighted
  lecture material that must not be published.
- **Don't move the user's existing lecture files** without explicit
  confirmation. Copy, don't move.
- **Don't run the pipeline without confirming API spend.** A 20-lecture
  course is several dollars; a 50-lecture course can run higher.
- **Don't pre-emptively migrate** an existing personal layout into
  `content/<course>/`. The tool reads paths from `course.yaml`, so a
  course config can point at the user's existing layout.

## Pointers to deeper reading

- [README.md](README.md) — full user guide
- [docs/architecture.md](docs/architecture.md) — what each pipeline stage does
- [docs/writing-templates.md](docs/writing-templates.md) — how to write a custom lecture format
- [docs/writing-rubrics.md](docs/writing-rubrics.md) — how to design `course.yaml` rubric
- [docs/superpowers/specs/](docs/superpowers/specs/) — design docs for the pipeline and skills
