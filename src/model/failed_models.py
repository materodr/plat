"""The linear models that did not pass the criteria (HLFR-00251).

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import math

from model.criteria import (
    ACCEPTABLE_STR, DIAMOND_KPI_STR, SATISFACTORY_STR, UNACCEPTABLE_STR,
    Criterion, analysis_criteria, worst_result)
from model.mat_cells import cell_rows
from model.numbers import number_text
from model.siso_matrix import base_name

# LLFR-00801: the lists, in their order.
FAILED_TUPLE = (ACCEPTABLE_STR, UNACCEPTABLE_STR)
DIGITS_I = 4
UNSTABLE_STR = "unstable closed loop"


@dataclasses.dataclass(frozen=True)
class MissedCriterion:
    """A criterion that a linear model did not meet (LLFR-00806).

    Inputs:
        kpi_str: the KPI, with its unit.
        value_str: its value.
        result_str: ACCEPTABLE_STR or UNACCEPTABLE_STR.
        reason_str: what the limits above the plot don't explain, or ""
            (LLFR-00807).
    """

    kpi_str: str
    value_str: str
    result_str: str
    reason_str: str

    def end_text(self) -> str:
        """Write what comes after the value (LLFR-00807).

        Inputs: none.
        Outputs: the reason in parentheses, or "".
        """
        return f" ({self.reason_str})" if self.reason_str else ""


@dataclasses.dataclass(frozen=True)
class FailedModel:
    """A linear model of one of the two lists (HLFR-00252).

    Inputs:
        name_str: its name (LLFR-00804).
        missed_tuple: its MissedCriterion objects.
    """

    name_str: str
    missed_tuple: tuple


def failed_models(case, definition, title_str: str,
                  result_dict: dict) -> dict:
    """Make the two lists of a plot (LLFR-00802, LLFR-00805).

    Inputs:
        case: the ResultCase.
        definition: the AnalysisDefinition of the plot.
        title_str: the title of its column of KPIs.
        result_dict: the results of the KPIs with the criteria that the
            execution used, as AnalysisManager.result_dict.
    Outputs: the FailedModel objects of each list, by its result, or {}
        for a plot without criteria.
    """
    if title_str not in result_dict:
        return {}
    criterion_dict = analysis_criteria(case.criterion_tuple, definition)
    title_list, *row_list = cell_rows(case.kpi_array)
    column_i = title_list.index(title_str)
    failed_dict = {result_str: [] for result_str in FAILED_TUPLE}
    for place_i, model_dict in enumerate(result_dict[title_str]):
        worst_str = worst_result(list(model_dict.values()))
        if worst_str not in failed_dict:
            continue
        value_dict = {row[0]: row[1] for row in cell_rows(
            case.kpi_array[place_i + 1, column_i])}
        failed_dict[worst_str].append(FailedModel(
            base_name(str(row_list[place_i][0])), tuple(
                missed_criterion(kpi_str, value_dict[kpi_str], result_str,
                                 criterion_dict)
                for kpi_str, result_str in model_dict.items()
                if result_str != SATISFACTORY_STR)))
    return failed_dict


def missed_criterion(kpi_str: str, value, result_str: str,
                     criterion_dict: dict) -> MissedCriterion:
    """Explain a result that isn't satisfactory (LLFR-00806).

    Inputs:
        kpi_str: the KPI.
        value: its value, a number or the text of the diamond crossing.
        result_str: its result.
        criterion_dict: the Criterion objects by their KPIs.
    Outputs: the MissedCriterion.
    """
    if kpi_str == DIAMOND_KPI_STR:
        return MissedCriterion(kpi_str, value, result_str, "")
    criterion = criterion_dict[kpi_str]
    value_f = float(value)
    # LLFR-00807: nothing else changes the result of a value.
    reason_str = ("" if criterion.classify(value_f) == result_str
                  else UNSTABLE_STR)
    return MissedCriterion(kpi_str, value_text(value_f, criterion),
                           result_str, reason_str)


def value_text(value_f: float, criterion: Criterion) -> str:
    """Write the value of a KPI (LLFR-00808).

    Inputs:
        value_f: the value.
        criterion: its criteria.
    Outputs: a text with enough digits to have the same result.
    """
    if math.isnan(value_f):
        return "NaN"
    if math.isinf(value_f):
        return number_text(value_f)
    result_str = criterion.classify(value_f)
    for digits_i in range(DIGITS_I, 17):
        text_str = f"{value_f:.{digits_i}g}"
        if criterion.classify(float(text_str)) == result_str:
            break
    if "e+" in text_str and abs(value_f) < 1e15:
        # Easier to read than 1.235e+04.
        return f"{float(text_str):.0f}"
    return text_str
