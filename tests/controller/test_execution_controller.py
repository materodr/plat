"""Tests of the cases and the execute panel's choices (HLFR-00092)."""

import dataclasses
import json
import os
import tempfile
import unittest
from unittest import mock

from tests.support import covers

from controller.execution_controller import ExecutionController
from controller.session_controller import SessionController
from model.analysis import AnalysisElement
from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, Case, CaseProgress, combine)
from model.files import FileProblem
from model.session import (
    LOW_LEVEL_STR, OUTPUT_KIND_STR, ExecutionOptions, FilterChoice, Session,
    missing_paths, with_new_paths)
from model.session_file import read_session, write_session

FILTERED_CHOICE = FilterChoice("/m", "/Index_a.mat", "/EnvFilter_a.mat",
                               ("flap10", "flap0"))
PLAIN_CHOICE = FilterChoice("/m")
ANALYSIS_TUPLE = (AnalysisElement("/a.m", "BL", "Bode"),
                  AnalysisElement("/a.m", "BL", "Nichols"))
WAITING = CaseProgress()
DONE = CaseProgress(DONE_STR, True, True)
FAILED = CaseProgress(FAILED_STR, True)
ALL_TICKED = ExecutionOptions(True, True)


class CombineTest(unittest.TestCase):
    """Check which cases two sets form."""

    @covers("LLFR-00263", "LLFR-00264", "LLFR-00266", "LLFR-00278")
    def test_one_for_each_ticked_configuration(self) -> None:
        """An element without a filter has one, with all its models.

        Inputs: none.
        Outputs: none.
        """
        case_tuple = combine((PLAIN_CHOICE, FILTERED_CHOICE),
                             ANALYSIS_TUPLE)
        self.assertEqual(
            [(case.choice.envelope_filter_path_str,
              case.choice.ticked_name_tuple)
             for case in case_tuple],
            [("", ()), ("/EnvFilter_a.mat", ("flap10",)),
             ("/EnvFilter_a.mat", ("flap0",))])
        for case in case_tuple:
            self.assertEqual(case.analysis_tuple, ANALYSIS_TUPLE)

    @covers("LLFR-00267")
    def test_a_repeated_element_counts_once(self) -> None:
        """The same element twice gives the same cases.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(
            combine((FILTERED_CHOICE, FILTERED_CHOICE), ANALYSIS_TUPLE),
            combine((FILTERED_CHOICE,), ANALYSIS_TUPLE))

    @covers("LLFR-00263", "LLFR-00279")
    def test_nothing_to_combine(self) -> None:
        """An empty set or a filter without ticks gives none.

        Inputs: none.
        Outputs: none.
        """
        unticked_choice = FilterChoice("/m", "/i.mat", "/e.mat")
        self.assertEqual(combine((), ANALYSIS_TUPLE), ())
        self.assertEqual(combine((PLAIN_CHOICE,), ()), ())
        self.assertEqual(combine((unticked_choice,), ANALYSIS_TUPLE), ())


class ExecutionControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Start with two sets and a place for the session file.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.path_str = os.path.join(folder.name, "a.plat")
        self.session_view = mock.Mock()
        self.session_view.ask_session_to_save.return_value = self.path_str
        self.session_view.ask_session_to_open.return_value = self.path_str
        self.session_view.ask_unsaved_changes.return_value = "discard"
        self.session_controller = SessionController(self.session_view)
        self.view = mock.Mock()
        self.view.ask_output_folder.return_value = self.folder_str
        self.matlab_controller = mock.Mock(matlab_listener_list=[])
        self.matlab_controller.find_matlab.return_value = None
        self.controller = ExecutionController(
            self.session_controller, self.matlab_controller, self.view)

    def use_sets(self, filter_set_tuple: tuple,
                 analysis_set_tuple: tuple = ANALYSIS_TUPLE) -> None:
        """Change the sets as the other panels do.

        Inputs:
            filter_set_tuple, analysis_set_tuple: the new sets.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session,
            filter_set_tuple=filter_set_tuple,
            analysis_set_tuple=analysis_set_tuple))

    @covers("LLFR-00266", "LLFR-00267", "LLFR-00270", "LLFR-00271",
            "LLFR-00278")
    def test_each_add_puts_new_ones_at_the_end(self) -> None:
        """What is there keeps its place and progress; the rest waits.

        Inputs: none.
        Outputs: none.
        """
        self.use_sets((FILTERED_CHOICE,))
        self.assertEqual(self.controller.progress_dict, {})
        self.controller.add_cases()
        first, second = self.controller.progress_dict
        self.controller.set_progress(first, DONE)
        self.controller.set_progress(second, FAILED)
        old_dict = {first: DONE, second: FAILED}
        self.use_sets((PLAIN_CHOICE, FILTERED_CHOICE))
        self.assertEqual(self.controller.progress_dict, old_dict)
        self.controller.add_cases()
        plain = Case(PLAIN_CHOICE, ANALYSIS_TUPLE)
        self.assertEqual(list(self.controller.progress_dict.items()),
                         [*old_dict.items(), (plain, WAITING)])
        self.use_sets((PLAIN_CHOICE,), ANALYSIS_TUPLE[:1])
        self.controller.add_cases()
        self.assertEqual(list(self.controller.progress_dict),
                         [first, second, plain,
                          Case(PLAIN_CHOICE, ANALYSIS_TUPLE[:1])])
        self.use_sets((), ())
        self.assertEqual(len(self.controller.progress_dict), 4)

    @covers("LLFR-00279")
    def test_when_the_user_can_add(self) -> None:
        """Only while the two sets form a case.

        Inputs: none.
        Outputs: none.
        """
        for filter_tuple, analysis_tuple, can_add_b in (
                ((), ANALYSIS_TUPLE, False), ((PLAIN_CHOICE,), (), False),
                ((PLAIN_CHOICE,), ANALYSIS_TUPLE, True)):
            self.use_sets(filter_tuple, analysis_tuple)
            state = self.view.show_execution.call_args[0][1]
            self.assertEqual(state.can_add_b, can_add_b)

    @covers("LLFR-00296", "LLFR-00297")
    def test_what_the_execution_needs(self) -> None:
        """The play button says what is missing, one thing less each time.

        Inputs: none.
        Outputs: none.
        """
        def can_start() -> bool:
            """Read what the view was told last.

            Inputs: none.
            Outputs: True when the execution can start.
            """
            return self.view.show_execution.call_args[0][1].can_start_b

        def missing_count() -> int:
            """Click the play button.

            Inputs: none.
            Outputs: how many things the message asks for.
            """
            self.controller.start_execution()
            title_str, text_str = self.view.show_problem.call_args[0]
            self.assertIn("can't start", title_str)
            self.assertFalse(can_start())
            return len(text_str.splitlines())

        self.assertEqual(missing_count(), 3)
        self.controller.choose_output_folder()
        self.assertEqual(missing_count(), 2)
        self.use_sets((PLAIN_CHOICE,))
        self.assertEqual(missing_count(), 2)
        self.controller.add_cases()
        self.assertEqual(missing_count(), 1)
        self.matlab_controller.find_matlab.return_value = "a MATLAB"
        for listener in self.matlab_controller.matlab_listener_list:
            listener()
        self.assertTrue(can_start())

    @covers("LLFR-00281")
    def test_a_removed_case(self) -> None:
        """The others keep their progress, and it comes back waiting.

        Inputs: none.
        Outputs: none.
        """
        self.use_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        self.controller.add_cases()
        first, second, third = self.controller.progress_dict
        for case in (first, second, third):
            self.controller.set_progress(case, DONE)
        self.controller.remove_cases([0, 2])
        self.assertEqual(self.controller.progress_dict, {second: DONE})
        self.controller.set_progress(first, DONE)
        self.controller.add_cases()
        self.assertEqual(list(self.controller.progress_dict.items()),
                         [(second, DONE), (first, WAITING),
                          (third, WAITING)])

    @covers("LLFR-00527", "LLFR-00530", "LLFR-00531", "LLFR-00275")
    def test_the_order_of_the_cases(self) -> None:
        """Moved cases keep all they have, and run in the new order.

        Inputs: none.
        Outputs: none.
        """
        self.use_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        self.controller.add_cases()
        first, second, third = self.controller.progress_dict
        self.controller.set_progress(first, DONE)
        self.controller.disable_cases([1], True)
        self.session_controller.save_session()
        for position_list, row_i, order_list in (
                ([0], 3, [second, third, first]),
                ([1, 2], 0, [third, first, second]),
                ([0, 2], 2, [first, third, second]),
                ([1], 1, [first, third, second]),
                ([1], 2, [first, third, second])):
            self.controller.place_cases(position_list, row_i)
            self.assertEqual(list(self.controller.progress_dict), order_list)
        self.assertEqual(self.controller.progress_dict[first], DONE)
        session = self.session_controller.session
        self.assertEqual(session.disabled_case_tuple, (second,))
        self.assertTrue(self.session_controller.has_unsaved_changes())
        self.session_controller.save_session()
        self.session_view.ask_moved_path.side_effect = (
            lambda path_str, _: path_str)
        self.session_controller.open_session()
        self.assertEqual(self.session_controller.session.case_tuple,
                         (first, third, second))
        self.controller.place_cases([1], 0)
        self.controller.is_running_b = True
        self.controller.run_next()
        self.assertEqual(
            [progress.state_str for progress
             in self.controller.progress_dict.values()][0], RUNNING_STR)
        self.controller.place_cases([0], 3)
        self.assertEqual(list(self.controller.progress_dict),
                         [third, first, second])

    @covers("LLFR-00271", "LLFR-00272", "LLFR-00273", "LLFR-00274",
            "LLFR-00275")
    def test_the_session_keeps_the_cases(self) -> None:
        """They come back waiting, and New clears them.

        Inputs: none.
        Outputs: none.
        """
        manager_str = os.path.join(self.folder_str, "a.m")
        open(manager_str, "w").close()
        self.use_sets((FilterChoice(self.folder_str),),
                      (AnalysisElement(manager_str, "BL", "Bode"),))
        self.session_controller.save_session()
        self.controller.add_cases()
        self.assertTrue(self.session_controller.has_unsaved_changes())
        self.session_controller.save_session()
        case = next(iter(self.controller.progress_dict))
        self.controller.set_progress(case, DONE)
        self.assertFalse(self.session_controller.has_unsaved_changes())
        self.session_controller.new_session()
        self.assertEqual(self.controller.progress_dict, {})
        self.session_controller.open_session()
        self.assertEqual(self.controller.progress_dict,
                         {case: WAITING})

    @covers("LLFR-00009", "LLFR-00227", "LLFR-00273")
    def test_moved_files_of_a_case(self) -> None:
        """The app asks for them although no set has them any more.

        Inputs: none.
        Outputs: none.
        """
        session = Session(case_tuple=combine((PLAIN_CHOICE,), ANALYSIS_TUPLE))
        folder_tuple, manager_tuple = missing_paths(session)
        self.assertEqual((folder_tuple[0], manager_tuple[0]),
                         ("/m", "/a.m"))
        moved_session = with_new_paths(
            session, {folder_tuple: "/new", manager_tuple: "/b.m"})
        self.assertEqual(moved_session.case_tuple, combine(
            (FilterChoice("/new"),),
            tuple(dataclasses.replace(element, manager_path_str="/b.m")
                  for element in ANALYSIS_TUPLE)))

    @covers("LLFR-00258", "LLFR-00261", "LLFR-00262", "LLFR-00272",
            "LLFR-00273", "LLFR-00274", "LLFR-00275")
    def test_the_choices_are_kept_by_the_session(self) -> None:
        """They are unsaved changes, come back and are cleared by New.

        Inputs: none.
        Outputs: none.
        """
        controller = self.session_controller
        self.assertEqual(controller.session.options, ExecutionOptions())
        self.controller.choose_output_folder()
        self.assertTrue(controller.has_unsaved_changes())
        controller.save_session()
        self.assertFalse(controller.has_unsaved_changes())
        self.controller.set_option("saves_data_b", True)
        self.assertTrue(controller.has_unsaved_changes())
        self.assertEqual(controller.session.options,
                         ExecutionOptions(saves_data_b=True))
        controller.save_session()
        controller.new_session()
        self.assertEqual(controller.session, Session())
        controller.open_session()
        self.assertEqual(controller.session.output_folder_path_str,
                         self.folder_str)
        self.assertTrue(controller.session.options.saves_data_b)

    @covers("LLFR-00258")
    def test_a_cancelled_dialog_keeps_the_folder(self) -> None:
        """The output folder stays as it was.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_output_folder()
        self.view.ask_output_folder.return_value = ""
        self.controller.choose_output_folder()
        self.assertEqual(self.controller.session().output_folder_path_str,
                         self.folder_str)

    @covers("LLFR-00272", "LLFR-00273", "LLFR-00276", "LLFR-00135",
            "LLFR-00324", "LLFR-00325", "LLFR-00345", "LLFR-00346",
            "LLFR-00391", "LLFR-00400")
    def test_the_session_file(self) -> None:
        """All the choices come back; older and damaged files are known.

        Inputs: none.
        Outputs: none.
        """
        session = Session(
            output_folder_path_str="/out", options=ALL_TICKED,
            match_level_str=LOW_LEVEL_STR, reuses_matrices_b=True,
            case_tuple=combine((FILTERED_CHOICE, PLAIN_CHOICE),
                               ANALYSIS_TUPLE))
        session = dataclasses.replace(
            session, disabled_case_tuple=session.case_tuple[1:2])
        write_session(self.path_str, session)
        self.assertEqual(read_session(self.path_str), session)
        with open(self.path_str, encoding="utf-8") as session_file:
            content_dict = json.load(session_file)
        for key_str, value in (("reuse_matrices", "yes"),
                               ("match_level", "none"), ("match_level", 1),
                               ("output_folder", 3), ("options", []),
                               ("options", {"save_analysis_data": "yes"}),
                               ("combinations", {}), ("combinations", [3]),
                               ("combinations", [
                                   {**content_dict["combinations"][0],
                                    "analyses": []}]),
                               ("combinations", [
                                   {**content_dict["combinations"][0],
                                    "disabled": "yes"}]),
                               ("combinations", [
                                   {**content_dict["combinations"][0],
                                    "ticked_configurations": []}])):
            with self.subTest(key=key_str, value=value):
                with open(self.path_str, "w", encoding="utf-8") as bad_file:
                    json.dump({**content_dict, key_str: value}, bad_file)
                with self.assertRaises(FileProblem):
                    read_session(self.path_str)
        # The options of the earlier versions.
        with open(self.path_str, "w", encoding="utf-8") as old_file:
            json.dump({**content_dict, "options": {
                "save_siso_matrix": True, "save_plots_as_png": True,
                "create_pdf": True, "create_word": True}}, old_file)
        self.assertEqual(read_session(self.path_str).options,
                         ExecutionOptions(saves_plots_b=True))
        for key_str in ("output_folder", "options", "combinations",
                        "match_level", "reuse_matrices"):
            del content_dict[key_str]
        with open(self.path_str, "w", encoding="utf-8") as old_file:
            json.dump(content_dict, old_file)
        self.assertEqual(read_session(self.path_str), Session())

    @covers("LLFR-00009", "LLFR-00273")
    def test_a_moved_output_folder(self) -> None:
        """The app asks for it, and the other choices stay.

        Inputs: none.
        Outputs: none.
        """
        session = Session(output_folder_path_str="/not/there",
                          options=ALL_TICKED)
        missing_tuple = ("/not/there", OUTPUT_KIND_STR)
        self.assertEqual(missing_paths(session), [missing_tuple])
        self.assertEqual(
            with_new_paths(session, {missing_tuple: "/new"}),
            Session(output_folder_path_str="/new", options=ALL_TICKED))
