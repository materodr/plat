"""The first two tabs of a summary table file (HLFR-00265, HLFR-00266).

They show what the documents also have: the introduction and the envelope
images. This module has no user interface code (COR-00009).
"""

import io
import math

from model.documents import (
    CASES_TITLE_STR, CRITERIA_NOTE_STR, CRITERIA_TITLE_STR,
    CRITERION_HEADER_TUPLE, DETAIL_HEADER_TUPLE, INTRODUCTION_STR,
    NO_CRITERIA_STR, DocumentContent)
from model.introduction_tables import (
    CRITERION_WIDTH_TUPLE, HEADER_COLOR_STR, HEADING_TUPLE, LINE_COLOR_STR,
    RULE_COLOR_STR, TITLE_COLOR_STR, criteria_parts, criteria_table_rows,
    row_colors)

IMAGES_TAB_STR = "envelope_images"
NO_IMAGES_STR = "No case has envelope images."
MISSING_IMAGE_STR = (
    "The PNG file of this image is missing. Run the case again with the "
    "option of the PNG files.")
# HLFR-00266: the fonts of the documents.
TEXT_FONT_STR, TITLE_FONT_STR = "Cambria", "Calibri"
TEXT_SIZE_I = 10
# Excel measures its columns in digits of 7 pixels, with 5 more of margin.
DIGIT_PIXELS_I, MARGIN_PIXELS_I = 7, 5
PIXELS_IN_MM_F = 96 / 25.4
POINTS_IN_PIXEL_F = 0.75
# How many letters fit in a millimeter, a little less than the real ones,
# so that no text is cut.
LETTERS_IN_MM_F = 0.58
LINE_HEIGHT_PT_F = 13.5
# LLFR-00859: the space of an image, with the shape of the plots, and the
# space around it, in pixels.
IMAGE_WIDTH_I, IMAGE_HEIGHT_I, IMAGE_SPACE_I = 640, 416, 10


def column_width(pixel_f: float) -> float:
    """Convert a width to the unit of Excel (LLFR-00857).

    Inputs:
        pixel_f: the width, in pixels.
    Outputs: the width of the column.
    """
    return (pixel_f - MARGIN_PIXELS_I) / DIGIT_PIXELS_I


def write_text(cell, text_str: str, is_bold_b: bool = False,
               size_f: float = TEXT_SIZE_I, color_str: str = "000000",
               font_str: str = TEXT_FONT_STR) -> None:
    """Write a text in a cell (LLFR-00857).

    Inputs:
        cell: the cell of openpyxl.
        text_str: the text.
        is_bold_b, size_f, color_str, font_str: the look of its letters.
    Outputs: none.
    """
    # LLFR-00734: not needed to open the app.
    from openpyxl.styles import Font
    cell.value = text_str
    # A name that starts with "=" isn't a formula.
    cell.data_type = "s"
    cell.font = Font(name=font_str, bold=is_bold_b, size=size_f,
                     color=color_str)


class IntroductionSheet:
    """The tab of the introduction (HLFR-00266, LLFR-00633).

    Inputs:
        sheet: the empty sheet of openpyxl.

    Attributes:
        row_i: the next empty row.
    """

    def __init__(self, sheet) -> None:
        """Prepare the columns (LLFR-00857).

        Inputs:
            sheet: see the class.
        Outputs: none.
        """
        from openpyxl.utils import get_column_letter
        self.sheet = sheet
        self.row_i = 1
        for column_i, width_i in enumerate(CRITERION_WIDTH_TUPLE, 1):
            sheet.column_dimensions[get_column_letter(column_i)].width = (
                column_width(width_i * PIXELS_IN_MM_F))

    def add_title(self, text_str: str, size_f: float = TEXT_SIZE_I,
                  is_bold_b: bool = True, **look_dict) -> None:
        """Add a line outside the tables (LLFR-00857).

        Inputs:
            text_str: the text.
            size_f, is_bold_b, look_dict: see write_text.
        Outputs: none.
        """
        write_text(self.sheet.cell(self.row_i, 1), text_str, is_bold_b,
                   size_f, **look_dict)
        self.sheet.row_dimensions[self.row_i].height = 1.5 * size_f
        self.row_i += 1

    def add_table(self, text_list: list, color_list: list = None) -> None:
        """Add a blue table and an empty row (LLFR-00777, LLFR-00781).

        Inputs:
            text_list: the texts of each row, the header first. The last
                text of a short row takes the cells that are left.
            color_list: the colors of the cells of each row below the
                header, or None for the bands of Excel.
        Outputs: none.
        """
        from openpyxl.styles import Alignment, Border, PatternFill, Side
        line = Side("thin", color=LINE_COLOR_STR)
        border = Border(line, line, line, line)
        last_i = len(CRITERION_WIDTH_TUPLE)
        for place_i, text_tuple in enumerate(text_list):
            count_i = len(text_tuple)
            is_name_b = count_i == 1
            color_tuple = ((HEADER_COLOR_STR,) * count_i if place_i == 0
                           else row_colors(place_i, count_i, color_list))
            is_kpi_b = (color_list is not None and place_i > 0
                        and not is_name_b)
            line_i = 1
            for column_i in range(1, last_i + 1):
                cell = self.sheet.cell(self.row_i, column_i)
                cell.border = border
                cell.fill = PatternFill(
                    "solid", fgColor=color_tuple[min(column_i, count_i) - 1])
                if column_i > count_i:
                    continue
                text_str = text_tuple[column_i - 1]
                write_text(cell, text_str, place_i == 0 or is_name_b,
                           color_str="FFFFFF" if place_i == 0 else "000000")
                cell.alignment = Alignment(
                    wrap_text=True, vertical="top",
                    indent=int(is_kpi_b and column_i == 1))
                width_i = (sum(CRITERION_WIDTH_TUPLE[column_i - 1:])
                           if column_i == count_i
                           else CRITERION_WIDTH_TUPLE[column_i - 1])
                # Excel doesn't fit the height of joined cells.
                line_i = max(line_i, math.ceil(
                    len(text_str) / (width_i * LETTERS_IN_MM_F)))
            if count_i < last_i:
                self.sheet.merge_cells(
                    start_row=self.row_i, end_row=self.row_i,
                    start_column=count_i, end_column=last_i)
            self.sheet.row_dimensions[self.row_i].height = (
                line_i * LINE_HEIGHT_PT_F + 4)
            self.row_i += 1
        self.row_i += 1


