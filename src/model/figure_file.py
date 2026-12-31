"""Reading of the figures of MATLAB, without MATLAB (LLFR-00829).

A `.fig` file is a MAT file. MATLAB up to R2025 writes the figure as
structures, and newer versions, or the compact option, as objects. Both
become the same tree here.
"""

import io
from dataclasses import dataclass

import numpy as np
import scipy

from model.files import FileProblem
from model.matlab_objects import ObjectBlock, object_numbers

STRUCTURE_PREFIX_STR = "hgS_"
OBJECT_PREFIX_STR = "hgM_"
CHILDREN_NAME_STR = "SerializableChildren"
# MATLAB adds these to the names of the properties of its objects.
SUFFIX_TUPLE = ("_I", "", "_IS")
AXES_KIND_STR = "axes"
LEGEND_KIND_STR = "legend"
COLORBAR_KIND_STR = "colorbar"
# The other kinds of axes, whose x and y aren't those of a plot.
OTHER_AXES_TUPLE = ("polaraxes", "geoaxes", "mapaxes", "ternaryaxes")
NUMBER_RULER_STR = "numericruler"
# A figure isn't deeper than this, so a damaged file can't repeat itself.
DEEPEST_LEVEL_I = 30
# How far from the vertical the camera of a flat plot can be.
CAMERA_TOLERANCE_F = 1e-6


class FigureNode:
    """An object of a figure, such as its axes or a line.

    Inputs:
        kind_str: its class in lowercase, such as "line".
        property_dict: from the name of each property to its value.
        child_list: the FigureNode objects inside it, in the order in
            which MATLAB draws them.
        read_part: a function that receives the name of a property and
            returns the FigureNode to which it points, or None.
    """

    def __init__(self, kind_str: str, property_dict: dict, child_list: list,
                 read_part) -> None:
        """Keep the object (LLFR-00829).

        Inputs:
            kind_str, property_dict, child_list, read_part: see the class.
        Outputs: none.
        """
        self.kind_str = kind_str
        self.property_dict = property_dict
        self.child_list = child_list
        self.read_part = read_part

    def value(self, name_str: str):
        """Return the value of a property (LLFR-00829).

        Inputs:
            name_str: its name in MATLAB, such as "XData".
        Outputs: the value, or None when the file doesn't have it because
            it is that of a new object.
        """
        for suffix_str in SUFFIX_TUPLE:
            if name_str + suffix_str in self.property_dict:
                return self.property_dict[name_str + suffix_str]
        return None

    def text(self, name_str: str, default_str: str = "") -> str:
        """Return a property as a text (LLFR-00829).

        Inputs:
            name_str: its name.
            default_str: the text of a new object.
        Outputs: the text, with a line for each of its rows.
        """
        text_list = texts_of(self.value(name_str))
        return "\n".join(text_list) if text_list else default_str

    def array(self, name_str: str) -> np.ndarray:
        """Return a property as numbers (LLFR-00829).

        Inputs:
            name_str: its name.
        Outputs: an array of floats, empty when it has no numbers.
        """
        value_array = np.asarray(self.value(name_str))
        if value_array.dtype.kind not in "biuf":
            return np.empty(0)
        return value_array.astype(float)

    def number(self, name_str: str, default_f: float) -> float:
        """Return a property as one number (LLFR-00829).

        Inputs:
            name_str: its name.
            default_f: the number of a new object.
        Outputs: the number.
        """
        value_array = self.array(name_str)
        return float(value_array.flat[0]) if value_array.size else default_f

    def is_on(self, name_str: str, default_b: bool) -> bool:
        """Tell whether a property is on (LLFR-00829).

        Inputs:
            name_str: its name.
            default_b: the choice of a new object.
        Outputs: the choice.
        """
        part = self.read_part(name_str)
        if part is not None:
            return bool(part.number("logical.Data", 1.0))
        value = self.value(name_str)
        if value is None:
            return default_b
        if texts_of(value):
            return texts_of(value)[0] == "on"
        return bool(self.number(name_str, 0.0))


