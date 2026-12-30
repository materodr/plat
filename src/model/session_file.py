"""Reading and writing of session files and of the files of the sets.

They are JSON texts. They hold paths, ticks and names, and neither models
nor plots (HLFR-00004, HLFR-00065, HLFR-00087). This module is pure
Python and has no user interface code (COR-00009).
"""

import dataclasses
import json

from model.analysis import (
    ANALYSIS_NAME_TUPLE, REMOVED_ANALYSIS_STR, AnalysisElement,
    original_name, unique_elements)
from model.execution import Case
from model.files import FileProblem, write_file
from model.session import (
    FORMAT_TUPLE, DocumentationChoice,
    ExecutionOptions, FilterChoice, Session, with_cases)

# Marks what a file holds, and tells its format apart from those of later
# versions.
SESSION_TYPE_STR = "plat session"
# LLFR-00518: the session that the app saves when it closes.
LAST_SESSION_TYPE_STR = "plat last session"
# The sets were called batches before version 0.031. The files keep those
# names, so that they open in every version.
SET_TYPE_STR = "plat filter batch"
ANALYSIS_SET_TYPE_STR = "plat analysis batch"
FORMAT_VERSION_I = 1

FOLDER_KEY_STR = "model_folder"
INDEX_KEY_STR = "index_file"
ENVELOPE_KEY_STR = "envelope_filter_file"
TICKS_KEY_STR = "ticked_configurations"
MANAGER_KEY_STR = "analysis_model_manager"
CUSTOM_KEY_STR = "custom_analysis_file"
ANALYSIS_SET_KEY_STR = "analysis_batch"
SISO_KEY_STR = "siso_model"
ANALYSIS_KEY_STR = "analysis"
OUTPUT_KEY_STR = "output_folder"
OPTIONS_KEY_STR = "options"
COMBINATIONS_KEY_STR = "combinations"
DISABLED_KEY_STR = "disabled"
ANALYSES_KEY_STR = "analyses"
REUSE_KEY_STR = "reuse_matrices"
DOCUMENTATION_KEY_STR = "documentation"
# LLFR-00443: the key of each field of DocumentationChoice.
DOCUMENTATION_KEY_DICT = {
    "results_folder_path_str": "results_folder",
    "format_tuple": "format",
    "creates_tables_b": "create_summary_tables",
    "sub_filter_path_str": "sub_filter_file",
    "definition_path_str": "summary_table_definition_file",
    "criteria_path_str": "custom_analysis_and_criteria_file"}
# LLFR-00272: the key of each field of ExecutionOptions.
# LLFR-00391: the keys of the options of earlier versions are ignored.
OPTION_KEY_DICT = {"saves_plots_b": "save_plots_as_png",
                   "saves_data_b": "save_analysis_data"}


def write_session(path_str: str, session: Session) -> None:
    """Write a session file (LLFR-00007).

    Inputs:
        path_str: the path of the session file.
        session: the session to write.
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_json(path_str, SESSION_TYPE_STR, session_to_dict(session))


def session_to_dict(session: Session) -> dict:
    """Turn a session into what a file holds (LLFR-00007).

    Inputs:
        session: the session.
    Outputs: a dict that JSON can write.
    """
    return {
        "choices": choice_to_dict(session.choice),
        "filter_batch": [choice_to_dict(choice)
                         for choice in session.filter_set_tuple],
        # LLFR-00230: the choices of the analysis panel.
        MANAGER_KEY_STR: session.manager_path_str,
        CUSTOM_KEY_STR: session.custom_path_str,
        ANALYSIS_SET_KEY_STR: elements_to_list(
            session.analysis_set_tuple),
        # LLFR-00272: the choices of the execute panel.
        OUTPUT_KEY_STR: session.output_folder_path_str,
        OPTIONS_KEY_STR: {
            key_str: getattr(session.options, field_str)
            for field_str, key_str in OPTION_KEY_DICT.items()},
        COMBINATIONS_KEY_STR: [
            {**choice_to_dict(case.choice),
             ANALYSES_KEY_STR: elements_to_list(case.analysis_tuple),
             # LLFR-00400: the execution skips it.
             DISABLED_KEY_STR: case in session.disabled_case_tuple}
            for case in session.case_tuple],
        # LLFR-00345: whether SISO matrices are reused.
        REUSE_KEY_STR: session.reuses_matrices_b,
        # LLFR-00443: the choices of the documentation panel.
        DOCUMENTATION_KEY_STR: {
            key_str: getattr(session.documentation, field_str)
            for field_str, key_str in DOCUMENTATION_KEY_DICT.items()}}


def write_last_session(path_str: str, session: Session,
                       reference_session: Session,
                       session_path_str: str) -> None:
    """Write the session with which the app closes (LLFR-00518).

    Inputs:
        path_str: the path of the file of the automatic save.
        session: the current session.
        reference_session: the session as it was last saved or opened.
        session_path_str: the path of its session file, or "".
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_json(path_str, LAST_SESSION_TYPE_STR, {
        "session": session_to_dict(session),
        "saved_session": session_to_dict(reference_session),
        "session_file": session_path_str})


