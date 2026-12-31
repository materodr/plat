"""Tests of the criteria, their results and their colors (HLFR-00193)."""

import dataclasses
import io
import math
import os
import tempfile
import unittest
from unittest import mock

import docx
import numpy as np
import openpyxl
from docx.table import _Cell as Cell
from matplotlib.colors import to_hex
from matplotlib.figure import Figure

from tests.custom_samples import write_custom_analyses
from tests.model.test_analyses import (
    FIRST_ORDER_TUPLE, LOOP_TUPLE, SECOND_ORDER_TUPLE, kpis_of, system_of)
from tests.result_samples import (
    DATE_STR, passing_models, write_results)
from tests.support import covers

from model import analysis_manager
from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import AnalysisDefinition, AnalysisElement
from model.analysis_manager import (
    AnalysisManager, SisoMatrix, run_analyses)
from model.analysis_plots import RESULT_COLOR_DICT, curve_style
from model.criteria import (
    ACCEPTABLE_STR, GROUP_TUPLE, SATISFACTORY_STR, UNACCEPTABLE_STR,
    Criterion, find_criteria_problems, limit_from_text,
    new_criteria, worst_result)
from model.custom_analysis import (
    CustomContent, content_problems, read_criteria, read_custom_file,
    with_new_prefix, write_custom_file)
from model.document_files import word_bytes
from model.documentation import DocumentationRun
from model.documents import DocumentContent, DocumentSection
from model.execution import Case
from model.files import FileProblem
from model.linear_system import LinearSystem
from model.mat_cells import mat_file_bytes
from model.session import (
    WORD_FORMAT_STR, DocumentationChoice, ExecutionOptions, FilterChoice)
from model.summary_table import RESULT_FILL_DICT, workbook_bytes

GAIN = Criterion("Bode, Nichols", "gain margin (dB)", 6.0, 3.0,
                 infinite_result_str=SATISFACTORY_STR)
PHASE = Criterion("Bode, Nichols", "phase margin (deg)", 45.0, 30.0,
                  infinite_result_str=SATISFACTORY_STR)
OVERSHOOT = Criterion("Step input", "overshoot (%)", 10.0, 30.0)
DAMPING = Criterion("Maps", "lowest damping", 0.5, 0.2)
CUSTOM = AnalysisDefinition("Poles map up to 5", "Poles map", 0.0, 5.0)
# -2 / (s + 1): its margins exist, and closing the loop makes it unstable.
UNSTABLE_LOOP_TUPLE = system_of([-2.0], [1.0, 1.0])


def bode_only(criterion: Criterion, **field_dict) -> Criterion:
    """Change some fields of criteria.

    Inputs:
        criterion: the criteria.
        field_dict: the new values.
    Outputs: the changed copy.
    """
    return dataclasses.replace(criterion, **field_dict)


