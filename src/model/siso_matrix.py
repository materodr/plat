"""The files of the SISO matrices: their names, contents and reuse.

This module is pure Python and has no user interface code (COR-00009).
"""

import collections
import dataclasses
import functools
import ntpath
import os
import re

import scipy

from model.custom_analysis import element_definitions
from model.execution import Case
from model.files import FileProblem, reason_of
from model.filtering import filter_models, load_choice
from model.mat_cells import cell_rows, read_mat_file
from model.model_index import (
    SUBINDEX_NAME_STR, ModelIndex, create_folder_index, read_index,
    subindex_matrices)
from model.result_files import MATRIX_PREFIX_STR, with_date, without_date
from model.session import FilterChoice
from model.working_copy import file_version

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
INDEX_ROW_STR = "index"
FILTER_ROW_STR = "envelope filter"
# LLFR-00790: the rows after that of a file, with its version.
VERSION_PART_TUPLE = ("version control", "link", "revision")
FILE_ROW_TUPLE = (FOLDER_ROW_STR, INDEX_ROW_STR, FILTER_ROW_STR)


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
                (INDEX_ROW_STR, choice.index_path_str),
                (FILTER_ROW_STR, choice.envelope_filter_path_str),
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


def choice_names(choice: FilterChoice) -> list:
    """Name the models of a case (LLFR-00269, LLFR-00685).

    Inputs:
        choice: the choices of the case.
    Outputs: the names of its envelope filter and of its configuration, or
        without a filter that of its index or else of its model folder.
    """
    if choice.envelope_filter_path_str:
        return [base_name(choice.envelope_filter_path_str),
                *choice.ticked_name_tuple]
    if choice.index_path_str:
        return [base_name(choice.index_path_str)]
    # The root of a disk has no name.
    return [os.path.basename(os.path.normpath(choice.folder_path_str))
            or ROOT_NAME_STR]


def case_names(case: Case) -> list:
    """Name a case (LLFR-00269, LLFR-00684).

    Inputs:
        case: the case.
    Outputs: the name of its manager, or of several joined with "+", and
        those of its models.
    """
    path_dict = dict.fromkeys(element.manager_path_str
                              for element in case.analysis_tuple)
    return ["+".join(map(base_name, path_dict)),
            *choice_names(case.choice)]


def case_text(case: Case) -> str:
    """Write the line of a case (LLFR-00269).

    Inputs:
        case: the case.
    Outputs: a text such as "manager, EnvFilter_new, flap15".
    """
    return ", ".join(case_names(case))


def folder_name(case: Case) -> str:
    """Name the subfolder of a case (LLFR-00308).

    Inputs:
        case: the case.
    Outputs: the names of its line, such as
        "manager_EnvFilter_new_flap15", without a number.
    """
    return "_".join(case_names(case))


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
                # The versions don't tell the cases apart.
                without_versions(read_information(path_str))))
    return saved_list


def without_versions(row_tuple: tuple,
                     name_tuple: tuple = FILE_ROW_TUPLE) -> tuple:
    """Leave the versions of files out of an information (LLFR-00790).

    Inputs:
        row_tuple: the rows of the information.
        name_tuple: the rows of the files.
    Outputs: the other rows.
    """
    left_out_set = {f"{name_str} {part_str}" for name_str in name_tuple
                    for part_str in VERSION_PART_TUPLE}
    return tuple(row for row in row_tuple
                 if not row or str(row[0]) not in left_out_set)


def with_versions(row_tuple: tuple,
                  name_tuple: tuple = FILE_ROW_TUPLE) -> tuple:
    """Add the versions that files have now (LLFR-00790, LLFR-00794).

    Inputs:
        row_tuple: the rows of the information of a case.
        name_tuple: the rows of the files. The earlier versions of the
            others stay.
    Outputs: the rows, with those of the version after each file. A version
        that can't be known has none.
    """
    row_list = []
    for row in without_versions(row_tuple, name_tuple):
        row_list.append(row)
        if (len(row) == 2 and str(row[0]) in name_tuple
                and row[1] and isinstance(row[1], str)):
            row_list += [(f"{row[0]} {part_str}", text_str)
                         for part_str, text_str in zip(
                             VERSION_PART_TUPLE, file_version(row[1]))]
    return tuple(row_list)


def find_saved(output_path_str: str, case: Case = None) -> list:
    """List the SISO matrix files of the output folder (LLFR-00328).

    Inputs:
        output_path_str: the path of the output folder.
        case: a case, to look only in the subfolders with its name, also
            those with a number (LLFR-00662), or None for all of them.
    Outputs: the SavedMatrix objects.
    """
    try:
        name_list = sorted(os.listdir(output_path_str))
    except OSError:
        return []
    if case is not None:
        name_list = [
            name_str for name_str in name_list if re.fullmatch(
                re.escape(folder_name(case)) + r"(_\d+)?", name_str)]
    saved_list = [
        saved for name_str in name_list
        for saved in saved_in(os.path.join(output_path_str, name_str))]
    # The number at the end may also be of the name of another case.
    return [saved for saved in saved_list if case is None
            or saved_names(saved) == choice_names(case.choice)]


