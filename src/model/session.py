"""The session: the choices of the user and the two batches.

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
        manager_path_str: the path of the analysis model manager, or "".
        analysis_batch_tuple: the AnalysisElement of each element of the
            analysis batch, in the order of its list.
    """

    # LLFR-00007: the current choices and the elements of the batch.
    choice: FilterChoice = FilterChoice()
    filter_batch_tuple: tuple = ()
    # LLFR-00230: the choices of the analysis panel.
    manager_path_str: str = ""
    analysis_batch_tuple: tuple = ()


# What a path of a choice leads to, as the user reads it (LLFR-00009).
FOLDER_KIND_STR = "folder"
INDEX_KIND_STR = "index"
ENVELOPE_KIND_STR = "envelope filter"
MANAGER_KIND_STR = "analysis model manager"


def missing_paths(session: Session) -> list:
    """List the files and folders of a session that don't exist.

    Inputs:
        session: the session to check.
    Outputs: a list of tuples (path, one of the kinds above), each once,
        in the order in which the session holds them.
    """
    # LLFR-00009, LLFR-00227: the paths of the choices and of the batches.
    path_list = []
    for choice in (session.choice, *session.filter_batch_tuple):
        path_list += [(choice.folder_path_str, FOLDER_KIND_STR),
                      (choice.index_path_str, INDEX_KIND_STR),
                      (choice.envelope_filter_path_str, ENVELOPE_KIND_STR)]
    path_list += [(path_str, MANAGER_KIND_STR)
                  for path_str in manager_paths(session)]
    missing_list = []
    for path_str, kind_str in path_list:
        exists = (os.path.isdir if kind_str == FOLDER_KIND_STR
                  else os.path.isfile)
        if (path_str and not exists(path_str)
                and (path_str, kind_str) not in missing_list):
            missing_list.append((path_str, kind_str))
    return missing_list


def manager_paths(session: Session) -> list:
    """List the analysis model managers of a session (LLFR-00219).

    Inputs:
        session: the session.
    Outputs: the path of the chosen manager and those of the elements of
        the analysis batch, each once.
    """
    path_list = [session.manager_path_str]
    path_list += [element.manager_path_str
                  for element in session.analysis_batch_tuple]
    return [path_str for path_str in dict.fromkeys(path_list) if path_str]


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
                (choice.folder_path_str, FOLDER_KIND_STR),
                choice.folder_path_str),
            index_path_str=new_path_dict.get(
                (choice.index_path_str, INDEX_KIND_STR),
                choice.index_path_str),
            envelope_filter_path_str=new_path_dict.get(
                (choice.envelope_filter_path_str, ENVELOPE_KIND_STR),
                choice.envelope_filter_path_str))

    def moved_manager(path_str: str) -> str:
        """Replace the path of a manager (LLFR-00227).

        Inputs:
            path_str: the path that the file holds.
        Outputs: its new path, or the same one.
        """
        return new_path_dict.get((path_str, MANAGER_KIND_STR), path_str)

    # LLFR-00009: the same new path is used wherever the old one was.
    return Session(
        moved(session.choice),
        tuple(moved(choice) for choice in session.filter_batch_tuple),
        moved_manager(session.manager_path_str),
        # LLFR-00215: two old paths may lead to the same file now.
        tuple(dict.fromkeys(
            dataclasses.replace(element, manager_path_str=moved_manager(
                element.manager_path_str))
            for element in session.analysis_batch_tuple)))
