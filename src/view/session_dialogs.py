"""The questions and messages about session files.

SessionDialogs has the functions that
controller.session_controller.SessionController asks of its view.
"""

import os

from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget

SESSION_FILTER_STR = "plat session (*.plat)"
SESSION_SUFFIX_STR = "plat"
DEFAULT_FILE_NAME_STR = "session.plat"


class SessionDialogs:
    """Ask the user about sessions, over a window.

    Inputs:
        parent_widget: the window over which the dialogs are shown.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Keep the window of the dialogs (LLFR-00011).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        self.parent_widget = parent_widget

    def ask_unsaved_changes(self) -> str:
        """Ask what to do with the unsaved changes (LLFR-00011).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle("Unsaved changes")
        message_box.setText("The current session has unsaved changes.")
        message_box.setInformativeText(
            "Do you want to save them? They are lost if you don't.")
        buttons = QMessageBox.StandardButton
        message_box.setStandardButtons(buttons.Save | buttons.Discard
                                       | buttons.Cancel)
        message_box.setDefaultButton(buttons.Save)
        answer_dict = {buttons.Save: "save", buttons.Discard: "discard"}
        return answer_dict.get(buttons(message_box.exec()), "cancel")

    def ask_session_to_save(self, path_str: str) -> str:
        """Ask for the file in which the session is saved (LLFR-00007).

        The dialog itself confirms the replacement of an existing file.

        Inputs:
            path_str: the file proposed, or "" for a new one.
        Outputs: the path chosen, or "" when the user cancels.
        """
        dialog = QFileDialog(self.parent_widget, "Save session")
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter(SESSION_FILTER_STR)
        dialog.setDefaultSuffix(SESSION_SUFFIX_STR)
        if path_str:
            dialog.setDirectory(os.path.dirname(path_str))
        dialog.selectFile(os.path.basename(path_str)
                          or DEFAULT_FILE_NAME_STR)
        if not dialog.exec():
            return ""
        return dialog.selectedFiles()[0]

    def ask_session_to_open(self) -> str:
        """Ask for the session file to open (LLFR-00008).

        Inputs: none.
        Outputs: the path chosen, or "" when the user cancels.
        """
        return QFileDialog.getOpenFileName(
            self.parent_widget, "Open session", "", SESSION_FILTER_STR)[0]

    def ask_moved_path(self, path_str: str, is_folder_b: bool) -> str:
        """Ask where a missing file or folder is now (LLFR-00009).

        Inputs:
            path_str: the path that doesn't exist.
            is_folder_b: True when it is a folder.
        Outputs: the new path, or "" when the user cancels.
        """
        kind_str = "folder" if is_folder_b else "file"
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle(f"Missing {kind_str}")
        message_box.setText(f"The {kind_str} \"{os.path.basename(path_str)}\""
                            " wasn't found.")
        message_box.setInformativeText(
            f"{path_str}\n\nThe session opens only if you say where the "
            f"{kind_str} is now.")
        choose_button = message_box.addButton(
            f"Choose {kind_str}…", QMessageBox.ButtonRole.AcceptRole)
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        message_box.exec()
        if message_box.clickedButton() is not choose_button:
            return ""
        title_str = f"Where is \"{os.path.basename(path_str)}\"?"
        if is_folder_b:
            return QFileDialog.getExistingDirectory(self.parent_widget,
                                                    title_str)
        return QFileDialog.getOpenFileName(self.parent_widget, title_str)[0]

    def show_file_problem(self, path_str: str, reason_str: str) -> None:
        """Tell the user which file has a problem and why (LLFR-00135).

        Inputs:
            path_str: the path of the file.
            reason_str: a sentence with the reason.
        Outputs: none.
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Critical)
        message_box.setWindowTitle("Problem with a file")
        message_box.setText(f"The file \"{os.path.basename(path_str)}\" "
                            "can't be used.")
        message_box.setInformativeText(reason_str)
        message_box.exec()
