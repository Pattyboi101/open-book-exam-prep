import zipfile
from pathlib import Path

from pipeline.docx_writer import DocxWriter
from pipeline.validator import (
    extract_cross_refs_from_docx,
    parse_section_letters_from_md,
    validate_cross_refs,
)


def test_extract_cross_refs_finds_anchored_references(tmp_path):
    out = tmp_path / "L01.docx"
    w = DocxWriter("#228B22", "#006400")
    w.add_paragraph('Cross-reference: see L05 §B "Decomposition cascades"')
    w.add_paragraph('Also see L07 §A "Land use drivers"')
    w.save(out)
    refs = extract_cross_refs_from_docx(out)
    assert ("L05", "B", "Decomposition cascades") in refs
    assert ("L07", "A", "Land use drivers") in refs


def test_parse_section_letters_finds_section_headings():
    md = "# Title\n\n### A. Drivers\n\nbody\n\n### B. Effects\n\nbody"
    letters = parse_section_letters_from_md(md)
    assert letters == {"A", "B"}


def test_validate_cross_refs_flags_missing_lecture(tmp_path):
    # Build a vault with L01 only
    vault = tmp_path / "vault"
    vault.mkdir()
    (vault / "ESGC_L01_x.md").write_text("---\nmodule: ESGC\nlecture_code: L01\n---\n### A. Intro\nbody")
    # A docx claiming reference to L05 (which doesn't exist)
    out = tmp_path / "ESGC_Open_Book"
    out.mkdir()
    docx_path = out / "L01.docx"
    w = DocxWriter("#228B22", "#006400")
    w.add_paragraph('see L05 §A "Missing"')
    w.save(docx_path)
    issues = validate_cross_refs(docx_dir=out, vault_lectures_dir=vault, module="ESGC")
    assert any("L05" in i for i in issues)