@dataclass
class FigureAxis:
    """One of the two axes of a plot (LLFR-00830).

    Attributes:
        limit_tuple: its first and last values.
        is_log_b: it is logarithmic.
        is_reversed_b: it grows to the left or down.
        label: the FigureNode of its label, or None.
        tick_list: its marks.
        tick_text_list: the texts of the marks, or [] for their numbers.
        has_grid_b: the plot has grid lines at its marks.
    """

    limit_tuple: tuple
    is_log_b: bool
    is_reversed_b: bool
    label: object
    tick_list: list
    tick_text_list: list
    has_grid_b: bool


@dataclass
class EnvelopeFigure:
    """The figure of an envelope image, ready to be drawn (LLFR-00830).

    Attributes:
        axes: the FigureNode of its plot.
        x_axis, y_axis: the FigureAxis objects.
        title, legend, colorbar: their FigureNode objects, or None.
        color_map_array: the rows of its color map, or an empty array.
        color_limit_tuple: the values of the first and last colors, or ().
        shape_f: the height of the figure divided by its width.
        note_list: the names of the annotations over the figure, which
            aren't part of the plot.
    """

    axes: FigureNode
    x_axis: FigureAxis
    y_axis: FigureAxis
    title: object
    legend: object
    colorbar: object
    color_map_array: np.ndarray
    color_limit_tuple: tuple
    shape_f: float
    note_list: list


def read_figure(content_bytes: bytes) -> EnvelopeFigure:
    """Read the content of a `.fig` file (LLFR-00829, LLFR-00830).

    Inputs:
        content_bytes: the content of the file.
    Outputs: the figure. Raises FileProblem when plat can't use it.
    """
    try:
        return envelope_figure(figure_tree(scipy.io.loadmat(
            io.BytesIO(content_bytes))))
    except FileProblem:
        raise
    except NotImplementedError as error:
        raise FileProblem("It was saved as a MAT file of version 7.3, which "
                          "plat can't read. Save it again in MATLAB with "
                          "savefig.") from error
    except Exception as error:  # a damaged file fails in many ways
        raise FileProblem("It isn't a figure of MATLAB, or it is "
                          "damaged.") from error


def figure_tree(content_dict: dict) -> FigureNode:
    """Read the tree of a figure in either format (LLFR-00829).

    Inputs:
        content_dict: what SciPy read from the file.
    Outputs: the FigureNode of the figure. Raises FileProblem when there
        isn't exactly one.
    """
    figure_list = []
    for name_str, value in content_dict.items():
        if (name_str.startswith(STRUCTURE_PREFIX_STR) and value.size
                and value.dtype.names):
            figure_list = [structure_node(record, 0)
                           for record in value.ravel()]
    if not figure_list:
        block = ObjectBlock(content_dict)
        # The first object of the block holds the figures.
        figure_list = [
            object_node(block, object_i, 0) for object_i
            in object_numbers(block.properties(1).get("Format3Data"))]
    if len(figure_list) != 1:
        raise FileProblem(f"It has {len(figure_list)} figures in place of "
                          "one.")
    return figure_list[0]


def check_level(level_i: int) -> None:
    """Stop at a file that repeats itself (LLFR-00829).

    Inputs:
        level_i: how deep an object is in the figure.
    Outputs: none. Raises ValueError when it is too deep.
    """
    if level_i > DEEPEST_LEVEL_I:
        raise ValueError("The figure is too deep")


def structure_node(record, level_i: int) -> FigureNode:
    """Read an object that was saved as a structure (LLFR-00829).

    Inputs:
        record: the structure, with the fields type, properties, children
            and special.
        level_i: how deep it is in the figure.
    Outputs: its FigureNode.
    """
    check_level(level_i)
    property_dict = {}
    if record["properties"].size:
        property_record = record["properties"].ravel()[0]
        property_dict = {name_str: property_record[name_str]
                         for name_str in property_record.dtype.names or ()}
    node_list = []
    if record["children"].dtype.names:
        node_list = [structure_node(child_record, level_i + 1)
                     for child_record in record["children"].ravel()]
    # The axes say which of its texts are the title and the labels.
    part_dict = {}
    if "special" in record.dtype.names and node_list:
        for name_str, place in zip(("Title", "XLabel", "YLabel", "ZLabel"),
                                   record["special"].ravel()):
            if 0 < place <= len(node_list):
                part_dict[name_str] = node_list[int(place) - 1]
    kind_str = texts_of(record["type"])[0].lower().split(".")[-1]
    # The first child is the one that MATLAB draws last.
    return FigureNode(
        kind_str, property_dict,
        [node for node in reversed(node_list)
         if not any(node is part for part in part_dict.values())],
        part_dict.get)


