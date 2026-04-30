import zipfile
from pipeline.docx_writer import DocxWriter

def test_writes_valid_zip(tmp_path):
    out = tmp_path / "test.docx"
    w = DocxWriter(header_colour="#228B22", subheader_colour="#006400")
    w.add_heading("Test heading", level=1)
    w.add_paragraph("Body text")
    w.save(out)
    assert out.exists()
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        assert "[Content_Types].xml" in names
        assert "word/document.xml" in names
        assert "word/styles.xml" in names
        body = z.read("word/document.xml").decode()
        assert "Test heading" in body
        assert "Body text" in body

def test_table_renders_with_header_row(tmp_path):
    out = tmp_path / "table.docx"
    w = DocxWriter(header_colour="#228B22", subheader_colour="#006400")
    w.add_table(
        headers=["Concept", "Remember", "Trap to Avoid"],
        rows=[["Trophic cascade", "Top-down strength varies", "Don't assume linear"]],
    )
    w.save(out)
    with zipfile.ZipFile(out) as z:
        body = z.read("word/document.xml").decode()
        assert "Concept" in body
        assert "Trophic cascade" in body
