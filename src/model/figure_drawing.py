"""The drawing of the figures of MATLAB with matplotlib (LLFR-00831).

They are pictures, not part of the user interface, so nothing here
imports Qt (COR-00010).
"""

import io
import re

import numpy as np

from model.analysis_plots import STYLE_DICT, STYLE_LOCK
from model.figure_file import EnvelopeFigure, FigureNode, texts_of
from model.files import FileProblem

WIDTH_IN_F = 8.0
RESOLUTION_I = 160
# The shapes that still fit in the window of the preview.
SHAPE_RANGE_TUPLE = (0.4, 1.6)
# The dashes of MATLAB have the same length in thin and in thick lines.
DASH_STYLE_DICT = {
    "lines.scale_dashes": False, "lines.dashed_pattern": [9, 5],
    "lines.dotted_pattern": [1, 2.5], "lines.dashdot_pattern": [8, 3, 1, 3],
    "patch.linewidth": 0.5}
TEXT_COLOR_STR = "#212121"
FIRST_COLOR_STR = "#1171BE"
GRID_COLOR_STR = "#DEDEDE"
REGION_ALPHA_F = 0.3
# LLFR-00854: the points of the linear models.
POINT_COLOR_STR = "#2EB82E"
POINT_SIZE_F = 52.0
# In points: the marker and the line of a new line of MATLAB.
MARKER_SIZE_F = 6.0
LINE_WIDTH_F = 0.5
MARKER_DICT = {
    "o": "o", "+": "+", "*": (6, 2, 0), ".": ".", "point": ".", "x": "x",
    "square": "s", "s": "s", "diamond": "d", "d": "d", "^": "^", "v": "v",
    ">": ">", "<": "<", "pentagram": "*", "p": "*", "hexagram": "h",
    "h": "h", "_": "_", "|": "|"}
LINE_STYLE_DICT = {"-": "-", "--": "--", ":": ":", "-.": "-."}
LEGEND_PLACE_DICT = {
    "north": "upper center", "south": "lower center", "east": "center right",
    "west": "center left", "northeast": "upper right",
    "northwest": "upper left", "southeast": "lower right",
    "southwest": "lower left"}
COLOR_NAME_DICT = {"red": "r", "green": "g", "blue": "b", "white": "w",
                   "black": "k", "yellow": "y", "cyan": "c", "magenta": "m"}
# The colors that MATLAB uses when the figure has no color map.
COLOR_MAP_TUPLE = (
    (0.242, 0.15, 0.66), (0.27, 0.214, 0.835), (0.281, 0.298, 0.94),
    (0.271, 0.386, 0.99), (0.201, 0.48, 0.991), (0.172, 0.566, 0.939),
    (0.129, 0.641, 0.891), (0.043, 0.704, 0.824), (0.077, 0.747, 0.722),
    (0.2, 0.779, 0.615), (0.355, 0.802, 0.467), (0.575, 0.793, 0.294),
    (0.783, 0.758, 0.161), (0.944, 0.729, 0.215), (0.995, 0.791, 0.201),
    (0.961, 0.89, 0.153), (0.977, 0.984, 0.081))
# What a text of MATLAB has besides words: \\alpha, V_{MO} and ft^2.
MARK_PATTERN_STR = (r"[_^](?:\{[^{}]*\}|\\[A-Za-z]+|.)"
                    r"|\\[A-Za-z]+|\\.")
STYLE_PATTERN_STR = (r"\\(?:bf|it|sl|rm|tt)\b"
                     r"|\\font(?:name|size)\{[^{}]*\}"
                     r"|\\color(?:\[\w+\])?\{[^{}]*\}")


def draw_figure(figure: EnvelopeFigure, point_list: list,
                shape_f: float = None) -> tuple:
    """Draw a figure of MATLAB as a picture (LLFR-00831).

    Inputs:
        figure: the figure.
        point_list: the points (x, y) of the linear models (HLFR-00261).
        shape_f: the height of the picture as a share of its width, or
            None for that of the figure.
    Outputs: a tuple (the bytes of a PNG file, the names of the kinds of
        objects that it couldn't draw, LLFR-00832). Raises FileProblem
        when the figure can't be drawn (LLFR-00840).
    """
    try:
        return picture_of(figure, point_list, shape_f)
    except Exception as error:  # matplotlib refuses odd values in many ways
        raise FileProblem(f"plat can't draw this figure: {error}") from error


