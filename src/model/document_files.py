"""The PDF and Word files of the documents (HLFR-00148).

Both formats are made from the same content. The libraries of this module
are slow to load, so it is only imported when a document is created
(LLFR-00734). It has no user interface code (COR-00009).
"""

import io
import xml.sax.saxutils

import docx
from docx.enum.section import WD_HEADER_FOOTER, WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.parts.hdrftr import FooterPart
from docx.shared import Mm, Pt, RGBColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.platypus import (
    CondPageBreak, HRFlowable, Image, PageBreak, Paragraph,
    SimpleDocTemplate, Table)

from model.criteria import (
    ACCEPTABLE_STR, RESULT_TUPLE, SATISFACTORY_STR, UNACCEPTABLE_STR,
    Criterion, result_ranges)
from model.document_fonts import document_fonts
from model.documents import (
    CASES_TITLE_STR, CRITERIA_NOTE_STR, CRITERIA_TITLE_STR,
    CRITERION_HEADER_TUPLE, DETAIL_HEADER_TUPLE, GREATER_TITLE_STR,
    FAILED_END_STR, INTRODUCTION_STR, LOWER_TITLE_STR, MODELS_END_STR,
    NO_CRITERIA_STR, NO_MODELS_STR, SKIPPED_STR, DocumentContent,
    document_text)

# HLFR-00256: both formats have these sizes, in millimeters.
PAGE_TUPLE = (297.0, 210.0)
SIDE_MARGIN_MM_F = 14.0
TOP_MARGIN_MM_F = 8.0
# LLFR-00752, in points: small, so that the plots can be high. The footer
# is below the bottom margin.
BOTTOM_MARGIN_PT_F = 25.0
FOOTER_PT_F = 12.0
FOOTER_SIZE_PT_F = 7.0
TITLE_SPACE_PT_F = 8.0
TEXT_SIZE_PT_F = 10.0
# HLFR-00231, LLFR-00744: the width and the height of a plot, as shares of
# the width of the page.
PLOT_SHARE_TUPLE = (0.9, 0.9 / 1.54)
# The columns of names and of texts, in millimeters.
DETAIL_WIDTH_TUPLE = (65, 200)
# The blues of the titles of Word, and the size of each level in points.
TITLE_COLOR_STR = "17365D"
RULE_COLOR_STR = "4F81BD"
HEADING_TUPLE = ((14.0, "365F91"), (13.0, "4F81BD"))
# Word gives a line these shares of the size of its letters: those of a
# title, of a list and of any other text.
TITLE_LINE_F, LIST_LINE_F, TEXT_LINE_F = 1.22, 1.17, 1.35
# The space that a title and the first rows of its table need, in points.
TABLE_START_PT_F = 90.0
PART_START_PT_F = 130.0
# LLFR-00777: the colors of the blue table style of Excel.
HEADER_COLOR_STR = "5B9BD5"
BAND_COLOR_STR = "DDEBF7"
LINE_COLOR_STR = "9BC2E6"
NO_COLOR_STR = "FFFFFF"
FOOTER_COLOR_STR = "808080"
# LLFR-00781: light, so that the texts are easy to read.
RESULT_COLOR_DICT = {SATISFACTORY_STR: "D5EDCB", ACCEPTABLE_STR: "FFF2B8",
                     UNACCEPTABLE_STR: "FFCFC9"}
# The columns of the tables of criteria, in millimeters.
CRITERION_WIDTH_TUPLE = (65, 40, 40, 40, 40, 40)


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


def title_size(title_str: str, size_f: float, room_f: float,
               font_str: str) -> float:
    """Find the size of the letters of a title (LLFR-00771).

    Inputs:
        title_str: the title.
        size_f: the size of a title that isn't long, in points.
        room_f: the width of its line, in points.
        font_str: the name that reportlab has for its font.
    Outputs: that size, or a smaller one that fits in one line.
    """
    width_f = pdfmetrics.stringWidth(title_str, font_str, size_f)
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


