"""Reading and writing of envelope filter files."""

import math
import re

import numpy as np

from model.envelope_filter import (
    IMAGE_COUNT_I, EnvelopeFilter, has_empty_limit, has_wrong_order)
from model.envelope_image import EnvelopeImage
from model.files import FileProblem, write_file
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.numbers import number_text, rounded

ENVELOPE_PREFIX_STR = "EnvFilter_"
CONFIGURATIONS_NAME_STR = "configurations"
FIRST_CELL_STR = "configuration"
MATLAB_NAME_LENGTH_I = 63
# LLFR-00834: the matrix with the images and the one with their figures.
IMAGES_NAME_STR = "envelope_images"
FIGURES_NAME_STR = "envelope_figures"
# LLFR-00848: the first files could have a third image.
SAVED_IMAGE_COUNT_I = 3
IMAGE_TITLE_TUPLE = ("configuration", "image", "name", "x variable",
                     "y variable", "figure")
FIGURE_TITLE_STR = "content"


def value_in_name(value_f: float) -> str:
    """Write a value inside the name of a matrix (LLFR-00085).

    Inputs:
        value_f: a finite value with at most three decimals.
    Outputs: "2p5" for 2.5, "2n5" for -2.5, "10" for 10 and "10n0" for
        -10.
    """
    text_str = number_text(abs(value_f))
    if value_f < 0:
        return (text_str.replace(".", "n") if "." in text_str
                else text_str + "n0")
    return text_str.replace(".", "p")


def matrix_name(name_list: list, configuration_tuple: tuple) -> str:
    """Return the name of the cell matrix of a configuration.

    Inputs:
        name_list: the configuration variables, in order (LLFR-00084).
        configuration_tuple: their values.
    Outputs: a name that MATLAB accepts, except for its length, such as
        "flap10_slat20".
    """
    part_list = []
    for name_str, value_f in zip(name_list, configuration_tuple):
        # LLFR-00086: spaces go, and other characters become underscores.
        clean_str = re.sub(r"[^A-Za-z0-9_]", "_",
                           re.sub(r"\s", "", name_str))
        part_list.append(clean_str + value_in_name(value_f))
    full_name_str = "_".join(part_list)
    # LLFR-00087: MATLAB wants a letter first.
    if not full_name_str[0].isalpha():
        full_name_str = "x" + full_name_str
    return full_name_str


def matrix_names(envelope_filter: EnvelopeFilter) -> dict:
    """Name the matrices of all the configurations (LLFR-00084).

    Inputs:
        envelope_filter: the filter.
    Outputs: a dict from each configuration to its name, in the order of
        the menu.
    """
    name_list = list(envelope_filter.breakpoint_dict)
    return {configuration_tuple: matrix_name(name_list, configuration_tuple)
            for configuration_tuple in envelope_filter.limit_dict}


def reason_not_to_save(envelope_filter: EnvelopeFilter) -> str:
    """Say why a filter can't be saved yet.

    Inputs:
        envelope_filter: the filter.
    Outputs: a text for the user, or "" when it can be saved.
    """
    breakpoint_dict = envelope_filter.breakpoint_dict
    # LLFR-00050: both lists need a variable.
    if not breakpoint_dict:
        return "Choose at least one configuration variable."
    if not envelope_filter.envelope_list:
        return "Choose at least one flight envelope variable."
    # LLFR-00058: every configuration variable needs a breakpoint.
    without_list = [name_str for name_str, value_list
                    in breakpoint_dict.items() if not value_list]
    if without_list:
        return ("These configuration variables have no breakpoint: "
                f"{', '.join(without_list)}.")
    # LLFR-00082, LLFR-00083: the limits that aren't right are named.
    for is_wrong, title_str in (
            (has_empty_limit, "These limits are empty:"),
            (has_wrong_order, "The \"greater than or equal to\" value must "
             "be lower than the \"less than or equal to\" value in:")):
        found_list = envelope_filter.rows_where(is_wrong)
        if found_list:
            return "\n".join([title_str] + [
                f"{envelope_filter.text_of(configuration_tuple)}: "
                f"{', '.join(name_list)}"
                for configuration_tuple, name_list in found_list])
    # LLFR-00088, LLFR-00089: names that MATLAB can't tell apart or use.
    name_list = list(matrix_names(envelope_filter).values())
    variables_str = ", ".join(breakpoint_dict)
    if len(set(name_list)) < len(name_list):
        return ("Two configurations would have the same name in the file. "
                f"Change the configuration variables: {variables_str}.")
    if max(map(len, name_list)) > MATLAB_NAME_LENGTH_I:
        return ("The names of the configurations would have more than "
                f"{MATLAB_NAME_LENGTH_I} characters, the limit of MATLAB. "
                "Use fewer configuration variables.")
    return ""


