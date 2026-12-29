"""Controller of the filtering panel and of the filter set.

It never imports Qt (COR-00010): the view is any object with the
functions that FilteringController lists.
"""

import dataclasses
import functools
import os

from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR, SessionController)
from model.files import FileProblem, reason_of
from model.filtering import (
    FilterData, FilterResult, filter_models, load_choice,
    rejection_reasons)
from model.order import place_positions
from model.session import FilterChoice, Session
from model.session_file import read_filter_set, write_filter_set


class FilteringController:
    """Run the choices of the filtering panel and the filter set.

    Inputs:
        session_controller: holds the session that the choices change.
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_model_folder(), ask_index_to_use(),
            ask_filter_to_use(), ask_set_to_save(path_str) and
            ask_set_to_open() -> a path;
            ask_unsaved_set() -> an answer of session_controller;
            show_file_problem(path_str, reason_str) -> none;
            show_choices(session, filter_data, result) -> none;
            show_models(title_str, section_list, find_reasons) -> none.

    Attributes:
        result: the models behind each number of the panel.
        filter_set_path_str: the last filter set file, or "".
    """

    def __init__(self, session_controller: SessionController, view) -> None:
        """Follow the changes of the session (LLFR-00125).

        Inputs:
            session_controller, view: see the class.
        Outputs: none.
        """
        self.session_controller = session_controller
        self.view = view
        self.result = FilterResult()
        self.filter_set_path_str = ""
        session_controller.session_listener_list.append(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        """Find the models again and show them (LLFR-00125).

        Inputs: none.
        Outputs: none.
        """
        session = self.session_controller.session
        filter_data = self.session_controller.filter_data
        self.result = filter_models(filter_data,
                                    session.choice.ticked_name_tuple)
        self.view.show_choices(session, filter_data, self.result)

    def use_choice(self, choice: FilterChoice,
                   filter_data: FilterData = None) -> None:
        """Put new choices in the session (LLFR-00125).

        Inputs:
            choice: the new choices.
            filter_data: what their files hold, or None when they are the
                same files.
        Outputs: none.
        """
        self.session_controller.change_session(
            dataclasses.replace(self.session_controller.session,
                                choice=choice), filter_data)

    def current_choice(self) -> FilterChoice:
        """Return the current choices of the panel (LLFR-00129).

        Inputs: none.
        Outputs: the choices.
        """
        return self.session_controller.session.choice

    def choose_folder(self) -> None:
        """Let the user choose the model folder (LLFR-00095).

        Inputs: none.
        Outputs: none.
        """
        path_str = self.view.ask_model_folder()
        if path_str:
            self.load(dataclasses.replace(self.current_choice(),
                                          folder_path_str=path_str))

    def choose_index(self) -> None:
        """Let the user choose the index file.

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00097). A
            chosen envelope filter with a variable that the new index
            lacks is refused (LLFR-00117).
        """
        path_str = self.view.ask_index_to_use()
        if path_str:
            self.load(dataclasses.replace(self.current_choice(),
                                          index_path_str=path_str), path_str)

    def choose_envelope_filter(self) -> None:
        """Let the user choose the envelope filter file.

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00116,
            LLFR-00117).
        """
        path_str = self.view.ask_filter_to_use()
        if path_str:
            self.load(dataclasses.replace(self.current_choice(),
                                          envelope_filter_path_str=path_str),
                      path_str, True)

    def load(self, choice: FilterChoice, needed_path_str: str = "",
             ticks_all_b: bool = False) -> None:
        """Read the files of new choices and use them.

        Inputs:
            choice: the new choices.
            needed_path_str: the file that the user just chose. Nothing
                changes when it can't be used (LLFR-00097, LLFR-00116).
            ticks_all_b: True to tick every configuration (LLFR-00121).
        Outputs: none.
        """
        usable_choice, filter_data, problem_list = load_choice(choice)
        if needed_path_str not in [path_str
                                   for path_str, _ in problem_list]:
            if ticks_all_b:
                usable_choice = dataclasses.replace(
                    usable_choice,
                    ticked_name_tuple=tuple(filter_data.name_dict.values()))
            self.use_choice(usable_choice, filter_data)
        for problem_tuple in problem_list:
            self.view.show_file_problem(*problem_tuple)

    def file_saved(self, path_str: str) -> None:
        """Read a chosen file again after a creation window saved it.

        Inputs:
            path_str: the path of an index or an envelope filter file.
        Outputs: none. The numbers follow the new content (LLFR-00125).
            The ticks stay unless the configurations changed.
        """
        choice = self.current_choice()
        chosen_list = [choice.index_path_str,
                       choice.envelope_filter_path_str]
        if os.path.realpath(path_str) not in [
                os.path.realpath(chosen_str)
                for chosen_str in chosen_list if chosen_str]:
            return
        old_name_set = set(
            self.session_controller.filter_data.name_dict.values())
        filter_data = load_choice(choice)[1]
        self.load(choice, ticks_all_b=(
            set(filter_data.name_dict.values()) != old_name_set))

    def read_again(self) -> bool:
        """Read the folder and the chosen files again (LLFR-00164).

        Inputs: none.
        Outputs: True when the numbers follow what is on the disk now.
            False when the folder or a file can't be used any more: the
            user is told, and nothing changes (LLFR-00165).
        """
        choice = self.current_choice()
        if choice.folder_path_str and not os.path.isdir(
                choice.folder_path_str):
            self.view.show_file_problem(choice.folder_path_str,
                                        "The folder wasn't found.")
            return False
        new_choice, filter_data, problem_list = load_choice(choice)
        for problem_tuple in problem_list:
            self.view.show_file_problem(*problem_tuple)
        if problem_list:
            return False
        # LLFR-00121: a filter with other configurations is a new one.
        old_name_dict = self.session_controller.filter_data.name_dict
        name_tuple = tuple(filter_data.name_dict.values())
        if set(name_tuple) != set(old_name_dict.values()):
            new_choice = dataclasses.replace(new_choice,
                                             ticked_name_tuple=name_tuple)
        self.use_choice(new_choice, filter_data)
        return True

    def set_tick(self, name_str: str, is_ticked_b: bool) -> None:
        """Tick or untick a configuration.

        Inputs:
            name_str: the name of the configuration in its file.
            is_ticked_b: True when it is ticked now.
        Outputs: none. The numbers are updated (LLFR-00125).
        """
        choice = self.current_choice()
        ticked_name_set = set(choice.ticked_name_tuple) - {name_str}
        if is_ticked_b:
            ticked_name_set.add(name_str)
        # LLFR-00007: the ticks are kept in the order of the filter.
        name_dict = self.session_controller.filter_data.name_dict
        self.use_choice(dataclasses.replace(choice, ticked_name_tuple=tuple(
            name for name in name_dict.values() if name in ticked_name_set)))

    def show_models(self, field_str: str, title_str: str) -> None:
        """Open the list of the models behind a number (LLFR-00100).

        Inputs:
            field_str: the name of the list in FilterResult.
            title_str: the description of the number.
        Outputs: none. The folder and the files are read again first
            (LLFR-00164).
        """
        if (getattr(self.result, field_str) is None
                or not self.read_again()):
            return
        model_list = getattr(self.result, field_str)
        section_list = [(title_str, model_list)]
        # LLFR-00127: the missing models are in the window of this number.
        if (field_str == "both_list"
                and self.result.missing_from_folder_list is not None):
            section_list = [
                ("In both", model_list),
                ("Missing from the folder",
                 self.result.missing_from_folder_list),
                ("Missing from the index",
                 self.result.missing_from_index_list)]
        find_reasons = None
        # LLFR-00160, LLFR-00161: the rejected models, with their reasons.
        if (field_str == "envelope_list"
                and self.result.rejected_list is not None):
            section_list = [("Passed", model_list),
                            ("Rejected", self.result.rejected_list)]
            # The open window keeps the filter with which it was opened.
            find_reasons = functools.partial(
                rejection_reasons, self.session_controller.filter_data)
        self.view.show_models(title_str, section_list, find_reasons)

    def add_to_set(self) -> None:
        """Add the current choices to the filter set (LLFR-00129).

        Inputs: none.
        Outputs: none. It does nothing while the choices aren't complete
            (LLFR-00130).
        """
        choice = self.current_choice()
        if choice.is_complete():
            session = self.session_controller.session
            self.session_controller.change_session(dataclasses.replace(
                session, filter_set_tuple=(
                    *session.filter_set_tuple, choice)))

    def remove_from_set(self, position_list: list) -> None:
        """Remove elements of the filter set (LLFR-00143).

        Inputs:
            position_list: the positions of the elements.
        Outputs: none. The other elements keep their order.
        """
        session = self.session_controller.session
        kept_tuple = tuple(
            choice for position_i, choice
            in enumerate(session.filter_set_tuple)
            if position_i not in position_list)
        self.session_controller.change_session(
            dataclasses.replace(session, filter_set_tuple=kept_tuple))

    def place_in_set(self, position_list: list, row_i: int) -> None:
        """Move elements to another place of the set (LLFR-00649).

        Inputs:
            position_list: their positions.
            row_i: the position before which they go, or the number of
                elements.
        Outputs: none.
        """
        session = self.session_controller.session
        self.session_controller.change_session(dataclasses.replace(
            session, filter_set_tuple=tuple(place_positions(
                session.filter_set_tuple, position_list, row_i))))

    def remove_all(self) -> None:
        """Empty the filter set after a question (LLFR-00577).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels (LLFR-00579).
        """
        count_i = len(self.session_controller.session.filter_set_tuple)
        if count_i and self.view.ask_remove_all("filter set", count_i):
            self.remove_from_set(range(count_i))

    def save_set(self) -> bool:
        """Save the filter set to its own file (LLFR-00133).

        Inputs: none.
        Outputs: True when it was saved.
        """
        path_str = self.view.ask_set_to_save(self.filter_set_path_str)
        if not path_str:
            return False
        filter_set_tuple = self.session_controller.session.filter_set_tuple
        try:
            write_filter_set(path_str, filter_set_tuple)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.filter_set_path_str = path_str
        self.session_controller.saved_set_tuple = filter_set_tuple
        return True

    def may_leave_set(self) -> bool:
        """Ask before unsaved changes of the set are lost (LLFR-00012).

        Inputs: none.
        Outputs: True when the filter set can be replaced.
        """
        if (self.session_controller.session.filter_set_tuple
                == self.session_controller.saved_set_tuple):
            return True
        answer_str = self.view.ask_unsaved_set()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_set()
        return answer_str == DISCARD_ANSWER_STR

    def open_set(self) -> None:
        """Replace the filter set with that of a file (LLFR-00134).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels or doesn't
            say where a missing file is (LLFR-00010).
        """
        if not self.may_leave_set():
            return
        path_str = self.view.ask_set_to_open()
        if not path_str:
            return
        try:
            saved_set_tuple = read_filter_set(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        # LLFR-00009: the user says where each missing path is now.
        session = self.session_controller.find_moved_files(
            Session(FilterChoice(), saved_set_tuple))
        if session is None:
            return
        self.filter_set_path_str = path_str
        self.session_controller.saved_set_tuple = saved_set_tuple
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session,
            filter_set_tuple=session.filter_set_tuple))
