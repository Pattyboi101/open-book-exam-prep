"""Build the per-module combined open-book compendium .docx + .pdf files.

For each module declared in the course's ``course.yaml``, produces a single
compendium with:
  - Title page (module title, code, lecture count)
  - Static Table of Contents (right-aligned page numbers, dotted leaders)
  - All lectures, each starting on a new page with a Heading 1 anchor
  - Page-number footer "Page X of Y"

The TOC page numbers are computed via a two-pass build: pass 1 renders a
placeholder, LibreOffice converts to PDF, pdftotext extracts the page each
lecture starts on, pass 2 writes the real numbers.

Usage:
    python -m pipeline.build_compendium --course <path>
    python -m pipeline.build_compendium --course <path> --skip-pdf
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor
from docxcompose.composer import Composer

from pipeline.course import CourseConfig, ModuleConfig, load_course


def _fld(parent, instr_text: str) -> None:
    a = OxmlElement("w:fldChar"); a.set(qn("w:fldCharType"), "begin")
    b = OxmlElement("w:instrText"); b.set(qn("xml:space"), "preserve"); b.text = instr_text
    c = OxmlElement("w:fldChar"); c.set(qn("w:fldCharType"), "end")
    parent.append(a); parent.append(b); parent.append(c)


def _add_page_field(p):  _fld(p.add_run()._r, "PAGE")
def _add_total_pages_field(p):  _fld(p.add_run()._r, "NUMPAGES")


def _add_page_break(p) -> None:
    run = p.add_run()
    br = OxmlElement("w:br"); br.set(qn("w:type"), "page")
    run._r.append(br)


def _parse_lecture_files(src_dir: Path) -> list[tuple[str, str, Path]]:
    files = sorted(src_dir.glob("*.docx"))
    files.sort(key=lambda f: int(re.match(r"^L(\d{2})_", f.name).group(1)) if re.match(r"^L\d{2}_", f.name) else 999)
    out: list[tuple[str, str, Path]] = []
    for f in files:
        m = re.match(r"^L(\d{2})_(.+)\.docx$", f.name)
        if m:
            out.append((f"L{m.group(1)}", m.group(2).replace("_", " "), f))
    return out


def _make_anchor_doc(code: str, title: str, colour_hex: str) -> Document:
    d = Document()
    s = d.sections[0]
    s.top_margin = Inches(0.7); s.bottom_margin = Inches(0.7)
    s.left_margin = Inches(0.7); s.right_margin = Inches(0.7)
    _add_page_break(d.add_paragraph())
    p = d.add_paragraph(); p.style = d.styles["Heading 1"]
    run = p.add_run(f"{code} — {title}")
    run.bold = True; run.font.size = Pt(20)
    run.font.color.rgb = RGBColor.from_string(colour_hex)
    return d


def _build(module_cfg: ModuleConfig, course: CourseConfig, lecture_pages_map: dict[str, int] | None = None) -> Path:
    src_dir = course.module_binder_dir(module_cfg.code)
    out_dir = course.combined_binder_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{module_cfg.code}_Open_Book_Compendium.docx"

    lectures = _parse_lecture_files(src_dir)

    front = Document()
    s = front.sections[0]
    s.top_margin = Inches(0.7); s.bottom_margin = Inches(0.7)
    s.left_margin = Inches(0.7); s.right_margin = Inches(0.7)

    fp = s.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fp.add_run("Page "); _add_page_field(fp)
    fp.add_run(" of "); _add_total_pages_field(fp)

    colour_hex = module_cfg.header_colour.lstrip("#").upper()
    subtitle_bits = [module_cfg.full_code, "Open Book Exam Compendium"]
    subtitle = " — ".join(b for b in subtitle_bits if b)

    # Title page
    for _ in range(6):
        front.add_paragraph()
    tp = front.add_paragraph(); tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = tp.add_run(module_cfg.display_name); r.bold = True; r.font.size = Pt(28)
    r.font.color.rgb = RGBColor.from_string(colour_hex)
    sp = front.add_paragraph(); sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rs = sp.add_run(subtitle); rs.font.size = Pt(16); rs.italic = True
    front.add_paragraph()
    cp = front.add_paragraph(); cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rc = cp.add_run(module_cfg.code); rc.bold = True; rc.font.size = Pt(22)
    rc.font.color.rgb = RGBColor.from_string(colour_hex)
    for _ in range(2):
        front.add_paragraph()
    sg = front.add_paragraph(); sg.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rg = sg.add_run(f"{len(lectures)} lectures · open-book reference compendium")
    rg.italic = True; rg.font.size = Pt(11)

    _add_page_break(front.add_paragraph())

    # Table of Contents
    th = front.add_paragraph(); rt = th.add_run("Table of Contents")
    rt.bold = True; rt.font.size = Pt(22)
    rt.font.color.rgb = RGBColor.from_string(colour_hex)
    front.add_paragraph()

    for code, title, _ in lectures:
        line = front.add_paragraph()
        if lecture_pages_map:
            pf = line.paragraph_format
            pf.tab_stops.add_tab_stop(Cm(17), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        rci = line.add_run(f"{code}    "); rci.bold = True
        rci.font.color.rgb = RGBColor.from_string(colour_hex); rci.font.size = Pt(11)
        line.add_run(title).font.size = Pt(11)
        if lecture_pages_map:
            line.add_run("\t").font.size = Pt(11)
            line.add_run(str(lecture_pages_map.get(code, "?"))).font.size = Pt(11)

    front_path = out_path.with_suffix(".front.docx")
    front.save(front_path)

    composer = Composer(Document(front_path))
    for code, title, src in lectures:
        anchor = _make_anchor_doc(code, title, colour_hex)
        ap = out_path.with_suffix(f".anchor_{code}.docx")
        anchor.save(ap)
        composer.append(Document(ap))
        ap.unlink()
        composer.append(Document(src))

    composer.save(out_path)
    front_path.unlink()
    return out_path


def _get_lecture_page_map(docx_path: Path) -> dict[str, int]:
    subprocess.run(
        ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", "/tmp", str(docx_path)],
        capture_output=True, check=True,
    )
    pdf = Path("/tmp") / (docx_path.stem + ".pdf")
    txt = Path("/tmp") / (docx_path.stem + ".txt")
    subprocess.run(["pdftotext", "-layout", str(pdf), str(txt)], check=True)
    pages = txt.read_text().split("\f")
    pmap: dict[str, int] = {}
    for i, ptxt in enumerate(pages, 1):
        lines = [l.strip() for l in ptxt.split("\n") if l.strip()]
        if not lines:
            continue
        m = re.match(r"^(L\d{2})\s+[—-]\s+(.+?)$", lines[0])
        if m and m.group(1) not in pmap:
            pmap[m.group(1)] = i
    return pmap


def build_all(course: CourseConfig, render_pdf: bool = True) -> None:
    """Two-pass build per module: pass 1 placeholder TOC → render PDF →
    extract page numbers → pass 2 with real pages."""
    out_dir = course.combined_binder_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    for module_cfg in course.modules:
        if not course.module_binder_dir(module_cfg.code).exists():
            print(f"  skip {module_cfg.code}: no binder yet at {course.module_binder_dir(module_cfg.code)}")
            continue
        print(f"=== {module_cfg.code} pass 1 (placeholder TOC) ===")
        out_path = _build(module_cfg, course, lecture_pages_map=None)
        try:
            pages = _get_lecture_page_map(out_path)
        except (FileNotFoundError, subprocess.CalledProcessError) as e:
            print(f"  WARN: could not render PDF for page map ({e}); writing single-pass docx without page numbers")
            continue
        print(f"  page map: {len(pages)} entries")
        print(f"=== {module_cfg.code} pass 2 (real page numbers) ===")
        _build(module_cfg, course, lecture_pages_map=pages)
        if render_pdf:
            try:
                subprocess.run(
                    ["libreoffice", "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(out_path)],
                    capture_output=True, check=True,
                )
                print(f"  → {out_path.name} + .pdf")
            except (FileNotFoundError, subprocess.CalledProcessError) as e:
                print(f"  WARN: PDF render failed ({e}); .docx is still produced")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course", required=True, help="Path to course directory or course.yaml")
    parser.add_argument("--skip-pdf", action="store_true", help="Skip the final docx → PDF render pass")
    args = parser.parse_args()

    course = load_course(args.course)
    build_all(course, render_pdf=not args.skip_pdf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
