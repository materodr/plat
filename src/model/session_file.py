"""Reading and writing of session files and filter batch files.

Both are JSON texts. They hold paths and ticks, and neither models nor
plots (HLFR-00004, HLFR-00065). This module is pure Python and has no
user interface code (COR-00009).
"""

import json

from model.files import FileProblem, write_file
from model.session import FilterChoice, Session

# Marks what a file holds, and tells its format apart from those of later
# versions.
SESSION_TYPE_STR = "plat session"
BATCH_TYPE_STR = "plat filter batch"
FORMAT_VERSION_I = 1

FOLDER_KEY_STR = "model_folder"
INDEX_KEY_STR = "index_file"
ENVELOPE_KEY_STR = "envelope_filter_file"
TICKS_KEY_STR = "ticked_configurations"


def write_session(path_str: str, session: Session) -> None:
    """Write a session file.

    Inputs:
        path_str: the path of the session file.
        session: the session to write.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00007: the contents of a session file.
    write_json(path_str, SESSION_TYPE_STR, {
        "choices": choice_to_dict(session.choice),
        "filter_batch": [choice_to_dict(choice)
                         for choice in session.filter_batch_tuple]})


def read_session(path_str: str) -> Session:
    """Read a session file.

    Inputs:
        path_str: the path of the session file.
    Outputs: the session that the file holds. Raises OSError when the
        file can't be read and FileProblem when it isn't a session file.
    """
    # LLFR-00008: the whole file is checked before the app uses it.
    content_dict = read_json(path_str, SESSION_TYPE_STR)
    return Session(choice_from_dict(content_dict.get("choices")),
                   batch_from_dict(content_dict))


def write_filter_batch(path_str: str, filter_batch_tuple: tuple) -> None:
    """Write a filter batch file.

    Inputs:
        path_str: the path of the file.
        filter_batch_tuple: the FilterChoice of each element.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00133: all the elements, in the order of the list.
    write_json(path_str, BATCH_TYPE_STR, {
        "filter_batch": [choice_to_dict(choice)
                         for choice in filter_batch_tuple]})


def read_filter_batch(path_str: str) -> tuple:
    """Read a filter batch file (LLFR-00134).

    Inputs:
        path_str: the path of the file.
    Outputs: the FilterChoice of each element. Raises OSError when the
        file can't be read and FileProblem when it isn't a filter batch.
    """
    return batch_from_dict(read_json(path_str, BATCH_TYPE_STR))


def write_json(path_str: str, type_str: str, content_dict: dict) -> None:
    """Write a file of plat as JSON (LLFR-00007, LLFR-00133).

    Inputs:
        path_str: the path of the file.
        type_str: what the file holds.
        content_dict: the content.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # JSON escapes what isn't ASCII, so any path can be written.
    text_str = json.dumps({"type": type_str, "version": FORMAT_VERSION_I,
                           **content_dict}, indent=2)
    write_file(path_str, (text_str + "\n").encode("ascii"))


def read_json(path_str: str, type_str: str) -> dict:
    """Read a file that write_json wrote (LLFR-00008, LLFR-00134).

    Inputs:
        path_str: the path of the file.
        type_str: what the file must hold.
    Outputs: its content. Raises OSError when the file can't be read and
        FileProblem when it holds something else.
    """
    with open(path_str, encoding="utf-8") as json_file:
        try:
            content_dict = json.load(json_file)
        except (ValueError, RecursionError) as error:
            raise FileProblem(f"It isn't a {type_str} file.") from error
    if (not isinstance(content_dict, dict)
            or content_dict.get("type") != type_str):
        raise FileProblem(f"It isn't a {type_str} file.")
    if content_dict.get("version") != FORMAT_VERSION_I:
        raise FileProblem("It was saved by another version of plat, "
                          "with a format that this one can't read.")
    return content_dict


def batch_from_dict(content_dict: dict) -> tuple:
    """Read the filter batch of a file (LLFR-00008, LLFR-00134).

    Inputs:
        content_dict: the content of the file.
    Outputs: the FilterChoice of each element. Raises FileProblem when
        the batch is missing or damaged.
    """
    batch_list = content_dict.get("filter_batch")
    if not isinstance(batch_list, list):
        raise FileProblem("Its filter batch is missing or damaged.")
    return tuple(choice_from_dict(element) for element in batch_list)


def choice_to_dict(choice: FilterChoice) -> dict:
    """Turn choices into what a file holds (LLFR-00007, LLFR-00129).

    Inputs:
        choice: the choices of the filtering panel or of a batch element.
    Outputs: a dict that JSON can write.
    """
    return {FOLDER_KEY_STR: choice.folder_path_str,
            INDEX_KEY_STR: choice.index_path_str,
            ENVELOPE_KEY_STR: choice.envelope_filter_path_str,
            TICKS_KEY_STR: list(choice.ticked_name_tuple)}


def choice_from_dict(content) -> FilterChoice:
    """Read choices from a value of a file (LLFR-00008, LLFR-00134).

    Inputs:
        content: the value that JSON gave, of any type.
    Outputs: the choices. Raises FileProblem when a part is missing or
        has the wrong type.
    """
    content_dict = content if isinstance(content, dict) else {}
    path_list = [content_dict.get(key_str) for key_str in (
        FOLDER_KEY_STR, INDEX_KEY_STR, ENVELOPE_KEY_STR)]
    tick_list = content_dict.get(TICKS_KEY_STR)
    if (not isinstance(tick_list, list)
            or not all(isinstance(value, str)
                       for value in path_list + tick_list)):
        raise FileProblem("Some of its choices are missing or damaged.")
    return FilterChoice(*path_list, tuple(tick_list))