def object_node(block: ObjectBlock, object_i: int,
                level_i: int) -> FigureNode:
    """Read an object that was saved as an object (LLFR-00829).

    Inputs:
        block: the objects of the file.
        object_i: its number.
        level_i: how deep it is in the figure.
    Outputs: its FigureNode.
    """
    check_level(level_i)
    property_dict = block.properties(object_i)

    def read_part(name_str: str):
        """Read the object to which a property points (LLFR-00829).

        Inputs:
            name_str: the name of the property.
        Outputs: its FigureNode, or None.
        """
        for suffix_str in SUFFIX_TUPLE:
            number_list = object_numbers(
                property_dict.get(name_str + suffix_str))
            if number_list and number_list[0]:
                return object_node(block, number_list[0], level_i + 1)
        return None

    child_list = []
    for name_str, value in property_dict.items():
        if name_str.endswith(CHILDREN_NAME_STR):
            child_list = [object_node(block, child_i, level_i + 1)
                          for child_i in reversed(object_numbers(value))]
    return FigureNode(block.class_name(object_i).lower(), property_dict,
                      child_list, read_part)


def texts_of(value) -> list:
    """Return the texts of a value of MATLAB (LLFR-00829).

    Inputs:
        value: a str, or an array of texts or of cells with texts.
    Outputs: the texts; an empty list for anything else.
    """
    if isinstance(value, str):
        return [value]
    if not isinstance(value, np.ndarray):
        return []
    if value.dtype.kind == "U":
        return [str(text) for text in value.ravel()]
    if value.dtype == object:
        return [text_str for cell in value.ravel()
                for text_str in (texts_of(cell) or [""])]
    return []


def nodes_inside(node: FigureNode) -> list:
    """List the objects of a figure that hold plots (LLFR-00830).

    Inputs:
        node: the FigureNode of the figure or of a panel.
    Outputs: the FigureNode objects inside it. Those of the axes stay in
        the axes.
    """
    found_list = []
    for child in node.child_list:
        found_list.append(child)
        if child.kind_str not in (AXES_KIND_STR, *OTHER_AXES_TUPLE):
            found_list += nodes_inside(child)
    return found_list


def envelope_figure(figure: FigureNode) -> EnvelopeFigure:
    """Find the parts of a figure (LLFR-00830).

    Inputs:
        figure: the FigureNode of the figure.
    Outputs: the EnvelopeFigure. Raises FileProblem when it isn't one flat
        plot with numbers on its two axes.
    """
    part_dict = {}
    axes_list = []
    note_list = []
    for node in nodes_inside(figure):
        # Old files have the legend and the color bar as other axes.
        tag_str = node.text("Tag").lower()
        kind_str = (tag_str if tag_str in (LEGEND_KIND_STR, COLORBAR_KIND_STR)
                    else node.kind_str)
        if kind_str in (LEGEND_KIND_STR, COLORBAR_KIND_STR):
            part_dict[kind_str] = node
        elif kind_str in ("scribeaxes", "annotationpane"):
            note_list += [child.kind_str for child in node.child_list]
        elif kind_str in (AXES_KIND_STR, *OTHER_AXES_TUPLE):
            axes_list.append(node)
    if len(axes_list) != 1 or axes_list[0].kind_str != AXES_KIND_STR:
        raise FileProblem("An envelope image needs a figure with one plot "
                          "that has an x-axis and a y-axis. This figure has "
                          f"{len(axes_list)} plots." if len(axes_list) != 1
                          else "Its plot has no x-axis and y-axis.")
    axes = axes_list[0]
    check_flat(axes)
    color_space = axes.read_part("ColorSpace") or axes
    color_map_array = color_space.array("Colormap")
    if not color_map_array.size:
        color_map_array = figure.array("Colormap")
    position = figure.read_part("StoragePosition")
    position_array = (position.array("PositionCache") if position
                      else figure.array("Position")).ravel()
    shape_f = 0.75
    if position_array.size == 4 and position_array[2] > 0:
        shape_f = float(position_array[3] / position_array[2])
        if not position and figure.text("Units", "pixels") == "characters":
            # A character is about twice as high as it is wide.
            shape_f *= 2
    return EnvelopeFigure(
        axes, read_axis(axes, "X"), read_axis(axes, "Y"),
        axes.read_part("Title"), part_dict.get(LEGEND_KIND_STR),
        part_dict.get(COLORBAR_KIND_STR), color_map_array,
        tuple(color_space.array("CLim").ravel()), shape_f, note_list)