class ResultTest(unittest.TestCase):
    """The result of each value of a KPI."""

    @covers("LLFR-00618", "LLFR-00620", "LLFR-00619", "LLFR-00613")
    def test_the_results_of_a_value(self) -> None:
        """The limits, the sign, the special values and the closed loop.

        Inputs: none.
        Outputs: none.
        """
        good_str, middle_str, bad_str = (
            SATISFACTORY_STR, ACCEPTABLE_STR, UNACCEPTABLE_STR)
        for criterion, value_f, result_str in (
                (GAIN, 6.0, good_str), (GAIN, -8.0, good_str),
                (GAIN, 5.9, middle_str), (GAIN, -3.0, middle_str),
                (GAIN, 2.9, bad_str), (GAIN, math.inf, good_str),
                (GAIN, -math.inf, good_str), (GAIN, math.nan, bad_str),
                (OVERSHOOT, 10.0, good_str), (OVERSHOOT, 30.0, middle_str),
                (OVERSHOOT, 30.1, bad_str), (OVERSHOOT, math.inf, bad_str),
                (DAMPING, 0.5, good_str), (DAMPING, 0.2, middle_str),
                # The sign of a damping matters.
                (DAMPING, -0.9, bad_str),
                (bode_only(DAMPING, nan_result_str=middle_str), math.nan,
                 middle_str)):
            with self.subTest(kpi=criterion.kpi_str, value=value_f):
                self.assertEqual(criterion.classify(value_f), result_str)
        self.assertEqual(GAIN.classify(20.0, True), bad_str)
        self.assertEqual(GAIN.classify(math.inf, True), bad_str)
        self.assertEqual(DAMPING.classify(0.9, True), good_str)
        self.assertEqual(worst_result([good_str, bad_str, middle_str]),
                         bad_str)
        self.assertEqual(worst_result([]), "")

    @covers("LLFR-00619")
    def test_the_closed_loop(self) -> None:
        """Its poles, not those of the open loop, tell its stability.

        Inputs: none.
        Outputs: none.
        """
        for matrix_tuple, is_unstable_b in (
                (LOOP_TUPLE, False), (UNSTABLE_LOOP_TUPLE, True),
                (system_of([20.0], [1.0, 3.0, 2.0, 0.0]), True),
                # An unstable open loop that the feedback makes stable.
                (system_of([2.0], [1.0, -1.0]), False),
                (([[-1.0]], [[1.0]], [[1.0]], [[-1.0]]), True)):
            self.assertEqual(LinearSystem(
                *map(np.array, matrix_tuple)).is_closed_loop_unstable(),
                is_unstable_b)

    @covers("LLFR-00617", "LLFR-00370")
    def test_the_undershoot(self) -> None:
        """How much a response stays below the step.

        Inputs: none.
        Outputs: none.
        """
        peak_f = 1 + math.exp(-math.pi * 0.5 / math.sqrt(0.75))
        for numerator_list, denominator_list, expected_tuple in (
                # It settles at 0.5, at 1, and at 1.2 without a peak.
                ([0.5], [1.0, 1.0], (0, 50)), ([1.0], [1.0, 1.0], (0, 0)),
                ([1.2], [1.0, 1.0], (20, 0)),
                # Its peak is above its final value, but not above 1.
                ([3.2], [1.0, 2.0, 4.0], (0, 100 - 80 * peak_f)),
                ([3.6], [1.0, 2.0, 4.0], (90 * peak_f - 100, 0)),
                # It starts to the wrong side of zero and settles at 1.
                ([-1.0, 1.0], [1.0, 2.0, 1.0], (0, 0)),
                # It never leaves the wrong side.
                ([-1.0], [1.0, 1.0], (0, 100)),
                # Its peak is e^-1, and it settles at zero.
                ([1.0, 0.0], [1.0, 2.0, 1.0],
                 (0, 100 - 100 * math.exp(-1)))):
            kpi_list = kpis_of("Step input", system_of(
                numerator_list, denominator_list))
            for value_f, expected_f in zip(kpi_list, expected_tuple):
                self.assertAlmostEqual(value_f, expected_f, places=2)
            self.assertEqual(min(kpi_list[:2]), 0.0)


