"""The index creation window, its progress and its result."""

import os
import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QShowEvent
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QGridLayout, QHeaderView, QLabel,
    QProgressBar, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from model.model_index import INDEX_PREFIX_STR, IndexCreation
from view import theme
from view.file_dialogs import (
    CREATION_FLAGS, MAT_FILTER_STR, FileDialogs)
from view.last_folders import own_last_folder
from view.widgets import (
    NOTHING_CHOSEN_STR, ElidedLabel, action_button, titled_label)

# How long the models are read before the window is drawn again.
READING_TIME_S = 0.03


class CreationProgress(QDialog):
    """Read the models of an index while it shows the progress.

    Inputs:
        creation: the index creation to run.
        parent_widget: the index creation window.
    """

    def __init__(self, creation: IndexCreation,
                 parent_widget: QWidget) -> None:
        """Create the window; the reading starts when it is shown.

        Inputs:
            creation, parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.creation = creation
        self.setWindowTitle("Creating the index")
        self.setMinimumWidth(theme.INDEX_WINDOW_MINIMUM_WIDTH_I)
        self.number_label = QLabel()
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, creation.total_i)
        # LLFR-00024: the label has the numbers.
        self.progress_bar.setTextVisible(False)
        # LLFR-00025: closing the window also cancels.
        self.cancel_button = action_button("Cancel", self.reject)
        window_layout = QVBoxLayout(self)
        window_layout.addWidget(self.number_label)
        window_layout.addWidget(self.progress_bar)
        window_layout.addWidget(self.cancel_button, 0,
                                Qt.AlignmentFlag.AlignRight)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.read_some)
        self.show_numbers()

    def showEvent(self, event: QShowEvent) -> None:
        """Start to read the models (LLFR-00024).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().showEvent(event)
        self.timer.start(0)

    def done(self, result_i: int) -> None:
        """Stop the reading when the window closes (LLFR-00025).

        Inputs:
            result_i: accepted when every model was read.
        Outputs: none.
        """
        self.timer.stop()
        super().done(result_i)

    def show_numbers(self) -> None:
        """Show how many models were processed (LLFR-00024).

        Inputs: none.
        Outputs: none.
        """
        self.number_label.setText(f"{self.creation.processed_i} of "
                                  f"{self.creation.total_i} models")
        self.progress_bar.setValue(self.creation.processed_i)

    def read_some(self) -> None:
        """Read models for a moment and show the progress (LLFR-00024).

        Inputs: none.
        Outputs: none.
        """
        end_s = time.monotonic() + READING_TIME_S
        while not self.creation.is_finished():
            self.creation.process_next()
            if time.monotonic() > end_s:
                break
        self.show_numbers()
        if self.creation.is_finished():
            self.accept()


