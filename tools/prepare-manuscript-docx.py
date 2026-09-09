#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["python-docx==1.2.0"]
# ///
"""Format a rendered manuscript as an editable collaborator review copy."""
from __future__ import annotations

import argparse
import hashlib
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from lxml import etree
from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor
from docx.text.paragraph import Paragraph

NOTE = "Collaborator review draft. Author details and declarations require confirmation before submission."
WIDTH_MM = 164
TABLE_WIDTHS = {
    "genefunnel": [
        [1.35, 3.1, 2.0], [1.40, 1, 1, 1, 1, 1],
        [0.90, 0.85, 1.50, 1.60, 1.20],
        [0.85, 1.30, 0.70, 0.65, 0.70, 1.15, 0.75],
        [1.30, 1.60, 1, 1, 1], [0.80, 1.50, 1, 1.30, 0.80, 0.80],
        [0.80, 0.80, 0.80, 0.85, 0.85, 1.15, 1.15],
        [1.40, 1, 1, 1, 1, 1], [1.30, 1.60, 1, 1, 1],
        [1.05, 1.15, 1.20, 1.25, 1.20], [3.60, 2.85],
    ],
    "imputefinder": [
        [1.05, 5.40], [1.50, 4.95], [1.55, 1.30, 0.65, 1.40, 1.55],
        [1.75, 1.10, 1.20, 1.10, 1.30],
    ],
}


def element(parent, tag, **attributes):
    result = parent.find(qn(tag))
    if result is None:
        result = OxmlElement(tag)
        parent.append(result)
    for key, value in attributes.items():
        result.set(qn("w:" + key), str(value))
    return result


def font(style, name, size, bold=None):
    style.font.name = name
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        style.font.bold = bold
    rfonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        rfonts.attrib.pop(qn("w:" + attr), None)
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn("w:" + attr), name)


def field(paragraph, instruction):
    run = OxmlElement("w:r")
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), instruction)
    text = OxmlElement("w:t")
    text.text = "1"
    run.append(text)
    fld.append(run)
    paragraph._p.append(fld)


def fingerprint(path):
    doc = Document(path)
    paragraphs = []
    for p in doc.paragraphs:
        if p.text == NOTE:
            continue
        text = re.sub(r"^\d+(?:\.\d+)*\t", "", p.text) if p.style.name.startswith("Heading") else p.text
        paragraphs.append(text)
    with ZipFile(path) as archive:
        media = {n: hashlib.sha256(archive.read(n)).hexdigest()
                 for n in archive.namelist() if n.startswith("word/media/")}
    return {
        "paragraphs": paragraphs,
        "tables": [[[c.text for c in r.cells] for r in t.rows] for t in doc.tables],
        "math": [etree.tostring(e, method="c14n") for e in doc._element.xpath(".//m:oMath")],
        "media": media,
    }


def deterministic_zip(path):
    with ZipFile(path) as archive:
        members = [(i, archive.read(i.filename)) for i in archive.infolist()]
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for info, data in sorted(members, key=lambda pair: pair[0].filename):
            info.date_time = (1980, 1, 1, 0, 0, 0)
            info.compress_type = ZIP_DEFLATED
            archive.writestr(info, data)


