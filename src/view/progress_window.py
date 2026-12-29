"""The windows with the progress of the long tasks (HLFR-00120)."""

import time

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QProgressBar, QVBoxLayout, QWidget)

from model.documentation import DocumentationState
from model.execution import RUNNING_STR, ExecutionState
from model.full_run import FullRunState
from model.siso_matrix import case_text
from view import theme
from view.widgets import ElidedLabel, action_button, titled_label

TIMER_TIME_MS_I = 1000


class TaskWindow(QDialog):
    """Show how far a long task is, in front of the main window.

    It doesn't block the main window, and closing it only hides it
    (LLFR-00343, LLFR-00506).

    Inputs:
        parent_widget: the main window.
        title_str: the title of the window.
        stage_list: the titles of the stages, from top to bottom.
        button_list: tuples (text, function without inputs) of the
            buttons, from left to right.
        has_percentage_b: False without a percentage above the stages.

    Attributes:
        stage_list: a tuple (label of the count, bar) for each stage.
        case_label: which case runs, or what else is done.
        name_label: the name of the running case.
        percentage_label: how much of the whole task is done, or None.
        time_label: how long the task has run.
        button_list: its buttons, in the order of the texts.
    """

    def __init__(self, parent_widget: QWidget, title_str: str,
                 stage_list: list, button_list: list,
                 has_percentage_b: bool = True) -> None:
        """Create the stages and start to count the time (LLFR-00336).

        Inputs:
            parent_widget, title_str, stage_list, button_list,
                has_percentage_b: see the class.
        Outputs: none.
        """
        # A tool window stays in front of the window that it belongs to.
        super().__init__(parent_widget, Qt.WindowType.Tool)
        self.setWindowTitle(title_str)
        self.setFixedWidth(theme.PROGRESS_WINDOW_WIDTH_I)
        self.window_layout = QVBoxLayout(self)
        self.percentage_label = None
        if has_percentage_b:
            self.add_percentage()
        self.stage_list = [self.add_stage(stage_str)
                           for stage_str in stage_list]
        # LLFR-00340: below the stages, as it can be in any of them.
        self.case_label = ElidedLabel()
        self.window_layout.addWidget(self.case_label)
        # LLFR-00715: a long name has the whole line.
        self.name_label = ElidedLabel()
        self.window_layout.addWidget(self.name_label)
        self.time_label = QLabel()
        # LLFR-00342, LLFR-00498, LLFR-00508: as those of the panel.
        self.button_list = [action_button(text_str, action)
                            for text_str, action in button_list]
        button_layout = QHBoxLayout()
        button_layout.addWidget(self.time_label, 1)
        for button in self.button_list:
            button_layout.addWidget(button)
        self.window_layout.addLayout(button_layout)
        # Otherwise the space bar would press a button.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFocus()
        # LLFR-00341: the time before the last pause, and when it went on.
        self.earlier_time_s = 0.0
        self.start_time_s = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.show_time)
        self.timer.start(TIMER_TIME_MS_I)
        self.count_time(True)

    def add_percentage(self) -> None:
        """Add the percentage above the stages (LLFR-00653, HLFR-00228).

        Inputs: none.
        Outputs: none.
        """
        self.percentage_label = titled_label("0%", "panel_title")
        top_layout = QHBoxLayout()
        top_layout.addWidget(titled_label("Total progress", "panel_title"),
                             1)
        top_layout.addWidget(self.percentage_label)
        self.window_layout.addLayout(top_layout)

    def show_case(self, text_str: str, name_str: str = "") -> None:
        """Show what is done now (LLFR-00340, LLFR-00715).

        Inputs:
            text_str: which case it is, or what else is done.
            name_str: the name of the case, or "".
        Outputs: none.
        """
        self.case_label.set_full_text(text_str)
        self.name_label.set_full_text(name_str)

    def show_execution_case(self, state: ExecutionState) -> None:
        """Show the running case of an execution (LLFR-00340).

        Inputs:
            state: the cases with their progress.
        Outputs: none.
        """
        if not state.is_running_b:
            self.show_case("Paused")
        elif state.is_checking_b:
            # LLFR-00682: MATLAB may have to start first.
            self.show_case(
                "Checking the versions of the SISO matrices to reuse")
        for number_i, (case, progress) in enumerate(
                state.enabled_dict().items(), 1):
            if progress.state_str == RUNNING_STR:
                count_i = state.model_count_dict.get(case) or 0
                self.show_case(
                    f"Case {number_i} of {len(state.enabled_dict())}, "
                    f"{count_i} linear models", case_text(case))

    def show_documented_case(self, state: DocumentationState) -> None:
        """Show the running case of a generation (LLFR-00481).

        Inputs:
            state: the DocumentationState.
        Outputs: none.
        """
        if state.case_str:
            self.show_case(f"Case {state.done_i + 1} of {state.total_i}",
                           state.case_str)
        else:
            # Before the first case, the folder is searched (LLFR-00448).
            self.show_case("Creating the files" if state.total_i
                           else "Looking for the results")

    def count_time(self, is_running_b: bool) -> None:
        """Count the time only while the task runs (LLFR-00341).

        Inputs:
            is_running_b: False after a pause, when it can continue.
        Outputs: none.
        """
        if is_running_b and self.start_time_s is None:
            self.start_time_s = time.monotonic()
        elif not is_running_b and self.start_time_s is not None:
            self.earlier_time_s += time.monotonic() - self.start_time_s
            self.start_time_s = None
        self.show_time()

    def show_count(self, stage_i: int, done_i: int, total_i: int,
                   unit_str: str) -> None:
        """Show how far one stage is (LLFR-00337, LLFR-00480).

        Inputs:
            stage_i: the position of the stage.
            done_i, total_i: how many are done, and how many there are.
            unit_str: what is counted.
        Outputs: none.
        """
        count_label, progress_bar = self.stage_list[stage_i]
        # Without anything to count, Qt would show a bar that never ends.
        progress_bar.setRange(0, max(total_i, 1))
        progress_bar.setValue(done_i)
        count_label.setText(f"{done_i} of {total_i} {unit_str}")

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

    def show_time(self) -> None:
        """Show how long the task has run (LLFR-00341).

        Inputs: none.
        Outputs: none.
        """
        elapsed_s = self.earlier_time_s
        if self.start_time_s is not None:
            elapsed_s += time.monotonic() - self.start_time_s
        self.time_label.setText(
            f"Time: {int(elapsed_s) // 60}:{int(elapsed_s) % 60:02d}")


