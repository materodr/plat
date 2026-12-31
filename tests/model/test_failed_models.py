"""Tests of the linear models that did not pass (HLFR-00251 to 00255)."""

import dataclasses
import io
import math
import os
import tempfile
import unittest
from unittest import mock

import docx
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from tests.model.test_analyses import LOOP_TUPLE
from tests.result_samples import (
    DATE_STR, MODEL_LIST, passing_models, write_results)
from tests.support import covers

from model import document_files
from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import AnalysisDefinition, AnalysisElement
from model.analysis_manager import AnalysisManager, SisoMatrix, run_analyses
from model.analysis_plots import (
    FIGURE_SIZE_TUPLE, VALUE_COLOR_DICT, draw_with_header)
from model.criteria import (
    ACCEPTABLE_STR, DIAMOND_KPI_STR, RESULT_TUPLE, SATISFACTORY_STR,
    UNACCEPTABLE_STR, Criterion)
from model.custom_analysis import (
    CustomContent, specification_text, write_custom_file)
from model.documentation import DocumentationRun
from model.execution import Case
from model.failed_models import missed_criterion, value_text
from model.linear_system import LinearSystem
from model.mat_cells import cell_rows, read_mat_file
from model.result_cases import find_kpi_files, read_case
from model.session import (
    PDF_FORMAT_STR, WORD_FORMAT_STR, DocumentationChoice, ExecutionOptions,
    FilterChoice)

GAIN_STR = "gain margin (dB)"
PHASE_STR = "phase margin (deg)"
GAIN = Criterion("Bode, Nichols", GAIN_STR, 6.0, 3.0,
                 infinite_result_str=SATISFACTORY_STR)
PHASE = Criterion("Bode, Nichols", PHASE_STR, 45.0, 30.0,
                  infinite_result_str=SATISFACTORY_STR)
OVERSHOOT = Criterion("Step input", "overshoot (%)", 10.0, 30.0)
DAMPING = Criterion("Maps", "lowest damping", 0.5, 0.2)


class MissedCriterionTest(unittest.TestCase):
    """The text after the name of a linear model."""

    @covers("HLFR-00252", "LLFR-00806", "LLFR-00807")
    def test_the_reasons(self) -> None:
        """Only an unstable closed loop has a text after the value.

        Inputs: none.
        Outputs: none.
        """
        criterion_dict = {criterion.kpi_str: criterion
                          for criterion in (GAIN, PHASE, OVERSHOOT)}
        for kpi_str, value, result_str, value_str, end_str in (
                (PHASE_STR, 21.0, UNACCEPTABLE_STR, "21", ""),
                (GAIN_STR, -4.1, ACCEPTABLE_STR, "-4.1", ""),
                ("overshoot (%)", 12.345, ACCEPTABLE_STR, "12.35", ""),
                ("overshoot (%)", math.nan, UNACCEPTABLE_STR, "NaN", ""),
                (GAIN_STR, 20.0, UNACCEPTABLE_STR, "20",
                 " (unstable closed loop)"),
                (GAIN_STR, math.inf, UNACCEPTABLE_STR, "Inf",
                 " (unstable closed loop)"),
                (DIAMOND_KPI_STR, "acceptable diamond", ACCEPTABLE_STR,
                 "acceptable diamond", "")):
            with self.subTest(kpi=kpi_str, value=value):
                missed = missed_criterion(kpi_str, value, result_str,
                                          criterion_dict)
                self.assertEqual(
                    (missed.kpi_str, missed.value_str, missed.result_str,
                     missed.end_text()),
                    (kpi_str, value_str, result_str, end_str))

    @covers("LLFR-00808")
    def test_the_digits(self) -> None:
        """A rounded value never seems to have another result.

        Inputs: none.
        Outputs: none.
        """
        for value_f, text_str in ((5.99999, "5.99999"), (5.123456, "5.123"),
                                  (6.00001, "6"), (0.0, "0"),
                                  (12345.6, "12350"), (99999.0, "100000")):
            self.assertEqual(value_text(value_f, GAIN), text_str)


