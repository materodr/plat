"""The sessions that were last opened or saved (HLFR-00244).

They are paths, the most recent first. This module has no user interface
code (COR-00009).
"""

import os

# LLFR-00761: more than are shown, as some files can be missing.
MAXIMUM_KEPT_I = 20
MAXIMUM_SHOWN_I = 10


def valid_paths(value) -> list:
    """Read the paths that the settings hold (LLFR-00763).

    Inputs:
        value: what they hold, which can be anything.
    Outputs: the paths, each one once.
    """
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(
        path_str for path_str in value
        if isinstance(path_str, str) and path_str))[:MAXIMUM_KEPT_I]


def with_session(path_list: list, path_str: str) -> list:
    """Put a session first in the list (LLFR-00761).

    Inputs:
        path_list: the paths, the most recent first.
        path_str: the path of the session.
    Outputs: the new list, with each path once.
    """
    return list(dict.fromkeys(
        [os.path.abspath(path_str), *path_list]))[:MAXIMUM_KEPT_I]


def shown_sessions(path_list: list) -> list:
    """Choose the sessions that the list shows (LLFR-00762).

    Inputs:
        path_list: the paths, the most recent first.
    Outputs: at most ten of them, whose files exist (HLFR-00247).
    """
    return [path_str for path_str in path_list
            if os.path.isfile(path_str)][:MAXIMUM_SHOWN_I]
