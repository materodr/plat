"""The choice of MATLAB, and where it is kept between launches."""

import sys

from PyQt6.QtWidgets import QWidget

from model.matlab_program import (
    MAC_SYSTEM_STR, WINDOWS_SYSTEM_STR, usual_folder)
from view import last_folders
from view.file_dialogs import FileDialogs
from view.top_panel import TopPanel

MATLAB_KEY_STR = "matlab_program"
CHOICE_TITLE_STR = "Choose the MATLAB program"
# LLFR-00241: the file of MATLAB on each system.
FILE_FILTER_DICT = {MAC_SYSTEM_STR: "MATLAB (*.app matlab)",
                    WINDOWS_SYSTEM_STR: "MATLAB (matlab.exe)"}
OTHER_FILTER_STR = "MATLAB (matlab)"


class MatlabDialogs(FileDialogs):
    """The functions that MatlabController asks of its view.

    Inputs:
        parent_widget: the main window.
        top_panel: its top panel, whose button shows the MATLAB.
    """

    def __init__(self, parent_widget: QWidget, top_panel: TopPanel) -> None:
        """Keep the panel (LLFR-00243).

        Inputs:
            parent_widget, top_panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.show_matlab = top_panel.show_matlab

    def last_matlab(self) -> str:
        """Return the MATLAB kept from before (LLFR-00248).

        Inputs: none.
        Outputs: the path that the user chose, or "".
        """
        path = last_folders.open_settings().value(MATLAB_KEY_STR)
        return path if isinstance(path, str) else ""

    def keep_matlab(self, path_str: str) -> None:
        """Keep the MATLAB after the app closes (LLFR-00248).

        Inputs:
            path_str: the path that the user chose.
        Outputs: none.
        """
        settings = last_folders.open_settings()
        settings.setValue(MATLAB_KEY_STR, path_str)
        settings.sync()

    def ask_matlab(self) -> str:
        """Ask for the file of MATLAB (LLFR-00241, LLFR-00251).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path(
            CHOICE_TITLE_STR,
            FILE_FILTER_DICT.get(sys.platform, OTHER_FILTER_STR),
            usual_folder())