def picture_of(figure: EnvelopeFigure, point_list: list,
               shape_f: float) -> tuple:
    """Draw a figure, with the errors of matplotlib (LLFR-00831).

    Inputs:
        figure, point_list, shape_f: see draw_figure.
    Outputs: that of draw_figure.
    """
    import matplotlib
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    height_f = WIDTH_IN_F * (shape_f or min(
        max(figure.shape_f, SHAPE_RANGE_TUPLE[0]), SHAPE_RANGE_TUPLE[1]))
    with STYLE_LOCK, matplotlib.rc_context(
            {**STYLE_DICT, **DASH_STYLE_DICT}):
        picture = Figure(figsize=(WIDTH_IN_F, height_f),
                         layout="constrained")
        FigureCanvasAgg(picture)
        drawing = FigureDrawing(figure, picture.add_subplot())
        drawing.draw()
        if point_list:
            drawing.axes.scatter(
                *zip(*point_list), s=POINT_SIZE_F, color=POINT_COLOR_STR,
                edgecolors="black", linewidths=1.0, zorder=1000)
        buffer = io.BytesIO()
        picture.savefig(buffer, format="png", dpi=RESOLUTION_I)
    return buffer.getvalue(), sorted(drawing.missing_set)


class FigureDrawing:
    """The drawing of the objects of a figure.

    Inputs:
        figure: the EnvelopeFigure.
        axes: the empty axes of matplotlib.

    Attributes:
        color_map, color_scale: the colors of the values.
        missing_set: the kinds of objects that couldn't be drawn.
        named_list: tuples (name, what was drawn) for the legend.
        order_i: the place of the next object, over the earlier ones.
    """

    def __init__(self, figure: EnvelopeFigure, axes) -> None:
        """Prepare the colors (LLFR-00831).

        Inputs:
            figure, axes: see the class.
        Outputs: none.
        """
        from matplotlib.colors import (
            LinearSegmentedColormap, ListedColormap, Normalize)

        self.figure = figure
        self.axes = axes
        color_array = figure.color_map_array
        if color_array.ndim == 2 and color_array.shape[1] == 3:
            self.color_map = ListedColormap(np.clip(color_array, 0, 1))
        else:
            self.color_map = LinearSegmentedColormap.from_list(
                "matlab", COLOR_MAP_TUPLE)
        self.color_scale = Normalize(*(figure.color_limit_tuple or (0, 1)))
        self.missing_set = set(figure.note_list)
        self.named_list = []
        self.order_i = 10

    def draw(self) -> None:
        """Draw the axes and everything in them (LLFR-00831).

        Inputs: none.
        Outputs: none.
        """
        for node in self.figure.axes.child_list:
            self.draw_node(node)
        self.draw_axes()
        if self.figure.legend is not None:
            self.draw_legend(self.figure.legend)
        if self.figure.colorbar is not None:
            from matplotlib.cm import ScalarMappable

            self.axes.figure.colorbar(
                ScalarMappable(self.color_scale, self.color_map),
                ax=self.axes)

    def draw_node(self, node: FigureNode) -> None:
        """Draw an object, or note that plat can't (LLFR-00832).

        Inputs:
            node: the object.
        Outputs: none.
        """
        # LLFR-00831: from the first object to the one on top.
        self.order_i += 1
        if not node.is_on("Visible", True):
            return
        draw_dict = {
            "line": self.draw_line, "lineseries": self.draw_line,
            "stair": self.draw_line, "stairseries": self.draw_line,
            "functionline": self.draw_line, "patch": self.draw_patch,
            "scatter": self.draw_scatter, "scattergroup": self.draw_scatter,
            "area": self.draw_area, "areaseries": self.draw_area,
            "contour": self.draw_contour, "contourgroup": self.draw_contour,
            "text": self.draw_text, "image": self.draw_image,
            "constantline": self.draw_constant_line,
            "constantregion": self.draw_constant_region,
            "rectangle": self.draw_rectangle, "polygon": self.draw_polygon}
        if node.kind_str in ("group", "hggroup", "transform"):
            for child in node.child_list:
                self.draw_node(child)
            return
        drawn = None
        if node.kind_str in draw_dict:
            try:
                drawn = draw_dict[node.kind_str](node)
            except Exception:  # its values don't fit together
                drawn = None
        if drawn is None:
            self.missing_set.add(node.kind_str)
        elif node.text("DisplayName"):
            self.named_list.append((node.text("DisplayName"), drawn))

    # The colors

    def color_of(self, node: FigureNode, name_str: str, default,
                 automatic="none"):
        """Return the color of a property (LLFR-00831).

        Inputs:
            node: the object.
            name_str: the property, such as "FaceColor".
            default: the color of a new object.
            automatic: the color for "auto" and "flat".
        Outputs: a color of matplotlib, or "none".
        """
        color_array = node.array(name_str).ravel()
        if color_array.size == 3:
            return tuple(np.clip(color_array, 0, 1))
        text_str = node.text(name_str)
        if text_str in ("auto", "flat", "interp"):
            return automatic
        return COLOR_NAME_DICT.get(text_str, text_str) or default

    def mapped_colors(self, value_array: np.ndarray) -> np.ndarray:
        """Turn values into the colors of the color map (LLFR-00831).

        Inputs:
            value_array: rows with a value or with the three parts of a
                color.
        Outputs: one color for each row.
        """
        if value_array.ndim == 2 and value_array.shape[1] == 3:
            return np.clip(value_array, 0, 1)
        return self.color_map(self.color_scale(value_array.ravel()))

    # The objects

    def draw_line(self, node: FigureNode):
        """Draw a line and its markers (LLFR-00831).

        Inputs:
            node: a line or a stair.
        Outputs: what was drawn, or None.
        """
        y_array = node.array("YData").ravel()
        x_array = node.array("XData").ravel()
        if not x_array.size:
            x_array = np.arange(1.0, y_array.size + 1)
        if x_array.size != y_array.size or not y_array.size:
            return None
        color = self.color_of(node, "Color", TEXT_COLOR_STR)
        marker_str = node.text("Marker", "none")
        size_f = node.number("MarkerSize", MARKER_SIZE_F)
        return self.axes.plot(
            x_array, y_array, color=color,
            linestyle=LINE_STYLE_DICT.get(node.text("LineStyle", "-"),
                                          "none"),
            linewidth=node.number("LineWidth", LINE_WIDTH_F),
            marker=MARKER_DICT.get(marker_str, "none"),
            markersize=size_f,
            markeredgewidth=node.number("LineWidth", LINE_WIDTH_F),
            markeredgecolor=self.color_of(node, "MarkerEdgeColor", color,
                                          color),
            markerfacecolor=self.color_of(node, "MarkerFaceColor", "none",
                                          "white"),
            drawstyle=("steps-post" if node.kind_str.startswith("stair")
                       else "default"),
            zorder=self.order_i)[0]

    def draw_patch(self, node: FigureNode):
        """Draw the faces of a patch (LLFR-00831).

        Inputs:
            node: the patch.
        Outputs: what was drawn, or None.
        """
        from matplotlib.collections import PolyCollection

        vertex_array = node.array("Vertices")
        face_array = np.atleast_2d(node.array("Faces"))
        if vertex_array.ndim != 2 or not face_array.size:
            return None
        place_list = [face[np.isfinite(face)].astype(int) - 1
                      for face in face_array]
        polygon_list = [vertex_array[place_array, :2]
                        for place_array in place_list]
        color_array = np.atleast_2d(node.array("FaceVertexCData"))
        flat_color = self.color_of(node, "", "none")
        if color_array.size:
            if (len(color_array) == len(vertex_array)
                    and len(color_array) != len(place_list)):
                # One color for each corner: each face takes their mean.
                color_array = np.array([color_array[place_array].mean(axis=0)
                                        for place_array in place_list])
            flat_color = self.mapped_colors(color_array)
        return self.axes.add_collection(PolyCollection(
            polygon_list, zorder=self.order_i,
            facecolors=self.color_of(node, "FaceColor", TEXT_COLOR_STR,
                                     flat_color),
            edgecolors=self.color_of(node, "EdgeColor", TEXT_COLOR_STR,
                                     flat_color),
            alpha=node.number("FaceAlpha", 1.0),
            linestyles=LINE_STYLE_DICT.get(node.text("LineStyle", "-"),
                                           "none"),
            linewidths=node.number("LineWidth", LINE_WIDTH_F)),
            autolim=False)

    def draw_scatter(self, node: FigureNode):
        """Draw separate points (LLFR-00831).

        Inputs:
            node: the points.
        Outputs: what was drawn, or None.
        """
        x_array = node.array("XData").ravel()
        y_array = node.array("YData").ravel()
        if x_array.size != y_array.size or not x_array.size:
            return None
        color_array = node.array("CData")
        flat_color = self.color_of(node, "", FIRST_COLOR_STR)
        if color_array.size:
            if color_array.size != 3 and 1 in color_array.shape:
                color_array = color_array.ravel()
            flat_color = self.mapped_colors(color_array)
        size_array = node.array("SizeData").ravel()
        return self.axes.scatter(
            x_array, y_array, s=size_array if size_array.size else 36.0,
            marker=MARKER_DICT.get(node.text("Marker", "o"), "o"),
            facecolors=self.color_of(node, "MarkerFaceColor", "none",
                                     flat_color),
            edgecolors=self.color_of(node, "MarkerEdgeColor", flat_color,
                                     flat_color),
            linewidths=node.number("LineWidth", LINE_WIDTH_F),
            zorder=self.order_i)

    def draw_area(self, node: FigureNode):
        """Draw the area below a line (LLFR-00831).

        Inputs:
            node: the area.
        Outputs: what was drawn, or None.
        """
        x_array = node.array("XCoords").ravel()
        y_array = node.array("YCoords").ravel()
        if not x_array.size:
            x_array = node.array("XData").ravel()
            y_array = node.array("YData").ravel()
            base_f = node.number("BaseValue", 0.0)
            if x_array.size:
                x_array = np.r_[x_array[0], x_array, x_array[-1]]
                y_array = np.r_[base_f, y_array, base_f]
        return self.fill(node, x_array, y_array, 1.0)

    def fill(self, node: FigureNode, x_array: np.ndarray,
             y_array: np.ndarray, alpha_f: float):
        """Draw one filled shape (LLFR-00831).

        Inputs:
            node: the object with its colors.
            x_array, y_array: its corners.
            alpha_f: how opaque a new object is.
        Outputs: what was drawn, or None.
        """
        if x_array.size != y_array.size or not x_array.size:
            return None
        return self.axes.fill(
            x_array, y_array,
            facecolor=self.color_of(node, "FaceColor", FIRST_COLOR_STR,
                                    FIRST_COLOR_STR),
            edgecolor=self.color_of(node, "EdgeColor", TEXT_COLOR_STR),
            alpha=node.number("FaceAlpha", alpha_f),
            linewidth=node.number("LineWidth", LINE_WIDTH_F),
            zorder=self.order_i)[0]

    def draw_contour(self, node: FigureNode):
        """Draw the lines or the areas of a contour (LLFR-00831).

        Inputs:
            node: the contour.
        Outputs: what was drawn, or None.
        """
        z_array = node.array("ZData")
        level_array = np.unique(node.array("LevelList").ravel())
        if z_array.ndim != 2 or min(z_array.shape) < 2 or not level_array.size:
            return None
        x_array, y_array = node.array("XData"), node.array("YData")
        x_array = x_array if x_array.size else np.arange(z_array.shape[1]) + 1
        y_array = y_array if y_array.size else np.arange(z_array.shape[0]) + 1
        if x_array.shape != z_array.shape:
            x_array, y_array = x_array.ravel(), y_array.ravel()
        value_tuple = (x_array, y_array, z_array)
        is_filled_b = node.is_on("Fill", False)
        if is_filled_b:
            top_f = max(float(np.nanmax(z_array)), float(level_array[-1])) + 1
            areas = self.axes.contourf(
                *value_tuple, levels=[*level_array, top_f],
                colors=self.color_map(self.color_scale(level_array)),
                zorder=self.order_i)
        color = self.color_of(
            node, "LineColor", None, None) or self.color_of(
                node, "EdgeColor", None, None)
        has_lines_b = (node.text("LineStyle", "-") != "none"
                       and color != "none")
        # Lines without a width still give the places of the numbers.
        lines = self.axes.contour(
            *value_tuple, levels=level_array, zorder=self.order_i,
            colors=(self.color_map(self.color_scale(level_array))
                    if color is None else [color]),
            linewidths=(node.number("LineWidth", LINE_WIDTH_F)
                        if has_lines_b else 0.0),
            linestyles=LINE_STYLE_DICT.get(node.text("LineStyle", "-"), "-"))
        if node.is_on("ShowText", False):
            self.axes.clabel(lines, colors=TEXT_COLOR_STR, fontsize=9)
        return areas if is_filled_b and not has_lines_b else lines

    def draw_text(self, node: FigureNode):
        """Write a text at its place (LLFR-00831).

        Inputs:
            node: the text.
        Outputs: what was drawn, or None.
        """
        place_array = node.array("Position").ravel()
        unit_str = node.text("Units", "data")
        if not node.text("String").strip():
            return True
        if place_array.size < 2 or unit_str not in ("data", "normalized"):
            return None
        vertical_str = node.text("VerticalAlignment", "middle")
        return self.axes.text(
            *place_array[:2], shown_text(node),
            transform=(self.axes.transData if unit_str == "data"
                       else self.axes.transAxes),
            color=self.color_of(node, "Color", TEXT_COLOR_STR),
            fontsize=node.number("FontSize", 10.0),
            fontweight=node.text("FontWeight", "normal"),
            rotation=node.number("Rotation", 0.0), rotation_mode="anchor",
            horizontalalignment=node.text("HorizontalAlignment", "left"),
            verticalalignment={"middle": "center", "cap": "top"}.get(
                vertical_str, vertical_str),
            clip_on=node.is_on("Clipping", False), zorder=self.order_i)

    def draw_image(self, node: FigureNode):
        """Draw a picture inside the axes (LLFR-00831).

        Inputs:
            node: the picture.
        Outputs: what was drawn, or None.
        """
        value_array = np.asarray(node.value("CData"))
        if (value_array.dtype.kind not in "biuf" or value_array.ndim < 2
                or self.figure.x_axis.is_log_b
                or self.figure.y_axis.is_log_b):
            return None
        extent_list = []
        for name_str, count_i in (("XData", value_array.shape[1]),
                                  ("YData", value_array.shape[0])):
            # The data has the centers of the first and last cells.
            end_array = node.array(name_str).ravel()
            first_f, last_f = ((end_array[0], end_array[-1])
                               if end_array.size > 1 else (1.0, count_i))
            half_f = (last_f - first_f) / max(count_i - 1, 1) / 2 or 0.5
            extent_list += [first_f - half_f, last_f + half_f]
        color_dict = {}
        if value_array.ndim == 2:
            if node.text("CDataMapping", "direct") == "scaled":
                color_dict = {"norm": self.color_scale}
            else:
                # The values are rows of the color map, from 1, or from 0
                # when they are whole numbers of few bytes.
                first_i = int(value_array.dtype.kind == "f")
                color_dict = {"vmin": first_i,
                              "vmax": first_i + self.color_map.N - 1}
            color_dict["cmap"] = self.color_map
        elif value_array.shape[2] != 3:
            return None
        return self.axes.imshow(
            value_array, origin="lower", extent=extent_list, aspect="auto",
            interpolation="nearest", zorder=self.order_i, **color_dict)

    def draw_constant_line(self, node: FigureNode):
        """Draw a line across the axes, with its label (LLFR-00831).

        Inputs:
            node: the line of xline or yline.
        Outputs: what was drawn, or None.
        """
        value_array = node.array("Value").ravel()
        if not value_array.size:
            return None
        is_vertical_b = node.text("InterceptAxis", "y") == "x"
        color = self.color_of(node, "Color", TEXT_COLOR_STR)
        line = (self.axes.axvline if is_vertical_b else self.axes.axhline)(
            value_array[0], color=color,
            linestyle=LINE_STYLE_DICT.get(node.text("LineStyle", "-"),
                                          "none"),
            linewidth=node.number("LineWidth", LINE_WIDTH_F),
            zorder=self.order_i)
        if node.text("Label"):
            place_tuple = ((value_array[0], 0.98) if is_vertical_b
                           else (0.98, value_array[0]))
            self.axes.text(
                *place_tuple, shown_text(node, "Label"), color=color,
                transform=(self.axes.get_xaxis_transform() if is_vertical_b
                           else self.axes.get_yaxis_transform()),
                rotation=90 if is_vertical_b else 0,
                horizontalalignment="right",
                verticalalignment="top" if is_vertical_b else "bottom",
                zorder=self.order_i)
        return line

    def draw_constant_region(self, node: FigureNode):
        """Draw a band across the axes (LLFR-00831).

        Inputs:
            node: the band of xregion or yregion.
        Outputs: what was drawn, or None.
        """
        value_array = node.array("Value").ravel()
        if value_array.size != 2:
            return None
        is_vertical_b = node.text("InterceptAxis", "y") == "x"
        return (self.axes.axvspan if is_vertical_b else self.axes.axhspan)(
            # MATLAB draws the bands behind everything else.
            *value_array, linewidth=0, zorder=1,
            color=self.color_of(node, "FaceColor", "#7F7F7F"),
            alpha=node.number("FaceAlpha", REGION_ALPHA_F))

    def draw_rectangle(self, node: FigureNode):
        """Draw a rectangle or an ellipse (LLFR-00831).

        Inputs:
            node: the rectangle.
        Outputs: what was drawn, or None.
        """
        from matplotlib.patches import Ellipse, Rectangle

        place_array = node.array("Position").ravel()
        curvature_array = node.array("Curvature").ravel()
        if place_array.size != 4:
            return None
        x_f, y_f, width_f, height_f = place_array
        style_dict = {
            "facecolor": self.color_of(node, "FaceColor", "none"),
            "edgecolor": self.color_of(node, "EdgeColor", TEXT_COLOR_STR),
            "linewidth": node.number("LineWidth", LINE_WIDTH_F),
            "zorder": self.order_i}
        if curvature_array.size and curvature_array.min() >= 1:
            return self.axes.add_patch(Ellipse(
                (x_f + width_f / 2, y_f + height_f / 2), width_f, height_f,
                **style_dict))
        if curvature_array.size and curvature_array.max() > 0:
            return None
        return self.axes.add_patch(Rectangle((x_f, y_f), width_f, height_f,
                                             **style_dict))

    def draw_polygon(self, node: FigureNode):
        """Draw a polygon of polyshape (LLFR-00831).

        Inputs:
            node: the polygon.
        Outputs: what was drawn, or None.
        """
        shape = node.read_part("Shape")
        value = shape.value("any") if shape else None
        if value is None or not value.dtype.names or (
                "Vertices" not in value.dtype.names):
            return None
        vertex_array = np.asarray(value["Vertices"].flat[0], dtype=float)
        # The holes and the separate parts have an empty row before them.
        if (vertex_array.ndim != 2
                or not np.all(np.isfinite(vertex_array))):
            return None
        return self.fill(node, vertex_array[:, 0], vertex_array[:, 1], 0.35)

    # The axes

    def draw_axes(self) -> None:
        """Draw the limits, the marks and the texts of the axes.

        Inputs: none.
        Outputs: none. The scale is that of the figure (LLFR-00831).
        """
        axes_node = self.figure.axes
        self.axes.set_facecolor(self.color_of(axes_node, "Color", "white"))
        for letter_str, axis in (("x", self.figure.x_axis),
                                 ("y", self.figure.y_axis)):
            if axis.is_log_b:
                getattr(self.axes, f"set_{letter_str}scale")("log")
            elif axis.tick_list:
                getattr(self.axes, f"set_{letter_str}ticks")(
                    axis.tick_list, axis.tick_text_list or [
                        f"{tick_f:.10g}" for tick_f in axis.tick_list])
            limit_list = list(axis.limit_tuple)
            if axis.is_reversed_b:
                limit_list.reverse()
            getattr(self.axes, f"set_{letter_str}lim")(*limit_list)
            if axis.has_grid_b:
                self.axes.grid(True, axis=letter_str, color=GRID_COLOR_STR,
                               linewidth=0.6, zorder=0)
            if axis.label is not None:
                getattr(self.axes, f"set_{letter_str}label")(
                    shown_text(axis.label),
                    fontsize=axis.label.number("FontSize", 11.0))
        self.axes.set_axisbelow(True)
        if not axes_node.is_on("Box", False):
            self.axes.spines[["top", "right"]].set_visible(False)
            self.axes.tick_params(top=False, right=False)
        if self.figure.title is not None:
            self.axes.set_title(
                shown_text(self.figure.title),
                fontsize=self.figure.title.number("FontSize", 11.0),
                fontweight=self.figure.title.text("FontWeight", "bold"))
        ratio_array = axes_node.array("DataAspectRatio").ravel()
        if (axes_node.text("DataAspectRatioMode") == "manual"
                and ratio_array.size == 3 and ratio_array.min() > 0):
            self.axes.set_aspect(ratio_array[0] / ratio_array[1],
                                 adjustable="box")
        if not axes_node.is_on("Visible", True):
            self.axes.set_axis_off()

    def draw_legend(self, legend: FigureNode) -> None:
        """Draw the legend with the names of the objects (LLFR-00831).

        Inputs:
            legend: the FigureNode of the legend.
        Outputs: none.
        """
        text_list = texts_of(legend.value("SerializableString")
                             if legend.value("String") is None
                             else legend.value("String"))
        # The legend may leave some of the names out.
        named_list = [(name_str, drawn) for name_str, drawn
                      in self.named_list
                      if not text_list or name_str in text_list]
        if not named_list or not legend.is_on("Visible", True):
            return
        place_str = legend.text("Location", "northeast").lower()
        outside_dict = {}
        if place_str.endswith("outside"):
            outside_dict = {"bbox_to_anchor": (1.01, 1)}
        self.axes.legend(
            [legend_mark(drawn) for _, drawn in named_list],
            [plain_math(name_str) for name_str, _ in named_list],
            loc=("upper left" if outside_dict
                 else LEGEND_PLACE_DICT.get(place_str, "best")),
            fontsize=9, fancybox=False, framealpha=1.0,
            edgecolor=TEXT_COLOR_STR, **outside_dict).set_zorder(900)


