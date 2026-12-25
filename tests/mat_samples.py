"""Small MAT files for the tests: models, indexes and envelope filters."""

import os

from tests.support import SOURCE_FOLDER_STR  # noqa: F401, puts src on path

from model.envelope_filter import EnvelopeFilter, PASS_LIMITS_TUPLE
from model.envelope_filter_file import write_envelope_filter
from model.mat_cells import mat_file_bytes
from model.model_index import ModelIndex, write_index

VARIABLE_LIST = ["flap", "Alt"]


def write_cells(path_str: str, matrix_dict: dict) -> str:
    """Write a MAT file with cell matrices, and the folders it needs.

    Inputs:
        path_str: the path of the file.
        matrix_dict: from the name of each matrix to its rows.
    Outputs: the path.
    """
    os.makedirs(os.path.dirname(path_str), exist_ok=True)
    with open(path_str, "wb") as mat_file:
        mat_file.write(mat_file_bytes(matrix_dict))
    return path_str


def write_model(folder_str: str, relative_path_str: str,
                *value_tuple) -> str:
    """Write a plant linear model with the variables flap and Alt.

    Inputs:
        folder_str: the folder of the models.
        relative_path_str: the path of the model in it.
        value_tuple: the values of the variables; fewer values leave out
            the last variables.
    Outputs: the path of the model.
    """
    return write_cells(os.path.join(folder_str, relative_path_str), {
        "y_trim": [[name_str, value] for name_str, value
                   in zip(VARIABLE_LIST, value_tuple)]})


def write_sample_index(path_str: str, value_dict: dict,
                       variable_list: list = None) -> str:
    """Write an index file.

    Inputs:
        path_str: the path of the file.
        value_dict: from the file name of each model to its values.
        variable_list: the variables, or None for flap and Alt.
    Outputs: the path.
    """
    write_index(path_str, ModelIndex(variable_list or VARIABLE_LIST,
                                     value_dict))
    return path_str


def sample_filter(breakpoint_list: list, limits_tuple: tuple,
                  configuration_str: str = "flap",
                  envelope_str: str = "Alt") -> EnvelopeFilter:
    """Make a filter with one variable of each kind.

    Inputs:
        breakpoint_list: the breakpoints of the configuration variable.
        limits_tuple: the limits of every configuration.
        configuration_str, envelope_str: the names of the variables.
    Outputs: the filter.
    """
    envelope_filter = EnvelopeFilter()
    envelope_filter.set_configuration_variables([configuration_str])
    envelope_filter.set_breakpoints(configuration_str, breakpoint_list)
    envelope_filter.set_envelope_variables([envelope_str])
    for configuration_tuple in envelope_filter.configurations():
        envelope_filter.fill(configuration_tuple, limits_tuple)
    return envelope_filter


def write_sample_filter(path_str: str, breakpoint_list: list,
                        limits_tuple: tuple = PASS_LIMITS_TUPLE,
                        **name_dict) -> str:
    """Write an envelope filter file.

    Inputs:
        path_str: the path of the file.
        breakpoint_list, limits_tuple, name_dict: see sample_filter.
    Outputs: the path.
    """
    write_envelope_filter(path_str, sample_filter(
        breakpoint_list, limits_tuple, **name_dict))
    return path_str
