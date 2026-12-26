"""The MATLAB that the user chose: its program and its version.

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import os
import re
import sys

from model.files import FileProblem

VERSION_FILE_STR = "VersionInfo.xml"
MAC_SYSTEM_STR = "darwin"
WINDOWS_SYSTEM_STR = "win32"
# LLFR-00251: where MATLAB is usually installed on each system.
USUAL_FOLDER_DICT = {MAC_SYSTEM_STR: "/Applications",
                     WINDOWS_SYSTEM_STR: r"C:\Program Files\MATLAB"}
OTHER_FOLDER_STR = "/usr/local/MATLAB"


@dataclasses.dataclass(frozen=True)
class MatlabProgram:
    """An installed MATLAB (LLFR-00241).

    Inputs:
        chosen_path_str: the file that the user chose.
        program_path_str: the program that starts MATLAB.
        release_str: its version, such as "R2026b".
    """

    chosen_path_str: str
    program_path_str: str
    release_str: str


def usual_folder() -> str:
    """Return where MATLAB is usually installed (LLFR-00251).

    Inputs: none.
    Outputs: the folder, or "" when it doesn't exist.
    """
    folder_str = USUAL_FOLDER_DICT.get(sys.platform, OTHER_FOLDER_STR)
    return folder_str if os.path.isdir(folder_str) else ""


def find_program(chosen_path_str: str) -> MatlabProgram:
    """Check the file that the user chose as MATLAB (LLFR-00241).

    Inputs:
        chosen_path_str: the MATLAB app on macOS, matlab.exe on Windows or
            the file matlab on Linux. The file matlab inside the app is
            accepted too.
    Outputs: the MATLAB. Raises FileProblem when it isn't one
        (LLFR-00242).
    """
    path_str = os.path.normpath(chosen_path_str)
    if path_str.lower().endswith(".app"):
        path_str = os.path.join(path_str, "bin", "matlab")
    name_str = ("matlab.exe" if sys.platform == WINDOWS_SYSTEM_STR
                else "matlab")
    if (os.path.basename(path_str).lower() == name_str
            and os.path.isfile(path_str)):
        # A link to matlab leads to its folder. The file is in "bin" or,
        # on Windows, also in "bin/win64".
        root_str = os.path.dirname(os.path.realpath(path_str))
        for _ in range(2):
            root_str = os.path.dirname(root_str)
            release_str = read_release(root_str)
            if release_str:
                return MatlabProgram(chosen_path_str, path_str, release_str)
    raise FileProblem("It isn't the program of an installed MATLAB.")


def read_release(root_str: str) -> str:
    """Read the version of a MATLAB from its folder (LLFR-00243).

    Inputs:
        root_str: the folder in which MATLAB may be installed.
    Outputs: the version, such as "R2026b", or "" when it isn't MATLAB.
    """
    try:
        with open(os.path.join(root_str, VERSION_FILE_STR),
                  encoding="utf-8", errors="replace") as version_file:
            match = re.search(r"<release>\s*(R\w+)", version_file.read())
    except OSError:
        return ""
    return match.group(1) if match else ""
