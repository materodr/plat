"""The custom analyses: names, frequencies and their files (HLFR-00174).

The files also have the criteria (HLFR-00186).

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import math
import os
import re

from model.analysis import (
    CUSTOMIZABLE_TUPLE, AnalysisDefinition, AnalysisElement, name_key,
    original_name)
from model.criteria import (
    CRITERIA_MATRIX_STR, criteria_of_cells, criteria_rows,
    find_criteria_problems)
from model.files import FileProblem, reason_of, write_file
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.numbers import NUMBER_PATTERN_STR

CUSTOM_PREFIX_STR = "CustomAnalysisAndCriteria_"
# LLFR-00600: the prefix before the files had criteria.
EARLIER_PREFIX_STR = "CustomAnalysis_"
# LLFR-00540: the name of the cell matrix and its first row.
CUSTOM_MATRIX_STR = "custom_analysis"
TITLE_TUPLE = ("name", "original analysis", "smallest frequency (rad/s)",
               "largest frequency (rad/s)")
# LLFR-00538: longer names wouldn't fit in the names of the files.
TEXT_LENGTH_I = 40


@dataclasses.dataclass(frozen=True)
class CustomContent:
    """What a custom analysis and criteria file holds (HLFR-00173).

    Inputs:
        definition_tuple: its AnalysisDefinition objects.
        criterion_tuple: its Criterion objects.
    """

    definition_tuple: tuple = ()
    criterion_tuple: tuple = ()


def with_new_prefix(path_str: str) -> str:
    """Replace the earlier prefix of a file (LLFR-00600).

    Inputs:
        path_str: the path that the user chose, or "".
    Outputs: the path whose name has the prefix of today in its place.
    """
    folder_str, name_str = os.path.split(path_str)
    if name_str.startswith(EARLIER_PREFIX_STR):
        name_str = CUSTOM_PREFIX_STR + name_str[len(EARLIER_PREFIX_STR):]
    return os.path.join(folder_str, name_str)


def custom_name(original_str: str, text_str: str) -> str:
    """Name a custom analysis (HLFR-00172, LLFR-00537).

    Inputs:
        original_str: the name of its original analysis.
        text_str: what the user wrote.
    Outputs: both, with one space between them.
    """
    return f"{original_str} {' '.join(text_str.split())}".rstrip()


def custom_text(definition: AnalysisDefinition) -> str:
    """Return what the user wrote in a name (LLFR-00537).

    Inputs:
        definition: a custom analysis.
    Outputs: the text, or "" when it is still missing.
    """
    return definition.name_str[len(definition.original_name_str):].strip()


def frequency_from_text(text_str: str):
    """Read a frequency that the user typed (LLFR-00536).

    Inputs:
        text_str: the text.
    Outputs: the frequency in rad/s, without rounding, or None when it is
        neither zero, a positive number nor Inf.
    """
    text_str = text_str.strip()
    if text_str.lower() in ("inf", "+inf"):
        return math.inf
    if not re.fullmatch(NUMBER_PATTERN_STR, text_str, re.ASCII):
        return None
    value_rads = float(text_str)
    return value_rads + 0.0 if 0 <= value_rads < math.inf else None


def frequency_text(value_rads: float) -> str:
    """Write a frequency for the user (LLFR-00536).

    Inputs:
        value_rads: the frequency, which can be infinite.
    Outputs: its text, such as "0.5" or "Inf".
    """
    return "Inf" if math.isinf(value_rads) else f"{value_rads:.12g}"


def specification_text(definition: AnalysisDefinition) -> str:
    """Write what the user specified for an analysis (LLFR-00884).

    Inputs:
        definition: the analysis.
    Outputs: a short text such as "0.01 to 30 rad/s", or "" for an
        original analysis and for one without limits.
    """
    if not definition.is_custom():
        return ""
    low_str = frequency_text(definition.minimum_rads)
    high_str = frequency_text(definition.maximum_rads)
    if definition.minimum_rads <= 0.0:
        return ("" if math.isinf(definition.maximum_rads)
                else f"≤ {high_str} rad/s")
    if math.isinf(definition.maximum_rads):
        return f"≥ {low_str} rad/s"
    return f"{low_str} to {high_str} rad/s"


def find_problems(definition_list: list) -> list:
    """Find what keeps custom analyses from being saved (LLFR-00539).

    Inputs:
        definition_list: the AnalysisDefinition objects.
    Outputs: a sentence for each problem.
    """
    problem_list = []
    key_set = set()
    for row_i, definition in enumerate(definition_list, 1):
        name_str = definition.name_str
        start_str = f"Row {row_i}, {name_str}: "
        text_str = custom_text(definition)
        if not text_str:
            problem_list.append(start_str + "write its suffix.")
        elif len(text_str) > TEXT_LENGTH_I or not text_str.isprintable():
            problem_list.append(
                start_str + "its text has more than "
                f"{TEXT_LENGTH_I} characters or one that can't be shown.")
        elif name_key(name_str) in key_set:
            problem_list.append(
                start_str + "another one has this name. Uppercase letters, "
                "hyphens and underscores don't make a name different.")
        key_set.add(name_key(name_str))
        if not definition.minimum_rads < definition.maximum_rads:
            problem_list.append(
                start_str + "its smallest frequency must be lower than its "
                "largest one.")
    return problem_list


def content_problems(content: CustomContent) -> list:
    """Find what keeps a file from being saved (LLFR-00574).

    Inputs:
        content: what the file would hold.
    Outputs: a sentence for each problem.
    """
    if not (content.definition_tuple or content.criterion_tuple):
        # LLFR-00602: an empty file would have no use.
        return ["Add at least one custom analysis or one criterion."]
    return [*find_problems(content.definition_tuple),
            *find_criteria_problems(content.criterion_tuple)]


def write_custom_file(path_str: str, content: CustomContent) -> None:
    """Write a custom analysis and criteria file (LLFR-00540, LLFR-00603).

    Inputs:
        path_str: the path of the file.
        content: what it holds, in the order of the tables.
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_file(path_str, mat_file_bytes({
        CUSTOM_MATRIX_STR: [list(TITLE_TUPLE), *definition_rows(
            content.definition_tuple)],
        CRITERIA_MATRIX_STR: criteria_rows(content.criterion_tuple)}))


