"""The execute panel, on the right of the main window."""

import functools

from PyQt6.QtCore import QFile, Qt
from PyQt6.QtWidgets import (
    QCheckBox, QHBoxLayout, QMessageBox,
    QStackedWidget, QTreeWidgetItem, QWidget)

from model.execution import ExecutionState
from model.execution_batch_file import BATCH_PREFIX_STR
from model.session import Session
from view import theme
from view.background import BackgroundRunner
from view.case_tree import CaseTree
from view.file_dialogs import (
    BATCH_FILTER_STR, MAT_FILTER_STR, FileDialogs)
from view.icon_button import small_icon_button
from view.progress_window import ProgressWindow
from view.side_panels import SidePanel
from view.widgets import ElidedLabel, add_remove_menu, titled_label

NO_FOLDER_STR = "No output folder chosen"
# LLFR-00262: the field of ExecutionOptions of each option, with its text.
OPTION_TUPLE = (
    ("saves_plots_b", "Save PNG files"),
    ("saves_data_b", "Save the analysis data"))
# LLFR-00674: how many groups of cases the question shows at once.
GROUP_LIMIT_I = 5


class ExecutePanel(SidePanel):
    """The panel where the user prepares the execution.

    connect_controller gives it the controller that its parts call.

    Attributes:
        folder_button, folder_label: choose the output folder and show it.
        option_box_dict: the tick box of each field of ExecutionOptions.
        reuse_box: tells whether saved SISO matrices are reused.
        play_button, pause_button, cancel_button: control the execution.
        add_button, remove_button, remove_all_button: change the
            execution batch.
        save_batch_button, open_batch_button: its file.
        case_tree: the cases with their progress.
        message_label: the text shown in place of the cases.
        case_stack: shows the cases or that text.
    """

    def __init__(self) -> None:
        """Create the three blocks (LLFR-00256, LLFR-00257).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("execute_panel", "Execute")
        # The line of the levels needs it.
        self.setMinimumWidth(theme.EXECUTE_MINIMUM_WIDTH_I)
        self.controller = None
        self.is_running_b = False
        self.panel_layout.setSpacing(theme.BLOCK_SPACING_I)
        self.create_output_folder()
        self.add_line()
        self.create_options()
        self.add_line()
        self.create_cases()

    def create_output_folder(self) -> None:
        """Create the block of the output folder (LLFR-00258).

        Inputs: none.
        Outputs: none.
        """
        self.folder_button = small_icon_button(
            "open", "Output folder",
            "Choose the folder in which the results are saved",
            lambda: self.controller.choose_output_folder())
        self.folder_label = ElidedLabel(NO_FOLDER_STR)
        choice_layout = QHBoxLayout()
        choice_layout.addWidget(self.folder_button)
        choice_layout.addWidget(self.folder_label, 1)
        self.panel_layout.addLayout(choice_layout)

    def create_options(self) -> None:
        """Create the block of the options (LLFR-00262).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Options",
                                                 "section_title"))
        self.option_box_dict = {}
        for field_str, text_str in OPTION_TUPLE:
            option_box = aligned_box(text_str)
            option_box.toggled.connect(
                lambda is_ticked_b, name_str=field_str:
                self.controller.set_option(name_str, is_ticked_b))
            self.option_box_dict[field_str] = option_box
            self.panel_layout.addWidget(option_box)
        # LLFR-00315: it saves the time of creating them again.
        self.reuse_box = aligned_box("Reuse the saved SISO matrices")
        self.reuse_box.setToolTip(
            # LLFR-00683: everything that a match needs.
            "A saved SISO matrix is reused when:\n"
            "• it is in the subfolder with the name of the case;\n"
            "• it has the same model folder and analysis model manager;\n"
            "• it has every SISO system that the case needs;\n"
            "• it has every linear model that passes the filters now, "
            "with the same trim values;\n"
            "• it was saved with a subindex, by version 0.033 or later.\n"
            "If several match, the most recent one is used.\n\n"
            "Play asks first when the analysis model manager, the "
            "analysis model\nor a linear model may have changed, and "
            "creates the other SISO matrices.")
        self.reuse_box.toggled.connect(
            lambda is_ticked_b: self.controller.set_reuse(is_ticked_b))
        self.panel_layout.addWidget(self.reuse_box)

    def create_cases(self) -> None:
        """Create the block of the cases (LLFR-00265).

        Inputs: none.
        Outputs: none.
        """
        # LLFR-00288: the execution, on the line of the title.
        self.play_button = small_icon_button(
            "play", "Play", "Start the execution of the cases",
            lambda: self.controller.start_execution())
        self.pause_button = small_icon_button(
            "pause", "Pause", "Pause the execution, to continue it later",
            lambda: self.controller.pause_execution())
        self.cancel_button = small_icon_button(
            "cancel", "Cancel", "Cancel the execution",
            lambda: self.controller.cancel_execution())
        # LLFR-00280: the icons of the sets.
        self.add_button = small_icon_button(
            "add", "Add cases",
            "Add the cases that the filter set and the analysis set "
            "form", lambda: self.controller.add_cases())
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected cases",
            self.remove_selected)
        self.remove_all_button = small_icon_button(
            "remove_all", "Remove all", "Remove all the cases",
            lambda: self.controller.remove_all())
        # LLFR-00596: the icons of the files of the sets.
        self.save_batch_button = small_icon_button(
            "save", "Save batch", "Save the execution batch to a file",
            lambda: self.controller.save_batch())
        self.open_batch_button = small_icon_button(
            "open", "Open batch", "Open a saved execution batch",
            lambda: self.controller.open_batch())
        self.panel_layout.addWidget(titled_label("Execution batch",
                                                 "section_title"))
        button_layout = QHBoxLayout()
        for button in (self.play_button, self.pause_button,
                       self.cancel_button):
            button_layout.addWidget(button)
        button_layout.addSpacing(theme.EXECUTION_SPACING_I)
        for button in (self.add_button, self.remove_button,
                       self.remove_all_button, self.save_batch_button,
                       self.open_batch_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        self.panel_layout.addLayout(button_layout)
        self.case_tree = CaseTree()
        self.case_tree.setAccessibleName("Execution batch")
        self.case_tree.cases_placed.connect(
            lambda position_list, row_i: self.controller.place_cases(
                position_list, row_i))
        self.case_tree.itemSelectionChanged.connect(
            self.show_remove_button)
        add_remove_menu(self.case_tree, self.remove_selected,
                        lambda: self.controller.remove_all(),
                        self.case_tree.is_block_selected,
                        self.menu_actions,
                        lambda item: "Remove case" if item.parent()
                        else "Remove")
        self.show_remove_button()
        # LLFR-00268: a text takes the place of an empty list.
        self.message_label = titled_label("", "hint")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.case_stack = QStackedWidget()
        self.case_stack.addWidget(self.case_tree)
        self.case_stack.addWidget(self.message_label)
        self.panel_layout.addWidget(self.case_stack, 1)

    def remove_selected(self) -> None:
        """Remove the selected cases (LLFR-00281, LLFR-00283).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_cases(
            self.case_tree.selected_positions())

    def menu_actions(self, item: QTreeWidgetItem) -> list:
        """List what the menu does besides removing (LLFR-00401).

        Inputs:
            item: the line under the mouse.
        Outputs: tuples (text, function without inputs).
        """
        action_list = self.disable_actions()
        case_item = item.parent()
        if case_item is not None:
            case_i = self.case_tree.indexOfTopLevelItem(case_item)
            analysis_i = case_item.indexOfChild(item)
            case = list(self.case_tree.progress_dict)[case_i]
            element = case.analysis_tuple[analysis_i]
            # LLFR-00405: the user sees which one leaves.
            action_list.insert(0, (
                f"Remove {element.siso_name_str}, "
                f"{element.analysis_name_str}", functools.partial(
                    self.controller.remove_analysis, case_i, analysis_i)))
        return action_list

    def disable_actions(self) -> list:
        """List how the menu disables and enables (LLFR-00394).

        Inputs: none.
        Outputs: tuples (text, function without inputs), for the selected
            cases (LLFR-00395).
        """
        position_list = self.case_tree.selected_positions()
        disabled_set = {
            position_i in self.case_tree.disabled_positions()
            for position_i in position_list}
        return [(text_str, functools.partial(
            self.controller.disable_cases, position_list, is_disabled_b))
            for text_str, is_disabled_b in (("Disable", True),
                                            ("Enable", False))
            if (not is_disabled_b) in disabled_set]

    def show_remove_button(self) -> None:
        """Enable the remove buttons (LLFR-00281, LLFR-00580).

        Inputs: none.
        Outputs: none.
        """
        self.remove_button.setEnabled(
            not self.is_running_b
            and bool(self.case_tree.selected_positions()))
        self.remove_all_button.setEnabled(
            not self.is_running_b
            and self.case_tree.topLevelItemCount() > 0)

    def connect_controller(self, controller) -> None:
        """Set what the button and the options call (LLFR-00258).

        Inputs:
            controller: the ExecutionController.
        Outputs: none.
        """
        self.controller = controller

    def show_execution(self, session: Session,
                       state: ExecutionState) -> None:
        """Show the choices and the cases (LLFR-00270).

        Inputs:
            session: the current session.
            state: the cases and what the user can do.
        Outputs: none.
        """
        # LLFR-00259, LLFR-00260: the name, with the path in the tip.
        self.folder_label.show_path(session.output_folder_path_str,
                                    NO_FOLDER_STR)
        for field_str, option_box in self.option_box_dict.items():
            option_box.blockSignals(True)
            option_box.setChecked(getattr(session.options, field_str))
            option_box.blockSignals(False)
        self.reuse_box.blockSignals(True)
        self.reuse_box.setChecked(session.reuses_matrices_b)
        self.reuse_box.blockSignals(False)
        # LLFR-00299: nothing changes while the execution runs.
        self.is_running_b = state.is_running_b
        for widget in (self.folder_button, *self.option_box_dict.values(),
                       self.play_button, self.reuse_box,
                       self.open_batch_button):
            widget.setEnabled(not state.is_running_b)
        self.case_tree.setContextMenuPolicy(
            Qt.ContextMenuPolicy.NoContextMenu if state.is_running_b
            else Qt.ContextMenuPolicy.CustomContextMenu)
        # LLFR-00530: the order changes only while nothing runs.
        self.case_tree.setDragEnabled(not state.is_running_b)
        self.add_button.setEnabled(state.can_add_b
                                   and not state.is_running_b)
        self.play_button.set_available(state.can_start_b)
        # LLFR-00293, LLFR-00294: when each one has something to end.
        self.pause_button.setEnabled(state.is_running_b)
        self.cancel_button.setEnabled(state.is_running_b
                                      or state.is_paused_b)
        self.case_tree.show_cases(state.progress_dict,
                                  state.model_count_dict,
                                  session.options.saves_plots_b,
                                  session.disabled_case_tuple)
        self.show_remove_button()
        self.message_label.setText(empty_text(session, state.can_add_b))
        self.case_stack.setCurrentIndex(
            0 if state.progress_dict else 1)


def aligned_box(text_str: str) -> QCheckBox:
    """Create a tick box in line with the titles (LLFR-00389).

    Inputs:
        text_str: its text.
    Outputs: the tick box. macOS would put it 2 pixels to the left.
    """
    tick_box = QCheckBox(text_str)
    tick_box.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
    return tick_box


def empty_text(session: Session, can_add_b: bool) -> str:
    """Say what the cases still need (LLFR-00268).

    Inputs:
        session: the current session.
        can_add_b: True when the sets form a case.
    Outputs: the text shown while there is no case.
    """
    if can_add_b:
        return "Press + to add the cases that the two sets form."
    missing_list = [name_str for name_str, set_tuple in (
        ("filter set", session.filter_set_tuple),
        ("analysis set", session.analysis_set_tuple))
        if not set_tuple]
    if missing_list:
        return f"Add elements to the {' and to the '.join(missing_list)}."
    return "No element of the filter set has a ticked configuration."


class ExecuteView(FileDialogs):
    """The panel with its dialog, as ExecutionController needs them.

    Inputs:
        parent_widget: the main window.
        panel: its execute panel.
    """

    def __init__(self, parent_widget: QWidget, panel: ExecutePanel) -> None:
        """Keep the panel (LLFR-00270).

        Inputs:
            parent_widget, panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.panel = panel
        self.progress_window = None
        self.was_running_b = False
        self.background_runner = BackgroundRunner(panel)
        self.run_in_background = self.background_runner.run_in_background

    def show_execution(self, session: Session,
                       state: ExecutionState) -> None:
        """Show the execution in the whole window (LLFR-00299).

        Inputs:
            session, state: see ExecutePanel.show_execution.
        Outputs: none.
        """
        self.panel.show_execution(session, state)
        self.parent_widget.lock_choices(state.is_running_b)
        # LLFR-00710: the full run has a window of its own.
        is_shown_b = state.is_running_b and not state.is_part_b
        is_start_b = is_shown_b and not self.was_running_b
        self.was_running_b = is_shown_b
        if is_shown_b and self.progress_window is None:
            self.progress_window = ProgressWindow(
                self.parent_widget, (self.panel.play_button.click,
                                     self.panel.pause_button.click,
                                     self.panel.cancel_button.click))
        if self.progress_window is None:
            return
        if not state.is_part_b and (state.is_running_b
                                    or state.is_paused_b):
            # LLFR-00343: a window that the user closed stays closed until
            # the next click on play.
            if is_start_b:
                self.progress_window.show()
            self.progress_window.show_progress(state)
        else:
            # LLFR-00344: there is nothing left to show.
            self.progress_window.close()
            self.progress_window.deleteLater()
            self.progress_window = None

    def ask_old_files(self, clear_count_i: int, reused_count_i) -> str:
        """Ask what to do with the old files (HLFR-00136, LLFR-00415).

        Inputs:
            clear_count_i: how many files would be cleared.
            reused_count_i: how many SISO matrices will be reused, or None
                while the reuse is unticked (HLFR-00137).
        Outputs: "clear", "keep" or "cancel" (LLFR-00411).
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Question)
        message_box.setWindowTitle("Files of earlier executions")
        message_box.setText("Clear the files of earlier executions?")
        text_str = (f"The output folder has {clear_count_i} file(s) of "
                    "earlier executions: SISO matrices, KPI matrices, "
                    "analysis data and PNG files.")
        clear_str, keep_str = "Clear", "Keep"
        if reused_count_i is not None:
            text_str = (f"{reused_count_i} saved SISO matrix file(s) will be "
                        f"reused. The output folder has {clear_count_i} "
                        "other file(s) of earlier executions.")
            clear_str, keep_str = "Keep only the reused", "Keep all"
        message_box.setInformativeText(
            f"{text_str}\n\nCleared files go to the trash.")
        clear_button = message_box.addButton(
            clear_str, QMessageBox.ButtonRole.DestructiveRole)
        keep_button = message_box.addButton(
            keep_str, QMessageBox.ButtonRole.AcceptRole)
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        # The return key never clears anything.
        message_box.setDefaultButton(keep_button)
        message_box.exec()
        return {clear_button: "clear", keep_button: "keep"}.get(
            message_box.clickedButton(), "cancel")

    def ask_changed_versions(self, text_list: list) -> str:
        """Ask whether to reuse the SISO matrices (HLFR-00214, LLFR-00673).

        Inputs:
            text_list: a text for each group of cases, with what may have
                changed (LLFR-00674).
        Outputs: "reuse", "create" or "cancel".
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Question)
        message_box.setWindowTitle("SISO matrices to reuse")
        message_box.setText("Reuse these SISO matrices?")
        shown_str = "\n\n".join(text_list[:GROUP_LIMIT_I])
        if len(text_list) > GROUP_LIMIT_I:
            shown_str += "\n\n..."
            message_box.setDetailedText("\n\n".join(text_list))
        message_box.setInformativeText(
            "Something may have changed since they were created.\n\n"
            + shown_str)
        reuse_button = message_box.addButton(
            "Reuse", QMessageBox.ButtonRole.AcceptRole)
        create_button = message_box.addButton(
            "Create again", QMessageBox.ButtonRole.ActionRole)
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        # The return key takes the answer that is never out of date.
        message_box.setDefaultButton(create_button)
        message_box.exec()
        return {reuse_button: "reuse", create_button: "create"}.get(
            message_box.clickedButton(), "cancel")

    def move_to_trash(self, path_list: list) -> list:
        """Move files to the trash (LLFR-00409, LLFR-00414).

        Inputs:
            path_list: their paths.
        Outputs: the paths of those that couldn't be moved.
        """
        return [path_str for path_str in path_list
                if not QFile(path_str).moveToTrash()]

    def ask_batch_to_save(self, path_str: str) -> str:
        """Ask where the execution batch is saved (LLFR-00588).

        Inputs:
            path_str: the file proposed, or "".
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_save_path("Save execution batch", MAT_FILTER_STR,
                                  path_str or BATCH_PREFIX_STR + "new.mat")

    def ask_batch_to_open(self) -> str:
        """Ask for the execution batch file to open (LLFR-00587).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open execution batch", BATCH_FILTER_STR)

    def ask_unsaved_batch(self) -> str:
        """Ask what to do with the unsaved batch (LLFR-00591).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("execution batch")

    def ask_output_folder(self) -> str:
        """Ask for the output folder (LLFR-00258).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_folder("Choose the output folder")
