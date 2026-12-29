"""Tests of the file of the execution batch (HLFR-00181 to HLFR-00184)."""

import os
import tempfile
import unittest
from unittest import mock

import numpy as np

from tests.support import covers

from controller.execution_controller import ExecutionController
from controller.session_controller import SessionController
from model.analysis import AnalysisElement
from model.execution import DONE_STR, Case, CaseProgress
from model.execution_batch_file import (
    BATCH_MATRIX_STR, TITLE_TUPLE, read_execution_batch,
    write_execution_batch)
from model.files import FileProblem
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file
from model.session import FilterChoice, Session, with_cases


class ExecutionBatchFileTest(unittest.TestCase):
    """Save and open an execution batch."""

    def setUp(self) -> None:
        """Create the files that two cases name, and the controllers.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        path_list = [os.path.join(folder.name, name_str) for name_str in (
            "Index_ação.mat", "EnvFilter_f.mat", "a.m",
            "CustomAnalysis_c.mat")]
        for path_str in path_list:
            with open(path_str, "wb"):
                pass
        index_str, filter_str, manager_str, custom_str = path_list
        self.manager_str = manager_str
        bode = AnalysisElement(manager_str, "BL", "Bode")
        self.case_tuple = (
            Case(FilterChoice(folder.name, index_str, filter_str,
                              ("flap10",)),
                 (bode, AnalysisElement(manager_str, "BL", "Bode mid",
                                        custom_str))),
            Case(FilterChoice(folder.name), (bode,)))
        self.path_str = os.path.join(folder.name, "ExecutionBatch_a.mat")
        self.view = mock.Mock()
        self.view.ask_batch_to_save.return_value = os.path.join(
            folder.name, "a.mat")
        self.view.ask_batch_to_open.return_value = self.path_str
        self.session_controller = SessionController(mock.Mock())
        self.controller = ExecutionController(
            self.session_controller, mock.Mock(matlab_listener_list=[]),
            self.view)

    def use_cases(self) -> None:
        """Put the two cases in the session, the second one disabled.

        Inputs: none.
        Outputs: none.
        """
        self.session_controller.change_session(with_cases(
            self.session_controller.session,
            list(zip(self.case_tuple, (False, True)))))

    @covers("LLFR-00586", "LLFR-00589")
    def test_the_contents(self) -> None:
        """A row for each analysis; what isn't a batch is refused.

        Inputs: none.
        Outputs: none.
        """
        write_execution_batch(self.path_str, self.case_tuple,
                              self.case_tuple[1:])
        self.assertEqual(read_execution_batch(self.path_str),
                         list(zip(self.case_tuple, (False, True))))
        row_list = cell_rows(read_mat_file(self.path_str)[BATCH_MATRIX_STR])
        self.assertEqual(row_list[0], list(TITLE_TUPLE))
        self.assertEqual([row[:2] for row in row_list[1:]],
                         [[1.0, 0.0], [1.0, 0.0], [2.0, 1.0]])
        for row_i, column_i, value in (
                (0, 0, "other"), (1, 0, "one"), (1, 1, 2.0), (1, 2, "/b"),
                (3, 5, "flap10"), (1, 7, ""), (1, 8, "Strange"),
                (3, 6, np.zeros((2, 2)))):
            with self.subTest(row=row_i, column=column_i):
                wrong_list = [list(row) for row in row_list]
                wrong_list[row_i][column_i] = value
                with open(self.path_str, "wb") as mat_file:
                    mat_file.write(mat_file_bytes(
                        {BATCH_MATRIX_STR: wrong_list}))
                with self.assertRaises(FileProblem):
                    read_execution_batch(self.path_str)
        write_execution_batch(self.path_str, (), ())
        self.assertEqual(read_execution_batch(self.path_str), [])

    @covers("LLFR-00588", "LLFR-00590", "LLFR-00591", "LLFR-00592",
            "LLFR-00271")
    def test_save_and_open(self) -> None:
        """The prefix, the questions and the cases that wait again.

        Inputs: none.
        Outputs: none.
        """
        controller, view = self.controller, self.view
        self.use_cases()
        self.assertTrue(controller.save_batch())
        self.assertTrue(os.path.isfile(self.path_str))
        view.ask_replacement.return_value = False
        self.assertFalse(controller.save_batch())
        controller.progress_dict[self.case_tuple[0]] = CaseProgress(DONE_STR)
        controller.open_batch()
        view.ask_unsaved_batch.assert_not_called()
        self.assertEqual(controller.progress_dict,
                         {case: CaseProgress() for case in self.case_tuple})
        self.assertEqual(
            self.session_controller.session.disabled_case_tuple,
            self.case_tuple[1:])
        controller.remove_cases([0])
        for answer_str, count_i in (("cancel", 1), ("discard", 2)):
            view.ask_unsaved_batch.return_value = answer_str
            controller.open_batch()
            self.assertEqual(len(controller.progress_dict), count_i)
        # The execution keeps its cases.
        controller.remove_cases([0])
        controller.is_running_b = True
        controller.open_batch()
        self.assertEqual(len(controller.progress_dict), 1)
        controller.is_running_b = False
        # A session file also saves the batch.
        self.session_controller.view.ask_session_to_save.return_value = (
            os.path.join(self.root_str, "a.plat"))
        self.session_controller.save_session()
        self.assertTrue(controller.may_leave_batch())
        self.session_controller.new_session()
        self.assertEqual(controller.batch_path_str, "")

    @covers("LLFR-00589", "LLFR-00593", "LLFR-00594")
    def test_files_that_moved_or_are_damaged(self) -> None:
        """The user says where they are, or nothing changes.

        Inputs: none.
        Outputs: none.
        """
        controller, view = self.controller, self.view
        self.use_cases()
        controller.save_batch()
        self.session_controller.change_session(Session())
        view.ask_unsaved_batch.return_value = "discard"
        new_str = os.path.join(self.root_str, "b.m")
        os.rename(self.manager_str, new_str)
        ask_path = self.session_controller.view.ask_moved_path
        ask_path.return_value = ""
        controller.open_batch()
        self.assertEqual(controller.progress_dict, {})
        ask_path.return_value = new_str
        controller.open_batch()
        self.assertEqual(
            {element.manager_path_str for case in controller.progress_dict
             for element in case.analysis_tuple}, {new_str})
        with open(self.path_str, "wb") as mat_file:
            mat_file.write(b"damaged")
        controller.open_batch()
        view.show_file_problem.assert_called_once()
        self.assertEqual(len(controller.progress_dict), 2)