class CriteriaFileTest(unittest.TestCase):
    """What the user writes and the file that holds it."""

    def setUp(self) -> None:
        """Make a folder.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(folder.name,
                                     "CustomAnalysisAndCriteria_a.mat")

    @covers("LLFR-00601", "LLFR-00602", "LLFR-00603", "LLFR-00541",
            "LLFR-00600", "LLFR-00540", "LLFR-00638", "LLFR-00640")
    def test_the_file(self) -> None:
        """It holds both parts, or one of them.

        Inputs: none.
        Outputs: none.
        """
        custom_damping = bode_only(DAMPING, analysis_name_str=CUSTOM.name_str)
        for content in (CustomContent((CUSTOM,), (GAIN, custom_damping)),
                        CustomContent((), (OVERSHOOT,)),
                        CustomContent((), (
                            bode_only(GAIN, is_skipped_b=True),
                            bode_only(PHASE, is_skipped_b=True,
                                      satisfactory_f=None))),
                        CustomContent((CUSTOM,))):
            write_custom_file(self.path_str, content)
            self.assertEqual(read_custom_file(self.path_str), content)
            self.assertEqual(read_criteria(self.path_str),
                             content.criterion_tuple)
        self.assertEqual(read_criteria(""), ())
        self.assertEqual(len(content_problems(CustomContent())), 1)
        title_list = ["name", "original analysis",
                      "smallest frequency (rad/s)",
                      "largest frequency (rad/s)"]
        row_list = [title_list, [CUSTOM.name_str, "Poles map", 0.0, 5.0]]
        criteria_title_list = ["analysis", "kpi", "satisfactory",
                               "unacceptable", "nan", "inf", "skip"]
        good_list = ["Maps", "lowest damping", 0.5, 0.2, "acceptable",
                     "satisfactory", 0.0]
        for bad_list in (
                [["wrong"]],
                [criteria_title_list, good_list, good_list],
                *([criteria_title_list, [
                    *good_list[:place_i], value, *good_list[place_i + 1:]]]
                  for place_i, value in (
                      (0, "Poles map up to 9"), (0, "Step input"),
                      (1, "rise"), (2, math.nan), (2, 0.1), (3, "a"),
                      (4, "good"), (6, 2.0)))):
            with open(self.path_str, "wb") as file:
                file.write(mat_file_bytes({"custom_analysis": row_list,
                                           "criteria": bad_list}))
            with self.assertRaises(FileProblem, msg=bad_list):
                read_custom_file(self.path_str)
        with open(self.path_str, "wb") as file:
            # LLFR-00640: criteria saved before they could be skipped.
            file.write(mat_file_bytes({
                "custom_analysis": row_list,
                "criteria": [criteria_title_list[:-1], good_list[:-1]]}))
        criterion, = read_criteria(self.path_str)
        self.assertFalse(criterion.is_skipped_b)
        with open(self.path_str, "wb") as file:
            # LLFR-00601: a file saved before the criteria.
            file.write(mat_file_bytes({"custom_analysis": row_list}))
        self.assertEqual(read_custom_file(self.path_str),
                         CustomContent((CUSTOM,)))
        self.assertEqual(
            [with_new_prefix(path_str) for path_str in (
                "/a/CustomAnalysis_b.mat", self.path_str, "")],
            ["/a/CustomAnalysisAndCriteria_b.mat", self.path_str, ""])

    @covers("LLFR-00609", "LLFR-00610", "LLFR-00611", "LLFR-00612",
            "LLFR-00613", "LLFR-00614", "LLFR-00606")
    def test_what_the_user_writes(self) -> None:
        """The values at the start, the valid ones and their order.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(
            [[criterion.kpi_str for criterion in new_criteria(name_str)]
             for name_str in GROUP_TUPLE], [
                ["gain margin (dB)", "phase margin (deg)"],
                ["overshoot (%)", "undershoot (%)", "rise time (s)"],
                ["lowest damping"]])
        custom, = new_criteria(CUSTOM.name_str, "Poles map")
        self.assertEqual(custom, Criterion(
            CUSTOM.name_str, "lowest damping", None, None, UNACCEPTABLE_STR,
            SATISFACTORY_STR))
        self.assertEqual(new_criteria("Step input")[0], Criterion(
            "Step input", "overshoot (%)", None, None, UNACCEPTABLE_STR,
            UNACCEPTABLE_STR))
        for text_str, kpi_str, value_f in (
                (" 0.0005 ", "rise time (s)", 0.0005),
                ("-3", "gain margin (dB)", None),
                ("-0.1", "lowest damping", -0.1),
                ("inf", "lowest damping", None), ("a", "overshoot (%)", None),
                ("1e999", "overshoot (%)", None)):
            self.assertEqual(limit_from_text(text_str, kpi_str), value_f)
        self.assertEqual(find_criteria_problems([
            GAIN, OVERSHOOT, DAMPING,
            bode_only(GAIN, unacceptable_f=6.0),
            bode_only(custom, is_skipped_b=True),
            bode_only(GAIN, unacceptable_f=9.0, is_skipped_b=True)]), [])
        problem_list = find_criteria_problems([
            custom, bode_only(GAIN, unacceptable_f=6.1),
            bode_only(OVERSHOOT, unacceptable_f=9.0)])
        self.assertEqual(len(problem_list), 3)
        self.assertIn("can't be lower", problem_list[1])
        self.assertIn("can't be greater", problem_list[2])


