"""The version number of the app (COR-00022).

This module is pure Python and has no user interface code (COR-00009).
"""

import os

VERSION_PATH_STR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "version_counter")


def read_version() -> str:
    """Read the version of plat (LLFR-00460).

    Inputs: none.
    Outputs: a text such as "0.031". Raises OSError when the file is
        missing.
    """
    with open(VERSION_PATH_STR, encoding="utf-8") as version_file:
        return version_file.read().strip()
