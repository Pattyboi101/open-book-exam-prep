# Open-book question style guide

> Default question-style guide used by the practice-paper skill at
> generation time. A course can override this by placing its own
> `templates/question_style.md` at the course root.

## Voice — research-led, not generic

Open-book exam questions reward synthesis, original thinking, and depth
beyond what's in the lecture. Do **NOT** write generic "Discuss X" or
"Describe Y". Write questions that demand a specific output.

Patterns to use (mix freely; pick the one that fits the lecture content):

- **Research plan:** "Design and justify a research programme to
  investigate [topic from lecture]. Include critique of significance
  of previous work."
- **Advisory document:** "[Stakeholder] has tasked you to formulate an
  advisory document for [problem from lecture]. Evaluate the angles and
  pros/cons of management actions. Illustrate with examples."
- **Priority list:** "Outline a priority list of [topic] in
  [region/context]. Justify with reference to [lecture-specific
  evidence]."
- **Resource allocation:** "[Stakeholder] has [budget X] to spend on
  [intervention from lecture]. Explain with [biological / economic /
  legal / sociological / theoretical] rationale how you'd allocate it."
- **Critique-and-extend:** "Critically evaluate [topic]. Use this
  analysis to highlight key research areas and devise a research plan
  for one."
- **Compare-positions** (humanities flavour): "Compare [position X] and
  [position Y] from [lecture]. Which is more defensible? Justify with
  textual evidence."
- **Source critique** (humanities flavour): "Examine the argument in
  [primary source from lecture]. Identify its strongest claim, its
  weakest claim, and a position it overlooks."

## Targets

| Type | Lecture anchor | Word target | Time |
|------|----------------|-------------|------|
| short-form | 1 lecture | 150-300 | 5-10 min |
| essay | 1-2 lectures | 500-800 | 25-30 min |

## Outline-answer format (for the sidecar `key.md`)

For each question, write an outline answer in this form:

```markdown
## Q[N] — [short-form / essay]

**Question:** [verbatim question text]

**Primary lecture:** [module] [code] — [title]

**Outline answer:**
- [Point 1]: see [module] [code] §[Section heading]
- [Point 2]: see [module] [code] §[Section heading]
- Worked example: [from lecture]
- Critique / implication: [what the lecture says]

**Top-tier additions (beyond binder):**
- Independent reading: [direction the student could go for wider insight]
- Synthesis hook: [connection to another lecture or wider theme]
- Original thinking prompt: [angle that shows evaluation, not recall]

**Rubric guidance:**
[For each criterion in course.yaml: name (weight%): top tier requires X
AND less-obvious depth Y]
```

**Reference scheme:** sections by heading (`§Section name`), NEVER absolute
page numbers — pages shift on rebuild.
