"""Tests of the envelope images and their figures (HLFR-00257 to 262)."""

import io
import os
import tempfile
import unittest
from unittest import mock

import numpy as np
import scipy.io
from PIL import Image

from tests.mat_samples import write_cells
from tests.support import REPOSITORY_ROOT_STR, covers

from model import envelope_image
from model.envelope_filter import EnvelopeFilter, PASS_LIMITS_TUPLE
from model.envelope_filter_file import (
    read_envelope_filter, write_envelope_filter)
from model.envelope_image import (
    EnvelopeImage, models_of, preview_image, read_image)
from model.figure_drawing import draw_figure, plain_math
from model.figure_file import read_figure
from model.files import FileProblem
from model.mat_cells import read_mat_file
from model.model_index import ModelIndex

FIGURES_FOLDER_STR = os.path.join(REPOSITORY_ROOT_STR, "tests", "figures")
PNG_START_BYTES = b"\x89PNG"


def figure_path(name_str: str) -> str:
    """Return the path of a sample figure, saved by MATLAB R2026b.

    Inputs:
        name_str: its name without `.fig`.
    Outputs: the path.
    """
    return os.path.join(FIGURES_FOLDER_STR, f"{name_str}.fig")


def sample_bytes(name_str: str) -> bytes:
    """Return the content of a sample figure.

    Inputs:
        name_str: its name without `.fig`.
    Outputs: the content.
    """
    with open(figure_path(name_str), "rb") as figure_file:
        return figure_file.read()


def old_node(type_str: str, property_dict: dict, child_list: list,
             special_list: list) -> dict:
    """Make an object as the earlier versions of MATLAB save it.

    Inputs:
        type_str: its type.
        property_dict: its properties.
        child_list: the objects in it.
        special_list: the places of the title and labels among them.
    Outputs: the structure.
    """
    child_array = np.empty((len(child_list), 1), dtype=[
        (name_str, object) for name_str in (
            "type", "handle", "properties", "children", "special")])
    for row_i, child_dict in enumerate(child_list):
        for name_str, value in child_dict.items():
            child_array[row_i, 0][name_str] = value
    return {"type": type_str, "handle": 1.0, "properties": property_dict,
            "children": child_array, "special": np.array(special_list)}


def old_figure() -> bytes:
    """Make a figure in the format of the earlier versions of MATLAB.

    Inputs: none.
    Outputs: the content of its file, with a line and three texts.
    """
    axes_dict = old_node(
        "axes", {"XLim": [0.0, 2.0], "YLim": [0.0, 20.0]}, [
            old_node("graph2d.lineseries", {
                "XData": [0.0, 1.0, 2.0], "YData": [0.0, 10.0, 20.0],
                "Color": [1.0, 0.0, 0.0]}, [], []),
            old_node("text", {"String": "Title"}, [], []),
            old_node("text", {"String": "Mach"}, [], []),
            old_node("text", {"String": "Altitude"}, [], [])], [2, 3, 4])
    buffer = io.BytesIO()
    scipy.io.savemat(buffer, {"hgS_070000": old_node(
        "figure", {"Position": [0.0, 0.0, 400.0, 200.0]}, [axes_dict], [])})
    return buffer.getvalue()


