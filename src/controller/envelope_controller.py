"""Controller of the envelope filter window.

It never imports Qt (COR-00010): the view is any object with the
functions that EnvelopeController lists.
"""

import math
import os

from controller.index_controller import ask_prefixed_path
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR)
from model.envelope_filter import (
    BLOCK_LIMITS_TUPLE, EMPTY_LIMITS_TUPLE, PASS_LIMITS_TUPLE,
    EnvelopeFilter)
from model.envelope_filter_file import (
    ENVELOPE_PREFIX_STR, read_envelope_filter, reason_not_to_save,
    write_envelope_filter)
from model.envelope_image import models_of, preview_image, read_image
from model.files import FileProblem, reason_of
from model.model_index import read_index
from model.numbers import number_from_text

# LLFR-00136: more configurations than this can't be edited one by one.
MAXIMUM_CONFIGURATIONS_I = 2000


class EnvelopeController:
    """Create and edit envelope filters.

    Inputs:
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_index(), ask_filter_to_edit(), ask_image() and
            ask_filter_to_save(path_str) -> a path;
            ask_replacement(path_str) -> a bool;
            ask_unsaved_filter() -> an answer of session_controller;
            confirm(title_str, question_str, button_str) -> a bool;
            ask_copy_source(target_str, text_list) -> the position of the
                chosen configuration, or None;
            show_problem(title_str, text_str) -> none;
            show_file_problem(path_str, reason_str) -> none;
            show_preview(title_str, preview_list) -> none, with
                ImagePreview objects;
            show_filter(controller) -> none.
        file_saved: a function called with the path of each saved filter.

    Attributes:
        envelope_filter: the filter being edited.
        saved_filter: the filter as it was last saved or opened, or an
            empty one.
        filter_path_str: the path of its file, or "".
        index: the chosen index, or None.
        index_path_str: the path of its file, or "".
        configuration_tuple: the configuration shown, or None.
    """

    def __init__(self, view, file_saved) -> None:
        """Start with an empty filter (LLFR-00042).

        Inputs:
            view, file_saved: see the class.
        Outputs: none.
        """
        self.view = view
        self.file_saved = file_saved
        self.envelope_filter = EnvelopeFilter()
        self.saved_filter = EnvelopeFilter()
        self.filter_path_str = ""
        self.index = None
        self.index_path_str = ""
        self.configuration_tuple = None

    def refresh(self) -> None:
        """Show the filter after a change (LLFR-00067).

        Inputs: none.
        Outputs: none. The first configuration is shown when the one that
            was shown doesn't exist any more.
        """
        limit_dict = self.envelope_filter.limit_dict
        if self.configuration_tuple not in limit_dict:
            self.configuration_tuple = next(iter(limit_dict), None)
        self.view.show_filter(self)

    def available_variables(self) -> list:
        """List the variables that the user can still add (LLFR-00046).

        Inputs: none.
        Outputs: the variables of the index that are in neither list.
        """
        if self.index is None:
            return []
        used_list = self.envelope_filter.variables()
        return [name_str for name_str in self.index.variable_list
                if name_str not in used_list]

    # The file of the filter

    def may_leave(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00013).

        Inputs: none.
        Outputs: True when the filter can be left.
        """
        if self.envelope_filter == self.saved_filter:
            return True
        answer_str = self.view.ask_unsaved_filter()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_filter()
        return answer_str == DISCARD_ANSWER_STR

    def use_filter(self, envelope_filter: EnvelopeFilter,
                   path_str: str) -> None:
        """Take a filter that has no unsaved change (LLFR-00013).

        Inputs:
            envelope_filter: the filter.
            path_str: the path of its file, or "" for a new one.
        Outputs: none.
        """
        self.envelope_filter = envelope_filter
        self.saved_filter = envelope_filter.copy()
        self.filter_path_str = path_str
        self.refresh()

    def new_filter(self) -> None:
        """Start an empty filter (LLFR-00042).

        Inputs: none.
        Outputs: none.
        """
        if self.may_leave():
            self.use_filter(EnvelopeFilter(), "")

    def open_filter(self) -> None:
        """Open a filter file to edit it (LLFR-00043, LLFR-00044).

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00116).
        """
        if not self.may_leave():
            return
        path_str = self.view.ask_filter_to_edit()
        if path_str:
            self.read_filter_file(path_str)

    def open_path(self, path_str: str) -> None:
        """Open the filter whose name the user clicked (HLFR-00156).

        Inputs:
            path_str: the path of its file.
        Outputs: none. The filter that is already open keeps its changes
            (LLFR-00504), and those of another one are asked about
            (LLFR-00505).
        """
        if self.filter_path_str and (
                os.path.realpath(path_str)
                == os.path.realpath(self.filter_path_str)):
            return
        if self.may_leave():
            self.read_filter_file(path_str)

    def read_filter_file(self, path_str: str) -> None:
        """Show the filter of a file (LLFR-00044).

        Inputs:
            path_str: the path of the file.
        Outputs: none. An invalid file changes nothing (LLFR-00116).
        """
        try:
            envelope_filter = read_envelope_filter(path_str)[0]
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        if not self.accepts_breakpoints(envelope_filter.breakpoint_dict):
            return
        # LLFR-00048: the chosen index may lack a variable of this filter.
        missing_list = self.missing_variables(envelope_filter)
        self.use_filter(envelope_filter, path_str)
        if missing_list and not self.ask_removal(missing_list):
            self.index = None
            self.index_path_str = ""
            self.refresh()

    def save_filter(self) -> bool:
        """Save the filter in the file that the user chooses.

        Inputs: none.
        Outputs: True when it was saved.
        """
        reason_str = reason_not_to_save(self.envelope_filter)
        if reason_str:
            self.view.show_problem("The filter can't be saved yet",
                                   reason_str)
            return False
        # LLFR-00080, LLFR-00081, LLFR-00093: the name of the file.
        path_str = ask_prefixed_path(
            self.view.ask_filter_to_save(self.filter_path_str),
            ENVELOPE_PREFIX_STR, self.view.ask_replacement)
        if not path_str:
            return False
        try:
            write_envelope_filter(path_str, self.envelope_filter)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.use_filter(self.envelope_filter, path_str)
        self.file_saved(path_str)
        return True

    # The index

    def missing_variables(self, envelope_filter: EnvelopeFilter,
                          index=None) -> list:
        """List the variables of a filter that an index lacks.

        Inputs:
            envelope_filter: the filter.
            index: the index, or None for the chosen one.
        Outputs: the names (LLFR-00048); empty without an index.
        """
        index = index or self.index
        if index is None:
            return []
        return [name_str for name_str in envelope_filter.variables()
                if name_str not in index.variable_list]

    def choose_index(self) -> None:
        """Let the user choose the index of the variables.

        Inputs: none.
        Outputs: none. The filter stays as it is (LLFR-00047), unless the
            user removes the variables that the index lacks (LLFR-00048).
        """
        path_str = self.view.ask_index()
        if not path_str:
            return
        try:
            index = read_index(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        missing_list = self.missing_variables(self.envelope_filter, index)
        if missing_list and not self.ask_removal(missing_list):
            return
        self.index = index
        self.index_path_str = path_str
        self.refresh()

    def ask_removal(self, name_list: list) -> bool:
        """Ask to refuse the index or to remove variables (LLFR-00048).

        Inputs:
            name_list: the variables of the filter that the index lacks.
        Outputs: True when the user removed them from the filter, False
            when the index is refused.
        """
        breakpoint_dict = self.envelope_filter.breakpoint_dict
        if not self.accepts_breakpoints(
                {name_str: value_list
                 for name_str, value_list in breakpoint_dict.items()
                 if name_str not in name_list}):
            return False
        question_str = ("The index doesn't have these variables of the "
                        f"envelope filter: {', '.join(name_list)}.\n\nRemove "
                        "them from the filter, or refuse the index?")
        clears_b = any(name_str in breakpoint_dict for name_str in name_list)
        if clears_b and self.has_contents():
            question_str += ("\n\nRemoving a configuration variable clears "
                             "all the limits and removes all the images.")
        if not self.view.confirm("The index lacks variables", question_str,
                                 "Remove from the filter"):
            return False
        self.envelope_filter.set_envelope_variables(
            [name_str for name_str in self.envelope_filter.envelope_list
             if name_str not in name_list])
        if clears_b:
            self.envelope_filter.set_configuration_variables(
                [name_str for name_str in breakpoint_dict
                 if name_str not in name_list])
        self.refresh()
        return True

    # The variables

    def add_configuration_variables(self, name_list: list) -> None:
        """Add variables to the configuration list (LLFR-00049).

        Inputs:
            name_list: available variables.
        Outputs: none.
        """
        self.change_configuration_variables(
            [*self.envelope_filter.breakpoint_dict, *name_list])

    def remove_configuration_variables(self, name_list: list) -> None:
        """Remove variables from the configuration list (LLFR-00049).

        Inputs:
            name_list: configuration variables.
        Outputs: none.
        """
        self.change_configuration_variables(
            [name_str for name_str in self.envelope_filter.breakpoint_dict
             if name_str not in name_list])

    def change_configuration_variables(self, name_list: list) -> None:
        """Change the configuration variables after a confirmation.

        Inputs:
            name_list: the new list.
        Outputs: none. The limits become empty (LLFR-00071), or nothing
            changes when the user doesn't confirm (LLFR-00072).
        """
        if name_list == list(self.envelope_filter.breakpoint_dict):
            return
        # LLFR-00136: a variable without breakpoints hides the number.
        breakpoint_dict = self.envelope_filter.breakpoint_dict
        if not self.accepts_breakpoints(
                {name_str: breakpoint_dict.get(name_str, [])
                 for name_str in name_list}):
            return
        changed_filter = self.envelope_filter.copy()
        changed_filter.set_configuration_variables(name_list)
        if (self.has_contents() and not self.view.confirm(
                "Clear the limits?",
                "Changing the configuration variables clears the limits of "
                "all the configurations and removes their images.",
                "Change and clear")):
            return
        self.envelope_filter = changed_filter
        self.refresh()

    def has_contents(self) -> bool:
        """Tell whether the configurations hold work (LLFR-00827).

        Inputs: none.
        Outputs: True when one of them has a limit or an image.
        """
        return (self.envelope_filter.has_limits()
                or bool(self.envelope_filter.image_dict))

    def set_envelope_variables(self, name_list: list) -> None:
        """Change the flight envelope variables.

        Inputs:
            name_list: the new list (LLFR-00064, LLFR-00065).
        Outputs: none.
        """
        self.envelope_filter.set_envelope_variables(name_list)
        self.refresh()

    def move_variables(self, name_list: list, target_str: str) -> None:
        """Move variables that were dropped on a list (LLFR-00153).

        Inputs:
            name_list: the variables.
            target_str: "configuration", "envelope" or "available".
        Outputs: none. A change of the configuration variables is
            confirmed as with the buttons (LLFR-00071, LLFR-00072).
        """
        configuration_list = [
            name_str for name_str in self.envelope_filter.breakpoint_dict
            if name_str not in name_list]
        envelope_list = [
            name_str for name_str in self.envelope_filter.envelope_list
            if name_str not in name_list]
        if target_str == "configuration":
            configuration_list += name_list
        elif target_str == "envelope":
            envelope_list += name_list
        # The question comes first, so a cancel changes neither list.
        old_filter = self.envelope_filter
        if configuration_list != list(old_filter.breakpoint_dict):
            self.change_configuration_variables(configuration_list)
            if self.envelope_filter is old_filter:
                return
        self.set_envelope_variables(envelope_list)

    def index_range(self, name_str: str) -> tuple:
        """Return the limits of a variable in the index (LLFR-00152).

        Inputs:
            name_str: the variable.
        Outputs: its minimum and maximum, or () without an index.
        """
        if self.index is None or name_str not in self.index.variable_list:
            return ()
        return self.index.value_range(name_str)

    # The breakpoints

    def add_breakpoint(self, name_str: str, text_str: str) -> bool:
        """Add a breakpoint that the user typed (LLFR-00051).

        Inputs:
            name_str: the configuration variable.
            text_str: the text.
        Outputs: True when it was added or was already there. A text that
            isn't a finite number is refused (LLFR-00052).
        """
        value_f = number_from_text(text_str)
        if value_f is None:
            self.view.show_problem(
                "Invalid breakpoint", f"\"{text_str}\" isn't a finite "
                "number. Use a dot for the decimals, as in 2.5.")
            return False
        value_list = self.envelope_filter.breakpoint_dict[name_str]
        return self.change_breakpoints(name_str, [*value_list, value_f])

    def remove_breakpoints(self, name_str: str, value_list: list) -> None:
        """Remove breakpoints after a confirmation (LLFR-00056).

        Inputs:
            name_str: the configuration variable.
            value_list: the breakpoints to remove.
        Outputs: none.
        """
        old_list = self.envelope_filter.breakpoint_dict[name_str]
        kept_list = [value_f for value_f in old_list
                     if value_f not in value_list]
        if kept_list == old_list:
            return
        if self.envelope_filter.limit_dict and not self.view.confirm(
                "Remove the breakpoint?",
                "The configurations that have it are deleted, with their "
                "limits and images.", "Remove"):
            return
        self.change_breakpoints(name_str, kept_list)

    def autofill_breakpoints(self, name_str: str) -> None:
        """Fill the breakpoints with the values of the index.

        Inputs:
            name_str: the configuration variable.
        Outputs: none. It does nothing without an index (LLFR-00062).
        """
        if self.index is None:
            return
        value_list = self.index.distinct_values(name_str)  # LLFR-00059
        old_list = self.envelope_filter.breakpoint_dict[name_str]
        # LLFR-00060: typed breakpoints are replaced only when confirmed.
        if old_list and old_list != value_list and not self.view.confirm(
                "Replace the breakpoints?",
                f"The breakpoints of {name_str} are replaced with its "
                f"{len(value_list)} different values in the index. The "
                "configurations with other values are deleted, with their "
                "limits and images.", "Replace"):
            return
        self.change_breakpoints(name_str, value_list)

    def change_breakpoints(self, name_str: str, value_list: list) -> bool:
        """Change the breakpoints of a variable, if they aren't too many.

        Inputs:
            name_str: the configuration variable.
            value_list: its new breakpoints.
        Outputs: True when they changed, False when they would form too
            many configurations (LLFR-00136).
        """
        if not self.accepts_breakpoints(
                {**self.envelope_filter.breakpoint_dict,
                 name_str: set(value_list)}):
            return False
        self.envelope_filter.set_breakpoints(name_str, value_list)
        self.refresh()
        return True

    def accepts_breakpoints(self, breakpoint_dict: dict) -> bool:
        """Refuse breakpoints that form too many configurations.

        Inputs:
            breakpoint_dict: from each configuration variable to its
                different breakpoints.
        Outputs: False, after a message with the number, when they are
            more than the most (LLFR-00136).
        """
        count_i = math.prod(map(len, breakpoint_dict.values()))
        if count_i <= MAXIMUM_CONFIGURATIONS_I:
            return True
        self.view.show_problem(
            "Too many configurations", "The breakpoints of "
            f"{', '.join(breakpoint_dict)} would form {count_i} "
            f"configurations. The most is {MAXIMUM_CONFIGURATIONS_I}.")
        return False

    # The limits

    def show_configuration(self, configuration_tuple: tuple) -> None:
        """Show the limits of another configuration (LLFR-00067).

        Inputs:
            configuration_tuple: the configuration chosen in the menu.
        Outputs: none.
        """
        self.configuration_tuple = configuration_tuple
        self.refresh()

    def set_limit(self, name_str: str, side_i: int, text_str: str) -> None:
        """Take the text of a limit box that the user left.

        Inputs:
            name_str: the flight envelope variable of the row.
            side_i: 0 for the "greater than or equal to" value and 1 for
                the "less than or equal to" value.
            text_str: the text; an empty one empties the limit.
        Outputs: none. The value is rounded (LLFR-00078). A text that
            isn't valid empties the box (LLFR-00070) and is reported
            (LLFR-00069).
        """
        value_f = number_from_text(text_str, accepts_infinite_b=True)
        row_dict = self.envelope_filter.limit_dict[self.configuration_tuple]
        limit_list = list(row_dict[name_str])
        limit_list[side_i] = value_f
        row_dict[name_str] = tuple(limit_list)
        self.refresh()
        if value_f is None and text_str.strip():
            self.view.show_problem(
                "Invalid limit", f"\"{text_str}\" isn't a valid value for "
                f"{name_str}. Type a number, with a dot for the decimals, "
                "Inf or -Inf.")

    def pass_all(self) -> None:
        """Pass all the models of the configuration (LLFR-00073).

        Inputs: none.
        Outputs: none.
        """
        self.fill(PASS_LIMITS_TUPLE)

    def block_all(self) -> None:
        """Block all the models of the configuration (LLFR-00074).

        Inputs: none.
        Outputs: none.
        """
        self.fill(BLOCK_LIMITS_TUPLE)

    def fill(self, limits_tuple: tuple) -> None:
        """Fill every row of the configuration shown.

        Inputs:
            limits_tuple: the two limits (LLFR-00073, LLFR-00074).
        Outputs: none.
        """
        if self.configuration_tuple is not None:
            self.envelope_filter.fill(self.configuration_tuple, limits_tuple)
            self.refresh()

    def set_row_filter(self, name_str: str, is_on_b: bool) -> None:
        """Turn the filter of a row on or off.

        Inputs:
            name_str: the flight envelope variable of the row.
            is_on_b: False to pass every value (LLFR-00075), True to
                empty the limits again (LLFR-00076).
        Outputs: none.
        """
        self.envelope_filter.limit_dict[self.configuration_tuple][
            name_str] = EMPTY_LIMITS_TUPLE if is_on_b else PASS_LIMITS_TUPLE
        self.refresh()

    def copy_limits(self) -> None:
        """Take the limits of another configuration (LLFR-00077).

        Inputs: none.
        Outputs: none. Only the configuration shown changes.
        """
        if self.configuration_tuple is None:
            return
        other_list = [other_tuple
                      for other_tuple in self.envelope_filter.limit_dict
                      if other_tuple != self.configuration_tuple]
        position_i = self.view.ask_copy_source(
            self.envelope_filter.text_of(self.configuration_tuple),
            [self.envelope_filter.text_of(other_tuple)
             for other_tuple in other_list])
        if position_i is not None:
            self.envelope_filter.copy_limits(other_list[position_i],
                                             self.configuration_tuple)
            self.refresh()

    # The envelope images

    def choose_image(self, configuration_tuple: tuple,
                     place_i: int) -> None:
        """Let the user choose an image (HLFR-00258, LLFR-00824).

        Inputs:
            configuration_tuple: the configuration.
            place_i: the place of the image, from 0.
        Outputs: none. An image that takes the place of another keeps its
            variables. A file that plat can't draw changes nothing
            (LLFR-00840).
        """
        path_str = self.view.ask_image()
        if not path_str:
            return
        try:
            image = read_image(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        old_image = self.envelope_filter.images_of(
            configuration_tuple)[place_i]
        if old_image is not None:
            for side_i, name_str in enumerate(old_image.variable_tuple):
                image = image.with_variable(side_i, name_str)
        self.envelope_filter.set_image(configuration_tuple, place_i, image)
        self.refresh()

    def remove_image(self, configuration_tuple: tuple,
                     place_i: int) -> None:
        """Remove an image with its variables (LLFR-00825).

        Inputs:
            configuration_tuple, place_i: see choose_image.
        Outputs: none.
        """
        self.envelope_filter.set_image(configuration_tuple, place_i, None)
        self.refresh()

    def can_choose_variable(self) -> bool:
        """Ask for an index before a variable is chosen (LLFR-00826).

        Inputs: none.
        Outputs: False, after a message, while no index is chosen.
        """
        if self.index is None:
            self.view.show_problem(
                "Choose an index first",
                "The variables of the axes are those of the index.")
        return self.index is not None

    def set_image_variable(self, configuration_tuple: tuple, place_i: int,
                           side_i: int, name_str: str) -> None:
        """Choose the variable of an axis of an image (LLFR-00823).

        Inputs:
            configuration_tuple, place_i: see choose_image.
            side_i: 0 for the x-axis, 1 for the y-axis.
            name_str: a variable of the index.
        Outputs: none.
        """
        image = self.envelope_filter.images_of(configuration_tuple)[place_i]
        self.envelope_filter.set_image(
            configuration_tuple, place_i,
            image.with_variable(side_i, name_str))
        self.refresh()

    def reason_not_to_preview(self, image_list: list) -> str:
        """Say why images can't be previewed yet (LLFR-00836).

        Inputs:
            image_list: the EnvelopeImage objects of a configuration.
        Outputs: a text for the user, or "" when they can.
        """
        if self.index is None:
            return "Choose the index whose linear models are shown."
        without_list = [image.name_str for image in image_list
                        if not all(image.variable_tuple)]
        if without_list:
            return ("Choose the variables of the x-axis and of the y-axis "
                    f"of: {', '.join(without_list)}.")
        name_list = [*self.envelope_filter.breakpoint_dict, *(
            name_str for image in image_list
            for name_str in image.variable_tuple)]
        missing_list = [name_str for name_str in dict.fromkeys(name_list)
                        if name_str not in self.index.variable_list]
        if missing_list:
            return ("The chosen index doesn't have these variables: "
                    f"{', '.join(missing_list)}.")
        return ""

    def preview_images(self, configuration_tuple: tuple) -> None:
        """Show the images with the linear models (HLFR-00261).

        Inputs:
            configuration_tuple: the configuration, which has an image.
        Outputs: none. The filter keeps the images without the points
            (LLFR-00833).
        """
        image_list = [image for image in self.envelope_filter.images_of(
            configuration_tuple) if image is not None]
        reason_str = self.reason_not_to_preview(image_list)
        if reason_str:
            self.view.show_problem("The images can't be previewed yet",
                                   reason_str)
            return
        # LLFR-00837: only the models of this configuration.
        model_list = models_of(
            self.index, list(self.envelope_filter.breakpoint_dict),
            configuration_tuple)
        preview_list = []
        for image in image_list:
            try:
                preview_list.append(preview_image(image, self.index,
                                                  model_list))
            except FileProblem as error:
                self.view.show_file_problem(image.name_str,
                                            reason_of(error))
                return
        self.view.show_preview(
            f"Preview of {self.envelope_filter.text_of(configuration_tuple)}",
            preview_list)
