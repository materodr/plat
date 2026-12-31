"""Tests of the generation and of the definition (HLFR-00145, 00159)."""

import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import (
    write_cells, write_sample_filter, write_sample_index)
from tests.result_samples import write_results
from tests.support import covers

from controller.documentation_controller import DocumentationController
from controller.session_controller import SessionController
from controller.table_definition_controller import TableDefinitionController
from model.criteria import Criterion
from model.custom_analysis import CustomContent, write_custom_file
from model.session import Session
from model.table_definition import read_definition, write_definition


class GenerationTest(unittest.TestCase):
    """Generate the documentation of two cases, step by step."""

    def setUp(self) -> None:
        """Write the results and create the controller.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        for index_str in ("Index_1.mat", "Index_2.mat"):
            write_results(self.root_str, index_name_str=index_str,
                          analysis_list=[("BL", "Poles map")])
        self.view = mock.Mock()
        self.background_list = []
        self.view.run_in_background = (
            lambda task, when_done:
            self.background_list.append((task, when_done)))
        self.execution = mock.Mock(is_running_b=False,
                                   execution_listener_list=[])
        self.execution.show = lambda: [
            listener() for listener in self.execution.execution_listener_list]
        self.session_controller = SessionController(mock.Mock())
        self.controller = DocumentationController(
            self.session_controller, self.execution, self.view)

    def run_task(self) -> None:
        """Do what waits in the background, and tell the controller.

        Inputs: none.
        Outputs: none.
        """
        task, when_done = self.background_list.pop(0)
        try:
            result, error = task(), None
        except Exception as problem:
            result, error = None, problem
        when_done(result, error)

    def run_all(self) -> None:
        """Do all that waits in the background.

        Inputs: none.
        Outputs: none.
        """
        while self.background_list:
            self.run_task()

    def state(self):
        """Return what the view was told last.

        Inputs: none.
        Outputs: the DocumentationState.
        """
        return self.view.show_documentation.call_args[0][1]

    def documents(self) -> list:
        """List the generated files.

        Inputs: none.
        Outputs: the first part of their names, sorted.
        """
        return sorted(name_str.split("_")[0] for name_str
                      in os.listdir(self.root_str)
                      if name_str.endswith((".pdf", ".xlsx", ".docx")))

    def choose_folder(self) -> None:
        """Choose the folder of the results.

        Inputs: none.
        Outputs: none.
        """
        self.view.ask_results_folder.return_value = self.root_str
        self.controller.choose_results_folder()

    @covers("LLFR-00470", "LLFR-00471")
    def test_what_the_generation_needs(self) -> None:
        """A folder, and no execution that runs.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(self.state().can_start_b)
        self.controller.start_generation()
        self.assertIn("folder", self.view.show_problem.call_args[0][1])
        self.choose_folder()
        self.assertTrue(self.state().can_start_b)
        self.execution.is_running_b = True
        self.execution.show()
        self.assertFalse(self.state().can_start_b)
        self.controller.start_generation()
        self.assertIn("execution", self.view.show_problem.call_args[0][1])
        self.assertEqual(self.background_list, [])

    @covers("LLFR-00480", "LLFR-00481", "LLFR-00483", "LLFR-00479")
    def test_the_whole_generation(self) -> None:
        """The number and the name of the cases, and then the files.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.controller.change_choice(creates_tables_b=True)
        self.assertEqual(self.execution.busy_reason(), "")
        self.controller.start_generation()
        self.assertNotEqual(self.execution.busy_reason(), "")
        self.run_task()
        self.assertEqual((self.state().done_i, self.state().total_i,
                          self.state().case_str), (0, 2, "a_Index_1"))
        self.run_task()
        self.assertEqual((self.state().done_i, self.state().case_str),
                         (1, "a_Index_2"))
        self.assertEqual(self.documents(), [])
        self.run_all()
        self.assertEqual(self.documents(), ["Documentation", "SummaryTable"])
        self.assertEqual(len(self.state().created_tuple), 2)
        self.assertTrue(all(map(os.path.isfile, self.state().created_tuple)))
        self.assertEqual(self.execution.busy_reason(), "")
        self.view.show_problem.assert_not_called()
        # The files of another folder aren't shown.
        self.view.ask_results_folder.return_value = "/other"
        self.controller.choose_results_folder()
        self.assertEqual(self.state().created_tuple, ())

    @covers("LLFR-00478", "LLFR-00479")
    def test_what_waits_for_the_generation(self) -> None:
        """The choices, the execution and a second click on play.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.controller.change_choice(creates_tables_b=False)
        self.controller.start_generation()
        self.run_task()
        run = self.controller.run
        self.controller.start_generation()
        self.assertIs(self.controller.run, run)
        self.assertEqual(len(self.background_list), 1)
        self.controller.change_choice(creates_tables_b=True)
        self.assertFalse(self.controller.choice().creates_tables_b)
        self.assertNotEqual(self.execution.busy_reason(), "")
        self.run_all()
        self.assertEqual(self.documents(), ["Documentation"])

    @covers("LLFR-00474")
    def test_a_cancel_creates_no_file(self) -> None:
        """What still runs is ignored, also during a new generation.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.controller.start_generation()
        self.run_task()
        self.controller.cancel_generation()
        self.assertFalse(self.state().is_running_b)
        self.run_all()
        self.assertEqual(self.documents(), [])
        self.controller.start_generation()
        self.run_all()
        self.assertEqual(self.documents(), ["Documentation", "SummaryTable"])

    def choose_criteria(self, unacceptable_f: float = 0.1) -> str:
        """Choose a file with criteria for the damping of the maps.

        Inputs:
            unacceptable_f: its unacceptable value.
        Outputs: the path of the file.
        """
        path_str = os.path.join(self.root_str,
                                "CustomAnalysisAndCriteria_a.mat")
        write_custom_file(path_str, CustomContent((), (Criterion(
            "Maps", "lowest damping", 0.5, unacceptable_f),)))
        self.controller.change_choice(criteria_path_str=path_str)
        return path_str

    @covers("HLFR-00267", "LLFR-00872", "LLFR-00873", "LLFR-00874",
            "LLFR-00875", "LLFR-00880")
    def test_the_warning_about_changed_criteria(self) -> None:
        """Only the summary tables are created, or nothing.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.choose_criteria()
        self.controller.set_format("word", True)

        def answer(goes_on_b: bool) -> bool:
            """Look at what is there during the warning.

            Inputs:
                goes_on_b: the answer of the user.
            Outputs: the same.
            """
            self.assertEqual(self.documents(), [])
            self.assertTrue(self.state().is_asking_b)
            return goes_on_b

        for goes_on_b, document_list in ((False, []),
                                         (True, ["SummaryTable"])):
            with self.subTest(goes_on=goes_on_b):
                self.view.confirm.reset_mock()
                self.view.confirm.side_effect = (
                    lambda *_, goes_on_b=goes_on_b: answer(goes_on_b))
                self.controller.start_generation()
                self.run_all()
                self.view.confirm.assert_called_once()
                _, text_str, button_str = self.view.confirm.call_args[0]
                for name_str in ("a_Index_1", "a_Index_2"):
                    self.assertIn(f"{name_str}: Poles map\n", text_str)
                self.assertEqual(button_str,
                                 "Create only the summary tables")
                self.assertEqual(self.documents(), document_list)
                self.assertFalse(self.state().is_running_b)
                self.assertFalse(self.state().is_asking_b)
        # The user already knows why there are no documents.
        self.view.show_problem.assert_not_called()

    @covers("LLFR-00877", "LLFR-00878")
    def test_the_warning_without_summary_tables(self) -> None:
        """Nothing is left, and without a format there is no warning.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.choose_criteria()
        self.controller.change_choice(creates_tables_b=False)
        self.controller.start_generation()
        self.run_all()
        self.view.confirm.assert_not_called()
        self.assertIn("a_Index_1: Poles map",
                      self.view.show_problem.call_args[0][1])
        self.assertFalse(self.state().is_running_b)
        self.assertEqual(self.documents(), [])
        self.view.show_problem.reset_mock()
        self.controller.set_format("pdf", False)
        self.controller.change_choice(creates_tables_b=True)
        self.controller.start_generation()
        self.run_all()
        self.view.confirm.assert_not_called()
        self.view.show_problem.assert_not_called()
        self.assertEqual(self.documents(), ["SummaryTable"])

    @covers("LLFR-00876")
    def test_the_documents_of_another_manager(self) -> None:
        """A manager whose plots have the criteria keeps its document.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        write_results(self.root_str, "/x/b.m", "Index_3.mat",
                      [("BL", "Poles map")],
                      criteria_path_str=self.choose_criteria())
        self.controller.change_choice(creates_tables_b=False)
        self.controller.start_generation()
        self.run_all()
        _, text_str, button_str = self.view.confirm.call_args[0]
        self.assertNotIn("b_Index_3", text_str)
        self.assertEqual(button_str, "Create the other files")
        self.assertEqual([os.path.basename(path_str)[:16] for path_str
                          in self.state().created_tuple],
                         ["Documentation_b_"])

    @covers("LLFR-00694")
    def test_the_warnings_about_missing_results(self) -> None:
        """They name the cases and what to do in the execute panel.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        self.controller.change_choice(creates_tables_b=True)
        for start_str, text_list, document_list in (
                ("BL_", ["a_Index_2: 1 of 1 missing", "Save PNG files",
                         "play button of the execute panel"],
                 ["SummaryTable"]),
                ("PartialKPIMatrix_", ["a_Index_2",
                                       "has no partial KPI matrix",
                                       "play button of the execute panel"],
                 [])):
            folder_str = os.path.join(self.root_str, "a_Index_2")
            for name_str in os.listdir(folder_str):
                if name_str.startswith(start_str):
                    os.unlink(os.path.join(folder_str, name_str))
            self.controller.start_generation()
            self.run_all()
            for text_str in text_list:
                self.assertIn(text_str,
                              self.view.show_problem.call_args[0][1])
            self.assertEqual(self.documents(), document_list)
            for path_str in self.state().created_tuple:
                os.unlink(path_str)
        self.assertEqual(self.view.show_problem.call_args[0][0],
                         "The documentation wasn't created")

    @covers("LLFR-00475", "LLFR-00477", "LLFR-00468")
    def test_the_messages(self) -> None:
        """The cases left out, the variables and a folder without results.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        definition_str = os.path.join(self.root_str,
                                      "SummaryTableDefinition_d.mat")
        write_definition(definition_str, ["mach"])
        self.view.ask_definition.return_value = definition_str
        self.controller.choose_definition()
        self.controller.change_choice(creates_tables_b=True)
        folder_str = os.path.join(self.root_str, "a_Index_2")
        for name_str in os.listdir(folder_str):
            if name_str.startswith("Siso"):
                os.unlink(os.path.join(folder_str, name_str))
        self.controller.start_generation()
        self.run_all()
        text_str = self.view.show_problem.call_args[0][1]
        self.assertIn("a_Index_2 was left out", text_str)
        self.assertIn("a_Index_1", text_str)
        self.assertEqual(text_str.count("a_Index_1: mach"), 1)
        self.assertEqual(self.documents(), ["Documentation"])
        with tempfile.TemporaryDirectory() as empty_str:
            self.view.ask_results_folder.return_value = empty_str
            self.controller.choose_results_folder()
            self.controller.start_generation()
            self.run_all()
            self.assertIn(empty_str,
                          self.view.show_problem.call_args[0][1])
            self.assertFalse(self.state().is_running_b)

    @covers("LLFR-00135")
    def test_a_file_that_stops_the_generation(self) -> None:
        """The message names the file and the reason.

        Inputs: none.
        Outputs: none.
        """
        self.choose_folder()
        with mock.patch("model.document_files.pdf_bytes",
                        side_effect=FileNotFoundError(
                            2, "No such file or directory", "/x/a.xml")):
            self.controller.start_generation()
            self.run_all()
        self.assertEqual(self.view.show_problem.call_args[0], (
            "The documentation wasn't created",
            "/x/a.xml: No such file or directory."))
        self.assertFalse(self.state().is_running_b)

    @covers("LLFR-00440", "LLFR-00495", "LLFR-00439", "LLFR-00446",
            "LLFR-00445")
    def test_the_choices(self) -> None:
        """Invalid files are refused, and a change is unsaved.

        Inputs: none.
        Outputs: none.
        """
        bad_str = write_cells(os.path.join(self.root_str, "bad.mat"),
                              {"other": [["a"]]})
        good_str = os.path.join(self.root_str, "EnvFilter_s.mat")
        write_sample_filter(good_str, [0.0], (0.0, 1.0))
        self.view.ask_sub_filter.return_value = bad_str
        self.controller.choose_sub_filter()
        self.view.ask_definition.return_value = bad_str
        self.controller.choose_definition()
        self.assertEqual(self.view.show_file_problem.call_count, 2)
        self.assertFalse(self.session_controller.has_unsaved_changes())
        self.view.ask_sub_filter.return_value = good_str
        self.controller.choose_sub_filter()
        self.assertEqual(self.controller.choice().sub_filter_path_str,
                         good_str)
        self.assertTrue(self.session_controller.has_unsaved_changes())
        self.controller.change_choice(sub_filter_path_str="")
        self.assertFalse(self.session_controller.has_unsaved_changes())
        self.choose_folder()
        self.session_controller.view.ask_unsaved_changes.return_value = (
            "discard")
        self.session_controller.new_session()
        self.assertEqual(self.controller.choice(), Session().documentation)

    @covers("LLFR-00482")
    def test_closing_during_the_generation(self) -> None:
        """Only then does the user have to confirm.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(self.controller.may_close())
        self.view.confirm.assert_not_called()
        self.choose_folder()
        self.controller.start_generation()
        for answer_b in (True, False):
            self.view.confirm.return_value = answer_b
            self.assertEqual(self.controller.may_close(), answer_b)


class DefinitionTest(unittest.TestCase):
    """Create and edit a summary table definition."""

    def setUp(self) -> None:
        """Write an index and create the controller.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.view = mock.Mock()
        self.view.ask_index.return_value = write_sample_index(
            os.path.join(folder.name, "Index_i.mat"),
            {"plm_a.mat": [0.0, 1.0, 2.0]}, ["flap", "Alt", "eas"])
        self.controller = TableDefinitionController(self.view)

    @covers("LLFR-00485", "LLFR-00486", "LLFR-00487", "LLFR-00488",
            "LLFR-00489")
    def test_the_variables(self) -> None:
        """They are added at the end, and don't depend on the index.

        Inputs: none.
        Outputs: none.
        """
        controller = self.controller
        controller.choose_index()
        controller.add_variables(["eas"])
        controller.move_variables(["flap", "eas"], "definition")
        self.assertEqual(controller.variable_list, ["eas", "flap"])
        self.assertEqual(controller.available_variables(), ["Alt"])
        self.view.ask_index.return_value = write_sample_index(
            os.path.join(self.root_str, "Index_j.mat"),
            {"plm_a.mat": [0.0]}, ["mach"])
        controller.choose_index()
        self.assertEqual(controller.variable_list, ["eas", "flap"])
        self.assertEqual(controller.available_variables(), ["mach"])
        controller.move_variables(["eas"], "available")
        controller.index_variable_list = []
        controller.remove_variables(["flap"])
        self.assertEqual(controller.variable_list, [])

    @covers("LLFR-00492", "LLFR-00493", "LLFR-00496", "LLFR-00497",
            "LLFR-00495", "LLFR-00442")
    def test_the_file(self) -> None:
        """Its prefix, its replacement, its changes and its opening.

        Inputs: none.
        Outputs: none.
        """
        controller, view = self.controller, self.view
        self.assertFalse(controller.save_definition())
        view.show_problem.assert_called_once()
        controller.add_variables(["eas"])
        view.ask_definition_to_save.return_value = os.path.join(
            self.root_str, "d.mat")
        path_str = os.path.join(self.root_str, "SummaryTableDefinition_d.mat")
        self.assertTrue(controller.save_definition())
        self.assertEqual(read_definition(path_str), ["eas"])
        self.assertEqual(controller.definition_path_str, path_str)
        controller.add_variables(["Alt"])
        view.ask_replacement.return_value = False
        self.assertFalse(controller.save_definition())
        view.ask_unsaved_definition.return_value = "cancel"
        for action in (controller.new_definition, controller.open_definition,
                       lambda: controller.open_path("/other.mat")):
            action()
            self.assertEqual(controller.variable_list, ["eas", "Alt"])
        # The file that is already open keeps its changes.
        view.ask_unsaved_definition.reset_mock()
        controller.open_path(path_str)
        view.ask_unsaved_definition.assert_not_called()
        self.assertEqual(controller.variable_list, ["eas", "Alt"])
        view.ask_unsaved_definition.return_value = "discard"
        controller.open_path("/other.mat")
        view.show_file_problem.assert_called_once()
        self.assertEqual(controller.variable_list, ["eas", "Alt"])
        view.ask_definition_to_edit.return_value = path_str
        controller.open_definition()
        self.assertEqual(controller.variable_list, ["eas"])
        controller.new_definition()
        self.assertEqual((controller.variable_list,
                          controller.definition_path_str), ([], ""))


if __name__ == "__main__":
    unittest.main()