class PdfStory:
    """What reportlab draws in a PDF document (HLFR-00256).

    It follows the sizes, the spaces and the colors of word_bytes.

    Inputs:
        content: what the document has.

    Attributes:
        part_list: the parts, in their order.
        fonts: the DocumentFonts.
    """

    def __init__(self, content: DocumentContent) -> None:
        """Write the whole document (LLFR-00459).

        Inputs:
            content: see the class.
        Outputs: none.
        """
        self.content = content
        self.part_list = []
        self.fonts = document_fonts(document_text(content))
        self.add_introduction()
        for section in content.section_tuple:
            self.add_section(section)
        for section in content.section_tuple:
            # LLFR-00809, LLFR-00810: after the sections of all the cases.
            title_str = section.title_str + MODELS_END_STR
            self.part_list.append(PageBreak())
            self.add_heading(title_str, 1, (0, title_str))
            self.add_line(section.count_text(), True)
            for name_str in section.model_name_tuple:
                self.add_line(name_str)

    def style(self, is_bold_b: bool = False, size_f: float = TEXT_SIZE_PT_F,
              line_f: float = TEXT_LINE_F, **field_dict) -> ParagraphStyle:
        """Create the style of a paragraph (HLFR-00256, LLFR-00819).

        Inputs:
            is_bold_b: True for bold letters.
            size_f: the size of the letters, in points.
            line_f: the height of a line, as a share of that size.
            field_dict: other fields of ParagraphStyle.
        Outputs: the style.
        """
        return ParagraphStyle("style", **{
            "fontName": (self.fonts.bold_str if is_bold_b
                         else self.fonts.text_str),
            "fontSize": size_f, "leading": size_f * line_f, **field_dict})

    def add(self, text_str: str, style: ParagraphStyle,
            *outline_tuple) -> None:
        """Add a paragraph of plain text (LLFR-00458).

        Inputs:
            text_str: the text.
            style: its style.
            outline_tuple: tuples (level, title) of the navigation panel.
        Outputs: none.
        """
        paragraph = Paragraph(xml.sax.saxutils.escape(text_str), style)
        paragraph.outline_tuple = outline_tuple
        self.part_list.append(paragraph)

    def add_heading(self, title_str: str, level_i: int,
                    *outline_tuple) -> None:
        """Add a heading, in one line (LLFR-00771).

        Inputs:
            title_str: the title.
            level_i: 1 or 2, as in Word.
            outline_tuple: see add.
        Outputs: none.
        """
        size_f, color_str = HEADING_TUPLE[level_i - 1]
        font_str = self.fonts.title_bold_str
        self.add(title_str, self.style(
            size_f=title_size(title_str, size_f, line_width(), font_str),
            fontName=font_str, textColor=f"#{color_str}",
            leading=size_f * TITLE_LINE_F,
            spaceAfter=2 if level_i == 1 else TITLE_SPACE_PT_F),
            *outline_tuple)

    def add_line(self, text_str: str, is_bold_b: bool = False,
                 before_i: int = 0, size_f: float = TEXT_SIZE_PT_F) -> None:
        """Add a line of a list of linear models (LLFR-00804).

        Inputs:
            text_str: its text.
            is_bold_b: True for the lines that name what is below them.
            before_i: the space above it, in points.
            size_f: the size of its letters, in points.
        Outputs: none.
        """
        self.add(text_str, self.style(
            is_bold_b, size_f, LIST_LINE_F, spaceBefore=before_i,
            keepWithNext=int(is_bold_b)))

    def add_table(self, width_tuple: tuple, text_list: list,
                  color_list: list = None) -> None:
        """Add a blue table (LLFR-00777, LLFR-00779, LLFR-00787).

        Inputs:
            width_tuple: the widths of the columns, in millimeters.
            text_list: the texts of each row, the header first. The last
                text of a short row takes the cells that are left.
            color_list: the colors of the cells of each row below the
                header (LLFR-00781), or None for the bands of Excel.
        Outputs: none.
        """
        command_list = [
            ("GRID", (0, 0), (-1, -1), 0.5, f"#{LINE_COLOR_STR}"),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5.4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5.4),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        row_list = []
        last_i = len(width_tuple) - 1
        for row_i, text_tuple in enumerate(text_list):
            is_name_b = len(text_tuple) == 1
            if row_i == 0:
                color_tuple = (HEADER_COLOR_STR,) * len(text_tuple)
            else:
                color_tuple = row_colors(row_i, len(text_tuple), color_list)
            if len(text_tuple) <= last_i:
                command_list.append(
                    ("SPAN", (len(text_tuple) - 1, row_i), (last_i, row_i)))
            if is_name_b:
                # The name of an analysis stays with its first KPI.
                command_list.append(
                    ("NOSPLIT", (0, row_i), (0, row_i + 1)))
            command_list += [
                ("BACKGROUND", (column_i, row_i),
                 (last_i if column_i == len(text_tuple) - 1 else column_i,
                  row_i), f"#{color_str}")
                for column_i, color_str in enumerate(color_tuple)]
            is_kpi_b = color_list is not None and row_i > 0 and not is_name_b
            row_list.append([
                Paragraph(xml.sax.saxutils.escape(text_str), self.style(
                    row_i == 0 or is_name_b,
                    textColor="white" if row_i == 0 else "black",
                    leftIndent=(Mm(4).pt if is_kpi_b and column_i == 0
                                else 0)))
                for column_i, text_str in enumerate(text_tuple)]
                + [""] * (last_i + 1 - len(text_tuple)))
        self.part_list.append(Table(
            row_list, [Mm(width_i).pt for width_i in width_tuple],
            hAlign="LEFT", repeatRows=1, style=command_list))

    def add_introduction(self) -> None:
        """Add the introduction (LLFR-00460, LLFR-00780).

        Inputs: none.
        Outputs: none.
        """
        content = self.content
        self.add(content.title_str, self.style(
            size_f=26, line_f=TITLE_LINE_F, fontName=self.fonts.title_str,
            textColor=f"#{TITLE_COLOR_STR}"))
        self.part_list.append(HRFlowable(
            "100%", 1, color=f"#{RULE_COLOR_STR}", spaceBefore=4,
            spaceAfter=15))
        self.add_heading(INTRODUCTION_STR, 1, (0, INTRODUCTION_STR))
        self.add_table(DETAIL_WIDTH_TUPLE,
                       [DETAIL_HEADER_TUPLE, *content.detail_tuple])
        part_style = self.style(True, 13, spaceBefore=12, spaceAfter=10)
        self.part_list.append(CondPageBreak(PART_START_PT_F))
        self.add(CRITERIA_TITLE_STR, part_style)
        for title_str, criterion_list in criteria_parts(content):
            row_list = criteria_table_rows(criterion_list)
            self.part_list.append(CondPageBreak(TABLE_START_PT_F))
            self.add(title_str, self.style(True, spaceBefore=8,
                                           spaceAfter=4))
            self.add_table(CRITERION_WIDTH_TUPLE, [
                CRITERION_HEADER_TUPLE, *(row[0] for row in row_list)],
                [row[1] for row in row_list])
        # LLFR-00636: without criteria, the part isn't left empty.
        self.add(CRITERIA_NOTE_STR if content.criterion_tuple
                 else NO_CRITERIA_STR,
                 self.style(spaceBefore=4, spaceAfter=10))
        self.part_list.append(CondPageBreak(PART_START_PT_F))
        self.add(CASES_TITLE_STR, part_style)
        for section in content.section_tuple:
            self.part_list.append(CondPageBreak(TABLE_START_PT_F))
            self.add(section.title_str, self.style(True, spaceBefore=10,
                                                   spaceAfter=10))
            self.add_table(DETAIL_WIDTH_TUPLE,
                           [DETAIL_HEADER_TUPLE, *section.detail_tuple])

    def add_section(self, section) -> None:
        """Add the plots of a case (HLFR-00149, LLFR-00457).

        Inputs:
            section: the DocumentSection.
        Outputs: none.
        """
        self.part_list.append(PageBreak())
        self.add_heading(section.title_str, 1, (0, section.title_str))
        for plot_i, plot in enumerate(section.plot_tuple):
            if plot_i > 0:
                self.part_list.append(PageBreak())
            self.add_heading(plot.title_str, 2, (1, plot.title_str))
            self.part_list.append(Image(
                io.BytesIO(plot.content_bytes),
                *plot_size(plot.content_bytes, Mm(PAGE_TUPLE[0]).pt)))
            if plot.failed_dict:
                self.add_failed(plot)

    def add_failed(self, plot) -> None:
        """Add the two lists below a plot (LLFR-00800 to LLFR-00806).

        Inputs:
            plot: the DocumentPlot, with criteria.
        Outputs: none.
        """
        self.part_list.append(PageBreak())
        self.add_line(plot.title_str + FAILED_END_STR, True, size_f=13)
        indent_f = Mm(6).pt
        model_style = self.style(
            line_f=LIST_LINE_F, spaceBefore=3, leftIndent=indent_f,
            firstLineIndent=-indent_f)
        for result_str, model_list in plot.failed_dict.items():
            self.add_line(f"{result_str.capitalize()} ({len(model_list)})",
                          True, 10, 11)
            if not model_list:
                self.add_line(NO_MODELS_STR)
            for model in model_list:
                # LLFR-00815: the name and its criteria are one line.
                missed_str = ", ".join(
                    "{} = <font backColor='#{}'>{}</font>{}".format(*map(
                        xml.sax.saxutils.escape, (
                            missed.kpi_str,
                            RESULT_COLOR_DICT[missed.result_str],
                            missed.value_str, missed.end_text())))
                    for missed in model.missed_tuple)
                name_str = xml.sax.saxutils.escape(model.name_str)
                self.part_list.append(Paragraph(
                    f"<font name='{self.fonts.bold_str}'>{name_str}</font> "
                    f"[{missed_str}]", model_style))


