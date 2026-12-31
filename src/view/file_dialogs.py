"""The file dialogs, questions and messages that all the windows share."""

import os

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog, QLabel,
    QMessageBox, QPlainTextEdit, QVBoxLayout, QWidget)

from model.custom_analysis import CUSTOM_PREFIX_STR, EARLIER_PREFIX_STR
from model.envelope_filter_file import ENVELOPE_PREFIX_STR
from model.execution_batch_file import BATCH_PREFIX_STR
from model.model_index import INDEX_PREFIX_STR
from model.session import (
    CUSTOM_KIND_STR, DEFINITION_KIND_STR, ENVELOPE_KIND_STR,
    FOLDER_KIND_TUPLE, INDEX_KIND_STR, MANAGER_KIND_STR)
from model.table_definition import DEFINITION_PREFIX_STR
from view import theme
from view.last_folders import (
    last_folder, own_last_folder, remember_folder)
from view.window_order import attach_window, detach_window

MAT_FILTER_STR = "MATLAB data (*.mat)"
# LLFR-00182, LLFR-00183: only the files that the app names this way.
FIGURE_FILTER_STR = "MATLAB figures (*.fig)"
INDEX_FILTER_STR = f"Indexes ({INDEX_PREFIX_STR}*.mat)"
ENVELOPE_FILTER_STR = f"Envelope filters ({ENVELOPE_PREFIX_STR}*.mat)"
# LLFR-00193: only MATLAB code can be an analysis model manager.
MANAGER_FILTER_STR = "Analysis model managers (*.m)"
# LLFR-00441: only the files that the app names this way.
DEFINITION_FILTER_STR = (
    f"Summary table definitions ({DEFINITION_PREFIX_STR}*.mat)")
# LLFR-00565: only the files that the app names this way.
CUSTOM_FILTER_STR = (f"Custom analyses and criteria ({CUSTOM_PREFIX_STR}*.mat "
                     f"{EARLIER_PREFIX_STR}*.mat)")
# LLFR-00587: only the files that the app names this way.
BATCH_FILTER_STR = f"Execution batches ({BATCH_PREFIX_STR}*.mat)"
KIND_FILTER_DICT = {CUSTOM_KIND_STR: CUSTOM_FILTER_STR,
                    DEFINITION_KIND_STR: DEFINITION_FILTER_STR,
                    INDEX_KIND_STR: INDEX_FILTER_STR,
                    ENVELOPE_KIND_STR: ENVELOPE_FILTER_STR,
                    MANAGER_KIND_STR: MANAGER_FILTER_STR}
# LLFR-00147: the search for moved files is one operation.
MOVED_OPERATION_STR = "Moved files"
# A longer message is shown in a box that scrolls.
MESSAGE_LINES_I = 12
# LLFR-00655: when the dialog of the system is surely gone.
FOCUS_TIME_MS_I = 250
# LLFR-00850: when its fading has surely ended too.
FRONT_TIME_MS_I = 700
# LLFR-00849: without the full screen button, macOS shows the window over a
# main window in full screen. With it, the window gets a space of its own,
# which macOS leaves when a dialog closes.
CREATION_FLAGS = (
    Qt.WindowType.Window | Qt.WindowType.CustomizeWindowHint
    | Qt.WindowType.WindowTitleHint | Qt.WindowType.WindowSystemMenuHint
    | Qt.WindowType.WindowMinMaxButtonsHint
    | Qt.WindowType.WindowCloseButtonHint)


