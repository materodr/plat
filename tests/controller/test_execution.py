"""Tests of the execution that creates the SISO matrices (HLFR-00100)."""

import dataclasses
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np
import scipy.io

from tests.mat_samples import (
    write_model, write_sample_filter, write_sample_index)
from tests.matlab_samples import write_matlab
from tests.support import covers

from controller.execution_controller import ExecutionController
from controller.matlab_controller import MatlabController
from controller.session_controller import SessionController
from model.analysis import AnalysisElement
from model.envelope_filter_file import read_envelope_filter
from model.execution import DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR
from model.mat_cells import cell_rows, read_mat_file
from model.model_index import create_folder_index
from model.result_files import without_date
from model.session import ExecutionOptions, FilterChoice
from model.siso_matrix import (
    case_models, choice_names, find_saved, target_paths)


@unittest.skipIf(sys.platform == "win32", "the stand-in is a shell script")
class ExecutionTest(unittest.TestCase):
    """Run cases with a program in the place of MATLAB."""

    def setUp(self) -> None:
        """Write two models, their index, a filter and two managers.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.model_str = os.path.join(folder.name, "models")
        self.output_str = os.path.join(folder.name, "out")
        os.makedirs(self.output_str)
        write_model(self.model_str, "plm_a.mat", 0.0, 100.0)
        write_model(self.model_str, "sub/plm_b.mat", 10.0, 200.0)
        self.index_str = write_sample_index(
            os.path.join(folder.name, "Index_i.mat"),
            {"plm_a.mat": [0.0, 100.0], "plm_b.mat": [10.0, 200.0]})
        self.filter_str = os.path.join(folder.name, "EnvFilter_f.mat")
        write_sample_filter(self.filter_str, [0.0, 10.0, 20.0],
                            (0.0, 1000.0))
        self.name_list = list(
            read_envelope_filter(self.filter_str)[1].values())
        self.program_str = write_matlab(os.path.join(folder.name, "matlab"))
        self.background_list = []
        self.view = mock.Mock()
        self.view.run_in_background = (
            lambda task, when_done:
            self.background_list.append((task, when_done)))
        self.view.confirm.return_value = True
        self.view.ask_old_files.return_value = "keep"
        self.view.ask_changed_versions.return_value = "reuse"
        self.view.move_to_trash.side_effect = self.fake_trash
        self.date_str = "_Dec-27-2026_13h05"
        patcher = mock.patch("controller.execution_controller.date_text",
                             side_effect=lambda moment: self.date_str)
        patcher.start()
        self.addCleanup(patcher.stop)
        matlab_view = mock.Mock()
        matlab_view.last_matlab.return_value = self.program_str
        self.matlab_controller = MatlabController(matlab_view)
        self.addCleanup(self.matlab_controller.close)
        self.session_controller = SessionController(mock.Mock())
        self.controller = ExecutionController(
            self.session_controller, self.matlab_controller, self.view)

    def fake_trash(self, path_list: list) -> list:
        """Remove files in the place of the trash.

        Inputs:
            path_list: their paths.
        Outputs: the paths that couldn't be removed: none.
        """
        for path_str in path_list:
            os.unlink(path_str)
        return []

    def all_names(self) -> list:
        """List every file of the output folder.

        Inputs: none.
        Outputs: their names, sorted.
        """
        return sorted(name_str for _, _, name_list
                      in os.walk(self.output_str) for name_str in name_list)

    def choice(self, *name_tuple) -> FilterChoice:
        """Make the choices of an element with the filter.

        Inputs:
            name_tuple: the ticked configurations.
        Outputs: the choices.
        """
        return FilterChoice(self.model_str, self.index_str, self.filter_str,
                            name_tuple)

    def analyses(self, *pair_tuple) -> tuple:
        """Make the elements of an analysis set.

        Inputs:
            pair_tuple: tuples (manager name, SISO system, analysis).
        Outputs: the elements.
        """
        return tuple(AnalysisElement(os.path.join(self.root_str, manager_str),
                                     siso_str, analysis_str)
                     for manager_str, siso_str, analysis_str in pair_tuple)

    def add(self, choice: FilterChoice, *pair_tuple) -> None:
        """Add the cases of one element to the list.

        Inputs:
            choice: the element of the filter set.
            pair_tuple: see analyses; BL with two analyses by default.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.controller.session(), filter_set_tuple=(choice,),
            analysis_set_tuple=self.analyses(*(pair_tuple or (
                ("a.m", "BL", "Bode"), ("a.m", "BL", "Nichols")))),
            output_folder_path_str=self.output_str,
            options=ExecutionOptions(saves_plots_b=True)))
        self.controller.add_cases()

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

    def run_case(self) -> None:
        """Do all that waits for the case that is running.

        Inputs: none.
        Outputs: none.
        """
        running_i = self.states().index(RUNNING_STR)
        while self.states()[running_i] == RUNNING_STR:
            self.run_task()

    def reused(self) -> list:
        """Tell which cases reuse a SISO matrix.

        Inputs: none.
        Outputs: a bool for each case, in the order of the list.
        """
        return [progress.is_reused_b for progress
                in self.controller.progress_dict.values()]

    def run_all(self) -> None:
        """Click play and wait until the execution ends.

        Inputs: none.
        Outputs: none.
        """
        self.controller.start_execution()
        while self.background_list:
            self.run_task()

    def states(self) -> list:
        """Return the state of each case.

        Inputs: none.
        Outputs: the states, in the order of the list.
        """
        return [progress.state_str for progress
                in self.controller.progress_dict.values()]

    def last_state(self):
        """Return what the view was told last.

        Inputs: none.
        Outputs: the ExecutionState.
        """
        return self.view.show_execution.call_args[0][1]

    def saved_names(self) -> list:
        """List the SISO matrix files of the output folder.

        Inputs: none.
        Outputs: their relative paths without the dates, sorted.
        """
        return sorted(without_date(
            os.path.relpath(saved.path_str, self.output_str))
                      for saved in find_saved(self.output_str))

    @covers("LLFR-00286", "LLFR-00287", "LLFR-00301", "LLFR-00304",
            "LLFR-00305", "LLFR-00308", "LLFR-00310", "LLFR-00311",
            "LLFR-00313", "LLFR-00327", "LLFR-00668")
    def test_the_files_of_the_cases(self) -> None:
        """One subfolder each, with the matrix and the information.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        for progress in self.controller.progress_dict.values():
            self.assertTrue(progress.has_matrix_b)
            self.assertTrue(progress.has_plots_b)
        folder_list = [f"a_EnvFilter_f_{name_str}"
                       for name_str in self.name_list[:2]]
        self.assertEqual(self.saved_names(), sorted(
            os.path.join(name_str, f"Siso_Matrix_{name_str}.mat")
            for name_str in folder_list))
        content_dict = read_mat_file(os.path.join(
            self.output_str, folder_list[0],
            f"Siso_Matrix_{folder_list[0]}{self.date_str}.mat"))
        self.assertEqual(cell_rows(content_dict["siso_matrix"]),
                         [["model", "BL"], ["plm_a.mat", 1.0]])
        self.assertEqual(cell_rows(content_dict["information"]), [
            *(row for name_str, path_str in (
                ("model folder", self.model_str), ("index", self.index_str),
                ("envelope filter", self.filter_str))
              for row in ([name_str, path_str],
                          [f"{name_str} version control", "none"],
                          [f"{name_str} link", ""],
                          [f"{name_str} revision", ""])),
            ["configuration", self.name_list[0]],
            ["analysis model manager", os.path.join(self.root_str, "a.m")],
            ["analysis", "BL, Bode"], ["analysis", "BL, Nichols"]])
        self.assertEqual(cell_rows(content_dict["subindex"]),
                         [["model", "flap", "Alt"], ["plm_a.mat", 0.0, 100.0]])
        self.view.show_problem.assert_not_called()

    @covers("LLFR-00450", "LLFR-00500")
    def test_the_information_of_the_manager(self) -> None:
        """Both files have it, and the KPIs name their SISO matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        name_str = f"a_EnvFilter_f_{self.name_list[0]}"
        matrix_dict, kpi_dict = [
            read_mat_file(os.path.join(
                self.output_str, name_str,
                f"{prefix_str}{name_str}{self.date_str}.mat"))
            for prefix_str in ("Siso_Matrix_", "PartialKPIMatrix_")]
        for content_dict in (matrix_dict, kpi_dict):
            self.assertEqual(cell_rows(content_dict["manager_information"]), [
                ["analysis model manager", "a.m"],
                ["analysis model", "sample.slx"],
                ["analysis model link", ""]])
        self.assertEqual(
            cell_rows(kpi_dict["information"]),
            cell_rows(matrix_dict["information"]) + [
                ["SISO matrix file",
                 f"Siso_Matrix_{name_str}{self.date_str}.mat"]])

    @covers("LLFR-00479")
    def test_another_task_keeps_it_from_starting(self) -> None:
        """The play button says which one.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.controller.busy_reason = lambda: "Wait for the other."
        self.controller.start_execution()
        self.assertFalse(self.controller.is_running_b)
        self.assertEqual(self.view.show_problem.call_args[0][1],
                         "Wait for the other.")

    @covers("LLFR-00308", "LLFR-00309", "LLFR-00310", "LLFR-00327",
            "LLFR-00684", "LLFR-00685")
    def test_the_names_of_the_subfolders(self) -> None:
        """Another case of the same name gets a number.

        Inputs: none.
        Outputs: none.
        """
        self.add(FilterChoice(self.model_str))
        self.add(FilterChoice(self.model_str), ("a.m", "BL", "Bode"))
        self.add(FilterChoice(self.model_str, self.index_str),
                 ("a.m", "BL", "Bode"), ("b.m", "BL", "Bode"))
        self.run_all()
        expected_list = [
            "a+b_Index_i/Siso_Matrix_a+b_Index_i_a.mat",
            "a+b_Index_i/Siso_Matrix_a+b_Index_i_b.mat",
            "a_models/Siso_Matrix_a_models.mat",
            "a_models_2/Siso_Matrix_a_models_2.mat"]
        self.assertEqual(self.saved_names(), expected_list)
        # Each one finds its own subfolder again.
        self.run_all()
        self.assertEqual(self.saved_names(), expected_list)

    @covers("LLFR-00295", "LLFR-00407", "LLFR-00411", "LLFR-00415")
    def test_running_again_asks_about_the_old_files(self) -> None:
        """A cancel changes nothing, and a keep adds new files.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.view.ask_old_files.assert_not_called()
        old_list = self.all_names()
        self.assertEqual(len(old_list), 4)
        self.assertTrue(all(self.date_str + "." in name_str
                            for name_str in old_list))
        self.date_str = "_Jan-02-2027_00h00"
        self.view.ask_old_files.return_value = "cancel"
        self.run_all()
        self.view.ask_old_files.assert_called_once_with(4, None)
        self.assertEqual(self.states(), [DONE_STR])
        self.assertFalse(self.last_state().is_running_b)
        self.assertEqual(self.all_names(), old_list)
        self.view.ask_old_files.return_value = "keep"
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR])
        self.assertEqual(len(self.all_names()), 8)
        self.assertTrue(set(old_list) < set(self.all_names()))

    @covers("LLFR-00408", "LLFR-00409", "LLFR-00410")
    def test_the_old_files_are_cleared(self) -> None:
        """Only those of the executions, in every subfolder.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        first_str, second_str = (
            os.path.join(self.output_str, f"a_EnvFilter_f_{name_str}")
            for name_str in self.name_list[:2])
        for path_str in (os.path.join(first_str, "notes.txt"),
                         os.path.join(self.output_str, "Siso_Matrix_x.mat")):
            open(path_str, "w").close()
        self.controller.remove_cases([1])
        self.date_str = "_Jan-02-2027_00h00"
        self.view.ask_old_files.return_value = "clear"
        self.run_all()
        self.view.ask_old_files.assert_called_once_with(8, None)
        self.assertFalse(os.path.exists(second_str))
        name_list = os.listdir(first_str)
        self.assertEqual(len(name_list), 5)
        self.assertIn("notes.txt", name_list)
        self.assertTrue(all(self.date_str in name_str for name_str
                            in name_list if name_str != "notes.txt"))
        self.assertTrue(os.path.exists(
            os.path.join(self.output_str, "Siso_Matrix_x.mat")))

    @covers("LLFR-00407", "LLFR-00415")
    def test_only_the_reused_matrices_stay(self) -> None:
        """They keep their date, and the new results have another one.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.set_reuse(True)
        self.date_str = "_Jan-02-2027_00h00"
        self.view.ask_old_files.return_value = "clear"
        self.run_all()
        self.view.ask_old_files.assert_called_once_with(3, 1)
        self.assertEqual(self.states(), [DONE_STR])
        self.assertEqual(self.reused(), [True])
        self.assertEqual(
            [name_str.startswith("Siso_Matrix_") for name_str
             in self.all_names() if "Dec-27-2026" in name_str], [True])
        self.assertEqual(len(self.all_names()), 4)

    def kpi_rows(self, name_str: str) -> list:
        """Read a cell matrix of each partial KPI matrix file.

        Inputs:
            name_str: the name of the matrix.
        Outputs: its rows in each file, in the order of the names.
        """
        return [cell_rows(read_mat_file(os.path.join(
            folder_str, file_str))[name_str])
                for folder_str, _, name_list in sorted(
                    os.walk(self.output_str))
                for file_str in sorted(name_list)
                if file_str.startswith("PartialKPIMatrix_")]

    @covers("LLFR-00416", "LLFR-00417", "LLFR-00418", "LLFR-00422")
    def test_the_subindex_of_an_index_file(self) -> None:
        """It has only the models of the case, and needs the file.

        Inputs: none.
        Outputs: none.
        """
        self.add_model()
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.assertEqual(self.kpi_rows("subindex"), [[
            ["model", "flap", "Alt"], ["plm_a.mat", 0.0, 100.0],
            ["plm_c.mat", 0.0, 100.0]]])
        self.assertEqual(
            [row[0] for row in self.kpi_rows("partial_kpi_matrix")[0]],
            ["model", "plm_a.mat", "plm_c.mat"])
        os.unlink(self.index_str)
        self.run_all()
        self.assertEqual(self.states(), [FAILED_STR])
        self.assertIn("Index_i.mat",
                      self.view.show_problem.call_args[0][1])

    @covers("LLFR-00419", "LLFR-00420", "LLFR-00421")
    def test_the_subindex_without_an_index_file(self) -> None:
        """One index of the folder serves all its cases.

        Inputs: none.
        Outputs: none.
        """
        write_model(self.model_str, "plm_z.mat", 5.0)
        self.add(FilterChoice(self.model_str))
        self.add(FilterChoice(self.model_str), ("a.m", "BL", "Bode"))
        with mock.patch("model.siso_matrix.create_folder_index",
                        side_effect=create_folder_index) as create_mock:
            self.run_all()
            self.assertEqual(self.states(), [DONE_STR] * 2)
            create_mock.assert_called_once()
            self.run_all()
            self.assertEqual(create_mock.call_count, 2)
        first, second = self.kpi_rows("subindex")
        self.assertEqual(first[0], ["model", "flap", "Alt"])
        self.assertEqual(
            {row[0]: row[1:] for row in first[1:] if row[0] != "plm_z.mat"},
            {"plm_a.mat": [0.0, 100.0], "plm_b.mat": [10.0, 200.0]})
        # LLFR-00030: it lacks a variable, so the index skipped it.
        for rows in (first, second):
            lost_row, = [row for row in rows if row[0] == "plm_z.mat"]
            self.assertTrue(all(np.isnan(value) for value in lost_row[1:]))
        self.assertEqual(self.kpi_rows("subindex_ranges")[0][1:],
                         [["flap", 0.0, 10.0], ["Alt", 100.0, 200.0]])

    @covers("LLFR-00412", "LLFR-00413")
    def test_the_files_of_ended_cases_stay(self) -> None:
        """A new case clears only the others; a stop asks nothing.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        old_list = self.all_names()
        self.view.ask_old_files.return_value = "clear"
        self.add(self.choice(self.name_list[1]))
        self.date_str = "_Jan-02-2027_00h00"
        self.run_all()
        self.view.ask_old_files.assert_not_called()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertTrue(set(old_list) < set(self.all_names()))
        self.view.ask_old_files.return_value = "keep"
        self.controller.start_execution()
        self.run_case()
        self.controller.pause_execution()
        self.background_list.clear()
        self.view.ask_old_files.reset_mock()
        self.run_all()
        self.view.ask_old_files.assert_not_called()
        self.assertEqual(self.states(), [DONE_STR] * 2)

    @covers("LLFR-00414")
    def test_a_file_that_cannot_be_cleared(self) -> None:
        """The execution doesn't start, and the file is named.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.view.ask_old_files.return_value = "clear"
        self.view.move_to_trash.side_effect = lambda path_list: path_list[:1]
        self.controller.start_execution()
        self.assertFalse(self.last_state().is_running_b)
        self.assertIn(self.view.move_to_trash.call_args[0][0][0],
                      self.view.show_problem.call_args[0][1])

    @covers("LLFR-00298", "LLFR-00306", "LLFR-00307", "LLFR-00329",
            "LLFR-00330")
    def test_a_failed_case_does_not_stop_the_others(self) -> None:
        """No model, a failing manager and a missing file are told.

        Inputs: none.
        Outputs: none.
        """
        missing_str = os.path.join(self.root_str, "Index_x.mat")
        self.add(self.choice(self.name_list[2]))
        self.add(self.choice(self.name_list[0]), ("fails.m", "BL", "Bode"))
        self.add(self.choice(self.name_list[0]), ("closes.m", "BL", "Bode"))
        self.add(FilterChoice(self.model_str, missing_str))
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.assertEqual(self.states(), [FAILED_STR] * 4 + [DONE_STR])
        problem_list = [progress.problem_str for progress
                        in self.controller.progress_dict.values()]
        for problem_str, text_str in zip(problem_list, (
                "No linear model", "fails.m: Its method", "closes.m: MATLAB",
                "Index_x.mat")):
            self.assertIn(text_str, problem_str)
        self.view.show_problem.assert_called_once()
        title_str, text_str = self.view.show_problem.call_args[0]
        self.assertIn("4", title_str)
        for problem_str in problem_list:
            self.assertIn(problem_str, text_str)

    @covers("LLFR-00289", "LLFR-00290", "LLFR-00293", "LLFR-00294",
            "LLFR-00326")
    def test_stop_and_continue(self) -> None:
        """The interrupted one runs again; the other keeps its matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.assertFalse(self.last_state().is_running_b)
        self.controller.start_execution()
        self.run_case()
        self.assertEqual(self.states(), [WAITING_STR, RUNNING_STR])
        self.assertTrue(self.last_state().is_running_b)
        link = self.matlab_controller.link
        self.assertTrue(link.is_running())
        self.controller.pause_execution()
        self.assertFalse(link.is_running())
        self.assertEqual(self.states(), [WAITING_STR, WAITING_STR])
        self.assertTrue(self.last_state().is_paused_b)
        # What the stopped run still gives changes nothing.
        self.run_task()
        self.assertEqual(self.states(), [WAITING_STR, WAITING_STR])
        self.assertEqual(len(self.saved_names()), 1)
        self.controller.start_execution()
        self.assertEqual(self.states(), [WAITING_STR, RUNNING_STR])
        while self.background_list:
            self.run_task()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        self.assertFalse(self.last_state().is_running_b)
        self.assertFalse(self.last_state().is_paused_b)

    @covers("LLFR-00424", "LLFR-00407")
    def test_the_matrices_come_before_the_analyses(self) -> None:
        """MATLAB does all its work first, and each case keeps its date.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.controller.start_execution()
        self.date_str = "_Jan-02-2027_00h00"
        self.run_task()
        self.assertEqual(self.states(), [WAITING_STR, RUNNING_STR])
        self.assertEqual(self.last_state().model_numbers(), (1, 0, 2))
        self.run_task()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
        self.assertEqual(self.last_state().model_numbers(), (2, 0, 2))
        self.assertEqual(len(self.all_names()), 2)
        while self.background_list:
            self.run_task()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertEqual(self.last_state().model_numbers(), (2, 2, 2))
        self.assertEqual(["Dec-27-2026" in name_str for folder_str
                          in sorted(os.listdir(self.output_str))
                          for name_str in os.listdir(
                              os.path.join(self.output_str, folder_str))],
                         [True] * 4 + [False] * 4)

    @covers("LLFR-00425", "LLFR-00289")
    def test_a_stop_keeps_the_created_matrices(self) -> None:
        """MATLAB only creates what is missing.

        Inputs: none.
        Outputs: none.
        """
        for is_reuse_b in (False, True):
            self.controller.remove_cases([0, 1])
            self.controller.set_reuse(False)
            self.add(self.choice(*self.name_list[:2]))
            self.controller.start_execution()
            self.run_task()
            self.controller.pause_execution()
            self.background_list.clear()
            self.assertEqual(
                [progress.has_matrix_b for progress
                 in self.controller.progress_dict.values()], [True, False])
            self.controller.set_reuse(is_reuse_b)
            path_tuple = next(iter(
                self.controller.progress_dict.values())).matrix_path_tuple
            self.controller.start_execution()
            self.assertEqual(self.states()[0], WAITING_STR)
            self.run_task()
            # A stop during the analyses keeps the matrices too.
            self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
            self.controller.pause_execution()
            self.background_list.clear()
            with mock.patch("controller.execution_controller."
                            "create_matrices") as create_mock:
                self.run_all()
                create_mock.assert_not_called()
            self.assertEqual(self.states(), [DONE_STR] * 2)
            self.assertEqual(next(iter(self.controller.progress_dict
                                       .values())).matrix_path_tuple,
                             path_tuple)
            for folder_str in os.listdir(self.output_str):
                shutil.rmtree(os.path.join(self.output_str, folder_str))

    @covers("LLFR-00425", "LLFR-00317")
    def test_what_a_stop_left_can_become_useless(self) -> None:
        """Another folder or a lost file needs a new SISO matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        for change in (
                lambda path_str: os.unlink(path_str),
                lambda path_str: self.session_controller.change_session(
                    dataclasses.replace(self.controller.session(),
                                        output_folder_path_str=self.root_str))
                ):
            self.controller.start_execution()
            self.run_task()
            self.controller.pause_execution()
            self.background_list.clear()
            first = next(iter(self.controller.progress_dict.values()))
            change(first.matrix_path_tuple[0])
            self.controller.start_execution()
            self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
            self.assertFalse(self.last_state().model_numbers()[0])
            self.controller.cancel_execution()
            self.background_list.clear()

    @covers("LLFR-00291", "LLFR-00292", "LLFR-00294")
    def test_cancel(self) -> None:
        """Every case waits again, and the files stay for now.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.controller.start_execution()
        self.run_task()
        self.controller.cancel_execution()
        self.run_task()
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.assertFalse(any(progress.has_matrix_b for progress
                             in self.controller.progress_dict.values()))
        self.assertFalse(self.last_state().is_paused_b)
        self.assertEqual(len(self.saved_names()), 1)
        self.controller.start_execution()
        self.controller.pause_execution()
        self.controller.cancel_execution()
        self.assertFalse(self.last_state().is_paused_b)

    @covers("LLFR-00331", "LLFR-00303")
    def test_a_matlab_that_cannot_start(self) -> None:
        """The execution stops with one message and can be tried again.

        Inputs: none.
        Outputs: none.
        """
        broken_str = os.path.join(os.path.dirname(self.program_str),
                                  "broken")
        open(broken_str, "w").close()
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.assertIn("License",
                      self.view.show_problem.call_args[0][1])
        self.view.show_problem.assert_called_once()
        self.assertTrue(self.matlab_controller.has_failed_b)
        os.unlink(broken_str)
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertFalse(self.matlab_controller.has_failed_b)

    @covers("LLFR-00333", "LLFR-00334", "LLFR-00335", "LLFR-00337")
    def test_the_number_of_linear_models(self) -> None:
        """It is counted at the add and again at the play.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0], self.name_list[2]))
        self.add(FilterChoice(self.model_str, "/not/there.mat"))
        self.assertEqual(
            list(self.last_state().model_count_dict.values()), [1, 0, None])
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_c.mat": [0.0, 100.0]})
        self.controller.start_execution()
        self.assertEqual(
            list(self.last_state().model_count_dict.values()), [2, 0, None])
        self.assertEqual(self.last_state().model_numbers(), (0, 0, 2))
        self.run_task()
        self.assertEqual(self.last_state().model_numbers(), (2, 0, 2))

    @covers("LLFR-00300")
    def test_closing_during_the_execution(self) -> None:
        """The app asks only while it runs.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(self.controller.may_close())
        self.view.confirm.assert_not_called()
        self.add(self.choice(self.name_list[0]))
        self.controller.start_execution()
        self.view.confirm.return_value = False
        self.assertFalse(self.controller.may_close())
        self.assertTrue(self.last_state().is_running_b)

    def reused_now(self) -> list:
        """Tick the reuse again, with every case waiting.

        Inputs: none.
        Outputs: whether each case is reused after the click.
        """
        self.controller.set_reuse(False)
        self.controller.cancel_execution()
        self.controller.set_reuse(True)
        return self.reused()

    def reason(self) -> str:
        """Return the last message about the reuse.

        Inputs: none.
        Outputs: its text.
        """
        return self.view.show_problem.call_args[0][1]

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00317", "LLFR-00335",
            "LLFR-00349", "LLFR-00663", "LLFR-00664", "LLFR-00665",
            "LLFR-00669")
    def test_what_a_saved_matrix_needs(self) -> None:
        """All the models that pass, their values and the systems.

        Inputs: none.
        Outputs: none.
        """
        self.add_model()
        self.add(self.choice(self.name_list[0]))
        self.controller.set_reuse(True)
        self.assertEqual(self.reused(), [False])
        self.view.show_problem.assert_called_once()
        self.run_all()
        self.assertEqual(self.reused_now(), [True])
        # LLFR-00317: without the tick, nothing is reused.
        self.controller.set_reuse(False)
        self.assertEqual(self.reused(), [False])
        # Fewer models pass now: the matrix is enough, and the results
        # have only those.
        write_sample_filter(self.filter_str, [0.0, 10.0, 20.0],
                            (0.0, 150.0))
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_c.mat": [0.0, 160.0]})
        self.assertEqual(self.reused_now(), [True])
        self.assertEqual(
            list(self.last_state().model_count_dict.values()), [1])
        self.date_str = "_Jan-02-2027_00h00"
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR])
        self.assertEqual(
            [[row[0] for row in rows]
             for rows in self.kpi_rows("partial_kpi_matrix")],
            [["model", "plm_a.mat", "plm_c.mat"], ["model", "plm_a.mat"]])
        # A model that passes now and isn't in the matrix.
        write_model(self.model_str, "plm_d.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_d.mat": [0.0, 100.0]})
        self.assertEqual(self.reused_now(), [False])
        self.assertEqual(self.reason(), f"a, EnvFilter_f, "
                         f"{self.name_list[0]}: it lacks 1 linear model(s) "
                         "that pass the filters now")
        # LLFR-00335: the number is that of now.
        self.assertEqual(
            list(self.last_state().model_count_dict.values()), [2])
        # Another trim value of a model that is there.
        write_sample_index(self.index_str, {"plm_a.mat": [0.0, 101.0]})
        self.assertEqual(self.reused_now(), [False])
        self.assertIn("the trim values of 1 linear model(s)", self.reason())
        # Other analyses need only their SISO systems.
        write_sample_index(self.index_str, {"plm_a.mat": [0.0, 100.0]})
        for siso_str, is_reused_b in (("BL", True), ("cmd", False)):
            self.controller.remove_cases([0])
            self.add(self.choice(self.name_list[0]),
                     ("a.m", siso_str, "Poles map"))
            self.assertEqual(self.reused_now(), [is_reused_b])
        self.assertIn("it lacks cmd", self.reason())

    @covers("LLFR-00662", "LLFR-00666")
    def test_only_the_subfolders_of_the_case(self) -> None:
        """Another filter or manager gets a new SISO matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        other_str = os.path.join(self.root_str, "EnvFilter_other.mat")
        shutil.copy(self.filter_str, other_str)
        self.controller.remove_cases([0])
        self.add(dataclasses.replace(
            self.choice(self.name_list[0]),
            envelope_filter_path_str=other_str))
        self.add(self.choice(self.name_list[0]), ("b.m", "BL", "Bode"))
        # The same names, with a manager and models of other folders.
        self.add(self.choice(self.name_list[0]), ("x/a.m", "BL", "Bode"))
        folder_str = os.path.join(self.root_str, "more", "models")
        shutil.copytree(self.model_str, folder_str)
        self.add(dataclasses.replace(self.choice(self.name_list[0]),
                                     folder_path_str=folder_str))
        self.assertEqual(self.reused_now(), [False] * 4)
        for text_str in ("another analysis model manager",
                         "another model folder"):
            self.assertIn(text_str, self.reason())
        # A numbered subfolder of the case counts too.
        name_str, = os.listdir(self.output_str)
        os.rename(os.path.join(self.output_str, name_str),
                  os.path.join(self.output_str, f"{name_str}_7"))
        self.add(self.choice(self.name_list[0]))
        self.assertEqual(self.reused_now(), [False] * 4 + [True])

    def write_versions(self, manager_revision="1" * 40,
                       model_revision=12.0, control_str="Git") -> None:
        """Choose the versions that the managers give from now on.

        Inputs:
            manager_revision, model_revision: the revisions of the manager
                and of its analysis model.
            control_str: the version control of both.
        Outputs: none.
        """
        row_list = []
        for kind_str, name_str, revision in (
                ("analysis model manager", "a.m", manager_revision),
                ("analysis model", "sample.slx", model_revision)):
            row_list += [[kind_str, name_str],
                         [f"{kind_str} version control", control_str],
                         [f"{kind_str} link", ""],
                         [f"{kind_str} revision", revision]]
        with open(os.path.join(self.root_str, "versions.json"), "w",
                  encoding="utf-8") as version_file:
            json.dump(row_list, version_file)

    def asked(self) -> str:
        """Run the cases and return what the user was asked.

        Inputs: none.
        Outputs: the texts of the question, or "" without one.
        """
        self.view.ask_changed_versions.reset_mock()
        self.run_all()
        if not self.view.ask_changed_versions.called:
            return ""
        self.view.ask_changed_versions.assert_called_once()
        return "\n".join(self.view.ask_changed_versions.call_args[0][0])

    @covers("LLFR-00672", "LLFR-00674", "LLFR-00678", "LLFR-00679",
            "LLFR-00680")
    def test_what_may_have_changed(self) -> None:
        """Each doubt is asked about; equal versions aren't.

        Inputs: none.
        Outputs: none.
        """
        # Later than the files of the linear models.
        self.date_str = "_Jan-02-2027_00h00"
        self.write_versions()
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.set_reuse(True)
        self.assertEqual(self.asked(), "")
        self.assertEqual(self.reused(), [True, True])
        self.assertEqual(self.states(), [DONE_STR] * 2)
        for argument_dict, text_str in (
                ({"manager_revision": "2" * 40},
                 "it was 11111111 and is now 22222222"),
                ({"model_revision": 13.0}, "it was 12 and is now 13"),
                ({"model_revision": "12 (modified)"},
                 "analysis model has changes that aren't committed"),
                ({"control_str": "none"}, "in neither Git nor SVN")):
            self.write_versions(**argument_dict)
            asked_str = self.asked()
            self.assertIn(text_str, asked_str)
            # One question names both cases.
            for name_str in self.name_list[:2]:
                self.assertIn(f"a, EnvFilter_f, {name_str}", asked_str)
        path_str = os.path.join(self.root_str, "versions.json")
        with open(path_str, "w", encoding="utf-8") as version_file:
            json.dump([], version_file)
        self.assertIn("no method get_information", self.asked())
        # Only the case of the linear model that was written later.
        self.write_versions()
        os.utime(os.path.join(self.model_str, "plm_a.mat"),
                 (4e9, 4e9))
        asked_str = self.asked()
        self.assertIn("written after the SISO matrix was created: plm_a.mat",
                      asked_str)
        self.assertNotIn(self.name_list[1], asked_str)

    @covers("LLFR-00678")
    def test_a_matrix_of_a_modified_manager(self) -> None:
        """The saved revision alone makes the app ask.

        Inputs: none.
        Outputs: none.
        """
        self.date_str = "_Jan-02-2027_00h00"
        self.add(self.choice(self.name_list[0]))
        self.controller.set_reuse(True)
        for argument_dict, text_str in (
                ({"manager_revision": "1 (modified)"},
                 "had changes that weren't committed"),
                ({"control_str": "none"}, "was in neither Git nor SVN")):
            self.write_versions(**argument_dict)
            self.run_all()
            self.write_versions()
            self.assertIn(text_str, self.asked())
            self.controller.set_reuse(False)
            shutil.rmtree(self.output_str)
            os.makedirs(self.output_str)
            self.controller.set_reuse(True)

    @covers("LLFR-00673", "LLFR-00675", "LLFR-00676")
    def test_the_answers_about_the_versions(self) -> None:
        """Create again uses MATLAB, and cancel changes nothing.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.set_reuse(True)
        old_dict = self.controller.progress_dict
        self.view.ask_changed_versions.return_value = "cancel"
        self.assertNotEqual(self.asked(), "")
        self.assertEqual(self.controller.progress_dict, old_dict)
        self.assertFalse(self.last_state().is_running_b)
        self.assertFalse(self.last_state().is_paused_b)
        self.view.ask_changed_versions.return_value = "create"
        self.date_str = "_Jan-02-2027_00h00"
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertEqual(self.reused(), [False, False])
        self.assertEqual(len(find_saved(self.output_str)), 4)
        # A pause or a cancel while the versions are read.
        for stop in (self.controller.pause_execution,
                     self.controller.cancel_execution):
            self.controller.set_reuse(True)
            self.view.ask_changed_versions.reset_mock()
            self.controller.start_execution()
            self.assertTrue(self.last_state().is_checking_b)
            stop()
            while self.background_list:
                self.run_task()
            self.view.ask_changed_versions.assert_not_called()
            self.assertFalse(self.last_state().is_running_b)

    @covers("LLFR-00866", "LLFR-00867", "LLFR-00868", "LLFR-00676")
    def test_the_old_files_are_asked_about_first(self) -> None:
        """The question comes before the check, without any progress.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.set_reuse(True)
        old_list = self.all_names()
        event_list = []

        def ask_files(*count_tuple) -> str:
            """Answer after a look at what the views show.

            Inputs:
                count_tuple: the numbers of the question.
            Outputs: the answer.
            """
            state = self.last_state()
            event_list.append(("files", state.is_running_b,
                               state.is_asking_b, count_tuple))
            return "clear"

        def ask_versions(text_list: list) -> str:
            """Answer after a look at the files.

            Inputs:
                text_list: the texts of the question.
            Outputs: the answer.
            """
            event_list.append(("versions", bool(text_list),
                               self.all_names() == old_list))
            return self.answer_str

        self.view.ask_old_files.side_effect = ask_files
        self.view.ask_changed_versions.side_effect = ask_versions
        self.date_str = "_Jan-02-2027_00h00"
        self.answer_str = "cancel"
        self.controller.start_execution()
        # Nothing has read the versions yet.
        self.assertEqual(event_list, [("files", False, True, (6, 2))])
        self.assertTrue(self.last_state().is_checking_b)
        self.assertFalse(self.last_state().is_asking_b)
        while self.background_list:
            self.run_task()
        self.assertEqual(event_list[1:], [("versions", True, True)])
        self.assertEqual(self.all_names(), old_list)
        # The next click asks again, and the files go at the end.
        event_list.clear()
        self.answer_str = "reuse"
        self.run_all()
        self.assertEqual([event_tuple[0] for event_tuple in event_list],
                         ["files", "versions"])
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertEqual(len(set(self.all_names()) & set(old_list)), 2)
        # A cancel of the first question reads no version.
        self.view.ask_old_files.side_effect = None
        self.view.ask_old_files.return_value = "cancel"
        old_dict = self.controller.progress_dict
        self.controller.start_execution()
        self.assertEqual(self.background_list, [])
        self.assertEqual(self.controller.progress_dict, old_dict)
        self.assertFalse(self.last_state().is_running_b)

    @covers("LLFR-00415", "LLFR-00866", "LLFR-00868")
    def test_only_the_files_of_the_question_are_cleared(self) -> None:
        """More files to clear after the check mean another question.

        Inputs: none.
        Outputs: none.
        """
        for is_changed_b, count_list in (
                (False, [(6, 2), (8, 0)]), (True, [(3, 1), (6, 2)])):
            with self.subTest(is_changed_b=is_changed_b):
                self.date_str = "_Jan-01-2027_00h00"
                self.controller.set_reuse(False)
                self.controller.change_cases(())
                self.view.ask_old_files.return_value = "clear"
                self.add(self.choice(*self.name_list[:2]))
                self.run_all()
                self.controller.set_reuse(True)
                self.view.ask_changed_versions.return_value = (
                    "reuse" if is_changed_b else "create")
                first, second = self.controller.session().case_tuple
                if is_changed_b:
                    # Only the second case waits.
                    self.controller.change_cases((first,))
                    self.controller.change_cases((first, second))
                self.view.ask_old_files.reset_mock()
                self.view.move_to_trash.reset_mock()
                self.date_str = "_Jan-02-2027_00h00"
                self.controller.start_execution()
                if is_changed_b:
                    self.controller.change_cases((dataclasses.replace(
                        first, analysis_tuple=first.analysis_tuple[:1]),
                        second))
                while self.background_list:
                    self.run_task()
                self.assertEqual(
                    [call[0] for call
                     in self.view.ask_old_files.call_args_list], count_list)
                self.view.move_to_trash.assert_called_once()
                self.assertEqual(
                    len(self.view.move_to_trash.call_args[0][0]),
                    count_list[-1][0])

    @covers("LLFR-00387", "LLFR-00672", "LLFR-00676")
    def test_a_case_that_changes_during_the_check(self) -> None:
        """The app goes on with the cases that the list has now.

        Inputs: none.
        Outputs: none.
        """
        for answer_str in ("reuse", "create", "cancel"):
            for place_i in (0, 1):
                for is_asking_b in (False, True):
                    with self.subTest(answer_str, place_i=place_i,
                                      is_asking_b=is_asking_b):
                        self.change_during_the_check(answer_str, place_i,
                                                     is_asking_b)

    def change_during_the_check(self, answer_str: str, place_i: int,
                                is_asking_b: bool) -> None:
        """Replace a case while the versions are checked.

        Inputs:
            answer_str: what the user answers.
            place_i: the place of the case.
            is_asking_b: True to do it while the question is open.
        Outputs: none.
        """
        self.controller.set_reuse(False)
        self.controller.change_cases(())
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.set_reuse(True)

        def change() -> None:
            """Take an analysis from the case, as LLFR-00387 does.

            Inputs: none.
            Outputs: none.
            """
            case_list = list(self.controller.session().case_tuple)
            case = case_list[place_i]
            case_list[place_i] = dataclasses.replace(
                case, analysis_tuple=case.analysis_tuple[:1])
            self.controller.change_cases(tuple(case_list))

        def answer(_: list) -> str:
            """Answer the question about the versions.

            Inputs: the texts of the question.
            Outputs: the answer.
            """
            if is_asking_b:
                change()
            return answer_str

        self.view.ask_changed_versions.side_effect = answer
        self.controller.start_execution()
        self.assertTrue(self.last_state().is_checking_b)
        if not is_asking_b:
            change()
        while self.background_list:
            self.run_task()
        self.view.ask_changed_versions.side_effect = None
        self.assertEqual(tuple(self.controller.progress_dict),
                         self.controller.session().case_tuple)
        self.assertFalse(self.last_state().is_running_b)
        # LLFR-00676: after a cancel only the changed case waits, as the
        # other one had ended before the click on play.
        self.assertEqual(self.states(), [
            WAITING_STR if answer_str == "cancel" and case_i == place_i
            else DONE_STR for case_i in range(2)])

    @covers("LLFR-00677")
    def test_the_answer_stays_after_a_pause(self) -> None:
        """The same SISO matrices aren't asked about again.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.set_reuse(True)
        self.controller.start_execution()
        self.run_task()
        self.view.ask_changed_versions.assert_called_once()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
        self.controller.pause_execution()
        self.background_list.clear()
        self.assertEqual(self.asked(), "")
        self.assertEqual(self.states(), [DONE_STR] * 2)
        # Another execution asks again.
        self.assertNotEqual(self.asked(), "")

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00318", "LLFR-00328")
    def test_play_runs_only_what_was_not_reused(self) -> None:
        """The newest matrix is used, and other files are ignored.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        first, second = self.controller.progress_dict
        path_str, = target_paths(self.output_str, first, self.date_str)
        self.controller.start_execution()
        self.run_case()
        self.controller.cancel_execution()
        self.run_task()
        folder_str = os.path.dirname(path_str)
        copy_name_str = "Siso_Matrix_copy_Jan-02-2027_00h00.mat"
        copy_str = os.path.join(folder_str, copy_name_str)
        with open(path_str, "rb") as old_file:
            content_bytes = old_file.read()
        # LLFR-00318: the one without a date is the oldest.
        for name_str in (copy_name_str, "Siso_Matrix_copy.mat",
                         "Siso_Matrix_copy_Dec-28-2026_23h59.mat",
                         "matrix.mat"):
            with open(os.path.join(folder_str, name_str), "wb") as new_file:
                new_file.write(content_bytes)
        # HLFR-00135: the date of the name counts, not that of the disk.
        os.utime(copy_str, (1, 1))
        self.controller.set_reuse(True)
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.assertEqual(self.reused(), [True, False])
        # LLFR-00316: only the case that still waits is named.
        self.assertEqual(self.view.show_problem.call_args[0][1],
                         f"a, EnvFilter_f, {self.name_list[1]}")
        self.assertEqual(
            self.controller.progress_dict[first].matrix_path_tuple,
            (copy_str,))
        self.controller.start_execution()
        # The versions of the reused matrix come first.
        self.run_task()
        # LLFR-00354: the reused matrix only needs its analyses, which
        # wait for the SISO matrix of the other case.
        self.assertEqual(self.states(), [WAITING_STR, RUNNING_STR])
        self.run_case()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
        with mock.patch.object(self.matlab_controller,
                               "current_link") as link_mock:
            while self.background_list:
                self.run_task()
            link_mock.assert_not_called()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertFalse(
            self.controller.progress_dict[second].is_reused_b)
        self.assertTrue(self.controller.progress_dict[first].is_reused_b)

    @covers("LLFR-00317")
    def test_another_output_folder_undoes_the_reuse(self) -> None:
        """What was created in the run stays done.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.cancel_execution()
        self.controller.set_reuse(True)
        self.assertEqual(self.reused(), [True])
        self.view.ask_output_folder.return_value = self.root_str
        self.controller.choose_output_folder()
        self.assertEqual(self.reused(), [False])

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00354")
    def test_the_reuse_stays_on(self) -> None:
        """New cases are looked for in silence, and play uses it too.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.remove_cases([0])
        self.controller.set_reuse(True)
        self.add(self.choice(*self.name_list[:2]))
        self.assertEqual(self.reused(), [True, False])
        self.view.show_problem.assert_not_called()
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.view.confirm.assert_not_called()
        self.view.show_problem.assert_not_called()
        # Everything is reused: play only runs the analyses again.
        with mock.patch("controller.execution_controller."
                        "create_matrices") as create_mock:
            self.run_all()
            create_mock.assert_not_called()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertEqual(self.reused(), [True, True])
        self.controller.set_reuse(False)
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.controller.start_execution()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])

    @covers("LLFR-00314", "LLFR-00317")
    def test_each_change_looks_again(self) -> None:
        """Each new tick looks for the matches again by itself.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.cancel_execution()
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_c.mat": [0.0, 100.0]})
        for change, is_reused_b in (
                (lambda: self.controller.set_reuse(True), False),
                (lambda: self.controller.set_reuse(False), False),
                (lambda: write_sample_index(self.index_str, {
                    "plm_a.mat": [0.0, 100.0]}), False),
                (lambda: self.controller.set_reuse(True), True)):
            change()
            self.assertEqual(self.reused(), [is_reused_b])

    def add_model(self) -> None:
        """Add another model to the first configuration.

        Inputs: none.
        Outputs: none.
        """
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_b.mat": [10.0, 200.0],
            "plm_c.mat": [0.0, 100.0]})

    @covers("LLFR-00328", "LLFR-00667")
    def test_a_matrix_without_cells(self) -> None:
        """A damaged file matches nothing and causes no error.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        path_str = find_saved(self.output_str)[0].path_str
        content_dict = scipy.io.loadmat(path_str)
        for name_str in ("information", "siso_types", "subindex"):
            scipy.io.savemat(path_str, {
                **{key_str: value for key_str, value in content_dict.items()
                   if not key_str.startswith("__")},
                name_str: np.empty((3, 0), dtype=object)})
            self.assertEqual(self.reused_now(), [False])

    @covers("LLFR-00350", "LLFR-00317")
    def test_the_play_checks_the_reused_cases_again(self) -> None:
        """A reused case whose models have changed runs too.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.cancel_execution()
        self.controller.set_reuse(True)
        self.add(self.choice(*self.name_list[:2]))
        self.assertEqual(self.reused(), [True, False])
        self.add_model()
        self.controller.start_execution()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
        while self.background_list:
            self.run_task()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        first = next(iter(self.controller.progress_dict.values()))
        self.assertFalse(first.is_reused_b)
        self.assertEqual(len(cell_rows(read_mat_file(
            first.matrix_path_tuple[0])["subindex"])), 3)

    @covers("LLFR-00330", "LLFR-00290")
    def test_a_failure_before_a_stop_is_told_at_the_end(self) -> None:
        """The message has the failed cases of the whole execution.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:3]))
        failed_case = list(self.controller.progress_dict)[2]
        self.controller.change_cases((
            failed_case, *list(self.controller.progress_dict)[:2]))
        self.controller.start_execution()
        self.run_task()
        self.assertEqual(self.states(),
                         [FAILED_STR, RUNNING_STR, WAITING_STR])
        self.controller.pause_execution()
        self.background_list.clear()
        self.view.show_problem.assert_not_called()
        self.run_all()
        self.assertEqual(self.states(), [FAILED_STR, DONE_STR, DONE_STR])
        self.view.show_problem.assert_called_once()
        self.assertIn("1 case(s) failed",
                      self.view.show_problem.call_args[0][0])

    @covers("LLFR-00316", "LLFR-00685")
    def test_the_reuse_without_an_output_folder(self) -> None:
        """There is no message, as nothing can be looked for yet.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.session_controller.change_session(dataclasses.replace(
            self.controller.session(), output_folder_path_str=""))
        self.controller.set_reuse(True)
        self.assertEqual(self.states(), [WAITING_STR])
        self.view.show_problem.assert_not_called()
        self.assertEqual(choice_names(FilterChoice(os.sep)), ["models"])

    @covers("LLFR-00662", "LLFR-00666")
    def test_the_reuse_with_several_managers(self) -> None:
        """Each manager needs a SISO matrix of its own.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]),
                 ("a.m", "BL", "Bode"), ("b.m", "BL", "Bode"))
        self.run_all()
        self.assertEqual(self.reused_now(), [True])
        path_str = next(saved.path_str for saved
                        in find_saved(self.output_str)
                        if "_b_Dec" in saved.path_str)
        os.unlink(path_str)
        self.assertEqual(self.reused_now(), [False])

    @covers("LLFR-00353", "LLFR-00385", "LLFR-00667")
    def test_a_matrix_of_an_earlier_version(self) -> None:
        """It isn't reused, and the message says why.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        path_str = find_saved(self.output_str)[0].path_str
        content_dict = scipy.io.loadmat(path_str)
        scipy.io.savemat(path_str, {
            name_str: content_dict[name_str]
            for name_str in ("information", "siso_matrix", "siso_types",
                             "a_b_c_d_matrix")})
        self.assertEqual(self.reused_now(), [False])
        self.assertIn("earlier version", self.reason())

    @covers("LLFR-00287", "LLFR-00289", "LLFR-00298", "LLFR-00338",
            "LLFR-00354", "LLFR-00386")
    def test_the_analyses_of_a_case(self) -> None:
        """Its models count at the end; a stop keeps a reused matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]), ("a.m", "BL", "Bode"),
                 ("a.m", "cmd", "Step input"))
        case, = self.controller.progress_dict
        self.controller.start_execution()
        self.assertEqual(self.last_state().model_numbers(), (0, 0, 1))
        self.run_task()
        progress = self.controller.progress_dict[case]
        self.assertEqual((progress.state_str, progress.has_matrix_b,
                          progress.has_plots_b), (RUNNING_STR, True, False))
        self.run_task()
        # LLFR-00338: its models count when all the systems are ready.
        self.assertEqual(self.last_state().model_numbers(), (1, 0, 1))
        self.run_case()
        self.assertEqual(self.last_state().model_numbers(), (1, 1, 1))
        self.assertEqual(self.reused_now(), [True])
        self.controller.start_execution()
        self.controller.pause_execution()
        self.background_list.clear()
        self.assertEqual(self.states(), [WAITING_STR])
        self.assertEqual(self.reused(), [True])
        # The file changes after the click on play.
        path_str, = self.controller.progress_dict[case].matrix_path_tuple
        self.controller.start_execution()
        self.run_task()
        content_dict = scipy.io.loadmat(path_str)
        rows_array = content_dict["a_b_c_d_matrix"]
        rows_array[0, 1] = "other"
        scipy.io.savemat(path_str, {
            key_str: value for key_str, value in content_dict.items()
            if not key_str.startswith("__")})
        while self.background_list:
            self.run_task()
        progress, = self.controller.progress_dict.values()
        self.assertEqual((progress.state_str, progress.has_matrix_b),
                         (FAILED_STR, True))
        self.assertIn("BL", progress.problem_str)

    @covers("LLFR-00295", "LLFR-00296", "LLFR-00314", "LLFR-00396",
            "LLFR-00397", "LLFR-00398", "LLFR-00399")
    def test_the_disabled_cases(self) -> None:
        """Play skips them, and they come back as they were.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.controller.disable_cases([0], True)
        self.assertEqual(self.last_state().model_numbers(), (0, 0, 1))
        self.run_all()
        self.assertEqual(self.states(), [WAITING_STR, DONE_STR])
        self.assertEqual(self.last_state().model_numbers(), (1, 1, 1))
        # Every enabled case has ended, so they run again.
        self.run_all()
        self.assertEqual(self.states(), [WAITING_STR, DONE_STR])
        self.controller.set_reuse(True)
        self.view.show_problem.assert_not_called()
        # What is reused is looked for when the case comes back.
        self.controller.set_reuse(False)
        self.controller.disable_cases([0], False)
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        self.controller.disable_cases([0, 1], True)
        self.assertFalse(self.last_state().can_start_b)
        self.controller.start_execution()
        self.assertFalse(self.last_state().is_running_b)
        self.assertIn("Enable at least one case",
                      self.view.show_problem.call_args[0][1])
        self.controller.disable_cases([1], False)
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        # A new session of the same cases, the first one disabled.
        session = self.controller.session()
        self.session_controller.replaced_count_i += 1
        self.session_controller.use_session(
            dataclasses.replace(session, reuses_matrices_b=True),
            session, "", self.session_controller.filter_data)
        self.assertEqual(self.reused(), [False, True])
        self.controller.disable_cases([0], False)
        self.assertEqual(self.reused(), [True, True])

    @covers("LLFR-00301", "LLFR-00359", "LLFR-00429")
    def test_two_cases_that_reuse_one_matrix(self) -> None:
        """Each one keeps its own partial KPI matrix.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.remove_cases([0])
        for analysis_str in ("Bode", "Nichols"):
            self.add(self.choice(self.name_list[0]),
                     ("a.m", "BL", analysis_str))
        self.assertEqual(self.reused_now(), [True, True])
        self.date_str = "_Jan-02-2027_00h00"
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        title_list = [rows[0][1:] for rows
                      in self.kpi_rows("partial_kpi_matrix")]
        self.assertIn(["BL_Bode"], title_list)
        self.assertIn(["BL_Nichols"], title_list)

    @covers("LLFR-00429")
    def test_a_stop_while_the_results_are_written(self) -> None:
        """The same case takes its own names again.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]), ("a.m", "BL", "Bode"))
        self.controller.start_execution()
        self.run_task()
        self.run_task()
        self.controller.pause_execution()
        # The step that was running still writes the files.
        self.run_task()
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR])
        self.assertEqual(len(self.kpi_rows("partial_kpi_matrix")), 1)

    @covers("LLFR-00310", "LLFR-00327")
    def test_the_managers_of_similar_names(self) -> None:
        """The number of a repeated name isn't that of another manager.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]), ("m_2.m", "BL", "Bode"),
                 ("x/m.m", "BL", "Bode"), ("y/m.m", "BL", "Bode"))
        self.run_all()
        self.assertEqual(len(self.saved_names()), 3)

    @covers("LLFR-00412")
    def test_the_files_of_a_failed_case_stay(self) -> None:
        """Also the SISO matrix of the manager that didn't fail.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]), ("a.m", "BL", "Bode"),
                 ("fails.m", "BL", "Bode"))
        self.run_all()
        old_list = self.all_names()
        self.assertEqual(len(old_list), 1)
        self.add(self.choice(self.name_list[1]))
        self.view.ask_old_files.return_value = "clear"
        self.run_all()
        self.assertTrue(set(old_list) < set(self.all_names()))

    @covers("LLFR-00412")
    def test_the_matrix_of_a_disabled_case_stays(self) -> None:
        """It is still shown as reused, so it isn't cleared.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.run_all()
        self.controller.remove_cases([0, 1])
        self.add(self.choice(*self.name_list[:2]))
        self.controller.set_reuse(True)
        self.assertEqual(self.reused(), [True, True])
        self.controller.disable_cases([1], True)
        self.date_str = "_Jan-02-2027_00h00"
        self.view.ask_old_files.return_value = "clear"
        self.run_all()
        path_str, = list(self.controller.progress_dict.values())[
            1].matrix_path_tuple
        self.assertTrue(os.path.exists(path_str))

    @covers("LLFR-00403")
    def test_a_case_that_becomes_equal_to_a_done_one(self) -> None:
        """The one that is left keeps its results.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]), ("a.m", "BL", "Bode"))
        self.run_all()
        self.add(self.choice(self.name_list[0]))
        self.controller.remove_analysis(1, 1)
        self.assertEqual(self.states(), [DONE_STR])

    @covers("LLFR-00390", "LLFR-00287", "LLFR-00301")
    def test_a_case_without_png_files(self) -> None:
        """It is done, with the check mark of the SISO matrix only.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.controller.set_option("saves_plots_b", False)
        self.run_all()
        progress, = self.controller.progress_dict.values()
        self.assertEqual((progress.state_str, progress.has_matrix_b,
                          progress.has_plots_b), (DONE_STR, True, False))
        self.assertEqual(sorted(
            name_str.split("_")[0] for name_str in os.listdir(
                os.path.dirname(progress.matrix_path_tuple[0]))),
            ["PartialKPIMatrix", "Siso"])

    @covers("LLFR-00387")
    def test_a_case_that_changes_while_it_runs(self) -> None:
        """The one that takes its place runs in its turn.

        Inputs: none.
        Outputs: none.
        """
        for step_count_i in (0, 1):
            self.controller.change_cases(())
            self.add(self.choice(self.name_list[0]))
            case, = self.controller.progress_dict
            self.controller.start_execution()
            for _ in range(step_count_i):
                self.run_task()
            new_case = dataclasses.replace(
                case, analysis_tuple=case.analysis_tuple[:1])
            self.controller.change_cases((new_case,))
            while self.background_list:
                self.run_task()
            self.assertEqual(list(self.controller.progress_dict),
                             [new_case])
            self.assertEqual(self.states(), [DONE_STR])
            self.assertFalse(self.last_state().is_running_b)

    @covers("LLFR-00305")
    def test_the_models_of_a_case(self) -> None:
        """They have full paths, also those of a subfolder.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(
            case_models(self.choice(self.name_list[1])),
            [os.path.join(self.model_str, "sub", "plm_b.mat")])
        self.assertEqual(
            len(case_models(FilterChoice(self.model_str))), 2)
