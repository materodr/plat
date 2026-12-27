"""Tests of the execution that creates the SISO matrices (HLFR-00100)."""

import dataclasses
import os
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
from model.session import (
    HIGH_LEVEL_STR, LOW_LEVEL_STR, MEDIUM_LEVEL_STR, FilterChoice)
from model.siso_matrix import (
    case_models, find_saved, folder_name, read_model_names, target_paths)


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
        matlab_view = mock.Mock()
        matlab_view.last_matlab.return_value = self.program_str
        self.matlab_controller = MatlabController(matlab_view)
        self.addCleanup(self.matlab_controller.close)
        self.session_controller = SessionController(mock.Mock())
        self.controller = ExecutionController(
            self.session_controller, self.matlab_controller, self.view)

    def choice(self, *name_tuple) -> FilterChoice:
        """Make the choices of an element with the filter.

        Inputs:
            name_tuple: the ticked configurations.
        Outputs: the choices.
        """
        return FilterChoice(self.model_str, self.index_str, self.filter_str,
                            name_tuple)

    def analyses(self, *pair_tuple) -> tuple:
        """Make the elements of an analysis batch.

        Inputs:
            pair_tuple: tuples (manager name, SISO model, analysis).
        Outputs: the elements.
        """
        return tuple(AnalysisElement(os.path.join(self.root_str, manager_str),
                                     siso_str, analysis_str)
                     for manager_str, siso_str, analysis_str in pair_tuple)

    def add(self, choice: FilterChoice, *pair_tuple) -> None:
        """Add the cases of one element to the list.

        Inputs:
            choice: the element of the filter batch.
            pair_tuple: see analyses; BL with two analyses by default.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.controller.session(), filter_batch_tuple=(choice,),
            analysis_batch_tuple=self.analyses(*(pair_tuple or (
                ("a.m", "BL", "Bode"), ("a.m", "BL", "Nichols")))),
            output_folder_path_str=self.output_str))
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
        """List the files of the output folder.

        Inputs: none.
        Outputs: their relative paths, sorted.
        """
        return sorted(os.path.relpath(saved.path_str, self.output_str)
                      for saved in find_saved(self.output_str))

    @covers("LLFR-00286", "LLFR-00287", "LLFR-00301", "LLFR-00304",
            "LLFR-00305", "LLFR-00308", "LLFR-00310", "LLFR-00311",
            "LLFR-00313", "LLFR-00327")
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
            self.assertFalse(progress.has_plots_b)
        folder_list = [f"EnvFilter_f_{name_str}"
                       for name_str in self.name_list[:2]]
        self.assertEqual(self.saved_names(), sorted(
            os.path.join(name_str, f"Siso_Matrix_{name_str}.mat")
            for name_str in folder_list))
        content_dict = read_mat_file(os.path.join(
            self.output_str, folder_list[0],
            f"Siso_Matrix_{folder_list[0]}.mat"))
        self.assertEqual(cell_rows(content_dict["siso_matrix"]),
                         [["model", "BL"], ["plm_a.mat", 1.0]])
        self.assertEqual(cell_rows(content_dict["information"]), [
            ["model folder", self.model_str], ["index", self.index_str],
            ["envelope filter", self.filter_str],
            ["configuration", self.name_list[0]],
            ["analysis model manager", os.path.join(self.root_str, "a.m")],
            ["analysis", "BL, Bode"], ["analysis", "BL, Nichols"]])
        self.view.show_problem.assert_not_called()

    @covers("LLFR-00308", "LLFR-00309", "LLFR-00310", "LLFR-00327")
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
            "Index_i/Siso_Matrix_Index_i_a.mat",
            "Index_i/Siso_Matrix_Index_i_b.mat",
            "models/Siso_Matrix_models.mat",
            "models_2/Siso_Matrix_models_2.mat"]
        self.assertEqual(self.saved_names(), expected_list)
        # Each one finds its own subfolder again.
        self.run_all()
        self.assertEqual(self.saved_names(), expected_list)

    @covers("LLFR-00312", "LLFR-00295")
    def test_running_again_replaces_only_after_a_question(self) -> None:
        """A cancel keeps the files and the states.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.view.confirm.assert_not_called()
        self.view.confirm.return_value = False
        self.run_all()
        self.view.confirm.assert_called_once()
        self.assertEqual(self.states(), [DONE_STR])
        self.assertFalse(self.last_state().is_running_b)
        self.view.confirm.return_value = True
        self.controller.start_execution()
        self.assertEqual(self.states(), [RUNNING_STR])
        self.run_task()
        self.assertEqual(self.states(), [DONE_STR])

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
        """The interrupted one runs again; the finished one doesn't.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        self.assertFalse(self.last_state().is_running_b)
        self.controller.start_execution()
        self.run_task()
        self.assertEqual(self.states(), [DONE_STR, RUNNING_STR])
        self.assertTrue(self.last_state().is_running_b)
        link = self.matlab_controller.link
        self.assertTrue(link.is_running())
        self.controller.stop_execution()
        self.assertFalse(link.is_running())
        self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
        self.assertTrue(self.last_state().is_stopped_b)
        # What the stopped run still gives changes nothing.
        self.run_task()
        self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
        self.assertEqual(len(self.saved_names()), 1)
        self.controller.start_execution()
        self.assertEqual(self.states(), [DONE_STR, RUNNING_STR])
        self.run_task()
        self.assertEqual(self.states(), [DONE_STR, DONE_STR])
        self.assertFalse(self.last_state().is_running_b)
        self.assertFalse(self.last_state().is_stopped_b)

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
        self.assertFalse(self.last_state().is_stopped_b)
        self.assertEqual(len(self.saved_names()), 1)
        self.controller.start_execution()
        self.controller.stop_execution()
        self.controller.cancel_execution()
        self.assertFalse(self.last_state().is_stopped_b)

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
        self.assertEqual(self.last_state().model_numbers(), (0, 2))
        self.run_task()
        self.assertEqual(self.last_state().model_numbers(), (2, 2))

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

    def reused_at(self, level_str: str) -> list:
        """Tick reuse at a level, with every case waiting.

        Inputs:
            level_str: the level.
        Outputs: the states after the click.
        """
        self.controller.set_reuse(False)
        self.controller.cancel_execution()
        self.controller.set_level(level_str)
        self.controller.set_reuse(True)
        return self.states()

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00317", "LLFR-00319",
            "LLFR-00320", "LLFR-00321", "LLFR-00324", "LLFR-00335",
            "LLFR-00349")
    def test_the_levels_of_the_reuse(self) -> None:
        """Each level notices what its tip says.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(self.controller.session().match_level_str,
                         HIGH_LEVEL_STR)
        self.add(self.choice(self.name_list[0]))
        self.controller.set_reuse(True)
        self.assertEqual(self.states(), [WAITING_STR])
        self.view.show_problem.assert_called_once()
        self.run_all()
        for level_str in (HIGH_LEVEL_STR, MEDIUM_LEVEL_STR, LOW_LEVEL_STR):
            self.assertEqual(self.reused_at(level_str), [DONE_STR])
        # LLFR-00317: without the tick, nothing is reused.
        self.controller.set_reuse(False)
        self.assertEqual(self.states(), [WAITING_STR])
        # The filter now passes another model of the same configuration.
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_c.mat": [0.0, 100.0]})
        self.assertEqual(self.reused_at(HIGH_LEVEL_STR), [WAITING_STR])
        title_str, text_str = self.view.show_problem.call_args[0]
        self.assertIn("1 case(s)", title_str)
        self.assertEqual(text_str, f"EnvFilter_f_{self.name_list[0]}: "
                         "its linear models have changed")
        # LLFR-00335: the number is that of now.
        self.assertEqual(
            list(self.last_state().model_count_dict.values()), [2])
        self.assertEqual(self.reused_at(MEDIUM_LEVEL_STR), [DONE_STR])
        # Other analyses: only the low level takes the matrix.
        self.controller.remove_cases([0])
        self.add(self.choice(self.name_list[0]), ("a.m", "cmd", "Bode"))
        self.assertEqual(self.reused_at(MEDIUM_LEVEL_STR), [WAITING_STR])
        self.assertEqual(self.reused_at(LOW_LEVEL_STR), [DONE_STR])

    @covers("LLFR-00319")
    def test_the_high_level_ignores_the_paths_of_the_filters(self) -> None:
        """Another filter with the same models and analyses matches.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        other_str = os.path.join(self.root_str, "EnvFilter_other.mat")
        write_sample_filter(other_str, [0.0], (50.0, 1000.0))
        self.controller.remove_cases([0])
        self.add(dataclasses.replace(
            self.choice(self.name_list[0]),
            envelope_filter_path_str=other_str))
        self.assertEqual(self.reused_at(MEDIUM_LEVEL_STR), [WAITING_STR])
        self.assertEqual(self.reused_at(LOW_LEVEL_STR), [WAITING_STR])
        self.assertEqual(self.reused_at(HIGH_LEVEL_STR), [DONE_STR])

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00318", "LLFR-00328")
    def test_play_runs_only_what_was_not_reused(self) -> None:
        """The newest matrix is used, and other files are ignored.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(*self.name_list[:2]))
        first, second = self.controller.progress_dict
        path_str, = target_paths(self.output_str, first)
        self.controller.start_execution()
        self.run_task()
        self.controller.cancel_execution()
        self.run_task()
        folder_str = os.path.join(self.output_str, "copy")
        os.makedirs(folder_str)
        copy_str = os.path.join(folder_str, "Siso_Matrix_copy.mat")
        with open(path_str, "rb") as old_file:
            content_bytes = old_file.read()
        for name_str in ("Siso_Matrix_copy.mat", "matrix.mat"):
            with open(os.path.join(folder_str, name_str), "wb") as new_file:
                new_file.write(content_bytes)
        os.utime(path_str, (1, 1))
        self.controller.set_reuse(True)
        self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
        # LLFR-00316: only the case that still waits is named.
        self.assertEqual(self.view.show_problem.call_args[0][1],
                         f"EnvFilter_f_{self.name_list[1]}")
        self.assertEqual(
            self.controller.progress_dict[first].matrix_path_tuple,
            (copy_str,))
        self.controller.start_execution()
        self.assertEqual(self.states(), [DONE_STR, RUNNING_STR])
        self.run_task()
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
        self.assertEqual(self.states(), [DONE_STR])
        self.view.ask_output_folder.return_value = self.root_str
        self.controller.choose_output_folder()
        self.assertEqual(self.states(), [WAITING_STR])

    @covers("LLFR-00314", "LLFR-00316", "LLFR-00347")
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
        self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
        self.view.show_problem.assert_not_called()
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.view.confirm.assert_not_called()
        self.view.show_problem.assert_not_called()
        # Everything can be reused: play has nothing to create.
        self.run_all()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        self.assertIn("Nothing", self.view.show_problem.call_args[0][0])
        self.controller.set_reuse(False)
        self.assertEqual(self.states(), [WAITING_STR] * 2)
        self.controller.start_execution()
        self.view.confirm.assert_called_once()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])

    @covers("LLFR-00314", "LLFR-00317")
    def test_each_change_looks_again(self) -> None:
        """A new level or tick looks for the matches again by itself.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        self.controller.cancel_execution()
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_c.mat": [0.0, 100.0]})
        for change, state_str in (
                (lambda: self.controller.set_reuse(True), WAITING_STR),
                (lambda: self.controller.set_level(MEDIUM_LEVEL_STR),
                 DONE_STR),
                (lambda: self.controller.set_level(HIGH_LEVEL_STR),
                 WAITING_STR),
                (lambda: self.controller.set_level(LOW_LEVEL_STR), DONE_STR),
                (lambda: self.controller.set_reuse(False), WAITING_STR),
                (lambda: self.controller.set_reuse(True), DONE_STR)):
            change()
            self.assertEqual(self.states(), [state_str])

    def add_model(self) -> None:
        """Add another model to the first configuration.

        Inputs: none.
        Outputs: none.
        """
        write_model(self.model_str, "plm_c.mat", 0.0, 100.0)
        write_sample_index(self.index_str, {
            "plm_a.mat": [0.0, 100.0], "plm_b.mat": [10.0, 200.0],
            "plm_c.mat": [0.0, 100.0]})

    @covers("LLFR-00319", "LLFR-00320", "LLFR-00328")
    def test_a_matrix_without_cells(self) -> None:
        """A damaged file matches nothing and causes no error.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]))
        self.run_all()
        path_str = find_saved(self.output_str)[0].path_str
        content_dict = scipy.io.loadmat(path_str)
        for name_str in ("information", "siso_matrix"):
            scipy.io.savemat(path_str, {
                "information": content_dict["information"],
                "siso_matrix": content_dict["siso_matrix"],
                name_str: np.empty((3, 0), dtype=object)})
            self.assertEqual(self.reused_at(HIGH_LEVEL_STR), [WAITING_STR])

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
        self.assertEqual(self.states(), [DONE_STR, WAITING_STR])
        self.add_model()
        self.controller.start_execution()
        self.assertEqual(self.states(), [RUNNING_STR, WAITING_STR])
        while self.background_list:
            self.run_task()
        self.assertEqual(self.states(), [DONE_STR] * 2)
        first = next(iter(self.controller.progress_dict.values()))
        self.assertFalse(first.is_reused_b)
        self.assertEqual(len(read_model_names(
            first.matrix_path_tuple[0])), 2)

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
        self.controller.stop_execution()
        self.background_list.clear()
        self.view.show_problem.assert_not_called()
        self.run_all()
        self.assertEqual(self.states(), [FAILED_STR, DONE_STR, DONE_STR])
        self.view.show_problem.assert_called_once()
        self.assertIn("1 case(s) failed",
                      self.view.show_problem.call_args[0][0])

    @covers("LLFR-00316", "LLFR-00308")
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
        self.assertEqual(folder_name(FilterChoice(os.sep)), "models")

    @covers("LLFR-00321", "LLFR-00348")
    def test_the_low_level_with_several_managers(self) -> None:
        """Each manager needs the file with its own name.

        Inputs: none.
        Outputs: none.
        """
        self.add(self.choice(self.name_list[0]),
                 ("a.m", "BL", "Bode"), ("b.m", "BL", "Bode"))
        self.run_all()
        self.assertEqual(self.reused_at(LOW_LEVEL_STR), [DONE_STR])
        path_str = next(saved.path_str for saved
                        in find_saved(self.output_str)
                        if saved.path_str.endswith("_b.mat"))
        os.rename(path_str, path_str[:-len("b.mat")] + "c.mat")
        self.assertEqual(self.reused_at(LOW_LEVEL_STR), [WAITING_STR])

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