def prepare(source: Path, output: Path, project: str) -> None:
    if source.resolve() == output.resolve():
        raise ValueError("Source and review copy must have different paths.")
    before = fingerprint(source)
    doc = Document(source)
    styles = {s.name: s for s in doc.styles}
    if "Line Number" not in styles:
        styles["Line Number"] = doc.styles.add_style("Line Number", WD_STYLE_TYPE.CHARACTER)
    label = {"genefunnel": "GeneFunnel", "imputefinder": "ImputeFinder"}[project]
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.left_margin = Mm(24)
        section.right_margin = Mm(22)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.header_distance = Mm(9)
        section.footer_distance = Mm(10)
        element(section._sectPr, "w:lnNumType", countBy=5, start=1, distance=170, restart="continuous")
        p = section.header.paragraphs[0]
        p.text = f"{label} | Collaborator review draft"
        element(p._p.get_or_add_pPr(), "w:suppressLineNumbers")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(0)
        for r in p.runs:
            r.font.name = "Arial"
            r.font.size = Pt(8)
        p = section.footer.paragraphs[0]
        p.clear()
        element(p._p.get_or_add_pPr(), "w:suppressLineNumbers")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run("Page ")
        field(p, "PAGE")
        p.add_run(" of ")
        field(p, "NUMPAGES")
        for r in p.runs:
            r.font.name = "Arial"
            r.font.size = Pt(8)

    for name in ("Normal", "Body Text", "First Paragraph", "Compact", "Bibliography"):
        st = styles[name]
        font(st, "Times New Roman", 11)
        pf = st.paragraph_format
        pf.line_spacing = 1.15
        pf.space_before = Pt(0)
        pf.space_after = Pt(6)
        pf.first_line_indent = Pt(0)
        pf.keep_with_next = False
        pf.widow_control = True
    for name, size in (("Title", 17), ("Heading 1", 13), ("Heading 2", 11.5), ("Heading 3", 11)):
        st = styles[name]
        font(st, "Times New Roman", size, True)
        st.paragraph_format.space_before = Pt(12 if name != "Title" else 0)
        st.paragraph_format.space_after = Pt(5 if name != "Title" else 9)
        st.paragraph_format.line_spacing = 1.05
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
    for name in ("Author", "Subtitle"):
        font(styles[name], "Times New Roman", 11)
        styles[name].paragraph_format.space_after = Pt(5)
    for name in ("Caption", "Table Caption", "Image Caption"):
        font(styles[name], "Arial", 9)
        pf = styles[name].paragraph_format
        pf.space_before = Pt(4)
        pf.space_after = Pt(7)
        pf.line_spacing = 1.08
        pf.keep_together = True
        pf.keep_with_next = name == "Table Caption"
    for name in ("Header", "Footer", "Line Number"):
        if name in styles:
            font(styles[name], "Arial", 8)
    if "Verbatim Char" in styles:
        font(styles["Verbatim Char"], "Courier New", 9)

    font(styles["Bibliography"], "Times New Roman", 10)
    in_refs = False
    in_declarations = False
    figure_idx = 0
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading"):
            p.text = re.sub(r"^\d+(?:\.\d+)*\t", "", p.text)
            p.paragraph_format.keep_with_next = True
            in_refs = p.text == "References"
            in_declarations = p.text == "Declarations for author confirmation"
            if p.text in ("Introduction", "References", "Supplementary Methods and results"):
                p.paragraph_format.page_break_before = True
        if p.style.name == "Author":
            p.paragraph_format.keep_with_next = True
            sibling = p._p.getnext()
            if sibling is None or "".join(e.text or "" for e in sibling.iter(qn("w:t"))) != NOTE:
                node = OxmlElement("w:p")
                p._p.addnext(node)
                note = Paragraph(node, p._parent)
                note.add_run(NOTE)
                element(note._p.get_or_add_pPr(), "w:suppressLineNumbers")
                note.paragraph_format.space_after = Pt(8)
                note.paragraph_format.keep_with_next = True
                for run in note.runs:
                    run.font.name = "Arial"
                    run.font.size = Pt(8.5)
                    run.italic = True
        if in_declarations and not p.style.name.startswith("Heading"):
            p.paragraph_format.keep_with_next = not p.text.startswith("Submission details.")
        if in_refs and not p.style.name.startswith("Heading"):
            p.style = styles["Bibliography"]
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_together = True
            for r in p._p.xpath(".//w:r"):
                rp = r.find(qn("w:rPr"))
                if rp is None:
                    rp = OxmlElement("w:rPr")
                    r.insert(0, rp)
                element(rp, "w:sz", val=20)
        if project == "genefunnel" and p.text.startswith("Plateau."):
            # Keep terminal punctuation with the last inline equation.
            for run in p.runs:
                element(run._r.get_or_add_rPr(), "w:spacing", val=-1)
        if p._p.xpath(".//w:drawing"):
            figure_idx += 1
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.space_before = Pt(7)
            p.paragraph_format.space_after = Pt(2)
            for dp in p._p.xpath(".//wp:docPr"):
                following = p._p.getnext()
                caption = "".join(e.text or "" for e in following.iter(qn("w:t"))) if following is not None else ""
                dp.set("descr", caption or f"{label}, Figure {figure_idx}")
        if p.style.name in ("Title", "Author", "Table Caption", "Image Caption") or p.text.startswith("Keywords:"):
            element(p._p.get_or_add_pPr(), "w:suppressLineNumbers")

    for shape in doc.inline_shapes:
        factor = min(Mm(WIDTH_MM) / shape.width, Mm(177) / shape.height)
        shape.width = round(shape.width * factor)
        shape.height = round(shape.height * factor)

    if len(doc.tables) != len(TABLE_WIDTHS[project]):
        raise ValueError("Table inventory changed; review layout specifications.")
    total_twips = round(Mm(WIDTH_MM).twips)
    for ti, (table, ratios) in enumerate(zip(doc.tables, TABLE_WIDTHS[project])):
        if len(table.columns) != len(ratios):
            raise ValueError(f"Table {ti + 1} column inventory changed.")
        widths = [round(total_twips * ratio / sum(ratios)) for ratio in ratios]
        widths[-1] += total_twips - sum(widths)
        following = table._tbl.getnext()
        while following is not None and following.tag != qn("w:p"):
            following = following.getnext()
        if following is not None:
            Paragraph(following, table._parent).paragraph_format.space_before = Pt(6)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        props = table._tbl.tblPr
        element(props, "w:tblW", w=total_twips, type="dxa")
        element(props, "w:tblInd", w=0, type="dxa")
        borders = element(props, "w:tblBorders")
        for side in ("top", "bottom", "left", "right", "insideH", "insideV"):
            element(borders, "w:" + side, val="single" if side in ("top", "bottom") else "nil", sz=6, color="000000")
        margins = element(props, "w:tblCellMar")
        for side, width in (("top", 65), ("bottom", 65), ("left", 75), ("right", 75)):
            element(margins, "w:" + side, w=width, type="dxa")
        for col, width in zip(table.columns, widths):
            col.width = Pt(width / 20)
        for ri, row in enumerate(table.rows):
            element(row._tr.get_or_add_trPr(), "w:cantSplit")
            if ri == 0:
                element(row._tr.get_or_add_trPr(), "w:tblHeader")
            for ci, (cell, width) in enumerate(zip(row.cells, widths)):
                cell.width = Pt(width / 20)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                if ri == 0:
                    element(cell._tc.get_or_add_tcPr(), "w:shd", fill="F2F2F2", val="clear")
                    cb = element(cell._tc.get_or_add_tcPr(), "w:tcBorders")
                    element(cb, "w:bottom", val="single", sz=4, color="000000")
                for p in cell.paragraphs:
                    pf = p.paragraph_format
                    pf.space_before = Pt(0)
                    pf.space_after = Pt(0)
                    pf.line_spacing = 1.04
                    pf.keep_with_next = ri < len(table.rows) - 1 if len(table.rows) <= 12 else ri == 0
                    pf.keep_together = True
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    if ri and re.match(r"^[+-]?\d", p.text.strip()) and not (project == "genefunnel" and ti == len(doc.tables) - 1):
                        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    for r in p.runs:
                        r.font.name = "Arial"
                        r.font.size = Pt(8.5 if len(ratios) >= 6 else 9)
                        if ri == 0:
                            r.bold = True
    element(doc.settings.element, "w:trackRevisions")
    element(doc.settings.element, "w:updateFields", val="true")
    doc.core_properties.title = doc.paragraphs[0].text
    doc.core_properties.subject = "Collaborator review manuscript"
    doc.core_properties.last_modified_by = ""
    doc.core_properties.comments = ""
    output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output)
    deterministic_zip(output)
    after = fingerprint(output)
    if before != after:
        differences = [key for key in before if before[key] != after[key]]
        raise RuntimeError(f"Content preservation failed: {differences}")
    print(f"{output.name}: {len(doc.tables)} editable tables; {len(doc.inline_shapes)} figures; content preserved")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--project", required=True, choices=tuple(TABLE_WIDTHS))
    args = parser.parse_args()
    prepare(args.source, args.output, args.project)


if __name__ == "__main__":
    main()
