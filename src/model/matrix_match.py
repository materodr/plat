"""Which saved SISO matrix a case can reuse (HLFR-00117).

This module is pure Python and has no user interface code (COR-00009).
"""

import collections
import dataclasses
import functools
import os

from model.files import FileProblem, reason_of
from model.filtering import load_choice
from model.mat_cells import cell_rows, read_mat_file
from model.model_index import SUBINDEX_NAME_STR, read_index
from model.result_files import date_of
from model.siso_matrix import (
    FOLDER_ROW_STR, MANAGER_ROW_STR, TYPES_NAME_STR, MatrixPart,
    SavedMatrix, case_models, case_text, find_saved,
    has_numbers, index_of, matching_places, parts_of, subindex_rows)

EARLIER_REASON_STR = "it was saved by an earlier version of plat"


@dataclasses.dataclass(frozen=True)
class MatrixMatch:
    """What was found for a case (LLFR-00314, LLFR-00349).

    Inputs:
        path_tuple: the path of the file of each manager, or () when one
            of them has none.
        reason_str: why the newest file doesn't match, or "" when there
            is no file or it matches.
    """

    path_tuple: tuple = ()
    reason_str: str = ""


class CaseNeeds:
    """The linear models that a case needs, read only once (LLFR-00663).

    Inputs:
        case: the case.
        load, read: load_choice and read_index, or functions that
            remember what they gave.
        folder_index_dict: see siso_matrix.index_of.
    """

    def __init__(self, case, load, read, folder_index_dict: dict) -> None:
        """Keep what the case is, without reading it (LLFR-00663).

        Inputs:
            case, load, read, folder_index_dict: see the class.
        Outputs: none.
        """
        self.case = case
        self.load = load
        self.read = read
        self.folder_index_dict = folder_index_dict

    @functools.cached_property
    def model_name_list(self) -> list:
        """List the linear models that pass now (LLFR-00663).

        Inputs: none.
        Outputs: their file names. Raises OSError or FileProblem when a
            file of the case can't be used.
        """
        return [os.path.basename(path_str) for path_str
                in case_models(self.case.choice, self.load)]

    @functools.cached_property
    def row_list(self) -> list:
        """Give their trim values (LLFR-00664).

        Inputs: none.
        Outputs: the rows of the subindex that they would have now.
        """
        return subindex_rows(
            index_of(self.case, self.folder_index_dict, self.read),
            self.model_name_list)


def find_matches(output_path_str: str, case_list: list) -> dict:
    """Find the saved SISO matrices of cases (LLFR-00314).

    Inputs:
        output_path_str: the path of the output folder.
        case_list: the cases.
    Outputs: the MatrixMatch of each case.
    """
    # Cases of the same filter read its files only once.
    load = functools.lru_cache(maxsize=None)(load_choice)
    read = functools.lru_cache(maxsize=None)(read_index)
    folder_index_dict = {}
    return {
        case: find_match(
            # LLFR-00662: only the subfolders with the name of the case.
            find_saved(output_path_str, case),
            CaseNeeds(case, load, read, folder_index_dict))
        for case in case_list}


def find_match(saved_list: list, needs: CaseNeeds) -> MatrixMatch:
    """Find the saved SISO matrix of a case (LLFR-00314).

    Inputs:
        saved_list: the SISO matrices of its subfolders.
        needs: what the case needs.
    Outputs: the MatrixMatch, with the matching file of each part that has
        the most recent date in its name (HLFR-00135, LLFR-00318).
    """
    path_list = []
    for part in parts_of(needs.case):
        newest_list = sorted(saved_list, reverse=True, key=lambda saved: (
            date_of(saved.path_str),
            saved.information_tuple == part.information_tuple,
            saved.time_s))
        reason_list = []
        for saved in newest_list:
            reason_str = mismatch_reason(saved, part, needs)
            if not reason_str:
                path_list.append(saved.path_str)
                break
            # What the matrix of another manager lacks explains nothing.
            reason_list.append((
                row_of(saved, MANAGER_ROW_STR) != part.manager_path_str,
                reason_str))
        else:
            return MatrixMatch(reason_str=min(
                reason_list, key=lambda reason_tuple: reason_tuple[0],
                default=(False, ""))[1])
    return MatrixMatch(tuple(path_list))


def row_of(saved: SavedMatrix, name_str: str) -> str:
    """Return a value of the information of a file (LLFR-00666).

    Inputs:
        saved: the SISO matrix file.
        name_str: the name of the row.
    Outputs: its value as a text, or "" without that row.
    """
    return next((str(row[1]) for row in saved.information_tuple
                 if len(row) == 2 and row[0] == name_str), "")


