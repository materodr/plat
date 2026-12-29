"""Entry point of plat. Run it with ``python src/main.py``."""

import sys

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

from view.splash_screen import SplashScreen, app_icon

# The main window is drawn before the libraries are loaded.
LIBRARY_DELAY_MS_I = 100


def main() -> int:
    """Show the main window until the user closes it (LLFR-00001).

    Inputs: none.
    Outputs: the exit code of the app.
    """
    application = QApplication(sys.argv)
    application.setApplicationName("plat")
    # HLFR-00229: in the windows, and in the Dock or the taskbar.
    application.setWindowIcon(app_icon())
    splash_screen = SplashScreen()
    splash_screen.show_now()
    # LLFR-00729: these are slow to load, so they come after it.
    from app import App
    from model import library_warm_up
    from view import last_folders, system_panels, theme
    last_folders.keep_plot_fonts()
    theme.apply_light_palette(application)
    app = App()
    app.main_window.show()
    # LLFR-00730: both in the same step, so that there is no gap.
    splash_screen.close()
    # LLFR-00725: the first dialog opens as fast as the others.
    system_panels.load_panels_soon()
    # LLFR-00735: the first plot or file doesn't wait for them.
    QTimer.singleShot(LIBRARY_DELAY_MS_I, library_warm_up.start_loading)
    # LLFR-00521: the question comes over the window that is already there.
    QTimer.singleShot(0, app.session_controller.reopen_last_session)
    return application.exec()


if __name__ == "__main__":
    sys.exit(main())