class FileDialogs:
    """Ask the user for files and answers, over a window.

    Inputs:
        parent_widget: the window over which the dialogs are shown.
    """

    def __init__(self, parent_widget: QWidget = None) -> None:
        """Keep the window of the dialogs (LLFR-00011).

        Inputs:
            parent_widget: see the class. A window that is itself a
                FileDialogs sets it to itself.
        Outputs: none.
        """
        self.parent_widget = parent_widget

    def run_dialog(self, show_dialog):
        """Show a dialog and keep its window in front (LLFR-00869).

        Inputs:
            show_dialog: a function without inputs that shows the dialog
                and returns when it closes.
        Outputs: what show_dialog returned.
        """
        if self.parent_widget is self:
            # macOS raises the main window before the dialog is gone, too
            # early for any correction that comes after it.
            attach_window(self)
        try:
            return show_dialog()
        finally:
            self.return_focus()

    def return_focus(self) -> None:
        """Keep the focus on a creation window (HLFR-00209, LLFR-00655).

        After a dialog of macOS, the main window would take it.

        Inputs: none.
        Outputs: none. It does nothing for the dialogs of the main window.
        """
        if self.parent_widget is self:
            self.take_focus()
            # macOS may choose another window until the dialog is gone.
            QTimer.singleShot(FOCUS_TIME_MS_I, self.take_focus)
            QTimer.singleShot(FRONT_TIME_MS_I, self.come_to_front)

    def take_focus(self) -> None:
        """Give the focus to the window while it is open (LLFR-00655).

        Inputs: none.
        Outputs: none. The window isn't raised: macOS fades its dialogs
            out, and a window that comes over one of them flickers
            (LLFR-00661). come_to_front raises it later.
        """
        if (self.isVisible() and not self.isActiveWindow()
                and QApplication.activeModalWidget() is None):
            self.activateWindow()

    def come_to_front(self) -> None:
        """Show the window over the main window (LLFR-00850).

        Inputs: none.
        Outputs: none. A window that is closed, or that has another dialog,
            stays as it is.
        """
        owner = dialog = QApplication.activeModalWidget()
        while owner is not None and owner is not self:
            owner = owner.parentWidget()
        if owner is None:
            # A dialog of this window keeps it attached until it ends.
            detach_window(self)
        if dialog is not None:
            return
        if self.isVisible():
            if self.isMinimized():
                self.showNormal()
            self.raise_()
            self.take_focus()

    def ask_unsaved(self, subject_str: str) -> str:
        """Ask what to do with unsaved changes.

        Inputs:
            subject_str: what has them: the session (LLFR-00011), the
                filter set (LLFR-00012), the envelope filter
                (LLFR-00013), the analysis set (LLFR-00226), the summary
                table definition (LLFR-00493), the custom analyses
                (LLFR-00542) or the execution batch (LLFR-00591).
        Outputs: "save", "discard" or "cancel".
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle("Unsaved changes")
        message_box.setText(f"The current {subject_str} has unsaved "
                            "changes.")
        message_box.setInformativeText(
            "Do you want to save them? They are lost if you don't.")
        buttons = QMessageBox.StandardButton
        message_box.setStandardButtons(buttons.Save | buttons.Discard
                                       | buttons.Cancel)
        message_box.setDefaultButton(buttons.Save)
        answer_dict = {buttons.Save: "save", buttons.Discard: "discard"}
        answer_str = answer_dict.get(
            buttons(self.run_dialog(message_box.exec)), "cancel")
        return answer_str

    def ask_save_path(self, title_str: str, filter_str: str,
                      proposed_path_str: str) -> str:
        """Ask for a file to write (LLFR-00007, LLFR-00023, LLFR-00080).

        The dialog itself confirms the replacement of an existing file.

        Inputs:
            title_str: the title of the dialog.
            filter_str: the kind of file, such as "plat session (*.plat)".
            proposed_path_str: a path or only a file name.
        Outputs: the path chosen, or "" when the user cancels.
        """
        dialog = QFileDialog(self.parent_widget, title_str)
        dialog.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        dialog.setNameFilter(filter_str)
        dialog.setDefaultSuffix(filter_str.rsplit(".", 1)[-1].rstrip(")"))
        folder_str, name_str = os.path.split(proposed_path_str)
        # LLFR-00147: a file that is already saved stays in its folder.
        folder_str = folder_str or last_folder(title_str)
        if folder_str:
            dialog.setDirectory(folder_str)
        dialog.selectFile(name_str)
        is_chosen_b = bool(self.run_dialog(dialog.exec))
        if not is_chosen_b:
            return ""
        path_str = dialog.selectedFiles()[0]
        remember_folder(title_str, os.path.dirname(path_str))
        return path_str

    def ask_open_path(self, title_str: str, filter_str: str,
                      first_folder_str: str = "") -> str:
        """Ask for a file to read (LLFR-00008, LLFR-00015, LLFR-00043).

        Inputs:
            title_str, filter_str: see ask_save_path.
            first_folder_str: where it starts the first time, or ""
                (LLFR-00251).
        Outputs: the path chosen, or "" when the user cancels.
        """
        # LLFR-00147: the dialog starts in the last folder.
        start_str = (own_last_folder(title_str) or first_folder_str
                     or last_folder(title_str))
        path_str = self.run_dialog(lambda: QFileDialog.getOpenFileName(
            self.parent_widget, title_str, start_str, filter_str))[0]
        remember_folder(title_str, os.path.dirname(path_str))
        return path_str

    def ask_open_paths(self, title_str: str, filter_str: str) -> list:
        """Ask for several files of one folder (LLFR-00017).

        Inputs:
            title_str, filter_str: see ask_save_path.
        Outputs: the paths chosen; empty when the user cancels.
        """
        path_list = self.run_dialog(lambda: QFileDialog.getOpenFileNames(
            self.parent_widget, title_str, last_folder(title_str),
            filter_str))[0]
        if path_list:
            remember_folder(title_str, os.path.dirname(path_list[0]))
        return path_list

    def ask_folder(self, title_str: str) -> str:
        """Ask for a folder (LLFR-00016, LLFR-00095).

        Inputs:
            title_str: the title of the dialog.
        Outputs: the path chosen, or "" when the user cancels.
        """
        folder_str = self.run_dialog(
            lambda: QFileDialog.getExistingDirectory(
                self.parent_widget, title_str, last_folder(title_str)))
        remember_folder(title_str, folder_str)
        return folder_str

    def ask_moved_path(self, path_str: str, kind_str: str) -> str:
        """Ask where a missing file is now (LLFR-00009, LLFR-00227).

        Inputs:
            path_str: the path that doesn't exist.
            kind_str: one of the kinds of model.session.
        Outputs: the new path, or "" when the user cancels.
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle(f"Missing {kind_str}")
        message_box.setText(f"The {kind_str} \"{os.path.basename(path_str)}\""
                            " wasn't found.")
        message_box.setInformativeText(
            f"{path_str}\n\nThe saved choices open only if you say "
            f"where the {kind_str} is now.")
        choose_button = message_box.addButton(
            f"Choose {kind_str}…", QMessageBox.ButtonRole.AcceptRole)
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        message_box.exec()
        if message_box.clickedButton() is not choose_button:
            return ""
        title_str = f"Where is \"{os.path.basename(path_str)}\"?"
        start_str = last_folder(MOVED_OPERATION_STR)
        if kind_str in FOLDER_KIND_TUPLE:
            found_str = QFileDialog.getExistingDirectory(
                self.parent_widget, title_str, start_str)
            folder_str = found_str
        else:
            # LLFR-00182, LLFR-00183: only files of the same kind.
            found_str = QFileDialog.getOpenFileName(
                self.parent_widget, title_str, start_str,
                KIND_FILTER_DICT[kind_str])[0]
            folder_str = os.path.dirname(found_str)
        remember_folder(MOVED_OPERATION_STR, folder_str)
        return found_str

    def confirm(self, title_str: str, question_str: str,
                button_str: str) -> bool:
        """Ask before something is lost (LLFR-00056, LLFR-00060).

        Inputs:
            title_str: the question in a few words.
            question_str: what happens.
            button_str: the text of the button that goes on.
        Outputs: True when the user goes on, False on cancel.
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Warning)
        message_box.setWindowTitle(title_str)
        message_box.setText(title_str)
        message_box.setInformativeText(question_str)
        go_on_button = message_box.addButton(
            button_str, QMessageBox.ButtonRole.AcceptRole)
        cancel_button = message_box.addButton(
            QMessageBox.StandardButton.Cancel)
        message_box.setDefaultButton(cancel_button)
        self.run_dialog(message_box.exec)
        return message_box.clickedButton() is go_on_button

    def ask_remove_all(self, list_name_str: str, count_i: int) -> bool:
        """Ask before a list is emptied (LLFR-00579).

        Inputs:
            list_name_str: the name of the list.
            count_i: how many elements or cases it has.
        Outputs: True to remove them all.
        """
        return self.confirm(
            f"Remove all from the {list_name_str}?",
            f"It has {count_i} line(s). This can't be undone, but no file "
            "is deleted.", "Remove all")

    def ask_replacement(self, path_str: str) -> bool:
        """Ask before a file is replaced (LLFR-00038, LLFR-00081).

        Inputs:
            path_str: the path of a file that exists.
        Outputs: True to replace it.
        """
        return self.confirm("Replace the file?",
                            f"\"{os.path.basename(path_str)}\" already "
                            "exists in this folder.", "Replace")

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
        message_box.setText(f"\"{os.path.basename(path_str)}\" can't be "
                            "used.")
        message_box.setInformativeText(reason_str)
        self.run_dialog(message_box.exec)

    def show_problem(self, title_str: str, text_str: str) -> None:
        """Tell the user why something isn't possible.

        Inputs:
            title_str: the problem in a few words.
            text_str: the reason (LLFR-00069, LLFR-00082, LLFR-00083). A
                long one is shown in a box that scrolls.
        Outputs: none.
        """
        if text_str.count("\n") < MESSAGE_LINES_I:
            message_box = QMessageBox(self.parent_widget)
            message_box.setIcon(QMessageBox.Icon.Warning)
            message_box.setWindowTitle(title_str)
            message_box.setText(title_str)
            message_box.setInformativeText(text_str)
            self.run_dialog(message_box.exec)
            return
        dialog = QDialog(self.parent_widget)
        dialog.setWindowTitle(title_str)
        dialog.resize(theme.MESSAGE_WIDTH_I, theme.MESSAGE_HEIGHT_I)
        text_box = QPlainTextEdit(text_str)
        text_box.setReadOnly(True)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(dialog.accept)
        dialog_layout = QVBoxLayout(dialog)
        dialog_layout.addWidget(QLabel(title_str))
        dialog_layout.addWidget(text_box)
        dialog_layout.addWidget(button_box)
        self.run_dialog(dialog.exec)