def check_flat(axes: FigureNode) -> None:
    """Refuse a plot that isn't flat or has two y-axes (LLFR-00830).

    Inputs:
        axes: the FigureNode of the plot.
    Outputs: none. Raises FileProblem.
    """
    camera_array = axes.array("CameraPosition").ravel()
    target_array = axes.array("CameraTarget").ravel()
    if camera_array.size == target_array.size == 3:
        distance_array = np.abs(camera_array - target_array)
        size_array = np.abs(target_array) + 1.0
        if np.any(distance_array[:2] > CAMERA_TOLERANCE_F * size_array[:2]):
            raise FileProblem("Its plot is in three dimensions. An envelope "
                              "image needs a flat one.")
    if any("ActiveDataSpaceIndex" in name_str or "TargetManager" in name_str
           for name_str in axes.property_dict):
        raise FileProblem("Its plot has two y-axes, so plat can't know which "
                          "one the variable uses.")


def read_axis(axes: FigureNode, letter_str: str) -> FigureAxis:
    """Read one of the axes of a plot (LLFR-00830).

    Inputs:
        axes: the FigureNode of the plot.
        letter_str: "X" or "Y".
    Outputs: the FigureAxis. Raises FileProblem when it has no numbers.
    """
    space = axes.read_part("DataSpace") or axes
    ruler = axes.read_part(f"{letter_str}Ruler")
    if ruler is not None and ruler.kind_str != NUMBER_RULER_STR:
        raise FileProblem(f"Its {letter_str.lower()}-axis has dates or names "
                          "in place of numbers.")
    # What a new plot has isn't in the file.
    limit_array = space.array(f"{letter_str}Lim").ravel()
    limit_tuple = (tuple(map(float, limit_array)) if limit_array.size == 2
                   else (0.0, 1.0))
    is_log_b = space.text(f"{letter_str}Scale", "linear") == "log"
    if (not np.all(np.isfinite(limit_tuple))
            or limit_tuple[0] >= limit_tuple[1]
            or is_log_b and limit_tuple[0] <= 0):
        raise FileProblem(f"The limits of its {letter_str.lower()}-axis "
                          "aren't valid.")
    if ruler is None:
        label = axes.read_part(f"{letter_str}Label")
        tick_array = axes.array(f"{letter_str}Tick").ravel()
        text_list = texts_of(axes.value(f"{letter_str}TickLabel"))
    else:
        label = ruler.read_part("Label")
        tick_array = ruler.array("TickValues").ravel()
        text_list = texts_of(ruler.value("TickLabels"))
    if len(text_list) != len(tick_array) or not has_words(text_list):
        text_list = []
    return FigureAxis(
        limit_tuple, is_log_b,
        space.text(f"{letter_str}Dir", "normal") == "reverse", label,
        [float(tick_f) for tick_f in tick_array], text_list,
        axes.is_on(f"{letter_str}Grid", False))


def has_words(text_list: list) -> bool:
    """Tell whether the marks of an axis have texts of the user (LLFR-00830).

    Inputs:
        text_list: the texts of the marks.
    Outputs: False when they are numbers, which may lack the power of ten
        that MATLAB writes at the end of the axis.
    """
    for text_str in text_list:
        try:
            float(text_str or "0")
        except ValueError:
            if not text_str.startswith("10^"):
                return True
    return False