def write_envelope_filter(path_str: str,
                          envelope_filter: EnvelopeFilter) -> None:
    """Write an envelope filter file.

    Inputs:
        path_str: the path of the file.
        envelope_filter: a filter without a reason_not_to_save.
    Outputs: none. Raises OSError when the file can't be written.
    """
    name_dict = matrix_names(envelope_filter)
    # LLFR-00090, LLFR-00091: the exact values of each configuration.
    matrix_dict = {CONFIGURATIONS_NAME_STR: [
        [FIRST_CELL_STR, *envelope_filter.breakpoint_dict],
        *([name_str, *configuration_tuple]
          for configuration_tuple, name_str in name_dict.items())]}
    # LLFR-00092: the rows follow the list of the variables.
    for configuration_tuple, name_str in name_dict.items():
        row_dict = envelope_filter.limit_dict[configuration_tuple]
        matrix_dict[name_str] = [
            [variable_str, *row_dict[variable_str]]
            for variable_str in envelope_filter.envelope_list]
    matrix_dict.update(image_matrices(envelope_filter, name_dict))
    write_file(path_str, mat_file_bytes(matrix_dict))


def read_envelope_filter(path_str: str) -> tuple:
    """Read an envelope filter file.

    Inputs:
        path_str: the path of the file.
    Outputs: a tuple (envelope filter, dict from each configuration to
        the name of its matrix). Raises OSError when the file can't be
        read and FileProblem when it isn't an envelope filter
        (LLFR-00116).
    """
    content_dict = read_mat_file(path_str)
    row_list = cell_rows(content_dict.get(CONFIGURATIONS_NAME_STR))
    if len(row_list) < 2 or len(row_list[0]) < 2:
        raise FileProblem("It isn't an envelope filter: it has no cell "
                          "matrix named configurations with variables and "
                          "values.")
    # LLFR-00044: the variables, the breakpoints and the configurations.
    variable_list = row_list[0][1:]
    check_names(variable_list)
    name_dict = {}
    for name, *value_list in row_list[1:]:
        if not isinstance(name, str) or not all(
                isinstance(value, float) and math.isfinite(value)
                for value in value_list):
            raise FileProblem("Its matrix configurations has values that "
                              "aren't numbers.")
        name_dict[tuple(map(rounded, value_list))] = name
    # LLFR-00116: each configuration has a matrix of its own.
    if len(set(name_dict.values())) != len(name_dict):
        raise FileProblem("Some of its configurations have the same name.")
    # The number is checked before the combinations are formed, because a
    # small file could form more of them than the memory holds.
    if (len(name_dict) != len(row_list) - 1
            or len(name_dict) != math.prod(
                len(set(column_tuple)) for column_tuple in zip(*name_dict))):
        raise FileProblem("Its matrix configurations doesn't have each "
                          "combination of the values once.")
    envelope_filter = EnvelopeFilter()
    envelope_filter.set_configuration_variables(variable_list)
    for column_i, variable_str in enumerate(variable_list):
        envelope_filter.set_breakpoints(variable_str, [
            configuration_tuple[column_i]
            for configuration_tuple in name_dict])
    limit_dict = {configuration_tuple: read_limits(content_dict, name_str)
                  for configuration_tuple, name_str in name_dict.items()}
    envelope_list = list(next(iter(limit_dict.values())))
    if any(list(row_dict) != envelope_list
           for row_dict in limit_dict.values()):
        raise FileProblem("Its configurations don't have the same flight "
                          "envelope variables.")
    check_names(variable_list + envelope_list)
    envelope_filter.set_envelope_variables(envelope_list)
    # The order of the menu, whatever that of the file.
    envelope_filter.limit_dict = {
        configuration_tuple: limit_dict[configuration_tuple]
        for configuration_tuple in envelope_filter.configurations()}
    read_images(content_dict, envelope_filter, name_dict)
    return envelope_filter, {
        configuration_tuple: name_dict[configuration_tuple]
        for configuration_tuple in envelope_filter.limit_dict}