class ColorTest(unittest.TestCase):
    """The colors of the plots."""

    @covers("LLFR-00621", "LLFR-00622", "LLFR-00637")
    def test_the_curves(self) -> None:
        """The worst ones are over the others, in every plot.

        Inputs: none.
        Outputs: none.
        """
        result_list = [UNACCEPTABLE_STR, SATISFACTORY_STR, ACCEPTABLE_STR]
        system_list = [LinearSystem(*map(np.array, matrix_tuple))
                       for matrix_tuple in (LOOP_TUPLE, FIRST_ORDER_TUPLE,
                                            SECOND_ORDER_TUPLE)]
        for name_str, analysis_class in ANALYSIS_CLASS_DICT.items():
            analysis = analysis_class()
            response_list = list(map(analysis.get_response, system_list))
            for given_list in (result_list, []):
                figure = Figure()
                analysis.plot(figure, response_list, given_list)
                style_dict = {
                    to_hex(line.get_color()).upper(): line.get_zorder()
                    for axes in figure.axes for line in axes.lines}
                order_list = [
                    style_dict.get(RESULT_COLOR_DICT[result_str].upper())
                    for result_str in (SATISFACTORY_STR, ACCEPTABLE_STR,
                                       UNACCEPTABLE_STR)]
                with self.subTest(analysis=name_str, results=given_list):
                    if given_list:
                        self.assertNotIn(None, order_list)
                        self.assertEqual(order_list, sorted(order_list))
                        self.assertEqual(len(set(order_list)), 3)
                    else:
                        self.assertEqual(order_list, [None] * 3)
                        self.assertIn("#1171BE", style_dict)
        self.assertEqual(curve_style(1, ["", ""], 2.0),
                         curve_style(1, [], 2.0))

        def brightness(color_str: str) -> int:
            """Add the parts of a color.

            Inputs:
                color_str: a text such as "#A9D99B".
            Outputs: the sum of its red, green and blue.
            """
            return sum(bytes.fromhex(color_str.strip("#")))

        self.assertLess(brightness(RESULT_COLOR_DICT[ACCEPTABLE_STR]),
                        brightness(RESULT_FILL_DICT[ACCEPTABLE_STR]))

    @covers("LLFR-00619", "LLFR-00622", "LLFR-00641", "LLFR-00642")
    def test_the_results_of_the_linear_models(self) -> None:
        """Good margins stay red in an unstable closed loop.

        Inputs: none.
        Outputs: none.
        """
        matrix_list = [LOOP_TUPLE, FIRST_ORDER_TUPLE, UNSTABLE_LOOP_TUPLE]
        definition_list = [
            AnalysisDefinition(name_str, name_str)
            for name_str in ("Bode", "Nichols", "Poles map")]
        cell_list = []
        for matrix_tuple in matrix_list:
            cell_array = np.empty((1, 4), dtype=object)
            cell_array[0, :] = matrix_tuple
            cell_list.append(cell_array)
        manager = AnalysisManager(
            SisoMatrix(("a", "b", "c"), {"BL": "broken loop"}, {
                (place_i, "BL"): cell
                for place_i, cell in enumerate(cell_list)}),
            {"BL": definition_list}, (GAIN, PHASE))
        manager.run_all()
        self.assertEqual(sorted(manager.result_dict),
                         ["BL_Bode", "BL_Nichols"])
        self.assertEqual(manager.result_dict["BL_Bode"],
                         manager.result_dict["BL_Nichols"])
        # The first has 9.5 dB and 32.6 deg, and the second no crossing.
        self.assertEqual(
            [list(model_dict.values())
             for model_dict in manager.result_dict["BL_Bode"]], [
                # LLFR-00748: only the diamonds of the criteria have one.
                [SATISFACTORY_STR, ACCEPTABLE_STR, ACCEPTABLE_STR],
                [SATISFACTORY_STR] * 3,
                [UNACCEPTABLE_STR] * 2 + [SATISFACTORY_STR]])
        # LLFR-00641: only what is not skipped counts, also when unstable.
        for criterion_tuple, name_list in (
                ((bode_only(GAIN, is_skipped_b=True), PHASE),
                 ["phase margin (deg)"]),
                ((bode_only(GAIN, is_skipped_b=True),
                  bode_only(PHASE, is_skipped_b=True)), None)):
            manager = AnalysisManager(
                manager.siso_matrix, {"BL": definition_list},
                criterion_tuple)
            manager.run_all()
            if name_list is None:
                self.assertEqual(manager.result_dict, {})
            else:
                self.assertEqual(manager.result_dict["BL_Bode"][2],
                                 dict.fromkeys(name_list, UNACCEPTABLE_STR))