def write_introduction(sheet, content: DocumentContent) -> None:
    """Write the tab of the introduction (HLFR-00199, HLFR-00266).

    Inputs:
        sheet: the empty sheet of openpyxl.
        content: what the documents have.
    Outputs: none. The parts have the order of those of the documents.
    """
    from openpyxl.styles import Border, Side
    page = IntroductionSheet(sheet)
    page.add_title(content.title_str, 26, False, color_str=TITLE_COLOR_STR,
                   font_str=TITLE_FONT_STR)
    for column_i in range(1, len(CRITERION_WIDTH_TUPLE) + 1):
        sheet.cell(1, column_i).border = Border(
            bottom=Side("medium", color=RULE_COLOR_STR))
    page.row_i += 1
    size_f, color_str = HEADING_TUPLE[0]
    page.add_title(INTRODUCTION_STR, size_f, color_str=color_str,
                   font_str=TITLE_FONT_STR)
    page.add_table([DETAIL_HEADER_TUPLE, *content.detail_tuple])
    page.add_title(CRITERIA_TITLE_STR, 13)
    for title_str, criterion_list in criteria_parts(content):
        page.add_title(title_str)
        row_list = criteria_table_rows(criterion_list)
        page.add_table([CRITERION_HEADER_TUPLE, *(row[0] for row in row_list)],
                       [row[1] for row in row_list])
    # LLFR-00786, LLFR-00636: the note, or that there are no criteria.
    page.add_title(CRITERIA_NOTE_STR if content.criterion_tuple
                   else NO_CRITERIA_STR, is_bold_b=False)
    page.row_i += 1
    page.add_title(CASES_TITLE_STR, 13)
    for section in content.section_tuple:
        page.add_title(section.title_str)
        page.add_table([DETAIL_HEADER_TUPLE, *section.detail_tuple])


def write_images(sheet, content: DocumentContent) -> None:
    """Write the tab of the envelope images (HLFR-00265).

    Inputs:
        sheet: the empty sheet of openpyxl.
        content: what the documents have.
    Outputs: none. Each case with images has a row with its name, one with
        them, one with their texts (LLFR-00858) and an empty one.
    """
    from openpyxl.drawing.image import Image
    from openpyxl.styles import Alignment
    for letter_str in "AB":
        sheet.column_dimensions[letter_str].width = column_width(
            IMAGE_WIDTH_I + 2 * IMAGE_SPACE_I)
    section_list = [section for section in content.section_tuple
                    if section.image_tuple]
    if not section_list:
        # LLFR-00860: the tab isn't left empty.
        write_text(sheet["A1"], NO_IMAGES_STR)
    for section_i, section in enumerate(section_list):
        row_i = 1 + 4 * section_i
        write_text(sheet.cell(row_i, 1), section.title_str, True, 13)
        sheet.row_dimensions[row_i].height = 20
        sheet.row_dimensions[row_i + 1].height = POINTS_IN_PIXEL_F * (
            IMAGE_HEIGHT_I + IMAGE_SPACE_I)
        for column_i, image in enumerate(section.image_tuple, 1):
            cell = sheet.cell(row_i + 1, column_i)
            if image.content_bytes:
                picture = Image(io.BytesIO(image.content_bytes))
                # LLFR-00859: one with another shape isn't deformed.
                scale_f = min(IMAGE_WIDTH_I / picture.width,
                              IMAGE_HEIGHT_I / picture.height)
                picture.width = round(picture.width * scale_f)
                picture.height = round(picture.height * scale_f)
                sheet.add_image(picture, cell.coordinate)
            else:
                # LLFR-00861: the file is still created.
                write_text(cell, MISSING_IMAGE_STR)
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            text_cell = sheet.cell(row_i + 2, column_i)
            write_text(text_cell, image.text_str)
            text_cell.alignment = Alignment(wrap_text=True, vertical="top")
        sheet.row_dimensions[row_i + 2].height = LINE_HEIGHT_PT_F * max(
            image.text_str.count("\n") + 1 for image in section.image_tuple)
