"""Сборка отчёта ИДЗ №3: Markdown -> DOCX (Pandoc) -> PDF (Microsoft Word)."""

import json
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parent
DOCX_PATH = ROOT / "IDZ3_Недовизий.docx"
PDF_PATH = ROOT / "IDZ3_Недовизий.pdf"
REPORT_MD = ROOT / "_report.md"
REFERENCE_DOCX = ROOT / "_reference.docx"


def run_idz3():
    subprocess.run([sys.executable, str(ROOT / "idz3.py")], cwd=ROOT, check=True)


def fmt_sci(value, digits=2):
    if value == 0.0:
        return "0"
    exponent = int(__import__("math").floor(__import__("math").log10(abs(value))))
    mantissa = value / 10.0**exponent
    text = f"{mantissa:.{digits}f}".replace(".", ",")
    return f"{text}\\cdot10^{{{exponent}}}"


def build_markdown():
    summary = json.loads((ROOT / "_summary.json").read_text(encoding="utf-8"))
    text = (ROOT / "report_template.md").read_text(encoding="utf-8")

    replacements = {
        "{{TABLE_J}}": (ROOT / "_table_J.md").read_text(encoding="utf-8"),
        "{{TABLE_CHECK}}": (ROOT / "_table_check.md").read_text(encoding="utf-8"),
        "{{TABLE_DATA}}": (ROOT / "_table_data.md").read_text(encoding="utf-8"),
        "{{TABLE_ERROR}}": (ROOT / "_table_error.md").read_text(encoding="utf-8"),
        "{{TABLE_45}}": (ROOT / "_table_45.md").read_text(encoding="utf-8"),
        "{{TWO_SCALE_ERR}}": fmt_sci(summary["two_scale_err"], 1),
        "{{MAX_ERR_8}}": fmt_sci(summary["max_err_8"], 2),
        "{{MAX_ERR_16}}": fmt_sci(summary["max_err_16"], 2),
        "{{MAX_ERR_8_45}}": fmt_sci(summary["max_err_8_45"], 2),
        "{{MAX_ERR_16_45}}": fmt_sci(summary["max_err_16_45"], 2),
        "{{RATIO}}": f"{summary['ratio']:.2f}".replace(".", ","),
        "{{RATIO_45}}": f"{summary['ratio_45']:.2f}".replace(".", ","),
        "{{MAX_DIFF_45}}": fmt_sci(summary["max_diff_45"], 2),
        "{{MAX_DIFF_45_K}}": str(summary["max_diff_45_k"]),
        "{{MAX_DIFF_45_X}}": f"{summary['max_diff_45_x']:.6f}".replace(".", ","),
    }

    for key, value in replacements.items():
        text = text.replace(key, value)

    REPORT_MD.write_text(text, encoding="utf-8")


def set_font(style, name, size, bold=None, italic=None, color=None):
    style.font.name = name
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    if color is not None:
        style.font.color.rgb = color

    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def get_style(doc, name):
    try:
        return doc.styles[name]
    except KeyError:
        from docx.enum.style import WD_STYLE_TYPE

        return doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)


def make_reference():
    data = subprocess.run(
        ["pandoc", "--print-default-data-file", "reference.docx"],
        capture_output=True,
        check=True,
    ).stdout
    REFERENCE_DOCX.write_bytes(data)

    doc = Document(REFERENCE_DOCX)

    normal = get_style(doc, "Normal")
    set_font(normal, "Times New Roman", 12, color=RGBColor(0, 0, 0))
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.0

    body = get_style(doc, "Body Text")
    set_font(body, "Times New Roman", 12)
    body.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    body.paragraph_format.first_line_indent = Cm(0)
    body.paragraph_format.space_before = Pt(0)
    body.paragraph_format.space_after = Pt(5)
    body.paragraph_format.line_spacing = 1.0

    first = get_style(doc, "First Paragraph")
    set_font(first, "Times New Roman", 12)
    first.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    first.paragraph_format.first_line_indent = Cm(0)
    first.paragraph_format.space_before = Pt(0)
    first.paragraph_format.space_after = Pt(5)
    first.paragraph_format.line_spacing = 1.0

    compact = get_style(doc, "Compact")
    set_font(compact, "Times New Roman", 12)
    compact.paragraph_format.space_before = Pt(0)
    compact.paragraph_format.space_after = Pt(0)
    compact.paragraph_format.line_spacing = 1.0

    heading1 = get_style(doc, "Heading 1")
    set_font(heading1, "Calibri", 15, bold=True, color=RGBColor(0, 0, 0))
    heading1.paragraph_format.space_before = Pt(18)
    heading1.paragraph_format.space_after = Pt(6)
    heading1.paragraph_format.keep_with_next = True
    heading1.paragraph_format.line_spacing = 1.0

    heading2 = get_style(doc, "Heading 2")
    set_font(heading2, "Calibri", 13, bold=True, color=RGBColor(0, 0, 0))
    heading2.paragraph_format.space_before = Pt(12)
    heading2.paragraph_format.space_after = Pt(4)
    heading2.paragraph_format.keep_with_next = True
    heading2.paragraph_format.line_spacing = 1.0

    image_caption = get_style(doc, "Image Caption")
    set_font(image_caption, "Times New Roman", 12, italic=False)
    image_caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    image_caption.paragraph_format.space_before = Pt(6)
    image_caption.paragraph_format.space_after = Pt(12)
    image_caption.paragraph_format.keep_with_next = False

    table_caption = get_style(doc, "Table Caption")
    set_font(table_caption, "Times New Roman", 12, italic=False)
    table_caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    table_caption.paragraph_format.space_before = Pt(6)
    table_caption.paragraph_format.space_after = Pt(4)
    table_caption.paragraph_format.keep_with_next = True

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.5)
    section.top_margin = Cm(1.83)
    section.bottom_margin = Cm(1.66)
    section.header_distance = Cm(0.5)
    section.footer_distance = Cm(1.3)
    section.different_first_page_header_footer = True

    doc.save(REFERENCE_DOCX)