class CriteriaResultTest(unittest.TestCase):
    """The criteria in the execution and in the documentation."""

    def setUp(self) -> None:
        """Write results and the file of the criteria.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.path_str = os.path.join(folder.name,
                                     "CustomAnalysisAndCriteria_a.mat")
        self.criterion_tuple = (
            GAIN, bode_only(PHASE, satisfactory_f=200.0),
            *(bode_only(criterion, satisfactory_f=1.0, unacceptable_f=2.0)
              for criterion in new_criteria("Step input")))
        write_custom_file(self.path_str,
                          CustomContent((), self.criterion_tuple))

    @covers("LLFR-00623", "LLFR-00624")
    def test_the_execution(self) -> None:
        """The PNG files use the file as it is when the case runs.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = write_results(self.root_str)
        case = Case(
            FilterChoice("/models",
                         os.path.join(self.root_str, "Index_i.mat")),
            (AnalysisElement("/x/a.m", "BL", "Bode"),))

        def run(path_str: str, saves_plots_b: bool = True) -> tuple:
            """Run the case.

            Inputs:
                path_str: the file of the criteria.
                saves_plots_b: the option of the PNG files.
            Outputs: the criteria that the analyses received.
            """
            with mock.patch.object(
                    analysis_manager, "AnalysisManager",
                    wraps=AnalysisManager) as manager_class, (
                        passing_models()):
                for _ in run_analyses(
                        case, (matrix_str,),
                        ExecutionOptions(saves_plots_b=saves_plots_b),
                        DATE_STR, {}, {}, path_str):
                    pass
            return manager_class.call_args.args[2]

        self.assertEqual(run(self.path_str), self.criterion_tuple)
        self.assertEqual(run(""), ())
        os.remove(self.path_str)
        for saves_plots_b in (True, False):
            # The diamond crossing needs the criteria too.
            with self.assertRaisesRegex(FileProblem, "AndCriteria_a.mat"):
                run(self.path_str, saves_plots_b)

    def generate(self, **field_dict) -> DocumentationRun:
        """Generate the documentation with the summary tables.

        Inputs:
            field_dict: fields of DocumentationChoice.
        Outputs: the run, which wrote no file.
        """
        run = DocumentationRun(DocumentationChoice(
            self.root_str, creates_tables_b=True, **field_dict),
            "_Jan-02-2027_08h00")
        for _ in run.steps():
            pass
        self.assertEqual(run.left_out_list, [])
        return run

    @covers("LLFR-00630", "LLFR-00631", "LLFR-00632", "LLFR-00633")
    def test_the_summary_table(self) -> None:
        """Each KPI has its color, and the name the worst one.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)

        def cell_colors(run: DocumentationRun) -> dict:
            """Read the colors of the first linear model.

            Inputs:
                run: the DocumentationRun.
            Outputs: the color of each cell, by the title of its column.
            """
            table_bytes, = [
                content_bytes for path_str, content_bytes
                in run.file_dict.items() if path_str.endswith(".xlsx")]
            workbook = openpyxl.load_workbook(io.BytesIO(table_bytes))
            self.assertEqual(workbook.sheetnames[0], "Introduction")
            sheet = workbook["Index_i"]
            return {
                title_cell.value: cell.fill.fgColor.rgb[2:]
                if cell.fill.fill_type else ""
                for title_cell, cell in zip(sheet[1], sheet[2])}

        color_dict = cell_colors(self.generate(
            criteria_path_str=self.path_str))
        self.assertEqual(color_dict["BL, gain margin (dB)"],
                         RESULT_FILL_DICT[SATISFACTORY_STR])
        self.assertEqual(color_dict["BL, phase margin (deg)"],
                         RESULT_FILL_DICT[ACCEPTABLE_STR])
        self.assertEqual(color_dict["cmd, rise time (s)"],
                         RESULT_FILL_DICT[UNACCEPTABLE_STR])
        self.assertEqual(color_dict["linear model"],
                         RESULT_FILL_DICT[UNACCEPTABLE_STR])
        self.assertEqual(color_dict["BL, diamond crossing"], "")
        self.assertEqual(set(cell_colors(self.generate()).values()), {""})

    @covers("LLFR-00634", "LLFR-00636", "LLFR-00633", "HLFR-00266",
            "LLFR-00642", "LLFR-00857")
    def test_the_introduction(self) -> None:
        """Word and the summary table have the same texts and colors.

        Inputs: none.
        Outputs: none.
        """
        content_tuple = (
            "Linear analysis: a", (("Version", "=1"), ("Date", "x" * 250)),
            (DocumentSection("case", (("Index", "i.mat"),), ()),))
        for criterion_tuple in (
                (GAIN, bode_only(PHASE, is_skipped_b=True), OVERSHOOT), ()):
            content = DocumentContent(*content_tuple, criterion_tuple)
            document = docx.Document(io.BytesIO(word_bytes(content)))
            text_list, color_list = [], []
            for element in document.element.body:
                if element.tag.endswith("}p"):
                    if element.xpath(".//w:pageBreakBefore"):
                        break
                    text_list.append([element.xpath("string(.)")])
                for row in element.xpath("./w:tr"):
                    text_list.append([cell.xpath("string(.//w:p)")
                                      for cell in row.xpath("./w:tc")])
                    color_list.append(row.xpath(
                        "./w:tc/w:tcPr/w:shd/@w:fill"))
            sheet = openpyxl.load_workbook(io.BytesIO(workbook_bytes(
                [], content)))["Introduction"]
            row_list = [
                [cell for cell in row if cell.value is not None]
                for row in sheet.rows]
            row_list = [row for row in row_list if row]
            self.assertEqual([[cell.value for cell in row]
                              for row in row_list], text_list)
            self.assertEqual(
                [[cell.fill.fgColor.rgb[2:] for cell in row]
                 for row in row_list if row[0].fill.fill_type], color_list)
            self.assertFalse([cell for row in row_list for cell in row
                              if cell.data_type == "f"])
            # A short row takes the width of all the columns.
            self.assertIn("B4:F4", map(str, sheet.merged_cells.ranges))
            header_cell = sheet["A4"]
            self.assertEqual(header_cell.font.color.rgb[2:], "FFFFFF")
            self.assertTrue(header_cell.font.bold)
            self.assertEqual(sheet["F4"].border.right.color.rgb[2:],
                             "9BC2E6")
            # A long text has more than one line.
            self.assertGreater(sheet.row_dimensions[6].height,
                               2 * sheet.row_dimensions[5].height)
            note_str = ("* No criteria: blue" if criterion_tuple else
                        "No KPI has criteria, so the summary tables have")
            self.assertTrue([row for row in text_list
                             if row[0].startswith(note_str)])

    @covers("LLFR-00780", "LLFR-00781", "LLFR-00782", "LLFR-00786",
            "LLFR-00787")
    def test_the_tables_of_the_criteria_in_word(self) -> None:
        """They show the values with signs, and the colors of the results.

        Inputs: none.
        Outputs: none.
        """
        good_str, middle_str, bad_str = "D5EDCB", "FFF2B8", "FFCFC9"
        content = DocumentContent("title", (("a", "b"),), (), (
            GAIN, bode_only(PHASE, is_skipped_b=True, satisfactory_f=None),
            OVERSHOOT, bode_only(DAMPING, unacceptable_f=0.5,
                                 nan_result_str=ACCEPTABLE_STR)))
        document = docx.Document(io.BytesIO(word_bytes(content)))
        text_list = [paragraph.text for paragraph in document.paragraphs]
        self.assertLess(text_list.index("Greater is better"),
                        text_list.index("Lower is better"))
        # The note comes right after the last table of criteria.
        note_str = ("* No criteria: blue curves on the plots, white "
                    "background on the summary table.")
        self.assertEqual(
            document.tables[2]._tbl.getnext().xpath("string(.)"), note_str)
        self.assertEqual(text_list.count(note_str), 1)
        for table in document.tables:
            for cell in table.rows[0].cells:
                self.assertTrue(
                    cell.paragraphs[0].paragraph_format.keep_with_next)
        row_list, lower_list = [
            [([Cell(element, table).text for element in row._tr.tc_lst],
              row._tr.xpath("./w:tc/w:tcPr/w:shd/@w:fill"))
             for row in table.rows] for table in document.tables[1:3]]
        title_list = ["KPI", "Satisfactory", "Acceptable", "Unacceptable",
                      "NaN", "Inf"]
        self.assertEqual(row_list, [
            (title_list, ["5B9BD5"] * 6),
            (["Bode, Nichols"], ["DDEBF7"]),
            (["gain margin (dB)", "≥ 6", "≥ 3 and < 6", "< 3",
              "Unacceptable", "Satisfactory"],
             ["FFFFFF", good_str, middle_str, bad_str, bad_str, good_str]),
            (["phase margin (deg)", "Skipped, so it has no color"],
             ["FFFFFF"] * 2),
            (["Maps"], ["DDEBF7"]),
            (["lowest damping", "≥ 0.5", "", "< 0.5", "Acceptable",
              DAMPING.infinite_result_str.capitalize()],
             ["FFFFFF", good_str, "FFFFFF", bad_str, middle_str, bad_str])])
        self.assertEqual(lower_list, [
            (title_list, ["5B9BD5"] * 6),
            (["Step input"], ["DDEBF7"]),
            (["overshoot (%)", "≤ 10", "> 10 and ≤ 30", "> 30",
              "Unacceptable", "Unacceptable"],
             ["FFFFFF", good_str, middle_str, bad_str, bad_str, bad_str])])

    @covers("LLFR-00631")
    def test_results_of_an_earlier_version(self) -> None:
        """A KPI that wasn't saved has no result.

        Inputs: none.
        Outputs: none.
        """
        kpi_list = [["overshoot (%)", 0.5], ["rise time (s)", 0.5]]
        cell_array = np.empty((1, 4), dtype=object)
        cell_array[0, :] = SECOND_ORDER_TUPLE
        manager = AnalysisManager(
            SisoMatrix(("a",), {"cmd": "command"}, {
                (0, "cmd"): cell_array}),
            {"cmd": [AnalysisDefinition("Step input", "Step input")]},
            self.criterion_tuple)
        definition, = manager.analysis_dict["cmd"]
        manager.classify("cmd_Step_input", definition,
                         manager.systems("cmd"),
                         {"cmd_Step_input": [kpi_list]})
        self.assertEqual(manager.result_dict["cmd_Step_input"], [
            {"overshoot (%)": SATISFACTORY_STR,
             "rise time (s)": SATISFACTORY_STR}])

    @covers("LLFR-00630")
    def test_a_file_that_cannot_be_used(self) -> None:
        """Nothing is generated, and the message names the file.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)
        write_custom_analyses(self.path_str, [CUSTOM])
        self.generate(criteria_path_str=self.path_str)
        os.remove(self.path_str)
        with self.assertRaisesRegex(FileProblem, "AndCriteria_a.mat"):
            self.generate(criteria_path_str=self.path_str)
