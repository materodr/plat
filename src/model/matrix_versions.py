"""What may have changed since a SISO matrix was created (HLFR-00214).

This module is pure Python and has no user interface code (COR-00009).
"""

import datetime
import functools
import os

from model.files import FileProblem, reason_of
from model.filtering import load_choice
from model.result_files import date_of
from model.siso_matrix import (
    MANAGER_INFORMATION_STR, MANAGER_ROW_STR, case_models, parts_of,
    read_information)

# LLFR-00503: the two files whose versions the managers give.
KIND_TUPLE = (MANAGER_ROW_STR, "analysis model")
CONTROL_TUPLE = ("git", "svn")
MODIFIED_STR = "(modified)"
# How much of a revision of Git a person needs to see.
REVISION_LENGTH_I = 8
NAME_LIMIT_I = 3


def changed_versions(link, path_dict: dict) -> dict:
    """Find what changed for the reused matrices (LLFR-00674).

    It may wait for MATLAB, so it runs away from the window.

    Inputs:
        link: the MatlabLink.
        path_dict: the paths of the SISO matrices of each case.
    Outputs: a tuple of reasons for each case that has any. Raises
        MatlabProblem when MATLAB can't be started.
    """
    # Cases of the same filter read its files only once.
    load = functools.lru_cache(maxsize=None)(load_choice)
    current_dict = {}
    reason_dict = {}
    for case, path_tuple in path_dict.items():
        reason_list = []
        for part, path_str in zip(parts_of(case), path_tuple):
            saved_dict = version_dict(read_information(
                path_str, MANAGER_INFORMATION_STR))
            found_list = [saved_doubt(kind_str, saved_dict)
                          for kind_str in KIND_TUPLE]
            manager_str = part.manager_path_str
            if not any(found_list):
                # HLFR-00215: MATLAB is only needed to compare.
                if manager_str not in current_dict:
                    current_dict[manager_str] = read_current(link,
                                                             manager_str)
                found_list = current_doubts(saved_dict,
                                            current_dict[manager_str])
            reason_list += [reason_str for reason_str in found_list
                            if reason_str]
        reason_list += written_later(case, path_tuple, load)
        if reason_list:
            reason_dict[case] = tuple(dict.fromkeys(reason_list))
    return reason_dict


def version_dict(row_tuple: tuple) -> dict:
    """Put the information of a manager in a dict (LLFR-00500).

    Inputs:
        row_tuple: tuples (name, value).
    Outputs: the values as texts, by their names. A number is written in
        the same way whether MATLAB or a file gave it.
    """
    return {row[0]: (row[1] if isinstance(row[1], str)
                     else f"{float(row[1]):.15g}")
            for row in row_tuple
            if len(row) == 2 and isinstance(row[1], (str, int, float))}


def read_current(link, manager_path_str: str) -> tuple:
    """Read the versions that a manager has now (HLFR-00215).

    Inputs:
        link: the MatlabLink.
        manager_path_str: the path of the manager.
    Outputs: a tuple (versions as in version_dict, reason why they can't
        be read, or "").
    """
    name_str = os.path.basename(manager_path_str)
    try:
        row_tuple = link.read_information(manager_path_str)
    except (OSError, FileProblem) as error:
        return {}, f"{name_str}: {reason_of(error)}"
    if not row_tuple:
        # LLFR-00680: the method is optional.
        return {}, (f"{name_str} has no method get_information, so its "
                    "version can't be compared")
    return version_dict(row_tuple), ""


def is_versioned(kind_str: str, information_dict: dict) -> bool:
    """Tell whether a file is in Git or SVN (LLFR-00678).

    Inputs:
        kind_str: one of KIND_TUPLE.
        information_dict: what version_dict gave.
    Outputs: True when it has a revision that can be compared.
    """
    return (information_dict.get(f"{kind_str} version control", "").lower()
            in CONTROL_TUPLE
            and bool(information_dict.get(f"{kind_str} revision")))


def saved_doubt(kind_str: str, saved_dict: dict) -> str:
    """Say why a saved version can't be trusted (LLFR-00678).

    Inputs:
        kind_str: one of KIND_TUPLE.
        saved_dict: the versions in the SISO matrix file.
    Outputs: the reason, or "" when it can be compared.
    """
    if not is_versioned(kind_str, saved_dict):
        return (f"the {kind_str} was in neither Git nor SVN when the SISO "
                "matrix was created")
    if MODIFIED_STR in saved_dict[f"{kind_str} revision"]:
        return (f"the {kind_str} had changes that weren't committed when "
                "the SISO matrix was created")
    return ""


def current_doubts(saved_dict: dict, current_tuple: tuple) -> list:
    """Compare the saved versions with those of now (HLFR-00214).

    Inputs:
        saved_dict: the versions in the SISO matrix file.
        current_tuple: what read_current gave.
    Outputs: a reason for each file that may have changed.
    """
    current_dict, problem_str = current_tuple
    if problem_str:
        return [problem_str]
    reason_list = []
    for kind_str in KIND_TUPLE:
        old_str, new_str = [
            information_dict.get(f"{kind_str} revision", "")
            for information_dict in (saved_dict, current_dict)]
        if saved_dict.get(kind_str) != current_dict.get(kind_str):
            reason_list.append(f"the {kind_str} is another file now")
        elif not is_versioned(kind_str, current_dict):
            reason_list.append(f"the {kind_str} is in neither Git nor SVN")
        elif MODIFIED_STR in new_str:
            # LLFR-00678: the dates don't matter.
            reason_list.append(f"the {kind_str} has changes that aren't "
                               "committed")
        elif old_str != new_str:
            reason_list.append(
                f"the {kind_str} has another revision: it was "
                f"{old_str[:REVISION_LENGTH_I]} and is now "
                f"{new_str[:REVISION_LENGTH_I]}")
    return reason_list


def written_later(case, path_tuple: tuple, load) -> list:
    """Find the linear models that changed later (LLFR-00679).

    Inputs:
        case: the case.
        path_tuple: the paths of its SISO matrices.
        load: see siso_matrix.passing_models.
    Outputs: a list with one reason, or empty.
    """
    try:
        created_s = min(map(creation_time, path_tuple))
        name_list = [os.path.basename(path_str)
                     for path_str in case_models(case.choice, load)
                     if os.path.getmtime(path_str) > created_s]
    except (OSError, FileProblem) as error:
        return [reason_of(error)]
    if not name_list:
        return []
    more_str = ", ..." if len(name_list) > NAME_LIMIT_I else ""
    return [f"{len(name_list)} linear model file(s) were written after the "
            "SISO matrix was created: "
            + ", ".join(name_list[:NAME_LIMIT_I]) + more_str]


def creation_time(path_str: str) -> float:
    """Tell when a SISO matrix was created (LLFR-00679).

    Inputs:
        path_str: the path of its file.
    Outputs: the date in its name, or without one the time of the file,
        in seconds.
    """
    date_tuple = date_of(path_str)
    if date_tuple:
        return datetime.datetime(*date_tuple).timestamp()
    return os.path.getmtime(path_str)