class FigureFileTest(unittest.TestCase):
    """Read and draw the figures of MATLAB without MATLAB."""

    @covers("LLFR-00829", "LLFR-00830")
    def test_the_parts_of_a_figure(self) -> None:
        """The axes, the texts and the objects are those of MATLAB.

        Inputs: none.
        Outputs: none.
        """
        figure = read_figure(sample_bytes("env_eas_alt"))
        self.assertEqual(figure.x_axis.limit_tuple, (50.0, 120.0))
        self.assertEqual(figure.y_axis.limit_tuple, (-500.0, 7000.0))
        self.assertEqual(figure.x_axis.label.text("String"), "EAS (kt)")
        self.assertEqual(figure.y_axis.label.text("String"), "Altitude (ft)")
        self.assertIn("flaps 15", figure.title.text("String"))
        self.assertIsNotNone(figure.legend)
        self.assertIn("line", [node.kind_str for node
                               in figure.axes.child_list])

    @covers("LLFR-00829")
    def test_the_earlier_format(self) -> None:
        """A figure of an earlier version of MATLAB is read too.

        Inputs: none.
        Outputs: none.
        """
        figure = read_figure(old_figure())
        self.assertEqual(figure.x_axis.limit_tuple, (0.0, 2.0))
        self.assertEqual(figure.y_axis.limit_tuple, (0.0, 20.0))
        self.assertEqual([figure.title.text("String"),
                          figure.x_axis.label.text("String"),
                          figure.y_axis.label.text("String")],
                         ["Title", "Mach", "Altitude"])
        self.assertEqual(figure.shape_f, 0.5)
        self.assertEqual([node.kind_str for node in figure.axes.child_list],
                         ["lineseries"])
        self.assertEqual(draw_figure(figure, [])[1], [])

    @covers("LLFR-00830")
    def test_the_scale_of_the_axes(self) -> None:
        """Logarithmic and reversed axes keep their scale.

        Inputs: none.
        Outputs: none.
        """
        figure = read_figure(sample_bytes("log"))
        self.assertTrue(figure.x_axis.is_log_b)
        self.assertFalse(figure.y_axis.is_log_b)
        self.assertTrue(figure.y_axis.is_reversed_b)

    @covers("LLFR-00830", "LLFR-00840")
    def test_the_figures_that_are_refused(self) -> None:
        """The reason says what is wrong with the figure.

        Inputs: none.
        Outputs: none.
        """
        for name_str, reason_str in (("two", "2 plots"),
                                     ("surf", "three dimensions"),
                                     ("yy", "two y-axes"),
                                     ("date", "dates or names")):
            with self.subTest(name_str), self.assertRaisesRegex(
                    FileProblem, reason_str):
                read_image(figure_path(name_str))
        content_bytes = sample_bytes("env_eas_alt")
        for damaged_bytes in (b"", b"#FIG 3.2", content_bytes[:4000]):
            with self.subTest(len(damaged_bytes)), self.assertRaisesRegex(
                    FileProblem, "damaged"):
                read_figure(damaged_bytes)

    @covers("LLFR-00831", "LLFR-00832")
    def test_the_drawing(self) -> None:
        """What can't be drawn is named, and the rest is drawn.

        Inputs: none.
        Outputs: none.
        """
        for name_str, missing_list in (
                ("env_eas_alt", []), ("contour", []), ("log", []),
                ("kinds", ["bar", "errorbar", "functionline"])):
            with self.subTest(name_str):
                content_bytes, found_list = draw_figure(
                    read_figure(sample_bytes(name_str)), [])
                self.assertTrue(content_bytes.startswith(PNG_START_BYTES))
                self.assertEqual(found_list, missing_list)

    @covers("LLFR-00831")
    def test_the_marks_of_the_texts(self) -> None:
        """The Greek letters and indices are those of MATLAB.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(plain_math("V_{MO} (kt)"),
                         r"V${}_{\mathregular{MO}}$ (kt)")
        self.assertEqual(plain_math(r"\bf\alpha 5"), r"$\alpha$ 5")
        self.assertEqual(plain_math("5 $"), r"5 \$")
        # A name that matplotlib doesn't know is shown as it was written.
        self.assertEqual(plain_math(r"\nothing"), r"\nothing")


def figure_with(node_dict: dict, legend_str: str = "") -> bytes:
    """Make a figure of the earlier format with one object.

    Inputs:
        node_dict: the object.
        legend_str: the name in its legend, or "" for no legend.
    Outputs: the content of its file.
    """
    axes_dict = old_node("axes", {
        "XLim": [[0.0, 10.0]], "YLim": [[0.0, 10.0]]}, [node_dict],
        [0, 0, 0, 0])
    child_list = [axes_dict]
    if legend_str:
        child_list.insert(0, old_node(
            "axes", {"Tag": "legend", "String": legend_str}, [],
            [0, 0, 0, 0]))
    buffer = io.BytesIO()
    scipy.io.savemat(buffer, {"hgS_070000": old_node(
        "figure", {"Position": [[0.0, 0.0, 560.0, 420.0]]}, child_list,
        [])})
    return buffer.getvalue()


def contour_node(**property_dict) -> dict:
    """Make a filled contour of the earlier format.

    Inputs:
        property_dict: the properties that change.
    Outputs: the object.
    """
    return old_node("specgraph.contourgroup", {
        "XData": [[1.0, 2.0, 3.0, 4.0]], "YData": [[1.0, 2.0, 3.0]],
        "ZData": np.arange(12.0).reshape(3, 4), "LevelList": [[2.0, 5.0]],
        "Fill": "on", **property_dict}, [], [])


class OddFigureTest(unittest.TestCase):
    """Draw the objects that matplotlib treats in another way."""

    @covers("LLFR-00831")
    def test_a_scatter_plot_in_the_legend(self) -> None:
        """The legend takes the points, with one or several colors.

        Inputs: none.
        Outputs: none.
        """
        for color_dict in ({}, {"CData": [[1.0], [2.0]]}):
            with self.subTest(color_dict):
                figure = read_figure(figure_with(old_node(
                    "specgraph.scattergroup", {
                        "XData": [[1.0, 2.0]], "YData": [[1.0, 2.0]],
                        "DisplayName": "pts", **color_dict}, [], []), "pts"))
                self.assertIsNotNone(figure.legend)
                self.assertEqual(draw_figure(figure, [])[1], [])

    @covers("LLFR-00831")
    def test_a_filled_contour_without_lines(self) -> None:
        """Its areas are drawn, also with numbers and a legend.

        Inputs: none.
        Outputs: none.
        """
        for property_dict in (
                {"LineStyle": "none"}, {"LineColor": "none"},
                {"LineStyle": "none", "ShowText": "on"},
                {"LineStyle": "none", "DisplayName": "level"},
                {"LevelList": [[50.0]], "DisplayName": "level"}):
            with self.subTest(property_dict):
                figure = read_figure(figure_with(
                    contour_node(**property_dict), "level"))
                self.assertEqual(draw_figure(figure, [])[1], [])

    @covers("LLFR-00832")
    def test_an_object_with_values_that_do_not_fit(self) -> None:
        """It is named as not drawn, and the rest is drawn.

        Inputs: none.
        Outputs: none.
        """
        figure = read_figure(figure_with(contour_node(XData=[[1.0, 2.0]])))
        self.assertEqual(draw_figure(figure, [])[1], ["contourgroup"])

    @covers("LLFR-00840")
    def test_a_figure_that_can_not_be_drawn(self) -> None:
        """An error of matplotlib becomes the reason of a message.

        Inputs: none.
        Outputs: none.
        """
        with mock.patch("model.figure_drawing.FigureDrawing.draw_axes",
                        side_effect=ValueError("odd")), \
                self.assertRaisesRegex(FileProblem, "can't draw.*odd"):
            read_image(figure_path("env_eas_alt"))


class EnvelopeImageTest(unittest.TestCase):
    """Preview images and keep them in the filter file."""

    def setUp(self) -> None:
        """Make a filter with an image, and an index.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(folder.name, "EnvFilter_a.mat")
        self.envelope_filter = EnvelopeFilter()
        self.envelope_filter.set_configuration_variables(["flap"])
        self.envelope_filter.breakpoint_dict["flap"] = [0.0, 10.0]
        self.envelope_filter.envelope_list = ["Alt"]
        self.envelope_filter.form_configurations()
        for configuration_tuple in self.envelope_filter.limit_dict:
            self.envelope_filter.limit_dict[configuration_tuple] = {
                "Alt": PASS_LIMITS_TUPLE}
        self.image = EnvelopeImage(
            "env.fig", sample_bytes("env_eas_alt"), ("eas", "Alt"))
        self.index = ModelIndex(["flap", "eas", "Alt"], {
            "plm_a.mat": [0.0, 80.0, 2000.0],
            "plm_b.mat": [10.0004, 90.0, 5000.0],
            "plm_c.mat": [10.0, 200.0, 5000.0],
            "plm_d.mat": [10.0, 120.0, 7000.0]})

    def saved_filter(self) -> EnvelopeFilter:
        """Save the filter and open it again.

        Inputs: none.
        Outputs: the opened filter.
        """
        write_envelope_filter(self.path_str, self.envelope_filter)
        return read_envelope_filter(self.path_str)[0]

    @covers("LLFR-00833", "LLFR-00834")
    def test_the_images_in_the_file(self) -> None:
        """The file has the figure unchanged, and only once.

        Inputs: none.
        Outputs: none.
        """
        self.envelope_filter.set_image((0.0,), 0, self.image)
        self.envelope_filter.set_image((10.0,), 1, EnvelopeImage(
            "env.fig", self.image.content_bytes))
        opened_filter = self.saved_filter()
        self.assertEqual(opened_filter, self.envelope_filter)
        self.assertEqual(opened_filter.images_of((0.0,))[0].content_bytes,
                         sample_bytes("env_eas_alt"))
        content_dict = read_mat_file(self.path_str)
        self.assertEqual(len(content_dict["envelope_images"]), 3)
        self.assertEqual(len(content_dict["envelope_figures"]), 2)

    @covers("LLFR-00833")
    def test_the_preview_changes_nothing(self) -> None:
        """The points of the preview don't enter the filter.

        Inputs: none.
        Outputs: none.
        """
        self.envelope_filter.set_image((10.0,), 0, self.image)
        preview_image(self.image, self.index,
                      list(self.index.value_dict.values()))
        self.assertEqual(
            self.saved_filter().images_of((10.0,))[0].content_bytes,
            sample_bytes("env_eas_alt"))

    @covers("LLFR-00835")
    def test_a_file_without_images(self) -> None:
        """A filter without images has no matrix for them.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(self.saved_filter().image_dict, {})
        self.assertNotIn("envelope_images", read_mat_file(self.path_str))

    @covers("LLFR-00848")
    def test_a_file_with_a_third_image(self) -> None:
        """The file opens with its first two images.

        Inputs: none.
        Outputs: none.
        """
        for place_i in range(2):
            self.envelope_filter.set_image((0.0,), place_i, self.image)
        self.envelope_filter.image_dict[(0.0,)] += (self.image,)
        write_envelope_filter(self.path_str, self.envelope_filter)
        self.assertEqual(
            len(read_mat_file(self.path_str)["envelope_images"]), 4)
        self.assertEqual(
            read_envelope_filter(self.path_str)[0].images_of((0.0,)),
            (self.image, self.image))

    @covers("LLFR-00116", "LLFR-00834")
    def test_damaged_images(self) -> None:
        """A row that names a missing figure refuses the file.

        Inputs: none.
        Outputs: none.
        """
        self.envelope_filter.set_image((0.0,), 0, self.image)
        with mock.patch("model.envelope_filter_file.image_matrices",
                        return_value={
                            "envelope_images": [
                                ["configuration", "image", "name",
                                 "x variable", "y variable", "figure"],
                                ["flap0", 1.0, "a.fig", "", "", 2.0]],
                            "envelope_figures": [
                                ["content"],
                                [np.array([1, 2], np.uint8)]]}):
            write_envelope_filter(self.path_str, self.envelope_filter)
        with self.assertRaisesRegex(FileProblem, "images are damaged"):
            read_envelope_filter(self.path_str)

    @covers("LLFR-00827")
    def test_the_images_of_a_removed_configuration(self) -> None:
        """Only the removed configuration loses its images.

        Inputs: none.
        Outputs: none.
        """
        self.envelope_filter.set_image((0.0,), 0, self.image)
        self.envelope_filter.set_image((10.0,), 1, self.image)
        self.envelope_filter.breakpoint_dict["flap"] = [10.0]
        self.envelope_filter.form_configurations()
        self.assertEqual(self.envelope_filter.image_dict,
                         {(10.0,): (None, self.image)})
        self.envelope_filter.set_configuration_variables(["flap", "slat"])
        self.assertEqual(self.envelope_filter.image_dict, {})

    @covers("LLFR-00854")
    def test_the_look_of_the_points(self) -> None:
        """They are green circles with a black border.

        Inputs: none.
        Outputs: none.
        """
        figure = read_figure(self.image.content_bytes)
        pixel_list = []
        for point_list in ([], [(100.0, 3000.0)]):
            with Image.open(io.BytesIO(
                    draw_figure(figure, point_list)[0])) as picture:
                pixel_list.append(np.asarray(picture.convert("RGB"), int))
        changed_array = np.argwhere(
            (pixel_list[0] != pixel_list[1]).any(axis=2))
        top_i, left_i = changed_array.min(axis=0)
        bottom_i, right_i = changed_array.max(axis=0)
        self.assertLess(abs((bottom_i - top_i) - (right_i - left_i)), 3)
        middle_i = (left_i + right_i) // 2
        red_i, green_i, blue_i = pixel_list[1][(top_i + bottom_i) // 2,
                                               middle_i]
        self.assertGreater(green_i, 2 * max(red_i, blue_i))
        # The border is the darkest part of the upper half.
        self.assertLess(pixel_list[1][
            top_i:(top_i + bottom_i) // 2, middle_i].sum(axis=1).min(), 120)

    @covers("LLFR-00837", "LLFR-00838")
    def test_the_points_of_the_preview(self) -> None:
        """Only the models of the configuration, inside the axes.

        Inputs: none.
        Outputs: none.
        """
        model_list = models_of(self.index, ["flap"], (10.0,))
        self.assertEqual([value_list[1] for value_list in model_list],
                         [90.0, 200.0, 120.0])
        with mock.patch.object(envelope_image, "draw_figure",
                               return_value=(b"png", ["bar"])) as draw:
            preview = preview_image(self.image, self.index, model_list)
        # The model on the corner of the axes has a point.
        self.assertEqual(draw.call_args.args[1],
                         [(90.0, 5000.0), (120.0, 7000.0)])
        self.assertEqual(preview.text_str, (
            "x: eas, y: Alt\n2 of 3 linear models shown, 1 outside the axes"
            "\nNot drawn: bar"))
        # LLFR-00846: the axes of the figure name the variables already.
        self.assertEqual(preview.text_str.partition("\n")[2],
                         preview.note_str)

    @covers("LLFR-00828", "LLFR-00840")
    def test_a_file_of_another_type(self) -> None:
        """A file that isn't a figure is refused.

        Inputs: none.
        Outputs: none.
        """
        path_str = write_cells(self.path_str, {"a": [["b"]]})
        with self.assertRaisesRegex(FileProblem, ".fig"):
            read_image(path_str)
