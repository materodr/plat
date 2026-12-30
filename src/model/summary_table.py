"""The summary tables, one Excel file for each manager (HLFR-00152).

This module has no user interface code (COR-00009).
"""

import dataclasses
import io
import math
import re

from model.analysis_manager import column_title
from model.criteria import (
    ACCEPTABLE_STR, SATISFACTORY_STR, UNACCEPTABLE_STR, worst_result)
from model.documents import INTRODUCTION_STR
from model.envelope_filter import EnvelopeFilter
from model.files import FileProblem
from model.filtering import FilterData, filter_columns, filter_values
from model.mat_cells import cell_rows
from model.model_index import ModelIndex
from model.result_cases import ResultCase
from model.siso_matrix import base_name

# LLFR-00462: the limit of Excel, and what the name of a tab can't have.
TAB_LENGTH_I = 31
TAB_PATTERN_STR = r"[\\/*?:\[\]]"
MODEL_TITLE_STR = "linear model"
HEADER_COLOR_STR = "E4E8EC"
# HLFR-00194: the text must be read over them.
RESULT_FILL_DICT = {SATISFACTORY_STR: "A9D99B", ACCEPTABLE_STR: "FFE680",
                    UNACCEPTABLE_STR: "FF9C94"}
NAME_WIDTH_I = 42
TEXT_WIDTH_I = 110
MINIMUM_WIDTH_I = 12
HEADER_WIDTH_I = 18
# Three decimals would show less than one digit of a smaller number.
SMALL_NUMBER_F = 0.01


class MissingVariables(Exception):
    """The variables that a subindex lacks, as its text (LLFR-00467)."""


@dataclasses.dataclass(frozen=True)
class CaseTable:
    """The tab of one case.

    Inputs:
        name_str: the title of the section of the case (LLFR-00462).
        row_list: its rows, the first of which has the titles.
        result_list: for each row, the result of each cell, or "" for a
            cell without color (LLFR-00632).
    """

    name_str: str
    row_list: list
    result_list: list


def case_table(case: ResultCase, envelope_filter: EnvelopeFilter,
               variable_list: list, result_dict: dict) -> CaseTable:
    """Build the table of a case (HLFR-00164).

    Inputs:
        case: the results.
        envelope_filter: the sub-filter, or None for all the models.
        variable_list: the variables of the definition.
        result_dict: the results of the KPIs, as AnalysisManager has them.
    Outputs: the table. Raises MissingVariables when the subindex lacks
        a variable (LLFR-00467) and FileProblem when it isn't valid.
    """
    subindex_list = case.subindex_list
    model_count_i = len(cell_rows(case.kpi_array)) - 1
    # LLFR-00417: the two matrices have the same models in the same order.
    if len(subindex_list) != model_count_i + 1:
        raise FileProblem("Its subindex is missing or doesn't have the "
                          "linear models of its KPIs.")
    needed_list = list(variable_list)
    if envelope_filter is not None:
        needed_list += envelope_filter.variables()
    missing_list = [name_str for name_str in dict.fromkeys(needed_list)
                    if name_str not in subindex_list[0][1:]]
    if missing_list:
        raise MissingVariables(", ".join(missing_list))
    # The rows are told apart by their place, as a name can be repeated.
    index = ModelIndex(subindex_list[0][1:], {
        place_i: row[1:] for place_i, row in enumerate(subindex_list[1:])})
    place_list = list(index.value_dict)
    if envelope_filter is not None:
        # HLFR-00144: the same comparison as in the filtering panel.
        filter_data = FilterData(None, index, envelope_filter)
        column_list = filter_columns(filter_data)
        place_list = [
            place_i for place_i in place_list if envelope_filter.passes(
                *filter_values(filter_data, place_i, column_list))]
    column_dict, color_dict = kpi_columns(case, result_dict)
    variable_place_list = [index.variable_list.index(name_str)
                           for name_str in variable_list]
    row_list = [[MODEL_TITLE_STR, *variable_list, *column_dict]]
    result_list = [[""] * len(row_list[0])]
    for place_i in place_list:
        row_list.append([
            # LLFR-00465: neither the folder nor the extension.
            base_name(str(subindex_list[place_i + 1][0])),
            *(index.value_dict[place_i][column_i]
              for column_i in variable_place_list),
            *(value_list[place_i] for value_list in column_dict.values())])
        color_list = [color_dict[title_str][place_i]
                      for title_str in column_dict]
        # HLFR-00198: the name joins all the KPIs of the linear model.
        result_list.append([worst_result(list(filter(None, color_list))),
                            *[""] * len(variable_list), *color_list])
    return CaseTable(case.section_str, row_list, result_list)


def kpi_columns(case: ResultCase, result_dict: dict) -> tuple:
    """Give each KPI a column of its own (LLFR-00463).

    Inputs:
        case: the results.
        result_dict: see case_table.
    Outputs: a tuple (the values of the linear models, their results), both
        by the title of the column. The KPIs that two analyses share are
        there once (LLFR-00464), as are their criteria (HLFR-00192).
    """
    column_dict = {}
    color_dict = {}
    model_count_i = case.kpi_array.shape[0] - 1
    for column_i, title in enumerate(cell_rows(case.kpi_array)[0][1:], 1):
        siso_str, definition = case.split_title(title)
        # LLFR-00559: the KPIs of a custom analysis are others.
        start_str = (f"{siso_str}, {definition.name_str}"
                     if definition.is_custom() else siso_str)
        model_result_list = result_dict.get(
            column_title(siso_str, definition.name_str))
        for model_i in range(model_count_i):
            # LLFR-00363: a text says that the analysis has no KPIs.
            for row in cell_rows(case.kpi_array[model_i + 1, column_i]):
                title_str = f"{start_str}, {row[0]}"
                column_dict.setdefault(title_str, [
                    math.nan] * model_count_i)[model_i] = row[1]
                color_list = color_dict.setdefault(title_str,
                                                   [""] * model_count_i)
                if model_result_list:
                    color_list[model_i] = model_result_list[model_i].get(
                        row[0], "")
    return column_dict, color_dict


