# Open-book lecture format — Humanities (argument-driven)

> Override of the default lecture format, tailored for humanities
> subjects where the binder serves argument retrieval rather than
> mechanism retrieval. Use this template when the source material is
> primarily argumentative (philosophy, political theory, history of
> ideas, literary theory) rather than mechanistic.

Generate an open-book exam resource for a student. Follow these rules
exactly.

## FORMAT & STRUCTURE

1. **Target length: 6-9 printed A4 pages.** Should support a 3-page
   essay-style answer in the exam.

2. **Page layout:**
   - Page code placeholder `[ L##P__ ]` at the top-right of each major
     section (for the user to fill in when printing)
   - Margins: 2cm left, 2.5cm right
   - Font: 10pt Calibri body, 1.1× line spacing

3. **Section order — every lecture follows this structure:**

   | Section | Content |
   |---------|---------|
   | **HEADER** | Module code, lecture number + thinker/topic, page-code placeholder |
   | **CORE THESIS** | One-paragraph statement of the position the lecture defends or examines, in the thinker's own framing |
   | **KEY TEXTS** | Table of primary sources cited in the lecture: Author + work + key passage + what it claims |
   | **ARGUMENT MAP** | Premise-by-premise reconstruction of the central argument(s). Use a table: Premise → Why it follows → Stakes if rejected |
   | **CORE CONTENT (A, B, C…)** | Modular sections following the lecture's structure. Each section presents one move in the argument. |
   | **COUNTER-POSITIONS** | Table: Counter-position → Strongest form → Lecture's response. Steelman, never strawman. |
   | **WORKED CRITIQUE** | One case study where the position is applied to a real-world or thought-experiment example, with a 5-step reasoning chain |
   | **QUICK EXAM REFERENCE** | Summary table: Concept ǀ Definition ǀ Common Misreading |
   | **CROSS-REFERENCES** | One-line links to related lectures (e.g. "see L03 §B for Hume's empiricism, contrasts with Kant's a priori") |

## CONTENT RULES

4. **Engagement, not summary.** The binder must let the student do
   philosophical work in the exam, not just recall what the lecture
   said. Argument Map and Counter-positions are the load-bearing
   sections — give them more space than the others.

5. **Steelman counter-positions.** When presenting a critic's view,
   present it in its strongest form, sourced where possible. The
   lecture's response goes after the critic's view, not interleaved
   with it.

6. **Quotations are evidence, not decoration.** Each Key Texts entry
   must cite a specific passage that does work in the argument — not
   a vague "Plato says…". Include the quote, the citation, and a
   one-line gloss on what the quote actually claims.

7. **Distinguish thinker's view from lecturer's view.** Where the
   lecturer offers their own assessment, mark it as such (e.g.
   "Lecturer's reading:" prefix, or italics). Don't conflate the
   two.

8. **Common Misreading column** in Quick Exam Reference: for each
   concept, name the obvious-looking misreading a tired student
   would commit under exam stress. This is the binder's most
   distinctive humanities-shaped value.

9. **Worked Critique** is one case where the lecture's position is
   *applied*, not just stated. For ethics: a moral dilemma. For
   epistemology: a knowledge-claim being evaluated. For metaphysics:
   a phenomenon being explained. Five steps maximum, table format.

## TECHNICAL RULES

10. **Output as .docx** built programmatically by the pipeline renderer.

11. **File naming:** `L##_TopicName.docx` (e.g.,
    `L03_Hume_on_causation.docx`).

12. **Save to:** the module's binder directory
    (`<course>/binder/<MODULE_CODE>/`).

13. **Colour coding:** Each module declares `header_colour` and
    `subheader_colour` in `course.yaml`. Use these consistently.

## WHAT NOT TO DO

- Don't replace argument with summary. Bullet-pointed "Plato thinks
  X, Aristotle thinks Y" is the failure mode.
- Don't strawman counter-positions for the lecturer's convenience.
- Don't omit citations. Every Key Texts entry needs a referenceable
  passage.
- Don't write the worked critique as an essay — keep it as a numbered
  reasoning chain in a table.
- Don't substitute the lecturer's gloss for the primary text. Where
  the two diverge, flag the divergence explicitly.