class ProgressWindow(TaskWindow):
    """The progress of the execution (HLFR-00120).

    Inputs:
        parent_widget: the main window.
        action_tuple: functions without inputs that continue, pause and
            cancel the execution.

    Attributes:
        continue_button, pause_button, cancel_button: control it.
        matrix_label, matrix_bar: the stage of the SISO matrices.
        analysis_label, analysis_bar: the stage of the analyses.
    """

    def __init__(self, parent_widget: QWidget, action_tuple: tuple) -> None:
        """Create the two stages (LLFR-00336).

        Inputs:
            parent_widget, action_tuple: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget, "Execution",
                         ["SISO matrices", "Analyses"], list(zip(
                             ("Continue", "Pause", "Cancel"), action_tuple)))
        self.continue_button, self.pause_button, self.cancel_button = (
            self.button_list)
        self.matrix_label, self.matrix_bar = self.stage_list[0]
        self.analysis_label, self.analysis_bar = self.stage_list[1]

    def show_progress(self, state: ExecutionState) -> None:
        """Show how far the execution is (LLFR-00337, LLFR-00340).

        Inputs:
            state: the cases with their progress.
        Outputs: none.
        """
        created_i, analysed_i, total_i = state.model_numbers()
        # LLFR-00654: each stage is half of it.
        self.percentage_label.setText(f"{state.percentage()}%")
        # LLFR-00338: both stages count the linear models.
        for stage_i, processed_i in enumerate((created_i, analysed_i)):
            self.show_count(stage_i, processed_i, total_i, "linear models")
        # LLFR-00498: it continues only after a pause.
        self.continue_button.setEnabled(not state.is_running_b)
        self.pause_button.setEnabled(state.is_running_b)
        self.count_time(state.is_running_b)
        self.show_execution_case(state)


class DocumentationWindow(TaskWindow):
    """The progress of the documentation (HLFR-00146).

    Inputs:
        parent_widget: the main window.
        cancel_action: a function without inputs that cancels it.

    Attributes:
        cancel_button: cancels it.
    """

    def __init__(self, parent_widget: QWidget, cancel_action) -> None:
        """Create the stage of the cases (LLFR-00480).

        Inputs:
            parent_widget, cancel_action: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget, "Documentation", ["Cases"],
                         [("Cancel", cancel_action)],
                         has_percentage_b=False)
        self.cancel_button, = self.button_list

    def show_progress(self, state: DocumentationState) -> None:
        """Show how far the generation is (LLFR-00480, LLFR-00481).

        Inputs:
            state: the DocumentationState.
        Outputs: none.
        """
        self.show_count(0, state.done_i, state.total_i, "cases")
        self.show_documented_case(state)


class FullRunWindow(TaskWindow):
    """The progress of the full run (HLFR-00224).

    Inputs:
        parent_widget: the main window.
        action_tuple: functions without inputs that continue, pause and
            cancel it (LLFR-00713).

    Attributes:
        continue_button, pause_button, cancel_button: control it.
    """

    def __init__(self, parent_widget: QWidget, action_tuple: tuple) -> None:
        """Create the three bars (LLFR-00711, LLFR-00713).

        Inputs:
            parent_widget, action_tuple: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget, "Full run",
                         ["SISO matrices", "Analyses", "Documentation"],
                         list(zip(("Continue", "Pause", "Cancel"),
                                  action_tuple)))
        self.continue_button, self.pause_button, self.cancel_button = (
            self.button_list)

    def show_progress(self, state: FullRunState) -> None:
        """Show how far the full run is (LLFR-00711, LLFR-00712).

        Inputs:
            state: the FullRunState.
        Outputs: none.
        """
        self.percentage_label.setText(f"{state.percentage()}%")
        for stage_i, number_tuple in enumerate(state.stage_numbers()):
            self.show_count(stage_i, *number_tuple, "linear models")
        self.continue_button.setEnabled(not state.is_running_b())
        self.pause_button.setEnabled(state.can_pause_b())
        self.cancel_button.setEnabled(state.can_cancel_b())
        self.count_time(state.is_running_b())
        if state.is_documenting_b:
            self.show_documented_case(state.documentation)
        else:
            self.show_execution_case(state.execution)
