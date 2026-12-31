"""Tests of what the criteria draw in the plots (HLFR-00231 to HLFR-00237)."""

import dataclasses
import io
import math
import unittest
from unittest import mock

import docx
import numpy as np
from docx.shared import Mm, Pt
from matplotlib.colors import to_hex
from matplotlib.figure import Figure
from matplotlib.patches import Wedge
from PIL import Image
from reportlab.pdfbase import pdfmetrics

from tests.model.test_analyses import system_of
from tests.support import covers

from model import document_files
from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import AnalysisDefinition
from model.analysis_manager import AnalysisManager, SisoMatrix
from model.analysis_plots import (
    CURVE_COLOR_STR, REGION_COLOR_DICT, VALUE_COLOR_DICT, plot_bytes,
    wrapped_curve)
from model.criteria import (
    ACCEPTABLE_STR, SATISFACTORY_STR, UNACCEPTABLE_STR, Criterion)
from model.documents import DocumentContent, DocumentPlot, DocumentSection
from model.linear_system import LinearSystem
from model.session import ExecutionOptions

GAIN_STR = "gain margin (dB)"
PHASE_STR = "phase margin (deg)"
RESULT_LIST = [SATISFACTORY_STR, ACCEPTABLE_STR, UNACCEPTABLE_STR]


def criteria_of(**limit_dict) -> dict:
    """Create criteria.

    Inputs:
        limit_dict: the satisfactory and the unacceptable value, by the
            first word of the KPI.
    Outputs: the Criterion of each KPI, by its name.
    """
    name_dict = {"gain": GAIN_STR, "phase": PHASE_STR,
                 "damping": "lowest damping", "overshoot": "overshoot (%)",
                 "undershoot": "undershoot (%)", "rise": "rise time (s)"}
    return {name_dict[word_str]: Criterion("a", name_dict[word_str], *limits)
            for word_str, limits in limit_dict.items()}


def region_patches(axes) -> list:
    """List the painted regions of a plot.

    Inputs:
        axes: the matplotlib Axes.
    Outputs: its patches, without those of the criteria above it.
    """
    title_set = {to_hex(color_str)
                 for color_str in VALUE_COLOR_DICT.values()}
    return [patch for patch in axes.patches
            if to_hex(patch.get_facecolor()) not in title_set]


def region_at(axes, point_tuple: tuple) -> str:
    """Find the result whose color is behind a point.

    Inputs:
        axes: the matplotlib Axes.
        point_tuple: the point.
    Outputs: a name of RESULT_LIST, or "" for white.
    """
    color_dict = {to_hex(color_str): result_str
                  for result_str, color_str in REGION_COLOR_DICT.items()}
    pixel_tuple = axes.transData.transform(point_tuple)
    found_list = [
        color_dict[to_hex(patch.get_facecolor())]
        for patch in region_patches(axes)
        if patch.get_path().contains_point(
            pixel_tuple, patch.get_transform())]
    assert len(found_list) < 2, found_list
    return "".join(found_list)


