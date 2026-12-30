"""The PDF and Word files of the documents (HLFR-00148).

Both formats are made from the same content. The libraries of this module
are slow to load, so it is only imported when a document is created
(LLFR-00734). It has no user interface code (COR-00009).
"""

import functools
import io
import os
import xml.sax.saxutils

import docx
import matplotlib
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Mm, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle)

from model.documents import (
    CASES_TITLE_STR, CRITERIA_TITLE_STR, INTRODUCTION_STR, DocumentContent)

# The fonts of matplotlib have the letters of most languages.
FONT_FILE_DICT = {"PlatSans": "DejaVuSans.ttf",
                  "PlatSans-Bold": "DejaVuSans-Bold.ttf"}
# Sizes in points: the page, the width of the names and the plots.
MARGIN_PT_F = 36.0
# LLFR-00752: small, so that the plots can be high. The text of the footer
# is below the second one.
TOP_MARGIN_PT_F = 18.0
BOTTOM_MARGIN_PT_F = 27.0
FOOTER_PT_F = 18.0
TITLE_SPACE_PT_F = 10.0
NAME_WIDTH_PT_F = 190.0
# HLFR-00231, LLFR-00744: the width and the height of a plot, as shares of
# the width of the page.
PLOT_SHARE_TUPLE = (0.9, 0.9 / 1.54)
WORD_PAGE_TUPLE = (297.0, 210.0)
WORD_MARGIN_MM_F = 14.0
WORD_HEIGHT_MARGIN_MM_F = 8.0
# The columns of names and of texts, in millimeters.
WORD_WIDTH_TUPLE = (65, 200)


class OutlinedDocument(SimpleDocTemplate):
    """A PDF document that lists its titles in the navigation panel."""

    def afterFlowable(self, flowable) -> None:
        """Add a title to the navigation panel (LLFR-00459).

        Inputs:
            flowable: what reportlab has just drawn.
        Outputs: none.
        """
        for level_i, title_str in getattr(flowable, "outline_tuple", ()):
            key_str = f"title_{self.seq.nextf('title')}"
            self.canv.bookmarkPage(key_str)
            self.canv.addOutlineEntry(title_str, key_str, level_i,
                                      closed=level_i == 0)


@functools.lru_cache(maxsize=None)
def register_fonts() -> None:
    """Give reportlab the fonts of the documents (LLFR-00509).

    Inputs: none.
    Outputs: none.
    """
    for name_str, file_str in FONT_FILE_DICT.items():
        pdfmetrics.registerFont(TTFont(name_str, os.path.join(
            matplotlib.get_data_path(), "fonts", "ttf", file_str)))


def title_size(title_str: str, size_f: float, room_f: float) -> float:
    """Find the size of the letters of a title (LLFR-00771).

    Inputs:
        title_str: the title, in bold.
        size_f: the size of a title that isn't long, in points.
        room_f: the width of its line, in points.
    Outputs: that size, or a smaller one that fits in one line.
    """
    register_fonts()
    width_f = pdfmetrics.stringWidth(title_str, "PlatSans-Bold", size_f)
    # A little less than the line, as each program rounds the widths.
    return min(size_f, size_f * 0.99 * room_f / max(width_f, 1.0))


def plot_size(content_bytes: bytes, page_width_f: float) -> tuple:
    """Find the size of a plot in a page (HLFR-00231, LLFR-00745).

    Inputs:
        content_bytes: the content of its PNG file.
        page_width_f: the width of the page, in any unit.
    Outputs: its width and its height, in the same unit. A file with
        another shape is made smaller to fit in the same space.
    """
    width_f, height_f = (share_f * page_width_f
                         for share_f in PLOT_SHARE_TUPLE)
    pixel_tuple = ImageReader(io.BytesIO(content_bytes)).getSize()
    scale_f = min(width_f / pixel_tuple[0], height_f / pixel_tuple[1])
    return pixel_tuple[0] * scale_f, pixel_tuple[1] * scale_f


