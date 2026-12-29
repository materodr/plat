"""Tests of the analyses of the SISO systems (HLFR-00121)."""

import math
import os
import tempfile
import unittest

import numpy as np
from matplotlib.figure import Figure

from tests.result_samples import passing_models
from tests.support import covers

from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import (
    ANALYSIS_NAME_TUPLE, AnalysisDefinition, AnalysisElement)
from model.analysis_manager import (
    AnalysisManager, SisoMatrix, read_siso_matrix, run_analyses)
from model.execution import Case
from model.files import FileProblem
from model.linear_system import SAMPLE_COUNT_I, LinearSystem
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.session import ExecutionOptions, FilterChoice

DATE_STR = "_Dec-27-2026_13h05"


def system_of(numerator_list: list, denominator_list: list) -> tuple:
    """Write a strictly proper transfer function as matrices.

    Inputs:
        numerator_list, denominator_list: the coefficients, with the
            highest power first; the denominator starts with 1.
    Outputs: a tuple (A, B, C, D).
    """
    count_i = len(denominator_list) - 1
    a_array = np.zeros((count_i, count_i))
    a_array[0] = -np.array(denominator_list[1:], dtype=float)
    a_array[1:, :-1] = np.eye(count_i - 1)
    c_array = np.zeros(count_i)
    c_array[count_i - len(numerator_list):] = numerator_list
    return a_array, np.eye(count_i)[:, :1], c_array[None, :], np.zeros((1, 1))


# 2 / (s (s + 1) (s + 2)), whose margins are known.
LOOP_TUPLE = system_of([2.0], [1.0, 3.0, 2.0, 0.0])
# A second order system of damping 0.5 and natural frequency 2 rad/s.
SECOND_ORDER_TUPLE = system_of([4.0], [1.0, 2.0, 4.0])
UNSTABLE_TUPLE = system_of([1.0], [1.0, -0.5])
FIRST_ORDER_TUPLE = system_of([0.5], [1.0, 1.0])


def kpis_of(name_str: str, matrix_tuple: tuple) -> list:
    """Run one analysis and take the values of its KPIs.

    Inputs:
        name_str: the name of the analysis.
        matrix_tuple: the matrices of the system.
    Outputs: the values.
    """
    analysis = ANALYSIS_CLASS_DICT[name_str]()
    response = analysis.get_response(LinearSystem(*matrix_tuple))
    return [value for _, value in analysis.extract_kpis(response)]