def read_last_session(path_str: str) -> tuple:
    """Read what write_last_session wrote (LLFR-00522).

    Inputs:
        path_str: the path of the file of the automatic save.
    Outputs: a tuple (session, session as it was last saved or opened,
        path of its session file). Raises OSError when the file can't be
        read and FileProblem when it is damaged (LLFR-00525).
    """
    content_dict = read_json(path_str, LAST_SESSION_TYPE_STR)
    session_list = []
    for key_str in ("session", "saved_session"):
        if not isinstance(content_dict.get(key_str), dict):
            raise FileProblem("It is damaged.")
        session_list.append(session_from_dict(content_dict[key_str]))
    return (*session_list, path_from_dict(content_dict, "session_file"))


def read_session(path_str: str) -> Session:
    """Read a session file (LLFR-00008).

    Inputs:
        path_str: the path of the session file.
    Outputs: the session that the file holds. Raises OSError when the
        file can't be read and FileProblem when it isn't a session file.
    """
    return session_from_dict(read_json(path_str, SESSION_TYPE_STR))


def session_from_dict(content_dict: dict) -> Session:
    """Read a session from the content of a file (LLFR-00008).

    Inputs:
        content_dict: the content.
    Outputs: the session. Raises FileProblem when a part is damaged.
    """
    # The whole content is checked before the app uses it.
    session = Session(
        choice_from_dict(content_dict.get("choices")),
        filter_set_from_dict(content_dict),
        path_from_dict(content_dict, MANAGER_KEY_STR),
        # LLFR-00232: a file from before the analysis panel.
        elements_from_list(content_dict.get(
            ANALYSIS_SET_KEY_STR, [])),
        path_from_dict(content_dict, OUTPUT_KEY_STR),
        options_from_dict(content_dict),
        reuses_matrices_b=reuse_from_dict(content_dict),
        documentation=documentation_from_dict(content_dict),
        custom_path_str=path_from_dict(content_dict, CUSTOM_KEY_STR))
    return with_cases(session, cases_from_dict(content_dict))


def write_filter_set(path_str: str, filter_set_tuple: tuple) -> None:
    """Write a filter set file.

    Inputs:
        path_str: the path of the file.
        filter_set_tuple: the FilterChoice of each element.
    Outputs: none. Raises OSError when the file can't be written.
    """
    # LLFR-00133: all the elements, in the order of the list.
    write_json(path_str, SET_TYPE_STR, {
        "filter_batch": [choice_to_dict(choice)
                         for choice in filter_set_tuple]})


def read_filter_set(path_str: str) -> tuple:
    """Read a filter set file (LLFR-00134).

    Inputs:
        path_str: the path of the file.
    Outputs: the FilterChoice of each element. Raises OSError when the
        file can't be read and FileProblem when it isn't a filter set.
    """
    return filter_set_from_dict(read_json(path_str, SET_TYPE_STR))


