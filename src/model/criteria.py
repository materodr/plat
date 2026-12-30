"""The criteria of the KPIs and the results that they give (HLFR-00193).

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import math
import re

from model.analysis import AnalysisDefinition
from model.files import FileProblem
from model.mat_cells import cell_rows
from model.numbers import NUMBER_PATTERN_STR

# LLFR-00603: the name of the cell matrix and its first row.
CRITERIA_MATRIX_STR = "criteria"
CRITERIA_TITLE_TUPLE = ("analysis", "kpi", "satisfactory", "unacceptable",
                        "nan", "inf", "skip")
# LLFR-00640: the files saved before the criteria could be skipped.
EARLIER_TITLE_TUPLE = CRITERIA_TITLE_TUPLE[:-1]
SATISFACTORY_STR = "satisfactory"
ACCEPTABLE_STR = "acceptable"
UNACCEPTABLE_STR = "unacceptable"
# HLFR-00195: from the best to the worst.
RESULT_TUPLE = (SATISFACTORY_STR, ACCEPTABLE_STR, UNACCEPTABLE_STR)
# HLFR-00194: the words of the introduction.
COLOR_NAME_DICT = {SATISFACTORY_STR: "green", ACCEPTABLE_STR: "yellow",
                   UNACCEPTABLE_STR: "red"}
# HLFR-00192: the analyses that share their criteria have one name here.
MARGIN_GROUP_STR = "Bode, Nichols"
STEP_GROUP_STR = "Step input"
MAP_GROUP_STR = "Maps"
GROUP_TUPLE = (MARGIN_GROUP_STR, STEP_GROUP_STR, MAP_GROUP_STR)
GROUP_DICT = {"Bode": MARGIN_GROUP_STR, "Nichols": MARGIN_GROUP_STR,
              "Step input": STEP_GROUP_STR, "Poles map": MAP_GROUP_STR,
              "Pole-zero map": MAP_GROUP_STR}
MARGIN_TUPLE = ("gain margin (dB)", "phase margin (deg)")
DAMPING_STR = "lowest damping"
OVERSHOOT_STR = "overshoot (%)"
UNDERSHOOT_STR = "undershoot (%)"
# HLFR-00238, LLFR-00746: the KPI of the diamonds, and what it says.
DIAMOND_KPI_STR = "diamond crossing"
NO_DIAMOND_STR = "none"
DIAMOND_RESULT_DICT = {NO_DIAMOND_STR: SATISFACTORY_STR,
                       "acceptable diamond": ACCEPTABLE_STR,
                       "unacceptable diamond": UNACCEPTABLE_STR}
# HLFR-00188: the KPIs of each one.
GROUP_KPI_DICT = {
    MARGIN_GROUP_STR: MARGIN_TUPLE,
    STEP_GROUP_STR: (OVERSHOOT_STR, UNDERSHOOT_STR, "rise time (s)"),
    MAP_GROUP_STR: (DAMPING_STR,)}
# HLFR-00189: those of the "Greater is better" table.
GREATER_TUPLE = (*MARGIN_TUPLE, DAMPING_STR)


@dataclasses.dataclass(frozen=True)
class Criterion:
    """The criteria of one KPI of an analysis (HLFR-00190).

    Inputs:
        analysis_name_str: a name of GROUP_TUPLE or that of a custom
            analysis.
        kpi_str: the KPI, with its unit.
        satisfactory_f, unacceptable_f: its two values, or None while
            the user hasn't written them (LLFR-00610).
        nan_result_str, infinite_result_str: names of RESULT_TUPLE
            (HLFR-00191).
        is_skipped_b: True to leave them out of the results (HLFR-00203).
    """

    analysis_name_str: str
    kpi_str: str
    satisfactory_f: float = None
    unacceptable_f: float = None
    # LLFR-00613, LLFR-00614: what add_criteria changes for some KPIs.
    nan_result_str: str = UNACCEPTABLE_STR
    infinite_result_str: str = UNACCEPTABLE_STR
    is_skipped_b: bool = False

    def is_greater_better(self) -> bool:
        """Tell in which table the KPI is (LLFR-00606).

        Inputs: none.
        Outputs: True for "Greater is better".
        """
        return self.kpi_str in GREATER_TUPLE

    def classify(self, value_f: float, is_unstable_b: bool = False) -> str:
        """Find the result of a value (LLFR-00618 to LLFR-00620).

        Inputs:
            value_f: the KPI of a linear model.
            is_unstable_b: whether the closed loop of its SISO system is
                unstable, which only matters for the margins.
        Outputs: a name of RESULT_TUPLE.
        """
        if self.kpi_str in MARGIN_TUPLE:
            # HLFR-00201: good margins don't make it stable.
            if is_unstable_b:
                return UNACCEPTABLE_STR
            value_f = abs(value_f)
        if math.isnan(value_f):
            return self.nan_result_str
        if math.isinf(value_f):
            return self.infinite_result_str
        sign_i = 1 if self.is_greater_better() else -1
        if sign_i * value_f >= sign_i * self.satisfactory_f:
            return SATISFACTORY_STR
        if sign_i * value_f < sign_i * self.unacceptable_f:
            return UNACCEPTABLE_STR
        return ACCEPTABLE_STR


def new_criteria(name_str: str, original_str: str = "") -> tuple:
    """Give the criteria of an added analysis (LLFR-00606).

    Inputs:
        name_str: a name of GROUP_TUPLE or that of a custom analysis.
        original_str: the original analysis of a custom one.
    Outputs: a Criterion without values for each KPI.
    """
    return tuple(
        Criterion(name_str, kpi_str, infinite_result_str=(
            SATISFACTORY_STR if kpi_str in GREATER_TUPLE
            else UNACCEPTABLE_STR))
        for kpi_str in GROUP_KPI_DICT[
            GROUP_DICT.get(original_str, name_str)])


def criteria_name(definition: AnalysisDefinition) -> str:
    """Find under which name an analysis has its criteria (LLFR-00604).

    Inputs:
        definition: the analysis.
    Outputs: a name of GROUP_TUPLE, the name of a custom analysis, or ""
        for the ramp input.
    """
    if definition.is_custom():
        return definition.name_str
    return GROUP_DICT.get(definition.original_name_str, "")


def analysis_criteria(criterion_tuple: tuple,
                      definition: AnalysisDefinition) -> dict:
    """Find the criteria that an analysis uses (LLFR-00641).

    Inputs:
        criterion_tuple: Criterion objects.
        definition: the analysis.
    Outputs: its Criterion objects by their KPIs, without the skipped ones
        (HLFR-00204), or {}.
    """
    name_str = criteria_name(definition)
    return {criterion.kpi_str: criterion for criterion in criterion_tuple
            if criterion.analysis_name_str == name_str
            and not criterion.is_skipped_b}


def diamond_sizes(criterion_dict: dict) -> tuple:
    """Give the two diamonds of the criteria (HLFR-00233, LLFR-00737).

    Inputs:
        criterion_dict: what analysis_criteria gave.
    Outputs: tuples (gain margin, phase margin) of the orange and of the
        red one, or () without the criteria of both margins (LLFR-00377).
    """
    criterion_list = [criterion_dict.get(kpi_str)
                      for kpi_str in MARGIN_TUPLE]
    if None in criterion_list:
        return ()
    return (tuple(criterion.satisfactory_f for criterion in criterion_list),
            tuple(criterion.unacceptable_f for criterion in criterion_list))


def classify_kpis(criterion_dict: dict, kpi_list: list,
                  is_unstable_b: bool) -> dict:
    """Find the results of a linear model in an analysis (HLFR-00193).

    Inputs:
        criterion_dict: what analysis_criteria gave.
        kpi_list: rows (name, value) of its KPIs.
        is_unstable_b: whether its closed loop is unstable.
    Outputs: the result of each KPI with criteria, by its name. A KPI
        that the list lacks has none (LLFR-00631).
    """
    result_dict = {row[0]: criterion_dict[row[0]].classify(
        float(row[1]), is_unstable_b)
        for row in kpi_list if row[0] in criterion_dict}
    if diamond_sizes(criterion_dict):
        # HLFR-00239: its text already says the result.
        result_dict.update(
            (row[0], DIAMOND_RESULT_DICT[row[1]]) for row in kpi_list
            if row[0] == DIAMOND_KPI_STR and row[1] in DIAMOND_RESULT_DICT)
    return result_dict


def worst_result(result_list: list) -> str:
    """Join several results (HLFR-00195, HLFR-00198, LLFR-00632).

    Inputs:
        result_list: names of RESULT_TUPLE.
    Outputs: the worst one, or "" without any.
    """
    return max(result_list, key=RESULT_TUPLE.index, default="")


def limit_from_text(text_str: str, kpi_str: str):
    """Read a value of the criteria that the user typed (LLFR-00609).

    Inputs:
        text_str: the text.
        kpi_str: its KPI. Only the damping can be negative.
    Outputs: the number, without rounding, or None when it isn't valid.
    """
    text_str = text_str.strip()
    if not re.fullmatch(NUMBER_PATTERN_STR, text_str, re.ASCII):
        return None
    value_f = float(text_str) + 0.0
    if not math.isfinite(value_f) or (
            value_f < 0 and kpi_str != DAMPING_STR):
        return None
    return value_f


def limit_text(value_f) -> str:
    """Write a value of the criteria (LLFR-00610).

    Inputs:
        value_f: the number, or None while it is empty.
    Outputs: its text.
    """
    return "" if value_f is None else f"{value_f:.12g}"


def find_criteria_problems(criterion_list: list) -> list:
    """Find what keeps criteria from being saved (LLFR-00611, LLFR-00612).

    Inputs:
        criterion_list: the Criterion objects.
    Outputs: a sentence for each problem. Skipped criteria have none
        (LLFR-00638).
    """
    problem_list = []
    for criterion in criterion_list:
        if criterion.is_skipped_b:
            continue
        start_str = (f"{criterion.analysis_name_str}, "
                     f"{criterion.kpi_str}: ")
        value_tuple = (criterion.satisfactory_f, criterion.unacceptable_f)
        if None in value_tuple:
            problem_list.append(start_str + "write its satisfactory and its "
                                "unacceptable value.")
        elif value_tuple != (max(value_tuple), min(value_tuple))[
                ::1 if criterion.is_greater_better() else -1]:
            word_str = ("lower" if criterion.is_greater_better()
                        else "greater")
            problem_list.append(
                start_str + f"its satisfactory value can't be {word_str} "
                "than its unacceptable one.")
    return problem_list


def criteria_rows(criterion_list: list) -> list:
    """Turn criteria into the rows of their cell matrix (LLFR-00603).

    Inputs:
        criterion_list: the Criterion objects.
    Outputs: the rows, the first of which has the titles. An empty value of
        skipped criteria is NaN (LLFR-00638).
    """
    def number(value_f) -> float:
        """Write a value as a number (LLFR-00638).

        Inputs:
            value_f: the value, or None.
        Outputs: the number.
        """
        return math.nan if value_f is None else float(value_f)

    return [list(CRITERIA_TITLE_TUPLE), *(
        [criterion.analysis_name_str, criterion.kpi_str,
         number(criterion.satisfactory_f), number(criterion.unacceptable_f),
         criterion.nan_result_str, criterion.infinite_result_str,
         float(criterion.is_skipped_b)]
        for criterion in criterion_list)]


def criteria_of_cells(value, definition_list: list) -> tuple:
    """Read the criteria of a file (LLFR-00601, LLFR-00603).

    Inputs:
        value: the cell matrix as SciPy reads it, or None.
        definition_list: the custom analyses of the same file.
    Outputs: the Criterion objects. Raises FileProblem when they aren't
        valid (LLFR-00541).
    """
    row_list = cell_rows(value)
    if not row_list:
        return ()
    if row_list[0] == list(EARLIER_TITLE_TUPLE):
        row_list = [list(CRITERIA_TITLE_TUPLE),
                    *([*row, 0.0] for row in row_list[1:])]
    if row_list[0] != list(CRITERIA_TITLE_TUPLE):
        raise FileProblem("Its matrix of criteria is damaged.")
    kpi_dict = {**GROUP_KPI_DICT, **{
        definition.name_str: GROUP_KPI_DICT[
            GROUP_DICT[definition.original_name_str]]
        for definition in definition_list}}
    criterion_list = []
    for row in row_list[1:]:
        if (len(row) != len(CRITERIA_TITLE_TUPLE)
                or not all(isinstance(text, str) for text in row[:2])
                or row[1] not in kpi_dict.get(row[0], ())
                or row[6] not in (0.0, 1.0)
                or not all(isinstance(limit, float) and (
                    math.isfinite(limit)
                    or bool(row[6]) and math.isnan(limit))
                           for limit in row[2:4])
                or any(result not in RESULT_TUPLE for result in row[4:6])):
            raise FileProblem("Some of its criteria are damaged.")
        # LLFR-00638: skipped criteria can lack their values.
        limit_list = [None if math.isnan(limit) else limit
                      for limit in row[2:4]]
        criterion_list.append(Criterion(*row[:2], *limit_list, *row[4:6],
                                        bool(row[6])))
    pair_set = {(criterion.analysis_name_str, criterion.kpi_str)
                for criterion in criterion_list}
    problem_list = find_criteria_problems(criterion_list)
    if problem_list or len(pair_set) != len(criterion_list):
        raise FileProblem((problem_list
                           or ["A KPI has its criteria twice."])[0])
    return tuple(criterion_list)


def result_ranges(criterion: Criterion) -> dict:
    """Write the values of each result with signs (LLFR-00780).

    Inputs:
        criterion: criteria that aren't skipped.
    Outputs: a text such as "≥ 3 and < 4.5" by the names of
        RESULT_TUPLE. Equal limits leave no acceptable value.
    """
    good_str, bad_str = (limit_text(value_f) for value_f in (
        criterion.satisfactory_f, criterion.unacceptable_f))
    if criterion.is_greater_better():
        range_tuple = (f"≥ {good_str}",
                       f"≥ {bad_str} and < {good_str}", f"< {bad_str}")
    else:
        range_tuple = (f"≤ {good_str}",
                       f"> {good_str} and ≤ {bad_str}", f"> {bad_str}")
    range_dict = dict(zip(RESULT_TUPLE, range_tuple))
    if good_str == bad_str:
        range_dict[ACCEPTABLE_STR] = ""
    return range_dict


def criterion_text(criterion: Criterion) -> str:
    """Explain the colors of a KPI (LLFR-00634).

    Inputs:
        criterion: its criteria.
    Outputs: a text such as "green: 6 or more; yellow: from 3 to 6; red:
        less than 3; NaN: red; Inf: green". Skipped criteria only say so
        (LLFR-00642).
    """
    if criterion.is_skipped_b:
        return "skipped, so it has no color"
    good_str, bad_str = (limit_text(value_f) for value_f in (
        criterion.satisfactory_f, criterion.unacceptable_f))
    if criterion.is_greater_better():
        text_str = (f"green: {good_str} or more; yellow: from {bad_str} up "
                    f"to {good_str}; red: less than {bad_str}")
    else:
        text_str = (f"green: {good_str} or less; yellow: above {good_str} "
                    f"up to {bad_str}; red: more than {bad_str}")
    if good_str == bad_str:
        text_str = re.sub(" yellow: [^;]*;", "", text_str)
    return (f"{text_str}; NaN: {COLOR_NAME_DICT[criterion.nan_result_str]}; "
            f"Inf: {COLOR_NAME_DICT[criterion.infinite_result_str]}")
