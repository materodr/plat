"""What the app keeps between launches: last folders and last session.

The folders are in the settings that the operating system keeps for the
app and its user. An operation is named by the title of its dialog.
"""

import os
import sys

from PyQt6.QtCore import QSettings, QStandardPaths

APP_NAME_STR = "plat"
FOLDER_GROUP_STR = "last_folders/"
# LLFR-00149: the last folder of all the operations together.
ANY_OPERATION_STR = "any"


def open_settings() -> QSettings:
    """Return the settings of the app (LLFR-00148).

    Inputs: none.
    Outputs: the settings. Tests replace this function, so they never
        change those of the user.
    """
    return QSettings(APP_NAME_STR, APP_NAME_STR)


def last_session_path() -> str:
    """Return the file of the automatic save (LLFR-00519).

    Inputs: none.
    Outputs: its path. Tests replace this function, so they never change
        the last session of the user.
    """
    return os.path.join(QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.GenericDataLocation),
        APP_NAME_STR, "last_session.json")


def keep_plot_fonts() -> None:
    """Keep the list of fonts of the plots between launches (LLFR-00736).

    Inputs: none.
    Outputs: none. An executable of PyInstaller gives matplotlib a new
        folder at each launch, so it would search all the fonts of the
        computer again, which takes many seconds.
    """
    if not getattr(sys, "frozen", False):
        return
    folder_str = os.path.join(os.path.dirname(last_session_path()),
                              "matplotlib")
    try:
        os.makedirs(folder_str, exist_ok=True)
    except OSError:
        # The plots are the same without it.
        return
    os.environ["MPLCONFIGDIR"] = folder_str


def own_last_folder(operation_str: str) -> str:
    """Return the last folder of one operation (LLFR-00147).

    Inputs:
        operation_str: the title of the dialog.
    Outputs: the folder, or "" when there is none or it no longer exists.
    """
    folder_str = open_settings().value(FOLDER_GROUP_STR + operation_str)
    if isinstance(folder_str, str) and os.path.isdir(folder_str):
        return folder_str
    return ""


def last_folder(operation_str: str) -> str:
    """Return the folder in which a dialog starts (LLFR-00149).

    Inputs:
        operation_str: the title of the dialog.
    Outputs: the last folder of the operation or, without one, of any
        operation; "" when there is none.
    """
    return (own_last_folder(operation_str)
            or own_last_folder(ANY_OPERATION_STR))


def remember_folder(operation_str: str, folder_str: str) -> None:
    """Keep the folder that the user chose (LLFR-00147, LLFR-00148).

    Inputs:
        operation_str: the title of the dialog.
        folder_str: the folder, or "" when the user cancelled.
    Outputs: none.
    """
    if folder_str:
        settings = open_settings()
        for name_str in (operation_str, ANY_OPERATION_STR):
            settings.setValue(FOLDER_GROUP_STR + name_str, folder_str)
        settings.sync()
