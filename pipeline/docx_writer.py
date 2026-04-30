import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
</Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

_DOC_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
</Relationships>"""

def _hex_to_wcolour(hex_str: str) -> str:
    return hex_str.lstrip("#").upper()

class DocxWriter:
    def __init__(self, header_colour: str, subheader_colour: str):
        self.header_colour = _hex_to_wcolour(header_colour)
        self.subheader_colour = _hex_to_wcolour(subheader_colour)
        self.body_parts: list[str] = []

    def add_heading(self, text: str, level: int = 1):
        size = {1: "32", 2: "26", 3: "22"}.get(level, "22")
        colour = self.header_colour if level == 1 else self.subheader_colour
        self.body_parts.append(
            f'<w:p><w:pPr><w:spacing w:before="240" w:after="120"/></w:pPr>'
            f'<w:r><w:rPr><w:b/><w:sz w:val="{size}"/><w:color w:val="{colour}"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_paragraph(self, text: str, bold: bool = False, italic: bool = False, colour: str | None = None):
        rpr = ""
        if bold:
            rpr += "<w:b/>"
        if italic:
            rpr += "<w:i/>"
        if colour:
            rpr += f'<w:color w:val="{_hex_to_wcolour(colour)}"/>'
        rpr_xml = f"<w:rPr>{rpr}</w:rPr>" if rpr else ""
        self.body_parts.append(
            f'<w:p><w:pPr><w:spacing w:line="264" w:lineRule="auto"/></w:pPr>'
            f'<w:r>{rpr_xml}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'
        )

    def add_spacer(self):
        self.body_parts.append("<w:p/>")

    def add_table(self, headers: list[str], rows: list[list[str]]):
        cells = []
        # Header row
        header_cells = "".join(
            f'<w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="{self.header_colour}"/></w:tcPr>'
            f'<w:p><w:r><w:rPr><w:b/><w:color w:val="FFFFFF"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(h)}</w:t></w:r></w:p></w:tc>'
            for h in headers
        )
        cells.append(f"<w:tr>{header_cells}</w:tr>")
        for row in rows:
            row_cells = "".join(
                f'<w:tc><w:p><w:r><w:rPr><w:sz w:val="18"/></w:rPr>'
                f'<w:t xml:space="preserve">{escape(cell)}</w:t></w:r></w:p></w:tc>'
                for cell in row
            )
            cells.append(f"<w:tr>{row_cells}</w:tr>")
        table = (
            '<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/>'
            '<w:tblBorders>'
            '<w:top w:val="single" w:sz="4" w:color="auto"/>'
            '<w:left w:val="single" w:sz="4" w:color="auto"/>'
            '<w:bottom w:val="single" w:sz="4" w:color="auto"/>'
            '<w:right w:val="single" w:sz="4" w:color="auto"/>'
            '<w:insideH w:val="single" w:sz="4" w:color="auto"/>'
            '<w:insideV w:val="single" w:sz="4" w:color="auto"/>'
            '</w:tblBorders></w:tblPr>'
            + "".join(cells)
            + "</w:tbl>"
        )
        self.body_parts.append(table)

    def save(self, path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        document = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{W_NS}"><w:body>'
            + "".join(self.body_parts)
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
              '<w:pgMar w:top="1134" w:right="1418" w:bottom="1134" w:left="1134" w:header="708" w:footer="708" w:gutter="0"/>'
              '</w:sectPr></w:body></w:document>'
        )
        styles = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:styles xmlns:w="{W_NS}">'
            f'<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="20"/></w:rPr></w:rPrDefault></w:docDefaults>'
            f'</w:styles>'
        )
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("[Content_Types].xml", _CONTENT_TYPES)
            z.writestr("_rels/.rels", _RELS)
            z.writestr("word/_rels/document.xml.rels", _DOC_RELS)
            z.writestr("word/document.xml", document)
            z.writestr("word/styles.xml", styles)
