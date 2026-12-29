"""Reading and writing of execution batch files (HLFR-00183).

An execution batch file is a MAT file whose cell matrix has one row for
each analysis of each case. This module is pure Python and has no user
interface code (COR-00009).
"""

from model.files import FileProblem, write_file
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.session_file import (
    ANALYSES_KEY_STR, ANALYSIS_KEY_STR, COMBINATIONS_KEY_STR, CUSTOM_KEY_STR,
    DISABLED_KEY_STR, ENVELOPE_KEY_STR, FOLDER_KEY_STR, INDEX_KEY_STR,
    MANAGER_KEY_STR, SISO_KEY_STR, TICKS_KEY_STR, cases_from_dict,
    choice_to_dict, elements_to_list)

# LLFR-00588: the start of the name of every execution batch file.
BATCH_PREFIX_STR = "ExecutionBatch_"
# LLFR-00586: the name and the first row of its cell matrix.
BATCH_MATRIX_STR = "execution_batch"
TITLE_TUPLE = ("case", "disabled", "model folder", "index",
               "envelope filter", "configuration", "analysis model manager",
               "siso system", "analysis", "custom analysis file")


def write_execution_batch(path_str: str, case_tuple: tuple,
                          disabled_case_tuple: tuple) -> None:
    """Write an execution batch file (LLFR-00586).

    Inputs:
        path_str: the path of the file.
        case_tuple: the Case objects, in the order of the list.
        disabled_case_tuple: those that are disabled.
    Outputs: none. Raises OSError when the file can't be written.
    """
    row_list = [list(TITLE_TUPLE)]
    for case_i, case in enumerate(case_tuple, 1):
        choice_dict = choice_to_dict(case.choice)
        start_list = [
            float(case_i), float(case in disabled_case_tuple),
            choice_dict[FOLDER_KEY_STR], choice_dict[INDEX_KEY_STR],
            choice_dict[ENVELOPE_KEY_STR],
            "".join(choice_dict[TICKS_KEY_STR])]
        row_list += [
            [*start_list, element_dict[MANAGER_KEY_STR],
             element_dict[SISO_KEY_STR], element_dict[ANALYSIS_KEY_STR],
             element_dict.get(CUSTOM_KEY_STR, "")]
            for element_dict in elements_to_list(case.analysis_tuple)]
    write_file(path_str, mat_file_bytes({BATCH_MATRIX_STR: row_list}))


def read_execution_batch(path_str: str) -> list:
    """Read an execution batch file (LLFR-00586).

    Inputs:
        path_str: the path of the file.
    Outputs: tuples (Case, True when it is disabled), as with_cases of
        model.session needs them. Raises OSError when the file can't be
        read and FileProblem when it isn't one (LLFR-00589).
    """
    row_list = cell_rows(read_mat_file(
        path_str, [BATCH_MATRIX_STR]).get(BATCH_MATRIX_STR))
    if not row_list or row_list[0] != list(TITLE_TUPLE):
        raise FileProblem("It isn't an execution batch file: it has no cell "
                          f"matrix named {BATCH_MATRIX_STR} with cases.")
    case_dict = {}
    for value_list in row_list[1:]:
        case_number, is_disabled, *text_list = value_list
        if (not isinstance(case_number, float)
                or is_disabled not in (0.0, 1.0)
                or not all(isinstance(text, str) for text in text_list)):
            raise FileProblem("Some of its cases are damaged.")
        folder_str, index_str, filter_str, name_str = text_list[:4]
        head_dict = {
            FOLDER_KEY_STR: folder_str, INDEX_KEY_STR: index_str,
            ENVELOPE_KEY_STR: filter_str,
            TICKS_KEY_STR: [name_str] if name_str else [],
            DISABLED_KEY_STR: bool(is_disabled)}
        value_dict = case_dict.setdefault(
            case_number, {**head_dict, ANALYSES_KEY_STR: []})
        if any(value_dict[key_str] != value
               for key_str, value in head_dict.items()):
            # The rows of a case differ only in their analyses.
            raise FileProblem("Some of its cases are damaged.")
        value_dict[ANALYSES_KEY_STR].append(dict(zip(
            (MANAGER_KEY_STR, SISO_KEY_STR, ANALYSIS_KEY_STR,
             CUSTOM_KEY_STR), text_list[4:])))
    return cases_from_dict({COMBINATIONS_KEY_STR: list(case_dict.values())})
