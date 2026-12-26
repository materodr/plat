"""Reading and writing of session files and of the files of the batches.

They are JSON texts. They hold paths, ticks and names, and neither models
nor plots (HLFR-00004, HLFR-00065, HLFR-00087). This module is pure
Python and has no user interface code (COR-00009).
"""

import json

from model.analysis import ANALYSIS_NAME_TUPLE, AnalysisElement
from model.files import FileProblem, write_file
from model.session import FilterChoice, Session

# Marks what a file holds, and tells its format apart from those of later
# versions.
SESSION_TYPE_STR = "plat session"
BATCH_TYPE_STR = "plat filter batch"
ANALYSIS_BATCH_TYPE_STR = "plat analysis batch"
FORMAT_VERSION_I = 1

FOLDER_KEY_STR = "model_folder"
INDEX_KEY_STR = "index_file"
ENVELOPE_KEY_STR = "envelope_filter_file"
TICKS_KEY_STR = "ticked_configurations"
MANAGER_KEY_STR = "analysis_model_manager"
ANALYSIS_BATCH_KEY_STR = "analysis_batch"
SISO_KEY_STR = "siso_model"
ANALYSIS_KEY_STR = "analysis"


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
                         for choice in session.filter_batch_tuple],
        # LLFR-00230: the choices of the analysis panel.
        MANAGER_KEY_STR: session.manager_path_str,
        ANALYSIS_BATCH_KEY_STR: elements_to_list(
            session.analysis_batch_tuple)})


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
                   batch_from_dict(content_dict),
                   manager_from_dict(content_dict),
                   # LLFR-00232: a file from before the analysis panel.
                   elements_from_list(content_dict.get(
                       ANALYSIS_BATCH_KEY_STR, [])))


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


def write_analysis_batch(path_str: str, analysis_batch_tuple: tuple) -> None:
    """Write an analysis batch file (LLFR-00223).

    Inputs:
        path_str: the path of the file.
        analysis_batch_tuple: the AnalysisElement of each element.
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_json(path_str, ANALYSIS_BATCH_TYPE_STR, {
        ANALYSIS_BATCH_KEY_STR: elements_to_list(analysis_batch_tuple)})


def read_analysis_batch(path_str: str) -> tuple:
    """Read an analysis batch file (LLFR-00224).

    Inputs:
        path_str: the path of the file.
    Outputs: the AnalysisElement of each element. Raises OSError when the
        file can't be read and FileProblem when it isn't an analysis batch
        (LLFR-00225).
    """
    return elements_from_list(read_json(
        path_str, ANALYSIS_BATCH_TYPE_STR).get(ANALYSIS_BATCH_KEY_STR))


def elements_to_list(analysis_batch_tuple: tuple) -> list:
    """Turn an analysis batch into what a file holds (LLFR-00223).

    Inputs:
        analysis_batch_tuple: the AnalysisElement of each element.
    Outputs: a list that JSON can write, in the same order.
    """
    return [{MANAGER_KEY_STR: element.manager_path_str,
             SISO_KEY_STR: element.siso_name_str,
             ANALYSIS_KEY_STR: element.analysis_name_str}
            for element in analysis_batch_tuple]


def elements_from_list(content) -> tuple:
    """Read an analysis batch from a value of a file (LLFR-00224).

    Inputs:
        content: the value that JSON gave, of any type.
    Outputs: the AnalysisElement of each element, each once (LLFR-00215).
        Raises FileProblem when a part is missing or damaged
        (LLFR-00225).
    """
    if not isinstance(content, list):
        raise FileProblem("Its analysis batch is missing or damaged.")
    element_list = []
    for value in content:
        value_dict = value if isinstance(value, dict) else {}
        text_list = [value_dict.get(key_str) for key_str in (
            MANAGER_KEY_STR, SISO_KEY_STR, ANALYSIS_KEY_STR)]
        if (not all(isinstance(text, str) and text for text in text_list)
                or text_list[-1] not in ANALYSIS_NAME_TUPLE):
            raise FileProblem("Some elements of its analysis batch are "
                              "missing or damaged.")
        element_list.append(AnalysisElement(*text_list))
    return tuple(dict.fromkeys(element_list))


def manager_from_dict(content_dict: dict) -> str:
    """Read the manager of a session file (LLFR-00231, LLFR-00232).

    Inputs:
        content_dict: the content of the file.
    Outputs: its path, or "" when the file has none. Raises FileProblem
        when it isn't a text.
    """
    path_str = content_dict.get(MANAGER_KEY_STR, "")
    if not isinstance(path_str, str):
        raise FileProblem("Its analysis model manager is damaged.")
    return path_str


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
