"""Tests of the names that open the file manager and of the dialogs."""

import os
import sys
import tempfile
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt

from view.file_manager import file_manager_command, show_in_file_manager


class FileManagerTest(unittest.TestCase):
    """Open folders without starting the real file manager."""

    @covers("LLFR-00179")
    def test_each_system_has_its_command(self) -> None:
        """Finder, Explorer or the file manager of another system.

        Inputs: none.
        Outputs: none.
        """
        for platform_str, command in (
                ("darwin", ["open", "-a", "Finder", "/a b"]),
                ("win32", 'explorer "/a b"'),
                ("linux", ["xdg-open", "/a b"])):
            self.assertEqual(file_manager_command("/a b", platform_str),
                             command)

    @covers("LLFR-00180", "LLFR-00181")
    def test_a_file_opens_the_folder_that_holds_it(self) -> None:
        """A folder opens itself, and a lost file opens nothing.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as folder_str, \
                mock.patch("view.file_manager.subprocess.Popen") as start:
            file_str = os.path.join(folder_str, "Index_a.mat")
            self.assertFalse(show_in_file_manager(file_str))
            start.assert_not_called()
            with open(file_str, "wb"):
                pass
            for path_str in (folder_str, file_str):
                self.assertTrue(show_in_file_manager(path_str))
                start.assert_called_with(
                    file_manager_command(folder_str, sys.platform))


@requires_qt
class NameAndDialogTest(unittest.TestCase):
    """Click names and see what the dialogs offer."""

    def setUp(self) -> None:
        """Create the application and a folder.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name

    @covers("LLFR-00179", "LLFR-00181")
    def test_a_click_on_a_name(self) -> None:
        """Only the name is a link, and a lost folder gives a message.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        from view.file_dialogs import FileDialogs
        from view.widgets import ElidedLabel
        label = ElidedLabel()
        label.resize(600, 30)
        label.show()
        self.addCleanup(label.close)

        def click(x_i: int) -> None:
            """Click near the bottom, where the text is.

            Inputs:
                x_i: the distance from the left.
            Outputs: none.
            """
            QTest.mouseClick(label, Qt.MouseButton.LeftButton,
                             pos=QPoint(x_i, 22))

        with mock.patch("view.file_manager.subprocess.Popen") as start, \
                mock.patch.object(FileDialogs, "show_file_problem") as tell:
            label.show_path("")
            click(10)
            label.show_path(self.folder_str, "None", " (2 models)")
            click(500)
            start.assert_not_called()
            click(10)
            start.assert_called_once()
            tell.assert_not_called()
            lost_str = os.path.join(self.folder_str, "lost")
            label.show_path(lost_str)
            click(10)
            start.assert_called_once()
            self.assertEqual(tell.call_args.args[0], lost_str)

    @covers("LLFR-00182", "LLFR-00183")
    def test_the_files_that_the_dialogs_offer(self) -> None:
        """Indexes and envelope filters are told apart by their names.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        import main
        app = main.App()
        app.main_window.top_panel.envelope_filter_button.click()
        self.addCleanup(app.envelope_window.close)
        panel_view = app.filtering_controller.view
        window = app.envelope_window
        for ask, pattern_str in (
                (panel_view.ask_index_to_use, "(Index_*.mat)"),
                (window.ask_filter_index, "(Index_*.mat)"),
                (panel_view.ask_filter_to_use, "(EnvFilter_*.mat)"),
                (window.ask_filter_to_edit, "(EnvFilter_*.mat)")):
            with mock.patch.object(QFileDialog, "getOpenFileName",
                                   return_value=("", "")) as dialog:
                ask()
            self.assertTrue(
                dialog.call_args.args[3].endswith(pattern_str))
            self.assertNotIn(";;", dialog.call_args.args[3])


if __name__ == "__main__":
    unittest.main()
