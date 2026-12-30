"""The questions about session files.

SessionDialogs has the functions that
controller.session_controller.SessionController asks of its view.
"""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QMessageBox

from view import last_folders
from view.file_dialogs import FileDialogs

SESSION_FILTER_STR = "plat session (*.plat)"
DEFAULT_FILE_NAME_STR = "session.plat"


class SessionDialogs(FileDialogs):
    """Ask the user about sessions, over the main window."""

    def ask_unsaved_changes(self) -> str:
        """Ask what to do with the unsaved changes (LLFR-00011).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("session")

    def remember_session(self, path_str: str) -> None:
        """Put a session first among the recent ones (LLFR-00761).

        Inputs:
            path_str: the path of its file.
        Outputs: none.
        """
        last_folders.remember_session(path_str)

    def ask_file_in_use(self, kind_str: str, file_list: list) -> str:
        """Ask which of the files in use to open (HLFR-00243, LLFR-00756).

        Inputs:
            kind_str: what the files are.
            file_list: tuples (name of the panel, path).
        Outputs: the path chosen, or "" when the user cancels.
        """
        name_list = [os.path.basename(path_str) for _, path_str in file_list]
        if len(set(name_list)) < len(name_list):
            # Only the folders tell them apart.
            name_list = [path_str for _, path_str in file_list]
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Question)
        message_box.setWindowTitle("Files in use")
        message_box.setText(f"Which {kind_str} do you want to open?")
        # A name can have characters that Qt would read as HTML.
        message_box.setTextFormat(Qt.TextFormat.PlainText)
        message_box.setInformativeText("\n".join(
            f"{panel_str} panel: {name_str}" for (panel_str, _), name_str
            in zip(file_list, name_list)))
        button_dict = {
            message_box.addButton(f"{panel_str} panel",
                                  QMessageBox.ButtonRole.AcceptRole): path_str
            for panel_str, path_str in file_list}
        message_box.setDefaultButton(next(iter(button_dict)))
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        message_box.exec()
        return button_dict.get(message_box.clickedButton(), "")

    def ask_session_to_save(self, path_str: str) -> str:
        """Ask for the file in which the session is saved (LLFR-00007).

        Inputs:
            path_str: the file proposed, or "" for a new one.
        Outputs: the path chosen, or "" when the user cancels.
        """
        return self.ask_save_path("Save session", SESSION_FILTER_STR,
                                  path_str or DEFAULT_FILE_NAME_STR)

    def ask_session_to_open(self) -> str:
        """Ask for the session file to open (LLFR-00008).

        Inputs: none.
        Outputs: the path chosen, or "" when the user cancels.
        """
        return self.ask_open_path("Open session", SESSION_FILTER_STR)
