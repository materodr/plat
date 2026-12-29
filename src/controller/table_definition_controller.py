"""Controller of the summary table definition window.

It never imports Qt (COR-00010): the view is any object with the
functions that TableDefinitionController lists.
"""

import os

from controller.index_controller import ask_prefixed_path
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR)
from model.files import FileProblem, reason_of
from model.model_index import read_index
from model.order import place_items
from model.table_definition import (
    DEFINITION_PREFIX_STR, read_definition, write_definition)


class TableDefinitionController:
    """Create and edit summary table definitions (HLFR-00160).

    Inputs:
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_index(), ask_definition_to_edit() and
            ask_definition_to_save(path_str) -> a path;
            ask_replacement(path_str) -> a bool;
            ask_unsaved_definition() -> an answer of session_controller;
            show_problem(title_str, text_str) -> none;
            show_file_problem(path_str, reason_str) -> none;
            show_definition(controller) -> none.

    Attributes:
        variable_list: the variables of the definition, in order.
        saved_list: the same as they were last saved or opened.
        definition_path_str: the path of its file, or "".
        index_variable_list: the variables of the chosen index.
        index_path_str: the path of its file, or "".
    """

    def __init__(self, view) -> None:
        """Start with an empty definition (LLFR-00493).

        Inputs:
            view: see the class.
        Outputs: none.
        """
        self.view = view
        self.variable_list = []
        self.saved_list = []
        self.definition_path_str = ""
        self.index_variable_list = []
        self.index_path_str = ""

    def refresh(self) -> None:
        """Show the definition after a change (LLFR-00486).

        Inputs: none.
        Outputs: none.
        """
        self.view.show_definition(self)

    def available_variables(self) -> list:
        """List the variables that can still be added (LLFR-00485).

        Inputs: none.
        Outputs: the variables of the index that aren't in the definition.
        """
        return [name_str for name_str in self.index_variable_list
                if name_str not in self.variable_list]

    # The file of the definition

    def may_leave(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00493).

        Inputs: none.
        Outputs: True when the definition can be left.
        """
        if self.variable_list == self.saved_list:
            return True
        answer_str = self.view.ask_unsaved_definition()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_definition()
        return answer_str == DISCARD_ANSWER_STR

    def use_definition(self, variable_list: list, path_str: str) -> None:
        """Take a definition without unsaved changes (LLFR-00493).

        Inputs:
            variable_list: its variables.
            path_str: the path of its file, or "" for a new one.
        Outputs: none.
        """
        self.variable_list = list(variable_list)
        self.saved_list = list(variable_list)
        self.definition_path_str = path_str
        self.refresh()

    def new_definition(self) -> None:
        """Start an empty definition (LLFR-00490).

        Inputs: none.
        Outputs: none.
        """
        if self.may_leave():
            self.use_definition([], "")

    def open_definition(self) -> None:
        """Open a definition file to edit it (LLFR-00490).

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00495).
        """
        if not self.may_leave():
            return
        path_str = self.view.ask_definition_to_edit()
        if path_str:
            self.read_definition_file(path_str)

    def open_path(self, path_str: str) -> None:
        """Open the definition whose name was clicked (LLFR-00442).

        Inputs:
            path_str: the path of its file.
        Outputs: none. The one that is already open keeps its changes.
        """
        if self.definition_path_str and (
                os.path.realpath(path_str)
                == os.path.realpath(self.definition_path_str)):
            return
        if self.may_leave():
            self.read_definition_file(path_str)

    def read_definition_file(self, path_str: str) -> None:
        """Show the definition of a file (LLFR-00495).

        Inputs:
            path_str: the path of the file.
        Outputs: none. An invalid file changes nothing.
        """
        try:
            variable_list = read_definition(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.use_definition(variable_list, path_str)

    def save_definition(self) -> bool:
        """Save the definition in the file that the user chooses.

        Inputs: none.
        Outputs: True when it was saved.
        """
        if not self.variable_list:
            # LLFR-00492: a table without them needs no definition.
            self.view.show_problem("The definition can't be saved yet",
                                   "Add at least one variable to it.")
            return False
        # LLFR-00496, LLFR-00497: the name of the file.
        path_str = ask_prefixed_path(
            self.view.ask_definition_to_save(self.definition_path_str),
            DEFINITION_PREFIX_STR, self.view.ask_replacement)
        if not path_str:
            return False
        try:
            write_definition(path_str, self.variable_list)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.use_definition(self.variable_list, path_str)
        return True

    # The variables

    def choose_index(self) -> None:
        """Let the user choose the index of the variables (LLFR-00485).

        Inputs: none.
        Outputs: none. The definition stays as it is (LLFR-00489).
        """
        path_str = self.view.ask_index()
        if not path_str:
            return
        try:
            index = read_index(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.index_variable_list = index.variable_list
        self.index_path_str = path_str
        self.refresh()

    def add_variables(self, name_list: list) -> None:
        """Add variables at the end of the definition (LLFR-00486).

        Inputs:
            name_list: their names.
        Outputs: none.
        """
        self.variable_list += [name_str for name_str in name_list
                               if name_str not in self.variable_list]
        self.refresh()

    def remove_variables(self, name_list: list) -> None:
        """Remove variables from the definition (LLFR-00487).

        Inputs:
            name_list: their names.
        Outputs: none.
        """
        self.variable_list = [name_str for name_str in self.variable_list
                              if name_str not in name_list]
        self.refresh()

    def place_variables(self, name_list: list, row_i: int) -> None:
        """Move variables to a place of the definition (LLFR-00513).

        Inputs:
            name_list: their names.
            row_i: the row before which they go, or the number of rows.
        Outputs: none. They keep their own order.
        """
        self.variable_list = place_items(self.variable_list,
                                         set(name_list), row_i)
        self.refresh()

    def shift_variables(self, name_list: list, step_i: int) -> None:
        """Move variables one place up or down (LLFR-00515).

        Inputs:
            name_list: their names.
            step_i: -1 for up and 1 for down.
        Outputs: none. Those that are already at the end stay there.
        """
        # From the end to which they go, each one passes its neighbour.
        ordered_list = self.variable_list[::-step_i]
        for row_i in range(1, len(ordered_list)):
            if (ordered_list[row_i] in name_list
                    and ordered_list[row_i - 1] not in name_list):
                ordered_list[row_i - 1:row_i + 1] = [
                    ordered_list[row_i], ordered_list[row_i - 1]]
        self.variable_list = ordered_list[::-step_i]
        self.refresh()

    def move_variables(self, name_list: list, target_str: str) -> None:
        """Take the variables that were dropped on a list (LLFR-00486).

        Inputs:
            name_list: their names.
            target_str: "definition" or "available".
        Outputs: none.
        """
        if target_str == "definition":
            self.add_variables(name_list)
        else:
            self.remove_variables(name_list)
