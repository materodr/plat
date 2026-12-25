"""The session: the choices of the user and the filter batch.

A session is immutable: a change makes a new one, so the app can tell
whether it has unsaved changes by comparing two sessions (LLFR-00011).
This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import os


@dataclasses.dataclass(frozen=True)
class FilterChoice:
    """The choices of the filtering panel.

    They are also what one element of the filter batch holds.

    Inputs:
        folder_path_str: path of the model folder, or "" when none is
            chosen.
        index_path_str: path of the index file, or "".
        envelope_filter_path_str: path of the envelope filter file, or "".
        ticked_name_tuple: the names of the ticked configurations.
    """

    # LLFR-00007: the three paths and the ticks of the configurations.
    folder_path_str: str = ""
    index_path_str: str = ""
    envelope_filter_path_str: str = ""
    ticked_name_tuple: tuple = ()


@dataclasses.dataclass(frozen=True)
class Session:
    """Everything that a session file holds.

    A session made without inputs is the empty initial state of the app
    (LLFR-00006).

    Inputs:
        choice: the current choices of the filtering panel.
        filter_batch_tuple: the FilterChoice of each element of the
            filter batch, in the order of its list.
    """

    # LLFR-00007: the current choices and the elements of the batch.
    choice: FilterChoice = FilterChoice()
    filter_batch_tuple: tuple = ()


def missing_paths(session: Session) -> list:
    """List the files and folders of a session that don't exist.

    Inputs:
        session: the session to check.
    Outputs: a list of tuples (path, True when it is a folder), each
        path once, in the order in which the session holds them.
    """
    # LLFR-00009: the paths of the choices and of the filter batch.
    missing_list = []
    for choice in (session.choice, *session.filter_batch_tuple):
        for path_str, is_folder_b in (
                (choice.folder_path_str, True),
                (choice.index_path_str, False),
                (choice.envelope_filter_path_str, False)):
            exists = os.path.isdir if is_folder_b else os.path.isfile
            entry_tuple = (path_str, is_folder_b)
            if (path_str and not exists(path_str)
                    and entry_tuple not in missing_list):
                missing_list.append(entry_tuple)
    return missing_list


def with_new_paths(session: Session, new_path_dict: dict) -> Session:
    """Replace the paths of a session that moved.

    Inputs:
        session: the session to change.
        new_path_dict: the new path of each tuple of missing_paths.
    Outputs: a new session, in which every other path is the same.
    """
    def moved(choice: FilterChoice) -> FilterChoice:
        """Replace the paths of one choice (LLFR-00009).

        Inputs:
            choice: the choice to change.
        Outputs: the choice with its new paths.
        """
        return dataclasses.replace(
            choice,
            folder_path_str=new_path_dict.get(
                (choice.folder_path_str, True), choice.folder_path_str),
            index_path_str=new_path_dict.get(
                (choice.index_path_str, False), choice.index_path_str),
            envelope_filter_path_str=new_path_dict.get(
                (choice.envelope_filter_path_str, False),
                choice.envelope_filter_path_str))

    # LLFR-00009: the same new path is used wherever the old one was.
    return Session(moved(session.choice),
                   tuple(moved(choice)
                         for choice in session.filter_batch_tuple))