def excel_value(value):
    """Write a value as Excel can hold it (LLFR-00466).

    Inputs:
        value: a text or a number.
    Outputs: the same one, or "Inf", "-Inf" or "NaN".
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "NaN"
    if isinstance(value, float) and math.isinf(value):
        return "Inf" if value > 0 else "-Inf"
    return value


def tab_names(name_list: list) -> list:
    """Name the tabs of a file (LLFR-00462).

    Inputs:
        name_list: the names of the cases.
    Outputs: a name for each one, which Excel accepts. The end of a long
        name stays, because it has the configuration.
    """
    tab_list = []
    for name_str in name_list:
        # Excel doesn't take an apostrophe at either end.
        clean_str = re.sub(TAB_PATTERN_STR, "_", name_str)
        tab_str = clean_str[-TAB_LENGTH_I:].strip("'") or "case"
        number_i = 2
        # Excel sees no difference between "a" and "A".
        while tab_str.lower() in map(str.lower, tab_list):
            end_str = f"_{number_i}"
            tab_str = (clean_str[-(TAB_LENGTH_I - len(end_str)):].strip("'")
                       + end_str)
            number_i += 1
        tab_list.append(tab_str)
    return tab_list


def number_format(value) -> str:
    """Choose how Excel shows a number (HLFR-00152, LLFR-00466).

    Inputs:
        value: the number, which the cell holds without rounding, or
            None.
    Outputs: three decimals, or the general format of Excel for a whole
        number and for a small one, which would look like zero.
    """
    is_general_b = (value is None or not math.isfinite(value)
                    or value == int(value)
                    or abs(value) < SMALL_NUMBER_F)
    return "General" if is_general_b else "0.000"


def write_introduction(sheet, row_list: list) -> None:
    """Write the tab of the introduction (HLFR-00199, LLFR-00633).

    Inputs:
        sheet: the empty sheet of openpyxl.
        row_list: rows with a name and a text, or with only a title.
    Outputs: none.
    """
    # LLFR-00734: not needed to open the app.
    from openpyxl.styles import Alignment, Font
    for row_i, row in enumerate(row_list, 1):
        for column_i, text_str in enumerate(row, 1):
            cell = sheet.cell(row_i, column_i, text_str)
            # A name that starts with "=" isn't a formula.
            cell.data_type = "s"
            cell.alignment = Alignment(wrap_text=len(row) > 1,
                                       vertical="top")
            if column_i == 1:
                # A title is bigger than the names below it.
                cell.font = Font(bold=True, size=11 if len(row) > 1 else 13)
    for letter_str, width_i in (("A", NAME_WIDTH_I), ("B", TEXT_WIDTH_I)):
        sheet.column_dimensions[letter_str].width = width_i


def workbook_bytes(table_list: list, introduction_list: list) -> bytes:
    """Build a summary table file (HLFR-00152).

    Inputs:
        table_list: the CaseTable of each case.
        introduction_list: the rows of the introduction (HLFR-00199).
    Outputs: the content of the .xlsx file (LLFR-00509).
    """
    # LLFR-00734: not needed to open the app.
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)
    first_str, *tab_list = tab_names([
        INTRODUCTION_STR, *(table.name_str for table in table_list)])
    write_introduction(workbook.create_sheet(first_str), introduction_list)
    for tab_str, table in zip(tab_list, table_list):
        sheet = workbook.create_sheet(tab_str)
        for row_i, row in enumerate(table.row_list, 1):
            for column_i, value in enumerate(row, 1):
                cell = sheet.cell(row_i, column_i, excel_value(value))
                result_str = table.result_list[row_i - 1][column_i - 1]
                if result_str:
                    # HLFR-00197: each cell has its own color.
                    cell.fill = PatternFill(
                        "solid", fgColor=RESULT_FILL_DICT[result_str])
                if isinstance(value, str):
                    # A name that starts with "=" isn't a formula.
                    cell.data_type = "s"
                elif column_i > 1:
                    cell.number_format = number_format(value)
                    cell.alignment = Alignment(horizontal="right")
        for column_i, title_str in enumerate(table.row_list[0], 1):
            cell = sheet.cell(1, column_i)
            cell.font = Font(bold=True)
            cell.fill = PatternFill("solid", fgColor=HEADER_COLOR_STR)
            cell.alignment = Alignment(wrap_text=True, vertical="center",
                                       horizontal="center")
            sheet.column_dimensions[get_column_letter(column_i)].width = (
                max(len(str(row[0])) for row in table.row_list) + 2
                if column_i == 1
                else max(MINIMUM_WIDTH_I, min(HEADER_WIDTH_I,
                                              len(title_str) + 2)))
        # The titles and the names stay in sight.
        sheet.freeze_panes = "B2"
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()