def line_width() -> float:
    """Return the width of a line of a page (LLFR-00771).

    Inputs: none.
    Outputs: the width between the margins, in points.
    """
    return Mm(PAGE_TUPLE[0] - 2 * SIDE_MARGIN_MM_F).pt


def pdf_bytes(content: DocumentContent) -> bytes:
    """Build a PDF document (HLFR-00256).

    Inputs:
        content: what the document has.
    Outputs: the content of the file.
    """
    story = PdfStory(content)
    page_width_f, page_height_f = (Mm(side_f).pt for side_f in PAGE_TUPLE)
    side_f = Mm(SIDE_MARGIN_MM_F).pt

    def draw_footer(canvas, document) -> None:
        """Write the title and the number of the page (LLFR-00818).

        Inputs:
            canvas: the page of reportlab.
            document: the document.
        Outputs: none.
        """
        canvas.setFont(story.fonts.text_str, FOOTER_SIZE_PT_F)
        canvas.setFillColor(f"#{FOOTER_COLOR_STR}")
        # Word puts the bottom of the line there, not that of the letters.
        bottom_f = FOOTER_PT_F + 0.2 * FOOTER_SIZE_PT_F
        canvas.drawString(side_f, bottom_f, content.title_str)
        canvas.drawRightString(page_width_f - side_f, bottom_f,
                               str(document.page))

    buffer = io.BytesIO()
    # reportlab leaves 6 more points at each side of a page.
    document = OutlinedDocument(
        buffer, pagesize=(page_width_f, page_height_f),
        leftMargin=side_f - 6, rightMargin=side_f - 6,
        topMargin=Mm(TOP_MARGIN_MM_F).pt - 6,
        bottomMargin=BOTTOM_MARGIN_PT_F - 6, title=content.title_str,
        author="plat", pageCompression=1)
    document.build(story.part_list, onFirstPage=lambda canvas, page: (
        canvas.showOutline(), draw_footer(canvas, page)),
        onLaterPages=draw_footer)
    return buffer.getvalue()