def write_analysis_set(path_str: str, analysis_set_tuple: tuple) -> None:
    """Write an analysis set file (LLFR-00223).

    Inputs:
        path_str: the path of the file.
        analysis_set_tuple: the AnalysisElement of each element.
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_json(path_str, ANALYSIS_SET_TYPE_STR, {
        ANALYSIS_SET_KEY_STR: elements_to_list(analysis_set_tuple)})


def read_analysis_set(path_str: str) -> tuple:
    """Read an analysis set file (LLFR-00224).

    Inputs:
        path_str: the path of the file.
    Outputs: the AnalysisElement of each element. Raises OSError when the
        file can't be read and FileProblem when it isn't an analysis set
        (LLFR-00225).
    """
    return elements_from_list(read_json(
        path_str, ANALYSIS_SET_TYPE_STR).get(ANALYSIS_SET_KEY_STR))


def elements_to_list(analysis_set_tuple: tuple) -> list:
    """Turn an analysis set into what a file holds (LLFR-00223).

    Inputs:
        analysis_set_tuple: the AnalysisElement of each element.
    Outputs: a list that JSON can write, in the same order.
    """
    return [{MANAGER_KEY_STR: element.manager_path_str,
             SISO_KEY_STR: element.siso_name_str,
             ANALYSIS_KEY_STR: element.analysis_name_str,
             # LLFR-00544: only a custom analysis has a file.
             **({CUSTOM_KEY_STR: element.custom_path_str}
                if element.custom_path_str else {})}
            for element in analysis_set_tuple]


def elements_from_list(content) -> tuple:
    """Read an analysis set from a value of a file (LLFR-00224).

    Inputs:
        content: the value that JSON gave, of any type.
    Outputs: the AnalysisElement of each element, each once (LLFR-00215).
        Raises FileProblem when a part is missing or damaged
        (LLFR-00225).
    """
    if not isinstance(content, list):
        raise FileProblem("Its analysis set is missing or damaged.")
    element_list = []
    for value in content:
        value_dict = value if isinstance(value, dict) else {}
        text_list = [value_dict.get(key_str) for key_str in (
            MANAGER_KEY_STR, SISO_KEY_STR, ANALYSIS_KEY_STR)]
        if text_list[-1] == REMOVED_ANALYSIS_STR:
            # LLFR-00382: the rest of the file is still good.
            continue
        custom_path = value_dict.get(CUSTOM_KEY_STR, "")
        if (not all(isinstance(text, str) and text for text in text_list)
                or not isinstance(custom_path, str)
                or not original_name(text_list[-1])
                or bool(custom_path) == (
                    text_list[-1] in ANALYSIS_NAME_TUPLE)):
            raise FileProblem("Some elements of its analysis set are "
                              "missing or damaged.")
        element_list.append(AnalysisElement(*text_list, custom_path))
    return unique_elements(element_list)


def has_removed_analysis(path_str: str) -> bool:
    """Tell whether a file has an analysis that is gone (LLFR-00383).

    Inputs:
        path_str: the path of a session or analysis set file that was
            read without problems.
    Outputs: True when it has a handling qualities analysis.
    """
    with open(path_str, encoding="utf-8") as json_file:
        content_dict = json.load(json_file)
    return any(
        value_dict[ANALYSIS_KEY_STR] == REMOVED_ANALYSIS_STR
        for holder_dict in [
            {ANALYSES_KEY_STR: content_dict.get(ANALYSIS_SET_KEY_STR, [])},
            *content_dict.get(COMBINATIONS_KEY_STR, [])]
        for value_dict in holder_dict[ANALYSES_KEY_STR])


def path_from_dict(content_dict: dict, key_str: str) -> str:
    """Read the manager or the output folder of a session file.

    Inputs:
        content_dict: the content of the file.
        key_str: the key of the path.
    Outputs: the path (LLFR-00231, LLFR-00273), or "" when the file has
        none (LLFR-00232, LLFR-00276). Raises FileProblem when it isn't a
        text.
    """
    path_str = content_dict.get(key_str, "")
    if not isinstance(path_str, str):
        raise FileProblem(f"Its {key_str.replace('_', ' ')} is damaged.")
    return path_str


def options_from_dict(content_dict: dict) -> ExecutionOptions:
    """Read the options of a session file (LLFR-00273).

    Inputs:
        content_dict: the content of the file.
    Outputs: the options, as in a new session when the file has none
        (LLFR-00276).
        Raises FileProblem when they are damaged.
    """
    options_dict = content_dict.get(OPTIONS_KEY_STR, {})
    if not isinstance(options_dict, dict):
        raise FileProblem("Its options are damaged.")
    empty = ExecutionOptions()
    options = ExecutionOptions(**{
        field_str: options_dict.get(key_str, getattr(empty, field_str))
        for field_str, key_str in OPTION_KEY_DICT.items()})
    if not all(isinstance(value, bool)
               for value in dataclasses.astuple(options)):
        raise FileProblem("Its options are damaged.")
    return options


def documentation_from_dict(content_dict: dict) -> DocumentationChoice:
    """Read the choices of the documentation panel (LLFR-00444).

    Inputs:
        content_dict: the content of the file.
    Outputs: the choices, those of the start when the file has none
        (LLFR-00447). Raises FileProblem when they are damaged.
    """
    value_dict = content_dict.get(DOCUMENTATION_KEY_STR, {})
    empty = DocumentationChoice()
    if not isinstance(value_dict, dict):
        raise FileProblem("Its choices of the documentation are damaged.")
    choice = DocumentationChoice(**{
        field_str: value_dict.get(key_str, getattr(empty, field_str))
        for field_str, key_str in DOCUMENTATION_KEY_DICT.items()})
    # LLFR-00816: an earlier version saved only one format, as a text.
    format_list = ([choice.format_tuple]
                   if isinstance(choice.format_tuple, str)
                   else choice.format_tuple)
    if not isinstance(format_list, (list, tuple)) or any(
            format_str not in FORMAT_TUPLE for format_str in format_list):
        raise FileProblem("Its choices of the documentation are damaged.")
    choice = dataclasses.replace(choice, format_tuple=tuple(
        format_str for format_str in FORMAT_TUPLE
        if format_str in format_list))
    if (not all(
            isinstance(value, type(empty_value)) for value, empty_value
            in zip(dataclasses.astuple(choice),
                   dataclasses.astuple(empty)))):
        raise FileProblem("Its choices of the documentation are damaged.")
    return choice


def reuse_from_dict(content_dict: dict) -> bool:
    """Read whether SISO matrices are reused (LLFR-00345).

    Inputs:
        content_dict: the content of the file.
    Outputs: False when the file doesn't hold it (LLFR-00346). Raises
        FileProblem when it is damaged.
    """
    reuses_matrices_b = content_dict.get(REUSE_KEY_STR, False)
    if not isinstance(reuses_matrices_b, bool):
        raise FileProblem("Its choice of the reuse is damaged.")
    return reuses_matrices_b


def cases_from_dict(content_dict: dict) -> list:
    """Read the cases of a session file (LLFR-00273).

    Inputs:
        content_dict: the content of the file.
    Outputs: tuples (Case, True when it is disabled), as with_cases needs
        them; none when the file has no such list (LLFR-00276). Raises
        FileProblem when they are damaged.
    """
    value_list = content_dict.get(COMBINATIONS_KEY_STR, [])
    if not isinstance(value_list, list):
        raise FileProblem("Its cases are damaged.")
    case_list = []
    for value in value_list:
        choice = choice_from_dict(value)
        analysis_tuple = elements_from_list(value.get(ANALYSES_KEY_STR))
        if value[ANALYSES_KEY_STR] and not analysis_tuple:
            # LLFR-00382: it had nothing but the removed analysis.
            continue
        # LLFR-00263, LLFR-00264: one configuration for a filter, or none.
        tick_count_i = 1 if choice.envelope_filter_path_str else 0
        is_disabled_b = value.get(DISABLED_KEY_STR, False)
        if (not analysis_tuple or not isinstance(is_disabled_b, bool)
                or len(choice.ticked_name_tuple) != tick_count_i):
            raise FileProblem("Its cases are damaged.")
        case_list.append((Case(choice, analysis_tuple), is_disabled_b))
    return case_list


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
    # The user knows the batches of the older versions as sets.
    kind_str = type_str.replace("batch", "set")
    with open(path_str, encoding="utf-8") as json_file:
        try:
            content_dict = json.load(json_file)
        except (ValueError, RecursionError) as error:
            raise FileProblem(f"It isn't a {kind_str} file.") from error
    if (not isinstance(content_dict, dict)
            or content_dict.get("type") != type_str):
        raise FileProblem(f"It isn't a {kind_str} file.")
    if content_dict.get("version") != FORMAT_VERSION_I:
        raise FileProblem("It was saved by another version of plat, "
                          "with a format that this one can't read.")
    return content_dict


def filter_set_from_dict(content_dict: dict) -> tuple:
    """Read the filter set of a file (LLFR-00008, LLFR-00134).

    Inputs:
        content_dict: the content of the file.
    Outputs: the FilterChoice of each element. Raises FileProblem when
        the set is missing or damaged.
    """
    set_list = content_dict.get("filter_batch")
    if not isinstance(set_list, list):
        raise FileProblem("Its filter set is missing or damaged.")
    return tuple(choice_from_dict(element) for element in set_list)


def choice_to_dict(choice: FilterChoice) -> dict:
    """Turn choices into what a file holds (LLFR-00007, LLFR-00129).

    Inputs:
        choice: the choices of the filtering panel or of a set element.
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