class AnalysesTest(unittest.TestCase):
    """Compare the analyses with systems whose answers are known."""

    @covers("LLFR-00355", "LLFR-00356")
    def test_one_class_for_each_analysis(self) -> None:
        """The same kind of response has the same method name.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(tuple(ANALYSIS_CLASS_DICT), ANALYSIS_NAME_TUPLE)
        self.assertEqual(len(set(ANALYSIS_CLASS_DICT.values())), 6)
        for method_str, name_tuple in {
                "get_frequency_response": ("Bode", "Nichols"),
                "get_time_response": ("Step input", "Ramp input"),
                "get_poles_and_zeros": ("Poles map", "Pole-zero map")
                }.items():
            for name_str, analysis_class in ANALYSIS_CLASS_DICT.items():
                self.assertEqual(hasattr(analysis_class, method_str),
                                 name_str in name_tuple)
                self.assertTrue(callable(analysis_class.extract_kpis))
                self.assertTrue(callable(analysis_class.plot))

    @covers("LLFR-00364", "LLFR-00366")
    def test_the_lowest_margins(self) -> None:
        """The margins are those of the theory.

        Inputs: none.
        Outputs: none.
        """
        for name_str in ("Bode", "Nichols"):
            kpi_list = kpis_of(name_str, LOOP_TUPLE)
            for value_f, expected_f in zip(kpi_list, (
                    20 * math.log10(3), math.sqrt(2), 32.613, 0.74937, 1)):
                self.assertAlmostEqual(value_f, expected_f, places=3)
        # With a tenth of the gain, the curve is far from the point.
        a_array, b_array, c_array, d_array = LOOP_TUPLE
        kpi_list = kpis_of("Bode", (a_array, b_array, c_array / 10, d_array))
        self.assertAlmostEqual(kpi_list[0], 20 * math.log10(30), places=6)
        self.assertEqual(kpi_list[4], 0)
        # With ten times the gain, the loop needs a lower one.
        kpi_list = kpis_of("Bode", (a_array, b_array, c_array * 10, d_array))
        self.assertAlmostEqual(kpi_list[0], -20 * math.log10(10 / 3),
                               places=6)
        self.assertLess(kpi_list[2], 0)

    @covers("LLFR-00365", "LLFR-00363")
    def test_margins_that_do_not_exist(self) -> None:
        """Without a crossing they are infinite; some analyses have none.

        Inputs: none.
        Outputs: none.
        """
        kpi_list = kpis_of("Nichols", FIRST_ORDER_TUPLE)
        self.assertEqual((kpi_list[0], kpi_list[2]), (math.inf, math.inf))
        self.assertTrue(math.isnan(kpi_list[1]) and math.isnan(kpi_list[3]))
        self.assertEqual(kpis_of("Ramp input", LOOP_TUPLE), [])

    @covers("LLFR-00367", "LLFR-00368", "LLFR-00369", "LLFR-00370")
    def test_the_step_kpis(self) -> None:
        """The overshoot, the time to double and the rise time.

        Inputs: none.
        Outputs: none.
        """
        overshoot_f, _, double_s, rise_s = kpis_of(
            "Step input", SECOND_ORDER_TUPLE)
        self.assertAlmostEqual(overshoot_f, 100 * math.exp(
            -math.pi * 0.5 / math.sqrt(0.75)), places=2)
        self.assertTrue(math.isnan(double_s))
        self.assertAlmostEqual(rise_s, 0.818788, places=4)
        self.assertAlmostEqual(kpis_of(
            "Step input", FIRST_ORDER_TUPLE)[3],
            math.log(9), places=4)
        overshoot_f, _, double_s, rise_s = kpis_of(
            "Step input", UNSTABLE_TUPLE)
        self.assertAlmostEqual(double_s, 2 * math.log(2))
        self.assertTrue(math.isnan(overshoot_f) and math.isnan(rise_s))
        # An integrator doesn't settle, and a derivative settles at zero.
        self.assertTrue(all(math.isnan(value) for value in kpis_of(
            "Step input", LOOP_TUPLE)))
        self.assertTrue(math.isnan(kpis_of("Step input", system_of(
            [1.0, 0.0], [1.0, 2.0, 4.0]))[3]))

    @covers("LLFR-00367", "LLFR-00368")
    def test_the_step_kpis_of_fast_and_slow_modes(self) -> None:
        """A slow mode hides neither the peak nor the rise.

        Inputs: none.
        Outputs: none.
        """
        # 95% of a mode of 4 rad/s and damping 0.2, 5% of a slow one.
        for slow_rads in (0.005, 0.001):
            a_array = np.array([[-1.6, -16.0, 0.0], [1.0, 0.0, 0.0],
                                [0.0, 0.0, -slow_rads]])
            overshoot_f, _, _, rise_s = kpis_of("Step input", (
                a_array, [1.0, 0.0, 1.0], [0.0, 15.2, 0.05 * slow_rads],
                0.0))
            self.assertAlmostEqual(overshoot_f, 45.04, delta=0.5)
            self.assertAlmostEqual(rise_s, 0.314, delta=0.005)

    @covers("LLFR-00368")
    def test_the_rise_time_of_equal_filters(self) -> None:
        """Four filters 1 / (s + 1) in series have one repeated pole.

        Inputs: none.
        Outputs: none.
        """
        a_array = np.diag([-1.0] * 4) + np.diag([1.0] * 3, 1)
        self.assertAlmostEqual(kpis_of("Step input", (
            a_array, [0.0, 0.0, 0.0, 1.0], [1.0, 0.0, 0.0, 0.0], 0.0))[3],
            4.936, places=2)

    @covers("LLFR-00367", "LLFR-00368")
    def test_equal_fast_filters_with_a_slow_mode(self) -> None:
        """Two filters 20 / (s + 20) in series are seen too.

        Inputs: none.
        Outputs: none.
        """
        a_array = np.array([[-20.0, 20.0, 0.0], [0.0, -20.0, 0.0],
                            [0.0, 0.0, -0.001]])
        self.assertAlmostEqual(kpis_of("Step input", (
            a_array, [0.0, 20.0, 0.001], [0.95, 0.0, 0.05], 0.0))[3],
            0.2066, delta=0.003)

    @covers("LLFR-00364")
    def test_the_margins_at_special_frequencies(self) -> None:
        """One at zero frequency and one exactly at a sample.

        Inputs: none.
        Outputs: none.
        """
        # 2 / (s - 1): half of the gain takes the pole to zero.
        self.assertAlmostEqual(
            kpis_of("Bode", system_of([2.0], [1.0, -1.0]))[0],
            -20 * math.log10(2), places=3)
        self.assertAlmostEqual(
            kpis_of("Bode", system_of([1.0], [1.0, 0.0]))[3], 1.0, places=6)

    @covers("LLFR-00352", "LLFR-00373")
    def test_unusual_systems(self) -> None:
        """A gain, a mode without damping and wrong matrices.

        Inputs: none.
        Outputs: none.
        """
        empty_array = np.zeros((0, 0))
        gain = LinearSystem(empty_array, empty_array, empty_array, 3.0)
        self.assertEqual(gain.time_response(False).value_array[-1], 3.0)
        self.assertAlmostEqual(gain.frequency_response().gain_array[0],
                               20 * math.log10(3))
        # Its pole is exactly at one of the frequencies.
        oscillator = LinearSystem(*system_of([1.0], [1.0, 0.0, 1.0]))
        response = oscillator.frequency_response()
        self.assertTrue(np.isfinite(response.gain_array).all())
        for system in (gain, oscillator, LinearSystem(*LOOP_TUPLE)):
            frequency_array = system.frequency_response().frequency_array
            self.assertEqual(frequency_array.size, SAMPLE_COUNT_I)
            self.assertTrue((np.diff(frequency_array) > 0).all())
            self.assertEqual(system.time_response(True).time_array.size,
                             SAMPLE_COUNT_I)
        for matrix_tuple in ((np.eye(2), np.ones(3), np.ones(2), 0.0),
                             ([[math.nan]], [1.0], [1.0], 0.0)):
            with self.assertRaises(ValueError):
                LinearSystem(*matrix_tuple)

    @covers("LLFR-00379")
    def test_the_poles_and_zeros(self) -> None:
        """The zeros at infinity aren't shown.

        Inputs: none.
        Outputs: none.
        """
        system = LinearSystem(*system_of([1.0, 5.0], [1.0, 3.0, 2.0, 0.0]))
        places = ANALYSIS_CLASS_DICT["Pole-zero map"]().get_poles_and_zeros(
            system)
        np.testing.assert_allclose(np.sort(places.pole_array.real),
                                   [-2.0, -1.0, 0.0], atol=1e-9)
        np.testing.assert_allclose(places.zero_array, [-5.0])


class PlotsTest(unittest.TestCase):
    """Look at what the plots hold."""

    def plot(self, name_str: str, *matrix_tuple):
        """Make a plot.

        Inputs:
            name_str: the name of the analysis.
            matrix_tuple: the matrices of each linear model.
        Outputs: the matplotlib Figure.
        """
        analysis = ANALYSIS_CLASS_DICT[name_str]()
        figure = Figure()
        analysis.plot(figure, [
            analysis.get_response(LinearSystem(*matrices))
            for matrices in matrix_tuple], "a_name")
        return figure

    @covers("LLFR-00375")
    def test_bode(self) -> None:
        """The gain is above the phase, over the same frequencies.

        Inputs: none.
        Outputs: none.
        """
        gain_axes, phase_axes = self.plot(
            "Bode", LOOP_TUPLE, FIRST_ORDER_TUPLE).axes
        self.assertEqual(gain_axes.get_ylabel(), "Magnitude (dB)")
        self.assertEqual(phase_axes.get_ylabel(), "Phase (deg)")
        self.assertEqual(phase_axes.get_xlabel(), "Frequency (rad/s)")
        self.assertEqual(phase_axes.get_xscale(), "log")
        self.assertEqual(gain_axes.get_xlim(), phase_axes.get_xlim())
        self.assertEqual(len(gain_axes.lines), 2)

    @covers("LLFR-00376", "LLFR-00377", "LLFR-00378")
    def test_nichols(self) -> None:
        """The diamond is around the critical point.

        Inputs: none.
        Outputs: none.
        """
        axes, = self.plot("Nichols", LOOP_TUPLE).axes
        self.assertEqual(axes.get_ylim(), (-40.0, 40.0))
        # The curve, the points and the lines of the closed loop.
        self.assertGreater(len(axes.lines), 25)
        self.assertEqual(len([
            line for line in axes.lines
            if list(line.get_xdata()) == [-225, -180, -135, -180, -225]
            and list(line.get_ydata()) == [0, 6, 0, -6, 0]]), 1)

    @covers("LLFR-00381")
    def test_time_plots(self) -> None:
        """The ramp shows its input, and all the curves end together.

        Inputs: none.
        Outputs: none.
        """
        axes, = self.plot("Ramp input", SECOND_ORDER_TUPLE,
                          FIRST_ORDER_TUPLE).axes
        input_line = axes.lines[0]
        self.assertEqual(list(input_line.get_xdata()),
                         list(input_line.get_ydata()))
        self.assertEqual(len({line.get_xdata()[-1]
                              for line in axes.lines}), 1)
        axes, = self.plot("Step input", UNSTABLE_TUPLE,
                          SECOND_ORDER_TUPLE).axes
        self.assertEqual(axes.get_ylabel(), "Amplitude")

    @covers("LLFR-00379", "LLFR-00380")
    def test_maps(self) -> None:
        """Only the pole-zero map has circles.

        Inputs: none.
        Outputs: none.
        """
        for name_str, expected_set in (("Poles map", {"x"}),
                                       ("Pole-zero map", {"x", "o"})):
            axes, = self.plot(name_str, LOOP_TUPLE).axes
            self.assertEqual({line.get_marker() for line in axes.lines}
                             - {"None"}, expected_set)
            # The lines of damping and of natural frequency.
            self.assertGreater(len(axes.lines), 20)

    @covers("LLFR-00552", "LLFR-00658", "LLFR-00659")
    def test_the_axes_of_a_custom_map(self) -> None:
        """They reach the largest frequency, in the same numbers.

        Inputs: none.
        Outputs: none.
        """
        # The poles are at -0.2 and -3, so at 0.2 and 3 rad/s.
        system = LinearSystem(*map(np.array, system_of(
            [1.0], [1.0, 3.2, 0.6])))
        for maximum_rads, pole_list in ((0.79, [-0.2]), (0.1, []),
                                        (3.0, [-0.2, -3.0]),
                                        (math.inf, [-0.2, -3.0])):
            analysis = ANALYSIS_CLASS_DICT["Poles map"](
                "Poles map a", 0.0, maximum_rads)
            response = analysis.get_response(system)
            np.testing.assert_allclose(
                sorted(response.pole_array.real), sorted(pole_list))
            figure = Figure()
            analysis.plot(figure, [response], "BL")
            left_f, right_f = figure.axes[0].get_xlim()
            bottom_f, top_f = figure.axes[0].get_ylim()
            with self.subTest(maximum_rads=maximum_rads):
                if maximum_rads < math.inf:
                    for limit_f in (-left_f, -bottom_f, top_f):
                        self.assertGreaterEqual(limit_f, maximum_rads)
                        self.assertLess(limit_f, 1.1 * maximum_rads)
                    self.assertTrue(0 < right_f < 0.2 * maximum_rads)
                else:
                    self.assertTrue(-4.0 < left_f < -3.0)


class AnalysisManagerTest(unittest.TestCase):
    """Run the analyses of a whole SISO matrix."""

    def setUp(self) -> None:
        """Write a SISO matrix file with two models and two systems.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.path_str = os.path.join(folder.name, "Siso_Matrix_one.mat")
        patcher = passing_models(["plm_a.1.mat", "plm_b.mat"])
        self.models_mock = patcher.start()
        self.addCleanup(patcher.stop)
        with open(self.path_str, "wb") as matrix_file:
            matrix_file.write(mat_file_bytes({
                "a_b_c_d_matrix": [
                    ["model", "BL", "cmd"],
                    ["plm_a.1.mat", [list(LOOP_TUPLE)],
                     [list(SECOND_ORDER_TUPLE)]],
                    ["plm_b.mat", [list(LOOP_TUPLE)],
                     [list(UNSTABLE_TUPLE)]]],
                "siso_types": [["BL", "broken loop"], ["cmd", "command"]]}))

    @covers("LLFR-00351", "LLFR-00357", "LLFR-00361", "LLFR-00362",
            "LLFR-00363", "LLFR-00384")
    def test_the_partial_kpi_matrix(self) -> None:
        """It has only the analyses that were chosen for each system.

        Inputs: none.
        Outputs: none.
        """
        siso_matrix = read_siso_matrix(self.path_str)
        self.assertIsInstance(siso_matrix, SisoMatrix)
        row_list = AnalysisManager(siso_matrix, {
            siso_str: [AnalysisDefinition(name_str, name_str)
                       for name_str in name_tuple]
            for siso_str, name_tuple in (
                ("BL", ("Nichols", "Pole-zero map")),
                ("cmd", ("Step input", "Ramp input")))}).run_all()
        self.assertEqual(row_list[0], [
            "model", "BL_Nichols", "BL_Pole_zero_map", "cmd_Step_input",
            "cmd_Ramp_input"])
        self.assertEqual([row[0] for row in row_list[1:]],
                         ["plm_a.1.mat", "plm_b.mat"])
        self.assertEqual(row_list[1][4], "no KPIs")
        self.assertEqual(row_list[1][2][0], ["pole position", "-1"])
        self.assertEqual([kpi_list[0] for kpi_list in row_list[1][1]], [
            "gain margin (dB)", "gain margin frequency (rad/s)",
            "phase margin (deg)", "phase margin frequency (rad/s)",
            "inside the diamond"])
        self.assertAlmostEqual(row_list[2][3][2][1], 2 * math.log(2))

    @covers("LLFR-00358", "LLFR-00359", "LLFR-00360", "LLFR-00371",
            "LLFR-00372", "LLFR-00373", "LLFR-00374")
    def test_the_files_of_the_results(self) -> None:
        """They are beside the SISO matrix, with their names.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice("/m"), tuple(
            AnalysisElement("/x/a.m", *pair_tuple) for pair_tuple in (
                ("BL", "Bode"), ("cmd", "Step input"), ("BL", "Poles map"))))
        self.assertEqual(list(run_analyses(
            case, (self.path_str,), ExecutionOptions(True, True),
            DATE_STR, {}, {})), [1, 2])
        self.assertEqual(sorted(os.listdir(self.folder_str)), [
            f"AnalysisData_one{DATE_STR}.mat", f"BL_Bode{DATE_STR}.png",
            f"BL_Poles_map{DATE_STR}.png",
            f"PartialKPIMatrix_one{DATE_STR}.mat", "Siso_Matrix_one.mat",
            f"cmd_Step_input{DATE_STR}.png"])
        with open(os.path.join(self.folder_str, f"BL_Bode{DATE_STR}.png"),
                  "rb") as plot_file:
            self.assertTrue(plot_file.read().startswith(b"\x89PNG"))
        matrix_array = read_mat_file(os.path.join(
            self.folder_str, f"PartialKPIMatrix_one{DATE_STR}.mat"))[
                "partial_kpi_matrix"]
        self.assertEqual(matrix_array.shape, (3, 4))
        self.assertEqual(cell_rows(matrix_array[1, 1])[0][0],
                         "gain margin (dB)")
        signal_dict = read_mat_file(os.path.join(
            self.folder_str, f"AnalysisData_one{DATE_STR}.mat"))
        self.assertEqual(set(signal_dict), {
            f"{model_str}_{end_str}" for model_str in ("plm_a_1", "plm_b")
            for end_str in ("BL_Bode_frequency", "BL_Bode_gain",
                            "BL_Bode_phase", "cmd_Step_input_time",
                            "cmd_Step_input_value")})
        self.assertEqual({value.size for value in signal_dict.values()},
                         {SAMPLE_COUNT_I})

    @covers("LLFR-00301", "LLFR-00390")
    def test_the_files_of_the_options(self) -> None:
        """Only the ticked ones are saved, besides the KPIs.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice("/m"),
                    (AnalysisElement("/x/a.m", "BL", "Bode"),))
        always_list = [f"PartialKPIMatrix_one{DATE_STR}.mat",
                       "Siso_Matrix_one.mat"]
        for options, name_list in (
                (ExecutionOptions(saves_plots_b=False), []),
                (ExecutionOptions(saves_plots_b=False, saves_data_b=True),
                 [f"AnalysisData_one{DATE_STR}.mat"]),
                (ExecutionOptions(saves_plots_b=True),
                 [f"BL_Bode{DATE_STR}.png"])):
            list(run_analyses(case, (self.path_str,), options,
                              DATE_STR, {}, {}))
            self.assertEqual(sorted(os.listdir(self.folder_str)),
                             sorted(name_list + always_list))
            for name_str in name_list:
                os.remove(os.path.join(self.folder_str, name_str))

    @covers("LLFR-00374")
    def test_the_plots_of_several_managers(self) -> None:
        """The name of the manager tells the files apart.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice("/m"), tuple(
            AnalysisElement(path_str, "BL", "Bode")
            for path_str in ("/x/a.m", "/x/b.m")))
        self.assertEqual(
            list(run_analyses(
                case, (self.path_str,) * 2, ExecutionOptions(True),
                DATE_STR, {}, {})), [1, 2])
        self.assertEqual(sorted(
            name_str for name_str in os.listdir(self.folder_str)
            if name_str.endswith(".png")), [
                f"BL_Bode_a{DATE_STR}.png", f"BL_Bode_b{DATE_STR}.png"])

    @covers("LLFR-00669", "LLFR-00670", "LLFR-00429")
    def test_only_the_models_that_pass_now(self) -> None:
        """The others are left out, and a missing one fails the case.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice("/m"),
                    (AnalysisElement("/x/a.m", "BL", "Bode"),))
        self.models_mock.return_value = ["/m/sub/plm_b.mat"]
        written_dict = {}
        options = ExecutionOptions(True, True)
        list(run_analyses(case, (self.path_str,), options, DATE_STR, {},
                          written_dict))
        kpi_str = os.path.join(self.folder_str,
                               f"PartialKPIMatrix_one{DATE_STR}.mat")
        content_dict = read_mat_file(kpi_str)
        for name_str in ("partial_kpi_matrix", "subindex"):
            self.assertEqual(
                [row[0] for row in cell_rows(content_dict[name_str])],
                ["model", "plm_b.mat"])
        self.assertTrue(all(
            name_str.startswith("plm_b_") for name_str in read_mat_file(
                kpi_str.replace("PartialKPIMatrix", "AnalysisData"))))
        # Another case of this execution, one minute later.
        other_case = Case(FilterChoice("/other"), case.analysis_tuple)
        list(run_analyses(other_case, (self.path_str,), options,
                          DATE_STR.replace("13h05", "13h06"), {},
                          written_dict))
        self.assertTrue({
            "PartialKPIMatrix_one_2_Dec-27-2026_13h06.mat",
            "AnalysisData_one_2_Dec-27-2026_13h06.mat",
            "BL_Bode_2_Dec-27-2026_13h06.png"} <= set(
                os.listdir(self.folder_str)))
        for name_list in (["plm_b.mat", "plm_c.mat"], ["plm_b.mat"] * 2):
            self.models_mock.return_value = name_list
            with self.assertRaisesRegex(FileProblem, "lacks linear models"):
                list(run_analyses(case, (self.path_str,), options, DATE_STR,
                                  {}, {}))

    @covers("LLFR-00386", "LLFR-00353")
    def test_a_matrix_that_lacks_something(self) -> None:
        """A missing system or missing numbers say so.

        Inputs: none.
        Outputs: none.
        """
        bode = AnalysisDefinition("Bode", "Bode")
        with self.assertRaisesRegex(FileProblem, "isn't available"):
            AnalysisManager(read_siso_matrix(self.path_str),
                            {"cmd": [bode]}).run_all()
        with self.assertRaisesRegex(FileProblem, "system other"):
            AnalysisManager(read_siso_matrix(self.path_str),
                            {"other": [bode]}).run_all()
        with open(self.path_str, "wb") as matrix_file:
            matrix_file.write(mat_file_bytes({"siso_matrix": [["model"]]}))
        with self.assertRaisesRegex(FileProblem, "numbers"):
            read_siso_matrix(self.path_str)