def add_element(parent, name_str: str, **value_dict):
    """Add an element to the XML of a Word document (LLFR-00777).

    Inputs:
        parent: the element that receives it.
        name_str: its name, without the prefix of Word.
        value_dict: its attributes, also without the prefix.
    Outputs: the new element.
    """
    element = OxmlElement(f"w:{name_str}")
    for key_str, value_str in value_dict.items():
        element.set(qn(f"w:{key_str}"), value_str)
    parent.append(element)
    return element


def criterion_cells(criterion: Criterion) -> tuple:
    """Give the row of a KPI in a table of criteria (LLFR-00780).

    Inputs:
        criterion: its criteria.
    Outputs: a tuple (texts, colors) of its cells. Skipped criteria have
        only two cells, the second one without color (LLFR-00782).
    """
    if criterion.is_skipped_b:
        return (criterion.kpi_str, SKIPPED_STR), (NO_COLOR_STR,) * 2
    range_dict = result_ranges(criterion)
    # HLFR-00191: a NaN and an infinite value have the color of a result.
    special_tuple = (criterion.nan_result_str, criterion.infinite_result_str)
    color_list = [RESULT_COLOR_DICT[result_str] if range_dict[result_str]
                  else NO_COLOR_STR for result_str in RESULT_TUPLE]
    return ((criterion.kpi_str, *range_dict.values(),
             *(result_str.capitalize() for result_str in special_tuple)),
            (NO_COLOR_STR, *color_list,
             *(RESULT_COLOR_DICT[result_str]
               for result_str in special_tuple)))


