"""Controller of the session: New, Save, Open and the closing of the app.

It holds the current session and asks the view for everything that the
user decides. It never imports Qt (COR-00010): the view is any object
with the functions that SessionController lists.
"""

import os

from model.session import Session, missing_paths, with_new_paths
from model.session_file import (
    SessionFileError, read_session, write_session)

# The answers to the question about unsaved changes (LLFR-00011).
SAVE_ANSWER_STR = "save"
DISCARD_ANSWER_STR = "discard"
CANCEL_ANSWER_STR = "cancel"


class SessionController:
    """Keep the current session and run the session buttons.

    Inputs:
        view: an object with these functions:
            ask_unsaved_changes() -> one of the three answers above;
            ask_session_to_save(path_str) -> the path chosen, or "";
            ask_session_to_open() -> the path chosen, or "";
            ask_moved_path(path_str, is_folder_b) -> the new path, or "";
            show_file_problem(path_str, reason_str) -> none.

    Attributes:
        session: the current session; the panels change it with
            change_session.
        reference_session: the session that was last saved or opened, or
            the empty one.
        session_path_str: the path of the file of that session, or "".
    """

    def __init__(self, view) -> None:
        """Start with the empty initial state (LLFR-00006).

        Inputs:
            view: see the class.
        Outputs: none.
        """
        self.view = view
        self.session = Session()
        self.reference_session = Session()
        self.session_path_str = ""

    def change_session(self, session: Session) -> None:
        """Take the session that results from a choice of the user.

        Inputs:
            session: the new session.
        Outputs: none. The change is unsaved until the user saves it
            (LLFR-00011).
        """
        self.session = session

    def has_unsaved_changes(self) -> bool:
        """Tell whether the session has changes that aren't saved.

        Inputs: none.
        Outputs: True when the session differs from the last saved or
            opened one, or from the empty one (LLFR-00011).
        """
        return self.session != self.reference_session

    def new_session(self) -> None:
        """Clear every choice and the filter batch (LLFR-00006).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels.
        """
        if self.may_leave_session():
            self.use_session(Session(), Session(), "")

    def save_session(self) -> bool:
        """Save the session in the file that the user chooses.

        Inputs: none.
        Outputs: True when the session was saved, False when the user
            cancelled or the file couldn't be written.
        """
        path_str = self.view.ask_session_to_save(self.session_path_str)
        if not path_str:
            return False
        try:
            # LLFR-00007: the current choices and the filter batch.
            write_session(path_str, self.session)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.use_session(self.session, self.session, path_str)
        return True

    def open_session(self) -> None:
        """Replace the session with that of a file (LLFR-00008).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels a question,
            when the file can't be read or when a missing file isn't
            found (LLFR-00010).
        """
        if not self.may_leave_session():
            return
        path_str = self.view.ask_session_to_open()
        if not path_str:
            return
        try:
            saved_session = read_session(path_str)
        except (OSError, UnicodeDecodeError, SessionFileError) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        # LLFR-00009: the user says where each missing path is now.
        new_path_dict = {}
        for missing_tuple in missing_paths(saved_session):
            new_path_str = self.view.ask_moved_path(*missing_tuple)
            if not new_path_str:
                return
            new_path_dict[missing_tuple] = new_path_str
        # LLFR-00011: new paths make the session differ from its file.
        self.use_session(with_new_paths(saved_session, new_path_dict),
                         saved_session, path_str)

    def may_leave_session(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00011).

        The app calls it before a new session, before it opens a session
        and before it closes.

        Inputs: none.
        Outputs: True when the current session can be left: it has no
            unsaved change, or the user saved or discarded them.
        """
        if not self.has_unsaved_changes():
            return True
        answer_str = self.view.ask_unsaved_changes()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_session()
        return answer_str == DISCARD_ANSWER_STR

    def use_session(self, session: Session, reference_session: Session,
                    path_str: str) -> None:
        """Set the current session and what it is compared with.

        Inputs:
            session: the new current session (LLFR-00008).
            reference_session: what the file holds, or the empty session
                (LLFR-00011).
            path_str: the path of the file, or "".
        Outputs: none.
        """
        self.session = session
        self.reference_session = reference_session
        self.session_path_str = path_str


def reason_of(error: Exception) -> str:
    """Say in words why a session file can't be used (LLFR-00008).

    Inputs:
        error: what reading or writing the file raised.
    Outputs: a sentence for the user.
    """
    if isinstance(error, UnicodeDecodeError):
        return "It isn't a plat session file."
    if isinstance(error, OSError):
        return f"{error.strerror or os.strerror(error.errno or 0)}."
    return str(error)