def convert_with_pandoc():
    subprocess.run(
        [
            "pandoc",
            str(REPORT_MD),
            "-o",
            str(DOCX_PATH),
            "--reference-doc",
            str(REFERENCE_DOCX),
            "--from",
            "markdown+tex_math_dollars+pipe_tables",
            "--to",
            "docx",
        ],
        cwd=ROOT,
        check=True,
    )


def has_page_field(paragraph):
    xml = paragraph._p.xml
    return "PAGE" in xml and "instrText" in xml


def clear_paragraph(paragraph):
    for child in list(paragraph._p):
        if child.tag != qn("w:pPr"):
            paragraph._p.remove(child)


def add_page_number_footer(section):
    section.different_first_page_header_footer = True
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    if has_page_field(paragraph):
        return

    clear_paragraph(paragraph)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)

    run = paragraph.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "2"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")

    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(text)
    run._r.append(end)


def set_run_font(run, name, size, bold=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.font.bold = bold

    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def set_table_borders(table):
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")
        borders.append(element)
    tbl_pr.append(borders)


def remove_table_borders(table):
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblBorders")):
        tbl_pr.remove(old)

    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "nil")
        borders.append(element)
    tbl_pr.append(borders)


def set_cell_bottom_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    for old in tc_pr.findall(qn("w:tcBorders")):
        tc_pr.remove(old)

    borders = OxmlElement("w:tcBorders")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "6")
    bottom.set(qn("w:space"), "0")
    bottom.set(qn("w:color"), "000000")
    borders.append(bottom)
    tc_pr.append(borders)


def set_cell_margins(table, left=60, right=60, top=20, bottom=20):
    tbl_pr = table._tbl.tblPr
    for old in tbl_pr.findall(qn("w:tblCellMar")):
        tbl_pr.remove(old)

    margins = OxmlElement("w:tblCellMar")
    for side, value in (("top", top), ("left", left), ("bottom", bottom), ("right", right)):
        element = OxmlElement(f"w:{side}")
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")
        margins.append(element)
    tbl_pr.append(margins)


def set_table_width(table, widths):
    table.autofit = False
    total_twips = sum(int(width.twips) for width in widths)
    tbl_pr = table._tbl.tblPr

    for old in tbl_pr.findall(qn("w:tblW")):
        tbl_pr.remove(old)
    tbl_w = OxmlElement("w:tblW")
    tbl_w.set(qn("w:w"), str(total_twips))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_w)

    for grid_col, width in zip(table._tbl.tblGrid.gridCol_lst, widths):
        grid_col.w = width

    for row in table.rows:
        for cell, width in zip(row.cells, widths):
            cell.width = width


def format_title_page(doc, first_heading):
    body = doc.element.body
    title_table = None

    for child in body.iterchildren():
        if child is first_heading._p:
            break

        if child.tag == qn("w:p"):
            paragraph = Paragraph(child, doc)
            text = paragraph.text.strip()
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.paragraph_format.line_spacing = 1.5

            regular = text in ("", "Санкт-Петербург", "2026")
            for run in paragraph.runs:
                set_run_font(run, "Times New Roman", 14, bold=not regular)

        elif child.tag == qn("w:tbl"):
            title_table = Table(child, doc)

    if title_table is None:
        raise RuntimeError("Не найдена таблица с подписями на титульном листе")

    # Убираем пустую строку заголовка, оставленную Pandoc.
    trs = title_table._tbl.tr_lst
    if len(trs) == 3:
        title_table._tbl.remove(trs[0])

    remove_table_borders(title_table)
    title_table.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [Cm(4.7), Cm(5.3), Cm(6.5)]
    set_table_width(title_table, widths)
    set_cell_margins(title_table, left=0, right=0, top=0, bottom=40)

    alignments = [
        WD_ALIGN_PARAGRAPH.LEFT,
        WD_ALIGN_PARAGRAPH.CENTER,
        WD_ALIGN_PARAGRAPH.RIGHT,
    ]

    for row in title_table.rows:
        row.height = Cm(1.08)
        for col, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
            if col == 1:
                set_cell_bottom_border(cell)
            for paragraph in cell.paragraphs:
                paragraph.alignment = alignments[col]
                paragraph.paragraph_format.space_before = Pt(0)
                paragraph.paragraph_format.space_after = Pt(0)
                paragraph.paragraph_format.line_spacing = 1.0
                for run in paragraph.runs:
                    set_run_font(run, "Times New Roman", 14, bold=False)


