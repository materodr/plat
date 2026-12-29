"""Open folders in Finder, Explorer or another file manager."""

import os
import subprocess
import sys

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices


def file_manager_command(folder_str: str, platform_str: str):
    """Build the command that opens a folder (LLFR-00179).

    Inputs:
        folder_str: the absolute path of an existing folder.
        platform_str: the name of the system, as in sys.platform.
    Outputs: the command for subprocess: a list, or a text on Windows,
        where Explorer reads its own quotes.
    """
    if platform_str == "darwin":
        return ["open", "-a", "Finder", folder_str]
    if platform_str == "win32":
        return f'explorer "{folder_str}"'
    return ["xdg-open", folder_str]


def show_in_file_manager(path_str: str) -> bool:
    """Open a folder, or the folder of a file (LLFR-00180).

    Inputs:
        path_str: its path.
    Outputs: False when it doesn't exist any more or the file manager
        can't be started (LLFR-00181).
    """
    path_str = os.path.abspath(path_str)
    if not os.path.exists(path_str):
        return False
    folder_str = (path_str if os.path.isdir(path_str)
                  else os.path.dirname(path_str))
    try:
        subprocess.Popen(file_manager_command(folder_str, sys.platform))
    except OSError:
        return False
    return True


def open_file(path_str: str) -> bool:
    """Open a file with the program of its type (LLFR-00656).

    Inputs:
        path_str: its path.
    Outputs: False when it doesn't exist any more or no program opens it
        (LLFR-00657).
    """
    return os.path.isfile(path_str) and QDesktopServices.openUrl(
        QUrl.fromLocalFile(os.path.abspath(path_str)))