def definition_rows(definition_list: list) -> list:
    """Turn custom analyses into rows of a cell matrix (LLFR-00540).

    Inputs:
        definition_list: the AnalysisDefinition objects.
    Outputs: a row with the four values of each one.
    """
    return [[definition.name_str, definition.original_name_str,
             float(definition.minimum_rads), float(definition.maximum_rads)]
            for definition in definition_list]


def definition_of_row(row_list: list) -> AnalysisDefinition:
    """Read a custom analysis from a row of a cell matrix (LLFR-00540).

    Inputs:
        row_list: its four values.
    Outputs: the custom analysis. Raises FileProblem when a value isn't
        valid (LLFR-00541).
    """
    if (len(row_list) != len(TITLE_TUPLE)
            or not isinstance(row_list[0], str)
            or row_list[1] not in CUSTOMIZABLE_TUPLE
            or original_name(row_list[0]) != row_list[1]
            or not all(isinstance(value, float) and value >= 0
                       for value in row_list[2:])):
        raise FileProblem("Some of its custom analyses are damaged.")
    return AnalysisDefinition(*row_list)


def read_custom_file(path_str: str) -> CustomContent:
    """Read a custom analysis and criteria file (LLFR-00540, LLFR-00603).

    Inputs:
        path_str: the path of the file.
    Outputs: what it holds. Raises OSError when the file can't be read and
        FileProblem when it isn't one (LLFR-00541).
    """
    content_dict = read_mat_file(
        path_str, [CUSTOM_MATRIX_STR, CRITERIA_MATRIX_STR])
    row_list = cell_rows(content_dict.get(CUSTOM_MATRIX_STR))
    if not row_list or row_list[0] != list(TITLE_TUPLE):
        raise FileProblem("It isn't a custom analysis and criteria file: it "
                          f"has no cell matrix named {CUSTOM_MATRIX_STR}.")
    definition_list = [definition_of_row(row) for row in row_list[1:]]
    content = CustomContent(tuple(definition_list), criteria_of_cells(
        content_dict.get(CRITERIA_MATRIX_STR), definition_list))
    problem_list = content_problems(content)
    if problem_list:
        raise FileProblem(problem_list[0])
    return content


def read_custom_analyses(path_str: str) -> tuple:
    """Read only the custom analyses of a file (LLFR-00540).

    Inputs:
        path_str: the path of the file.
    Outputs: its AnalysisDefinition objects. Raises as read_custom_file.
    """
    return read_custom_file(path_str).definition_tuple


def read_criteria(path_str: str) -> tuple:
    """Read only the criteria of a file (LLFR-00623, LLFR-00630).

    Inputs:
        path_str: the path of the file, or "" for no criteria.
    Outputs: its Criterion objects. Raises FileProblem with the name of
        the file when it can't be used (LLFR-00624).
    """
    if not path_str:
        return ()
    try:
        return read_custom_file(path_str).criterion_tuple
    except (OSError, FileProblem) as error:
        raise FileProblem(f"{os.path.basename(path_str)}: "
                          f"{reason_of(error)}") from error


def element_definitions(element_tuple: tuple) -> dict:
    """Read what each analysis of a case does now (LLFR-00547).

    Inputs:
        element_tuple: AnalysisElement objects.
    Outputs: the AnalysisDefinition of each one. Raises FileProblem when
        a custom analysis can't be used (LLFR-00548).
    """
    file_dict = {}
    definition_dict = {}
    for element in element_tuple:
        path_str = element.custom_path_str
        if path_str and path_str not in file_dict:
            try:
                file_dict[path_str] = read_custom_analyses(path_str)
            except (OSError, FileProblem) as error:
                raise FileProblem(f"{os.path.basename(path_str)}: "
                                  f"{reason_of(error)}") from error
        definition_dict[element] = find_definition(
            element, file_dict.get(path_str, ()))
    return definition_dict


def find_definition(element: AnalysisElement,
                    definition_tuple: tuple) -> AnalysisDefinition:
    """Find what one analysis does (LLFR-00547).

    Inputs:
        element: the element.
        definition_tuple: the custom analyses of its file.
    Outputs: its AnalysisDefinition. Raises FileProblem when the file
        doesn't have it (LLFR-00548).
    """
    name_str = element.analysis_name_str
    if not element.custom_path_str:
        return AnalysisDefinition(name_str, name_str)
    for definition in definition_tuple:
        if definition.name_str == name_str:
            return definition
    raise FileProblem(f"{os.path.basename(element.custom_path_str)} doesn't "
                      f"have the custom analysis {name_str} any more.")
