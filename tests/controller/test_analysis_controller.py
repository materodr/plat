"""Tests of the analysis panel and the analysis set (HLFR-00075 to 88)."""

import dataclasses
import os
import tempfile
import unittest
from unittest import mock

from tests.support import covers

from controller.analysis_controller import AnalysisController
from controller.session_controller import SessionController
from model.analysis import AnalysisElement, AnalysisState, SisoModel
from model.execution import Case
from model.files import FileProblem
from model.matlab_link import MatlabProblem
from model.session import FilterChoice, Session
from model.session_file import (
    read_analysis_set, read_session, write_analysis_set, write_session)

MODEL_TUPLE = (SisoModel("BL", "broken loop"), SisoModel("cmd", "command"))


class AnalysisControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Write two managers, and prepare a MATLAB that isn't linked.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.path_list = [self.write_manager(name_str)
                          for name_str in ("a.m", "b.m")]
        self.analysis_set_str = os.path.join(folder.name, "a.platanalysis")
        self.session_str = os.path.join(folder.name, "a.plat")
        self.answer_dict = {path_str: MODEL_TUPLE
                            for path_str in self.path_list}
        self.task_list = []
        self.view = mock.Mock()
        self.view.run_in_background.side_effect = (
            lambda task, when_done: self.task_list.append(
                (task, when_done)))
        self.view.ask_set_to_save.return_value = self.analysis_set_str
        self.view.ask_set_to_open.return_value = self.analysis_set_str
        self.session_view = mock.Mock()
        self.session_view.ask_session_to_save.return_value = (
            self.session_str)
        self.session_view.ask_session_to_open.return_value = (
            self.session_str)
        self.session_view.ask_unsaved_changes.return_value = "discard"
        self.session_controller = SessionController(self.session_view)
        self.matlab_controller = mock.Mock(link=None)
        self.matlab_controller.find_matlab.side_effect = (
            lambda: self.matlab_controller.link)
        self.matlab_controller.current_link.side_effect = (
            lambda: self.matlab_controller.link)
        self.controller = AnalysisController(
            self.session_controller, self.matlab_controller, self.view)

    def write_manager(self, name_str: str) -> str:
        """Write a file that looks like a manager.

        Inputs:
            name_str: its name.
        Outputs: its path.
        """
        path_str = os.path.join(self.folder_str, name_str)
        with open(path_str, "w", encoding="utf-8") as manager_file:
            manager_file.write("classdef a\nend\n")
        return path_str

    def link_matlab(self) -> None:
        """Choose a MATLAB that answers with answer_dict.

        Inputs: none.
        Outputs: none.
        """
        link = mock.Mock()
        link.read_siso_models.side_effect = self.read
        self.matlab_controller.link = link
        self.controller.read_all_again()

    def read(self, path_str: str) -> tuple:
        """Answer for a manager.

        Inputs:
            path_str: its path.
        Outputs: its SISO systems. Raises the exception given for it.
        """
        answer = self.answer_dict[path_str]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def run_tasks(self) -> int:
        """Run the tasks that wait for MATLAB, until none is left.

        Inputs: none.
        Outputs: how many there were.
        """
        count_i = 0
        while self.task_list:
            task, when_done = self.task_list.pop(0)
            count_i += 1
            try:
                result_tuple = (task(), None)
            except (FileProblem, MatlabProblem) as error:
                result_tuple = (None, error)
            when_done(*result_tuple)
        return count_i

    def choose(self, path_str: str, run_b: bool = True) -> None:
        """Choose a manager.

        Inputs:
            path_str: its path.
            run_b: False to leave it being read.
        Outputs: none.
        """
        self.view.ask_manager.return_value = path_str
        self.controller.choose_manager()
        if run_b:
            self.run_tasks()

    def state(self) -> AnalysisState:
        """Return what the panel shows.

        Inputs: none.
        Outputs: the last state given to the view.
        """
        return self.view.show_analysis.call_args.args[0]

    def element(self, position_i: int, siso_str: str) -> AnalysisElement:
        """Make an element of the set.

        Inputs:
            position_i: the position of its manager in path_list.
            siso_str: its SISO system.
        Outputs: the element, with the Bode analysis.
        """
        return AnalysisElement(self.path_list[position_i], siso_str, "Bode")

    @covers("LLFR-00205", "LLFR-00206", "LLFR-00207", "LLFR-00208")
    def test_a_manager_is_read_away_from_the_window(self) -> None:
        """The panel shows that it loads, and then the SISO systems.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0], False)
        self.assertEqual(self.state().loading_path_str, self.path_list[0])
        self.assertEqual(self.state().manager_path_str, "")
        self.run_tasks()
        self.assertEqual(self.state(), AnalysisState(
            self.path_list[0], MODEL_TUPLE))
        self.choose("")
        self.assertEqual(self.state().manager_path_str, self.path_list[0])

    @covers("LLFR-00246", "LLFR-00247", "LLFR-00245", "LLFR-00250")
    def test_a_manager_can_be_chosen_without_matlab(self) -> None:
        """Its list comes when the user chooses a MATLAB.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        self.assertEqual(self.state(), AnalysisState(
            self.path_list[0], needs_matlab_b=True))
        self.view.show_file_problem.assert_not_called()
        self.choose(__file__)
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.state().manager_path_str, self.path_list[0])
        self.link_matlab()
        self.assertEqual(self.state().loading_path_str, self.path_list[0])
        self.run_tasks()
        self.assertEqual(self.state().siso_model_tuple, MODEL_TUPLE)

    @covers("LLFR-00195", "LLFR-00196", "LLFR-00197", "LLFR-00198")
    def test_a_refused_manager_keeps_the_one_before(self) -> None:
        """The user is told, and the set stays in every case.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL"], ["Bode"])
        state = self.state()
        self.answer_dict[self.path_list[1]] = FileProblem("no method")
        self.choose(self.path_list[1])
        self.assertEqual(self.state(), state)
        self.view.show_file_problem.assert_called_once_with(
            self.path_list[1], "no method")
        self.answer_dict[self.path_list[1]] = MODEL_TUPLE[:1]
        self.choose(self.path_list[1])
        self.assertEqual(self.state().siso_model_tuple, MODEL_TUPLE[:1])
        self.assertEqual(self.state().analysis_set_tuple, ())

    @covers("LLFR-00198", "LLFR-00643", "LLFR-00644", "LLFR-00645")
    def test_another_manager_empties_the_set(self) -> None:
        """The user is warned first, with and without MATLAB.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice(folder_path_str=self.folder_str),
                    (self.element(0, "BL"),))
        for has_matlab_b in (False, True):
            if has_matlab_b:
                self.link_matlab()
            with self.subTest(has_matlab_b=has_matlab_b):
                self.session_controller.new_session()
                self.view.ask_empty_set.reset_mock()
                self.choose(self.path_list[0])
                self.session_controller.change_session(dataclasses.replace(
                    self.session_controller.session, case_tuple=(case,),
                    analysis_set_tuple=(self.element(0, "BL"),)))
                self.choose(self.path_list[0])
                self.view.ask_empty_set.assert_not_called()
                self.view.ask_empty_set.return_value = False
                state = self.state()
                self.choose(self.path_list[1])
                self.assertEqual(self.state(), state)
                self.view.ask_empty_set.assert_called_once_with(
                    self.path_list[1], 1)
                self.view.ask_empty_set.return_value = True
                self.choose(self.path_list[1])
                self.assertEqual(self.state().manager_path_str,
                                 self.path_list[1])
                self.assertEqual(self.state().analysis_set_tuple, ())
                self.assertEqual(
                    self.session_controller.session.case_tuple, (case,))

    @covers("LLFR-00646", "LLFR-00647", "LLFR-00648")
    def test_an_opened_set_has_one_manager(self) -> None:
        """That of the panel stays, or else the first one of the set.

        Inputs: none.
        Outputs: none.
        """
        mixed_tuple = (self.element(1, "BL"), self.element(0, "BL"))
        other_str = self.write_manager("c.m")
        for panel_str, kept_i in (("", 1), (self.path_list[0], 0),
                                  (other_str, 1)):
            for is_session_b in (False, True):
                with self.subTest(panel_str=panel_str,
                                  is_session_b=is_session_b):
                    self.session_controller.new_session()
                    self.view.show_problem.reset_mock()
                    self.session_view.show_problem.reset_mock()
                    if is_session_b:
                        write_session(self.session_str, Session(
                            manager_path_str=panel_str,
                            analysis_set_tuple=mixed_tuple))
                        self.session_controller.open_session()
                        view = self.session_view
                    else:
                        self.controller.change(manager_path_str=panel_str)
                        write_analysis_set(self.analysis_set_str,
                                           mixed_tuple)
                        self.controller.open_set()
                        view = self.view
                    self.assertEqual(self.state().manager_path_str,
                                     self.path_list[kept_i])
                    self.assertEqual(self.state().analysis_set_tuple,
                                     (self.element(kept_i, "BL"),))
                    view.show_problem.assert_called_once()
                    self.assertIn(self.path_list[1 - kept_i],
                                  view.show_problem.call_args.args[1])

    @covers("LLFR-00649")
    def test_elements_move_in_the_set(self) -> None:
        """Those that move keep their own order.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change(analysis_set_tuple=tuple(
            self.element(0, name_str) for name_str in "abcd"))
        self.controller.place_in_set([0, 2], 4)
        self.assertEqual(
            [element.siso_name_str for element
             in self.state().analysis_set_tuple], ["b", "d", "a", "c"])
        self.assertTrue(self.session_controller.has_unsaved_changes())

    @covers("LLFR-00197", "LLFR-00201", "LLFR-00235")
    def test_matlab_that_can_not_start_is_tried_again(self) -> None:
        """The message has the reason, and the next choice tries again.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.answer_dict[self.path_list[0]] = MatlabProblem("no license")
        self.choose(self.path_list[0])
        self.assertIn("no license", self.view.show_problem.call_args.args)
        self.assertEqual(self.state(), AnalysisState())
        self.answer_dict[self.path_list[0]] = MODEL_TUPLE
        self.choose(self.path_list[0])
        self.assertEqual(self.state().siso_model_tuple, MODEL_TUPLE)

    @covers("LLFR-00219", "LLFR-00220", "LLFR-00231")
    def test_an_opened_session_reads_its_managers(self) -> None:
        """An element whose SISO system is gone is unavailable.

        Inputs: none.
        Outputs: none.
        """
        analysis_set_tuple = (self.element(1, "BL"), self.element(1, "gone"))
        write_session(self.session_str, Session(
            manager_path_str=self.path_list[1],
            analysis_set_tuple=analysis_set_tuple,
            case_tuple=(Case(FilterChoice(folder_path_str=self.folder_str),
                             (self.element(0, "BL"),)),)))
        self.link_matlab()
        self.session_controller.open_session()
        self.assertEqual(self.state().unavailable_set, frozenset())
        self.assertEqual(self.run_tasks(), 2)
        self.assertEqual(self.state(), AnalysisState(
            self.path_list[1], MODEL_TUPLE,
            analysis_set_tuple=analysis_set_tuple,
            unavailable_set=frozenset(analysis_set_tuple[1:])))
        self.assertFalse(self.session_controller.has_unsaved_changes())
        self.session_controller.open_session()
        self.assertEqual(self.run_tasks(), 2)

    @covers("LLFR-00234", "LLFR-00236", "LLFR-00237", "LLFR-00238")
    def test_a_session_opens_with_a_manager_that_fails(self) -> None:
        """Its name stays, without a list, and the rest is there.

        Inputs: none.
        Outputs: none.
        """
        choice = FilterChoice(folder_path_str=self.folder_str)
        analysis_set_tuple = (self.element(0, "BL"),)
        write_session(self.session_str, Session(
            choice, (choice,), self.path_list[0], analysis_set_tuple))
        self.answer_dict[self.path_list[0]] = FileProblem("no method")
        self.link_matlab()
        self.session_controller.open_session()
        self.run_tasks()
        self.assertEqual(self.session_controller.session.choice, choice)
        self.assertEqual(self.state(), AnalysisState(
            self.path_list[0], analysis_set_tuple=analysis_set_tuple,
            unavailable_set=frozenset(analysis_set_tuple)))
        self.view.show_file_problem.assert_called_once_with(
            self.path_list[0], "no method")

    @covers("LLFR-00201", "LLFR-00234", "LLFR-00235", "LLFR-00238")
    def test_one_message_when_matlab_fails_for_a_session(self) -> None:
        """All its elements are unavailable until MATLAB starts.

        Inputs: none.
        Outputs: none.
        """
        analysis_set_tuple = (self.element(0, "BL"), self.element(0, "cmd"))
        write_session(self.session_str,
                      Session(analysis_set_tuple=analysis_set_tuple))
        for path_str in self.path_list:
            self.answer_dict[path_str] = MatlabProblem("no license")
        self.link_matlab()
        self.session_controller.open_session()
        self.run_tasks()
        self.view.show_problem.assert_called_once()
        self.assertEqual(self.state().unavailable_set,
                         frozenset(analysis_set_tuple))
        for path_str in self.path_list:
            self.answer_dict[path_str] = MODEL_TUPLE
        self.choose(self.path_list[0])
        self.assertEqual(self.state().unavailable_set, frozenset())

    @covers("LLFR-00229")
    def test_new_forgets_what_is_being_read(self) -> None:
        """A late answer changes nothing in the new session.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0], False)
        self.session_controller.new_session()
        self.run_tasks()
        self.assertEqual(self.state(), AnalysisState())
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL"], ["Bode"])
        self.session_controller.new_session()
        self.assertEqual(self.state(), AnalysisState())
        self.assertFalse(self.session_controller.has_unsaved_changes())

    @covers("LLFR-00244", "LLFR-00245")
    def test_another_matlab_reads_the_choice_again(self) -> None:
        """The answer of the MATLAB before is ignored.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0], False)
        first_link = self.matlab_controller.link
        first_link.read_siso_models.side_effect = MatlabProblem("closed")
        self.link_matlab()
        self.assertEqual(self.state().loading_path_str, self.path_list[0])
        self.assertEqual(self.run_tasks(), 2)
        self.view.show_problem.assert_not_called()
        self.assertEqual(self.state(), AnalysisState(
            self.path_list[0], MODEL_TUPLE))

    @covers("LLFR-00197", "LLFR-00229")
    def test_no_message_about_a_manager_that_was_left(self) -> None:
        """After New or another choice, its problem isn't shown.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        for problem in (FileProblem("no method"), MatlabProblem("no")):
            with self.subTest(problem=problem):
                self.answer_dict[self.path_list[0]] = problem
                self.choose(self.path_list[0], False)
                self.session_controller.new_session()
                self.run_tasks()
                self.assertEqual(self.state(), AnalysisState())
                self.choose(self.path_list[0], False)
                self.choose(self.path_list[1])
                self.assertEqual(self.state().manager_path_str,
                                 self.path_list[1])
        self.view.show_file_problem.assert_not_called()
        self.view.show_problem.assert_not_called()

    @covers("LLFR-00208")
    def test_the_last_of_two_choices_wins(self) -> None:
        """A choice made while another is read takes its place.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0], False)
        self.choose(self.path_list[1], False)
        self.assertEqual(len(self.task_list), 1)
        self.run_tasks()
        self.assertEqual(self.state().manager_path_str, self.path_list[1])

    @covers("LLFR-00214", "LLFR-00221")
    def test_elements_are_added_and_removed(self) -> None:
        """Only the elements at the given positions are removed.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL", "cmd"], ["Bode", "Nichols"])
        analysis_set_tuple = self.state().analysis_set_tuple
        self.assertEqual(len(analysis_set_tuple), 4)
        self.controller.remove_from_set([0, 2])
        self.assertEqual(self.state().analysis_set_tuple,
                         (analysis_set_tuple[1], analysis_set_tuple[3]))

    @covers("LLFR-00219", "LLFR-00223", "LLFR-00224")
    def test_a_saved_set_can_be_opened(self) -> None:
        """The opened set replaces the current one.

        Inputs: none.
        Outputs: none.
        """
        self.link_matlab()
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL"], ["Nichols", "Bode"])
        analysis_set_tuple = self.state().analysis_set_tuple
        self.assertTrue(self.controller.save_set())
        self.assertEqual(read_analysis_set(self.analysis_set_str),
                         analysis_set_tuple)
        self.controller.remove_from_set([0])
        self.view.ask_unsaved_set.return_value = "discard"
        self.answer_dict[self.path_list[0]] = MODEL_TUPLE[1:]
        self.controller.open_set()
        self.run_tasks()
        self.assertEqual(self.state().analysis_set_tuple, analysis_set_tuple)
        self.assertEqual(self.state().unavailable_set,
                         frozenset(analysis_set_tuple))
        self.controller.save_set()
        self.view.ask_set_to_save.assert_called_with(self.analysis_set_str)

    @covers("LLFR-00387", "LLFR-00388", "LLFR-00219")
    def test_analyses_that_a_type_does_not_have(self) -> None:
        """They leave the set and the cases once the manager is read.

        Inputs: none.
        Outputs: none.
        """
        loop, wrong, right = (
            AnalysisElement(self.path_list[0], *pair_tuple)
            for pair_tuple in (("BL", "Bode"), ("cmd", "Bode"),
                               ("cmd", "Step input")))
        other = AnalysisElement(self.path_list[1], "cmd", "Nichols")
        choice = FilterChoice(folder_path_str=self.folder_str)
        self.controller.change(
            analysis_set_tuple=(loop, wrong, right),
            case_tuple=tuple(Case(choice, analysis_tuple)
                             for analysis_tuple in (
                                 (wrong, loop), (loop,), (wrong,),
                                 (other, right))))
        self.view.show_problem.assert_not_called()
        self.link_matlab()
        self.run_tasks()
        session = self.controller.session()
        self.assertEqual(session.analysis_set_tuple, (loop, right))
        # Two cases became the same, and one had nothing left.
        self.assertEqual(session.case_tuple, (
            Case(choice, (loop,)), Case(choice, (right,))))
        self.assertEqual(self.view.show_problem.call_count, 2)
        self.assertIn("cmd, Bode",
                      self.view.show_problem.call_args_list[0][0][1])
        # Nothing is left to remove the next time.
        self.controller.read_all_again()
        self.run_tasks()
        self.assertEqual(self.view.show_problem.call_count, 2)

    @covers("LLFR-00382", "LLFR-00383")
    def test_a_set_with_the_removed_analysis(self) -> None:
        """The other analyses are opened, and a message says so.

        Inputs: none.
        Outputs: none.
        """
        good, removed = (
            AnalysisElement(self.path_list[0], "cmd", name_str)
            for name_str in ("Bode", "Handling qualities"))
        write_analysis_set(self.analysis_set_str, (removed, good))
        self.controller.open_set()
        self.assertEqual(self.state().analysis_set_tuple, (good,))
        self.view.show_problem.assert_called_once()

    @covers("LLFR-00225")
    def test_a_file_that_is_not_a_set_is_refused(self) -> None:
        """The set stays, and the user is told.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.analysis_set_str, Session())
        self.controller.open_set()
        self.view.show_file_problem.assert_called_once()
        self.view.ask_set_to_save.return_value = os.path.join(
            self.folder_str, "missing", "a.platanalysis")
        self.assertFalse(self.controller.save_set())
        self.assertEqual(self.view.show_file_problem.call_count, 2)

    @covers("LLFR-00226")
    def test_unsaved_changes_of_the_set_are_asked_about(self) -> None:
        """Cancel keeps the set; a saved set asks nothing.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL"], ["Bode"])
        analysis_set_tuple = self.state().analysis_set_tuple
        for answer_str in ("cancel", "save"):
            self.view.ask_unsaved_set.return_value = answer_str
            self.view.ask_set_to_open.return_value = ""
            self.controller.open_set()
        self.assertEqual(self.view.ask_set_to_open.call_count, 1)
        self.assertEqual(read_analysis_set(self.analysis_set_str),
                         analysis_set_tuple)
        self.controller.open_set()
        self.assertEqual(self.view.ask_unsaved_set.call_count, 2)
        self.controller.add_to_set(["BL"], ["Nichols"])
        self.session_controller.save_session()
        self.controller.open_set()
        self.assertEqual(self.view.ask_unsaved_set.call_count, 2)

    @covers("LLFR-00227", "LLFR-00228")
    def test_a_moved_manager_is_asked_for(self) -> None:
        """Its new path is used, or the set stays as it was.

        Inputs: none.
        Outputs: none.
        """
        lost = AnalysisElement("/lost/a.m", "BL", "Bode")
        write_analysis_set(self.analysis_set_str,
                           (lost, self.element(0, "cmd")))
        self.session_view.ask_moved_path.return_value = ""
        self.controller.open_set()
        self.assertEqual(self.state().analysis_set_tuple, ())
        self.session_view.ask_moved_path.assert_called_once_with(
            "/lost/a.m", "analysis model manager")
        self.session_view.ask_moved_path.return_value = self.path_list[0]
        self.controller.open_set()
        self.assertEqual(self.state().analysis_set_tuple, (
            self.element(0, "BL"), self.element(0, "cmd")))

    @covers("LLFR-00009", "LLFR-00010", "LLFR-00230", "LLFR-00231")
    def test_a_session_keeps_the_manager_and_the_set(self) -> None:
        """They are saved, found again and kept when a file is lost.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        self.controller.add_to_set(["BL"], ["Bode"])
        session = self.session_controller.session
        self.session_controller.save_session()
        self.assertEqual(read_session(self.session_str), session)
        write_session(self.session_str,
                      Session(manager_path_str="/lost/a.m"))
        self.session_view.ask_moved_path.return_value = ""
        self.session_controller.open_session()
        self.assertEqual(self.session_controller.session, session)
        self.session_view.ask_moved_path.return_value = self.path_list[1]
        self.session_controller.open_session()
        self.assertEqual(self.state().manager_path_str, self.path_list[1])
        self.assertEqual(self.state().analysis_set_tuple, ())

    @covers("LLFR-00233")
    def test_the_choices_of_the_panel_are_unsaved_changes(self) -> None:
        """The manager and the set each count.

        Inputs: none.
        Outputs: none.
        """
        for change_dict in (
                {"manager_path_str": self.path_list[0]},
                {"analysis_set_tuple": (self.element(0, "BL"),)}):
            with self.subTest(change=change_dict):
                self.session_controller.change_session(
                    dataclasses.replace(Session(), **change_dict))
                self.assertTrue(
                    self.session_controller.has_unsaved_changes())


if __name__ == "__main__":
    unittest.main()