def legend_mark(drawn):
    """Return what the legend shows for an object (LLFR-00831).

    Inputs:
        drawn: what was drawn.
    Outputs: the same or, for a contour, its first line or area.
    """
    from matplotlib.contour import ContourSet
    from matplotlib.lines import Line2D

    if not isinstance(drawn, ContourSet):
        return drawn
    mark_list = drawn.legend_elements()[0]
    return mark_list[0] if mark_list else Line2D([], [])


def shown_text(node: FigureNode, name_str: str = "String") -> str:
    """Write a text of MATLAB for matplotlib (LLFR-00831).

    Inputs:
        node: the object with the text.
        name_str: the property with the text.
    Outputs: the text, with its Greek letters and its indices.
    """
    text_str = node.text(name_str)
    if node.text("Interpreter", "tex") != "tex":
        return text_str.replace("$", r"\$")
    return plain_math(text_str)


def plain_math(text_str: str) -> str:
    """Turn the marks of MATLAB into those of matplotlib (LLFR-00831).

    Inputs:
        text_str: a text such as "V_{MO} and \\alpha".
    Outputs: the same text for matplotlib, or the text as it was when
        matplotlib can't show it.
    """
    from matplotlib.mathtext import MathTextParser

    clean_str = re.sub(STYLE_PATTERN_STR, "", text_str).replace("$", r"\$")

    def math_part(match) -> str:
        """Write one mark (LLFR-00831).

        Inputs:
            match: the mark that was found.
        Outputs: its text for matplotlib.
        """
        mark_str = match.group(0)
        if re.fullmatch(r"\\[^A-Za-z]", mark_str):
            return mark_str if mark_str == r"\$" else mark_str[1:]
        if mark_str[0] in "_^":
            inside_str = mark_str[1:].strip("{}")
            return ("${}" + mark_str[0] + r"{\mathregular{" + inside_str
                    + "}}$")
        return f"${mark_str}$"

    shown_str = re.sub(MARK_PATTERN_STR, math_part, clean_str)
    # The braces that only hold words together aren't shown.
    if "$" not in shown_str:
        return shown_str.replace("{", "").replace("}", "")
    try:
        for line_str in shown_str.split("\n"):
            MathTextParser("path").parse(line_str)
    except ValueError:
        return text_str.replace("$", r"\$")
    return shown_str