def criteria_table_rows(criterion_list: list) -> list:
    """Give the rows of a table of criteria (LLFR-00780).

    Inputs:
        criterion_list: the Criterion objects of the table.
    Outputs: tuples (texts, colors), with the name of each analysis in a
        row of only one cell, above its KPIs.
    """
    analysis_dict = {}
    for criterion in criterion_list:
        analysis_dict.setdefault(criterion.analysis_name_str,
                                 []).append(criterion_cells(criterion))
    row_list = []
    for name_str, cells_list in analysis_dict.items():
        row_list += [((name_str,), (BAND_COLOR_STR,)), *cells_list]
    return row_list


def criteria_parts(content: DocumentContent) -> list:
    """Split the criteria into their two tables (LLFR-00780).

    Inputs:
        content: what the document has.
    Outputs: tuples (title, Criterion objects), without the empty ones.
    """
    part_list = [
        (title_str, [criterion for criterion in content.criterion_tuple
                     if criterion.is_greater_better() == is_greater_b])
        for title_str, is_greater_b in ((GREATER_TITLE_STR, True),
                                        (LOWER_TITLE_STR, False))]
    return [part for part in part_list if part[1]]


def row_colors(row_i: int, count_i: int, color_list: list) -> tuple:
    """Choose the colors of a row below the header (LLFR-00777).

    Inputs:
        row_i: its number, 1 for the first one.
        count_i: how many cells it has.
        color_list: the colors of each row (LLFR-00781), or None.
    Outputs: the color of each cell.
    """
    if color_list is not None:
        return color_list[row_i - 1]
    # The first row below the header has the color, as in Excel.
    return (BAND_COLOR_STR if row_i % 2 else NO_COLOR_STR,) * count_i


def style_table(table, color_list: list = None) -> None:
    """Give a table the look of a blue table of Excel (LLFR-00777).

    Inputs:
        table: a table of python-docx, whose first row is the header.
        color_list: the colors of the cells of each row below the header
            (LLFR-00781), or None for the bands of Excel.
    Outputs: none.
    """
    borders = OxmlElement("w:tblBorders")
    # Word needs the elements in the order of its format.
    table._tbl.tblPr.insert_element_before(
        borders, "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook")
    for side_str in ("top", "left", "bottom", "right", "insideH", "insideV"):
        add_element(borders, side_str, val="single", sz="4", space="0",
                    color=LINE_COLOR_STR)
    for row_i, row in enumerate(table.rows):
        row_properties = row._tr.get_or_add_trPr()
        add_element(row_properties, "cantSplit")
        if row_i == 0:
            # LLFR-00779: Word repeats it on the next pages.
            add_element(row_properties, "tblHeader")
        if row_i == 0:
            color_tuple = (HEADER_COLOR_STR,) * len(row.cells)
            for cell in row.cells:
                # LLFR-00787: it never ends a page alone.
                cell.paragraphs[0].paragraph_format.keep_with_next = True
                font = cell.paragraphs[0].runs[0].font
                font.bold = True
                font.color.rgb = RGBColor(255, 255, 255)
        else:
            color_tuple = row_colors(row_i, len(row.cells), color_list)
        # Joined cells are only one element here.
        for cell_element, color_str in zip(row._tr.tc_lst, color_tuple):
            add_element(cell_element.get_or_add_tcPr(), "shd", val="clear",
                        color="auto", fill=color_str)


