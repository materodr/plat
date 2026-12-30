"""Tests of the custom analyses and of the KPIs of the poles."""

import math
import os
import tempfile
import unittest

import numpy as np
from matplotlib.figure import Figure

from tests.custom_samples import write_custom_analyses
from tests.result_samples import (
    DATE_STR, passing_models, write_results)
from tests.support import covers

from model.analyses import create_analysis, position_text
from model.analysis import (
    AnalysisDefinition, AnalysisElement, SisoModel, add_elements,
    available_elements, shared_analyses)
from model.analysis_manager import run_analyses
from model.custom_analysis import (
    CUSTOM_MATRIX_STR, TITLE_TUPLE, custom_name, element_definitions,
    find_problems, frequency_from_text, frequency_text,
    read_custom_analyses)
from model.documentation import case_plots
from model.execution import Case
from model.files import FileProblem, write_file
from model.linear_system import SAMPLE_COUNT_I, LinearSystem
from model.mat_cells import mat_file_bytes
from model.result_cases import read_case
from model.session import (
    CUSTOM_KIND_STR, ExecutionOptions, FilterChoice, Session, missing_paths,
    with_new_paths)
from model.session_file import (
    read_analysis_set, read_session, write_analysis_set, write_session)
from model.summary_table import kpi_columns