class FailedListTest(unittest.TestCase):
    """The lists in the results and in the documents."""

    def setUp(self) -> None:
        """Run a case with criteria that no linear model meets.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.matrix_str = write_results(self.root_str)
        self.run_case(
            GAIN, dataclasses.replace(PHASE, satisfactory_f=200.0,
                                      unacceptable_f=30.0),
            dataclasses.replace(OVERSHOOT, is_skipped_b=True), DAMPING)

    def run_case(self, *criterion_tuple) -> None:
        """Run the analyses again with criteria.

        Inputs:
            criterion_tuple: the criteria.
        Outputs: none.
        """
        # HLFR-00267: the documents need the same criteria.
        self.criteria_str = os.path.join(
            self.root_str, "CustomAnalysisAndCriteria_a.mat")
        write_custom_file(self.criteria_str,
                          CustomContent((), criterion_tuple))
        case = Case(
            FilterChoice("/models",
                         os.path.join(self.root_str, "Index_i.mat")),
            tuple(AnalysisElement("/x/a.m", *name_tuple) for name_tuple in (
                ("BL", "Bode"), ("BL", "Nichols"), ("cmd", "Step input"))))
        with passing_models():
            for _ in run_analyses(case, (self.matrix_str,),
                                  ExecutionOptions(), DATE_STR, {}, {},
                                  self.criteria_str):
                pass

    def generate(self, format_str: str) -> bytes:
        """Generate the document.

        Inputs:
            format_str: its format.
        Outputs: its content.
        """
        run = DocumentationRun(DocumentationChoice(
            self.root_str, creates_tables_b=False,
            format_tuple=(format_str,),
            criteria_path_str=self.criteria_str),
            "_Jan-02-2027_08h00")
        for _ in run.steps():
            pass
        self.assertEqual(run.left_out_list, [])
        content_bytes, = run.file_dict.values()
        return content_bytes

    @covers("HLFR-00255", "LLFR-00796")
    def test_the_criteria_in_the_results(self) -> None:
        """Only those of the analyses are there, the skipped ones too.

        Inputs: none.
        Outputs: none.
        """
        kpi_str, = find_kpi_files(self.root_str)
        self.assertEqual(
            [row[:2] for row in cell_rows(
                read_mat_file(kpi_str, ["criteria"])["criteria"])],
            [["analysis", "kpi"], ["Bode, Nichols", GAIN_STR],
             ["Bode, Nichols", PHASE_STR], ["Step input", "overshoot (%)"]])
        criterion_tuple = read_case(kpi_str).criterion_tuple
        self.assertEqual(criterion_tuple[0], GAIN)
        self.assertTrue(criterion_tuple[2].is_skipped_b)
        self.run_case(DAMPING)
        self.assertEqual(read_case(kpi_str).criterion_tuple, ())

    @covers("HLFR-00255", "LLFR-00796")
    def test_the_criteria_of_a_custom_analysis(self) -> None:
        """The results have the names that reading them needs.

        Inputs: none.
        Outputs: none.
        """
        definition = AnalysisDefinition("Poles map a", "Poles map", 0.0, 5.0)
        own = dataclasses.replace(DAMPING, analysis_name_str="Poles map a")
        manager = AnalysisManager(
            SisoMatrix(("plm_a.mat",), {}, {}), {"cmd": [definition]},
            (own, DAMPING, dataclasses.replace(
                own, analysis_name_str="Poles map b")))
        self.assertEqual(manager.used_criteria(), [own])

    @covers("HLFR-00251", "HLFR-00252", "LLFR-00800", "LLFR-00801",
            "LLFR-00802", "LLFR-00803", "LLFR-00804", "LLFR-00805",
            "LLFR-00806", "LLFR-00815", "LLFR-00821")
    def test_the_lists_in_word(self) -> None:
        """They come after each plot with criteria, on a new page.

        Inputs: none.
        Outputs: none.
        """
        document = docx.Document(io.BytesIO(self.generate(WORD_FORMAT_STR)))
        paragraph_list = document.paragraphs
        text_list = [paragraph.text for paragraph in paragraph_list]
        kpi_str, = find_kpi_files(self.root_str)
        kpi_dict = {row[0]: row[1] for row in cell_rows(
            read_case(kpi_str).kpi_array[1, 1])}
        self.assertTrue(math.isfinite(kpi_dict[PHASE_STR]))
        for name_str in ("Bode", "Nichols"):
            place_i = text_list.index(
                f"BL, {name_str}, linear models that did not pass")
            self.assertTrue(paragraph_list[place_i]
                            .paragraph_format.page_break_before)
            # The picture is right above.
            self.assertTrue(paragraph_list[place_i - 1]._p.xpath(
                ".//w:drawing"))
            line_list = text_list[place_i + 1:place_i + 6]
            self.assertEqual(line_list[0], "Acceptable (2)")
            for line_i, name_str in enumerate(MODEL_LIST, start=1):
                self.assertRegex(
                    line_list[line_i], r"^" + name_str.split(".")[0]
                    + r" \[phase margin \(deg\) = [\d.]+, diamond crossing ="
                    r" acceptable diamond\]$")
                line = paragraph_list[place_i + 1 + line_i]
                self.assertEqual([run.text for run in line.runs if run.bold],
                                 [name_str.split(".")[0]])
                self.assertEqual(
                    line._p.xpath(".//w:shd/@w:fill"),
                    [document_files.RESULT_COLOR_DICT[ACCEPTABLE_STR]] * 2)
            self.assertEqual(line_list[3:], ["Unacceptable (0)", "none"])
        # The overshoot is skipped.
        self.assertNotIn("cmd, Step input, linear models that did not pass",
                         text_list)

    @covers("HLFR-00251", "HLFR-00253", "LLFR-00800", "LLFR-00810")
    def test_the_pages_of_the_pdf(self) -> None:
        """2 pages of introduction, 3 plots, 2 lists and the names.

        Inputs: none.
        Outputs: none.
        """
        text_list = []
        real_paragraph = document_files.Paragraph

        def keep_text(text_str: str, *rest_tuple):
            """Keep the text of a paragraph.

            Inputs:
                text_str, rest_tuple: those of reportlab.
            Outputs: the paragraph of reportlab.
            """
            text_list.append(text_str)
            return real_paragraph(text_str, *rest_tuple)

        with mock.patch.object(document_files, "Paragraph", keep_text):
            content_bytes = self.generate(PDF_FORMAT_STR)
        self.assertEqual(content_bytes.count(b"/Type /Page\n"), 8)
        self.assertEqual(text_list.count("Acceptable (2)"), 2)
        self.assertEqual(text_list[-4:], [
            "Index_i, linear models", "2 linear models", "plm_a", "plm_b"])
        self.assertTrue(any(
            ">plm_a</font> [phase margin (deg) = <font backColor='#"
            + document_files.RESULT_COLOR_DICT[ACCEPTABLE_STR] in text_str
            and text_str.endswith("acceptable diamond</font>]")
            for text_str in text_list))

    @covers("HLFR-00253", "LLFR-00804", "LLFR-00809", "LLFR-00810",
            "LLFR-00459")
    def test_the_sections_of_linear_models(self) -> None:
        """They are the last ones, also in results without criteria.

        Inputs: none.
        Outputs: none.
        """
        self.run_case(DAMPING)
        document = docx.Document(io.BytesIO(self.generate(WORD_FORMAT_STR)))
        self.assertEqual(
            [paragraph.text for paragraph in document.paragraphs[-4:]],
            ["Index_i, linear models", "2 linear models", "plm_a", "plm_b"])
        heading = document.paragraphs[-4]
        self.assertEqual(heading.style.name, "Heading 1")
        self.assertTrue(heading.paragraph_format.page_break_before)
        self.assertFalse(any("did not pass" in paragraph.text
                             for paragraph in document.paragraphs))


class PlotCriteriaTest(unittest.TestCase):
    """The criteria above a plot."""

    def line_of(self, criterion_dict: dict,
                specification_str: str = "") -> tuple:
        """Write the criteria above an empty plot.

        Inputs:
            criterion_dict: the Criterion of each KPI.
            specification_str: that of a custom analysis.
        Outputs: a tuple (the box of the axes, a list of the boxes of
            each text, and the box and the color of each painted value).
        """
        figure = Figure(figsize=FIGURE_SIZE_TUPLE, layout="constrained")
        FigureCanvasAgg(figure)
        draw_with_header(figure, lambda figure: figure.subplots(),
                         criterion_dict, specification_str)
        axes, = figure.axes
        figure.canvas.draw()
        text_dict = {}
        for text in axes.texts:
            text_dict.setdefault(text.get_text(), []).append(
                text.get_window_extent())
        return axes.get_window_extent(), text_dict, [
            (patch.get_window_extent(), to_hex(patch.get_facecolor()))
            for patch in axes.patches]

    @covers("LLFR-00811")
    def test_the_images_have_no_names(self) -> None:
        """Without criteria, there is nothing above a plot.

        Inputs: none.
        Outputs: none.
        """
        for name_str, analysis_class in ANALYSIS_CLASS_DICT.items():
            analysis = analysis_class()
            figure = Figure()
            analysis.plot(figure, [analysis.get_response(
                LinearSystem(*LOOP_TUPLE))])
            for axes in figure.axes:
                with self.subTest(name=name_str):
                    self.assertEqual(axes.get_title(), "")
                    self.assertFalse(any(
                        text.get_window_extent().y0
                        > axes.get_window_extent().y1
                        for text in axes.texts))

    @covers("HLFR-00254", "LLFR-00797", "LLFR-00798", "LLFR-00799")
    def test_the_values(self) -> None:
        """They are in one line, centered above the plot.

        Inputs: none.
        Outputs: none.
        """
        for criterion_dict, count_i in (
                ({}, 0), ({GAIN_STR: GAIN, PHASE_STR: PHASE}, 7),
                ({GAIN_STR: dataclasses.replace(
                    GAIN, unacceptable_f=6.0)}, 3)):
            axes_box, text_dict, value_list = self.line_of(criterion_dict)
            with self.subTest(count=count_i):
                self.assertEqual(len(value_list), count_i)
                self.assertEqual(len(text_dict.get(",", ())),
                                 len(criterion_dict))
                if not criterion_dict:
                    self.assertEqual(text_dict, {})
                    continue
                for box in (*(box for box, _ in value_list), *(
                        box for box_list in text_dict.values()
                        for box in box_list)):
                    self.assertGreater(box.y0, axes_box.y1)
                self.assertAlmostEqual(
                    text_dict[GAIN_STR][0].x0 + value_list[-1][0].x1,
                    axes_box.x0 + axes_box.x1, delta=4)
        # From the left to the right, each value inside its color.
        _, text_dict, value_list = self.line_of(
            {GAIN_STR: GAIN, PHASE_STR: PHASE})
        text_tuple = (GAIN_STR, "≥ 6", "≥ 3 and < 6", "< 3", ",", PHASE_STR,
                      "≥ 45", "≥ 30 and < 45", "< 30", "unstable")
        place_list = [text_dict[text_str][0].x0 for text_str in text_tuple]
        self.assertGreater(text_dict[","][1].x0, place_list[-2])
        self.assertEqual(place_list, sorted(place_list))
        for text_str, (box, _) in zip(
                [*text_tuple[1:4], *text_tuple[6:]], value_list):
            text_box = text_dict[text_str][0]
            self.assertTrue(box.contains(text_box.x0, text_box.y0))
            self.assertTrue(box.contains(text_box.x1, text_box.y1))
        self.assertEqual(
            [color_str for _, color_str in value_list],
            [VALUE_COLOR_DICT[result_str].lower()
             for result_str in (*RESULT_TUPLE * 2, UNACCEPTABLE_STR)])

    @covers("HLFR-00269", "LLFR-00886", "LLFR-00887")
    def test_the_unstable_closed_loop(self) -> None:
        """Only the margins have it, also when one of them is skipped.

        Inputs: none.
        Outputs: none.
        """
        for criterion_dict, count_i in (
                ({}, 0), ({PHASE_STR: PHASE}, 1),
                ({DAMPING.kpi_str: DAMPING}, 0),
                ({OVERSHOOT.kpi_str: OVERSHOOT}, 0)):
            _, text_dict, value_list = self.line_of(criterion_dict)
            with self.subTest(criteria=list(criterion_dict)):
                self.assertEqual(len(text_dict.get("unstable", ())), count_i)
                self.assertEqual(len(text_dict.get(",", ())), count_i)
                if count_i:
                    self.assertEqual(
                        value_list[-1][1],
                        VALUE_COLOR_DICT[UNACCEPTABLE_STR].lower())

    @covers("HLFR-00268", "LLFR-00885")
    def test_the_place_of_the_specification(self) -> None:
        """It is centered between the criteria and the plot.

        Inputs: none.
        Outputs: none.
        """
        for criterion_dict in ({}, {GAIN_STR: GAIN}):
            axes_box, text_dict, value_list = self.line_of(
                criterion_dict, "1 to 10 rad/s")
            with self.subTest(criteria=list(criterion_dict)):
                box, = text_dict["1 to 10 rad/s"]
                self.assertGreater(box.y0, axes_box.y1)
                self.assertAlmostEqual(box.x0 + box.x1,
                                       axes_box.x0 + axes_box.x1, delta=4)
                for value_box, _ in value_list:
                    self.assertGreater(value_box.y0, box.y1)

    @covers("HLFR-00268", "LLFR-00884")
    def test_the_text_of_the_specification(self) -> None:
        """Only the limits that the user set, in the plots of a case.

        Inputs: none.
        Outputs: none.
        """
        for name_str, minimum_rads, maximum_rads, text_str in (
                ("Bode a", 0.01, 30.0, "0.01 to 30 rad/s"),
                ("Bode a", 1.0, math.inf, "≥ 1 rad/s"),
                ("Bode a", 0.0, 10.0, "≤ 10 rad/s"),
                ("Bode a", 0.0, math.inf, ""), ("Bode", 0.0, math.inf, "")):
            definition = AnalysisDefinition(name_str, "Bode", minimum_rads,
                                            maximum_rads)
            matrix_array = np.empty(4, dtype=object)
            matrix_array[:] = LOOP_TUPLE
            with self.subTest(text=text_str), mock.patch(
                    "model.analysis_manager.draw_with_header",
                    side_effect=lambda figure, **_: None) as header:
                self.assertEqual(specification_text(definition), text_str)
                AnalysisManager(
                    SisoMatrix(("plm_a.mat",),
                               {"BL": "broken loop"},
                               {(0, "BL"): matrix_array}),
                    {"BL": [definition]}).run_system("BL", ExecutionOptions())
                self.assertEqual(
                    header.call_args[1]["specification_str"], text_str)

    @covers("LLFR-00814")
    def test_the_name_of_the_damping(self) -> None:
        """The regions of a map are not only of the lowest damping.

        Inputs: none.
        Outputs: none.
        """
        _, text_dict, value_list = self.line_of({DAMPING.kpi_str: DAMPING})
        self.assertIn("damping", text_dict)
        self.assertNotIn(DAMPING.kpi_str, text_dict)
        self.assertEqual(len(value_list), 3)

    @covers("LLFR-00812")
    def test_a_long_line(self) -> None:
        """It gets smaller letters, and nothing overlaps.

        Inputs: none.
        Outputs: none.
        """
        for limit_f in (10.0, 10.125, 1000.0625):
            axes_box, text_dict, value_list = self.line_of({
                kpi_str: dataclasses.replace(
                    OVERSHOOT, kpi_str=kpi_str, satisfactory_f=limit_f,
                    unacceptable_f=limit_f + 1)
                for kpi_str in ("overshoot (%)", "undershoot (%)",
                                "rise time (s)")})
            with self.subTest(limit=limit_f):
                box_list = sorted([
                    *(box for box, _ in value_list),
                    *(text_dict[kpi_str][0] for kpi_str in (
                        "overshoot (%)", "undershoot (%)",
                        "rise time (s)"))], key=lambda box: box.x0)
                self.assertGreaterEqual(box_list[0].x0, axes_box.x0)
                self.assertLessEqual(box_list[-1].x1, axes_box.x1)
                for box, next_box in zip(box_list, box_list[1:]):
                    self.assertLess(box.x1, next_box.x0)


if __name__ == "__main__":
    unittest.main()
