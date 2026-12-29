"""The questions about session files.

SessionDialogs has the functions that
controller.session_controller.SessionController asks of its view.
"""

import os

from PyQt6.QtWidgets import QMessageBox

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

    def ask_last_session(self, path_str: str) -> bool:
        """Ask whether to reopen the last session (HLFR-00167, LLFR-00522).

        Inputs:
            path_str: the path of its session file, or "".
        Outputs: True to reopen it, False to start empty.
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Question)
        message_box.setWindowTitle("Last session")
        message_box.setText("Reopen the last session?")
        name_str = f"\"{os.path.basename(path_str)}\"" if path_str else "It"
        message_box.setInformativeText(
            f"{name_str} comes back as it was when plat closed.")
        reopen_button = message_box.addButton(
            "Reopen", QMessageBox.ButtonRole.AcceptRole)
        # The Esc key also starts an empty session.
        message_box.addButton("Start empty",
                              QMessageBox.ButtonRole.RejectRole)
        message_box.setDefaultButton(reopen_button)
        message_box.exec()
        return message_box.clickedButton() is reopen_button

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