def check_names(name_list: list) -> None:
    """Check the names of variables of a file (LLFR-00116).

    Inputs:
        name_list: the names.
    Outputs: none. Raises FileProblem when one is missing or repeated.
    """
    if (not all(isinstance(name, str) and name for name in name_list)
            or len(set(name_list)) != len(name_list)):
        raise FileProblem("Its names of variables are missing or repeated.")


def read_limits(content_dict: dict, name_str: str) -> dict:
    """Read the limits of one configuration (LLFR-00116).

    Inputs:
        content_dict: the variables of the file.
        name_str: the name of the matrix of the configuration.
    Outputs: a dict from each flight envelope variable to its limits.
        Raises FileProblem when the matrix is missing or damaged.
    """
    row_list = cell_rows(content_dict.get(name_str))
    if not row_list or len(row_list[0]) != 3:
        raise FileProblem(f"Its configuration {name_str} has no cell matrix "
                          "with three columns.")
    check_names([value_list[0] for value_list in row_list])
    if not all(isinstance(value, float) and not math.isnan(value)
               for value_list in row_list for value in value_list[1:]):
        raise FileProblem(f"Some limits of its configuration {name_str} "
                          "aren't numbers.")
    return {variable_str: (rounded(lower_f), rounded(upper_f))
            for variable_str, lower_f, upper_f in row_list}


def image_matrices(envelope_filter: EnvelopeFilter, name_dict: dict) -> dict:
    """Write the envelope images (HLFR-00262, LLFR-00834).

    Inputs:
        envelope_filter: the filter.
        name_dict: from each configuration to the name of its matrix.
    Outputs: the two cell matrices by their names, or {} without images.
        A figure that several images use is there only once.
    """
    row_list = []
    figure_dict = {}
    for configuration_tuple, name_str in name_dict.items():
        for place_i, image in enumerate(
                envelope_filter.images_of(configuration_tuple)):
            if image is not None:
                figure_i = figure_dict.setdefault(image.content_bytes,
                                                  len(figure_dict) + 1)
                row_list.append([
                    name_str, float(place_i + 1), image.name_str,
                    *image.variable_tuple, float(figure_i)])
    if not row_list:
        return {}
    return {IMAGES_NAME_STR: [list(IMAGE_TITLE_TUPLE), *row_list],
            FIGURES_NAME_STR: [[FIGURE_TITLE_STR], *(
                [np.frombuffer(content_bytes, np.uint8)]
                for content_bytes in figure_dict)]}


def read_images(content_dict: dict, envelope_filter: EnvelopeFilter,
                name_dict: dict) -> None:
    """Read the envelope images into a filter (HLFR-00262, LLFR-00835).

    Inputs:
        content_dict: the variables of the file.
        envelope_filter: the filter, with its configurations.
        name_dict: from each configuration to the name of its matrix.
    Outputs: none. A file without images leaves the filter without them.
        Raises FileProblem when they are damaged.
    """
    if IMAGES_NAME_STR not in content_dict:
        return
    problem = FileProblem("Its envelope images are damaged.")
    row_list = cell_rows(content_dict[IMAGES_NAME_STR])
    figure_array = content_dict.get(FIGURES_NAME_STR)
    if (not row_list or tuple(row_list[0]) != IMAGE_TITLE_TUPLE
            or not cell_rows(figure_array)):
        raise problem
    configuration_dict = {name_str: configuration_tuple for
                          configuration_tuple, name_str in name_dict.items()}
    # The first row is the title.
    content_list = [np.asarray(row[0]) for row in figure_array[1:]]
    for name, place, file_name, x_variable, y_variable, figure in row_list[
            1:]:
        if (name not in configuration_dict
                or place not in range(1, SAVED_IMAGE_COUNT_I + 1)
                or figure not in range(1, len(content_list) + 1)
                or not all(isinstance(text, str) for text in (
                    file_name, x_variable, y_variable))):
            raise problem
        content_array = content_list[int(figure) - 1]
        if content_array.dtype != np.uint8 or not content_array.size:
            raise problem
        if place > IMAGE_COUNT_I:
            continue
        envelope_filter.set_image(
            configuration_dict[name], int(place) - 1, EnvelopeImage(
                file_name, content_array.tobytes(),
                (x_variable, y_variable)))
