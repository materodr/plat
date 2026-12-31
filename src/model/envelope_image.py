"""The images of the envelopes and their previews (HLFR-00258, HLFR-00261).

An image is the figure as the user chose it. The points of the linear
models are only in the preview (LLFR-00833).
"""

import math
import os
from dataclasses import dataclass, replace

from model.files import FileProblem
from model.figure_drawing import draw_figure
from model.figure_file import read_figure
from model.numbers import rounded

FIGURE_EXTENSION_STR = ".fig"


@dataclass(frozen=True)
class EnvelopeImage:
    """An image of a configuration (HLFR-00259).

    Attributes:
        name_str: the name of its file.
        content_bytes: the content of that file, unchanged (LLFR-00833).
        variable_tuple: the variables of the x-axis and of the y-axis,
            each "" until the user chooses it.
    """

    name_str: str
    content_bytes: bytes
    variable_tuple: tuple = ("", "")

    def with_variable(self, side_i: int, name_str: str) -> "EnvelopeImage":
        """Return the image with another variable (LLFR-00823).

        Inputs:
            side_i: 0 for the x-axis, 1 for the y-axis.
            name_str: the variable.
        Outputs: the new image.
        """
        variable_list = list(self.variable_tuple)
        variable_list[side_i] = name_str
        return replace(self, variable_tuple=tuple(variable_list))


@dataclass
class ImagePreview:
    """An image with the points of the linear models (HLFR-00261).

    Attributes:
        name_str: the name of its file.
        content_bytes: the picture, as a PNG file.
        text_str: what the user has to know about it.
        note_str: the same without the variables, for the documents
            (LLFR-00846).
    """

    name_str: str
    content_bytes: bytes
    text_str: str
    note_str: str = ""


def read_image(path_str: str) -> EnvelopeImage:
    """Read an image that the user chose (LLFR-00828, LLFR-00829).

    Inputs:
        path_str: the path of the file.
    Outputs: the image without variables. Raises OSError when the file
        can't be read and FileProblem when plat can't draw it.
    """
    check_extension(path_str)
    with open(path_str, "rb") as figure_file:
        content_bytes = figure_file.read()
    # The problems of a figure are told now, not at the preview.
    draw_figure(read_figure(content_bytes), [])
    return EnvelopeImage(os.path.basename(path_str), content_bytes)


def models_of(index, name_list: list, configuration_tuple: tuple) -> list:
    """List the models of a configuration in an index (LLFR-00837).

    Inputs:
        index: the ModelIndex.
        name_list: the configuration variables.
        configuration_tuple: their values, rounded.
    Outputs: the values of each of its models, in the order of the
        variables of the index.
    """
    place_list = [index.variable_list.index(name_str)
                  for name_str in name_list]
    return [value_list for value_list in index.value_dict.values()
            if tuple(rounded(value_list[place_i]) for place_i in place_list)
            == configuration_tuple]


def preview_image(image: EnvelopeImage, index, model_list: list,
                  shape_f: float = None) -> ImagePreview:
    """Draw an image with one point for each model (LLFR-00838).

    Inputs:
        image: a complete image.
        index: the ModelIndex, which has its variables.
        model_list: the values of the models of the configuration.
        shape_f: see draw_figure.
    Outputs: the preview. Raises FileProblem when the figure can't be
        drawn.
    """
    figure = read_figure(image.content_bytes)
    place_list = [index.variable_list.index(name_str)
                  for name_str in image.variable_tuple]
    point_list = [tuple(value_list[place_i] for place_i in place_list)
                  for value_list in model_list]
    # LLFR-00838: the points outside the axes are only counted.
    inside_list = [
        point_tuple for point_tuple in point_list
        if all(math.isfinite(value_f)
               and axis.limit_tuple[0] <= value_f <= axis.limit_tuple[1]
               for value_f, axis in zip(point_tuple,
                                        (figure.x_axis, figure.y_axis)))]
    content_bytes, missing_list = draw_figure(figure, inside_list,
                                              shape_f)
    outside_i = len(point_list) - len(inside_list)
    text_list = [f"{len(inside_list)} of {len(point_list)} linear models "
                 "shown"]
    if outside_i:
        text_list[-1] += f", {outside_i} outside the axes"
    if missing_list:
        # LLFR-00832: what plat can't draw is named.
        text_list.append("Not drawn: " + ", ".join(missing_list))
    note_str = "\n".join(text_list)
    return ImagePreview(
        image.name_str, content_bytes, f"x: {image.variable_tuple[0]}, "
        f"y: {image.variable_tuple[1]}\n{note_str}", note_str)


def check_extension(path_str: str) -> None:
    """Refuse a file that isn't a figure of MATLAB (LLFR-00828).

    Inputs:
        path_str: the path of the file.
    Outputs: none. Raises FileProblem.
    """
    if not path_str.lower().endswith(FIGURE_EXTENSION_STR):
        raise FileProblem("An envelope image is a figure of MATLAB, a file "
                          "that ends with .fig.")
