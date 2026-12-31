"""Tests of the envelope filter creation (HLFR-00020 to 44)."""

import math
import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import write_sample_filter, write_sample_index
from tests.support import REPOSITORY_ROOT_STR, covers

from controller.envelope_controller import EnvelopeController
from model.envelope_filter import EnvelopeFilter
from model.envelope_filter_file import read_envelope_filter


class EnvelopeControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Choose an index with the variables flap, slat, Alt and Mach.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.view = mock.Mock()
        self.file_saved = mock.Mock()
        self.controller = EnvelopeController(self.view, self.file_saved)
        self.choose_index("Index_a.mat", ["flap", "slat", "Alt", "Mach"])

    def choose_index(self, name_str: str, variable_list: list) -> None:
        """Write an index with two models and choose it.

        Inputs:
            name_str: the name of its file.
            variable_list: its variables; the values are 0 and 10.
        Outputs: none.
        """
        self.view.ask_index.return_value = write_sample_index(
            os.path.join(self.root_str, name_str),
            {"plm_a.mat": [0.0] * len(variable_list),
             "plm_b.mat": [10.0004] * len(variable_list)}, variable_list)
        self.controller.choose_index()

    def make_filter(self) -> EnvelopeFilter:
        """Make a filter with flap 0 and 10 and limits for Alt.

        Inputs: none.
        Outputs: the filter of the controller.
        """
        self.controller.add_configuration_variables(["flap"])
        self.controller.autofill_breakpoints("flap")
        self.controller.set_envelope_variables(["Alt"])
        self.controller.set_limit("Alt", 0, "1")
        self.controller.set_limit("Alt", 1, "2")
        return self.controller.envelope_filter

    def choose_image(self, name_str: str) -> None:
        """Choose a sample figure as the first image of flap 10.

        Inputs:
            name_str: its name without `.fig`.
        Outputs: none.
        """
        self.view.ask_image.return_value = os.path.join(
            REPOSITORY_ROOT_STR, "tests", "figures", f"{name_str}.fig")
        self.controller.choose_image((10.0,), 0)

    @covers("LLFR-00824", "LLFR-00825", "LLFR-00840")
    def test_the_images_of_a_configuration(self) -> None:
        """Another image keeps the variables, and a bad one changes nothing.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = self.make_filter()
        self.choose_image("env_eas_alt")
        self.controller.set_image_variable((10.0,), 0, 0, "Mach")
        self.controller.set_image_variable((10.0,), 0, 1, "Alt")
        self.choose_image("contour")
        image = envelope_filter.images_of((10.0,))[0]
        self.assertEqual((image.name_str, image.variable_tuple),
                         ("contour.fig", ("Mach", "Alt")))
        self.choose_image("surf")
        self.view.show_file_problem.assert_called_once()
        self.view.ask_image.return_value = ""
        self.controller.choose_image((10.0,), 0)
        self.assertIs(envelope_filter.images_of((10.0,))[0], image)
        self.controller.remove_image((10.0,), 0)
        self.assertEqual(envelope_filter.image_dict, {})

    @covers("LLFR-00826", "LLFR-00836", "LLFR-00837")
    def test_what_the_preview_needs(self) -> None:
        """The message says what is missing, and then the preview opens.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.choose_image("env_eas_alt")

        def reason() -> str:
            """Try the preview and return the reason of the problem.

            Inputs: none.
            Outputs: the text of the message.
            """
            self.view.show_problem.reset_mock()
            self.controller.preview_images((10.0,))
            self.view.show_preview.assert_not_called()
            return self.view.show_problem.call_args.args[1]

        self.assertIn("env_eas_alt.fig", reason())
        self.controller.set_image_variable((10.0,), 0, 0, "Mach")
        self.controller.set_image_variable((10.0,), 0, 1, "other")
        self.assertIn("other", reason())
        index, self.controller.index = self.controller.index, None
        self.assertIn("index", reason())
        self.assertFalse(self.controller.can_choose_variable())
        self.controller.index = index
        self.assertTrue(self.controller.can_choose_variable())
        self.controller.set_image_variable((10.0,), 0, 1, "Alt")
        self.controller.preview_images((10.0,))
        title_str, preview_list = self.view.show_preview.call_args.args
        self.assertEqual(title_str, "Preview of flap 10")
        # The two models have one of flap 10, at Mach 10: outside.
        self.assertIn("0 of 1 linear models shown, 1 outside",
                      preview_list[0].text_str)

    @covers("LLFR-00827")
    def test_the_images_are_asked_about(self) -> None:
        """A change of the configuration variables asks before it clears.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_configuration_variables(["flap"])
        self.controller.autofill_breakpoints("flap")
        self.choose_image("env_eas_alt")
        self.view.confirm.return_value = False
        self.controller.add_configuration_variables(["slat"])
        self.view.confirm.assert_called_once()
        self.assertTrue(self.controller.envelope_filter.image_dict)

    @covers("LLFR-00046", "LLFR-00049")
    def test_the_available_variables(self) -> None:
        """A variable is in one list at most, and comes back.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.assertEqual(self.controller.available_variables(),
                         ["slat", "Mach"])
        self.controller.set_envelope_variables([])
        self.assertEqual(self.controller.available_variables(),
                         ["slat", "Alt", "Mach"])

    @covers("LLFR-00071", "LLFR-00072", "LLFR-00153")
    def test_variables_are_moved_between_the_lists(self) -> None:
        """A cancel keeps both lists, and each variable stays in one.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()

        def lists() -> tuple:
            """Return the two lists of the filter.

            Inputs: none.
            Outputs: the configuration and the envelope variables.
            """
            envelope_filter = self.controller.envelope_filter
            return (list(envelope_filter.breakpoint_dict),
                    envelope_filter.envelope_list)

        self.controller.move_variables(["Mach"], "envelope")
        self.assertEqual(lists(), (["flap"], ["Alt", "Mach"]))
        self.view.confirm.assert_not_called()
        limit_dict = self.controller.envelope_filter.limit_dict
        self.assertEqual(limit_dict[(0.0,)]["Alt"], (1.0, 2.0))
        self.view.confirm.return_value = False
        self.controller.move_variables(["Alt"], "configuration")
        self.assertEqual(lists(), (["flap"], ["Alt", "Mach"]))
        self.view.confirm.return_value = True
        self.controller.move_variables(["Alt"], "configuration")
        self.assertEqual(lists(), (["flap", "Alt"], ["Mach"]))
        self.controller.move_variables(["flap"], "envelope")
        self.assertEqual(lists(), (["Alt"], ["Mach", "flap"]))
        self.controller.move_variables(["Alt"], "available")
        self.controller.move_variables(["flap"], "available")
        self.assertEqual(lists(), ([], ["Mach"]))
        self.assertEqual(self.controller.available_variables(),
                         ["flap", "slat", "Alt"])

    @covers("LLFR-00051", "LLFR-00052", "LLFR-00053", "LLFR-00054")
    def test_typed_breakpoints(self) -> None:
        """Numbers are rounded and kept once; other texts are refused.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_configuration_variables(["flap"])
        for text_str in ("10", "2.50049", "10.0001"):
            self.assertTrue(self.controller.add_breakpoint("flap", text_str))
        for text_str in ("x", "Inf", "nan"):
            self.assertFalse(self.controller.add_breakpoint("flap",
                                                            text_str))
        self.assertEqual(
            self.controller.envelope_filter.breakpoint_dict["flap"],
            [2.5, 10.0])
        self.assertEqual(self.view.show_problem.call_count, 3)

    @covers("LLFR-00055", "LLFR-00056")
    def test_removing_a_breakpoint_asks_first(self) -> None:
        """Only the configurations with the breakpoint are deleted.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.view.confirm.return_value = False
        self.controller.remove_breakpoints("flap", [10.0])
        self.assertEqual(len(self.controller.envelope_filter.limit_dict), 2)
        self.view.confirm.return_value = True
        self.controller.remove_breakpoints("flap", [10.0])
        self.assertEqual(self.controller.envelope_filter.limit_dict,
                         {(0.0,): {"Alt": (1.0, 2.0)}})

    @covers("LLFR-00059", "LLFR-00060", "LLFR-00061", "LLFR-00062")
    def test_the_autofill(self) -> None:
        """It replaces typed breakpoints only after a confirmation.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_configuration_variables(["flap"])
        self.controller.set_envelope_variables(["Alt"])
        self.controller.add_breakpoint("flap", "0")
        self.controller.add_breakpoint("flap", "5")
        self.controller.set_limit("Alt", 0, "1")
        self.view.confirm.return_value = False
        self.controller.autofill_breakpoints("flap")
        breakpoint_dict = self.controller.envelope_filter.breakpoint_dict
        self.assertEqual(breakpoint_dict["flap"], [0.0, 5.0])
        self.view.confirm.return_value = True
        self.controller.autofill_breakpoints("flap")
        self.assertEqual(breakpoint_dict["flap"], [0.0, 10.0])
        self.assertEqual(self.controller.envelope_filter.limit_dict,
                         {(0.0,): {"Alt": (1.0, None)},
                          (10.0,): {"Alt": (None, None)}})
        self.controller.index = None
        self.controller.add_breakpoint("flap", "7")
        self.controller.autofill_breakpoints("flap")
        self.assertEqual(breakpoint_dict["flap"], [0.0, 7.0, 10.0])

    @covers("LLFR-00136")
    def test_too_many_configurations(self) -> None:
        """2,000 configurations are accepted and one more isn't.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_configuration_variables(["flap"])
        self.assertTrue(self.controller.change_breakpoints(
            "flap", [float(value_i) for value_i in range(2000)]))
        self.assertFalse(self.controller.add_breakpoint("flap", "2000"))
        self.assertIn("2001", self.view.show_problem.call_args.args[1])

    @covers("LLFR-00136")
    def test_a_variable_without_breakpoints_hides_no_number(self) -> None:
        """Removing it, or an index without it, can't pass the limit.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_configuration_variables(["Mach", "flap", "slat"])
        for name_str in ("flap", "slat"):
            self.assertTrue(self.controller.change_breakpoints(
                name_str, [float(value_i) for value_i in range(50)]))
        old_filter = self.controller.envelope_filter.copy()
        self.controller.remove_configuration_variables(["Mach"])
        self.assertIn("2500", self.view.show_problem.call_args.args[1])
        old_index = self.controller.index
        self.choose_index("Index_b.mat", ["flap", "slat"])
        self.assertIs(self.controller.index, old_index)
        self.view.confirm.assert_not_called()
        self.assertEqual(self.controller.envelope_filter, old_filter)

    @covers("LLFR-00136")
    def test_a_file_with_too_many_configurations(self) -> None:
        """The window doesn't open it.

        Inputs: none.
        Outputs: none.
        """
        self.view.ask_filter_to_edit.return_value = write_sample_filter(
            os.path.join(self.root_str, "EnvFilter_big.mat"),
            [float(value_i) for value_i in range(2001)])
        self.controller.open_filter()
        self.assertIn("2001", self.view.show_problem.call_args.args[1])
        self.assertEqual(self.controller.envelope_filter, EnvelopeFilter())

    @covers("LLFR-00071", "LLFR-00072")
    def test_other_configuration_variables_clear_the_limits(self) -> None:
        """The user confirms first, and is asked only with limits.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = self.make_filter().copy()
        self.view.confirm.assert_not_called()
        self.view.confirm.return_value = False
        self.controller.add_configuration_variables(["slat"])
        self.assertEqual(self.controller.envelope_filter, envelope_filter)
        self.view.confirm.return_value = True
        self.controller.add_configuration_variables(["slat"])
        self.assertEqual(self.controller.envelope_filter.limit_dict, {})
        self.controller.remove_configuration_variables(["slat"])
        self.assertEqual(self.controller.envelope_filter.limit_dict,
                         {(0.0,): {"Alt": (None, None)},
                          (10.0,): {"Alt": (None, None)}})

    @covers("LLFR-00068", "LLFR-00069", "LLFR-00070", "LLFR-00078")
    def test_the_texts_of_the_limits(self) -> None:
        """Limits are rounded, and a wrong text empties the box.

        Inputs: none.
        Outputs: none.
        """
        row_dict = self.make_filter().limit_dict[(0.0,)]
        self.controller.set_limit("Alt", 0, "1.23456")
        self.controller.set_limit("Alt", 1, "inf")
        self.assertEqual(row_dict["Alt"], (1.235, math.inf))
        self.view.show_problem.assert_not_called()
        self.controller.set_limit("Alt", 1, "high")
        self.assertEqual(row_dict["Alt"], (1.235, None))
        self.view.show_problem.assert_called_once()

    @covers("LLFR-00073", "LLFR-00074", "LLFR-00075", "LLFR-00076",
            "LLFR-00077")
    def test_the_actions_on_a_configuration(self) -> None:
        """They change the configuration shown, or the chosen targets.

        Inputs: none.
        Outputs: none.
        """
        limit_dict = self.make_filter().limit_dict
        self.controller.show_configuration((10.0,))
        self.controller.block_all()
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (math.inf, -math.inf))
        self.controller.pass_all()
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (-math.inf, math.inf))
        self.controller.set_row_filter("Alt", True)
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (None, None))
        self.controller.set_row_filter("Alt", False)
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (-math.inf, math.inf))
        self.assertEqual(limit_dict[(0.0,)]["Alt"], (1.0, 2.0))
        self.view.ask_copy_source.return_value = None
        self.controller.copy_limits()
        self.assertEqual(self.view.ask_copy_source.call_args.args,
                         ("flap 10", ["flap 0"]))
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (-math.inf, math.inf))
        self.view.ask_copy_source.return_value = 0
        self.controller.copy_limits()
        self.assertEqual(limit_dict[(10.0,)]["Alt"], (1.0, 2.0))
        self.assertEqual(limit_dict[(0.0,)]["Alt"], (1.0, 2.0))

    @covers("LLFR-00080", "LLFR-00081", "LLFR-00082", "LLFR-00093")
    def test_saving(self) -> None:
        """Only a complete filter is saved, with the prefix of its file.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.assertFalse(self.controller.save_filter())
        self.assertIn("flap 10: Alt",
                      self.view.show_problem.call_args.args[1])
        self.view.ask_filter_to_save.assert_not_called()
        self.controller.show_configuration((10.0,))
        self.controller.pass_all()
        path_str = os.path.join(self.root_str, "EnvFilter_low.mat")
        self.view.ask_filter_to_save.return_value = os.path.join(
            self.root_str, "low.mat")
        self.assertTrue(self.controller.save_filter())
        self.assertEqual(read_envelope_filter(path_str)[0],
                         self.controller.envelope_filter)
        self.file_saved.assert_called_once_with(path_str)
        self.view.ask_replacement.return_value = False
        self.assertFalse(self.controller.save_filter())
        self.view.ask_replacement.assert_called_once_with(path_str)
        self.view.ask_filter_to_save.assert_called_with(path_str)

    @covers("LLFR-00013", "LLFR-00042")
    def test_unsaved_changes(self) -> None:
        """New and Open ask first; Cancel keeps the filter.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = self.make_filter().copy()
        for answer_str in ("cancel", "save"):
            # The filter is incomplete, so it can't be saved either.
            self.view.ask_unsaved_filter.return_value = answer_str
            self.controller.new_filter()
            self.controller.open_filter()
            self.assertEqual(self.controller.envelope_filter,
                             envelope_filter)
        self.view.ask_filter_to_edit.assert_not_called()
        self.view.ask_unsaved_filter.return_value = "discard"
        self.controller.new_filter()
        self.assertEqual(self.controller.envelope_filter, EnvelopeFilter())
        self.view.ask_unsaved_filter.reset_mock()
        self.assertTrue(self.controller.may_leave())
        self.view.ask_unsaved_filter.assert_not_called()

    @covers("LLFR-00043", "LLFR-00044", "LLFR-00045", "LLFR-00116")
    def test_an_opened_filter_can_be_edited_without_an_index(self) -> None:
        """Its limits and breakpoints change, and a wrong file doesn't.

        Inputs: none.
        Outputs: none.
        """
        self.controller.index = None
        path_str = write_sample_filter(
            os.path.join(self.root_str, "EnvFilter_a.mat"), [0.0, 5.0],
            (1.0, 2.0))
        self.view.ask_filter_to_edit.return_value = path_str
        self.controller.open_filter()
        self.assertTrue(self.controller.may_leave())
        self.controller.set_limit("Alt", 1, "3")
        self.controller.add_breakpoint("flap", "7")
        self.assertEqual(self.controller.envelope_filter.limit_dict,
                         {(0.0,): {"Alt": (1.0, 3.0)},
                          (5.0,): {"Alt": (1.0, 2.0)},
                          (7.0,): {"Alt": (None, None)}})
        self.view.ask_unsaved_filter.return_value = "discard"
        self.view.ask_filter_to_edit.return_value = os.path.join(
            self.root_str, "Index_a.mat")
        self.controller.open_filter()
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.controller.filter_path_str, path_str)

    @covers("LLFR-00047", "LLFR-00048")
    def test_another_index(self) -> None:
        """The filter stays, or loses what the index lacks if confirmed.

        Inputs: none.
        Outputs: none.
        """
        envelope_filter = self.make_filter().copy()
        self.choose_index("Index_b.mat", ["Alt", "flap"])
        self.assertEqual(self.controller.envelope_filter, envelope_filter)
        self.view.confirm.assert_not_called()
        self.view.confirm.return_value = False
        self.choose_index("Index_c.mat", ["flap", "Mach"])
        self.assertEqual(os.path.basename(self.controller.index_path_str),
                         "Index_b.mat")
        self.assertEqual(self.controller.envelope_filter, envelope_filter)
        self.view.confirm.return_value = True
        self.choose_index("Index_c.mat", ["flap", "Mach"])
        self.assertEqual(self.controller.envelope_filter.envelope_list, [])
        self.choose_index("Index_d.mat", ["Mach", "slat"])
        self.assertEqual(self.controller.envelope_filter.breakpoint_dict, {})

    @covers("LLFR-00048")
    def test_an_opened_filter_that_the_index_lacks(self) -> None:
        """Refusing the index leaves the filter whole, without an index.

        Inputs: none.
        Outputs: none.
        """
        self.view.ask_filter_to_edit.return_value = write_sample_filter(
            os.path.join(self.root_str, "EnvFilter_a.mat"), [0.0],
            envelope_str="mass")
        self.view.confirm.return_value = False
        self.controller.open_filter()
        self.assertIsNone(self.controller.index)
        self.assertEqual(self.controller.envelope_filter.envelope_list,
                         ["mass"])


if __name__ == "__main__":
    unittest.main()