def saved_names(saved: SavedMatrix) -> list:
    """Name the models that a SISO matrix was created for (LLFR-00662).

    Inputs:
        saved: the SISO matrix file.
    Outputs: the names as in choice_names, from the information of the
        file.
    """
    row_dict = {row[0]: str(row[1]) for row in saved.information_tuple
                if len(row) == 2}
    # Without a name the configuration adds nothing, as in choice_names.
    configuration_str = row_dict.get(CONFIGURATION_ROW_STR, "")
    return choice_names(FilterChoice(
        row_dict.get(FOLDER_ROW_STR, ""), row_dict.get("index", ""),
        row_dict.get("envelope filter", ""),
        (configuration_str,) if configuration_str else ()))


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
    name_str = folder_name(case)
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


def index_of(case: Case, folder_index_dict: dict,
             read=read_index) -> ModelIndex:
    """Find the index of the linear models of a case (HLFR-00138).

    Inputs:
        case: the case.
        folder_index_dict: the indexes already created, by the path of
            their folder. A new one is added to it (LLFR-00421).
        read: read_index, or a function that remembers what it gave.
    Outputs: the index. Raises FileProblem when the index file can't be
        read (LLFR-00422).
    """
    path_str = case.choice.index_path_str
    if path_str:
        try:
            return read(path_str)
        except (OSError, FileProblem) as error:
            raise FileProblem(f"{os.path.basename(path_str)}: "
                              f"{reason_of(error)}") from error
    # LLFR-00419: a case without an index file.
    folder_str = os.path.normpath(case.choice.folder_path_str)
    if folder_str not in folder_index_dict:
        folder_index_dict[folder_str] = create_folder_index(folder_str)
    return folder_index_dict[folder_str]


def subindex_rows(index: ModelIndex, model_name_list: list) -> list:
    """Write the subindex of a SISO matrix (HLFR-00213, LLFR-00668).

    Inputs:
        index: the index of its case.
        model_name_list: the file names of its linear models.
    Outputs: the rows of the cell matrix.
    """
    return subindex_matrices(index, tuple(model_name_list))[
        SUBINDEX_NAME_STR]


def matching_places(saved_name_list: list, needed_name_list: list) -> list:
    """Find the linear models that a case needs (LLFR-00663).

    Inputs:
        saved_name_list: the file names of the rows of a SISO matrix.
        needed_name_list: the file names of the models of the case.
    Outputs: the places of their rows, in the order of the matrix, or None
        when one is missing. Models of different subfolders may share a
        name; then the matrix must have as many of them.
    """
    saved_dict = collections.Counter(saved_name_list)
    needed_dict = collections.Counter(needed_name_list)
    if any(saved_dict[name_str] != count_i
           for name_str, count_i in needed_dict.items()):
        return None
    return [place_i for place_i, name_str in enumerate(saved_name_list)
            if name_str in needed_dict]


def create_matrices(link, output_path_str: str, case: Case,
                    date_str: str, folder_index_dict: dict) -> tuple:
    """Create the SISO matrix files of a case (LLFR-00305).

    It waits for MATLAB, so it runs away from the window.

    Inputs:
        link: the MatlabLink.
        output_path_str: the path of the output folder.
        case: the case.
        date_str: when the case started (LLFR-00407).
        folder_index_dict: see index_of.
    Outputs: the paths of the files. Raises MatlabProblem when MATLAB
        can't be started (LLFR-00331), and FileProblem with the reason
        (a MatrixProblem once files may exist) when the case fails
        (LLFR-00329).
    """
    if not os.path.isdir(output_path_str):
        raise FileProblem(
            f"The output folder {output_path_str} doesn't exist.")
    # LLFR-00548: MATLAB doesn't work for a case that can't end.
    element_definitions(case.analysis_tuple)
    model_path_list = case_models(case.choice)
    # HLFR-00213: it tells later which cases can reuse the matrix.
    row_list = subindex_rows(index_of(case, folder_index_dict), [
        os.path.basename(path_str) for path_str in model_path_list])
    path_list = target_paths(output_path_str, case, date_str)
    for place_i, (part, path_str) in enumerate(
            zip(parts_of(case), path_list)):
        part = dataclasses.replace(
            part, information_tuple=with_versions(part.information_tuple))
        try:
            link.create_siso_matrix(part, model_path_list, row_list,
                                    path_str)
        except (OSError, FileProblem) as error:
            raise MatrixProblem(
                f"{os.path.basename(part.manager_path_str)}: "
                f"{reason_of(error)}", tuple(path_list[:place_i])
            ) from error
    return tuple(path_list)
