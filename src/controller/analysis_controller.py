"""Controller of the analysis panel and of the analysis set.

It never imports Qt (COR-00010): the view is any object with the
functions that AnalysisController lists.
"""

import dataclasses
import functools
import os

from controller.matlab_controller import MatlabController
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR, SessionController, tell_left_out)
from model.analysis import (
    AnalysisElement, AnalysisState, add_elements, available_elements)
from model.custom_analysis import find_definition, read_custom_analyses
from model.files import FileProblem, reason_of
from model.matlab_link import MatlabProblem, check_class_file
from model.order import place_positions
from model.session import (
    Session, custom_paths, manager_paths, with_cases, with_one_manager)
from model.session_file import (
    has_removed_analysis, read_analysis_set, write_analysis_set)


class AnalysisController:
    """Run the choices of the analysis panel and the analysis set.

    The managers are read one at a time, away from the window. A manager
    of the session that wasn't read yet is read as soon as there is a
    MATLAB, whether it comes from a choice, a session or a set.

    Inputs:
        session_controller: holds the session that the choices change.
        matlab_controller: gives the MATLAB that reads the managers.
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_manager(), ask_custom_file(), ask_set_to_save(path_str)
            and ask_set_to_open() -> a path;
            ask_unsaved_set() -> an answer of session_controller;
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
        analysis_set_path_str: the last analysis set file, or "".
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
        # The custom analyses of each file, or None when it can't be used.
        self.custom_dict = {}
        self.chosen_path_str = ""
        self.analysis_set_path_str = ""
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
            self.analysis_set_path_str = ""
            self.chosen_path_str = ""
            self.custom_dict = {}
            self.read_all_again()
            self.tell_custom_problems()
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
        """Show the choices and the set (LLFR-00218).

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
            session.analysis_set_tuple,
            frozenset(element for element in session.analysis_set_tuple
                      if self.is_unavailable(element)),
            session.custom_path_str,
            self.custom_analyses(session.custom_path_str)))

    def is_unavailable(self, element: AnalysisElement) -> bool:
        """Tell whether an element can't be used.

        Inputs:
            element: an element of the analysis set.
        Outputs: True when its manager can't be used (LLFR-00234) or was
            read and lacks its SISO system (LLFR-00220), or when its
            custom analysis file lacks it (LLFR-00549).
        """
        path_str = element.manager_path_str
        try:
            find_definition(element,
                            self.custom_analyses(element.custom_path_str))
        except FileProblem:
            return True
        return path_str in self.problem_dict or (
            path_str in self.siso_model_dict
            and element.siso_name_str not in [
                siso_model.name_str
                for siso_model in self.siso_model_dict[path_str]])

    # The custom analyses

    def custom_analyses(self, path_str: str) -> tuple:
        """Return the custom analyses of a file (LLFR-00545).

        Inputs:
            path_str: the path of the file, or "".
        Outputs: its AnalysisDefinition objects; empty without a file and
            when it can't be used.
        """
        if path_str and path_str not in self.custom_dict:
            try:
                self.custom_dict[path_str] = read_custom_analyses(path_str)
            except (OSError, FileProblem):
                self.custom_dict[path_str] = None
        return self.custom_dict.get(path_str) or ()

    def choose_custom_file(self) -> None:
        """Let the user choose the custom analysis file (HLFR-00176).

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00541), and
            the analysis set stays (LLFR-00568).
        """
        path_str = self.view.ask_custom_file()
        if not path_str:
            return
        try:
            self.custom_dict[path_str] = read_custom_analyses(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.change(custom_path_str=path_str)
        self.show()

    def remove_custom_file(self) -> None:
        """Stop using the custom analysis file (LLFR-00567).

        Inputs: none.
        Outputs: none. The analysis set stays (LLFR-00568).
        """
        self.change(custom_path_str="")

    def custom_file_saved(self, path_str: str) -> None:
        """Use what the creation window saved (LLFR-00562).

        Inputs:
            path_str: the path of the file.
        Outputs: none.
        """
        real_str = os.path.realpath(path_str)
        self.custom_dict = {
            other_str: definition_tuple for other_str, definition_tuple
            in self.custom_dict.items()
            if os.path.realpath(other_str) != real_str}
        self.show()

    def tell_custom_problems(self) -> None:
        """Say which custom analysis files can't be used (LLFR-00569).

        Inputs: none.
        Outputs: none. The rest of the session stays.
        """
        for path_str in custom_paths(self.session()):
            try:
                read_custom_analyses(path_str)
            except (OSError, FileProblem) as error:
                self.view.show_file_problem(path_str, reason_of(error))

    # The managers

    def choose_manager(self) -> None:
        """Let the user choose the analysis model manager (LLFR-00193).

        Inputs: none.
        Outputs: none. With a MATLAB, the manager is used once it was
            read (LLFR-00197). Without one, it is accepted as it is
            (LLFR-00246).
        """
        path_str = self.view.ask_manager()
        if not path_str or not self.may_empty_set(path_str):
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
        self.use_manager(path_str)

    def may_empty_set(self, path_str: str) -> bool:
        """Warn before another manager empties the set (HLFR-00212).

        Inputs:
            path_str: the manager that the user chose.
        Outputs: True when it can be used. There is no question when the
            set is empty or has only its analyses (LLFR-00644).
        """
        count_i = sum(element.manager_path_str != path_str
                      for element in self.session().analysis_set_tuple)
        return not count_i or self.view.ask_empty_set(path_str, count_i)

    def use_manager(self, path_str: str) -> None:
        """Put the chosen manager in the panel (LLFR-00198).

        Inputs:
            path_str: its path.
        Outputs: none. The set loses the analyses of the others, and the
            cases stay (LLFR-00645).
        """
        self.change(manager_path_str=path_str, analysis_set_tuple=tuple(
            element for element in self.session().analysis_set_tuple
            if element.manager_path_str == path_str))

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
            siso_model_tuple: its SISO systems, or None.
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
        """Keep the SISO systems of a manager (LLFR-00206).

        Inputs:
            path_str: the path of the manager.
            siso_model_tuple: its SISO systems.
            is_chosen_b: True when the user chose it now.
        Outputs: none. When the user chose it, the set loses the analyses
            of the others (LLFR-00198).
        """
        self.siso_model_dict[path_str] = siso_model_tuple
        self.problem_dict.pop(path_str, None)
        # LLFR-00235: MATLAB runs now, so the others are tried again.
        self.problem_dict = {
            other_str: error for other_str, error
            in self.problem_dict.items()
            if not isinstance(error, MatlabProblem)}
        if is_chosen_b:
            self.use_manager(path_str)
        self.remove_unavailable(path_str, siso_model_tuple)

    def remove_unavailable(self, path_str: str,
                           siso_model_tuple: tuple) -> None:
        """Remove the analyses that a type doesn't have (LLFR-00387).

        Inputs:
            path_str: the path of the manager that was read.
            siso_model_tuple: its SISO systems.
        Outputs: none. The user is told which ones (LLFR-00388).
        """
        session = self.session()
        keep = functools.partial(
            available_elements, manager_path_str=path_str,
            siso_model_tuple=siso_model_tuple)
        removed_dict = dict.fromkeys(
            element for element_tuple in (
                session.analysis_set_tuple,
                *(case.analysis_tuple for case in session.case_tuple))
            for element in element_tuple if not keep((element,)))
        if not removed_dict:
            return
        # A case without analyses has nothing to run.
        new_session = with_cases(session, [
            (dataclasses.replace(
                case, analysis_tuple=keep(case.analysis_tuple)),
             case in session.disabled_case_tuple)
            for case in session.case_tuple if keep(case.analysis_tuple)])
        self.change(
            analysis_set_tuple=keep(session.analysis_set_tuple),
            case_tuple=new_session.case_tuple,
            disabled_case_tuple=new_session.disabled_case_tuple)
        self.view.show_problem(
            "Analyses removed",
            "These analyses aren't available for the type of their SISO "
            "system, so they were removed from the analysis set and from "
            "the cases:\n" + "\n".join(
                f"{element.siso_name_str}, {element.analysis_name_str}"
                for element in removed_dict))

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

    def add_to_set(self, siso_name_list: list,
                   analysis_name_list: list) -> None:
        """Add the selected analyses to the set (LLFR-00214).

        Inputs:
            siso_name_list: the names of the selected SISO systems.
            analysis_name_list: the names of the selected analyses.
        Outputs: none.
        """
        session = self.session()
        self.change(analysis_set_tuple=add_elements(
            session.analysis_set_tuple, session.manager_path_str,
            siso_name_list, analysis_name_list, session.custom_path_str))

    def remove_from_set(self, position_list: list) -> None:
        """Remove elements of the analysis set (LLFR-00221).

        Inputs:
            position_list: the positions of the elements.
        Outputs: none. The other elements keep their order.
        """
        self.change(analysis_set_tuple=tuple(
            element for position_i, element
            in enumerate(self.session().analysis_set_tuple)
            if position_i not in position_list))

    def place_in_set(self, position_list: list, row_i: int) -> None:
        """Move elements to another place of the set (LLFR-00649).

        Inputs:
            position_list: their positions.
            row_i: the position before which they go, or the number of
                elements.
        Outputs: none.
        """
        self.change(analysis_set_tuple=tuple(place_positions(
            self.session().analysis_set_tuple, position_list, row_i)))

    def remove_all(self) -> None:
        """Empty the analysis set after a question (LLFR-00577).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels (LLFR-00579).
        """
        count_i = len(self.session().analysis_set_tuple)
        if count_i and self.view.ask_remove_all("analysis set", count_i):
            self.remove_from_set(range(count_i))

    def save_set(self) -> bool:
        """Save the analysis set to its own file (LLFR-00223).

        Inputs: none.
        Outputs: True when it was saved.
        """
        path_str = self.view.ask_set_to_save(self.analysis_set_path_str)
        if not path_str:
            return False
        analysis_set_tuple = self.session().analysis_set_tuple
        try:
            write_analysis_set(path_str, analysis_set_tuple)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.analysis_set_path_str = path_str
        self.session_controller.saved_analysis_tuple = analysis_set_tuple
        return True

    def may_leave_set(self) -> bool:
        """Ask before unsaved changes of the set are lost (LLFR-00226).

        Inputs: none.
        Outputs: True when the analysis set can be replaced.
        """
        if (self.session().analysis_set_tuple
                == self.session_controller.saved_analysis_tuple):
            return True
        answer_str = self.view.ask_unsaved_set()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_set()
        return answer_str == DISCARD_ANSWER_STR

    def open_set(self) -> None:
        """Replace the analysis set with that of a file (LLFR-00224).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels, when the
            file isn't an analysis set (LLFR-00225) or when a missing
            manager isn't found (LLFR-00228).
        """
        if not self.may_leave_set():
            return
        path_str = self.view.ask_set_to_open()
        if not path_str:
            return
        try:
            saved_set_tuple = read_analysis_set(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        # LLFR-00227: the user says where each missing manager is now.
        session = self.session_controller.find_moved_files(
            Session(analysis_set_tuple=saved_set_tuple))
        if session is None:
            return
        self.analysis_set_path_str = path_str
        self.session_controller.saved_analysis_tuple = saved_set_tuple
        # LLFR-00219: its managers are read again, as they may be new.
        for manager_str in manager_paths(session):
            self.siso_model_dict.pop(manager_str, None)
            self.problem_dict.pop(manager_str, None)
        self.custom_dict = {}
        # LLFR-00646, LLFR-00647: the panel has the manager of the set.
        session, left_out_list = with_one_manager(
            session, self.session().manager_path_str)
        if session.analysis_set_tuple:
            self.chosen_path_str = ""
            self.change(manager_path_str=session.manager_path_str,
                        analysis_set_tuple=session.analysis_set_tuple)
        else:
            self.change(analysis_set_tuple=())
        self.tell_custom_problems()
        tell_left_out(self.view, left_out_list)
        if has_removed_analysis(path_str):
            # LLFR-00383: the user knows why something is missing.
            self.view.show_problem(
                "Analyses left out", "The handling qualities analysis "
                "doesn't exist any more. The file was opened without it.")
