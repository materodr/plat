"""Entry point of plat. Run it with ``python src/main.py``."""

import sys

from PyQt6.QtWidgets import QApplication

from controller.envelope_controller import EnvelopeController
from controller.filtering_controller import FilteringController
from controller.index_controller import IndexController
from controller.session_controller import SessionController
from view import theme
from view.envelope_window import EnvelopeWindow
from view.filtering_panel import FilteringView
from view.index_window import IndexWindow
from view.main_window import MainWindow
from view.session_dialogs import SessionDialogs


class App:
    """The windows of plat, connected to their controllers.

    Attributes:
        main_window: the main window, not shown yet.
        session_controller, filtering_controller: its controllers.
        index_window, envelope_window: the creation windows, or None
            until the user opens them.
    """

    def __init__(self) -> None:
        """Create the main window and connect its buttons.

        Inputs: none.
        Outputs: none.
        """
        self.index_window = None
        self.envelope_window = None
        self.main_window = MainWindow()
        self.session_controller = SessionController(
            SessionDialogs(self.main_window))
        panel = self.main_window.filtering_panel
        self.filtering_controller = FilteringController(
            self.session_controller, FilteringView(self.main_window, panel))
        panel.connect_controller(self.filtering_controller)
        # LLFR-00004, LLFR-00005: what each button does.
        top_panel = self.main_window.top_panel
        for button, action in (
                (top_panel.new_button, self.session_controller.new_session),
                (top_panel.save_button, self.session_controller.save_session),
                (top_panel.open_button, self.session_controller.open_session),
                (top_panel.index_button, self.open_index_window),
                (top_panel.envelope_filter_button,
                 self.open_envelope_window)):
            button.connect_action(action)
        # LLFR-00011: closing the app is one way to lose unsaved changes.
        self.main_window.may_close = self.may_close

    def open_index_window(self) -> None:
        """Open the index creation, or bring it to the front (LLFR-00014).

        Inputs: none.
        Outputs: none.
        """
        if self.index_window is None or not self.index_window.isVisible():
            self.index_window = IndexWindow(self.main_window)
            self.index_window.controller = IndexController(
                self.index_window, self.filtering_controller.file_saved)
            self.main_window.top_panel.index_button.follow_window(
                self.index_window)
        show_window(self.index_window)

    def open_envelope_window(self) -> None:
        """Open the envelope filter creation, or bring it to the front.

        Inputs: none.
        Outputs: none (LLFR-00041).
        """
        if (self.envelope_window is None
                or not self.envelope_window.isVisible()):
            self.envelope_window = EnvelopeWindow(self.main_window)
            self.envelope_window.controller = EnvelopeController(
                self.envelope_window, self.filtering_controller.file_saved)
            self.envelope_window.controller.refresh()
            self.main_window.top_panel.envelope_filter_button.follow_window(
                self.envelope_window)
        show_window(self.envelope_window)

    def may_close(self) -> bool:
        """Ask before the app loses unsaved changes.

        Inputs: none.
        Outputs: True when neither the envelope filter being edited
            (LLFR-00013) nor the session (LLFR-00011) keeps the app open.
        """
        if (self.envelope_window is not None
                and self.envelope_window.isVisible()
                and not self.envelope_window.may_close()):
            return False
        if not self.session_controller.may_leave_session():
            return False
        # Qt closes the other windows after the main one. The filter was
        # already asked about, so its window closes without a question.
        if self.envelope_window is not None:
            self.envelope_window.close_without_question()
        return True


def show_window(window) -> None:
    """Show a window in front of the others (LLFR-00014, LLFR-00041).

    Inputs:
        window: a creation window.
    Outputs: none.
    """
    window.showNormal() if window.isMinimized() else window.show()
    window.raise_()
    window.activateWindow()


def main() -> int:
    """Show the main window until the user closes it (LLFR-00001).

    Inputs: none.
    Outputs: the exit code of the app.
    """
    application = QApplication(sys.argv)
    application.setApplicationName("plat")
    theme.apply_light_palette(application)
    app = App()
    app.main_window.show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
