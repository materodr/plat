"""Entry point of plat. Run it with ``python src/main.py``."""

import sys

from PyQt6.QtWidgets import QApplication

from controller.session_controller import SessionController
from view import theme
from view.main_window import MainWindow
from view.session_dialogs import SessionDialogs


def build_app() -> tuple:
    """Create the main window and connect it to the session.

    Inputs: none.
    Outputs: a tuple (main window, session controller), not shown yet.
    """
    main_window = MainWindow()
    controller = SessionController(SessionDialogs(main_window))
    # LLFR-00004: what each session button does. The lambdas drop the
    # "checked" value that Qt sends with a click.
    top_panel = main_window.top_panel
    top_panel.new_button.clicked.connect(lambda: controller.new_session())
    top_panel.save_button.clicked.connect(lambda: controller.save_session())
    top_panel.open_button.clicked.connect(lambda: controller.open_session())
    # LLFR-00011: closing the app is one way to lose unsaved changes.
    main_window.may_close = controller.may_leave_session
    return main_window, controller


def main() -> int:
    """Show the main window until the user closes it (LLFR-00001).

    Inputs: none.
    Outputs: the exit code of the app.
    """
    application = QApplication(sys.argv)
    application.setApplicationName("plat")
    theme.apply_light_palette(application)
    window_tuple = build_app()
    window_tuple[0].show()
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
