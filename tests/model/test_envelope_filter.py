"""Tests of the envelope filter and its file (HLFR-00029 to 44)."""

import math
import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import sample_filter, write_cells
from tests.support import covers

from model.envelope_filter import (
    BLOCK_LIMITS_TUPLE, EMPTY_LIMITS_TUPLE, PASS_LIMITS_TUPLE,
    EnvelopeFilter)
from model.envelope_filter_file import (
    matrix_name, read_envelope_filter, reason_not_to_save,
    write_envelope_filter)
from model.files import FileProblem
from model.mat_cells import cell_rows, read_mat_file
from model.numbers import number_from_text, number_text


class EnvelopeFilterTest(unittest.TestCase):
    """Change a filter with two configuration variables."""

    def setUp(self) -> None:
        """Make the filter of the examples: flap 0, 10 and slat 0, 20.

        Inputs: none.
        Outputs: none.
        """
        self.filter = EnvelopeFilter()
        self.filter.set_configuration_variables(["flap", "slat"])
        self.filter.set_breakpoints("flap", [10.0, 0.0])
        self.filter.set_envelope_variables(["Alt", "Mach"])

    def fill_all(self) -> None:
        """Give limits to every configuration.

        Inputs: none.
        Outputs: none.
        """
        self.filter.set_breakpoints("slat", [0.0, 20.0])
        for configuration_tuple in self.filter.configurations():
            self.filter.fill(configuration_tuple, (1.0, 2.0))

    @covers("LLFR-00057", "LLFR-00063", "LLFR-00066")
    def test_all_the_combinations_are_in_the_menu(self) -> None:
        """The menu is empty until every variable has a breakpoint.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(self.filter.configurations(), [])
        self.filter.set_breakpoints("slat", [0.0, 20.0])
        self.assertEqual(
            [self.filter.text_of(configuration_tuple)
             for configuration_tuple in self.filter.configurations()],
            ["flap 0, slat 0", "flap 0, slat 20", "flap 10, slat 0",
             "flap 10, slat 20"])

    @covers("LLFR-00054", "LLFR-00055")
    def test_a_new_breakpoint_keeps_the_other_limits(self) -> None:
        """Old configurations keep their limits and new ones are empty.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        self.filter.set_breakpoints("flap", [0.0, 10.0, 10.0, 20.0])
        self.assertEqual(self.filter.breakpoint_dict["flap"],
                         [0.0, 10.0, 20.0])
        self.assertEqual(self.filter.limit_dict[(10.0, 20.0)]["Alt"],
                         (1.0, 2.0))
        self.assertEqual(self.filter.limit_dict[(20.0, 0.0)]["Alt"],
                         EMPTY_LIMITS_TUPLE)

    @covers("LLFR-00064", "LLFR-00065")
    def test_envelope_variables_add_and_remove_only_their_rows(self) -> None:
        """A new variable has an empty row; the others keep theirs.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        self.filter.set_envelope_variables(["Mach", "alpha"])
        for row_dict in self.filter.limit_dict.values():
            self.assertEqual(row_dict, {"Mach": (1.0, 2.0),
                                        "alpha": EMPTY_LIMITS_TUPLE})

    @covers("LLFR-00071")
    def test_new_configuration_variables_empty_the_limits(self) -> None:
        """The breakpoints of the variables that stay are kept.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        self.filter.set_configuration_variables(["flap"])
        self.assertEqual(self.filter.breakpoint_dict, {"flap": [0.0, 10.0]})
        self.assertFalse(self.filter.has_limits())

    @covers("LLFR-00073", "LLFR-00074", "LLFR-00077")
    def test_pass_block_and_copy(self) -> None:
        """The three actions fill whole configurations.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        self.filter.fill((0.0, 0.0), PASS_LIMITS_TUPLE)
        self.filter.fill((0.0, 20.0), BLOCK_LIMITS_TUPLE)
        self.filter.copy_limits((0.0, 0.0), (10.0, 0.0))
        limit_dict = self.filter.limit_dict
        self.assertEqual(limit_dict[(10.0, 0.0)],
                         {"Alt": (-math.inf, math.inf),
                          "Mach": (-math.inf, math.inf)})
        self.assertEqual(limit_dict[(0.0, 20.0)]["Alt"],
                         (math.inf, -math.inf))
        self.assertEqual(limit_dict[(10.0, 20.0)]["Alt"], (1.0, 2.0))
        limit_dict[(10.0, 0.0)]["Alt"] = (5.0, 6.0)
        self.assertEqual(limit_dict[(0.0, 0.0)]["Alt"], PASS_LIMITS_TUPLE)

    @covers("LLFR-00119", "LLFR-00120")
    def test_the_values_that_pass(self) -> None:
        """A value equal to a limit passes; an unknown configuration not.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        for value_list, expected_b in (([1.0, 2.0], True),
                                       ([0.999, 2.0], False),
                                       ([1.0, 2.001], False)):
            self.assertEqual(self.filter.passes((0.0, 0.0), value_list),
                             expected_b)
        self.assertFalse(self.filter.passes((5.0, 0.0), [1.0, 1.0]))
        self.filter.fill((0.0, 0.0), BLOCK_LIMITS_TUPLE)
        self.assertFalse(self.filter.passes((0.0, 0.0), [1.0, 1.0]))

    @covers("LLFR-00161", "LLFR-00162")
    def test_the_reasons_of_a_rejection(self) -> None:
        """Each wrong value is named, or the configuration as a whole.

        Inputs: none.
        Outputs: none.
        """
        self.fill_all()
        reasons = self.filter.rejection_reasons
        self.assertEqual(reasons((0.0, 0.0), [1.0, 2.0]), [])
        self.assertEqual(reasons((0.0, 0.0), [0.999, 2.5]),
                         ["Alt is 0.999, below the minimum of 1.",
                          "Mach is 2.5, above the maximum of 2."])
        reason_str, = reasons((5.0, 0.0), [1.0, 1.0])
        self.assertIn("doesn't have its configuration: flap 5, slat 0",
                      reason_str)
        self.filter.limit_dict[(0.0, 0.0)]["Alt"] = BLOCK_LIMITS_TUPLE
        self.assertEqual(reasons((0.0, 0.0), [1.0, 1.0]),
                         ["Alt is 1, and the filter blocks every value."])
        self.filter.fill((0.0, 0.0), BLOCK_LIMITS_TUPLE)
        reason_str, = reasons((0.0, 0.0), [1.0, 1.0])
        self.assertIn("blocks all the models", reason_str)

    @covers("LLFR-00052", "LLFR-00053", "LLFR-00068", "LLFR-00069",
            "LLFR-00078")
    def test_the_texts_that_are_numbers(self) -> None:
        """Numbers are rounded; Inf counts only for a limit.

        Inputs: none.
        Outputs: none.
        """
        for text_str, expected in (
                ("1.23456", 1.235), (" -2.5 ", -2.5), ("1e3", 1000.0),
                (".5", 0.5), ("inf", math.inf), ("-INF", -math.inf),
                ("nan", None), ("", None), ("1,5", None), ("abc", None),
                ("1_0", None), ("infinity", None), ("1e999", None)):
            with self.subTest(text=text_str):
                self.assertEqual(number_from_text(text_str, True), expected)
        self.assertIsNone(number_from_text("Inf"))
        self.assertEqual([number_text(value_f) for value_f in (
            10.0, -0.125, math.inf, -math.inf, None, 30000.0)],
            ["10", "-0.125", "Inf", "-Inf", "", "30000"])


