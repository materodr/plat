"""The window with the progress of the execution (HLFR-00120)."""

import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget)

from model.execution import RUNNING_STR, ExecutionState
from model.siso_matrix import folder_name
from view import theme
from view.widgets import ElidedLabel, action_button, titled_label

TIMER_TIME_MS_I = 1000


class ProgressWindow(QDialog):
    """Show the stages of the execution, in front of the main window.

    It doesn't block the main window, and closing it only hides it
    (LLFR-00343).

    Inputs:
        parent_widget: the main window.
        stop, cancel: functions without inputs, called by the buttons.

    Attributes:
        matrix_label, matrix_bar: the stage of the SISO matrices.
        analysis_label, analysis_bar: the stage of the analyses.
        case_label: the running case.
        time_label: the time since the execution started.
        stop_button, cancel_button: end the execution.
    """

    def __init__(self, parent_widget: QWidget, stop, cancel) -> None:
        """Create the stages and start to count the time (LLFR-00336).

        Inputs:
            parent_widget, stop, cancel: see the class.
        Outputs: none.
        """
        # A tool window stays in front of the window that it belongs to.
        super().__init__(parent_widget, Qt.WindowType.Tool)
        self.setWindowTitle("Execution")
        self.setFixedWidth(theme.PROGRESS_WINDOW_WIDTH_I)
        self.window_layout = QVBoxLayout(self)
        self.matrix_label, self.matrix_bar = self.add_stage("SISO matrices")
        self.analysis_label, self.analysis_bar = self.add_stage("Analyses")
        # LLFR-00340: below both stages, as it can be in any of them.
        self.case_label = ElidedLabel()
        self.window_layout.addWidget(self.case_label)
        self.time_label = QLabel()
        # LLFR-00342: the same as the buttons of the execute panel.
        self.stop_button = action_button("Stop", stop)
        self.cancel_button = action_button("Cancel", cancel)
        button_layout = QHBoxLayout()
        button_layout.addWidget(self.time_label, 1)
        button_layout.addWidget(self.stop_button)
        button_layout.addWidget(self.cancel_button)
        self.window_layout.addLayout(button_layout)
        # Otherwise the space bar would stop the execution.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        self.start_time_s = time.monotonic()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_time)
        self.timer.start(TIMER_TIME_MS_I)
        self.show_time()

    def add_stage(self, title_str: str) -> tuple:
        """Add a stage below the others (LLFR-00336).

        Inputs:
            title_str: its title.
        Outputs: a tuple (label of its count, bar).
        """
        count_label = QLabel()
        title_layout = QHBoxLayout()
        title_layout.addWidget(titled_label(title_str, "section_title"), 1)
        title_layout.addWidget(count_label)
        progress_bar = QProgressBar()
        progress_bar.setTextVisible(False)
        progress_bar.setRange(0, 1)
        progress_bar.setValue(0)
        self.window_layout.addLayout(title_layout)
        self.window_layout.addWidget(progress_bar)
        return count_label, progress_bar

    def show_progress(self, state: ExecutionState) -> None:
        """Show how far the execution is (LLFR-00337, LLFR-00340).

        Inputs:
            state: the cases with their progress.
        Outputs: none.
        """
        created_i, analysed_i, total_i = state.model_numbers()
        # LLFR-00338: both stages count the linear models.
        for progress_bar, count_label, processed_i in (
                (self.matrix_bar, self.matrix_label, created_i),
                (self.analysis_bar, self.analysis_label, analysed_i)):
            # Without any model, Qt would show a bar that never ends.
            progress_bar.setRange(0, max(total_i, 1))
            progress_bar.setValue(processed_i)
            count_label.setText(f"{processed_i} of {total_i} linear models")
        for number_i, (case, progress) in enumerate(
                state.enabled_dict().items(), 1):
            if progress.state_str == RUNNING_STR:
                count_i = state.model_count_dict.get(case) or 0
                self.case_label.set_full_text(
                    f"Case {number_i} of {len(state.enabled_dict())}, "
                    f"{count_i} linear models: {folder_name(case.choice)}")

    def show_time(self) -> None:
        """Show the time since the start (LLFR-00341).

        Inputs: none.
        Outputs: none.
        """
        elapsed_i = int(time.monotonic() - self.start_time_s)
        self.time_label.setText(
            f"Time: {elapsed_i // 60}:{elapsed_i % 60:02d}")