class WarningList(QDialog):
    """Show the result of an index creation (LLFR-00039).

    Inputs:
        title_str: a sentence with the result.
        warning_list: a tuple (relative path, reason) for each skipped
            model.
        parent_widget: the index creation window.
    """

    def __init__(self, title_str: str, warning_list: list,
                 parent_widget: QWidget) -> None:
        """Create the window with one row for each skipped model.

        Inputs:
            title_str, warning_list, parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.setWindowTitle("Index creation")
        window_layout = QVBoxLayout(self)
        window_layout.addWidget(titled_label(title_str, "section_title"))
        count_str = (f"{len(warning_list)} models were skipped:"
                     if warning_list else "No model was skipped.")
        window_layout.addWidget(QLabel(count_str))
        # LLFR-00039, LLFR-00040: the skipped models and their reasons.
        self.table = QTableWidget(len(warning_list), 2)
        self.table.setHorizontalHeaderLabels(["Skipped model", "Reason"])
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        for row_i, text_tuple in enumerate(warning_list):
            for column_i, text_str in enumerate(text_tuple):
                item = QTableWidgetItem(text_str)
                item.setToolTip(text_str)
                self.table.setItem(row_i, column_i, item)
        self.table.setVisible(bool(warning_list))
        if warning_list:
            self.resize(theme.MODEL_LIST_WIDTH_I, theme.MESSAGE_HEIGHT_I)
        window_layout.addWidget(self.table)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        button_box.accepted.connect(self.accept)
        window_layout.addWidget(button_box)


class IndexWindow(QWidget, FileDialogs):
    """The window in which the user creates an index.

    It has the functions that IndexController asks of its view.

    Inputs:
        parent_widget: the main window.

    Attributes:
        seed_button, folder_button, files_button: the choices.
        seed_label, models_label: what was chosen.
        start_button: starts the creation.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Create the window with nothing chosen (LLFR-00014).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        QWidget.__init__(self, parent_widget, CREATION_FLAGS)
        self.parent_widget = self
        self.controller = None
        self.setObjectName("creation_window")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        # LLFR-00014: the title of the window.
        self.setWindowTitle("Index creation")
        self.setMinimumWidth(theme.INDEX_WINDOW_WIDTH_I)
        self.seed_button = action_button(
            "Seed model…", lambda: self.controller.choose_seed())
        self.folder_button = action_button(
            "Folder…", lambda: self.controller.choose_folder())
        self.files_button = action_button(
            "Files…", lambda: self.controller.choose_files())
        self.start_button = action_button(
            "Create the index…", lambda: self.controller.start(),
            "main_button")
        self.seed_label = ElidedLabel(NOTHING_CHOSEN_STR)
        self.models_label = ElidedLabel(NOTHING_CHOSEN_STR)
        window_layout = QGridLayout(self)
        window_layout.setContentsMargins(*[theme.PANEL_PADDING_I] * 4)
        window_layout.addWidget(titled_label(
            "The index holds the variables of the seed model.",
            "hint"), 0, 0, 1, 3)
        window_layout.addWidget(self.seed_button, 1, 0, 1, 2)
        window_layout.addWidget(self.seed_label, 1, 2)
        window_layout.addWidget(titled_label(
            "Models to index: a folder with its subfolders, or files of one "
            "folder.", "hint"), 2, 0, 1, 3)
        window_layout.addWidget(self.folder_button, 3, 0)
        window_layout.addWidget(self.files_button, 3, 1)
        window_layout.addWidget(self.models_label, 3, 2)
        window_layout.setRowStretch(4, 1)
        window_layout.addWidget(self.start_button, 5, 0, 1, 3,
                                Qt.AlignmentFlag.AlignRight)
        window_layout.setColumnStretch(2, 1)
        window_layout.setRowMinimumHeight(5, 44)
        self.start_button.hide()  # LLFR-00022
        # LLFR-00190: without this, Qt gives the focus to the first button.
        self.setFocus()

    def ask_seed_model(self) -> str:
        """Ask for the seed model (LLFR-00015).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the seed model", MAT_FILTER_STR)

    def ask_index_folder(self) -> str:
        """Ask for the folder of the models to index (LLFR-00016).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_folder("Choose the folder of the models to index")

    def ask_index_models(self) -> list:
        """Ask for several models of one folder (LLFR-00017).

        Inputs: none.
        Outputs: their paths, empty when the user cancels.
        """
        return self.ask_open_paths("Select the models to index",
                                   MAT_FILTER_STR)

    def ask_index_to_save(self, folder_path_str: str) -> str:
        """Ask for the folder and the name of the index (LLFR-00023).

        Inputs:
            folder_path_str: the folder of the models, proposed when no
                index was saved before (LLFR-00150).
        Outputs: the path, or "" when the user cancels.
        """
        title_str = "Save the index"
        return self.ask_save_path(title_str, MAT_FILTER_STR, os.path.join(
            own_last_folder(title_str) or folder_path_str,
            INDEX_PREFIX_STR + "models.mat"))

    def run_creation(self, creation: IndexCreation) -> bool:
        """Read the models with a progress window (LLFR-00024).

        Inputs:
            creation: the index creation.
        Outputs: True when it finished, False when the user cancelled
            (LLFR-00025).
        """
        is_finished_b = bool(CreationProgress(creation, self).exec())
        self.return_focus()
        return is_finished_b

    def show_index_choices(self, controller) -> None:
        """Show what was chosen (LLFR-00018).

        Inputs:
            controller: the IndexController.
        Outputs: none.
        """
        if controller.seed_path_str:
            self.seed_label.show_path(
                controller.seed_path_str, NOTHING_CHOSEN_STR,
                f" ({len(controller.variable_list)} variables)")
        if controller.path_list:
            kind_str = "selected files" if controller.is_group_b else "models"
            self.models_label.show_path(
                controller.folder_path_str, NOTHING_CHOSEN_STR,
                f" ({len(controller.path_list)} {kind_str})")
        # LLFR-00022: the button appears when both are chosen.
        self.start_button.setVisible(controller.can_start())

    def show_index_result(self, path_str: str, model_count_i: int,
                          warning_list: list) -> None:
        """Show the result and the warning list (LLFR-00039).

        Inputs:
            path_str: the path of the index, or "" when no model could
                enter it (LLFR-00033).
            model_count_i: how many models it holds.
            warning_list: a tuple (relative path, reason) for each
                skipped model.
        Outputs: none. The window stays open (LLFR-00151).
        """
        title_str = "No index was created, because no model can enter it."
        if path_str:
            title_str = (f"{os.path.basename(path_str)} was created with "
                         f"{model_count_i} models.")
        WarningList(title_str, warning_list, self).exec()
        self.return_focus()
