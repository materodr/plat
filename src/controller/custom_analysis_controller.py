"""Controller of the custom analysis and criteria definition window.

It never imports Qt (COR-00010): the view is any object with the
functions that CustomAnalysisController lists.
"""

import dataclasses
import os

from controller.index_controller import ask_prefixed_path
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR)
from model.analysis import CUSTOMIZABLE_TUPLE, AnalysisDefinition
from model.criteria import (
    DAMPING_STR, GROUP_TUPLE, limit_from_text, new_criteria)
from model.custom_analysis import (
    CUSTOM_PREFIX_STR, CustomContent, content_problems, custom_name,
    custom_text, frequency_from_text, read_custom_file, with_new_prefix,
    write_custom_file)
from model.files import FileProblem, reason_of

# LLFR-00536: the field of each frequency box, from left to right.
FREQUENCY_FIELD_TUPLE = ("minimum_rads", "maximum_rads")
# LLFR-00608: the fields of the boxes and of the menus of the criteria.
LIMIT_FIELD_TUPLE = ("satisfactory_f", "unacceptable_f")
RESULT_FIELD_TUPLE = ("nan_result_str", "infinite_result_str")


class CustomAnalysisController:
    """Create and edit custom analyses and criteria (HLFR-00173).

    Inputs:
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_custom_to_edit() and ask_custom_to_save(path_str) -> a
            path;
            ask_replacement(path_str) -> a bool;
            ask_unsaved_custom() -> an answer of session_controller;
            show_problem(title_str, text_str) -> none;
            show_file_problem(path_str, reason_str) -> none;
            show_custom_analyses(controller) -> none.
        file_saved: a function of the path of each file that is saved.

    Attributes:
        definition_list: the AnalysisDefinition of each row of the table.
        key_list: a number for each of them, which stays the same when
            its name changes (LLFR-00616).
        criteria_dict: the Criterion objects of each analysis, by a name
            of GROUP_TUPLE or by a number of key_list.
        saved_content: the CustomContent last saved or opened.
        custom_path_str: the path of their file, or "".
    """

    def __init__(self, view, file_saved) -> None:
        """Start without custom analyses (LLFR-00542).

        Inputs:
            view, file_saved: see the class.
        Outputs: none.
        """
        self.view = view
        self.file_saved = file_saved
        self.definition_list = []
        self.key_list = []
        self.next_key_i = 0
        self.criteria_dict = {}
        self.saved_content = CustomContent()
        self.custom_path_str = ""

    def refresh(self) -> None:
        """Show the tables after a change (LLFR-00534, LLFR-00606).

        Inputs: none.
        Outputs: none.
        """
        self.view.show_custom_analyses(self)

    def content(self) -> CustomContent:
        """Return what the file would hold now (HLFR-00174, HLFR-00186).

        Inputs: none.
        Outputs: the custom analyses, and the criteria under the names
            that their analyses have now (LLFR-00616).
        """
        return CustomContent(tuple(self.definition_list), tuple(
            dataclasses.replace(criterion, analysis_name_str=name_str)
            for key, name_str in self.named_analyses()
            for criterion in self.criteria_dict.get(key, ())))

    # The file

    def may_leave(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00542).

        Inputs: none.
        Outputs: True when the custom analyses can be left.
        """
        if self.content() == self.saved_content:
            return True
        answer_str = self.view.ask_unsaved_custom()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_file()
        return answer_str == DISCARD_ANSWER_STR

    def use_content(self, content: CustomContent, path_str: str) -> None:
        """Take what a file holds, without unsaved changes (LLFR-00542).

        Inputs:
            content: the custom analyses and the criteria.
            path_str: the path of their file, or "" for a new one.
        Outputs: none.
        """
        self.definition_list = []
        self.key_list = []
        self.add_definitions(content.definition_tuple)
        key_dict = {definition.name_str: key_i for definition, key_i
                    in zip(self.definition_list, self.key_list)}
        self.criteria_dict = {}
        for criterion in content.criterion_tuple:
            name_str = criterion.analysis_name_str
            self.criteria_dict.setdefault(
                key_dict.get(name_str, name_str), []).append(criterion)
        # The order of a file made by another program doesn't matter.
        self.saved_content = self.content()
        self.custom_path_str = path_str
        self.refresh()

    def new_file(self) -> None:
        """Start an empty table (LLFR-00542).

        Inputs: none.
        Outputs: none.
        """
        if self.may_leave():
            self.use_content(CustomContent(), "")

    def open_file(self) -> None:
        """Open a custom analysis file to edit it (HLFR-00173).

        Inputs: none.
        Outputs: none. An invalid file changes nothing (LLFR-00541).
        """
        if not self.may_leave():
            return
        path_str = self.view.ask_custom_to_edit()
        if path_str:
            self.read_file(path_str)

    def open_path(self, path_str: str) -> None:
        """Open the file whose name was clicked (LLFR-00576).

        Inputs:
            path_str: the path of the file.
        Outputs: none. The one that is already open keeps its changes.
        """
        if self.custom_path_str and (
                os.path.realpath(path_str)
                == os.path.realpath(self.custom_path_str)):
            return
        if self.may_leave():
            self.read_file(path_str)

    def read_file(self, path_str: str) -> None:
        """Show the custom analyses of a file (LLFR-00541).

        Inputs:
            path_str: the path of the file.
        Outputs: none. An invalid file changes nothing.
        """
        try:
            content = read_custom_file(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.use_content(content, path_str)

    def save_file(self) -> bool:
        """Save everything in the file that the user chooses (LLFR-00574).

        Inputs: none.
        Outputs: True when they were saved.
        """
        # LLFR-00539: what the file can't hold is told first.
        content = self.content()
        problem_list = content_problems(content)
        if problem_list:
            self.view.show_problem("The file can't be saved yet",
                                   "\n".join(problem_list))
            return False
        # LLFR-00560, LLFR-00561: the name of the file.
        chosen_str = self.view.ask_custom_to_save(self.custom_path_str)
        path_str = with_new_prefix(chosen_str)
        if path_str != chosen_str:
            # LLFR-00600: the dialog asked about another name.
            if (os.path.exists(path_str)
                    and not self.view.ask_replacement(path_str)):
                return False
        else:
            path_str = ask_prefixed_path(chosen_str, CUSTOM_PREFIX_STR,
                                         self.view.ask_replacement)
        if not path_str:
            return False
        try:
            write_custom_file(path_str, content)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.saved_content = content
        self.custom_path_str = path_str
        self.refresh()
        # LLFR-00562: the analysis panel may use this file.
        self.file_saved(path_str)
        return True

    # The table

    def add_analyses(self, name_list: list) -> None:
        """Add analyses at the end of the table (LLFR-00534).

        Inputs:
            name_list: the names of the original analyses.
        Outputs: none. They start without limits (LLFR-00535).
        """
        self.add_definitions([
            AnalysisDefinition(name_str, name_str) for name_str in name_list
            if name_str in CUSTOMIZABLE_TUPLE])
        self.refresh()

    def add_definitions(self, definition_list: list) -> None:
        """Give a number to each new custom analysis (LLFR-00616).

        Inputs:
            definition_list: the AnalysisDefinition objects.
        Outputs: none.
        """
        for definition in definition_list:
            self.definition_list.append(definition)
            self.key_list.append(self.next_key_i)
            self.next_key_i += 1

    def remove_analyses(self, row_list: list) -> None:
        """Remove rows of the table (LLFR-00563).

        Inputs:
            row_list: their positions.
        Outputs: none. Their criteria go with them (LLFR-00615).
        """
        for row_i in row_list:
            self.criteria_dict.pop(self.key_list[row_i], None)
        self.key_list = [key_i for row_i, key_i in enumerate(self.key_list)
                         if row_i not in row_list]
        self.definition_list = [
            definition for row_i, definition
            in enumerate(self.definition_list) if row_i not in row_list]
        self.refresh()

    def change_row(self, row_i: int, **change_dict) -> None:
        """Change one custom analysis (LLFR-00536, LLFR-00537).

        Inputs:
            row_i: its position.
            change_dict: the new value of each changed field.
        Outputs: none.
        """
        self.definition_list[row_i] = dataclasses.replace(
            self.definition_list[row_i], **change_dict)
        self.refresh()

    def set_text(self, row_i: int, text_str: str) -> None:
        """Complete the name of a custom analysis (LLFR-00537).

        Inputs:
            row_i: its position.
            text_str: what the user wrote.
        Outputs: none.
        """
        self.change_row(row_i, name_str=custom_name(
            self.definition_list[row_i].original_name_str, text_str))

    def set_frequency(self, row_i: int, side_i: int, text_str: str) -> None:
        """Change a limit of a custom analysis (LLFR-00536).

        Inputs:
            row_i: its position.
            side_i: 0 for the smallest frequency and 1 for the largest.
            text_str: what the user wrote.
        Outputs: none. A text that isn't valid leaves the limit as it was.
        """
        value_rads = frequency_from_text(text_str)
        if value_rads is None:
            self.refresh()
            self.view.show_problem(
                "The frequency isn't valid",
                f"\"{text_str}\" isn't a frequency in rad/s. Write zero, a "
                "positive number or Inf.")
            return
        self.change_row(row_i, **{FREQUENCY_FIELD_TUPLE[side_i]: value_rads})

    # The criteria

    def named_analyses(self) -> list:
        """List the analyses that can have criteria (LLFR-00604).

        Inputs: none.
        Outputs: tuples (key of criteria_dict, name), the original ones
            first. A custom analysis needs a name of its own.
        """
        return [(name_str, name_str) for name_str in GROUP_TUPLE] + [
            (key_i, definition.name_str) for key_i, definition
            in zip(self.key_list, self.definition_list)
            if custom_text(definition) or key_i in self.criteria_dict]

    def available_criteria(self) -> list:
        """List the analyses without criteria (LLFR-00604).

        Inputs: none.
        Outputs: tuples, as named_analyses gives them.
        """
        return [name_tuple for name_tuple in self.named_analyses()
                if name_tuple[0] not in self.criteria_dict]

    def add_criteria(self, key_list: list) -> None:
        """Add the criteria of analyses, without values (LLFR-00605).

        Inputs:
            key_list: their keys.
        Outputs: none.
        """
        original_dict = {
            key_i: definition.original_name_str for key_i, definition
            in zip(self.key_list, self.definition_list)}
        name_dict = dict(self.available_criteria())
        for key in key_list:
            self.criteria_dict[key] = new_criteria(
                name_dict[key], original_dict.get(key, ""))
        self.refresh()

    def remove_criteria(self, key_list: list) -> None:
        """Remove the criteria of analyses (LLFR-00607).

        Inputs:
            key_list: their keys.
        Outputs: none.
        """
        for key in key_list:
            del self.criteria_dict[key]
        self.refresh()

    def change_criterion(self, key, kpi_str: str, **change_dict) -> None:
        """Change the criteria of one KPI (HLFR-00190, LLFR-00609).

        Inputs:
            key: its analysis.
            kpi_str: its name.
            change_dict: the new value of each changed field.
        Outputs: none.
        """
        self.criteria_dict[key] = [
            dataclasses.replace(criterion, **change_dict)
            if criterion.kpi_str == kpi_str else criterion
            for criterion in self.criteria_dict[key]]
        self.refresh()

    def set_limit(self, key, kpi_str: str, side_i: int, text_str: str
                  ) -> None:
        """Change a value of a KPI (LLFR-00609).

        Inputs:
            key, kpi_str: see change_criterion.
            side_i: 0 for the satisfactory and 1 for the unacceptable one.
            text_str: what the user wrote.
        Outputs: none. A text that isn't valid leaves the value as it was.
        """
        value_f = limit_from_text(text_str, kpi_str)
        if value_f is None and text_str.strip():
            self.refresh()
            kind_str = ("a number" if kpi_str == DAMPING_STR
                        else "zero or a positive number")
            self.view.show_problem(
                "The value isn't valid",
                f"\"{text_str}\" isn't valid for the {kpi_str}. Write "
                f"{kind_str}.")
            return
        self.change_criterion(key, kpi_str,
                              **{LIMIT_FIELD_TUPLE[side_i]: value_f})

    def set_skipped(self, key, kpi_str: str, is_skipped_b: bool) -> None:
        """Skip the criteria of a KPI, or use them again (HLFR-00203).

        Inputs:
            key, kpi_str: see change_criterion.
            is_skipped_b: True to skip them. Their values stay
                (LLFR-00639).
        Outputs: none.
        """
        self.change_criterion(key, kpi_str, is_skipped_b=is_skipped_b)

    def set_result(self, key, kpi_str: str, side_i: int, result_str: str
                   ) -> None:
        """Choose the result of a NaN or an infinite value (HLFR-00191).

        Inputs:
            key, kpi_str: see change_criterion.
            side_i: 0 for NaN and 1 for infinite (LLFR-00613, LLFR-00614).
            result_str: a name of RESULT_TUPLE.
        Outputs: none.
        """
        self.change_criterion(key, kpi_str,
                              **{RESULT_FIELD_TUPLE[side_i]: result_str})
