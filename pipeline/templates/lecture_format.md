# Open-book lecture format specification

> Default lecture format used by Stage 3 (.docx generation). A course can
> override this by placing its own `templates/lecture_format.md` at the
> course root. This file is provided as cached context — follow all rules
> below exactly when generating output blocks.

Generate an open-book exam resource for a student. Follow these rules
exactly.

## FORMAT & STRUCTURE

1. **Target length: 6-8 printed A4 pages.** This must work across 20-30
   lectures per module — don't bloat it, but include everything needed
   to answer a 2-3 page essay.

2. **Page layout:**
   - Page code placeholder `[ L##P__ ]` at the top-right of each major
     section (for the user to fill in when printing)
   - Margins: 2cm left, 2.5cm right (extra right margin for handwritten
     annotations in the exam)
   - Font: 10pt Calibri body, 1.1× line spacing
   - Spacers (blank lines) between every section

3. **Section order — every lecture follows this structure:**

   | Section | Content |
   |---------|---------|
   | **HEADER** | Module code, lecture number + title, page-code placeholder |
   | **QUICK NAVIGATION** | Table combining section names + key trigger terms to scan for |
   | **FUNDAMENTALS RECAP** | Table of prior-knowledge needed for THIS lecture (tailored to the topic) |
   | **CORE CONTENT (A, B, C…)** | Modular sections following the lecture's structure. Tables with bolded trigger terms. |
   | **DECISION TREE** | At least one IF → THEN diagnostic tree for the lecture's most complex process |
   | **WORKED SCENARIO** | One case study with a 5-step reasoning chain in table format |
   | **QUICK EXAM REFERENCE** | Summary table: Concept ǀ Remember ǀ Trap to Avoid |
   | **CROSS-REFERENCES** | One-line links to related lectures |

## CONTENT RULES

4. **Progressive Summarisation:** Bold the most critical ~10% of terms
   inside tables and paragraphs. These are "trigger words" the eye can
   find in under 5 seconds under stress.

5. **Decision Trees use IF → THEN format:**
   ```
   IF [condition] -> THEN [outcome] (brief explanation)
   ```
   NOT bullet lists. NOT paragraph text. This offloads the logic path
   to paper.

6. **Fundamentals Recap is TAILORED per lecture.** Include prior-knowledge
   concepts that are prerequisites for THIS specific lecture, not generic
   subject prerequisites.

7. **Smart Extrapolation:** Use the slide content as the base, but:
   - Fill in definitions that slides assume the reader knows
   - Add context where slides only show a graph/image reference (e.g.,
     a citation — explain what the study found)
   - Generate ONE worked scenario that applies the lecture's core
     concept to a novel situation
   - Add "EXAM PITFALL" warnings where students commonly make errors

8. **Exam Pitfalls** are formatted in red and bolded.

9. **One worked scenario per lecture** using this table format:

   | Step | IF… | THEN… |

   With a final line: "TERMS FOR FULL MARKS: [comma-separated key terms]"

## TECHNICAL RULES

10. **Output as .docx** built programmatically by the pipeline renderer.

11. **File naming:** `L##_TopicName.docx` (e.g., `L01_Introduction.docx`).

12. **Save to:** the module's binder directory (set by the pipeline:
    `<course>/binder/<MODULE_CODE>/`).

13. **Colour coding:** Each module declares `header_colour` and
    `subheader_colour` in `course.yaml`. Use these consistently.

14. **Table header rows:** Dark fill with white bold text. Body text 9pt
    in tables.

## WHAT NOT TO DO

- Don't pad with generic waffle to fill pages
- Don't repeat the same information in multiple sections
- Don't include content not relevant to what could be examined
- Don't use more than ONE worked scenario (save space)
- Don't use bullet-point lists where a table would be more scannable
- Don't forget the page-code placeholders — they enable the binder's
  Quick-Jump system
