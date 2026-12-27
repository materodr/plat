"""Tests of the choice of MATLAB (HLFR-00090, HLFR-00091)."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests.matlab_samples import write_matlab
from tests.support import covers

from controller.matlab_controller import MatlabController


class MatlabControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Install two versions and link none.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.path_list = [
            write_matlab(os.path.join(folder.name, name_str), name_str)
            for name_str in ("R2025a", "R2026b")]
        self.kept_str = ""
        self.view = mock.Mock()
        self.view.last_matlab.side_effect = lambda: self.kept_str
        self.view.keep_matlab.side_effect = self.keep
        self.create_link = mock.Mock(
            side_effect=lambda program: mock.Mock(program=program))
        self.controller = MatlabController(self.view, self.create_link)
        self.listener = mock.Mock()
        self.controller.matlab_listener_list.append(self.listener)

    def keep(self, path_str: str) -> None:
        """Keep the choice as the settings do.

        Inputs:
            path_str: the path of MATLAB.
        Outputs: none.
        """
        self.kept_str = path_str

    def choose(self, path_str: str) -> None:
        """Choose a file as MATLAB.

        Inputs:
            path_str: its path.
        Outputs: none.
        """
        self.view.ask_matlab.return_value = path_str
        self.controller.choose_matlab()

    @covers("LLFR-00243", "LLFR-00244", "LLFR-00245")
    def test_another_matlab_closes_the_one_before(self) -> None:
        """The choice is kept, shown and used from then on.

        Inputs: none.
        Outputs: none.
        """
        self.view.show_matlab.assert_called_once_with(None, False)
        self.assertIsNone(self.controller.current_link())
        self.choose(self.path_list[0])
        first_link = self.controller.current_link()
        self.assertIs(self.controller.current_link(), first_link)
        self.assertEqual(first_link.program.release_str, "R2025a")
        self.choose(self.path_list[1])
        first_link.close.assert_called_once_with()
        self.assertEqual(self.kept_str, self.path_list[1])
        program = self.view.show_matlab.call_args.args[0]
        self.assertEqual(program.release_str, "R2026b")
        self.assertEqual(self.controller.current_link().program, program)
        self.assertEqual(self.listener.call_count, 2)

    @covers("LLFR-00303", "LLFR-00248")
    def test_when_the_matlab_is_linked(self) -> None:
        """Not after a failed start, nor once it is uninstalled.

        Inputs: none.
        Outputs: none.
        """
        def is_linked() -> bool:
            """Look at what the view shows.

            Inputs: none.
            Outputs: True when it shows a linked MATLAB.
            """
            return self.view.show_matlab.call_args.args[1]

        self.choose(self.path_list[0])
        self.assertTrue(is_linked())
        self.controller.report_start(True)
        self.assertFalse(is_linked())
        self.controller.report_start(False)
        self.assertTrue(is_linked())
        self.controller.report_start(True)
        self.choose(self.path_list[1])
        self.assertTrue(is_linked())
        shutil.rmtree(self.path_list[1], ignore_errors=True)
        if os.path.exists(self.path_list[1]):
            os.remove(self.path_list[1])
        self.assertIsNone(self.controller.current_link())
        self.assertFalse(is_linked())

    @covers("LLFR-00242")
    def test_a_file_that_is_not_matlab_changes_nothing(self) -> None:
        """The user is told, and the earlier MATLAB stays.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        link = self.controller.current_link()
        self.choose(__file__)
        self.view.show_file_problem.assert_called_once()
        self.choose("")
        self.assertIs(self.controller.current_link(), link)
        self.assertEqual(self.kept_str, self.path_list[0])

    @covers("LLFR-00248")
    def test_the_matlab_of_the_last_time_is_used_if_it_exists(self) -> None:
        """An uninstalled MATLAB counts as none.

        Inputs: none.
        Outputs: none.
        """
        self.kept_str = self.path_list[0]
        controller = MatlabController(self.view, self.create_link)
        self.assertEqual(
            self.view.show_matlab.call_args.args[0].release_str, "R2025a")
        link = controller.current_link()
        shutil.rmtree(os.path.join(self.folder_str, "R2025a"))
        self.assertIsNone(controller.find_matlab())
        self.assertIsNone(controller.current_link())
        link.close.assert_called_once_with()

    @covers("LLFR-00200")
    def test_no_matlab_starts_once_the_app_closes(self) -> None:
        """A reading that ends then finds no MATLAB.

        Inputs: none.
        Outputs: none.
        """
        self.choose(self.path_list[0])
        link = self.controller.current_link()
        self.controller.close_with_app()
        link.close.assert_called_once_with()
        self.assertIsNone(self.controller.current_link())
        self.create_link.assert_called_once()


if __name__ == "__main__":
    unittest.main()
