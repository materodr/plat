"""Controller of the analysis panel and of the analysis batch.

It never imports Qt (COR-00010): the view is any object with the
functions that AnalysisController lists.
"""

import dataclasses
import functools

from controller.matlab_controller import MatlabController
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR, SessionController)
from model.analysis import AnalysisElement, AnalysisState, add_elements
from model.files import FileProblem, reason_of
from model.matlab_link import MatlabProblem, check_class_file
from model.session import Session, manager_paths
from model.session_file import read_analysis_batch, write_analysis_batch


class AnalysisController:
    """Run the choices of the analysis panel and the analysis batch.

    The managers are read one at a time, away from the window. A manager
    of the session that wasn't read yet is read as soon as there is a
    MATLAB, whether it comes from a choice, a session or a batch.

    Inputs:
        session_controller: holds the session that the choices change.
        matlab_controller: gives the MATLAB that reads the managers.
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_manager(), ask_batch_to_save(path_str) and
            ask_batch_to_open() -> a path;
            ask_unsaved_batch() -> an answer of session_controller;
            show_file_problem(path_str, reason_str) and
            show_problem(title_str, text_str) -> none;
            show_analysis(state) -> none, with an AnalysisState;
            run_in_background(task, when_done) -> none: it runs task()
            away from the window and then calls when_done(result, error),
            one of which is None, in the window.

    Attributes:
        siso_model_dict: the SisoModel objects of each manager that was
            read, by its path.
        problem_dict: why each manager that can't be used failed.
        chosen_path_str: the manager that the user chose and that is
            still to be read, or "".
        batch_path_str: the last analysis batch file, or "".
    """

    def __init__(self, session_controller: SessionController,
                 matlab_controller: MatlabController, view) -> None:
        """Follow the session and the MATLAB (LLFR-00219, LLFR-00245).

        Inputs:
            session_controller, matlab_controller, view: see the class.
        Outputs: none.
        """
        self.session_controller = session_controller
        self.matlab_controller = matlab_controller
        self.view = view
        self.siso_model_dict = {}
        self.problem_dict = {}
        self.chosen_path_str = ""
        self.batch_path_str = ""
        self.reading_path_str = ""
        self.replaced_count_i = session_controller.replaced_count_i
        session_controller.session_listener_list.append(self.follow_session)
        matlab_controller.matlab_listener_list.append(self.read_all_again)
        self.show()

    def session(self) -> Session:
        """Return the current session (LLFR-00230).

        Inputs: none.
        Outputs: the session.
        """
        return self.session_controller.session

    def change(self, **change_dict) -> None:
        """Change the analysis panel in the session (LLFR-00233).

        Inputs:
            change_dict: the new value of each changed field of Session.
        Outputs: none.
        """
        self.session_controller.change_session(
            dataclasses.replace(self.session(), **change_dict))

    def follow_session(self) -> None:
        """Read and show what the session holds now.

        Inputs: none.
        Outputs: none. After New or Open, a choice that was being read is
            forgotten (LLFR-00229), and the managers of an opened session
            are read again (LLFR-00219).
        """
        if self.replaced_count_i != self.session_controller.replaced_count_i:
            self.replaced_count_i = self.session_controller.replaced_count_i
            self.batch_path_str = ""
            self.chosen_path_str = ""
            self.read_all_again()
            return
        self.read_next()
        self.show()

    def read_all_again(self) -> None:
        """Forget what was read, and read it again (LLFR-00245).

        Inputs: none.
        Outputs: none. A choice that was being read is read with the new
            MATLAB.
        """
        self.siso_model_dict = {}
        self.problem_dict = {}
        self.read_next()
        self.show()

    def show(self) -> None:
        """Show the choices and the batch (LLFR-00218).

        Inputs: none.
        Outputs: none.
        """
        session = self.session()
        path_str = session.manager_path_str
        has_matlab_b = self.matlab_controller.find_matlab() is not None
        is_waiting_b = (bool(path_str)
                        and path_str not in self.siso_model_dict
                        and path_str not in self.problem_dict)
        loading_path_str = self.chosen_path_str
        if not loading_path_str and is_waiting_b and has_matlab_b:
            loading_path_str = path_str
        self.view.show_analysis(AnalysisState(
            path_str, self.siso_model_dict.get(path_str, ()),
            loading_path_str, is_waiting_b and not has_matlab_b,
            session.analysis_batch_tuple,
            frozenset(element for element in session.analysis_batch_tuple
                      if self.is_unavailable(element))))

    def is_unavailable(self, element: AnalysisElement) -> bool:
        """Tell whether an element can't be used.

        Inputs:
            element: an element of the analysis batch.
        Outputs: True when its manager can't be used (LLFR-00234) or was
            read and lacks its SISO model (LLFR-00220).
        """
        path_str = element.manager_path_str
        return path_str in self.problem_dict or (
            path_str in self.siso_model_dict
            and element.siso_name_str not in [
                siso_model.name_str
                for siso_model in self.siso_model_dict[path_str]])

    def choose_manager(self) -> None:
        """Let the user choose the analysis model manager (LLFR-00193).

        Inputs: none.
        Outputs: none. With a MATLAB, the manager is used once it was
            read (LLFR-00197). Without one, it is accepted as it is
            (LLFR-00246).
        """
        path_str = self.view.ask_manager()
        if not path_str:
            return
        if self.matlab_controller.find_matlab() is not None:
            self.chosen_path_str = path_str
            self.read_next()
            self.show()
            return
        try:
            check_class_file(path_str)
        except (OSError, FileProblem) as error:
            # LLFR-00250: what isn't a class can be told without MATLAB.
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.siso_model_dict.pop(path_str, None)
        self.problem_dict.pop(path_str, None)
        self.change(manager_path_str=path_str)

    def next_path(self) -> str:
        """Return the next manager to read (LLFR-00219).

        Inputs: none.
        Outputs: the choice of the user first, then those of the session
            that weren't read yet, or "".
        """
        waiting_list = [path_str for path_str in manager_paths(self.session())
                        if path_str not in self.siso_model_dict
                        and path_str not in self.problem_dict]
        return self.chosen_path_str or next(iter(waiting_list), "")

    def read_next(self) -> None:
        """Read the next manager, one at a time (LLFR-00208).

        Inputs: none.
        Outputs: none. It does nothing without a MATLAB (LLFR-00246).
        """
        path_str = self.next_path()
        if self.reading_path_str or not path_str:
            return
        link = self.matlab_controller.current_link()
        if link is None:
            return
        self.reading_path_str = path_str
        self.view.run_in_background(
            functools.partial(link.read_siso_models, path_str),
            functools.partial(self.manager_read, link, path_str))

    def manager_read(self, link, path_str: str, siso_model_tuple: tuple,
                     error: Exception) -> None:
        """Use what was read of a manager (LLFR-00205).

        Inputs:
            link: the MatlabLink that read it.
            path_str: the path of the manager.
            siso_model_tuple: its SISO models, or None.
            error: why it can't be used, or None.
        Outputs: none.
        """
        self.reading_path_str = ""
        is_chosen_b = path_str == self.chosen_path_str
        if link is self.matlab_controller.link:
            # LLFR-00303: the button shows whether MATLAB works.
            self.matlab_controller.report_start(
                isinstance(error, MatlabProblem))
        # LLFR-00244: a MATLAB that was replaced has nothing to say, and
        # neither has a manager that the user left while it was read.
        if link is self.matlab_controller.link and (
                is_chosen_b or path_str in manager_paths(self.session())):
            if is_chosen_b:
                self.chosen_path_str = ""
            if error is None:
                self.manager_usable(path_str, siso_model_tuple, is_chosen_b)
            else:
                self.manager_problem(path_str, error, is_chosen_b)
        self.read_next()
        self.show()

    def manager_usable(self, path_str: str, siso_model_tuple: tuple,
                       is_chosen_b: bool) -> None:
        """Keep the SISO models of a manager (LLFR-00206).

        Inputs:
            path_str: the path of the manager.
            siso_model_tuple: its SISO models.
            is_chosen_b: True when the user chose it now.
        Outputs: none. The analysis batch stays (LLFR-00198).
        """
        self.siso_model_dict[path_str] = siso_model_tuple
        self.problem_dict.pop(path_str, None)
        # LLFR-00235: MATLAB runs now, so the others are tried again.
        self.problem_dict = {
            other_str: error for other_str, error
            in self.problem_dict.items()
            if not isinstance(error, MatlabProblem)}
        if is_chosen_b:
            self.change(manager_path_str=path_str)

    def manager_problem(self, path_str: str, error: Exception,
                        is_chosen_b: bool) -> None:
        """Tell why a manager can't be used (LLFR-00238).

        Inputs:
            path_str: the path of the manager.
            error: the reason.
            is_chosen_b: True when the user chose it now. The panel then
                keeps the earlier manager (LLFR-00197).
        Outputs: none.
        """
        is_matlab_b = isinstance(error, MatlabProblem)
        session_path_list = manager_paths(self.session())
        if not is_chosen_b:
            self.problem_dict[path_str] = error
            # LLFR-00201: one message is enough when MATLAB can't start.
            if is_matlab_b:
                self.problem_dict.update(
                    (other_str, error) for other_str in session_path_list
                    if other_str not in self.siso_model_dict)
        elif path_str in session_path_list and not is_matlab_b:
            # The file that the session uses can't be used any more.
            self.siso_model_dict.pop(path_str, None)
            self.problem_dict[path_str] = error
        self.show()
        if is_matlab_b:
            self.view.show_problem("MATLAB can't be started", str(error))
        else:
            self.view.show_file_problem(path_str, reason_of(error))

    def add_to_batch(self, siso_name_list: list,
                     analysis_name_list: list) -> None:
        """Add the selected analyses to the batch (LLFR-00214).

        Inputs:
            siso_name_list: the names of the selected SISO models.
            analysis_name_list: the names of the selected analyses.
        Outputs: none.
        """
        session = self.session()
        self.change(analysis_batch_tuple=add_elements(
            session.analysis_batch_tuple, session.manager_path_str,
            siso_name_list, analysis_name_list))

    def remove_from_batch(self, position_list: list) -> None:
        """Remove elements of the analysis batch (LLFR-00221).

        Inputs:
            position_list: the positions of the elements.
        Outputs: none. The other elements keep their order.
        """
        self.change(analysis_batch_tuple=tuple(
            element for position_i, element
            in enumerate(self.session().analysis_batch_tuple)
            if position_i not in position_list))

    def save_batch(self) -> bool:
        """Save the analysis batch to its own file (LLFR-00223).

        Inputs: none.
        Outputs: True when it was saved.
        """
        path_str = self.view.ask_batch_to_save(self.batch_path_str)
        if not path_str:
            return False
        batch_tuple = self.session().analysis_batch_tuple
        try:
            write_analysis_batch(path_str, batch_tuple)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.batch_path_str = path_str
        self.session_controller.saved_analysis_tuple = batch_tuple
        return True

    def may_leave_batch(self) -> bool:
        """Ask before unsaved changes of the batch are lost (LLFR-00226).

        Inputs: none.
        Outputs: True when the analysis batch can be replaced.
        """
        if (self.session().analysis_batch_tuple
                == self.session_controller.saved_analysis_tuple):
            return True
        answer_str = self.view.ask_unsaved_batch()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_batch()
        return answer_str == DISCARD_ANSWER_STR

    def open_batch(self) -> None:
        """Replace the analysis batch with that of a file (LLFR-00224).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels, when the
            file isn't an analysis batch (LLFR-00225) or when a missing
            manager isn't found (LLFR-00228).
        """
        if not self.may_leave_batch():
            return
        path_str = self.view.ask_batch_to_open()
        if not path_str:
            return
        try:
            saved_batch_tuple = read_analysis_batch(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        # LLFR-00227: the user says where each missing manager is now.
        session = self.session_controller.find_moved_files(
            Session(analysis_batch_tuple=saved_batch_tuple))
        if session is None:
            return
        self.batch_path_str = path_str
        self.session_controller.saved_analysis_tuple = saved_batch_tuple
        # LLFR-00219: its managers are read again, as they may be new.
        for manager_str in manager_paths(session):
            self.siso_model_dict.pop(manager_str, None)
            self.problem_dict.pop(manager_str, None)
        self.change(analysis_batch_tuple=session.analysis_batch_tuple)
