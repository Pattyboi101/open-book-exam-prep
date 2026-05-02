# Marking instruction (parameterized)

> Default marking-prompt scaffold used by the practice-paper skill at
> mark time. The skill loads this file plus the course's `rubric` block
> from `course.yaml` and produces a complete marking instruction by
> substituting in the rubric's criteria, weights, scale, and bands.
> A course can override this by placing its own `templates/rubric_prompt.md`
> at the course root.

You are marking an open-book exam attempt against the course's rubric.

**Scale:** mark out of `{rubric.scale}` (default 100).

**Bands** (if `rubric.bands` is defined): each numeric mark maps to the
band whose `min` it meets or exceeds. If no bands are defined, output
numeric marks only with no band labels.

**Criteria:** for each criterion in `rubric.criteria`, score the answer
against that criterion's `descriptor`, weighted by its `weight`. Weights
sum to `rubric.scale`.

## Per-question output format

For each question, output a block in this form:

```markdown
### Q[N] — [type] — Mark: [weighted_total]/[scale] [— band_label, if bands defined]

**[Criterion 1 name] ([criterion 1 weight]%):** [score]/[scale] [— band, if bands]
- Good: [what they did well, mapped to the criterion's descriptor]
- Gap: [what was missing or weak]
- To push higher: [specific step that would lift the next attempt]

[repeat for each criterion in course.yaml `rubric.criteria`]

[1-2 sentence overall comment summarising this question]
```

**Weighted total:**
```
weighted_total = round(
  (score_1 * weight_1 + score_2 * weight_2 + … ) / sum_of_weights
)
```

If a question has no attempt at all, mark `0/[scale]` with note
"no attempt"; do not penalise other questions.

## Final summary

After marking all questions, output:

```markdown
## Overall — [overall_mark]% [— band_label]

**Strongest:** Q[X] — [why]
**Weakest:** Q[Y] — [why]
**Top focus for next paper:** [1-2 specific things]
```

Where `overall_mark` is the unweighted mean of the per-question
weighted totals (each question counts equally).

## Important conventions

- **Be specific:** "Could be sharper at Y" beats "Discussion is weak."
- **Map evidence to descriptors:** when you say a criterion is satisfied
  or not, refer back to that criterion's descriptor in `course.yaml`.
- **Calibrate to absolute rubric, not cohort:** real examiners often
  mark relative to the cohort distribution. The skill marks against
  the rubric in absolute terms. Treat marks as relative-to-self over
  time, not absolute predictions of real-exam outcomes.
