# Practice-Paper Skill — Design

**Date:** 2026-05-02
**Author:** Patrick + Claude (brainstorming session)
**Status:** Draft for review

## Purpose

A reusable Claude Code skill that generates short mock open-book exam papers from the existing Open Book Exam Prep binder, lets Patrick attempt them in `.docx`, and marks the attempt against the official Cardiff rubric — all in a single session per paper. Mock papers function both as exam practice and as a stress test of binder coverage: if a paper can't be answered well from the binder, that's a binder gap.

## Context

Patrick has two open-book exams in May 2026:

- **BI3152 — Ecosystems, Sustainability and Global Change (ESGC)**, 20 lectures
- **BI3154 — Biodiversity & Conservation Biology (B&CB)**, 20 lectures

Real exam shape: **8 short-form + 2 essay** in ~2 hours per paper. Each lecturer writes their own questions on their own lectures, so questions are mostly anchored to **1 lecture** (occasionally 2-3). The binder pipeline (40 vault `.md` files, 40 per-lecture `.docx`, two combined compendiums) is complete and print-ready.

Sample materials in `Questions/examples_and_marking/`:

- `EXAMPLE_QUESTION.docx`, `EXAMPLE.docx` — ESGC sample questions (traditional + open-book pairs, with outline answers in one)
- `Example3.docx` — B&CB sample (£100k reserve design; population-fragmentation advisory)
- `MARKINGCRITERA.pdf` — official rubric: 35% facts/evidence, 55% discussion/analysis/evaluation, 10% organisation; top tier rewards synthesis, original thinking, and depth beyond lecture material

## Goals

1. Generate authentic-feeling mock papers with one command per module: `/practice-paper ESGC` or `/practice-paper BCB`
2. Match the open-book question style (research plan / advisory document / priority list / evaluate-and-recommend), anchored to single lectures
3. Pre-generate outline answers with binder page references at paper-creation time, stored in a sidecar Patrick doesn't read until after attempt
4. Keep paper short enough to attempt in one sitting (~45-60 min) so Patrick doesn't get bored
5. Mark attempts in the same session against the 35/55/10 rubric with per-rubric breakdown and explicit guidance on what would push the mark to the next tier
6. Track lecture coverage across papers so successive papers prefer fresh lectures

## Non-Goals

- Replicating the full 8+2 exam length (too much in one session)
- Generating questions on E&A (BI3153 — dropped from prep on 2026-04-28)
- Marking handwritten attempts (typed `.docx` only)
- Cross-lecture synthesis questions as the default (real exam questions are mostly single-lecture)
- Auto-launching `/clear` or session management — Patrick keeps one session per paper

## User Flow

### Generate

```
Patrick: /practice-paper BCB
Claude:  [reads BCB binder summaries + papers/_history.md]
         [picks 4-5 fresh lectures, generates 3-4 short + 1 essay]
         [writes paper.docx + key.md, appends history]
         "Paper saved to Questions/papers/2026-05-02-BCB-paper-1.docx.
          5 questions targeting BCB L03, L05, L09, L14 (essay).
          Open the docx and type your answers under each question.
          When done, say 'mark it' and I'll grade against the rubric."
```

### Attempt

Patrick opens `2026-05-02-BCB-paper-1.docx`, types answers under each question's "Your answer:" prompt, saves in place. The conversation stays open in the background — no `/clear`.

### Mark

```
Patrick: mark it
Claude:  [reads filled docx + sidecar key.md]
         [for each question: extracts attempt, scores 35/55/10, gives feedback]
         [overall mark + summary]
```

## Architecture

### Skill location

