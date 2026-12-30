"""Controller of the session: New, Save, Open and the closing of the app.

It holds the current session and asks the view for everything that the
user decides. It never imports Qt (COR-00010): the view is any object
with the functions that SessionController lists.
"""

import dataclasses
import os

from model.files import FileProblem, reason_of
from model.filtering import FilterData, load_choice
from model.session import (
    Session, files_in_use, missing_paths, with_new_paths, with_one_manager)
from model.session_file import (
    has_removed_analysis, read_last_session, read_session,
    write_last_session, write_session)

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
            ask_moved_path(path_str, kind_str) -> the new path, or "";
            ask_last_session(path_str) -> True to reopen the last session;
            ask_file_in_use(kind_str, file_list) -> the path chosen, or "";
            remember_session(path_str) -> none;
            show_file_problem(path_str, reason_str) and
            show_problem(title_str, text_str) -> none.
        last_path_str: the path of the file of the automatic save, or ""
            for none.

    Attributes:
        session: the current session; the panels change it with
            change_session.
        filter_data: what the files of its choices hold.
        saved_set_tuple: the filter set as it was last saved or
            opened, in a session file or in a filter set file.
        saved_analysis_tuple: the same for the analysis set.
        saved_batch_tuple: the same for the execution batch, as a tuple
            (cases, disabled cases).
        session_listener_list: functions without inputs, called after
            each change of the session.
        replaced_count_i: how many times New or Open replaced the whole
            session.
        reference_session: the session that was last saved or opened, or
            the empty one.
        session_path_str: the path of the file of that session, or "".
        is_asking_b: True while the user is asked about the last session.
        keeps_last_b: True when the last session couldn't be restored
            (LLFR-00532).
    """

    def __init__(self, view, last_path_str: str = "") -> None:
        """Start with the empty initial state (LLFR-00006).

        Inputs:
            view, last_path_str: see the class.
        Outputs: none.
        """
        self.view = view
        self.last_path_str = last_path_str
        self.is_asking_b = False
        self.keeps_last_b = False
        self.session = Session()
        self.reference_session = Session()
        self.session_path_str = ""
        self.filter_data = FilterData()
        self.saved_set_tuple = ()
        self.saved_analysis_tuple = ()
        self.saved_batch_tuple = ((), ())
        self.session_listener_list = []
        self.replaced_count_i = 0

    def open_file_in_use(self, kind_str: str, open_window,
                         open_path) -> None:
        """Open a window with the file that the panels use (HLFR-00242).

        Inputs:
            kind_str: see files_in_use.
            open_window: a function without inputs that opens it empty.
            open_path: a function that opens it with the file of a path.
        Outputs: none. A cancelled question opens nothing (LLFR-00757).
        """
        file_list = files_in_use(self.session, kind_str)
        if not file_list:
            open_window()
            return
        path_str = file_list[0][1]
        if len(file_list) > 1:
            # HLFR-00243: only the user knows which one.
            path_str = self.view.ask_file_in_use(kind_str, file_list)
        if path_str:
            open_path(path_str)

    def change_session(self, session: Session,
                       filter_data: FilterData = None) -> None:
        """Take the session that results from a choice of the user.

        Inputs:
            session: the new session.
            filter_data: what its files hold, or None when they are the
                same as before.
        Outputs: none. The change is unsaved until the user saves it
            (LLFR-00011).
        """
        self.session = session
        if filter_data is not None:
            self.filter_data = filter_data
        # LLFR-00125, LLFR-00218: the panels show the new choices.
        for listener in self.session_listener_list:
            listener()

    def has_unsaved_changes(self) -> bool:
        """Tell whether the session has changes that aren't saved.

        Inputs: none.
        Outputs: True when the session differs from the last saved or
            opened one, or from the empty one (LLFR-00011,
            LLFR-00233).
        """
        return self.session != self.reference_session

    def new_session(self) -> None:
        """Clear every choice and the sets (LLFR-00006, LLFR-00229).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels.
        """
        if self.may_leave_session():
            self.replaced_count_i += 1
            self.use_session(Session(), Session(), "", FilterData())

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
            # LLFR-00007, LLFR-00230: the choices and the sets.
            write_session(path_str, self.session)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.use_session(self.session, self.session, path_str,
                         self.filter_data)
        return True

    def open_session(self) -> None:
        """Replace the session with that of a file (LLFR-00008, LLFR-00231).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels a question,
            when the file can't be read or when a missing file isn't
            found (LLFR-00010).
        """
        if not self.may_leave_session():
            return
        path_str = self.view.ask_session_to_open()
        if path_str:
            self.read_session_file(path_str)

    def open_path(self, path_str: str) -> None:
        """Open one of the recent sessions (LLFR-00767).

        Inputs:
            path_str: the path of its file.
        Outputs: none. Nothing changes in the cases of open_session.
        """
        if self.may_leave_session():
            self.read_session_file(path_str)

    def read_session_file(self, path_str: str) -> None:
        """Use the session of a file (LLFR-00008, LLFR-00231).

        Inputs:
            path_str: the path of the file.
        Outputs: none. A file that can't be read changes nothing.
        """
        try:
            saved_session = read_session(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        if (self.restore_session(saved_session, saved_session, path_str)
                and has_removed_analysis(path_str)):
            # LLFR-00383: the user knows why something is missing.
            self.view.show_problem(
                "Analyses left out", "The handling qualities analysis "
                "doesn't exist any more. The file was opened without it.")

    def restore_session(self, saved_session: Session,
                        reference_session: Session, path_str: str) -> bool:
        """Use a session that a file holds (LLFR-00008, LLFR-00522).

        Inputs:
            saved_session: the session.
            reference_session, path_str: see use_session.
        Outputs: True when it was used, False when a missing file wasn't
            found (LLFR-00010).
        """
        session = self.find_moved_files(saved_session)
        if session is None:
            return False
        # LLFR-00646, LLFR-00647: older files may have several managers.
        session, left_out_list = with_one_manager(session,
                                                  session.manager_path_str)
        # LLFR-00135: a file that can't be used leaves the choices.
        usable_choice, filter_data, problem_list = load_choice(
            session.choice)
        session = dataclasses.replace(session, choice=usable_choice)
        self.replaced_count_i += 1
        # LLFR-00011: new paths make the session differ from its file.
        self.use_session(session, reference_session, path_str, filter_data)
        for problem_tuple in problem_list:
            self.view.show_file_problem(*problem_tuple)
        tell_left_out(self.view, left_out_list)
        return True

    def reopen_last_session(self) -> None:
        """Offer the session with which the app closed (LLFR-00521).

        Inputs: none.
        Outputs: none. The session stays empty when the user doesn't want
            it (LLFR-00523).
        """
        if not os.path.isfile(self.last_path_str):
            return
        try:
            session, reference_session, path_str = read_last_session(
                self.last_path_str)
        except (OSError, FileProblem) as error:
            self.keeps_last_b = True
            # LLFR-00525: the user knows why there is no question.
            self.view.show_problem("The last session can't be reopened",
                                   reason_of(error))
            return
        if session == Session():
            return
        if path_str and not os.path.isfile(path_str):
            # LLFR-00524: nothing holds these choices any more.
            reference_session, path_str = Session(), ""
        self.is_asking_b = True
        try:
            if self.view.ask_last_session(path_str):
                # LLFR-00532: its files may be on a disk that is missing.
                self.keeps_last_b = not self.restore_session(
                    session, reference_session, path_str)
        finally:
            self.is_asking_b = False

    def save_last_session(self) -> bool:
        """Save the session before the app closes (LLFR-00518).

        Inputs: none.
        Outputs: True when the app can close.
        """
        if self.is_asking_b:
            # LLFR-00526: the user didn't choose yet.
            return True
        if self.keeps_last_b and self.session == Session():
            # LLFR-00532: an empty session doesn't replace it.
            return True
        if not self.last_path_str:
            return self.may_leave_session()
        try:
            os.makedirs(os.path.dirname(self.last_path_str), exist_ok=True)
            write_last_session(self.last_path_str, self.session,
                               self.reference_session,
                               self.session_path_str)
        except OSError as error:
            # LLFR-00520: the user can still save it in another file.
            self.view.show_file_problem(self.last_path_str,
                                        reason_of(error))
            return self.may_leave_session()
        return True

    def find_moved_files(self, session: Session):
        """Ask where the missing files of a session are (LLFR-00009).

        Inputs:
            session: the session that a file holds.
        Outputs: the session with the new paths, or None when the user
            doesn't say where one of them is (LLFR-00010).
        """
        new_path_dict = {}
        for missing_tuple in missing_paths(session):
            new_path_str = self.view.ask_moved_path(*missing_tuple)
            if not new_path_str:
                return None
            new_path_dict[missing_tuple] = new_path_str
        return with_new_paths(session, new_path_dict)

    def may_leave_session(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00011).

        The app calls it before a new session and before it opens a
        session.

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
                    path_str: str, filter_data: FilterData) -> None:
        """Set the current session and what it is compared with.

        Inputs:
            session: the new current session (LLFR-00008).
            reference_session: what the file holds, or the empty session
                (LLFR-00011).
            path_str: the path of the file, or "".
            filter_data: what the files of the choices hold.
        Outputs: none.
        """
        self.reference_session = reference_session
        self.session_path_str = path_str
        if path_str:
            # LLFR-00761: it was opened, reopened or saved.
            self.view.remember_session(path_str)
        # LLFR-00012, LLFR-00226, LLFR-00591: a session file also saves the
        # sets and the execution batch.
        self.saved_set_tuple = reference_session.filter_set_tuple
        self.saved_analysis_tuple = reference_session.analysis_set_tuple
        self.saved_batch_tuple = (reference_session.case_tuple,
                                  reference_session.disabled_case_tuple)
        self.change_session(session, filter_data)


def tell_left_out(view, path_list: list) -> None:
    """Say which managers an opened set lost (LLFR-00648).

    Inputs:
        view: has show_problem(title_str, text_str).
        path_list: the paths of the managers whose analyses were left out.
    Outputs: none.
    """
    if path_list:
        view.show_problem(
            "Analyses left out", "An analysis set can only have the "
            "analyses of one analysis model manager. Those of these "
            "managers were left out:\n" + "\n".join(path_list))