class EnvelopeFilterFileTest(unittest.TestCase):
    """Write filters in a temporary folder and read them back."""

    def setUp(self) -> None:
        """Make the folder and the path of the file.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(folder.name, "EnvFilter_a.mat")

    @covers("LLFR-00084", "LLFR-00085", "LLFR-00086", "LLFR-00087")
    def test_the_names_of_the_configurations(self) -> None:
        """The names follow the rules of the values and of MATLAB.

        Inputs: none.
        Outputs: none.
        """
        for name_list, value_tuple, expected_str in (
                (["flap", "slat"], (10.0, 20.0), "flap10_slat20"),
                (["a"], (2.5,), "a2p5"), (["a"], (-2.5,), "a2n5"),
                (["a"], (-10.0,), "a10n0"), (["a"], (0.0,), "a0"),
                (["Flap pos (deg)"], (1.0,), "Flappos_deg_1"),
                (["1st"], (1.0,), "x1st1"), (["_a"], (1.0,), "x_a1"),
                (["ação"], (1.0,), "a__o1")):
            with self.subTest(name=expected_str):
                self.assertEqual(matrix_name(name_list, value_tuple),
                                 expected_str)

    @covers("LLFR-00044", "LLFR-00090", "LLFR-00091", "LLFR-00092")
    def test_the_file_holds_the_filter(self) -> None:
        """The matrices have the agreed form, and give the filter back.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = sample_filter([0.0, 2.5], (0.1, math.inf))
        envelope_filter.set_envelope_variables(["Mach", "Alt"])
        for row_dict in envelope_filter.limit_dict.values():
            row_dict["Mach"] = BLOCK_LIMITS_TUPLE
        write_envelope_filter(self.path_str, envelope_filter)
        content_dict = read_mat_file(self.path_str)
        self.assertEqual({name_str: cell_rows(value) for name_str, value
                          in content_dict.items()}, {
            "configurations": [["configuration", "flap"], ["flap0", 0.0],
                               ["flap2p5", 2.5]],
            "flap0": [["Mach", math.inf, -math.inf],
                      ["Alt", 0.1, math.inf]],
            "flap2p5": [["Mach", math.inf, -math.inf],
                        ["Alt", 0.1, math.inf]]})
        read_filter, name_dict = read_envelope_filter(self.path_str)
        self.assertEqual(read_filter, envelope_filter)
        self.assertEqual(name_dict, {(0.0,): "flap0", (2.5,): "flap2p5"})

    @covers("LLFR-00050", "LLFR-00058", "LLFR-00082", "LLFR-00083")
    def test_what_keeps_a_filter_from_being_saved(self) -> None:
        """The message names what is missing or wrong.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = EnvelopeFilter()
        self.assertIn("configuration variable",
                      reason_not_to_save(envelope_filter))
        envelope_filter.set_configuration_variables(["flap"])
        self.assertIn("flight envelope variable",
                      reason_not_to_save(envelope_filter))
        envelope_filter.set_envelope_variables(["Alt"])
        self.assertIn("no breakpoint: flap",
                      reason_not_to_save(envelope_filter))
        envelope_filter.set_breakpoints("flap", [0.0, 10.0])
        envelope_filter.fill((0.0,), (1.0, 2.0))
        for limits_tuple in ((None, None), (1.0, None), (2.0, 1.0),
                             (1.0, 1.0), (math.inf, math.inf)):
            with self.subTest(limits=limits_tuple):
                envelope_filter.fill((10.0,), limits_tuple)
                reason_str = reason_not_to_save(envelope_filter)
                self.assertIn("flap 10: Alt", reason_str)
                self.assertNotIn("flap 0:", reason_str)
        for limits_tuple in (BLOCK_LIMITS_TUPLE, PASS_LIMITS_TUPLE,
                             (1.0, 2.0)):
            envelope_filter.fill((10.0,), limits_tuple)
            self.assertEqual(reason_not_to_save(envelope_filter), "")

    @covers("LLFR-00088", "LLFR-00089")
    def test_names_that_matlab_can_not_use(self) -> None:
        """Equal names and names of more than 63 characters are refused.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = EnvelopeFilter()
        envelope_filter.set_configuration_variables(["a", "a_1"])
        envelope_filter.set_envelope_variables(["Alt"])
        envelope_filter.set_breakpoints("a", [1.0])
        envelope_filter.set_breakpoints("a_1", [1.0])
        envelope_filter.fill((1.0, 1.0), (1.0, 2.0))
        self.assertEqual(reason_not_to_save(envelope_filter), "")
        for name_str, length_i in (("b" * 62, 63), ("b" * 63, 64)):
            long_filter = sample_filter([1.0], (1.0, 2.0),
                                        configuration_str=name_str)
            self.assertEqual("63" in reason_not_to_save(long_filter),
                             length_i > 63)
        # Two values give the same name only through the names of the
        # variables, so the equal names are forced here.
        from unittest import mock
        two_filter = sample_filter([1.0, 2.0], (1.0, 2.0))
        with mock.patch("model.envelope_filter_file.matrix_name",
                        return_value="same"):
            self.assertIn("same name", reason_not_to_save(two_filter))

    @covers("LLFR-00116", "LLFR-00135")
    def test_files_that_are_not_envelope_filters(self) -> None:
        """Each part of the format is checked.

        Inputs: none.
        Outputs: none.
        """
        good_dict = {"configurations": [["configuration", "flap"],
                                        ["flap0", 0.0], ["flap1", 1.0]],
                     "flap0": [["Alt", 1.0, 2.0]],
                     "flap1": [["Alt", 1.0, 2.0]]}
        write_cells(self.path_str, good_dict)
        read_envelope_filter(self.path_str)
        for change_dict in (
                {"configurations": [["configuration", "flap"]]},
                {"configurations": [["configuration", "flap"],
                                    ["flap0", "x"]]},
                {"configurations": [["configuration", "flap"],
                                    ["flap0", 0.0], ["flap1", 0.0]]},
                {"configurations": [["configuration", "flap", "slat"],
                                    ["flap0", 0.0, 1.0],
                                    ["flap1", 1.0, 0.0]]},
                {"configurations": [["configuration", "flap"],
                                    ["flap0", 0.0], ["lost", 1.0]]},
                {"configurations": [["configuration", "flap"],
                                    ["flap0", 0.0], ["flap0", 1.0]]},
                {"flap1": [["Mach", 1.0, 2.0]]},
                {"flap1": [["Alt", 1.0]]},
                {"flap1": [["Alt", math.nan, 2.0]]},
                {"flap0": [["flap", 1.0, 2.0]],
                 "flap1": [["flap", 1.0, 2.0]]}):
            with self.subTest(change=change_dict):
                write_cells(self.path_str, {**good_dict, **change_dict})
                with self.assertRaises(FileProblem):
                    read_envelope_filter(self.path_str)

    @covers("LLFR-00116")
    def test_a_file_never_forms_more_combinations_than_rows(self) -> None:
        """A list of only some combinations is refused at once.

        Inputs: none.
        Outputs: none.
        """
        row_list = [[f"x{row_i}"] + [float(row_i)] * 4
                    for row_i in range(116)]
        write_cells(self.path_str, {"configurations": [
            ["configuration", "a", "b", "c", "d"], *row_list]})
        with mock.patch.object(EnvelopeFilter, "set_breakpoints") as change:
            with self.assertRaises(FileProblem):
                read_envelope_filter(self.path_str)
        change.assert_not_called()

    @covers("LLFR-00067")
    def test_no_number_is_shown_as_minus_zero(self) -> None:
        """A small negative value rounds to 0.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(number_text(-0.0004), "0")
        self.assertEqual(number_text(-0.0006), "-0.001")


if __name__ == "__main__":
    unittest.main()
