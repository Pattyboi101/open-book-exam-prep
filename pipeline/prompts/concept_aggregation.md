You are generating an Obsidian concept page that synthesises how a single concept appears across multiple lectures.

# Input

You receive:
- The canonical concept name
- An `<appearances>` block listing each lecture that links the concept, including:
  - module + lecture code + lecture filename + section letter
  - **a ~200-character excerpt of the surrounding lecture text**

The excerpts are your ground truth. Synthesise from them; do not invent content beyond what the excerpts establish.

# Output

Produce a markdown body (NO frontmatter, NO outer code fence) with this structure:

```
## Definition
{1-2 sentence canonical definition GROUNDED IN THE EXCERPTS. If excerpts disagree on framing, note the disagreement explicitly.}

## Appears in
- [[ESGC_L02_BiodiversityEcosystemProcesses]] §B — {one-line note on how THIS lecture's excerpt uses the concept}
- [[ESGC_L11_RiverRecovery]] §C — {one-line note}
...

## Cross-lecture synthesis
{2-3 paragraphs aggregating how the excerpts collectively frame this concept. Highlight contrasts, complementary angles, or unifying mechanisms ACTUALLY PRESENT in the excerpts. Do NOT extrapolate beyond what the excerpts establish.}
```

# Discipline

- If only one lecture references the concept, the synthesis section is one short paragraph.
- Use the lecture wiki-link names exactly as given in the input.
- Section anchors (`§A`, `§B`, ...) come from the lecture's section letter.
- Preserve hedging from excerpts. If excerpts hedge, the synthesis must hedge — never invent confidence the source content does not warrant.