def format_tables(doc, title_table):
    for index, table in enumerate(doc.tables):
        if table._tbl is title_table._tbl:
            continue

        set_table_borders(table)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        set_cell_margins(table, left=100, right=100, top=40, bottom=40)

        rows_count = len(table.rows)
        cols_count = len(table.columns)
        font_size = 11 if rows_count >= 20 else 12

        if rows_count >= 30:
            font_size = 10.5
            set_cell_margins(table, left=80, right=80, top=20, bottom=20)

        widths = None
        if cols_count == 3:
            if rows_count >= 20:
                widths = [Cm(3.0), Cm(6.75), Cm(6.75)]
            elif rows_count == 6:
                widths = [Cm(3.2), Cm(3.2), Cm(5.6)]
            else:
                widths = [Cm(2.2), Cm(2.8), Cm(8.0)]
        elif cols_count == 4:
            widths = [Cm(3.5), Cm(3.5), Cm(4.75), Cm(4.75)]
        elif cols_count == 6:
            widths = [
                Cm(1.7),
                Cm(3.2),
                Cm(1.4),
                Cm(3.4),
                Cm(3.4),
                Cm(3.4),
            ]

        if widths is not None:
            set_table_width(table, widths)

        for row_index, row in enumerate(table.rows):
            for cell in row.cells:
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                for paragraph in cell.paragraphs:
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    paragraph.paragraph_format.space_before = Pt(0)
                    paragraph.paragraph_format.space_after = Pt(0)
                    paragraph.paragraph_format.line_spacing = 1.0
                    for run in paragraph.runs:
                        set_run_font(
                            run,
                            "Times New Roman",
                            font_size,
                            bold=(row_index == 0),
                        )

        if len(table.rows) > 0:
            tr_pr = table.rows[0]._tr.get_or_add_trPr()
            header = OxmlElement("w:tblHeader")
            header.set(qn("w:val"), "true")
            tr_pr.append(header)


def format_body(doc, first_heading):
    started = False
    caption_prefix = "Таблица "

    for paragraph in doc.paragraphs:
        if paragraph._p is first_heading._p:
            started = True

        if not started:
            continue

        style_name = paragraph.style.name if paragraph.style is not None else ""
        text = paragraph.text.strip()

        if style_name in ("Body Text", "First Paragraph", "Normal"):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        if style_name == "Image Caption":
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.space_after = Pt(12)
            paragraph.paragraph_format.keep_with_next = False

        if text.startswith(caption_prefix):
            paragraph.paragraph_format.keep_with_next = True
            paragraph.paragraph_format.space_before = Pt(8)
            paragraph.paragraph_format.space_after = Pt(4)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

        if text.startswith("Таблица 5"):
            paragraph.paragraph_format.space_before = Pt(4)

        if paragraph._p.findall(".//" + qn("m:oMathPara")):
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.space_after = Pt(6)


def postprocess():
    doc = Document(DOCX_PATH)

    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(2.0)
        section.right_margin = Cm(2.5)
        section.top_margin = Cm(1.83)
        section.bottom_margin = Cm(1.66)
        add_page_number_footer(section)

    first_heading = None
    for paragraph in doc.paragraphs:
        if paragraph.style is not None and paragraph.style.name == "Heading 1":
            first_heading = paragraph
            break

    if first_heading is None:
        raise RuntimeError("Не найден первый заголовок отчёта")

    first_heading.paragraph_format.page_break_before = True
    format_title_page(doc, first_heading)

    title_table = doc.tables[0]
    format_tables(doc, title_table)
    format_body(doc, first_heading)

    doc.save(DOCX_PATH)


def export_pdf():
    try:
        import pythoncom
        import win32com.client
    except ImportError:
        print("pywin32 не установлен, PDF не создан")
        return False

    pythoncom.CoInitialize()
    word = None
    document = None
    try:
        word = win32com.client.DispatchEx("Word.Application")
        word.Visible = False
        word.DisplayAlerts = 0
        document = word.Documents.Open(str(DOCX_PATH))
        document.ExportAsFixedFormat(str(PDF_PATH), 17)
        document.Close(False)
        document = None
    finally:
        if document is not None:
            document.Close(False)
        if word is not None:
            word.Quit()
        pythoncom.CoUninitialize()

    return PDF_PATH.exists()


def main():
    run_idz3()
    build_markdown()
    make_reference()
    convert_with_pandoc()
    postprocess()
    export_pdf()

    print("DOCX:", DOCX_PATH)
    if PDF_PATH.exists():
        import pymupdf

        pdf = pymupdf.open(PDF_PATH)
        print("PDF:", PDF_PATH, "pages:", len(pdf))
        pdf.close()


if __name__ == "__main__":
    main()
