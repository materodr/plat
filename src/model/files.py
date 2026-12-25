"""What every file of plat needs: safe writing and reasons in words.

This module is pure Python and has no user interface code (COR-00009).
"""

import os
import shutil
import uuid


class FileProblem(Exception):
    """A file that can't be used; its text says why (LLFR-00135)."""


def write_file(path_str: str, content_bytes: bytes) -> None:
    """Write a file whole, or leave the old one as it was.

    The content goes first to a temporary file of the same folder. The
    file keeps its permissions, and a link keeps pointing to its file.

    Inputs:
        path_str: the path of the file.
        content_bytes: the new content.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00007, LLFR-00023, LLFR-00133: used by all the files of plat.
    real_path_str = os.path.realpath(path_str)
    temporary_path_str = os.path.join(os.path.dirname(real_path_str),
                                      f".plat_{uuid.uuid4().hex}")
    with open(temporary_path_str, "xb") as temporary_file:
        try:
            temporary_file.write(content_bytes)
            temporary_file.close()
            if os.path.exists(real_path_str):
                shutil.copymode(real_path_str, temporary_path_str)
            os.replace(temporary_path_str, real_path_str)
        except BaseException:
            temporary_file.close()
            os.unlink(temporary_path_str)
            raise


def reason_of(error: Exception) -> str:
    """Say in words why a file can't be used (LLFR-00135).

    Inputs:
        error: what reading or writing the file raised.
    Outputs: a sentence for the user.
    """
    if isinstance(error, OSError):
        return f"{error.strerror or 'It can not be read or written'}."
    return str(error)


def path_with_prefix(path_str: str, prefix_str: str) -> str:
    """Return the path of a MAT file with the prefix of its kind.

    Inputs:
        path_str: the path that the user chose.
        prefix_str: "Index_" (LLFR-00037) or "EnvFilter_" (LLFR-00093).
    Outputs: the path, whose name starts with the prefix and ends with
        ".mat".
    """
    folder_str, name_str = os.path.split(path_str)
    if not name_str.startswith(prefix_str):
        name_str = prefix_str + name_str
    if not name_str.lower().endswith(".mat"):
        name_str += ".mat"
    return os.path.join(folder_str, name_str)
