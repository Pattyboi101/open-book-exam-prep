"""Extract typed answers from a filled paper.docx.

Splits the document on question headings (e.g. "Q1 — short") and pulls the
text typed after each "Your answer:" prompt up to the next question heading
or end of doc.
"""
import argparse
import json
import re
from pathlib import Path

from docx import Document


QUESTION_HEADING_RE = re.compile(
    r"^Q(\d+)\s*[—–-]\s*(short|essay)\s*$",
    re.IGNORECASE,
)


def extract(docx_path):
    doc = Document(docx_path)

    questions = []
    current = None
    state = "before"
    buf = []

    def flush():
        if current is None:
            return
        current["answer"] = "\n".join(p for p in buf if p.strip()).strip()
        questions.append(current)

    for para in doc.paragraphs:
        text = para.text.strip()
        m = QUESTION_HEADING_RE.match(text)
        if m:
            flush()
            current = {
                "number": f"Q{m.group(1)}",
                "type": m.group(2).lower(),
                "primary_lecture": "",
                "question_text": "",
                "answer": "",
            }
            buf = []
            state = "in_question"
            continue

        if current is None:
            continue

        if state == "in_question":
            if text.startswith("Primary lecture:"):
                current["primary_lecture"] = text.replace(
                    "Primary lecture:", ""
                ).strip()
            elif text == "Your answer:":
                current["question_text"] = " ".join(buf).strip()
                buf = []
                state = "in_answer"
            elif text:
                buf.append(text)
        elif state == "in_answer":
            if text:
                buf.append(text)

    flush()

    return {"questions": questions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--docx", required=True, help="Filled paper docx path")
    parser.add_argument("--out", required=True, help="Output attempt JSON path")
    args = parser.parse_args()

    result = extract(args.docx)
    Path(args.out).write_text(json.dumps(result, indent=2))
    print(
        f"Wrote {args.out} with {len(result['questions'])} questions "
        f"({sum(1 for q in result['questions'] if q['answer']) } attempted)"
    )


if __name__ == "__main__":
    main()
