"""Tests of the full run: execution and documentation (HLFR-00220)."""

import dataclasses
import datetime
import os
import sys
import unittest
from unittest import mock

from tests.controller import test_execution
from tests.support import covers

from controller.documentation_controller import DocumentationController
from controller.full_run_controller import FullRunController
from model.criteria import Criterion
from model.custom_analysis import CustomContent, write_custom_file
from model.execution import DONE_STR, FAILED_STR, WAITING_STR
from model.full_run import create_folder
from model.siso_matrix import case_text

MOMENT = datetime.datetime(2026, 12, 29, 16, 33)


@unittest.skipIf(sys.platform == "win32", "the stand-in is a shell script")
class FullRunTest(unittest.TestCase):
    """Run two cases with a program in the place of MATLAB."""

    fake_trash = test_execution.ExecutionTest.fake_trash
    choice = test_execution.ExecutionTest.choice
    analyses = test_execution.ExecutionTest.analyses
    add = test_execution.ExecutionTest.add
    run_task = test_execution.ExecutionTest.run_task
    states = test_execution.ExecutionTest.states

    def setUp(self) -> None:
        """Add two cases, without a folder for the results.

        Inputs: none.
        Outputs: none.
        """
        test_execution.ExecutionTest.setUp(self)
        self.desktop_str = os.path.join(self.root_str, "Desktop")
        os.makedirs(self.desktop_str)
        self.documentation_view = mock.Mock()
        self.documentation_view.run_in_background = (
            self.view.run_in_background)
        self.documentation = DocumentationController(
            self.session_controller, self.controller,
            self.documentation_view)
        self.full_view = mock.Mock()
        self.full_view.desktop_folder.return_value = self.desktop_str
        self.full_run = FullRunController(
            self.session_controller, self.controller, self.documentation,
            self.full_view)
        patcher = mock.patch("controller.full_run_controller.datetime")
        patcher.start().datetime.now.return_value = MOMENT
        self.addCleanup(patcher.stop)
        self.add(self.choice(*self.name_list[:2]), ("a.m", "BL", "Bode"))
        self.set_folders("", "")

    def set_folders(self, output_str: str, results_str: str) -> None:
        """Choose the folders of the two panels.

        Inputs:
            output_str, results_str: their paths, or "".
        Outputs: none.
        """
        session = self.session_controller.session
        self.session_controller.change_session(dataclasses.replace(
            session, output_folder_path_str=output_str,
            documentation=dataclasses.replace(
                session.documentation, results_folder_path_str=results_str)))

    def folders(self) -> tuple:
        """Return the folders of the two panels.

        Inputs: none.
        Outputs: their paths.
        """
        session = self.session_controller.session
        return (session.output_folder_path_str,
                session.documentation.results_folder_path_str)

    def state(self):
        """Return what the view was told last.

        Inputs: none.
        Outputs: the FullRunState.
        """
        return self.full_view.show_full_run.call_args[0][0]

    def finish(self) -> None:
        """Wait until nothing runs any more.

        Inputs: none.
        Outputs: none.
        """
        while self.background_list:
            self.run_task()

    def run_until_documentation(self) -> None:
        """Wait until the execution ended.

        Inputs: none.
        Outputs: none.
        """
        while not self.full_run.is_documenting_b:
            self.run_task()

    def documents(self, folder_str: str) -> list:
        """List the files of the documentation.

        Inputs:
            folder_str: the folder of the results.
        Outputs: the first parts of their names, sorted.
        """
        return sorted(name_str.split("_")[0] for name_str
                      in os.listdir(folder_str)
                      if name_str.endswith((".pdf", ".xlsx")))

    @covers("HLFR-00220", "HLFR-00223", "HLFR-00224", "HLFR-00228",
            "LLFR-00704", "LLFR-00710", "LLFR-00711", "LLFR-00712")
    def test_a_whole_run_without_folders(self) -> None:
        """A folder on the desktop has the results and the documents.

        Inputs: none.
        Outputs: none.
        """
        self.session_controller.session_path_str = "/x/vs_law.plat"
        self.assertTrue(self.state().can_start_b)
        self.full_run.start()
        folder_str = os.path.join(self.desktop_str,
                                  "vs_law_Dec-29-2026_16h33")
        self.assertEqual(self.folders(), (folder_str, folder_str))
        self.finish()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        self.assertEqual(self.documents(folder_str),
                         ["Documentation", "SummaryTable"])
        self.full_view.show_problem.assert_not_called()
        self.assertFalse(self.state().is_active_b)
        state_list = [call.args[0] for call
                      in self.full_view.show_full_run.call_args_list
                      if call.args[0].is_active_b]
        step_list = [state for state in state_list
                     if not state.is_documenting_b
                     or state.documentation.is_running_b]
        percentage_list = [state.percentage() for state in step_list]
        self.assertEqual(percentage_list, sorted(percentage_list))
        self.assertEqual(percentage_list[0], 0)
        # The two finished bars are 66%, and half of the third is 83%.
        self.assertTrue({16, 33, 66, 83, 99} <= set(percentage_list))
        self.assertIn(((2, 2), (2, 2), (1, 2)),
                      [state.stage_numbers() for state in step_list])
        # Neither panel shows a progress window of its own.
        self.assertTrue(all(
            state.execution.is_part_b for state in state_list
            if state.execution.is_running_b))
        self.assertTrue(all(
            state.documentation.is_part_b for state in state_list
            if state.documentation.is_running_b))

    @covers("LLFR-00695", "LLFR-00696")
    def test_what_the_full_run_needs(self) -> None:
        """A click says what is missing: cases, MATLAB or a free app.

        Inputs: none.
        Outputs: none.
        """
        self.matlab_controller.find_matlab = lambda: None
        self.full_run.start()
        self.assertIn("MATLAB", self.full_view.show_problem.call_args[0][1])
        del self.matlab_controller.find_matlab
        self.controller.set_option("saves_data_b", True)
        self.controller.change_cases(())
        self.assertFalse(self.state().can_start_b)
        self.full_run.start()
        self.assertEqual(self.full_view.show_problem.call_count, 2)
        self.assertEqual(self.background_list, [])
        self.assertEqual(os.listdir(self.desktop_str), [])
        # Another generation of the documentation runs.
        self.controller.add_cases()
        self.set_folders("", self.output_str)
        self.documentation.start_generation()
        self.assertFalse(self.state().can_start_b)
        self.full_run.start()
        self.assertFalse(self.full_run.is_active_b)
        self.assertEqual(self.full_view.show_problem.call_count, 3)
        self.assertIn("documentation",
                      self.full_view.show_problem.call_args[0][1])

    @covers("HLFR-00220", "LLFR-00710")
    def test_a_change_during_the_question_about_the_files(self) -> None:
        """A manager read meanwhile doesn't lose the documentation.

        Inputs: none.
        Outputs: none.
        """
        self.set_folders(self.output_str, "")
        self.controller.start_execution()
        self.finish()

        def change_and_keep(*_) -> str:
            """Change the session while the question is open.

            Inputs: what ask_old_files gets.
            Outputs: its answer.
            """
            self.controller.set_option(
                "saves_data_b",
                not self.controller.session().options.saves_data_b)
            return "keep"

        self.view.ask_old_files.side_effect = change_and_keep
        self.full_run.start()
        self.view.ask_old_files.assert_called_once()
        self.assertTrue(self.state().is_active_b)
        self.finish()
        self.assertEqual(self.documents(self.output_str),
                         ["Documentation", "SummaryTable"])

    @covers("LLFR-00676")
    def test_a_refused_start_after_a_pause(self) -> None:
        """A plain execution stays plain, and a full run stays full.

        Inputs: none.
        Outputs: none.
        """
        self.set_folders(self.output_str, "")
        self.controller.start_execution()
        self.finish()
        self.view.ask_old_files.return_value = "keep"
        self.view.ask_changed_versions.return_value = "reuse"
        self.controller.set_reuse(True)
        for play, is_active_b in ((self.controller.start_execution, False),
                                  (self.full_run.start, True)):
            self.view.ask_changed_versions.return_value = "reuse"
            play()
            self.run_task()
            self.full_run.pause()
            self.background_list.clear()
            self.assertTrue(self.controller.is_paused_b)
            # The files changed during the pause.
            self.controller.accepted_dict = {}
            self.view.ask_changed_versions.reset_mock()
            self.view.ask_changed_versions.return_value = "cancel"
            self.full_run.start()
            self.run_task()
            self.view.ask_changed_versions.assert_called_once()
            self.assertTrue(self.controller.is_paused_b)
            self.assertEqual(self.full_run.is_active_b, is_active_b)
            self.assertEqual(self.controller.when_ended is not None,
                             is_active_b)
            self.full_run.cancel()

    @covers("LLFR-00733")
    def test_another_output_folder_after_a_pause(self) -> None:
        """The cases of the earlier folder are named at the end.

        Inputs: none.
        Outputs: none.
        """
        self.set_folders(self.output_str, "")
        self.full_run.start()
        while DONE_STR not in self.states():
            self.run_task()
        self.full_run.pause()
        self.background_list.clear()
        other_str = os.path.join(self.root_str, "other")
        os.makedirs(other_str)
        self.set_folders(other_str, other_str)
        self.full_run.start()
        self.finish()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        title_str, text_str = self.full_view.show_problem.call_args[0]
        self.assertIn("another folder", title_str + text_str)
        self.assertIn(case_text(self.controller.session().case_tuple[0]),
                      text_str)

    @covers("LLFR-00733")
    def test_another_output_folder_without_a_pause(self) -> None:
        """An enabled case that was done before is named, without a pause.

        Inputs: none.
        Outputs: none.
        """
        first, second = self.controller.session().case_tuple
        other_str = os.path.join(self.root_str, "other")
        os.makedirs(other_str)
        for disabled_tuple, count_i in (((), 1), ((first,), 0)):
            self.full_view.show_problem.reset_mock()
            self.controller.change_cases(())
            self.controller.change_cases((first,))
            self.set_folders(self.output_str, "")
            self.view.ask_old_files.return_value = "keep"
            self.controller.start_execution()
            self.finish()
            self.set_folders(other_str, other_str)
            self.controller.change_cases((first, second))
            self.session_controller.change_session(dataclasses.replace(
                self.controller.session(),
                disabled_case_tuple=disabled_tuple))
            self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
            self.full_run.start()
            self.finish()
            self.assertEqual(self.full_view.show_problem.call_count, count_i)
            if count_i:
                text_str = self.full_view.show_problem.call_args[0][1]
                self.assertIn(case_text(first), text_str)
                self.assertNotIn(case_text(second), text_str)
                self.assertNotIn("pause", text_str)

    @covers("LLFR-00698")
    def test_the_question_about_the_png_files(self) -> None:
        """Cancel starts nothing, and the other two answers start.

        Inputs: none.
        Outputs: none.
        """
        for answer_str, is_active_b, is_ticked_b in (
                ("cancel", False, False), ("without", True, False),
                ("tick", True, True)):
            with self.subTest(answer=answer_str):
                self.controller.set_option("saves_plots_b", False)
                self.full_view.ask_plots.return_value = answer_str
                self.full_run.start()
                self.assertEqual(self.full_run.is_active_b, is_active_b)
                self.assertEqual(self.controller.session()
                                 .options.saves_plots_b, is_ticked_b)
                self.full_run.cancel()
                self.background_list.clear()
        # After a pause it doesn't come again.
        count_i = self.full_view.ask_plots.call_count
        self.controller.set_option("saves_plots_b", False)
        self.full_run.start()
        self.full_run.pause()
        self.full_run.start()
        self.assertEqual(self.full_view.ask_plots.call_count, count_i + 1)
        self.full_run.cancel()

    def choose_criteria(self, *panel_tuple) -> None:
        """Choose a file with criteria for the margins.

        Inputs:
            panel_tuple: the panels that use it, "analysis" and
                "documentation"; the others use none.
        Outputs: none.
        """
        path_str = os.path.join(self.root_str,
                                "CustomAnalysisAndCriteria_a.mat")
        write_custom_file(path_str, CustomContent((), (Criterion(
            "Bode, Nichols", "gain margin (dB)", 6.0, 3.0),)))
        session = self.session_controller.session
        self.session_controller.change_session(dataclasses.replace(
            session,
            custom_path_str=path_str if "analysis" in panel_tuple else "",
            documentation=dataclasses.replace(
                session.documentation, criteria_path_str=(
                    path_str if "documentation" in panel_tuple else ""))))

    @covers("HLFR-00267", "LLFR-00881", "LLFR-00882")
    def test_the_warning_about_the_criteria(self) -> None:
        """It comes before the execution, once, and only when it matters.

        Inputs: none.
        Outputs: none.
        """
        self.choose_criteria("analysis")
        self.full_view.confirm.return_value = False
        self.full_run.start()
        self.assertFalse(self.full_run.is_active_b)
        self.assertEqual(self.folders(), ("", ""))
        self.assertEqual(self.background_list, [])
        case = self.controller.enabled_list()[0]
        self.assertIn(f"{case_text(case)}: Bode",
                      self.full_view.confirm.call_args[0][1])
        # Without the summary tables there is nothing to choose.
        self.full_view.confirm.reset_mock()
        self.documentation.change_choice(creates_tables_b=False)
        self.full_run.start()
        self.full_view.confirm.assert_not_called()
        self.full_view.show_problem.assert_called_once()
        self.assertFalse(self.full_run.is_active_b)
        self.documentation.change_choice(creates_tables_b=True)
        self.full_view.confirm.return_value = True
        self.full_run.start()
        self.full_run.pause()
        self.full_run.start()
        self.finish()
        self.full_view.confirm.assert_called_once()
        self.documentation_view.confirm.assert_not_called()
        self.assertEqual(self.documents(self.folders()[1]),
                         ["SummaryTable"])

    @covers("LLFR-00876", "LLFR-00877", "LLFR-00881")
    def test_the_documents_of_another_manager(self) -> None:
        """The full run goes on for them, also without the tables.

        Inputs: none.
        Outputs: none.
        """
        self.full_view.confirm.return_value = False
        for creates_tables_b in (True, False):
            self.documentation.change_choice(
                creates_tables_b=creates_tables_b)
            for has_documents_b in (True, False):
                self.full_view.reset_mock()
                with self.subTest(tables=creates_tables_b,
                                  documents=has_documents_b), mock.patch(
                        "controller.full_run_controller.session_changes",
                        return_value=({"a, models": ["Bode"]},
                                      has_documents_b)):
                    self.full_run.start()
                if has_documents_b or creates_tables_b:
                    self.assertEqual(
                        self.full_view.confirm.call_args[0][2],
                        "Create the other files" if has_documents_b
                        else "Create only the summary tables")
                else:
                    self.full_view.confirm.assert_not_called()
                    self.full_view.show_problem.assert_called_once()
                self.assertFalse(self.full_run.is_active_b)

    @covers("LLFR-00881", "LLFR-00883")
    def test_criteria_that_change_during_a_full_run(self) -> None:
        """The end names the cases, and nothing asks in the middle.

        Inputs: none.
        Outputs: none.
        """
        self.choose_criteria("analysis", "documentation")
        self.full_run.start()
        self.full_view.confirm.assert_not_called()
        self.run_until_documentation()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        self.documentation.cancel_generation()
        self.full_run.start()
        self.full_run.execution_controller.pause_execution()
        self.choose_criteria("analysis")
        self.full_run.start()
        self.finish()
        self.full_view.confirm.assert_not_called()
        self.documentation_view.confirm.assert_not_called()
        self.assertIn(": Bode", self.full_view.show_problem.call_args[0][1])
        self.assertEqual(self.documents(self.folders()[1]),
                         ["SummaryTable"])

    @covers("LLFR-00695", "LLFR-00698", "LLFR-00817")
    def test_a_full_run_without_documents(self) -> None:
        """It doesn't ask about the PNG files, but needs the tables.

        Inputs: none.
        Outputs: none.
        """
        self.controller.set_option("saves_plots_b", False)
        self.documentation.set_format("pdf", False)
        self.documentation.change_choice(creates_tables_b=False)
        self.full_run.start()
        self.assertFalse(self.full_run.is_active_b)
        self.assertIn("summary tables",
                      self.full_view.show_problem.call_args[0][1])
        self.documentation.change_choice(creates_tables_b=True)
        self.full_run.start()
        self.full_view.ask_plots.assert_not_called()
        self.finish()
        self.assertEqual(self.documents(self.folders()[1]),
                         ["SummaryTable"])

    @covers("LLFR-00702", "LLFR-00703")
    def test_the_folders_that_are_chosen(self) -> None:
        """Only one is used for both, and the output folder wins.

        Inputs: none.
        Outputs: none.
        """
        other_str = os.path.join(self.root_str, "other")
        os.makedirs(other_str)
        for output_str, results_str, folder_str in (
                (self.output_str, "", self.output_str),
                ("", other_str, other_str),
                (self.output_str, other_str, self.output_str)):
            self.set_folders(output_str, results_str)
            self.full_run.start()
            self.assertEqual(self.folders(), (folder_str, folder_str))
            self.full_run.cancel()
            self.background_list.clear()
        self.assertEqual(os.listdir(self.desktop_str), [])

    @covers("LLFR-00704", "LLFR-00705", "LLFR-00706")
    def test_the_new_folder(self) -> None:
        """Its name without a session file, its number and its problem.

        Inputs: none.
        Outputs: none.
        """
        for name_str in ("Session_D", "Session_2_D", "Session_3_D"):
            self.assertEqual(create_folder(self.desktop_str, "", "_D"),
                             os.path.join(self.desktop_str, name_str))
        self.full_view.desktop_folder.return_value = "/lost/Desktop"
        self.full_run.start()
        self.assertEqual(self.full_view.show_file_problem.call_args[0][0],
                         "/lost/Desktop")
        self.assertFalse(self.full_run.is_active_b)
        self.assertEqual(self.background_list, [])

    @covers("HLFR-00221", "LLFR-00699", "LLFR-00707", "LLFR-00708")
    def test_a_pause(self) -> None:
        """Either play button goes on to the documentation.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(self.state().can_pause_b())
        self.assertFalse(self.state().can_cancel_b())
        for play in (self.full_run.start, self.controller.start_execution):
            self.set_folders(self.output_str, "")
            self.full_run.start()
            self.assertTrue(self.state().can_pause_b())
            self.run_task()
            self.full_run.pause()
            self.background_list.clear()
            self.assertTrue(self.controller.is_paused_b)
            self.assertTrue(self.state().is_active_b)
            self.assertFalse(self.state().is_running_b())
            self.assertFalse(self.state().can_pause_b())
            self.assertTrue(self.state().can_cancel_b())
            play()
            self.run_until_documentation()
            self.assertFalse(self.state().can_pause_b())
            self.assertTrue(self.state().can_cancel_b())
            self.finish()
            self.assertFalse(self.full_run.is_active_b)
            self.assertIn("Documentation", self.documents(self.output_str))
            for name_str in os.listdir(self.output_str):
                if name_str.endswith((".pdf", ".xlsx")):
                    os.unlink(os.path.join(self.output_str, name_str))

    @covers("LLFR-00700", "LLFR-00701")
    def test_failed_cases(self) -> None:
        """The other case is documented, and the reason comes at the end.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_cases(())
        # No linear model has the third configuration.
        self.add(self.choice(self.name_list[0], self.name_list[2]),
                 ("a.m", "BL", "Bode"))
        self.full_run.start()
        self.run_until_documentation()
        self.assertEqual(self.states(), [DONE_STR, FAILED_STR])
        self.full_view.show_problem.assert_not_called()
        self.finish()
        self.view.show_problem.assert_not_called()
        self.documentation_view.show_problem.assert_not_called()
        self.full_view.show_problem.assert_called_once()
        self.assertIn("1 case(s) failed",
                      self.full_view.show_problem.call_args[0][0])
        self.assertIn("Documentation", self.documents(self.output_str))

    @covers("LLFR-00701")
    def test_the_messages_of_both_steps(self) -> None:
        """One message has the failed cases and what is missing.

        Inputs: none.
        Outputs: none.
        """
        self.full_run.is_active_b = True
        self.full_run.problem_list = [("One failed", "a"), ("", "")]
        self.full_run.documentation_ended("Parts are missing", "b")
        title_str, text_str = self.full_view.show_problem.call_args[0]
        self.assertIn("full run", title_str)
        for part_str in ("One failed", "a", "Parts are missing", "b"):
            self.assertIn(part_str, text_str)

    @covers("HLFR-00222", "LLFR-00709")
    def test_a_cancel(self) -> None:
        """It ends the step that runs, and the next one doesn't start.

        Inputs: none.
        Outputs: none.
        """
        self.set_folders(self.output_str, "")
        self.full_run.start()
        self.full_run.cancel()
        self.finish()
        self.assertFalse(self.state().is_active_b)
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.assertEqual(self.documents(self.output_str), [])
        # The buttons of the panels cancel the full run too.
        for cancel in (self.full_run.cancel,
                       self.documentation.cancel_generation):
            self.full_run.start()
            self.run_until_documentation()
            cancel()
            self.finish()
            self.assertFalse(self.state().is_active_b)
            self.assertEqual(self.states(), [DONE_STR] * 2)
            self.assertEqual(self.documents(self.output_str), [])
        self.assertGreater(len(os.listdir(self.output_str)), 0)
        self.full_view.show_problem.assert_not_called()

    @covers("LLFR-00411", "LLFR-00710")
    def test_a_cancelled_question_ends_the_full_run(self) -> None:
        """The question about the old files cancels all of it.

        Inputs: none.
        Outputs: none.
        """
        self.set_folders(self.output_str, "")
        self.full_run.start()
        self.finish()
        self.view.ask_old_files.return_value = "cancel"
        self.full_run.start()
        self.assertFalse(self.state().is_active_b)
        self.assertIsNone(self.controller.when_ended)
        self.assertEqual(self.background_list, [])


if __name__ == "__main__":
    unittest.main()
