"""Extract slide text from a PPTX file. Run as: python pipeline/extract_pptx.py <path>"""
import sys
from pathlib import Path
from pptx import Presentation
from pptx.util import Pt

def extract_pptx(path: str) -> str:
    prs = Presentation(path)
    slides = []
    for i, slide in enumerate(prs.slides, 1):
        parts = [f"--- Slide {i} ---"]
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    text = para.text.strip()
                    if text:
                        parts.append(text)
        if len(parts) > 1:
            slides.append("\n".join(parts))
    return "\n\n".join(slides)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python pipeline/extract_pptx.py <path.pptx>")
        sys.exit(1)
    print(extract_pptx(sys.argv[1]))
