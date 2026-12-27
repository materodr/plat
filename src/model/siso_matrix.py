"""The files of the SISO matrices: their names, contents and reuse.

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import functools
import ntpath
import os
import re

import scipy.io

from model.execution import Case
from model.files import FileProblem, reason_of
from model.filtering import filter_models, load_choice
from model.mat_cells import cell_rows, read_mat_file
from model.result_files import (
    MATRIX_PREFIX_STR, date_of, with_date, without_date)
from model.session import (
    HIGH_LEVEL_STR, MEDIUM_LEVEL_STR, FilterChoice)

# LLFR-00308: the name of a case whose model folder is a whole disk.
ROOT_NAME_STR = "models"
# LLFR-00311, LLFR-00313: the names of the two cell matrices of a file.
MATRIX_NAME_STR = "siso_matrix"
INFORMATION_NAME_STR = "information"
# LLFR-00500: what the manager says about itself, apart from the rows that
# the reuse compares.
MANAGER_INFORMATION_STR = "manager_information"
# LLFR-00450: the row that only the partial KPI matrix has.
MATRIX_ROW_STR = "SISO matrix file"
# LLFR-00351, LLFR-00384: what Python reads of the SISO systems.
NUMBERS_NAME_STR = "a_b_c_d_matrix"
TYPES_NAME_STR = "siso_types"
FOLDER_ROW_STR = "model folder"
CONFIGURATION_ROW_STR = "configuration"
MANAGER_ROW_STR = "analysis model manager"
ANALYSIS_ROW_STR = "analysis"
# What the high level compares: the rows that aren't about the filters.
CONTENT_ROW_TUPLE = (FOLDER_ROW_STR, MANAGER_ROW_STR, ANALYSIS_ROW_STR)


class MatrixProblem(FileProblem):
    """Why the SISO matrices of a case can't be created (LLFR-00329).

    Inputs:
        reason_str: the reason.
        created_path_tuple: the paths of those that were (LLFR-00412).
    """

    def __init__(self, reason_str: str, created_path_tuple: tuple) -> None:
        """Keep the paths beside the reason (LLFR-00412).

        Inputs:
            reason_str, created_path_tuple: see the class.
        Outputs: none.
        """
        super().__init__(reason_str)
        self.created_path_tuple = created_path_tuple


@dataclasses.dataclass(frozen=True)
class MatrixPart:
    """What one manager gives to the SISO matrix of a case.

    Inputs:
        manager_path_str: the path of the manager.
        siso_name_tuple: the SISO systems to take from it.
        information_tuple: tuples (name, value), the rows of the
            information of its file.
    """

    # LLFR-00304, LLFR-00310: one file for each manager.
    manager_path_str: str
    siso_name_tuple: tuple
    information_tuple: tuple


@dataclasses.dataclass(frozen=True)
class SavedMatrix:
    """A SISO matrix file of the output folder (LLFR-00328).

    Inputs:
        path_str: its path.
        time_s: when it was written.
        information_tuple: the rows of its information, or () when it has
            none that can be read.
    """

    path_str: str
    time_s: float
    information_tuple: tuple


def base_name(path_str: str) -> str:
    """Return the name of a file without its extension (LLFR-00308).

    Inputs:
        path_str: its path.
    Outputs: the name, also of a file that was used on Windows.
    """
    path_module = (ntpath if re.match(r"[A-Za-z]:[\\/]|\\\\", path_str)
                   else os.path)
    return os.path.splitext(path_module.basename(path_str))[0]


def parts_of(case: Case) -> list:
    """Split a case by manager (LLFR-00310, LLFR-00313).

    Inputs:
        case: the case.
    Outputs: a MatrixPart for each manager, in the order of the analyses.
    """
    choice = case.choice
    row_list = [(FOLDER_ROW_STR, choice.folder_path_str),
                ("index", choice.index_path_str),
                ("envelope filter", choice.envelope_filter_path_str),
                (CONFIGURATION_ROW_STR, ", ".join(choice.ticked_name_tuple))]
    part_list = []
    for path_str in dict.fromkeys(element.manager_path_str for element
                                  in case.analysis_tuple):
        element_list = [element for element in case.analysis_tuple
                        if element.manager_path_str == path_str]
        part_list.append(MatrixPart(
            path_str,
            # LLFR-00304: each SISO system once.
            tuple(dict.fromkeys(element.siso_name_str
                                for element in element_list)),
            (*row_list, (MANAGER_ROW_STR, path_str), *(
                (ANALYSIS_ROW_STR, f"{element.siso_name_str}, "
                 f"{element.analysis_name_str}")
                for element in element_list))))
    return part_list


def folder_name(choice: FilterChoice) -> str:
    """Name the subfolder of a case (LLFR-00308).

    Inputs:
        choice: the choices of the case.
    Outputs: a name such as "EnvFilter_new_flap15", without a number.
    """
    if choice.envelope_filter_path_str:
        return "_".join([base_name(choice.envelope_filter_path_str),
                         *choice.ticked_name_tuple])
    if choice.index_path_str:
        return base_name(choice.index_path_str)
    # The root of a disk has no name.
    return (os.path.basename(os.path.normpath(choice.folder_path_str))
            or ROOT_NAME_STR)


def file_names(folder_name_str: str, part_list: list) -> list:
    """Name the files of a case (LLFR-00327).

    Inputs:
        folder_name_str: the name of its subfolder.
        part_list: its MatrixPart objects.
    Outputs: the name of the file of each part, without its date.
    """
    start_str = MATRIX_PREFIX_STR + folder_name_str
    if len(part_list) == 1:
        return [f"{start_str}.mat"]
    plain_list = [f"{start_str}_{base_name(part.manager_path_str)}"
                  for part in part_list]
    # Most systems see no difference between "m" and "M".
    taken_set = {plain_str.lower() for plain_str in plain_list}
    name_list = []
    for place_i, name_str in enumerate(plain_list):
        if name_str.lower() in (other_str.lower() for other_str
                                in plain_list[:place_i]):
            # Two managers of different folders may share a name.
            number_i = 2
            while f"{name_str}_{number_i}".lower() in taken_set:
                number_i += 1
            name_str += f"_{number_i}"
            taken_set.add(name_str.lower())
        name_list.append(name_str + ".mat")
    return name_list


def read_information(path_str: str,
                     name_str: str = INFORMATION_NAME_STR) -> tuple:
    """Read the information of a file of results (LLFR-00313).

    Inputs:
        path_str: the path of the file.
        name_str: the name of the cell matrix (LLFR-00500).
    Outputs: tuples (name, value), or () when it can't be read.
    """
    try:
        content_dict = read_mat_file(path_str, [name_str])
    except (OSError, FileProblem):
        return ()
    return tuple(tuple(row) for row in cell_rows(
        content_dict.get(name_str)))


def has_numbers(path_str: str) -> bool:
    """Tell whether Python can read the SISO systems (LLFR-00353).

    Inputs:
        path_str: the path of a SISO matrix file.
    Outputs: False for a file of an earlier version or a damaged one.
    """
    try:
        name_set = {entry_tuple[0] for entry_tuple
                    in scipy.io.whosmat(path_str)}
    except Exception:  # SciPy raises many kinds for a damaged file
        return False
    return {NUMBERS_NAME_STR, TYPES_NAME_STR} <= name_set


def read_model_names(path_str: str) -> list:
    """Read which linear models a SISO matrix has (LLFR-00319).

    Inputs:
        path_str: the path of the file.
    Outputs: their file names, or [] when the matrix can't be read.
    """
    try:
        content_dict = read_mat_file(path_str, [MATRIX_NAME_STR])
    except (OSError, FileProblem):
        return []
    return [row[0] for row in cell_rows(
        content_dict.get(MATRIX_NAME_STR))[1:]]


def saved_in(folder_path_str: str) -> list:
    """List the SISO matrix files of one subfolder (LLFR-00328).

    Inputs:
        folder_path_str: the path of the subfolder.
    Outputs: SavedMatrix objects; none when the folder can't be read.
    """
    saved_list = []
    try:
        name_list = sorted(os.listdir(folder_path_str))
    except OSError:
        return []
    for name_str in name_list:
        path_str = os.path.join(folder_path_str, name_str)
        if (name_str.startswith(MATRIX_PREFIX_STR)
                and name_str.lower().endswith(".mat")
                and os.path.isfile(path_str)):
            saved_list.append(SavedMatrix(
                path_str, os.path.getmtime(path_str),
                read_information(path_str)))
    return saved_list


def find_saved(output_path_str: str) -> list:
    """List the SISO matrix files of the output folder (LLFR-00328).

    Inputs:
        output_path_str: the path of the output folder.
    Outputs: the SavedMatrix objects of all its subfolders.
    """
    try:
        name_list = sorted(os.listdir(output_path_str))
    except OSError:
        return []
    return [saved for name_str in name_list
            for saved in saved_in(os.path.join(output_path_str, name_str))]


def target_paths(output_path_str: str, case: Case, date_str: str) -> list:
    """Choose the files of a case (LLFR-00308, LLFR-00309).

    Inputs:
        output_path_str: the path of the output folder.
        case: the case.
        date_str: when the case started (LLFR-00407).
    Outputs: the path of the file of each part. Its subfolder is new, has
        no SISO matrix or has those of the same case.
    """
    part_list = parts_of(case)
    name_str = folder_name(case.choice)
    number_i = 1
    while True:
        numbered_str = name_str + (f"_{number_i}" if number_i > 1 else "")
        folder_str = os.path.join(output_path_str, numbered_str)
        saved_list = saved_in(folder_str)
        is_free_b = os.path.isdir(folder_str) or not os.path.lexists(
            folder_str)
        path_list = [os.path.join(folder_str, file_str) for file_str
                     in file_names(numbered_str, part_list)]
        own_set = {(path_str, part.information_tuple)
                   for path_str, part in zip(path_list, part_list)}
        if is_free_b and all(
                (without_date(saved.path_str), saved.information_tuple)
                in own_set for saved in saved_list):
            return [with_date(path_str, date_str)
                    for path_str in path_list]
        number_i += 1


def passing_models(choice: FilterChoice, load=load_choice) -> list:
    """Find the linear models that pass the filters now (LLFR-00305).

    Inputs:
        choice: the choices of the case.
        load: load_choice, or a function that remembers what it gave.
    Outputs: their full paths. Raises OSError or FileProblem when a file
        can't be used.
    """
    if not os.path.isdir(choice.folder_path_str):
        raise FileProblem(
            f"The model folder {choice.folder_path_str} doesn't exist.")
    # Without the ticks, all the configurations of a filter are one load.
    _, filter_data, problem_list = load(
        dataclasses.replace(choice, ticked_name_tuple=()))
    if problem_list:
        raise FileProblem("\n".join(
            f"{os.path.basename(path_str)}: {reason_str}"
            for path_str, reason_str in problem_list))
    # A filter without its index passes nothing that can be told.
    model_list = filter_models(
        filter_data, choice.ticked_name_tuple).configuration_list or []
    return [os.path.join(choice.folder_path_str, *relative_str.split("/"))
            for _, relative_str in model_list]


def case_models(choice: FilterChoice, load=load_choice) -> list:
    """Find the linear models that the manager gets (LLFR-00305).

    Inputs:
        choice, load: see passing_models.
    Outputs: their full paths. Raises FileProblem also when no model
        passes (LLFR-00307).
    """
    path_list = passing_models(choice, load)
    if not path_list:
        raise FileProblem("No linear model passes the filters.")
    return path_list


def count_models(case_list: list) -> dict:
    """Count the linear models of cases (LLFR-00333).

    Inputs:
        case_list: the cases.
    Outputs: a dict from each case to its number, or to None when its
        files can't be used (LLFR-00334).
    """
    load = functools.lru_cache(maxsize=None)(load_choice)
    count_dict = {}
    for case in case_list:
        try:
            count_dict[case] = len(passing_models(case.choice, load))
        except (OSError, FileProblem):
            count_dict[case] = None
    return count_dict


def find_matches(output_path_str: str, case_list: list,
                 level_str: str, needs_numbers_b: bool = True) -> dict:
    """Find the saved SISO matrices of cases (LLFR-00314).

    Inputs:
        output_path_str: the path of the output folder.
        case_list: the cases.
        level_str: a level of model.session.
        needs_numbers_b: False to find also the files of an earlier
            version (LLFR-00353).
    Outputs: a dict from each case that has a match to the tuple of
        the paths of its files.
    """
    saved_list = [saved for saved in find_saved(output_path_str)
                  if not needs_numbers_b or has_numbers(saved.path_str)]
    # Cases of the same filter read its files only once.
    load = functools.lru_cache(maxsize=None)(load_choice)
    match_dict = {
        case: find_match(saved_list, case, level_str, load)
        for case in case_list}
    return {case: path_tuple for case, path_tuple
            in match_dict.items() if path_tuple}


def find_match(saved_list: list, case: Case,
               level_str: str, load=load_choice) -> tuple:
    """Find the saved SISO matrix of a case (LLFR-00314).

    Inputs:
        saved_list: what find_saved gave.
        case: the case.
        level_str: a level of model.session.
        load: see case_models.
    Outputs: the path of the matching file of each part with the most
        recent date in its name (HLFR-00135, LLFR-00318), or () when a
        part has none.
    """
    part_list = parts_of(case)
    name_str = folder_name(case.choice)
    if level_str == HIGH_LEVEL_STR:
        try:
            model_name_list = sorted(
                os.path.basename(path_str) for path_str
                in case_models(case.choice, load))
        except (OSError, FileProblem):
            return ()
        matches = functools.partial(has_same_content,
                                    model_name_list=model_name_list)
    elif level_str == MEDIUM_LEVEL_STR:
        matches = has_same_information
    else:
        file_dict = dict(zip(part_list, file_names(name_str, part_list)))
        matches = functools.partial(
            is_in_folder, folder_name_str=name_str,
            file_dict=file_dict if len(part_list) > 1 else {})
    path_list = []
    newest_list = sorted(saved_list, reverse=True, key=lambda saved: (
        date_of(saved.path_str), saved.time_s))
    for part in part_list:
        for saved in newest_list:
            if matches(saved, part):
                path_list.append(saved.path_str)
                break
        else:
            return ()
    return tuple(path_list)


def has_same_information(saved: SavedMatrix, part: MatrixPart) -> bool:
    """Compare at the medium level (LLFR-00320).

    Inputs:
        saved: a SISO matrix file.
        part: what the case needs from one manager.
    Outputs: True when the information is the same.
    """
    return saved.information_tuple == part.information_tuple


def has_same_content(saved: SavedMatrix, part: MatrixPart,
                     model_name_list: list) -> bool:
    """Compare at the high level (LLFR-00319).

    Inputs:
        saved, part: see has_same_information.
        model_name_list: the sorted names of the models that pass now.
    Outputs: True with the same model folder, models and analyses.
    """
    def content_rows(row_tuple: tuple) -> list:
        """Keep the rows that aren't about the filters (LLFR-00319).

        Inputs:
            row_tuple: the rows of an information.
        Outputs: the rows left, sorted, as their order doesn't matter.
        """
        return sorted((row for row in row_tuple
                       if row[0] in CONTENT_ROW_TUPLE), key=str)

    return (content_rows(saved.information_tuple)
            == content_rows(part.information_tuple)
            and sorted(read_model_names(saved.path_str), key=str)
            == model_name_list)


def is_in_folder(saved: SavedMatrix, part: MatrixPart, folder_name_str: str,
                 file_dict: dict) -> bool:
    """Compare at the low level (LLFR-00321).

    Inputs:
        saved, part: see has_same_information.
        folder_name_str: the name of the case.
        file_dict: the file name of each part, to tell several managers
            apart; empty for a single one.
    Outputs: True when the file is in the subfolder of that name.
    """
    folder_str, name_str = os.path.split(saved.path_str)
    return (os.path.basename(folder_str) == folder_name_str
            and (part not in file_dict
                 or file_dict[part] == without_date(name_str)))


def create_matrices(link, output_path_str: str, case: Case,
                    date_str: str) -> tuple:
    """Create the SISO matrix files of a case (LLFR-00305).

    It waits for MATLAB, so it runs away from the window.

    Inputs:
        link: the MatlabLink.
        output_path_str: the path of the output folder.
        case: the case.
        date_str: when the case started (LLFR-00407).
    Outputs: the paths of the files. Raises MatlabProblem when MATLAB
        can't be started (LLFR-00331), and FileProblem with the reason
        (a MatrixProblem once files may exist) when the case fails
        (LLFR-00329).
    """
    if not os.path.isdir(output_path_str):
        raise FileProblem(
            f"The output folder {output_path_str} doesn't exist.")
    model_path_list = case_models(case.choice)
    path_list = target_paths(output_path_str, case, date_str)
    for place_i, (part, path_str) in enumerate(
            zip(parts_of(case), path_list)):
        try:
            link.create_siso_matrix(part, model_path_list, path_str)
        except (OSError, FileProblem) as error:
            raise MatrixProblem(
                f"{os.path.basename(part.manager_path_str)}: "
                f"{reason_of(error)}", tuple(path_list[:place_i])
            ) from error
    return tuple(path_list)
