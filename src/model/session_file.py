"""Reading and writing of session files.

A session file is a JSON text. It holds paths and ticks, and neither
models nor plots (HLFR-00004). This module is pure Python and has no
user interface code (COR-00009).
"""

import json
import os
import shutil
import uuid

from model.session import FilterChoice, Session

# Marks the file as a session of plat, and tells its format apart from
# those of later versions.
FILE_TYPE_STR = "plat session"
FORMAT_VERSION_I = 1

FOLDER_KEY_STR = "model_folder"
INDEX_KEY_STR = "index_file"
ENVELOPE_KEY_STR = "envelope_filter_file"
TICKS_KEY_STR = "ticked_configurations"


class SessionFileError(Exception):
    """A session file that can't be used; its text says why."""


def write_session(path_str: str, session: Session) -> None:
    """Write a session file.

    The text goes first to a temporary file of the same folder, so that a
    failure in the middle leaves an existing session file as it was. The
    file keeps its permissions, and a link keeps pointing to its file.

    Inputs:
        path_str: the path of the session file.
        session: the session to write.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00007: the contents of a session file.
    content_dict = {
        "type": FILE_TYPE_STR,
        "version": FORMAT_VERSION_I,
        "choices": choice_to_dict(session.choice),
        "filter_batch": [choice_to_dict(choice)
                         for choice in session.filter_batch_tuple],
    }
    # JSON escapes what isn't ASCII, so any path can be written.
    text_str = json.dumps(content_dict, indent=2)
    real_path_str = os.path.realpath(path_str)
    temporary_path_str = os.path.join(
        os.path.dirname(real_path_str), f".plat_session_{uuid.uuid4().hex}")
    with open(temporary_path_str, "x", encoding="utf-8") as session_file:
        try:
            session_file.write(text_str + "\n")
            session_file.close()
            if os.path.exists(real_path_str):
                shutil.copymode(real_path_str, temporary_path_str)
            os.replace(temporary_path_str, real_path_str)
        except BaseException:
            session_file.close()
            os.unlink(temporary_path_str)
            raise


def read_session(path_str: str) -> Session:
    """Read a session file.

    Inputs:
        path_str: the path of the session file.
    Outputs: the session that the file holds. Raises OSError when the
        file can't be read and SessionFileError when it isn't a session
        file.
    """
    # LLFR-00008: the whole file is checked before the app uses it.
    with open(path_str, encoding="utf-8") as session_file:
        try:
            content_dict = json.load(session_file)
        except (ValueError, RecursionError) as error:
            raise SessionFileError("It isn't a plat session file.") from error
    if (not isinstance(content_dict, dict)
            or content_dict.get("type") != FILE_TYPE_STR):
        raise SessionFileError("It isn't a plat session file.")
    if content_dict.get("version") != FORMAT_VERSION_I:
        raise SessionFileError("It was saved by another version of plat, "
                               "with a format that this one can't read.")
    batch_list = content_dict.get("filter_batch")
    if not isinstance(batch_list, list):
        raise SessionFileError("Its filter batch is missing or damaged.")
    return Session(choice_from_dict(content_dict.get("choices")),
                   tuple(choice_from_dict(element) for element in batch_list))


def choice_to_dict(choice: FilterChoice) -> dict:
    """Turn choices into what the session file holds (LLFR-00007).

    Inputs:
        choice: the choices of the filtering panel or of a batch element.
    Outputs: a dict that JSON can write.
    """
    return {FOLDER_KEY_STR: choice.folder_path_str,
            INDEX_KEY_STR: choice.index_path_str,
            ENVELOPE_KEY_STR: choice.envelope_filter_path_str,
            TICKS_KEY_STR: list(choice.ticked_name_tuple)}


def choice_from_dict(content) -> FilterChoice:
    """Read choices from a value of a session file (LLFR-00008).

    Inputs:
        content: the value that JSON gave, of any type.
    Outputs: the choices. Raises SessionFileError when a part is missing
        or has the wrong type.
    """
    content_dict = content if isinstance(content, dict) else {}
    path_list = [content_dict.get(key_str) for key_str in (
        FOLDER_KEY_STR, INDEX_KEY_STR, ENVELOPE_KEY_STR)]
    tick_list = content_dict.get(TICKS_KEY_STR)
    if (not isinstance(tick_list, list)
            or not all(isinstance(value, str)
                       for value in path_list + tick_list)):
        raise SessionFileError("Some of its choices are missing or damaged.")
    return FilterChoice(*path_list, tuple(tick_list))
