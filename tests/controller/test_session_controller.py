"""Tests of New, Save, Open and the unsaved changes (HLFR-00003 to 6)."""

import os
import tempfile
import unittest
from unittest import mock

from tests.support import covers

from controller.session_controller import SessionController
from model.analysis import AnalysisElement
from model.execution import Case
from model.filtering import FilterData
from model.session import FilterChoice, Session
from model.session_file import read_session, write_session


class SessionControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Make a controller and a session with choices.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path_str = os.path.join(folder.name, "a.plat")
        self.view = mock.Mock(spec=[
            "ask_unsaved_changes", "ask_session_to_save",
            "ask_session_to_open", "ask_moved_path", "show_file_problem",
            "show_problem"])
        self.controller = SessionController(self.view)
        choice = FilterChoice(folder_path_str=folder.name)
        self.session = Session(choice, (choice,))
        self.other_session = Session(choice)

    @covers("LLFR-00006")
    def test_new_clears_the_choices_and_the_set(self) -> None:
        """New gives the empty session once the user discards changes.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        self.view.ask_unsaved_changes.return_value = "discard"
        self.controller.new_session()
        self.assertEqual(self.controller.session, Session())
        self.assertFalse(self.controller.has_unsaved_changes())

    @covers("LLFR-00006", "LLFR-00011")
    def test_new_after_a_save_compares_with_the_empty_state(self) -> None:
        """After New, the empty session has no unsaved change.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        self.view.ask_session_to_save.return_value = self.path_str
        self.assertTrue(self.controller.save_session())
        self.controller.new_session()
        self.assertFalse(self.controller.has_unsaved_changes())
        self.assertEqual(self.controller.session_path_str, "")
        self.view.ask_unsaved_changes.assert_not_called()

    @covers("LLFR-00007")
    def test_save_writes_the_session_and_proposes_its_file(self) -> None:
        """Save writes the file, and the next Save proposes its path.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        self.view.ask_session_to_save.return_value = self.path_str
        self.assertTrue(self.controller.save_session())
        self.assertEqual(read_session(self.path_str), self.session)
        self.assertFalse(self.controller.has_unsaved_changes())
        self.controller.save_session()
        self.assertEqual(self.view.ask_session_to_save.call_args_list,
                         [mock.call(""), mock.call(self.path_str)])

    @covers("LLFR-00007", "LLFR-00135")
    def test_a_save_that_fails_is_told_and_stays_unsaved(self) -> None:
        """A file that can't be written shows its name and the reason.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        bad_path_str = os.path.join(self.path_str, "missing", "a.plat")
        self.view.ask_session_to_save.return_value = bad_path_str
        self.assertFalse(self.controller.save_session())
        self.assertTrue(self.controller.has_unsaved_changes())
        path_str, reason_str = self.view.show_file_problem.call_args.args
        self.assertEqual(path_str, bad_path_str)
        self.assertGreater(len(reason_str), 5)

    @covers("LLFR-00008")
    def test_open_replaces_the_choices_and_the_set(self) -> None:
        """Open puts the session of the file in place of the current one.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, self.session)
        self.view.ask_session_to_open.return_value = self.path_str
        self.controller.open_session()
        self.assertEqual(self.controller.session, self.session)
        self.assertFalse(self.controller.has_unsaved_changes())
        self.view.ask_moved_path.assert_not_called()

    @covers("LLFR-00382", "LLFR-00383")
    def test_a_session_with_the_removed_analysis(self) -> None:
        """The rest is opened, and a message says what is missing.

        Inputs: none.
        Outputs: none.
        """
        manager_str = os.path.join(os.path.dirname(self.path_str), "a.m")
        open(manager_str, "w").close()
        good, removed = (
            AnalysisElement(manager_str, "cmd", name_str)
            for name_str in ("Bode", "Handling qualities"))
        choice = self.session.choice
        write_session(self.path_str, Session(
            choice, (choice,), analysis_set_tuple=(good, removed),
            case_tuple=(Case(choice, (removed, good)),
                        Case(choice, (removed,)))))
        self.view.ask_session_to_open.return_value = self.path_str
        self.controller.open_session()
        session = self.controller.session
        self.assertEqual(session.analysis_set_tuple, (good,))
        self.assertEqual(session.case_tuple, (Case(choice, (good,)),))
        self.view.show_file_problem.assert_not_called()
        self.view.show_problem.assert_called_once()
        write_session(self.path_str, session)
        self.controller.open_session()
        self.view.show_problem.assert_called_once()

    @covers("LLFR-00008", "LLFR-00135")
    def test_open_refuses_a_file_that_is_not_a_session(self) -> None:
        """A wrong file is told to the user and changes nothing.

        Inputs: none.
        Outputs: none.
        """
        self.controller.use_session(self.session, self.session, "",
                                    FilterData())
        self.view.ask_session_to_open.return_value = self.path_str
        for content_bytes in (b"hello", b"\xff\xfe\x00", None):
            with self.subTest(content=content_bytes):
                if content_bytes is None:
                    os.unlink(self.path_str)
                else:
                    with open(self.path_str, "wb") as wrong_file:
                        wrong_file.write(content_bytes)
                self.view.show_file_problem.reset_mock()
                self.controller.open_session()
                self.view.show_file_problem.assert_called_once()
                self.assertEqual(self.controller.session, self.session)

    @covers("LLFR-00009")
    def test_open_asks_where_a_moved_file_is(self) -> None:
        """The path that the user gives takes the place of the old one.

        Inputs: none.
        Outputs: none.
        """
        lost = FilterChoice(folder_path_str="/lost/models")
        write_session(self.path_str, Session(lost, (lost,)))
        self.view.ask_session_to_open.return_value = self.path_str
        folder_str = os.path.dirname(self.path_str)
        self.view.ask_moved_path.return_value = folder_str
        self.controller.open_session()
        self.view.ask_moved_path.assert_called_once_with("/lost/models",
                                                         "folder")
        self.assertEqual(self.controller.session, self.session)
        self.assertTrue(self.controller.has_unsaved_changes())

    @covers("LLFR-00010")
    def test_a_missing_file_not_found_keeps_the_session(self) -> None:
        """Without the new path, the session stays as it was.

        Inputs: none.
        Outputs: none.
        """
        self.controller.use_session(self.session, self.session, "b.plat",
                                    FilterData())
        write_session(self.path_str,
                      Session(FilterChoice(folder_path_str="/lost")))
        self.view.ask_session_to_open.return_value = self.path_str
        self.view.ask_moved_path.return_value = ""
        self.controller.open_session()
        self.assertEqual(self.controller.session, self.session)
        self.assertEqual(self.controller.session_path_str, "b.plat")

    @covers("LLFR-00011")
    def test_cancel_keeps_the_unsaved_session(self) -> None:
        """Cancel stops New, Open and the closing of the app.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        self.view.ask_unsaved_changes.return_value = "cancel"
        self.controller.new_session()
        self.controller.open_session()
        self.assertFalse(self.controller.may_leave_session())
        self.assertEqual(self.controller.session, self.session)
        self.assertEqual(self.view.ask_unsaved_changes.call_count, 3)
        self.view.ask_session_to_open.assert_not_called()

    @covers("LLFR-00011")
    def test_save_in_the_question_saves_before_leaving(self) -> None:
        """Save lets the user leave, unless the save is cancelled.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        self.view.ask_unsaved_changes.return_value = "save"
        self.view.ask_session_to_save.return_value = ""
        self.assertFalse(self.controller.may_leave_session())
        self.view.ask_session_to_save.return_value = self.path_str
        self.assertTrue(self.controller.may_leave_session())
        self.assertEqual(read_session(self.path_str), self.session)

    @covers("LLFR-00011")
    def test_no_question_without_unsaved_changes(self) -> None:
        """An empty or saved session, or an undone change, asks nothing.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(self.controller.may_leave_session())
        self.controller.use_session(self.session, self.session, "",
                                    FilterData())
        self.controller.change_session(self.other_session)
        self.assertTrue(self.controller.has_unsaved_changes())
        self.controller.change_session(self.session)
        self.assertTrue(self.controller.may_leave_session())
        self.view.ask_unsaved_changes.assert_not_called()


if __name__ == "__main__":
    unittest.main()
