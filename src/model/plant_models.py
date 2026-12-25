"""The files of the plant linear models (LLFR-00019)."""

import os

from model.files import FileProblem
from model.mat_cells import cell_rows, read_mat_file

TRIM_NAME_STR = "y_trim"


def is_plant_model(path_str: str) -> bool:
    """Tell whether a path names a plant linear model (LLFR-00019).

    Inputs:
        path_str: a path or a file name.
    Outputs: True for a ".mat" file whose name starts with "plm", in
        uppercase or lowercase letters.
    """
    name_str = os.path.basename(path_str).lower()
    return name_str.startswith("plm") and name_str.endswith(".mat")


def alphabetical(path_list: list) -> list:
    """Sort paths in alphabetical order (LLFR-00034).

    Inputs:
        path_list: relative paths.
    Outputs: the sorted list; uppercase and lowercase letters are told
        apart only when nothing else differs.
    """
    return sorted(path_list, key=lambda path_str: (path_str.lower(),
                                                   path_str))


def find_plant_models(folder_path_str: str) -> list:
    """List the plant linear models of a folder and all its subfolders.

    Inputs:
        folder_path_str: the path of the folder.
    Outputs: their paths relative to the folder, with "/" between the
        folders, in alphabetical order (LLFR-00028, LLFR-00034).
    """
    found_list = []
    for directory_str, _, file_name_list in os.walk(folder_path_str):
        for file_name_str in filter(is_plant_model, file_name_list):
            path_str = os.path.relpath(
                os.path.join(directory_str, file_name_str), folder_path_str)
            found_list.append(path_str.replace(os.sep, "/"))
    return alphabetical(found_list)


def file_name_of(relative_path_str: str) -> str:
    """Return the file name of a relative path (LLFR-00098).

    Inputs:
        relative_path_str: a path of find_plant_models.
    Outputs: what is after its last "/".
    """
    return relative_path_str.rsplit("/", 1)[-1]


def first_path_of_names(path_list: list) -> dict:
    """Keep the first path of each file name (LLFR-00034, LLFR-00099).

    Inputs:
        path_list: relative paths, in alphabetical order.
    Outputs: a dict from each file name to its first path.
    """
    path_dict = {}
    for path_str in path_list:
        path_dict.setdefault(file_name_of(path_str), path_str)
    return path_dict


def read_trim(path_str: str) -> dict:
    """Read the y_trim of a plant linear model.

    Inputs:
        path_str: the path of the model.
    Outputs: a dict from each variable name to its value: a float, a str,
        or None for anything else (LLFR-00027). It is empty when the
        model has no y_trim cell matrix with two columns (LLFR-00026).
        Raises OSError or FileProblem when the file can't be read.
    """
    content_dict = read_mat_file(path_str, [TRIM_NAME_STR])
    row_list = cell_rows(content_dict.get(TRIM_NAME_STR))
    trim_dict = {}
    for value_list in row_list:
        if len(value_list) != 2:
            return {}
        name = value_list[0]
        if isinstance(name, str) and name:
            trim_dict.setdefault(name, value_list[1])
    return trim_dict


def read_seed_variables(path_str: str) -> list:
    """Read the names of the variables of a seed model.

    Inputs:
        path_str: the path of the seed model.
    Outputs: the names in the first column of its y_trim. Raises OSError
        or FileProblem when it can't be a seed (LLFR-00026).
    """
    name_list = list(read_trim(path_str))
    if not name_list:
        raise FileProblem("It has no y_trim cell matrix with two columns: "
                          "the names of the variables and their values.")
    return name_list
