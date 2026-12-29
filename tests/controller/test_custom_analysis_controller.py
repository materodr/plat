"""Tests of the controllers of the custom analyses (HLFR-00173)."""

import dataclasses
import math
import os
import tempfile
import unittest
from unittest import mock

from tests.custom_samples import put_definitions, write_custom_analyses
from tests.support import covers

from controller.analysis_controller import AnalysisController
from controller.custom_analysis_controller import CustomAnalysisController
from controller.session_controller import SessionController
from model.analysis import AnalysisDefinition
from model.custom_analysis import (
    read_custom_analyses, read_custom_file)
from model.session import Session

BODE = AnalysisDefinition("Bode mid", "Bode", 0.5, 20.0)
POLES = AnalysisDefinition("Poles map up to 5", "Poles map", 0.0, 5.0)


class CustomAnalysisControllerTest(unittest.TestCase):
    """Create and edit custom analyses."""

    def setUp(self) -> None:
        """Create the controller with a view that answers for the user.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(
            folder.name, "CustomAnalysisAndCriteria_a.mat")
        self.view = mock.Mock()
        self.view.ask_custom_to_save.return_value = os.path.join(
            folder.name, "a.mat")
        self.file_saved = mock.Mock()
        self.controller = CustomAnalysisController(self.view,
                                                   self.file_saved)

    @covers("LLFR-00534", "LLFR-00535", "LLFR-00536", "LLFR-00537",
            "LLFR-00563")
    def test_the_rows(self) -> None:
        """They start without limits and take what the user writes.

        Inputs: none.
        Outputs: none.
        """
        controller = self.controller
        controller.add_analyses(["Bode", "Poles map", "Nichols"])
        controller.add_analyses(["Bode"])
        self.assertEqual(controller.definition_list, [
            AnalysisDefinition(name_str, name_str, 0.0, math.inf)
            for name_str in ("Bode", "Poles map", "Bode")])
        controller.set_text(0, " mid ")
        controller.set_frequency(0, 0, "0.5")
        controller.set_frequency(0, 1, "20")
        self.assertEqual(controller.definition_list[0], BODE)
        self.view.show_problem.assert_not_called()
        controller.set_frequency(0, 1, "-3")
        self.view.show_problem.assert_called_once()
        self.assertEqual(controller.definition_list[0], BODE)
        controller.remove_analyses([1, 2])
        self.assertEqual(controller.definition_list, [BODE])

    @covers("LLFR-00541", "LLFR-00542", "LLFR-00560", "LLFR-00561",
            "LLFR-00574", "LLFR-00576", "LLFR-00573")
    def test_the_file(self) -> None:
        """Its prefix, its replacement, its changes and its opening.

        Inputs: none.
        Outputs: none.
        """
        controller, view = self.controller, self.view
        put_definitions(controller, [
            AnalysisDefinition("Bode a", "Bode", 3.0, 2.0)])
        self.assertFalse(controller.save_file())
        view.show_problem.assert_called_once()
        self.assertIn("Row 1, Bode a", view.show_problem.call_args.args[1])
        put_definitions(controller, [BODE])
        self.assertTrue(controller.save_file())
        self.assertEqual(read_custom_analyses(self.path_str), (BODE,))
        self.assertEqual(controller.custom_path_str, self.path_str)
        self.file_saved.assert_called_once_with(self.path_str)
        self.assertTrue(controller.may_leave())
        put_definitions(controller, [BODE, POLES])
        view.ask_replacement.return_value = False
        self.assertFalse(controller.save_file())
        view.ask_unsaved_custom.return_value = "cancel"
        for action in (controller.new_file, controller.open_file,
                       lambda: controller.open_path("/other.mat")):
            action()
            self.assertEqual(controller.definition_list, [BODE, POLES])
        view.ask_unsaved_custom.reset_mock()
        controller.open_path(self.path_str)
        view.ask_unsaved_custom.assert_not_called()
        self.assertEqual(controller.definition_list, [BODE, POLES])
        view.ask_unsaved_custom.return_value = "discard"
        controller.open_path("/other.mat")
        view.show_file_problem.assert_called_once()
        view.ask_custom_to_edit.return_value = self.path_str
        controller.open_file()
        self.assertEqual(controller.definition_list, [BODE])
        controller.new_file()
        self.assertEqual((controller.definition_list,
                          controller.custom_path_str), ([], ""))

    @covers("LLFR-00604", "LLFR-00606", "LLFR-00607", "LLFR-00609",
            "LLFR-00615", "LLFR-00616", "LLFR-00611", "LLFR-00638")
    def test_the_criteria(self) -> None:
        """They follow their analyses, also those with another name.

        Inputs: none.
        Outputs: none.
        """
        controller, view = self.controller, self.view
        put_definitions(controller, [BODE, AnalysisDefinition(
            "Poles map", "Poles map")])
        self.assertEqual(
            [name_str for _, name_str in controller.available_criteria()],
            ["Bode, Nichols", "Step input", "Maps", "Bode mid"])
        key = controller.available_criteria()[-1][0]
        controller.add_criteria(["Maps", key])
        self.assertEqual(
            [name_str for _, name_str in controller.available_criteria()],
            ["Bode, Nichols", "Step input"])
        controller.set_text(1, "up to 5")
        controller.set_text(0, "slow")
        self.assertFalse(controller.save_file())
        self.assertIn("Bode slow, gain margin (dB): write",
                      view.show_problem.call_args.args[1])
        view.show_problem.reset_mock()
        for kpi_str in ("gain margin (dB)", "phase margin (deg)"):
            controller.set_limit(key, kpi_str, 0, "6")
            controller.set_limit(key, kpi_str, 1, "3")
        view.show_problem.assert_not_called()
        controller.set_limit(key, "gain margin (dB)", 0, "-6")
        view.show_problem.assert_called_once()
        controller.set_result(key, "gain margin (dB)", 0, "acceptable")
        controller.remove_criteria(["Maps"])
        controller.set_frequency(1, 1, "5")
        self.assertTrue(controller.save_file())
        content = read_custom_file(self.path_str)
        self.assertEqual(content, controller.content())
        self.assertEqual(
            [dataclasses.astuple(criterion)
             for criterion in content.criterion_tuple], [
                ("Bode slow", "gain margin (dB)", 6.0, 3.0, "acceptable",
                 "satisfactory", False),
                ("Bode slow", "phase margin (deg)", 6.0, 3.0,
                 "unacceptable", "satisfactory", False)])
        self.assertTrue(controller.may_leave())
        controller.new_file()
        view.ask_custom_to_edit.return_value = self.path_str
        controller.open_file()
        self.assertEqual(controller.content(), content)
        # An emptied box is an unsaved change.
        key = controller.key_list[0]
        controller.set_limit(key, "gain margin (dB)", 0, "")
        # LLFR-00638: skipped criteria can be saved without a value.
        self.assertFalse(controller.save_file())
        controller.set_skipped(key, "gain margin (dB)", True)
        self.assertTrue(controller.save_file())
        criterion = read_custom_file(self.path_str).criterion_tuple[0]
        self.assertTrue(criterion.is_skipped_b)
        self.assertEqual((criterion.satisfactory_f,
                          criterion.unacceptable_f), (None, 3.0))
        controller.open_file()
        self.assertEqual(controller.content().criterion_tuple[0], criterion)
        key = controller.key_list[0]
        controller.set_skipped(key, "gain margin (dB)", False)
        view.ask_unsaved_custom.return_value = "cancel"
        self.assertFalse(controller.may_leave())
        controller.remove_analyses([0])
        self.assertEqual(controller.criteria_dict, {})
        self.assertEqual(controller.definition_list, [POLES])

    @covers("LLFR-00600", "LLFR-00561")
    def test_the_earlier_prefix(self) -> None:
        """It becomes the new one, and an existing file is protected.

        Inputs: none.
        Outputs: none.
        """
        put_definitions(self.controller, [BODE])
        self.view.ask_custom_to_save.return_value = os.path.join(
            os.path.dirname(self.path_str), "CustomAnalysis_a.mat")
        self.assertTrue(self.controller.save_file())
        self.assertEqual(os.listdir(os.path.dirname(self.path_str)),
                         [os.path.basename(self.path_str)])
        self.view.ask_replacement.return_value = False
        self.assertFalse(self.controller.save_file())
        self.view.ask_replacement.assert_called_once_with(self.path_str)


class CustomChoiceTest(unittest.TestCase):
    """Choose a custom analysis file in the analysis panel."""

    def setUp(self) -> None:
        """Write a file and create the controller, without a MATLAB.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(
            folder.name, "CustomAnalysisAndCriteria_a.mat")
        write_custom_analyses(self.path_str, [BODE, POLES])
        self.view = mock.Mock()
        self.view.ask_custom_file.return_value = self.path_str
        self.session_view = mock.Mock()
        self.session_view.ask_unsaved_changes.return_value = "discard"
        self.session_controller = SessionController(self.session_view)
        matlab_controller = mock.Mock(link=None)
        matlab_controller.find_matlab.return_value = None
        matlab_controller.current_link.return_value = None
        self.controller = AnalysisController(
            self.session_controller, matlab_controller, self.view)
        self.session_str = os.path.join(folder.name, "a.plat")
        self.session_view.ask_session_to_save.return_value = (
            self.session_str)
        self.session_view.ask_session_to_open.return_value = (
            self.session_str)

    def state(self):
        """Return what the panel shows.

        Inputs: none.
        Outputs: the AnalysisState.
        """
        return self.view.show_analysis.call_args.args[0]

    @covers("LLFR-00541", "LLFR-00545", "LLFR-00549", "LLFR-00562",
            "LLFR-00567", "LLFR-00568", "LLFR-00544")
    def test_the_choice(self) -> None:
        """It gives analyses, follows the file and keeps the set.

        Inputs: none.
        Outputs: none.
        """
        controller = self.controller
        controller.choose_custom_file()
        self.assertEqual(self.state().custom_path_str, self.path_str)
        self.assertEqual(self.state().custom_tuple, (BODE, POLES))
        controller.change(manager_path_str="/x/a.m")
        controller.add_to_set(["BL"], ["Bode", "Bode mid"])
        set_tuple = self.state().analysis_set_tuple
        self.assertEqual([element.custom_path_str for element in set_tuple],
                         ["", self.path_str])
        self.assertEqual(self.state().unavailable_set, frozenset())
        write_custom_analyses(self.path_str, [POLES])
        controller.custom_file_saved(self.path_str)
        self.assertEqual(self.state().custom_tuple, (POLES,))
        self.assertEqual(self.state().unavailable_set, {set_tuple[1]})
        self.view.ask_custom_file.return_value = "/other.mat"
        controller.choose_custom_file()
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.state().custom_path_str, self.path_str)
        controller.remove_custom_file()
        self.assertEqual((self.state().custom_path_str,
                          self.state().custom_tuple), ("", ()))
        self.assertEqual(self.state().analysis_set_tuple, set_tuple)

    @covers("LLFR-00543", "LLFR-00569", "LLFR-00229", "LLFR-00233")
    def test_the_session(self) -> None:
        """It comes back with the session, also when it is damaged.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_custom_file()
        self.assertTrue(self.session_controller.has_unsaved_changes())
        self.session_controller.save_session()
        self.session_controller.new_session()
        self.assertEqual(self.session_controller.session, Session())
        self.assertEqual(self.state().custom_tuple, ())
        self.session_controller.open_session()
        self.assertEqual(self.state().custom_tuple, (BODE, POLES))
        self.view.show_file_problem.assert_not_called()
        with open(self.path_str, "wb") as custom_file:
            custom_file.write(b"damaged")
        self.session_controller.open_session()
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.state().custom_path_str, self.path_str)
        self.assertEqual(self.state().custom_tuple, ())
