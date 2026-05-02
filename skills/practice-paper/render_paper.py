"""Render a JSON paper spec to a .docx file with answer space."""
import argparse
import json
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt


def render(spec, out_path):
    doc = Document()

    title = doc.add_heading(spec["title"], level=0)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_run = meta.add_run(f"Module: {spec['module']}    Date: {spec['date']}")
    meta_run.italic = True

    instructions = doc.add_paragraph(
        'Open-book exam practice. Type your answers in the space provided '
        'after each question. Save the file in place. When done, return to '
        'the chat and say "mark it".'
    )
    instructions.paragraph_format.space_after = Pt(12)

    doc.add_page_break()

    questions = spec["questions"]
    for i, q in enumerate(questions):
        heading_text = f"{q['number']} — {q['type']}"
        doc.add_heading(heading_text, level=1)

        meta_p = doc.add_paragraph()
        run = meta_p.add_run(f"Primary lecture: {q['primary_lecture']}")
        run.italic = True
        run.font.size = Pt(10)

        doc.add_paragraph(q["text"])

        answer_h = doc.add_paragraph()
        answer_run = answer_h.add_run("Your answer:")
        answer_run.bold = True

        blank_count = 10 if q["type"] == "short" else 25
        for _ in range(blank_count):
            doc.add_paragraph("")

        if i < len(questions) - 1:
            doc.add_page_break()

    doc.save(out_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", required=True, help="Paper spec JSON path")
    parser.add_argument("--out", required=True, help="Output .docx path")
    args = parser.parse_args()

    spec = json.loads(Path(args.json).read_text())
    render(spec, args.out)
    print(f"Wrote {args.out} ({len(spec['questions'])} questions)")


if __name__ == "__main__":
    main()