`~/.claude/skills/practice-paper/SKILL.md` (user-level — Patrick's personal skill, not project-checked-in)

### File layout

```
Open_Book_Exam_Prep/
├── Questions/
│   ├── examples_and_marking/      (existing — read-only reference)
│   └── papers/                    (NEW — created by skill)
│       ├── _history.md            (lecture coverage log)
│       ├── 2026-05-02-BCB-paper-1.docx
│       ├── 2026-05-02-BCB-paper-1-key.md
│       ├── 2026-05-02-ESGC-paper-1.docx
│       └── 2026-05-02-ESGC-paper-1-key.md
└── ObsidianVault/lectures/
    └── {ESGC,BCB}_L{01..20}_*.md  (existing — primary source for question generation)
```

### Skill phases

The single `practice-paper` skill auto-detects mode from arguments and conversation state:

1. **Generate mode**: triggered by `/practice-paper {ESGC|BCB}`
2. **Mark mode**: triggered by free-text "mark it" / "ready to mark" / "grade this" when the most-recent `_history.md` entry has status=pending, OR explicit `/practice-paper mark <path>`. (Skills don't persist session state — pending status lives on disk in `_history.md`.)

### Generate phase — components

| Step | Component | What it does |
|------|-----------|--------------|
| 1 | History reader | Read `Questions/papers/_history.md`, extract list of lectures used as primary source in past papers |
| 2 | Lecture picker | Choose 4-5 lectures from `ObsidianVault/lectures/{module}_L*.md`, preferring lectures not in recent history; rare repeats allowed for high-yield topics |
| 3 | Source loader | Read the chosen lecture vault `.md` files in full (they're light vs. the compendium) |
| 4 | Question generator | Generate 3-4 short-form + 1 essay matching the style observed in `Questions/examples_and_marking/` (research plan / advisory / priority list / evaluate-and-recommend, single-lecture anchored) |
| 5 | Outline writer | For each question, write outline answer with: (a) binder page references e.g. `BCB L05 §Effective population size`, (b) "what gets you to top tier" notes flagging where wider insight beyond binder is rewarded, (c) per-rubric scoring hints |
| 6 | Docx renderer | Use `python-docx` (already a project dependency via `pipeline/`) to write the paper docx with question + answer-space prompt for each question |
| 7 | Sidecar writer | Write outline answers + rubric notes to `-key.md` |
| 8 | History updater | Append entry to `_history.md`: date, paper file, module, primary lectures, status=pending |

### Mark phase — components

| Step | Component | What it does |
|------|-----------|--------------|
| 1 | Paper finder | Locate the paper to mark: most recent unmarked paper in `Questions/papers/`, or path passed as arg |
| 2 | Attempt extractor | Open the filled `.docx`, extract Patrick's answers per question (split on the question prompts) |
| 3 | Key loader | Read the sidecar `-key.md` for outline answers + rubric guidance |
| 4 | Per-question scorer | For each question, score against 35/55/10: facts/evidence/principles, discussion/analysis/evaluation, organisation. Per-rubric: numeric mark (mapped to LEVEL 6 bands), what was good, what was missing, what would push to next tier |
| 5 | Summary scorer | Weighted overall mark out of 100; band classification; top 1-2 things to focus on next |
| 6 | History updater | Update `_history.md` entry: status=marked, mark=N% |

## Question Style Guide (encoded in skill)

The skill must produce questions in the genuine open-book voice, not generic "discuss X". Reference patterns:

**Short-form (open-book twist on single-lecture content):**

- "Outline a priority list of [topic] in [region/context]. Justify with reference to [lecture-specific evidence]."
- "Critically evaluate the strengths and limitations of [method/approach taught in lecture]. Recommend when it should and shouldn't be applied."
- "Explain the mechanism of [process from lecture]. Use named examples to illustrate the consequences."
- "Compare [X and Y from lecture]. Which is more important for [outcome]? Justify."

**Essay (deeper, may pull from 1-2 lectures):**

- "Design and justify a research programme to investigate [topic from lecture]. Include critique of significance of previous work."
- "You have been tasked by [stakeholder] to formulate an advisory document for [problem]. Evaluate the angles and pros/cons of management actions. Illustrate with examples."
- "[Stakeholder] has £X to spend on [intervention]. Explain with biological, economic and sociological rationale how you'd allocate it."
- "Insects/fish/etc may be affected directly and indirectly by [driver]. Critically evaluate. Use this analysis to highlight key research areas and devise a research plan for one."

## Outline Answer Format (sidecar key.md)

For each question:

```markdown
## Q1 — [short-form / essay]

**Question:** [verbatim question text]

**Primary lecture:** BCB L05 — Small Population Biology

**Outline answer:**

- Definition of [concept]: see BCB L05 §Effective population size
- Mechanism: see BCB L05 §Inbreeding depression
- Worked example: [species/case from lecture]
- Critique / management implication: [what the lecture says]

> **Reference scheme:** outline answers point to lecture sections by heading (`§...`), not absolute compendium page numbers. Section headings are stable across rebuilds; page numbers shift whenever `build_compendium` re-runs. Patrick locates sections via the per-module table of contents in the combined compendium.

**Top-tier additions (beyond binder):**

- Independent reading: [direction Patrick could go for wider insight]
- Synthesis hook: [connection to another lecture or wider theme]
- Original thinking prompt: [angle that would show evaluation, not just recall]

**Rubric guidance:**

- Facts/evidence (35%): top tier requires [X core facts] AND [Y less-obvious depth]
- Discussion/analysis (55%): top tier requires [explicit critique / evaluation / synthesis], not just description
- Organisation (10%): expect [structure: intro/body/conclusion or appropriate alternative]
```

## Marking Output Format

For each question:

```
### Q1 — [short-form] — Mark: 68/100 (LEVEL 6 substantial)

**Facts/evidence/principles (35%):** 65/100 — Substantial
- Good: covered [X], [Y], [Z] correctly
- Gap: missed [A]; [B] was misstated
- To push higher: add [specific binder content + what wider insight would help]

**Discussion/analysis/evaluation (55%):** 70/100 — Clear
- Good: integrated [X with Y]; offered evaluation of [Z]
- Gap: argument lacked evidence at [point]
- To push higher: more explicit critique of [thing]; bring in [synthesis hook]

**Organisation (10%):** 72/100 — Very well presented
- Logical structure, appropriate terminology
- Could trim [waffly section]

[short overall comment]
```

Final summary:

```
## Overall — 65% (LEVEL 6 substantial)

Strongest: [Q3 — population genetics]
Weakest: [Q2 — fungal biodiversity, weak on examples]
Top focus for next paper: [1-2 things]
```

## History Log Format (`_history.md`)

```markdown
# Practice paper history

| Date | File | Module | Primary lectures | Status | Mark |
|------|------|--------|------------------|--------|------|
| 2026-05-02 | 2026-05-02-BCB-paper-1.docx | BCB | L03, L05, L09, L14 (essay) | marked | 65% |
| 2026-05-04 | 2026-05-04-ESGC-paper-1.docx | ESGC | L02, L07, L11, L18 (essay) | pending | — |
```

## Edge Cases & Error Handling

- **No prior history**: first paper for a module — pick lectures freely, create `_history.md`
- **All lectures recently used**: allow repeats, prefer least-recently-used
- **Filled docx not found at mark time**: prompt Patrick to confirm path or paste attempt as text
- **Empty answers**: mark question as 0 with note "no attempt"
- **Patrick says "mark it" with multiple unmarked papers**: list them, ask which
- **Patrick attempts only some questions**: mark what's there, flag unattempted

## Dependencies

- `python-docx` (already in project via `pipeline/`)
- Lecture vault `.md` files (already exist)
- Marking criteria PDF (already in `Questions/examples_and_marking/`) — referenced as binder of truth for rubric
- Example question files (already in `Questions/examples_and_marking/`) — referenced as style guide

## Testing Strategy

The skill is a personal-use prompt-driven skill, not a code library, so testing is by demonstration:

1. Generate one BCB paper, verify question style matches samples, verify lecture coverage is reasonable
2. Patrick attempts the paper, marks it
3. Verify marking output: per-rubric breakdown is present and useful, overall mark is reasonable, history log updates
4. Generate one ESGC paper, verify lecture rotation works (different lectures than BCB paper, no repeat from a hypothetical earlier ESGC paper)
5. Iterate skill prompt based on what produced bad questions or unhelpful marking

## Open Questions / Risks

- **Short-form length calibration**: we have no actual short-form examples from past papers. Initial assumption: 150-300 words per answer, 5-10 min each. May need adjustment after first paper.
- **Repeat-lecture threshold**: "prefer fresh, rare repeats allowed" — skill needs a heuristic. Initial proposal: don't repeat any lecture used in the most recent 2 papers per module unless we've used >75% of lectures.
- **Marking calibration**: real Cardiff markers will calibrate against cohort distribution. The skill marks against the rubric in absolute terms, which may run higher or lower than real marks. Treat marks as relative-to-self over time, not absolute predictions.

## Out-of-scope follow-ups (for later)

- Tracking weak topics across papers and biasing future paper generation toward weak areas
- Generating timed-mode versions (real exam timing)
- A separate `/practice-essay-only` variant if Patrick wants more essay reps
- Exporting marked papers to a single revision-tracker `.docx`