LOOP = LinearSystem([[-3.0, -2.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
                    [1.0, 0.0, 0.0], [0.0, 0.0, 2.0], 0.0)


def system_with_poles(*pole_tuple: complex) -> LinearSystem:
    """Create a system with chosen poles.

    Inputs:
        pole_tuple: real poles, and one pole of each pair.
    Outputs: the system.
    """
    count_i = sum(2 if pole.imag else 1 for pole in map(complex, pole_tuple))
    a_array = np.zeros((count_i, count_i))
    row_i = 0
    for pole in map(complex, pole_tuple):
        if pole.imag:
            a_array[row_i:row_i + 2, row_i:row_i + 2] = [
                [pole.real, pole.imag], [-pole.imag, pole.real]]
        else:
            a_array[row_i, row_i] = pole.real
        row_i += 2 if pole.imag else 1
    return LinearSystem(a_array, np.ones(count_i), np.ones(count_i), 0.0)


def pole_kpis(system: LinearSystem, minimum_rads: float = 0.0,
              maximum_rads: float = math.inf) -> list:
    """Return the values of the KPIs of a poles map.

    Inputs:
        system: the system.
        minimum_rads, maximum_rads: the range.
    Outputs: the values.
    """
    analysis = create_analysis(AnalysisDefinition(
        "Poles map x", "Poles map", minimum_rads, maximum_rads))
    return [value for _, value in analysis.extract_kpis(
        analysis.get_response(system))]


class RangeTest(unittest.TestCase):
    """Check what a frequency range changes in the results."""

    @covers("LLFR-00369", "LLFR-00552", "LLFR-00553", "LLFR-00554",
            "LLFR-00555", "LLFR-00556")
    def test_the_kpis_of_the_poles(self) -> None:
        """A pole outside the range isn't in them, whatever its damping.

        Inputs: none.
        Outputs: none.
        """
        # The fast pair, of 20 rad/s, has the lowest damping.
        system = system_with_poles(-3 + 4j, -1 + math.sqrt(399) * 1j, 0.0)
        analysis = create_analysis(AnalysisDefinition(
            "Pole-zero map", "Pole-zero map"))
        self.assertEqual([name_str for name_str, _ in analysis.extract_kpis(
            analysis.get_response(system))], [
                "pole position", "lowest damping",
                "lowest damping frequency (rad/s)",
                "lowest damping time to double (s)"])
        position_str, damping_f, size_rads, double_s = pole_kpis(system)
        self.assertEqual(position_str, "-1 + 19.97j")
        self.assertAlmostEqual(damping_f, 0.05)
        self.assertAlmostEqual(size_rads, 20.0)
        self.assertTrue(math.isnan(double_s))
        # The limits belong to the range.
        for range_tuple in ((0.0, 5.0), (5.0, 6.0)):
            position_str, damping_f, size_rads, _ = pole_kpis(
                system, *range_tuple)
            self.assertEqual(position_str, "-3 + 4j")
            self.assertAlmostEqual(damping_f, 0.6)
            self.assertAlmostEqual(size_rads, 5.0)
        # Only the pole at the origin, and then no pole.
        for range_tuple in ((0.0, 1.0), (6.0, 7.0)):
            self.assertTrue(all(map(math.isnan,
                                    pole_kpis(system, *range_tuple))))
        position_str, damping_f, _, double_s = pole_kpis(
            system_with_poles(-3 + 4j, 2 + 2j))
        self.assertEqual(position_str, "2 + 2j")
        self.assertAlmostEqual(damping_f, -math.sqrt(0.5))
        self.assertAlmostEqual(double_s, math.log(2) / 2)
        self.assertEqual(position_text(1e-14 + 2j), "0 + 2j")

    @covers("LLFR-00575")
    def test_poles_with_the_same_damping(self) -> None:
        """The slowest stable one, and the fastest unstable one.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(pole_kpis(system_with_poles(-5, -2, -9))[0], "-2")
        self.assertEqual(pole_kpis(system_with_poles(5, 2, -9))[0], "5")
        self.assertEqual(
            pole_kpis(system_with_poles(-3 + 4j, -6 + 8j))[0], "-3 + 4j")

    @covers("LLFR-00551", "LLFR-00572")
    def test_a_custom_bode(self) -> None:
        """The curve and the margins are those of the range.

        Inputs: none.
        Outputs: none.
        """
        # The margins of the loop are at 1.414 and at 0.749 rad/s.
        for range_tuple, has_gain_b, has_phase_b in (
                ((1.0, 10.0), True, False), ((0.1, 1.0), False, True),
                ((3.0, 9.0), False, False), ((0.0, 10.0), True, True),
                ((0.5, math.inf), True, True)):
            with self.subTest(range_tuple=range_tuple):
                analysis = create_analysis(AnalysisDefinition(
                    "Bode x", "Bode", *range_tuple))
                response = analysis.get_response(LOOP)
                frequency_array = response.frequency_array
                self.assertEqual(frequency_array.size, SAMPLE_COUNT_I)
                self.assertTrue((np.diff(frequency_array) > 0).all())
                if range_tuple[0]:
                    self.assertEqual(frequency_array[0], range_tuple[0])
                if range_tuple[1] < math.inf:
                    self.assertEqual(frequency_array[-1], range_tuple[1])
                kpi_list = [value for _, value
                            in analysis.extract_kpis(response)]
                for value_tuple, has_margin_b, expected_tuple in (
                        (kpi_list[:2], has_gain_b, (9.5424, 1.4142)),
                        (kpi_list[2:4], has_phase_b, (32.613, 0.74937))):
                    if has_margin_b:
                        for value_f, expected_f in zip(value_tuple,
                                                       expected_tuple):
                            self.assertAlmostEqual(value_f, expected_f,
                                                   places=3)
                    else:
                        self.assertEqual(value_tuple[0], math.inf)
                        self.assertTrue(math.isnan(value_tuple[1]))
                # The phase is that of the whole curve.
                whole = LOOP.frequency_response()
                middle_rads = frequency_array[1000]
                self.assertAlmostEqual(
                    np.interp(math.log(middle_rads),
                              np.log(whole.frequency_array),
                              whole.phase_array),
                    response.phase_array[1000], places=2)
        # 2 / (s - 1) crosses the axis at 0 rad/s.
        unstable = LinearSystem([[1.0]], [1.0], [2.0], 0.0)
        for minimum_rads, is_there_b in ((0.0, True), (0.1, False)):
            analysis = create_analysis(AnalysisDefinition(
                "Bode x", "Bode", minimum_rads, 100.0))
            margin_db = analysis.extract_kpis(
                analysis.get_response(unstable))[0][1]
            self.assertEqual(math.isfinite(margin_db), is_there_b)

    @covers("LLFR-00550", "LLFR-00557")
    def test_the_custom_plots(self) -> None:
        """They have the name, only the poles of the range, or a text.

        Inputs: none.
        Outputs: none.
        """
        system = system_with_poles(-1 + 1j, -300 + 400j)
        for original_str in ("Bode", "Poles map", "Pole-zero map"):
            for range_tuple, is_empty_b in (((0.1, 5.0), False),
                                            ((10.0, 20.0), True)):
                with self.subTest(original=original_str, range=range_tuple):
                    # A dollar sign isn't the start of a formula.
                    name_str = original_str + " $a_b"
                    analysis = create_analysis(AnalysisDefinition(
                        name_str, original_str, *range_tuple))
                    figure = Figure()
                    analysis.plot(figure, [analysis.get_response(system)],
                                  "BL")
                    figure.canvas.draw()
                    axes = figure.axes[0]
                    self.assertEqual(axes.get_title(), name_str)
                    text_list = [text.get_text() for text in axes.texts]
                    if original_str == "Bode":
                        self.assertLessEqual(axes.get_xlim()[1],
                                             range_tuple[1] * 1.01)
                        continue
                    self.assertGreater(axes.get_xlim()[0], -100)
                    self.assertEqual("Nothing in this frequency range"
                                     in text_list, is_empty_b)


class CustomFileTest(unittest.TestCase):
    """Check the file, its names and where it is used."""

    def setUp(self) -> None:
        """Write a custom analysis file.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.path_str = os.path.join(
            folder.name, "CustomAnalysisAndCriteria_a.mat")
        self.definition_tuple = (
            AnalysisDefinition("Bode mid", "Bode", 0.5, 20.0),
            AnalysisDefinition("Poles map up to 0.5", "Poles map", 0.0, 0.5),
            AnalysisDefinition("Pole-zero map all", "Pole-zero map"))
        write_custom_analyses(self.path_str, self.definition_tuple)

    def elements(self, *name_tuple: str) -> tuple:
        """Return elements of the system BL.

        Inputs:
            name_tuple: the names of their analyses.
        Outputs: the elements.
        """
        return add_elements((), "/x/a.m", ["BL"], name_tuple, self.path_str)

    @covers("LLFR-00540", "LLFR-00541", "LLFR-00535")
    def test_the_file(self) -> None:
        """It comes back as it was, and a wrong one is refused.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(read_custom_analyses(self.path_str),
                         self.definition_tuple)
        title_list = list(TITLE_TUPLE)
        for row_list in (
                [title_list], [["a", "b", "c", "d"]],
                [title_list, ["Nichols a", "Nichols", 0.0, 1.0]],
                [title_list, ["Bode a", "Poles map", 0.0, 1.0]],
                [title_list, ["Bode a", "Bode", -1.0, 1.0]],
                [title_list, ["Bode a", "Bode", math.nan, 1.0]],
                [title_list, ["Bode a", "Bode", "0", 1.0]],
                [title_list, ["Bode a", "Bode", 2.0, 1.0]],
                [title_list, ["Bode a", "Bode", 0.0, 1.0],
                 ["Bode A", "Bode", 0.0, 2.0]]):
            with self.subTest(row_list=row_list):
                write_file(self.path_str, mat_file_bytes(
                    {CUSTOM_MATRIX_STR: row_list}))
                with self.assertRaises(FileProblem):
                    read_custom_analyses(self.path_str)
        with self.assertRaises(OSError):
            read_custom_analyses(self.path_str + "x")

    @covers("LLFR-00536", "LLFR-00537", "LLFR-00538", "LLFR-00539",
            "LLFR-00573", "LLFR-00574")
    def test_what_the_user_writes(self) -> None:
        """The names and frequencies, and what keeps them from a file.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(custom_name("Bode", "  up  to 5 "), "Bode up to 5")
        for text_str, value_rads in (
                ("0", 0.0), (" 0.12345 ", 0.12345), ("1e2", 100.0),
                ("Inf", math.inf), ("inf", math.inf), ("-1", None),
                ("-Inf", None), ("nan", None), ("", None), ("a", None),
                ("1e999", None)):
            self.assertEqual(frequency_from_text(text_str), value_rads)
        self.assertEqual([frequency_text(value_rads) for value_rads
                          in (0.0, 0.12345, math.inf)],
                         ["0", "0.12345", "Inf"])
        self.assertEqual(find_problems(self.definition_tuple), [])
        for definition in (AnalysisDefinition("Bode", "Bode"),
                           AnalysisDefinition("Bode " + "a" * 41, "Bode"),
                           AnalysisDefinition("Bode MID", "Bode"),
                           AnalysisDefinition("Bode a", "Bode", 2.0, 2.0)):
            problem_str, = find_problems([*self.definition_tuple,
                                          definition])
            self.assertIn("Row 4, Bode", problem_str)

    @covers("LLFR-00545", "LLFR-00544", "LLFR-00546")
    def test_the_custom_analyses_of_a_type(self) -> None:
        """They follow their originals, and a name is there only once.

        Inputs: none.
        Outputs: none.
        """
        loop, command = (SisoModel("BL", "broken loop"),
                         SisoModel("cmd", "command"))
        self.assertEqual(shared_analyses([loop], self.definition_tuple), (
            "Bode", "Nichols", "Poles map", "Pole-zero map", "Bode mid",
            "Poles map up to 0.5", "Pole-zero map all"))
        self.assertEqual(shared_analyses([command], self.definition_tuple), (
            "Step input", "Ramp input", "Poles map", "Pole-zero map",
            "Poles map up to 0.5", "Pole-zero map all"))
        element_tuple = self.elements("Bode", "Bode mid", "Poles map")
        self.assertEqual([element.custom_path_str
                          for element in element_tuple],
                         ["", self.path_str, ""])
        self.assertEqual(available_elements(
            element_tuple, "/x/a.m", (SisoModel("BL", "command"),)),
            element_tuple[2:])
        element_tuple = add_elements(element_tuple, "/x/a.m", ["BL"],
                                     ["Bode Mid"], "/other.mat")
        self.assertEqual(element_tuple[1], AnalysisElement(
            "/x/a.m", "BL", "Bode Mid", "/other.mat"))
        self.assertEqual(len(element_tuple), 3)

    @covers("LLFR-00543", "LLFR-00544")
    def test_the_session(self) -> None:
        """The session and the set hold the file, which can move.

        Inputs: none.
        Outputs: none.
        """
        element_tuple = self.elements("Bode", "Bode mid")
        session = Session(custom_path_str=self.path_str,
                          analysis_set_tuple=element_tuple,
                          case_tuple=(Case(FilterChoice("/m"),
                                           element_tuple),))
        saved_str = os.path.join(self.root_str, "a.plat")
        write_session(saved_str, session)
        self.assertEqual(read_session(saved_str), session)
        write_analysis_set(saved_str, element_tuple)
        self.assertEqual(read_analysis_set(saved_str), element_tuple)
        os.remove(self.path_str)
        missing_tuple = (self.path_str, CUSTOM_KIND_STR)
        self.assertEqual(missing_paths(session).count(missing_tuple), 1)
        moved_session = with_new_paths(session, {missing_tuple: "/new.mat"})
        self.assertEqual(moved_session.custom_path_str, "/new.mat")
        for moved_tuple in (moved_session.analysis_set_tuple,
                            moved_session.case_tuple[0].analysis_tuple):
            self.assertEqual([element.custom_path_str
                              for element in moved_tuple], ["", "/new.mat"])

    @covers("LLFR-00547", "LLFR-00548", "LLFR-00558", "LLFR-00559")
    def test_a_case_with_custom_analyses(self) -> None:
        """It uses the file as it is, and its results don't need it.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = write_results(self.root_str)
        patcher = passing_models()
        patcher.start()
        self.addCleanup(patcher.stop)
        case = Case(
            FilterChoice("/models",
                         os.path.join(self.root_str, "Index_i.mat")),
            self.elements("Poles map", *(
                definition.name_str
                for definition in self.definition_tuple)))
        # The only pole is at 1 rad/s, outside the new range too.
        changed_list = [*self.definition_tuple[:1], AnalysisDefinition(
            "Poles map up to 0.5", "Poles map", 0.0, 0.25),
            *self.definition_tuple[2:]]
        write_custom_analyses(self.path_str, changed_list)
        for _ in run_analyses(case, (matrix_str,),
                              ExecutionOptions(saves_plots_b=True,
                                               saves_data_b=True),
                              DATE_STR.replace("13h05", "14h05"), {}, {}):
            pass
        folder_str = os.path.dirname(matrix_str)
        name_list = os.listdir(folder_str)
        self.assertTrue(any(name_str.startswith("BL_Poles_map_up_to_0.5_")
                            for name_str in name_list), name_list)
        kpi_str, = [os.path.join(folder_str, name_str)
                    for name_str in name_list
                    if name_str.startswith("PartialKPIMatrix_")
                    and "14h05" in name_str]
        os.remove(self.path_str)
        result = read_case(kpi_str)
        self.assertEqual(result.analysis_dict(), {"BL": [
            AnalysisDefinition("Poles map", "Poles map"), *changed_list]})
        title_list = list(kpi_columns(result, {})[0])
        self.assertIn("BL, lowest damping", title_list)
        self.assertIn("BL, Poles map up to 0.5, lowest damping", title_list)
        self.assertIn("BL, Bode mid, gain margin (dB)", title_list)
        # The documents have the PNG files of these results.
        self.assertEqual([plot.title_str for plot in case_plots(result)[0]], [
            "BL, " + name_str for name_str in (
                "Poles map", "Bode mid", "Poles map up to 0.5",
                "Pole-zero map all")])
        self.assertEqual(case_plots(result)[1], 0)
        # Without the file, the case fails and says why.
        with self.assertRaisesRegex(FileProblem, "AndCriteria_a.mat"):
            element_definitions(case.analysis_tuple)
        write_custom_analyses(self.path_str, changed_list[:1])
        with self.assertRaisesRegex(FileProblem, "up to 0.5 any more"):
            next(run_analyses(case, (matrix_str,), ExecutionOptions(),
                              DATE_STR, {}, {}))
