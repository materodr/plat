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
            "show_problem", "ask_last_session",
            "remember_session"])
        self.controller = SessionController(self.view)
        self.last_path_str = os.path.join(folder.name, "data", "last.json")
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

    def next_controller(self) -> SessionController:
        """Close the app and open it again.

        Inputs: none.
        Outputs: the controller of the new app, with the same view.
        """
        self.assertTrue(self.controller.save_last_session())
        controller = SessionController(self.view, self.last_path_str)
        controller.reopen_last_session()
        return controller

    @covers("LLFR-00518", "LLFR-00519", "LLFR-00522")
    def test_the_last_session_comes_back(self) -> None:
        """With its file and its unsaved changes, and without a question.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.last_path_str
        self.controller.change_session(self.session)
        self.view.ask_session_to_save.return_value = self.path_str
        self.controller.save_session()
        self.controller.change_session(self.other_session)
        with open(self.path_str, "rb") as session_file:
            content_bytes = session_file.read()
        self.view.ask_last_session.return_value = True
        controller = self.next_controller()
        self.view.ask_unsaved_changes.assert_not_called()
        self.view.ask_last_session.assert_called_once_with(self.path_str)
        self.assertEqual(controller.session, self.other_session)
        self.assertEqual(controller.reference_session, self.session)
        self.assertEqual(controller.session_path_str, self.path_str)
        self.assertTrue(controller.has_unsaved_changes())
        # The file of the user only changes with Save.
        with open(self.path_str, "rb") as session_file:
            self.assertEqual(session_file.read(), content_bytes)
        self.controller = controller
        self.controller.save_session()
        self.assertFalse(self.next_controller().has_unsaved_changes())
        # Its session file is gone, so nothing holds the choices.
        os.unlink(self.path_str)
        controller = self.next_controller()
        self.assertEqual(controller.session, self.other_session)
        self.assertEqual(controller.session_path_str, "")
        self.assertTrue(controller.has_unsaved_changes())

    @covers("LLFR-00521", "LLFR-00523", "LLFR-00524")
    def test_the_app_starts_empty(self) -> None:
        """Without a last session, with an empty one, and after a no.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.last_path_str
        self.controller.reopen_last_session()
        self.controller = self.next_controller()
        self.view.ask_last_session.assert_not_called()
        self.controller.change_session(self.session)
        self.view.ask_last_session.return_value = False
        self.controller = self.next_controller()
        self.view.ask_last_session.assert_called_once_with("")
        self.assertEqual(self.controller.session, Session())
        # The next close replaces the last session.
        self.next_controller()
        self.view.ask_last_session.assert_called_once_with("")

    @covers("LLFR-00522")
    def test_a_moved_file_of_the_last_session(self) -> None:
        """The user says where it is, as for an opened session file.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.last_path_str
        self.controller.change_session(Session(FilterChoice("/gone")))
        self.view.ask_last_session.return_value = True
        folder_str = os.path.dirname(self.path_str)
        self.view.ask_moved_path.return_value = folder_str
        self.assertEqual(
            self.next_controller().session.choice.folder_path_str,
            folder_str)

    @covers("LLFR-00532")
    def test_a_last_session_that_cannot_be_restored_stays(self) -> None:
        """An empty session doesn't replace it, and another one does.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.last_path_str
        self.controller.change_session(Session(FilterChoice("/gone")))
        self.view.ask_last_session.return_value = True
        self.view.ask_moved_path.return_value = ""
        for count_i in (1, 2):
            self.controller = self.next_controller()
            self.assertEqual(self.controller.session, Session())
            self.assertEqual(self.view.ask_last_session.call_count, count_i)
        self.view.ask_moved_path.return_value = os.path.dirname(
            self.path_str)
        self.controller = self.next_controller()
        self.assertNotEqual(self.controller.session, Session())
        self.controller.change_session(Session())
        self.next_controller()
        self.assertEqual(self.view.ask_last_session.call_count, 3)
        # A file that can't be read stays as it is, too.
        with open(self.last_path_str, "w", encoding="utf-8") as last_file:
            last_file.write("{")
        self.controller = SessionController(self.view, self.last_path_str)
        self.controller.reopen_last_session()
        self.assertTrue(self.controller.save_last_session())
        with open(self.last_path_str, encoding="utf-8") as last_file:
            self.assertEqual(last_file.read(), "{")
        self.controller.change_session(self.session)
        self.assertEqual(self.next_controller().session, self.session)

    @covers("LLFR-00525")
    def test_a_damaged_last_session(self) -> None:
        """The user is told why, and the app starts empty.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.path_str
        for text_str in ("{", '{"type": "plat last session", "version": 1}'):
            with open(self.path_str, "w", encoding="utf-8") as last_file:
                last_file.write(text_str)
            self.view.show_problem.reset_mock()
            self.controller.reopen_last_session()
            self.view.show_problem.assert_called_once()
            self.assertEqual(self.controller.session, Session())
        self.view.ask_last_session.assert_not_called()

    @covers("LLFR-00520")
    def test_the_automatic_save_fails(self) -> None:
        """The unsaved changes are then asked about.

        Inputs: none.
        Outputs: none.
        """
        with open(self.path_str, "w", encoding="utf-8"):
            pass
        # A file is where the folder should be.
        self.controller.last_path_str = os.path.join(self.path_str, "a")
        self.controller.change_session(self.session)
        for answer_str, closes_b in (("cancel", False), ("discard", True)):
            self.view.ask_unsaved_changes.return_value = answer_str
            self.assertIs(self.controller.save_last_session(), closes_b)
        self.assertEqual(self.view.show_file_problem.call_count, 2)

    @covers("LLFR-00526")
    def test_the_app_closes_during_the_question(self) -> None:
        """The last session is still there the next time.

        Inputs: none.
        Outputs: none.
        """
        self.controller.last_path_str = self.last_path_str
        self.controller.change_session(self.session)
        self.assertTrue(self.controller.save_last_session())
        controller = SessionController(self.view, self.last_path_str)

        def close_app(_) -> bool:
            """Close the app while the question is open.

            Inputs: the path of the session file, not used.
            Outputs: False, as Qt answers for the user.
            """
            self.assertTrue(controller.save_last_session())
            return False

        self.view.ask_last_session.side_effect = close_app
        controller.reopen_last_session()
        self.view.ask_last_session.side_effect = None
        self.view.ask_last_session.return_value = True
        controller = SessionController(self.view, self.last_path_str)
        controller.reopen_last_session()
        self.assertEqual(controller.session, self.session)


if __name__ == "__main__":
    unittest.main()
