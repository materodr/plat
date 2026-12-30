"""Tests of the title of the main window (HLFR-00249, HLFR-00250)."""

import os
import unittest

from tests.support import covers, requires_qt
from tests.view.test_creation_windows import CreationWindowTest

from model.session import FilterChoice, Session
from model.session_file import write_last_session


@requires_qt
class WindowTitleTest(CreationWindowTest):
    """Read the title while the session changes."""

    def setUp(self) -> None:
        """Answer the dialogs of the session.

        Inputs: none.
        Outputs: none.
        """
        super().setUp()
        self.controller = self.app.session_controller
        self.view = self.controller.view
        self.view.remember_session = lambda path_str: None
        self.view.ask_unsaved_changes = lambda: "discard"
        self.session = Session(FilterChoice(folder_path_str=self.root_str))

    def title(self) -> str:
        """Return the title of the main window.

        Inputs: none.
        Outputs: the text.
        """
        return self.app.main_window.windowTitle()

    def save_as(self, name_str: str) -> str:
        """Save the session in a file of the test.

        Inputs:
            name_str: the name of the file.
        Outputs: its path.
        """
        path_str = os.path.join(self.root_str, name_str)
        self.view.ask_session_to_save = lambda old_str: path_str
        self.assertTrue(self.controller.save_session())
        return path_str

    @covers("LLFR-00773", "LLFR-00775")
    def test_the_name_of_the_tool_at_the_start(self) -> None:
        """Without a session file, there is only the name of the tool.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(self.title(), "Plat")
        self.controller.change_session(self.session)
        self.assertEqual(self.title(), "Plat")

    @covers("LLFR-00774", "LLFR-00775", "LLFR-00776")
    def test_the_title_follows_the_session(self) -> None:
        """Save, change, save as, open and New update the title.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_session(self.session)
        first_str = self.save_as("session_vs_law.plat")
        self.assertEqual(self.title(), "Plat - session_vs_law")
        # Unsaved changes leave it as it is.
        self.controller.change_session(Session())
        self.assertEqual(self.title(), "Plat - session_vs_law")
        self.save_as("other.v2.plat")
        self.assertEqual(self.title(), "Plat - other.v2")
        self.view.ask_session_to_open = lambda: first_str
        self.controller.open_session()
        self.assertEqual(self.title(), "Plat - session_vs_law")
        # A cancelled opening keeps the session and its name.
        self.view.ask_session_to_open = lambda: ""
        self.controller.open_session()
        self.assertEqual(self.title(), "Plat - session_vs_law")
        self.controller.new_session()
        self.assertEqual(self.title(), "Plat")

    @covers("LLFR-00775", "LLFR-00776")
    def test_the_last_session_reopened(self) -> None:
        """The name comes back, unless its file no longer exists.

        Inputs: none.
        Outputs: none.
        """
        path_str = self.save_as("kept.plat")
        self.controller.new_session()
        self.controller.last_path_str = os.path.join(self.root_str,
                                                     "last.json")
        write_last_session(self.controller.last_path_str, self.session,
                           Session(), path_str)
        self.controller.reopen_last_session()
        self.assertEqual(self.title(), "Plat - kept")
        os.remove(path_str)
        self.controller.reopen_last_session()
        self.assertEqual(self.title(), "Plat")

    @covers("LLFR-00774")
    def test_names_that_are_not_common(self) -> None:
        """Only the extension of a session is left out of its name.

        Inputs: none.
        Outputs: none.
        """
        from view.main_window import window_title
        for name_str, title_str in (("A.PLAT", "Plat - A"),
                                    ("run.1", "Plat - run.1"),
                                    ("a - b.plat", "Plat - a - b")):
            with self.subTest(name=name_str):
                self.assertEqual(
                    window_title(os.path.join("folder", name_str)),
                    title_str)

    @covers("LLFR-00773")
    def test_the_flags_of_the_window_stay(self) -> None:
        """The window keeps the title bar of the system.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        self.assertFalse(self.app.main_window.windowFlags()
                         & Qt.WindowType.FramelessWindowHint)


if __name__ == "__main__":
    unittest.main()
