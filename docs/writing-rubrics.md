# Writing your `course.yaml` rubric

This page covers the `rubric:` block of `course.yaml`. It's the key
piece of configuration the practice-paper skill uses to mark your
attempts.

## Minimum viable rubric

```yaml
rubric:
  scale: 100
  criteria:
    - name: "Accuracy"
      weight: 60
      descriptor: "Coverage of the lecture's content."
    - name: "Discussion"
      weight: 40
      descriptor: "Going beyond recall — critique, comparison, evaluation."
```

That's it. No bands; numeric marks only. Two criteria summing to 100.

## Full schema

```yaml
rubric:
  scale: 100             # max mark; default 100
  bands:                 # optional; if present, marks are classified
    - { name: "First",          min: 70 }
    - { name: "Upper Second",   min: 60 }
    - { name: "Lower Second",   min: 50 }
    - { name: "Third",          min: 40 }
    - { name: "Fail",           min: 0  }
  criteria:              # required, ≥1 entry, weights must sum to scale
    - name: "<criterion name shown in marking output>"
      weight: <number; weights across all criteria sum to scale>
      descriptor: |
        <multi-line description of what this criterion is asking for —
        this becomes part of the marker's prompt>
```

## Validation rules

The loader (`pipeline/course.py`) enforces:

- `criteria` non-empty
- Each criterion has a non-empty `name`, a non-negative `weight`, and
  a non-empty `descriptor`
- Weights sum to `scale` (within a small floating-point tolerance)
- If `bands` is present, every band has a non-empty `name` and a
  numeric `min`

If any of these fail, `load_course()` raises `CourseConfigError` with
a message naming the offending field.

## Choosing weights

Pick weights that reflect your university's actual rubric. Some
common patterns:

- **UK undergraduate, mechanism-heavy** (the default in `pipeline/templates/`):
  35% facts/evidence + 55% discussion/analysis + 10% organisation
- **Humanities, argument-driven**:
  50% argument quality + 30% textual evidence + 20% originality
- **Quantitative, problem-solving**:
  50% method correctness + 30% calculation accuracy + 20% interpretation
- **Law, case-based**:
  30% issue identification + 40% legal reasoning + 30% application

If you're not sure what your university uses, ask your lecturer or
look at past papers' marking schemes. Your own approximation will be
better than no rubric — the skill's marks are relative-to-self over
time, not absolute.

## Choosing bands

`bands` are optional but recommended. They give the marking output a
human-readable label alongside the numeric mark.

```yaml
bands:
  - { name: "First",          min: 70 }
  - { name: "Upper Second",   min: 60 }
  - { name: "Lower Second",   min: 50 }
  - { name: "Third",          min: 40 }
  - { name: "Fail",           min: 0  }
```

The skill maps each numeric mark to the band whose `min` it meets or
exceeds. Bands must cover the full range from 0 to `scale`.

If your university uses a non-100 scale (e.g. /20 in some European
systems), set `scale` accordingly and adjust band thresholds to match.

## Writing good descriptors

The descriptor for each criterion is what the marker (Claude) reads
when it scores an attempt against that criterion. The clearer the
descriptor, the more useful the mark. Aim for ~50-150 words per
criterion.

**Good descriptor:**

```yaml
- name: "Argument quality"
  weight: 50
  descriptor: |
    Validity of the argument. Logical structure of premises and
    conclusion. Clarity of distinctions between positions. Engagement
    with counter-positions in their strongest form, not strawman
    versions.
```

**Bad descriptor:**

```yaml
- name: "Argument quality"
  weight: 50
  descriptor: "Quality of argument."
```

The good descriptor names specific things to look for; the bad one
asks the marker to invent its own standards.

## Worked example: STEM vs humanities rubric

The two demos in `examples/` ship contrasting rubrics that show how
the same skill produces appropriate marks for different subjects.

**STEM (`examples/stem-marine-biology/course.yaml`):**

```yaml
rubric:
  criteria:
    - name: "Mechanism, evidence, examples"
      weight: 35
      descriptor: |
        Accuracy and depth of the underlying mechanism. Use of named
        organisms, named studies, named processes drawn from the
        lecture material.
    - name: "Discussion, analysis, evaluation"
      weight: 55
      descriptor: |
        Going beyond recall: critique of methods, comparison of
        explanations, weighing of management actions, identification
        of where the lecture's framing is uncertain or contested.
    - name: "Organisation"
      weight: 10
      descriptor: |
        Logical structure — clear introduction framing the question,
        body that follows the line of argument, conclusion that
        commits to a position.
```

**Humanities (`examples/humanities-philosophy/course.yaml`):**

```yaml
rubric:
  criteria:
    - name: "Argument quality"
      weight: 50
      descriptor: |
        Validity of the argument. Logical structure. Engagement with
        counter-positions on their strongest form.
    - name: "Textual evidence and use of sources"
      weight: 30
      descriptor: |
        Accurate reference to primary texts. Use of secondary sources
        to clarify or contest the primary text.
    - name: "Originality and synthesis"
      weight: 20
      descriptor: |
        Identifies a position the lecture overlooks. Synthesises across
        thinkers. Develops a stance the student is willing to defend.
```

The diff is exactly what makes the framework genuinely cross-subject:
each rubric matches what its discipline actually asks for, the skill
adapts marking accordingly, and the rubric lives alongside the course
content rather than in the tool itself.

## When to update the rubric

Edit `course.yaml` and re-run the practice-paper skill in mark mode.
No re-extraction or re-binder-build needed; the rubric is read fresh
each time the skill marks an attempt.

If you change criterion *names*, existing key.md sidecars (which
reference the old criterion names in their "rubric guidance" blocks)
will be slightly out of date for already-generated papers. New papers
will pick up the new names.
