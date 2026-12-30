"""Tests of the windows that open with the files in use (HLFR-00242)."""

import dataclasses
import os
import shutil
from unittest import mock

from tests.mat_samples import write_sample_filter
from tests.support import covers, requires_qt
from tests.view.test_creation_windows import CreationWindowTest

from model.analysis import AnalysisDefinition
from model.custom_analysis import CustomContent, write_custom_file
from model.session import DocumentationChoice, FilterChoice
from model.table_definition import write_definition


@requires_qt
class FilesInUseTest(CreationWindowTest):
    """Click the buttons of the top panel."""

    def setUp(self) -> None:
        """Write two files of each kind.

        Inputs: none.
        Outputs: none.
        """
        super().setUp()
        self.path_dict = {}
        for word_str, prefix_str in (
                ("filter", "EnvFilter_"),
                ("custom", "CustomAnalysisAndCriteria_"),
                ("table", "SummaryTableDefinition_")):
            for end_str in "ab":
                path_str = os.path.join(self.root_str,
                                        f"{prefix_str}{end_str}.mat")
                self.path_dict[word_str + end_str] = path_str
                if word_str == "filter":
                    write_sample_filter(path_str, [0.0], (0.0, 1.0))
                elif word_str == "custom":
                    write_custom_file(path_str, CustomContent(
                        (AnalysisDefinition(f"Bode {end_str}", "Bode"),)))
                else:
                    write_definition(path_str, [end_str])
        self.dialogs = self.app.session_controller.view
        self.dialogs.ask_file_in_use = mock.Mock(return_value="")

    def choose(self, **path_dict) -> None:
        """Choose files in the panels.

        Inputs:
            path_dict: the paths of the panels.
        Outputs: none.
        """
        controller = self.app.session_controller
        controller.session = dataclasses.replace(
            controller.session,
            choice=FilterChoice("", "", path_dict.get("filtering", "")),
            custom_path_str=path_dict.get("analysis", ""),
            documentation=DocumentationChoice(
                sub_filter_path_str=path_dict.get("sub_filter", ""),
                definition_path_str=path_dict.get("definition", ""),
                criteria_path_str=path_dict.get("criteria", "")))

    def click(self, word_str: str) -> tuple:
        """Click a button while its window is closed.

        Inputs:
            word_str: "filter", "custom" or "table".
        Outputs: a tuple (the window or None, the path of its file).
        """
        button_str, window_str, field_str = {
            "filter": ("envelope_filter_button", "envelope_window",
                       "filter_path_str"),
            "custom": ("custom_analysis_button", "custom_window",
                       "custom_path_str"),
            "table": ("summary_table_button", "definition_window",
                      "definition_path_str")}[word_str]
        getattr(self.app.main_window.top_panel, button_str).click()
        window = getattr(self.app, window_str)
        if window is None or not window.isVisible():
            return None, ""
        return window, getattr(window.controller, field_str)

    @covers("HLFR-00242", "LLFR-00753")
    def test_one_file_or_none(self) -> None:
        """The file of any panel opens, and without one the window is empty.

        Inputs: none.
        Outputs: none.
        """
        for word_str, panel_tuple in (
                ("filter", ("filtering", "sub_filter")),
                ("custom", ("analysis", "criteria")),
                ("table", ("definition",))):
            path_str = self.path_dict[word_str + "a"]
            for field_dict, expected_str in (
                    ({}, ""),
                    *(({panel_str: path_str}, path_str)
                      for panel_str in panel_tuple),
                    (dict.fromkeys(panel_tuple, path_str), path_str)):
                with self.subTest(word_str=word_str, field_dict=field_dict):
                    self.choose(**field_dict)
                    window, found_str = self.click(word_str)
                    self.assertEqual(found_str, expected_str)
                    window.close()
                    self.assertFalse(window.isVisible())
        self.dialogs.ask_file_in_use.assert_not_called()

    @covers("HLFR-00243", "LLFR-00757")
    def test_two_files(self) -> None:
        """The user chooses, and a cancel opens nothing.

        Inputs: none.
        Outputs: none.
        """
        for word_str, first_str, second_str in (
                ("filter", "filtering", "sub_filter"),
                ("custom", "analysis", "criteria")):
            path_list = [self.path_dict[word_str + end_str]
                         for end_str in "ab"]
            self.choose(**dict(zip((first_str, second_str), path_list)))
            self.dialogs.ask_file_in_use.return_value = ""
            self.assertIsNone(self.click(word_str)[0])
            for path_str in path_list:
                self.dialogs.ask_file_in_use.return_value = path_str
                window, found_str = self.click(word_str)
                self.assertEqual(found_str, path_str)
                window.close()
            self.assertEqual(
                [path_str for _, path_str
                 in self.dialogs.ask_file_in_use.call_args.args[1]],
                path_list)

    @covers("LLFR-00754")
    def test_a_window_that_is_open(self) -> None:
        """It keeps what it has, without a question.

        Inputs: none.
        Outputs: none.
        """
        window = self.click("table")[0]
        window.controller.variable_list = ["new"]
        self.choose(definition=self.path_dict["tablea"])
        self.assertEqual(self.click("table"), (window, ""))
        self.assertEqual(window.controller.variable_list, ["new"])
        window.close_without_question()

    @covers("LLFR-00755", "LLFR-00770")
    def test_a_file_that_is_gone(self) -> None:
        """A message says why, and the window is empty.

        Inputs: none.
        Outputs: none.
        """
        from view.file_dialogs import FileDialogs
        for word_str, panel_str in (("filter", "filtering"),
                                    ("custom", "analysis"),
                                    ("table", "definition")):
            path_str = self.path_dict[word_str + "a"]
            self.choose(**{panel_str: path_str})
            os.remove(path_str)
            with mock.patch.object(FileDialogs,
                                   "show_file_problem") as show_problem:
                window, found_str = self.click(word_str)
            self.assertEqual(show_problem.call_args.args[0], path_str)
            self.assertEqual(found_str, "")
            window.close()

    @covers("LLFR-00756")
    def test_the_question(self) -> None:
        """It names the files and their panels, or their paths.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox

        from view.session_dialogs import SessionDialogs
        dialogs = SessionDialogs(self.app.main_window)
        same_str = os.path.join(self.root_str, "x", "EnvFilter_a.mat")
        os.mkdir(os.path.dirname(same_str))
        shutil.copy(self.path_dict["filtera"], same_str)
        for other_str, has_paths_b in ((self.path_dict["filterb"], False),
                                       (same_str, True)):
            path_list = [self.path_dict["filtera"], other_str]
            for place_i, answer_str in enumerate([*path_list, ""]):
                text_list = []

                def answer(box, button_i=place_i, found_list=text_list):
                    """Click a button of the question.

                    Inputs:
                        box: the question.
                        button_i: the place of the button.
                        found_list: receives the text.
                    Outputs: 0.
                    """
                    found_list.append(box.informativeText())
                    button_dict = {button.text().replace("&", ""): button
                                   for button in box.buttons()}
                    button_dict[("Filtering panel", "Documentation panel",
                                 "Cancel")[button_i]].click()
                    return 0

                with mock.patch.object(QMessageBox, "exec", answer):
                    self.assertEqual(dialogs.ask_file_in_use(
                        "envelope filter",
                        list(zip(("Filtering", "Documentation"),
                                 path_list))), answer_str)
                line_list = text_list[0].split("\n")
                name_list = (path_list if has_paths_b else
                             [os.path.basename(path_str)
                              for path_str in path_list])
                self.assertEqual(line_list, [
                    f"Filtering panel: {name_list[0]}",
                    f"Documentation panel: {name_list[1]}"])
