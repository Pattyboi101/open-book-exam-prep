# Open-book question style — Humanities

> Override of the default question-style guide, tailored for
> humanities subjects where exam questions ask the student to take
> and defend a position, not to summarise a mechanism.

## Voice — defended position, not summary

Open-book humanities questions reward the student for advancing a
specific thesis with textual evidence and engaging the strongest
counter-position. Do **NOT** write questions that ask the student to
summarise a thinker's view — open-book exams have the binder for that.

Patterns to use:

- **Defend or refute:** "X argues that [thesis from the lecture].
  Defend or refute X's position. Engage with the strongest objection."
- **Compare-and-commit:** "Compare [position A] and [position B] from
  the lectures. Which is more defensible? Justify with textual
  evidence."
- **Source critique:** "Examine the argument in [primary source from
  the lecture]. Identify its strongest claim, its weakest claim, and a
  position it overlooks."
- **Applied ethics / applied metaphysics:** "Apply [thinker]'s
  framework to [contemporary case]. Where does the framework illuminate
  the case? Where does it strain or fail?"
- **Synthesise across thinkers:** "Build a position on [topic] that
  draws on at least two of [thinker A], [thinker B], [thinker C].
  Address the tensions between their views in your synthesis."
- **Reconstruct-and-evaluate:** "Reconstruct [argument] in premise-
  conclusion form. Evaluate which premise is the most vulnerable to
  attack and why."

## Targets

| Type | Lecture anchor | Word target | Time |
|------|----------------|-------------|------|
| short-form | 1 lecture | 200-400 | 8-12 min |
| essay | 1-2 lectures | 700-1000 | 30-40 min |

(Slightly longer than the STEM defaults — humanities answers need
room for argument structure.)

## Outline-answer format (for the sidecar `key.md`)

```markdown
## Q[N] — [short-form / essay]

**Question:** [verbatim]

**Primary lecture:** [module] [code] — [topic]

**Outline answer:**

- Stake out a position in the opening paragraph (defend / refute /
  partial agreement / sympathetic critique). Don't fence-sit.
- Reconstruction: see [module] [code] §[Section] for the argument's
  structure
- Textual evidence: see [module] [code] §[Section — Key Texts] for
  the specific passage(s)
- Counter-position to engage: see [module] [code]
  §[Section — Counter-positions]
- Synthesis hook (essay only): connection to [other lecture] —
  see [code] §[Section]

**Top-tier additions (beyond binder):**
- Independent reading: [direction the student could go]
- Position the lecture overlooks: [what's not addressed in the
  binder; offers originality marks]

**Rubric guidance:**
[Per criterion from course.yaml: name (weight%): top tier requires X
AND less-obvious depth Y]
```

**Reference scheme:** sections by heading (`§Section name`), NEVER
absolute page numbers — pages shift on rebuild.