def mismatch_reason(saved: SavedMatrix, part: MatrixPart,
                    needs: CaseNeeds) -> str:
    """Say why a case can't reuse a SISO matrix (LLFR-00349).

    Inputs:
        saved: a SISO matrix file.
        part: what the case needs from one manager.
        needs: the linear models that the case needs.
    Outputs: the reason, or "" when the file matches.
    """
    # LLFR-00666: the manager and the folder of the linear models.
    if row_of(saved, MANAGER_ROW_STR) != part.manager_path_str:
        return "it is of another analysis model manager"
    if (os.path.normpath(row_of(saved, FOLDER_ROW_STR))
            != os.path.normpath(needs.case.choice.folder_path_str)):
        return "it is of another model folder"
    # LLFR-00353, LLFR-00667: what Python reads of the file.
    try:
        content_dict = read_mat_file(saved.path_str,
                                     [TYPES_NAME_STR, SUBINDEX_NAME_STR])
    except (OSError, FileProblem) as error:
        return f"it can't be read: {reason_of(error)}"
    saved_list = cell_rows(content_dict.get(SUBINDEX_NAME_STR))
    if len(saved_list) < 2 or not has_numbers(saved.path_str):
        return EARLIER_REASON_STR
    # LLFR-00665: every SISO system, whatever the analyses are.
    system_set = {row[0] for row
                  in cell_rows(content_dict.get(TYPES_NAME_STR)) if row}
    missing_list = [name_str for name_str in part.siso_name_tuple
                    if name_str not in system_set]
    if missing_list:
        return "it lacks " + ", ".join(missing_list)
    try:
        return models_reason(saved_list, needs)
    except (OSError, FileProblem) as error:
        return reason_of(error)


def models_reason(saved_list: list, needs: CaseNeeds) -> str:
    """Compare the linear models and their trim values (LLFR-00663).

    Inputs:
        saved_list: the rows of the subindex of a SISO matrix.
        needs: the linear models that the case needs.
    Outputs: what is missing or has changed, or "". Raises OSError or
        FileProblem when a file of the case can't be used.
    """
    name_list = [row[0] for row in saved_list[1:]]
    if matching_places(name_list, needs.model_name_list) is None:
        count_i = sum((collections.Counter(needs.model_name_list)
                       - collections.Counter(name_list)).values())
        return (f"it lacks {count_i} linear model(s) that pass the filters "
                "now" if count_i
                else "its linear models of the same name have changed")
    # LLFR-00664: the values of the models that pass now.
    saved_dict = values_by_model(saved_list)
    count_i = sum(
        not has_same_values(value_dict, saved_dict[key_tuple])
        for key_tuple, value_dict in values_by_model(needs.row_list).items())
    return (f"the trim values of {count_i} linear model(s) have changed"
            if count_i else "")


def values_by_model(row_list: list) -> dict:
    """Put the rows of a subindex in a dict (LLFR-00664).

    Inputs:
        row_list: the rows, the first one with the variables.
    Outputs: the values by variable of each linear model, by the tuple
        (file name, how many rows before have the same name).
    """
    count_dict = collections.Counter()
    model_dict = {}
    for row in row_list[1:]:
        model_dict[row[0], count_dict[row[0]]] = dict(
            zip(row_list[0][1:], row[1:]))
        count_dict[row[0]] += 1
    return model_dict


def has_same_values(value_dict: dict, saved_dict: dict) -> bool:
    """Compare the trim values of one linear model (LLFR-00664).

    Inputs:
        value_dict, saved_dict: the value of each variable, now and in the
            SISO matrix.
    Outputs: True when the variables that both have are equal. Without
        any, nothing tells that the linear model is the same.
    """
    name_list = [name_str for name_str in value_dict
                 if name_str in saved_dict]
    # NaN, which isn't equal to itself, is a value that is missing.
    return (bool(name_list) or not (value_dict or saved_dict)) and all(
        value_dict[name_str] == saved_dict[name_str]
        or (value_dict[name_str] != value_dict[name_str]
            and saved_dict[name_str] != saved_dict[name_str])
        for name_str in name_list)


def reason_text(case, match: MatrixMatch) -> str:
    """Write the line of a case without a match (LLFR-00316).

    Inputs:
        case: the case.
        match: what was found for it.
    Outputs: its name, with the reason when there is one (LLFR-00349).
    """
    name_str = case_text(case)
    return (f"{name_str}: {match.reason_str}" if match.reason_str
            else name_str)
