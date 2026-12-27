"""The index: the value of each variable for each plant linear model."""

import dataclasses
import math
import os

from model.files import FileProblem, write_file
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.numbers import rounded
from model.plant_models import (
    alphabetical, file_name_of, find_plant_models, read_seed_variables,
    read_trim)

INDEX_PREFIX_STR = "Index_"
INDEX_NAME_STR = "index"
FIRST_CELL_STR = "model"
RANGE_NAME_STR = "ranges"
# HLFR-00138, LLFR-00416: the same two matrices for the models of a case.
SUBINDEX_NAME_STR = "subindex"
SUBINDEX_RANGE_NAME_STR = "subindex_ranges"
RANGE_TITLE_TUPLE = ("variable", "minimum", "maximum")

# LLFR-00039: the reasons of the warning list.
REPEATED_REASON_STR = "repeated file name"
MISSING_REASON_STR = "missing variables"
NOT_NUMBER_REASON_STR = "value that isn't a number"
NO_TRIM_REASON_STR = "no y_trim"
UNREADABLE_REASON_STR = "file that can't be read"


@dataclasses.dataclass(frozen=True)
class ModelIndex:
    """The content of an index file.

    Inputs:
        variable_list: the names of the variables, in the order of the
            seed model.
        value_dict: from the file name of each model to the list of its
            values, in the order of variable_list.
        range_dict: from the name of each variable to its minimum and
            maximum, as the file holds them; None to compute them.
    """

    # LLFR-00036: the first row and the other rows of the cell matrix.
    variable_list: list
    value_dict: dict
    range_dict: dict = dataclasses.field(default=None, compare=False)

    def distinct_values(self, name_str: str) -> list:
        """Return the values that a variable takes (LLFR-00059).

        Inputs:
            name_str: the name of a variable of the index.
        Outputs: the distinct values after rounding to three decimals,
            in increasing order.
        """
        column_i = self.variable_list.index(name_str)
        return sorted({rounded(value_list[column_i])
                       for value_list in self.value_dict.values()})

    def value_range(self, name_str: str) -> tuple:
        """Return the minimum and the maximum of a variable (LLFR-00154).

        Inputs:
            name_str: the name of a variable of the index.
        Outputs: the two values, as they are in the models.
        """
        if self.range_dict is not None:
            return self.range_dict[name_str]
        column_i = self.variable_list.index(name_str)
        value_list = [row_list[column_i]
                      for row_list in self.value_dict.values()]
        return min(value_list), max(value_list)


class IndexCreation:
    """Create an index one model at a time.

    The caller calls process_next until is_finished, so it can show the
    progress and stop between two models (LLFR-00024, LLFR-00025).

    Inputs:
        variable_list: the variables of the seed model.
        folder_path_str: the folder of the models.
        path_list: the paths of the models, relative to the folder.

    Attributes:
        processed_i: how many models were already processed.
        total_i: how many models there are.
        value_dict: the values of the models that entered the index.
        warning_list: a tuple (relative path, reason) for each skipped
            model.
    """

    def __init__(self, variable_list: list, folder_path_str: str,
                 path_list: list) -> None:
        """Prepare the creation; no model is read yet (LLFR-00023).

        Inputs:
            variable_list, folder_path_str, path_list: see the class.
        Outputs: none.
        """
        self.variable_list = variable_list
        self.folder_path_str = folder_path_str
        # LLFR-00034: the first of the repeated names is the first here.
        self.path_list = alphabetical(path_list)
        self.processed_i = 0
        self.total_i = len(path_list)
        self.value_dict = {}
        self.warning_list = []
        self.seen_name_set = set()

    def is_finished(self) -> bool:
        """Tell whether every model was processed (LLFR-00024).

        Inputs: none.
        Outputs: True when no model is left.
        """
        return self.processed_i >= self.total_i

    def process_next(self) -> None:
        """Read the next model into the index or the warning list.

        Inputs: none.
        Outputs: none.
        """
        path_str = self.path_list[self.processed_i]
        name_str = file_name_of(path_str)
        if name_str in self.seen_name_set:
            reason_str = REPEATED_REASON_STR
        else:
            self.seen_name_set.add(name_str)
            reason_str = self.read_model(path_str, name_str)
        # LLFR-00039: every skipped model has its reason.
        if reason_str:
            self.warning_list.append((path_str, reason_str))
        self.processed_i += 1

    def read_model(self, path_str: str, name_str: str) -> str:
        """Read one model into value_dict, if it is complete.

        Inputs:
            path_str: its path, relative to the folder.
            name_str: its file name.
        Outputs: "" when the model entered the index, or the reason why
            it was skipped.
        """
        try:
            trim_dict = read_trim(os.path.join(self.folder_path_str,
                                               path_str))
        except (OSError, FileProblem):
            return UNREADABLE_REASON_STR  # LLFR-00032
        if not trim_dict:
            return NO_TRIM_REASON_STR  # LLFR-00032
        # LLFR-00030, LLFR-00040: a model that lacks variables.
        missing_list = [variable_str for variable_str in self.variable_list
                        if variable_str not in trim_dict]
        if missing_list:
            return f"{MISSING_REASON_STR}: {', '.join(missing_list)}"
        value_list = [trim_dict[variable_str]
                      for variable_str in self.variable_list]
        # LLFR-00031: texts, NaN and infinite values.
        wrong_list = [
            variable_str
            for variable_str, value in zip(self.variable_list, value_list)
            if not isinstance(value, float) or not math.isfinite(value)]
        if wrong_list:
            return f"{NOT_NUMBER_REASON_STR}: {', '.join(wrong_list)}"
        # LLFR-00029: the values are kept without rounding.
        self.value_dict[name_str] = value_list
        return ""

    def index(self) -> ModelIndex:
        """Return the index of the models read so far (LLFR-00033).

        Inputs: none.
        Outputs: the index, which has no model when all were skipped.
        """
        return ModelIndex(self.variable_list, self.value_dict)


