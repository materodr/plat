"""The PDF and Word documents with the plots (HLFR-00148).

Both formats are made from the same content. This module has no user
interface code (COR-00009).
"""

import dataclasses
import functools
import io
import os
import xml.sax.saxutils

import docx
import matplotlib
from docx.enum.section import WD_ORIENT
from docx.shared import Mm, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Table, TableStyle)

INTRODUCTION_STR = "Introduction"
CASES_TITLE_STR = "Cases"
CRITERIA_TITLE_STR = "Criteria and colors"
# The fonts of matplotlib have the letters of most languages.
FONT_FILE_DICT = {"PlatSans": "DejaVuSans.ttf",
                  "PlatSans-Bold": "DejaVuSans-Bold.ttf"}
# Sizes in points: the page, the width of the names and the plots.
MARGIN_PT_F = 36.0
NAME_WIDTH_PT_F = 190.0
PLOT_HEIGHT_PT_F = 430.0
PLOT_RATIO_F = 4 / 3
WORD_PLOT_HEIGHT_MM_F = 140.0
WORD_MARGIN_MM_F = 15.0
# The columns of names and of texts, in millimeters.
WORD_WIDTH_TUPLE = (65, 200)


@dataclasses.dataclass(frozen=True)
class DocumentPlot:
    """A plot of a document (LLFR-00458).

    Inputs:
        title_str: its SISO system and its analysis.
        content_bytes: the PNG image.
    """

    title_str: str
    content_bytes: bytes


@dataclasses.dataclass(frozen=True)
class DocumentSection:
    """The section of a case (HLFR-00149).

    Inputs:
        title_str: the name of the case.
        detail_tuple: tuples (name, text) about the case, which the
            introduction shows (LLFR-00461).
        plot_tuple: its DocumentPlot objects.
    """

    title_str: str
    detail_tuple: tuple
    plot_tuple: tuple


@dataclasses.dataclass(frozen=True)
class DocumentContent:
    """All that a document has (HLFR-00151).

    Inputs:
        title_str: its title.
        detail_tuple: tuples (name, text), the origin of the results.
        section_tuple: its DocumentSection objects.
        criteria_tuple: tuples (name, text) that explain the criteria and
            the colors (HLFR-00200).
    """

    title_str: str
    detail_tuple: tuple
    section_tuple: tuple
    criteria_tuple: tuple


def introduction_rows(content: DocumentContent) -> list:
    """Write the introduction as rows of a sheet (HLFR-00199, LLFR-00633).

    Inputs:
        content: what the document has.
    Outputs: rows with a name and a text, or with only a title.
    """
    row_list = [[content.title_str], *content.detail_tuple, [],
                [CRITERIA_TITLE_STR], *content.criteria_tuple, [],
                [CASES_TITLE_STR]]
    for section in content.section_tuple:
        row_list += [[section.title_str], *section.detail_tuple, []]
    return [list(row) for row in row_list]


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
        for plot in section.plot_tuple:
            outline_list.append((1, plot.title_str))
            image = Image(io.BytesIO(plot.content_bytes),
                          PLOT_HEIGHT_PT_F * PLOT_RATIO_F, PLOT_HEIGHT_PT_F)
            story_list += [
                PageBreak(),
                paragraph(section.title_str, section_style, *outline_list),
                paragraph(plot.title_str, ParagraphStyle(
                    "plot", name_style, spaceAfter=6)),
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
        canvas.drawString(MARGIN_PT_F, MARGIN_PT_F / 2, content.title_str)
        canvas.drawRightString(landscape(A4)[0] - MARGIN_PT_F,
                               MARGIN_PT_F / 2, str(document.page))

    buffer = io.BytesIO()
    document = OutlinedDocument(
        buffer, pagesize=landscape(A4), leftMargin=MARGIN_PT_F,
        rightMargin=MARGIN_PT_F, topMargin=MARGIN_PT_F,
        bottomMargin=MARGIN_PT_F, title=content.title_str, author="plat",
        pageCompression=1)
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
    page.page_width, page.page_height = Mm(297), Mm(210)
    for side_str in ("left_margin", "right_margin", "top_margin",
                     "bottom_margin"):
        setattr(page, side_str, Mm(WORD_MARGIN_MM_F))
    document.styles["Normal"].font.size = Pt(10)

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
        heading = document.add_heading(section.title_str, 1)
        heading.paragraph_format.page_break_before = True
        for plot in section.plot_tuple:
            document.add_heading(plot.title_str, 2)
            document.add_picture(io.BytesIO(plot.content_bytes),
                                 height=Mm(WORD_PLOT_HEIGHT_MM_F))
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
