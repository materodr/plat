"""The tables of the introduction, for all the formats (HLFR-00266).

The documents and the summary table files draw them with the same texts,
sizes and colors. This module has no user interface code (COR-00009) and
loads no slow library.
"""

from model.criteria import (
    ACCEPTABLE_STR, RESULT_TUPLE, SATISFACTORY_STR, UNACCEPTABLE_STR,
    Criterion, result_ranges)
from model.documents import (
    GREATER_TITLE_STR, LOWER_TITLE_STR, SKIPPED_STR, DocumentContent)

# The columns of names and of texts, in millimeters.
DETAIL_WIDTH_TUPLE = (65, 200)
# The blues of the titles of Word, and the size of each level in points.
TITLE_COLOR_STR = "17365D"
RULE_COLOR_STR = "4F81BD"
HEADING_TUPLE = ((14.0, "365F91"), (13.0, "4F81BD"))
# LLFR-00777: the colors of the blue table style of Excel.
HEADER_COLOR_STR = "5B9BD5"
BAND_COLOR_STR = "DDEBF7"
LINE_COLOR_STR = "9BC2E6"
NO_COLOR_STR = "FFFFFF"
# LLFR-00781: light, so that the texts are easy to read.
RESULT_COLOR_DICT = {SATISFACTORY_STR: "D5EDCB", ACCEPTABLE_STR: "FFF2B8",
                     UNACCEPTABLE_STR: "FFCFC9"}
# The columns of the tables of criteria, in millimeters.
CRITERION_WIDTH_TUPLE = (65, 40, 40, 40, 40, 40)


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
