"""The full run in the main window: its buttons, window and questions.

FullRunView has the functions that
controller.full_run_controller.FullRunController asks of its view.
"""

from PyQt6.QtCore import QStandardPaths
from PyQt6.QtWidgets import QMainWindow, QMessageBox

from model.full_run import FullRunState
from view.file_dialogs import FileDialogs
from view.progress_window import FullRunWindow
from view.top_panel import TopPanel


class FullRunView(FileDialogs):
    """Show the full run in the top panel and in a window (HLFR-00224).

    Inputs:
        parent_widget: the main window.
        top_panel: the panel with its three buttons.

    Attributes:
        progress_window: the window with the three bars, or None.
    """

    def __init__(self, parent_widget: QMainWindow,
                 top_panel: TopPanel) -> None:
        """Keep the panel (LLFR-00239).

        Inputs:
            parent_widget, top_panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.top_panel = top_panel
        self.progress_window = None
        self.was_running_b = False

    def show_full_run(self, state: FullRunState) -> None:
        """Show the buttons and the window (LLFR-00710).

        Inputs:
            state: the FullRunState.
        Outputs: none.
        """
        self.top_panel.show_full_run(state)
        if not state.is_active_b:
            if self.progress_window is not None:
                self.progress_window.close()
                self.progress_window.deleteLater()
                self.progress_window = None
            self.was_running_b = False
            return
        if self.progress_window is None:
            # LLFR-00713: the same as the buttons of the top panel.
            self.progress_window = FullRunWindow(
                self.parent_widget, (self.top_panel.play_button.click,
                                     self.top_panel.pause_button.click,
                                     self.top_panel.cancel_button.click))
        # A window that the user closed comes back only after a pause.
        if state.is_running_b() and not self.was_running_b:
            self.progress_window.show()
        if state.execution.is_asking_b:
            # LLFR-00867: the question comes before the progress.
            self.progress_window.hide()
        self.was_running_b = state.is_running_b()
        self.progress_window.show_progress(state)

    def ask_plots(self) -> str:
        """Ask whether to save the PNG files (LLFR-00698).

        Inputs: none.
        Outputs: "tick", "without" or "cancel".
        """
        message_box = QMessageBox(self.parent_widget)
        message_box.setIcon(QMessageBox.Icon.Question)
        message_box.setWindowTitle("Full run")
        message_box.setText("Save the PNG files too?")
        message_box.setInformativeText(
            "\"Save PNG files\" is unticked. Without these files, the "
            "documents can't be created.")
        tick_button = message_box.addButton(
            "Tick it and start", QMessageBox.ButtonRole.AcceptRole)
        without_button = message_box.addButton(
            "Start without it", QMessageBox.ButtonRole.DestructiveRole)
        message_box.addButton(QMessageBox.StandardButton.Cancel)
        message_box.setDefaultButton(tick_button)
        message_box.exec()
        return {tick_button: "tick", without_button: "without"}.get(
            message_box.clickedButton(), "cancel")

    def desktop_folder(self) -> str:
        """Find the desktop of the user (HLFR-00223, LLFR-00704).

        Inputs: none.
        Outputs: its path.
        """
        return QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation)