def create_folder_index(folder_path_str: str) -> ModelIndex:
    """Create the index of a folder without its file (LLFR-00419).

    Inputs:
        folder_path_str: the folder of the models.
    Outputs: the index. It has no variable when no model has a y_trim.
    """
    path_list = find_plant_models(folder_path_str)
    variable_list = []
    for path_str in path_list:
        # LLFR-00420: the first one that can be a seed model.
        try:
            variable_list = read_seed_variables(
                os.path.join(folder_path_str, path_str))
            break
        except (OSError, FileProblem):
            continue
    if not variable_list:
        return ModelIndex([], {})
    creation = IndexCreation(variable_list, folder_path_str, path_list)
    while not creation.is_finished():
        creation.process_next()
    return creation.index()


def subindex_matrices(index: ModelIndex, model_name_tuple: tuple) -> dict:
    """Keep only some models of an index (HLFR-00138).

    Inputs:
        index: the index.
        model_name_tuple: the file names of the models, in the order of
            the rows (LLFR-00417).
    Outputs: the rows of the two cell matrices, by their names.
    """
    # LLFR-00418: a name that repeats has the values only once, because
    # the index is only about the first of those models.
    value_dict = dict(index.value_dict)
    empty_list = [math.nan] * len(index.variable_list)
    row_list = [[name_str, *value_dict.pop(name_str, empty_list)]
                for name_str in model_name_tuple]
    range_list = [list(RANGE_TITLE_TUPLE)]
    for column_i, variable_str in enumerate(index.variable_list, 1):
        # LLFR-00416: min and max don't work with NaN.
        value_list = [row[column_i] for row in row_list
                      if not math.isnan(row[column_i])] or [math.nan]
        range_list.append([variable_str, min(value_list), max(value_list)])
    return {
        SUBINDEX_NAME_STR: [[FIRST_CELL_STR, *index.variable_list],
                            *row_list],
        SUBINDEX_RANGE_NAME_STR: range_list}


def write_index(path_str: str, index: ModelIndex) -> None:
    """Write an index file.

    Inputs:
        path_str: the path of the file.
        index: an index with at least one model.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00035, LLFR-00036: the cell matrix, with its first cell.
    row_list = [[FIRST_CELL_STR, *index.variable_list]]
    row_list += [[name_str, *value_list]
                 for name_str, value_list in index.value_dict.items()]
    # LLFR-00154: the minimum and the maximum of each variable.
    range_list = [list(RANGE_TITLE_TUPLE)]
    range_list += [[name_str, *index.value_range(name_str)]
                   for name_str in index.variable_list]
    write_file(path_str, mat_file_bytes({INDEX_NAME_STR: row_list,
                                         RANGE_NAME_STR: range_list}))


def read_ranges(row_list: list, variable_list: list) -> dict:
    """Read the minimum and the maximum of each variable (LLFR-00154).

    Inputs:
        row_list: the rows of the matrix, empty when the file has none.
        variable_list: the variables of the index.
    Outputs: a dict for ModelIndex, or None when the matrix is missing,
        as in older files, or isn't complete.
    """
    # LLFR-00185: a matrix that isn't as it should counts as missing.
    if (not row_list or tuple(row_list[0]) != RANGE_TITLE_TUPLE
            or any(len(value_list) != len(RANGE_TITLE_TUPLE)
                   for value_list in row_list)):
        return None
    range_dict = {value_list[0]: tuple(value_list[1:])
                  for value_list in row_list[1:]}
    is_complete_b = list(range_dict) == variable_list and all(
        isinstance(value, float) and math.isfinite(value)
        for range_tuple in range_dict.values() for value in range_tuple)
    is_complete_b = is_complete_b and all(
        minimum_f <= maximum_f
        for minimum_f, maximum_f in range_dict.values())
    return range_dict if is_complete_b else None


def read_index(path_str: str) -> ModelIndex:
    """Read an index file.

    Inputs:
        path_str: the path of the file.
    Outputs: the index. Raises OSError when the file can't be read and
        FileProblem when it isn't an index (LLFR-00097).
    """
    content_dict = read_mat_file(path_str, [INDEX_NAME_STR, RANGE_NAME_STR])
    row_list = cell_rows(content_dict.get(INDEX_NAME_STR))
    if len(row_list) < 2 or len(row_list[0]) < 2:
        raise FileProblem("It isn't an index: it has no cell matrix named "
                          "index with variables and models.")
    variable_list = row_list[0][1:]
    name_list = [value_list[0] for value_list in row_list[1:]]
    for text_list in (variable_list, name_list):
        if (not all(isinstance(text, str) and text for text in text_list)
                or len(set(text_list)) != len(text_list)):
            raise FileProblem("Its names of variables or of models are "
                              "missing or repeated.")
    if not all(isinstance(value, float) and math.isfinite(value)
               for value_list in row_list[1:] for value in value_list[1:]):
        raise FileProblem("Some of its values aren't numbers.")
    return ModelIndex(
        variable_list,
        {value_list[0]: value_list[1:] for value_list in row_list[1:]},
        read_ranges(cell_rows(content_dict.get(RANGE_NAME_STR)),
                    variable_list))