class RegionsTest(unittest.TestCase):
    """Look at the regions and at the diamonds."""

    def axes_of(self, name_str: str, criterion_dict: dict,
                system_tuple: tuple = ([1.0], [1.0, 2.0, 4.0]),
                range_tuple: tuple = (0.0, math.inf)):
        """Make a plot of one linear model.

        Inputs:
            name_str: the name of the analysis.
            criterion_dict: see Analysis.plot.
            system_tuple: a numerator and a denominator.
            range_tuple: the frequencies of a custom analysis.
        Outputs: the matplotlib Axes.
        """
        analysis = ANALYSIS_CLASS_DICT[name_str](*range_tuple)
        figure = Figure()
        system = LinearSystem(*map(np.array, system_of(*system_tuple)))
        analysis.plot(figure, [analysis.get_response(system)],
                      criterion_dict=criterion_dict)
        return figure.axes[0]

    @covers("HLFR-00233", "HLFR-00237", "LLFR-00377", "LLFR-00737")
    def test_the_diamonds(self) -> None:
        """Two with the criteria of both margins, and one without them.

        Inputs: none.
        Outputs: none.
        """
        def diamonds(axes) -> dict:
            """Find the diamonds of a plot.

            Inputs:
                axes: its matplotlib Axes.
            Outputs: the width and the height of each one, by its color.
            """
            return {to_hex(line.get_color()):
                    (line.get_xdata()[2] + 180.0, line.get_ydata()[1])
                    for line in axes.lines if len(line.get_xdata()) == 5
                    and line.get_xdata()[1] == -180.0}

        axes = self.axes_of("Nichols", criteria_of(gain=(7, 3),
                                                   phase=(50, 20)))
        self.assertEqual(diamonds(axes), {"#f28c00": (50, 7),
                                          "#d62728": (20, 3)})
        # The red one is over the orange one, and white is outside.
        self.assertEqual([to_hex(patch.get_facecolor())
                          for patch in region_patches(axes)],
                         ["#ffe9c7", "#fbe0de"])
        for criterion_dict in ({}, criteria_of(gain=(7, 3)),
                               criteria_of(phase=(50, 20))):
            axes = self.axes_of("Nichols", criterion_dict)
            self.assertEqual(diamonds(axes), {"#c00000": (45, 6)})
            self.assertEqual(len(region_patches(axes)), 0)

    @covers("HLFR-00234", "LLFR-00738")
    def test_the_wrapped_phase(self) -> None:
        """A curve goes on at the other side, and there is one point.

        Inputs: none.
        Outputs: none.
        """
        phase_array, gain_array = wrapped_curve(
            np.array([10.0, -10.0, -350.0, -370.0]),
            np.array([4.0, 2.0, 0.0, -4.0]))
        np.testing.assert_allclose(phase_array, [
            -350, -360, np.nan, 0, -10, -350, -360, np.nan, 0, -10])
        np.testing.assert_allclose(gain_array, [
            4, 3, np.nan, 3, 2, 0, -2, np.nan, -2, -4])
        same_array = np.array([0.0, -90.0, -359.0])
        for given_array, wrapped_array in zip(
                (same_array, same_array), wrapped_curve(
                    same_array, same_array)):
            np.testing.assert_array_equal(given_array, wrapped_array)
        # Its phase goes far below -360 deg.
        axes = self.axes_of("Nichols", {}, ([1e4], [1.0, 5.0, 9.0, 9.0, 9.0,
                                                    9.0, 1.0]))
        self.assertEqual(axes.get_xlim(), (-360.0, 0.0))
        self.assertEqual(len([line for line in axes.lines
                              if line.get_marker() == "+"]), 1)

    @covers("HLFR-00235", "LLFR-00739", "LLFR-00740", "LLFR-00742")
    def test_the_maps(self) -> None:
        """The damping is painted only in the range of the analysis.

        Inputs: none.
        Outputs: none.
        """
        def point(damping_f: float, size_rads: float) -> tuple:
            """Find where a pole is.

            Inputs:
                damping_f: its damping.
                size_rads: its frequency.
            Outputs: its real and its imaginary part.
            """
            return (-damping_f * size_rads,
                    size_rads * math.sqrt(1.0 - damping_f ** 2))

        for name_str in ("Poles map", "Pole-zero map"):
            axes = self.axes_of(name_str, criteria_of(damping=(0.5, 0.25)),
                                range_tuple=(1.0, 8.0))
            for damping_f, size_rads, result_str in (
                    (1.0, 4.0, SATISFACTORY_STR),
                    (0.55, 7.9, SATISFACTORY_STR),
                    (0.45, 1.1, ACCEPTABLE_STR), (0.3, 4.0, ACCEPTABLE_STR),
                    (0.2, 4.0, UNACCEPTABLE_STR),
                    (-0.1, 4.0, UNACCEPTABLE_STR),
                    (0.9, 0.9, ""), (0.2, 0.9, ""), (0.4, 8.1, "")):
                real_f, imaginary_f = point(damping_f, size_rads)
                with self.subTest(analysis=name_str, damping=damping_f):
                    for sign_i in (-1, 1):
                        self.assertEqual(region_at(axes, (
                            real_f, sign_i * imaginary_f)), result_str)
            circle_list = [line for line in axes.lines
                           if to_hex(line.get_color()) == "#9a9a9a"]
            self.assertEqual([max(line.get_xdata()) for line in circle_list],
                             [1.0, 8.0])
        # Without a range, up to the corners.
        axes = self.axes_of("Poles map", criteria_of(damping=(0.5, 0.25)))
        self.assertEqual(region_at(axes, (
            0.99 * axes.get_xlim()[1], 0.99 * axes.get_ylim()[1])),
            UNACCEPTABLE_STR)
        self.assertEqual(region_at(axes, (
            0.99 * axes.get_xlim()[0], 0.0)), SATISFACTORY_STR)
        self.assertEqual(len(self.axes_of("Poles map", {}).patches), 0)
        # A negative limit, and a damping that no pole can reach.
        axes = self.axes_of("Poles map", criteria_of(damping=(2.0, -0.5)),
                            range_tuple=(0.0, 8.0))
        self.assertEqual(region_at(axes, (-1.0, 0.0)), ACCEPTABLE_STR)
        self.assertEqual(region_at(axes, (0.1, 1.0)), ACCEPTABLE_STR)
        self.assertEqual(region_at(axes, (0.9, 0.0)), UNACCEPTABLE_STR)
        self.assertTrue(all(isinstance(patch, Wedge)
                            for patch in region_patches(axes)))

    @covers("HLFR-00236", "LLFR-00741", "LLFR-00742", "LLFR-00743")
    def test_the_step_input(self) -> None:
        """Each side of the input has its own criteria.

        Inputs: none.
        Outputs: none.
        """
        both_dict = criteria_of(overshoot=(10, 20), undershoot=(5, 15))
        above_list = [(1.05, SATISFACTORY_STR), (1.15, ACCEPTABLE_STR),
                      (1.21, UNACCEPTABLE_STR)]
        below_list = [(0.97, SATISFACTORY_STR), (0.9, ACCEPTABLE_STR),
                      (0.8, UNACCEPTABLE_STR), (0.1, UNACCEPTABLE_STR)]
        # The final value of the system is 1.
        system_tuple = ([4.0], [1.0, 4.0, 4.0])
        for key_tuple, shown_list, white_list in (
                (("overshoot (%)", "undershoot (%)"),
                 above_list + below_list, []),
                (("overshoot (%)",), above_list, below_list),
                (("undershoot (%)",), below_list, [])):
            axes = self.axes_of("Step input", {
                key_str: both_dict[key_str] for key_str in key_tuple},
                system_tuple)
            for level_f, result_str in shown_list + [
                    (level_f, "") for level_f, _ in white_list]:
                with self.subTest(criteria=key_tuple, level=level_f):
                    self.assertEqual(region_at(
                        axes, (0.5, level_f)), result_str)
        for criterion_dict in ({}, criteria_of(rise=(1, 2))):
            axes = self.axes_of("Step input", criterion_dict, system_tuple)
            self.assertEqual(len(region_patches(axes)), 0)
        # A far limit doesn't make the curves small.
        axes = self.axes_of("Step input", criteria_of(
            overshoot=(10, 1000)), system_tuple)
        self.assertEqual(axes.get_ylim()[1], 1.5)
        self.assertEqual(region_at(axes, (0.5, 1.45)), ACCEPTABLE_STR)
        # A ramp has no criteria.
        self.assertEqual(len(self.axes_of("Ramp input", {}).patches), 0)

    @covers("HLFR-00232", "LLFR-00622")
    def test_the_blue_curves(self) -> None:
        """All the curves without criteria have the same color.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(CURVE_COLOR_STR, "#1171BE")
        system_list = [LinearSystem(*map(np.array, system_of(
            [size_f], [1.0, 2.0, 4.0]))) for size_f in (1.0, 2.0, 3.0)]
        analysis = ANALYSIS_CLASS_DICT["Bode"]()
        figure = Figure()
        analysis.plot(figure, list(map(analysis.get_response, system_list)))
        for axes in figure.axes:
            self.assertEqual([line.get_color() for line in axes.lines],
                             [CURVE_COLOR_STR] * 3)


class PlotSizeTest(unittest.TestCase):
    """The plots in the pages of the documents."""

    def content_of(self, *content_tuple) -> DocumentContent:
        """Create the content of a document.

        Inputs:
            content_tuple: the content of each PNG file.
        Outputs: the content.
        """
        return DocumentContent("title", (("a", "b"),), (DocumentSection(
            "case", (("a", "b"),), tuple(
                DocumentPlot(f"plot {place_i}", content_bytes)
                for place_i, content_bytes in enumerate(content_tuple))),))

    @covers("HLFR-00231", "LLFR-00744", "LLFR-00745", "LLFR-00752")
    def test_the_width_of_the_plots(self) -> None:
        """They have 90% of the page, and an earlier file its own shape.

        Inputs: none.
        Outputs: none.
        """
        new_bytes = plot_bytes(lambda figure: figure.subplots())
        with Image.open(io.BytesIO(new_bytes)) as image:
            self.assertAlmostEqual(image.width / image.height, 1.54, 3)
        buffer = io.BytesIO()
        Image.new("RGB", (1200, 900)).save(buffer, format="png")
        content = self.content_of(new_bytes, buffer.getvalue())
        document = docx.Document(io.BytesIO(
            document_files.word_bytes(content)))
        new_shape, old_shape = document.inline_shapes
        page_width_i = document.sections[0].page_width
        self.assertAlmostEqual(new_shape.width / page_width_i, 0.9, 3)
        self.assertAlmostEqual(new_shape.width / new_shape.height, 1.54, 3)
        self.assertAlmostEqual(old_shape.width / old_shape.height, 4 / 3, 3)
        self.assertAlmostEqual(old_shape.height / new_shape.height, 1.0, 3)
        # The two titles have 14 and 13 points, and 12 points of spaces.
        self.assertLess(new_shape.height, Mm(210 - 2 * 8) - Pt(50))
        # In the PDF, reportlab refuses a plot that doesn't fit in a page.
        size_list = []
        bottom_list = []
        real_image = document_files.Image

        def keep_image(source, width_f: float, height_f: float):
            """Keep the size of a plot.

            Inputs:
                source, width_f, height_f: those of reportlab.
            Outputs: the image of reportlab.
            """
            image = real_image(source, width_f, height_f)
            size_list.append((width_f, height_f))
            draw = image.drawOn

            def keep_place(canvas, left_f, bottom_f, **rest_dict) -> None:
                """Keep where the bottom of a plot is.

                Inputs:
                    canvas, left_f, bottom_f, rest_dict: those of reportlab.
                Outputs: none.
                """
                bottom_list.append(bottom_f)
                draw(canvas, left_f, bottom_f, **rest_dict)

            image.drawOn = keep_place
            return image

        with mock.patch.object(document_files, "Image", keep_image):
            pdf_bytes = document_files.pdf_bytes(content)
        self.assertEqual(pdf_bytes.count(b"/Type /Page\n"), 4)
        page_width_f = Mm(document_files.PAGE_TUPLE[0]).pt
        self.assertAlmostEqual(size_list[0][0] / page_width_f, 0.9)
        # The footer has letters of 7 points.
        self.assertEqual(len(bottom_list), 2)
        self.assertGreaterEqual(min(bottom_list),
                                document_files.FOOTER_PT_F + 7 + 8)
        self.assertGreaterEqual(document_files.TITLE_SPACE_PT_F, 8)

    @covers("LLFR-00771", "LLFR-00459")
    def test_long_titles_stay_with_their_plot(self) -> None:
        """Their letters are smaller, so that they take one line.

        Inputs: none.
        Outputs: none.
        """
        plain_bytes = plot_bytes(lambda figure: figure.subplots())
        for count_i in (10, 110, 240):
            title_str = "W" * count_i
            content = self.content_of(plain_bytes, plain_bytes)
            section = content.section_tuple[0]
            plot_tuple = tuple(
                dataclasses.replace(plot, title_str=title_str)
                for plot in section.plot_tuple)
            content = dataclasses.replace(content, section_tuple=(
                dataclasses.replace(section, title_str=title_str,
                                    plot_tuple=plot_tuple),))
            with self.subTest(count=count_i):
                self.assertEqual(document_files.pdf_bytes(content).count(
                    b"/Type /Page\n"), 4)
                document = docx.Document(io.BytesIO(
                    document_files.word_bytes(content)))
                heading_list = [
                    paragraph for paragraph in document.paragraphs
                    if paragraph.style.name.startswith("Heading")][1:]
                self.assertEqual([heading.text for heading in heading_list],
                                 [title_str] * 3
                                 + [title_str + ", linear models"])
                for heading in heading_list:
                    size = heading.runs[0].font.size
                    if count_i == 10:
                        self.assertIsNone(size)
                        continue
                    # The line of the page of Word has 762 points.
                    self.assertLessEqual(pdfmetrics.stringWidth(
                        heading.text, document_files.document_fonts(
                            title_str).title_bold_str, size.pt), 762.5)


class ManagerPlotsTest(unittest.TestCase):
    """The criteria that the execution gives to the plots."""

    @covers("LLFR-00641", "LLFR-00742")
    def test_the_skipped_criteria(self) -> None:
        """The plots only get the criteria in use.

        Inputs: none.
        Outputs: none.
        """
        cell_array = np.empty((1, 4), dtype=object)
        cell_array[0, :] = system_of([4.0], [1.0, 4.0, 4.0])
        criterion_list = [
            dataclasses.replace(criterion, analysis_name_str="Step input",
                                is_skipped_b=is_skipped_b)
            for criterion, is_skipped_b in zip(criteria_of(
                overshoot=(10, 20), undershoot=(5, 15)).values(),
                (False, True))]
        manager = AnalysisManager(
            SisoMatrix(("a",), {"cmd": "command"}, {(0, "cmd"): cell_array}),
            {"cmd": [AnalysisDefinition("Step input", "Step input")]},
            tuple(criterion_list))
        with mock.patch.object(ANALYSIS_CLASS_DICT["Step input"], "plot",
                               autospec=True) as plot:
            # The line of the criteria needs the axes of a plot.
            plot.side_effect = lambda _, figure, **__: figure.subplots()
            manager.run_system("cmd", ExecutionOptions(saves_plots_b=True))
        self.assertEqual(plot.call_args.kwargs["criterion_dict"],
                         {"overshoot (%)": criterion_list[0]})


if __name__ == "__main__":
    unittest.main()
