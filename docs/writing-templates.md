# Writing your own templates

The framework has three template files. Each can be overridden per
course by placing a file with the same name in `<course>/templates/`.
If a file is absent in the course's templates dir, the pipeline falls
back to the default in `pipeline/templates/`.

## `lecture_format.md` — the binder format

Used by Stage 3 (.docx generation). This is the load-bearing template:
it tells Claude what shape each lecture's binder page should take.

The default (`pipeline/templates/lecture_format.md`) is STEM-mechanism-
flavoured: Quick Navigation → Fundamentals Recap → modular Core Content
→ Decision Tree → Worked Scenario → Quick Exam Reference →
Cross-References. It works well for biology, chemistry, physics,
engineering, and other mechanism-heavy disciplines.

### When to write your own

- Your discipline is argument-driven (philosophy, political theory,
  some literary studies). The default treats material as mechanisms;
  you want it treated as arguments to be reconstructed and contested.
  See `examples/humanities-philosophy/templates/lecture_format.md` for
  a worked humanities format.
- Your discipline is case-based (law, medicine, business). You want
  sections like Case Facts → Holding → Reasoning → Distinguishing
  Cases → Application Hooks.
- Your discipline is theorem-proof-driven (pure mathematics, formal
  logic). You want sections like Definitions → Theorems → Proof
  Strategies → Counter-examples → Common Errors.

### What a `lecture_format.md` must contain

The pipeline doesn't enforce any specific section list — Stage 3 just
hands the template to Claude as cached context. But for the binder to
work as a fast-retrieval reference, the template should specify:

1. **Section order** — what each lecture's binder page looks like,
   end-to-end. Specify it concretely. "Some sections" doesn't work.
2. **Format and structural rules** — page layout, font expectations,
   bolding conventions, where page-code placeholders go.
3. **Content rules** — what kind of content each section gets. Tables
   vs. prose vs. numbered chains. Worked examples vs. summaries.
4. **What NOT to do** — explicit anti-patterns. The default forbids
   bullet lists where tables would be more scannable, padding to fill
   pages, etc.

### Stable section anchors

Cross-references depend on a stable section letter scheme: `### A.`,
`### B.`, `### C.`, … — single capital letters at heading-3 level.
The default templates use this; if you write a custom format, **keep
the letter scheme** unless you're willing to update Stage 5
(`pipeline/validator.py`) to recognise yours.

### Worked example: the humanities override

`examples/humanities-philosophy/templates/lecture_format.md` ships as
a complete custom template. It replaces:

- Quick Navigation → **Core Thesis** (one-paragraph statement of position)
- Fundamentals Recap → **Key Texts** (table of primary sources cited)
- Decision Tree → **Argument Map** (premise-by-premise reconstruction)
- Worked Scenario → **Worked Critique** (apply the position to a case)

…and adds a **Counter-positions** section unique to humanities
material. Use it as a reference if your discipline has a similar
argument-driven shape.

## `question_style.md` — practice-paper question patterns

Used by the practice-paper skill at generation time. Defines the voice
of mock exam questions and the outline-answer format.

### When to write your own

- Your university's open-book exams use a specific question genre the
  default doesn't capture (e.g. legal-issue-spotters, medical-clinical-
  reasoning, applied-mathematical-modelling).
- Your exams use a different short-form/essay structure (e.g.
  multiple-choice + structured-data-analysis, instead of short-form +
  essay).

### What it must contain

- **Voice patterns** — concrete templates like
  "Design and justify a research programme to investigate [topic]" so
  Claude picks the right question shape. Six to ten patterns is
  usually enough.
- **Per-type targets** — word target and time target for each question
  type. The skill uses these to size the rendered docx's answer space
  and to inform question depth.
- **Outline-answer format** — what the sidecar `key.md` should look
  like for each question (the user reads this *after* they attempt
  the paper). Be specific about reference scheme (section headings,
  not page numbers).

`examples/humanities-philosophy/templates/question_style.md` is a
worked override with humanities-specific voice patterns.

## `rubric_prompt.md` — marking scaffold

Used by the practice-paper skill at marking time. The scaffold + the
course's `rubric.criteria` from `course.yaml` together produce the
marker's instruction.

### When to write your own

Most courses can skip this — the default scaffold reads the rubric
from `course.yaml` and produces a generic per-criterion breakdown that
works for any rubric.

Write your own when:

- Your rubric has criteria that need special handling (e.g. a
  "use of statistics" criterion that needs the marker to evaluate
  technical correctness, not just whether stats are mentioned).
- Your university uses a specific mark-band vocabulary the default
  doesn't capture (e.g. specific UK Level-6 mark points, US
  letter-grade conventions, IB grade descriptors).
- You want different output structure for the marking report.

### Resolution

The skill loads the rubric_prompt.md template, substitutes in the
course's `rubric.criteria`, `rubric.scale`, and `rubric.bands`, and
hands the result to Claude as the marking instruction. Substitution is
done in-conversation by Claude reading the template — no formal
template engine. Keep it readable.

## Validating a custom template

There's no automated validator for templates beyond the pipeline run
itself. The fastest validation loop:

1. Drop your template into `<course>/templates/<name>.md`
2. Run a single-module pipeline pass on a small course:
   `python -m pipeline.run --course <course> --module <CODE> --skip-verify`
3. Check the generated `.docx` files in `<course>/binder/<MODULE>/`
   against your expectations
4. Iterate

For practice-paper templates (question_style, rubric_prompt), test by
running the skill against an existing course end-to-end and reading
the output.