def add_word_footer(document, title_str: str) -> None:
    """Add the footer of a Word document (LLFR-00818).

    Inputs:
        document: the document of python-docx.
        title_str: the title of the document.
    Outputs: none.
    """
    page = document.sections[0]
    page.footer_distance = Pt(FOOTER_PT_F)
    # python-docx reads its own empty footer through a folder that the
    # executables of PyInstaller don't have, so this one is made here.
    package = document.part.package
    footer_part = FooterPart(
        package.next_partname("/word/footer%d.xml"),
        CONTENT_TYPE.WML_FOOTER,
        parse_xml(f"<w:ftr {nsdecls('w')}><w:p/></w:ftr>"), package)
    page._sectPr.add_footerReference(
        WD_HEADER_FOOTER.PRIMARY,
        document.part.relate_to(footer_part, RELATIONSHIP_TYPE.FOOTER))
    paragraph = page.footer.paragraphs[0]
    # The style of the footers of Word has other places for the tabs.
    paragraph.style = document.styles["Normal"]
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.line_spacing = 1.0
    paragraph.paragraph_format.tab_stops.add_tab_stop(
        Pt(line_width()), WD_TAB_ALIGNMENT.RIGHT)
    run_list = [paragraph.add_run(f"{title_str}\t"), paragraph.add_run("1")]
    for run in run_list:
        run.font.size = Pt(FOOTER_SIZE_PT_F)
        run.font.color.rgb = RGBColor.from_string(FOOTER_COLOR_STR)
    # Word writes the number of each page in place of the 1.
    add_element(paragraph._p, "fldSimple", instr="PAGE").append(
        run_list[1]._r)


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
    page.page_width, page.page_height = map(Mm, PAGE_TUPLE)
    page.left_margin = page.right_margin = Mm(SIDE_MARGIN_MM_F)
    page.top_margin = Mm(TOP_MARGIN_MM_F)
    page.bottom_margin = Pt(BOTTOM_MARGIN_PT_F)
    fonts = document_fonts(document_text(content))
    for level_i, before_i, after_i in ((1, 0, 2), (2, 2, TITLE_SPACE_PT_F)):
        # LLFR-00752: the two titles and the plot share a page.
        title_format = document.styles[f"Heading {level_i}"].paragraph_format
        title_format.space_before = Pt(before_i)
        title_format.space_after = Pt(after_i)
        title_format.line_spacing = 1.0
    document.styles["Normal"].font.size = Pt(TEXT_SIZE_PT_F)
    add_word_footer(document, content.title_str)

    def add_title(title_str: str, level_i: int):
        """Add a title above a plot, in one line (LLFR-00771).

        Inputs:
            title_str: the title.
            level_i: its level in the navigation panel.
        Outputs: the paragraph.
        """
        heading = document.add_heading(title_str, level_i)
        font = document.styles[f"Heading {level_i}"].font
        size_f = title_size(title_str, font.size.pt, line_width(),
                            fonts.title_bold_str)
        if size_f < font.size.pt:
            heading.runs[0].font.size = Pt(size_f)
        return heading

    def add_table(width_tuple: tuple, text_list: list):
        """Add a table without its colors (LLFR-00777).

        Inputs:
            width_tuple: the widths of the columns, in millimeters.
            text_list: the texts of each row. The last text of a short row
                takes the cells that are left.
        Outputs: the table.
        """
        table = document.add_table(0, len(width_tuple))
        table.autofit = False
        # Some programs only read the widths of the columns.
        for column, width_i in zip(table.columns, width_tuple):
            column.width = Mm(width_i)
        for text_tuple in text_list:
            cell_tuple = table.add_row().cells
            for cell, width_i in zip(cell_tuple, width_tuple):
                cell.width = Mm(width_i)
            if len(text_tuple) < len(width_tuple):
                cell_tuple[len(text_tuple) - 1].merge(cell_tuple[-1])
            for cell, text_str in zip(cell_tuple, text_tuple):
                cell.text = text_str
                cell_format = cell.paragraphs[0].paragraph_format
                cell_format.space_before = cell_format.space_after = Pt(2)
        return table

    def add_criteria(title_str: str, criterion_list: list) -> None:
        """Add one of the two tables of criteria (LLFR-00780).

        Inputs:
            title_str: its title.
            criterion_list: its Criterion objects.
        Outputs: none.
        """
        title_paragraph = document.add_paragraph()
        title_paragraph.add_run(title_str).bold = True
        title_paragraph.paragraph_format.keep_with_next = True
        title_paragraph.paragraph_format.space_before = Pt(8)
        title_paragraph.paragraph_format.space_after = Pt(4)
        row_list = criteria_table_rows(criterion_list)
        table = add_table(CRITERION_WIDTH_TUPLE, [
            CRITERION_HEADER_TUPLE, *(row[0] for row in row_list)])
        for row, (text_tuple, _) in zip(table.rows[1:], row_list):
            paragraph = row.cells[0].paragraphs[0]
            if len(text_tuple) == 1:
                paragraph.runs[0].bold = True
                # The name of an analysis stays with its first KPI.
                paragraph.paragraph_format.keep_with_next = True
            else:
                paragraph.paragraph_format.left_indent = Mm(4)
        style_table(table, [row[1] for row in row_list])

    def add_details(detail_tuple: tuple) -> None:
        """Add a table of names and texts (LLFR-00460, LLFR-00778).

        Inputs:
            detail_tuple: tuples (name, text).
        Outputs: none.
        """
        style_table(add_table(DETAIL_WIDTH_TUPLE,
                              [DETAIL_HEADER_TUPLE, *detail_tuple]))

    def add_line(text_str: str, is_bold_b: bool = False,
                 before_i: int = 0):
        """Add a line of a list of linear models (LLFR-00804).

        Inputs:
            text_str: its text.
            is_bold_b: True for the lines that name what is below them.
            before_i: the space above it, in points.
        Outputs: the paragraph.
        """
        line = document.add_paragraph()
        line.add_run(text_str).bold = is_bold_b
        line_format = line.paragraph_format
        line_format.space_before = Pt(before_i)
        line_format.space_after = Pt(0)
        line_format.line_spacing = 1.0
        line_format.keep_with_next = is_bold_b
        return line

    def add_failed(plot) -> None:
        """Add the two lists below a plot (LLFR-00800 to LLFR-00806).

        Inputs:
            plot: the DocumentPlot.
        Outputs: none. A plot without criteria has no lists.
        """
        if not plot.failed_dict:
            return
        title = add_line(plot.title_str + FAILED_END_STR, True)
        title.runs[0].font.size = Pt(13)
        title.paragraph_format.page_break_before = True
        for result_str, model_list in plot.failed_dict.items():
            add_line(f"{result_str.capitalize()} ({len(model_list)})",
                     True, 10).runs[0].font.size = Pt(11)
            if not model_list:
                add_line(NO_MODELS_STR)
            for model in model_list:
                # LLFR-00815: the name and its criteria are one line.
                line = add_line(model.name_str, True, 3)
                line.paragraph_format.keep_with_next = False
                line.paragraph_format.left_indent = Mm(6)
                line.paragraph_format.first_line_indent = Mm(-6)
                start_str = " ["
                for missed in model.missed_tuple:
                    line.add_run(f"{start_str}{missed.kpi_str} = ")
                    add_element(
                        line.add_run(missed.value_str)._r.get_or_add_rPr(),
                        "shd", val="clear", color="auto",
                        fill=RESULT_COLOR_DICT[missed.result_str])
                    line.add_run(missed.end_text())
                    start_str = ", "
                line.add_run("]")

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
    for title_str, criterion_list in criteria_parts(content):
        add_criteria(title_str, criterion_list)
    if content.criterion_tuple:
        note_paragraph = document.add_paragraph(CRITERIA_NOTE_STR)
        note_paragraph.paragraph_format.space_before = Pt(4)
    else:
        # LLFR-00636: the part isn't left empty.
        document.add_paragraph(NO_CRITERIA_STR)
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
        for plot_i, plot in enumerate(section.plot_tuple):
            plot_title = add_title(plot.title_str, 2)
            # After short lists, the page has room for the title only.
            plot_title.paragraph_format.page_break_before = plot_i > 0
            document.add_picture(
                io.BytesIO(plot.content_bytes),
                *map(Mm, plot_size(plot.content_bytes, PAGE_TUPLE[0])))
            # The plot and its titles fill almost the whole page.
            plot_format = document.paragraphs[-1].paragraph_format
            plot_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
            plot_format.line_spacing = 1.0
            plot_format.space_after = Pt(0)
            add_failed(plot)
    for section in content.section_tuple:
        # LLFR-00809, LLFR-00810: after the sections of all the cases.
        heading = add_title(section.title_str + MODELS_END_STR, 1)
        heading.paragraph_format.page_break_before = True
        add_line(section.count_text(), True)
        for name_str in section.model_name_tuple:
            add_line(name_str)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
