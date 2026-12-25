"""Tests of the last folder of each file dialog (HLFR-00069)."""

import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt


@requires_qt
class LastFoldersTest(unittest.TestCase):
    """Answer the dialogs of Qt and see where they start."""

    def setUp(self) -> None:
        """Keep the settings in a file of the test.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        from PyQt6.QtCore import QSettings
        from view import last_folders
        from view.file_dialogs import FileDialogs
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = os.path.realpath(folder.name)
        settings_str = os.path.join(self.root_str, "settings.ini")
        # A new object for each use reads the file again, as a new launch.
        patcher = mock.patch.object(
            last_folders, "open_settings",
            lambda: QSettings(settings_str, QSettings.Format.IniFormat))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.dialogs = FileDialogs()

    def folder(self, name_str: str) -> str:
        """Create a folder.

        Inputs:
            name_str: its name.
        Outputs: its path.
        """
        path_str = os.path.join(self.root_str, name_str)
        os.makedirs(path_str, exist_ok=True)
        return path_str

    def open_file(self, title_str: str, path_str: str) -> str:
        """Choose a file in the dialog of an operation.

        Inputs:
            title_str: the operation.
            path_str: the file chosen, or "" to cancel.
        Outputs: the folder in which the dialog started.
        """
        from PyQt6.QtWidgets import QFileDialog
        with mock.patch.object(QFileDialog, "getOpenFileName",
                               return_value=(path_str, "")) as dialog:
            self.assertEqual(
                self.dialogs.ask_open_path(title_str, "(*.mat)"), path_str)
        return dialog.call_args.args[2]

    @covers("LLFR-00147", "LLFR-00148", "LLFR-00149")
    def test_each_operation_has_its_folder(self) -> None:
        """A cancel changes nothing and a new operation uses the last one.

        Inputs: none.
        Outputs: none.
        """
        index_str, filter_str = self.folder("index"), self.folder("filter")
        self.assertEqual(
            self.open_file("Index", os.path.join(index_str, "a.mat")), "")
        self.assertEqual(
            self.open_file("Filter", os.path.join(filter_str, "b.mat")),
            index_str)
        self.assertEqual(self.open_file("Index", ""), index_str)
        self.assertEqual(self.open_file("Index", ""), index_str)
        self.assertEqual(self.open_file("Filter", ""), filter_str)
        shutil.rmtree(index_str)
        self.assertEqual(self.open_file("Index", ""), filter_str)

    @covers("LLFR-00147")
    def test_folders_and_several_files(self) -> None:
        """The other two dialogs remember their folders as well.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        models_str, seeds_str = self.folder("models"), self.folder("seeds")
        with mock.patch.object(QFileDialog, "getExistingDirectory",
                               return_value=models_str) as dialog:
            self.dialogs.ask_folder("Folder")
            self.dialogs.ask_folder("Folder")
        self.assertEqual(dialog.call_args.args[2], models_str)
        path_list = [os.path.join(seeds_str, "plm_a.mat")]
        with mock.patch.object(QFileDialog, "getOpenFileNames",
                               return_value=(path_list, "")) as dialog:
            self.dialogs.ask_open_paths("Files", "(*.mat)")
            self.dialogs.ask_open_paths("Files", "(*.mat)")
        self.assertEqual(dialog.call_args.args[2], seeds_str)

    @covers("LLFR-00147", "LLFR-00150")
    def test_the_save_dialogs(self) -> None:
        """A new file goes to the last folder, a saved one to its own.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        from view.index_window import IndexWindow
        models_str, saved_str = self.folder("models"), self.folder("saved")
        started_list = []

        def save_in_saved(dialog) -> int:
            """Note where the dialog started and save in another folder.

            Inputs:
                dialog: the QFileDialog.
            Outputs: 1, as if the user clicked Save.
            """
            started_list.append(dialog.directory().absolutePath())
            dialog.setDirectory(saved_str)
            dialog.selectFile("Index_a.mat")
            return 1

        window = IndexWindow(None)
        self.addCleanup(window.close)
        with mock.patch.object(QFileDialog, "exec", save_in_saved):
            window.ask_index_to_save(models_str)
            window.ask_index_to_save(models_str)
            self.dialogs.ask_save_path("New", "(*.mat)", "a.mat")
            self.dialogs.ask_save_path(
                "New", "(*.mat)", os.path.join(models_str, "a.mat"))
        self.assertEqual(started_list,
                         [models_str, saved_str, saved_str, models_str])


if __name__ == "__main__":
    unittest.main()