def pdf_bytes(content: DocumentContent) -> bytes:
    """Build a PDF document (LLFR-00457).

    Inputs:
        content: what the document has.
    Outputs: the content of the file.
    """
    register_fonts()
    regular_str, bold_str = FONT_FILE_DICT
    text_style = ParagraphStyle("text", fontName=regular_str, fontSize=9,
                                leading=12)
    name_style = ParagraphStyle("name", text_style, fontName=bold_str)
    title_style = ParagraphStyle("title", name_style, fontSize=18,
                                 leading=24, spaceAfter=8)
    section_style = ParagraphStyle("section", name_style, fontSize=13,
                                   leading=18, spaceAfter=4)
    part_style = ParagraphStyle("part", section_style, spaceBefore=16,
                                keepWithNext=1)
    plot_style = ParagraphStyle("plot", name_style,
                                spaceAfter=TITLE_SPACE_PT_F)
    case_style = ParagraphStyle("case", name_style, fontSize=10,
                                leading=14, spaceBefore=12, spaceAfter=2,
                                keepWithNext=1)

    def paragraph(text_str: str, style: ParagraphStyle,
                  *outline_tuple) -> Paragraph:
        """Create a paragraph of plain text (LLFR-00458).

        Inputs:
            text_str: the text.
            style: its style.
            outline_tuple: tuples (level, title) of the navigation panel.
        Outputs: the paragraph.
        """
        result = Paragraph(xml.sax.saxutils.escape(text_str), style)
        result.outline_tuple = outline_tuple
        return result

    def one_line(title_str: str, style: ParagraphStyle) -> ParagraphStyle:
        """Choose the letters of a title above a plot (LLFR-00771).

        Inputs:
            title_str: the title.
            style: the style of a title that isn't long.
        Outputs: the style that fits in one line.
        """
        # reportlab leaves 6 points at each side of the text.
        return ParagraphStyle("line", style, fontSize=title_size(
            title_str, style.fontSize,
            landscape(A4)[0] - 2 * MARGIN_PT_F - 12))

    def detail_table(detail_tuple: tuple) -> Table:
        """Create a table of names and texts (LLFR-00460).

        Inputs:
            detail_tuple: tuples (name, text).
        Outputs: the table.
        """
        width_f = landscape(A4)[0] - 2 * MARGIN_PT_F - 12
        return Table(
            [[paragraph(name_str, name_style),
              paragraph(text_str, text_style)]
             for name_str, text_str in detail_tuple],
            [NAME_WIDTH_PT_F, width_f - NAME_WIDTH_PT_F], hAlign="LEFT",
            style=TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.lightgrey)]))

    story_list = [
        paragraph(content.title_str, title_style, (0, INTRODUCTION_STR)),
        detail_table(content.detail_tuple),
        paragraph(CRITERIA_TITLE_STR, part_style),
        detail_table(content.criteria_tuple),
        paragraph(CASES_TITLE_STR, part_style)]
    for section in content.section_tuple:
        story_list += [paragraph(section.title_str, case_style),
                       detail_table(section.detail_tuple)]
    for section in content.section_tuple:
        outline_list = [(0, section.title_str)]
        long_style = one_line(section.title_str, section_style)
        for plot in section.plot_tuple:
            outline_list.append((1, plot.title_str))
            image = Image(io.BytesIO(plot.content_bytes), *plot_size(
                plot.content_bytes, landscape(A4)[0]))
            story_list += [
                PageBreak(),
                paragraph(section.title_str, long_style, *outline_list),
                paragraph(plot.title_str,
                          one_line(plot.title_str, plot_style)),
                image]
            outline_list = []

    def draw_footer(canvas, document) -> None:
        """Write the title and the number of the page (LLFR-00457).

        Inputs:
            canvas: the page of reportlab.
            document: the document.
        Outputs: none.
        """
        canvas.setFont(regular_str, 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(MARGIN_PT_F, FOOTER_PT_F, content.title_str)
        canvas.drawRightString(landscape(A4)[0] - MARGIN_PT_F, FOOTER_PT_F,
                               str(document.page))

    buffer = io.BytesIO()
    document = OutlinedDocument(
        buffer, pagesize=landscape(A4), leftMargin=MARGIN_PT_F,
        rightMargin=MARGIN_PT_F, topMargin=TOP_MARGIN_PT_F,
        bottomMargin=BOTTOM_MARGIN_PT_F, title=content.title_str,
        author="plat", pageCompression=1)
    document.build(story_list, onFirstPage=lambda canvas, page: (
        canvas.showOutline(), draw_footer(canvas, page)),
        onLaterPages=draw_footer)
    return buffer.getvalue()


def word_bytes(content: DocumentContent) -> bytes:
    """Build a Word document (HLFR-00150).

    Inputs:
        content: what the document has.
    Outputs: the content of the .docx file. Its headings are what the
        navigation panel of Word lists (LLFR-00459).
    """
    document = docx.Document()
    document.core_properties.title = content.title_str
    document.core_properties.author = "plat"
    page = document.sections[0]
    page.orientation = WD_ORIENT.LANDSCAPE
    page.page_width, page.page_height = map(Mm, WORD_PAGE_TUPLE)
    page.left_margin = page.right_margin = Mm(WORD_MARGIN_MM_F)
    page.top_margin = page.bottom_margin = Mm(WORD_HEIGHT_MARGIN_MM_F)
    for level_i, before_i, after_i in ((1, 0, 2), (2, 2, 8)):
        # LLFR-00752: the two titles and the plot share a page.
        title_format = document.styles[f"Heading {level_i}"].paragraph_format
        title_format.space_before = Pt(before_i)
        title_format.space_after = Pt(after_i)
        title_format.line_spacing = 1.0
    document.styles["Normal"].font.size = Pt(10)

    def add_title(title_str: str, level_i: int):
        """Add a title above a plot, in one line (LLFR-00771).

        Inputs:
            title_str: the title.
            level_i: its level in the navigation panel.
        Outputs: the paragraph.
        """
        heading = document.add_heading(title_str, level_i)
        font = document.styles[f"Heading {level_i}"].font
        page_mm, margin_mm = WORD_PAGE_TUPLE[0], WORD_MARGIN_MM_F
        # The letters of Word are narrower than the measured ones.
        size_f = title_size(title_str, font.size.pt,
                            Mm(page_mm - 2 * margin_mm).pt)
        if size_f < font.size.pt:
            heading.runs[0].font.size = Pt(size_f)
        return heading

    def add_details(detail_tuple: tuple) -> None:
        """Add a table of names and texts (LLFR-00460).

        Inputs:
            detail_tuple: tuples (name, text).
        Outputs: none.
        """
        table = document.add_table(0, 2)
        table.autofit = False
        for name_str, text_str in detail_tuple:
            cell_tuple = table.add_row().cells
            cell_tuple[0].paragraphs[0].add_run(name_str).bold = True
            cell_tuple[1].text = text_str
            for cell, width_i in zip(cell_tuple, WORD_WIDTH_TUPLE):
                cell.width = Mm(width_i)
                cell.paragraphs[0].paragraph_format.space_after = Pt(2)
        # Some programs only read the widths of the columns.
        for column, width_i in zip(table.columns, WORD_WIDTH_TUPLE):
            column.width = Mm(width_i)

    document.add_paragraph(content.title_str, style="Title")
    document.add_heading(INTRODUCTION_STR, 1)
    add_details(content.detail_tuple)

    def add_part(title_str: str) -> None:
        """Add the title of a part of the introduction (LLFR-00460).

        Inputs:
            title_str: the title.
        Outputs: none.
        """
        part_paragraph = document.add_paragraph()
        part_paragraph.paragraph_format.keep_with_next = True
        part_paragraph.paragraph_format.space_before = Pt(12)
        part_run = part_paragraph.add_run(title_str)
        part_run.bold = True
        part_run.font.size = Pt(13)

    add_part(CRITERIA_TITLE_STR)
    add_details(content.criteria_tuple)
    add_part(CASES_TITLE_STR)
    for section in content.section_tuple:
        name_paragraph = document.add_paragraph()
        name_paragraph.add_run(section.title_str).bold = True
        name_paragraph.paragraph_format.keep_with_next = True
        name_paragraph.paragraph_format.space_before = Pt(10)
        add_details(section.detail_tuple)
    for section in content.section_tuple:
        heading = add_title(section.title_str, 1)
        heading.paragraph_format.page_break_before = True
        for plot in section.plot_tuple:
            add_title(plot.title_str, 2)
            document.add_picture(
                io.BytesIO(plot.content_bytes),
                *map(Mm, plot_size(plot.content_bytes, WORD_PAGE_TUPLE[0])))
            # The plot and its titles fill almost the whole page.
            plot_format = document.paragraphs[-1].paragraph_format
            plot_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            plot_format.line_spacing = 1.0
            plot_format.space_after = Pt(0)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
