"""Tests of the execute panel (HLFR-00092 to HLFR-00099)."""

import dataclasses
import os
import tempfile
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt

from model.analysis import AnalysisElement
from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR, CaseProgress)
from model.session import ExecutionOptions, FilterChoice, Session

FILTERED_CHOICE = FilterChoice("/x/models", "/x/Index_a.mat",
                               "/x/EnvFilter_b.mat", ("flap0", "flap10"))
PLAIN_CHOICE = FilterChoice("/x/models")
ANALYSIS_TUPLE = (AnalysisElement("/x/a.m", "BL", "Bode"),
                  AnalysisElement("/x/a.m", "BL", "Nichols"))


@requires_qt
class ExecutePanelTest(unittest.TestCase):
    """Use the panel in the window of the app."""

    def setUp(self) -> None:
        """Show the window of the app.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        import app
        self.app = app.App()
        self.window = self.app.main_window
        self.panel = self.window.execute_panel
        self.session_controller = self.app.session_controller
        self.session_controller.view = mock.Mock()
        self.controller = self.app.execution_controller
        self.window.show()
        self.application.processEvents()
        self.addCleanup(self.close_window)

    def close_window(self) -> None:
        """Close the window without questions.

        Inputs: none.
        Outputs: none.
        """
        self.window.may_close = None
        self.window.close()

    def use_sets(self, filter_set_tuple: tuple,
                 analysis_set_tuple: tuple = ANALYSIS_TUPLE) -> None:
        """Change the sets as the other panels do.

        Inputs:
            filter_set_tuple, analysis_set_tuple: the new sets.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session,
            filter_set_tuple=filter_set_tuple,
            analysis_set_tuple=analysis_set_tuple))
        self.application.processEvents()

    def add_sets(self, filter_set_tuple: tuple,
                 analysis_set_tuple: tuple = ANALYSIS_TUPLE) -> None:
        """Change the sets and click the add button.

        Inputs:
            filter_set_tuple, analysis_set_tuple: the new sets.
        Outputs: none.
        """
        self.use_sets(filter_set_tuple, analysis_set_tuple)
        self.panel.add_button.click()
        self.application.processEvents()

    def click(self, item, modifier=None, button=None) -> None:
        """Click a line of the execution batch.

        Inputs:
            item: the line.
            modifier, button: those of Qt, or None for a plain click.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        tree = self.panel.case_tree
        QTest.mouseClick(
            tree.viewport(), button or Qt.MouseButton.LeftButton,
            modifier or Qt.KeyboardModifier.NoModifier,
            tree.visualItemRect(item).center())

    def row_color(self, item) -> str:
        """Return the background color at the right end of a row.

        Inputs:
            item: a row of the execution batch.
        Outputs: the name of the color.
        """
        tree = self.panel.case_tree
        image = tree.viewport().grab().toImage()
        ratio_f = image.devicePixelRatio()
        return image.pixelColor(
            int((tree.viewport().width() - 12) * ratio_f),
            int(tree.visualItemRect(item).center().y() * ratio_f)).name()

    @covers("LLFR-00256", "LLFR-00257", "LLFR-00258", "LLFR-00259",
            "LLFR-00261", "LLFR-00262", "LLFR-00389")
    def test_the_blocks_at_the_start(self) -> None:
        """Title, output folder, options and cases, with lines.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtWidgets import QFrame
        panel = self.panel
        self.assertEqual(panel.title_label.text(), "Execute")
        line_list = panel.findChildren(QFrame, "thin_line")
        box_list = [*panel.option_box_dict.values(), panel.reuse_box]
        widget_list = [panel.title_label, panel.folder_button, line_list[0],
                       *box_list, line_list[1], panel.case_stack]
        y_list = [widget.mapTo(panel, QPoint(0, 0)).y()
                  for widget in widget_list]
        self.assertEqual(len(line_list), 2)
        self.assertEqual(y_list, sorted(y_list))
        for box, word_str in zip(box_list, ("PNG", "data", "Reuse")):
            self.assertIn(word_str, box.text())
            self.assertEqual(box.isChecked(), word_str == "PNG")
        self.assertEqual(len(box_list), 3)
        left_i = panel.title_label.x()
        for widget in (panel.folder_button, *box_list):
            self.assertEqual(widget.x(), left_i)
            # macOS would move only the tick boxes.
            if widget in box_list:
                self.assertTrue(widget.testAttribute(
                    Qt.WidgetAttribute.WA_LayoutUsesWidgetRect))
        self.assertEqual(panel.folder_button.text(), "")
        self.assertIn("Output folder", panel.folder_button.toolTip())
        self.assertIn("No output folder", panel.folder_label.full_text_str)

    @covers("LLFR-00258", "LLFR-00260", "LLFR-00262", "LLFR-00273")
    def test_the_user_chooses_the_folder_and_the_options(self) -> None:
        """A click on each part changes the session, and it is shown.

        Inputs: none.
        Outputs: none.
        """
        self.controller.view.ask_folder = mock.Mock(
            return_value="/x/results")
        self.panel.folder_button.click()
        self.assertEqual(self.panel.folder_label.full_text_str, "results")
        self.assertEqual(self.panel.folder_label.toolTip(), "/x/results")
        for box in self.panel.option_box_dict.values():
            box.click()
        self.assertEqual(self.session_controller.session.options,
                         ExecutionOptions(False, True))
        self.session_controller.change_session(Session())
        self.assertEqual([box.isChecked() for box
                          in self.panel.option_box_dict.values()],
                         [True, False])

    @covers("LLFR-00510", "LLFR-00512", "LLFR-00265", "LLFR-00269",
            "LLFR-00270", "LLFR-00684", "LLFR-00685")
    def test_the_rows_of_the_cases(self) -> None:
        """Each one names its models and has all the analyses below it.

        Inputs: none.
        Outputs: none.
        """
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        self.assertIs(self.panel.case_stack.currentWidget(), tree)
        item_list = [tree.topLevelItem(row_i)
                     for row_i in range(tree.topLevelItemCount())]
        self.assertEqual([item.text(0) for item in item_list],
                         ["a, EnvFilter_b, flap0", "a, EnvFilter_b, flap10",
                          "a, models"])
        for item in item_list:
            self.assertTrue(item.isExpanded())
            self.assertEqual([item.child(row_i).text(0)
                              for row_i in range(item.childCount())],
                             ["BL, Bode", "BL, Nichols"])
            self.assertTrue(all(item.child(row_i).isFirstColumnSpanned()
                                for row_i in range(item.childCount())))
        item_list[1].setExpanded(False)
        self.add_sets((PLAIN_CHOICE,), ANALYSIS_TUPLE + (
            AnalysisElement("/x/b.m", "BL", "Bode"),))
        self.assertEqual(tree.topLevelItemCount(), 4)
        self.assertEqual(tree.topLevelItem(3).text(0), "a+b, models")
        self.assertEqual(tree.topLevelItem(3).child(2).text(0), "BL, Bode")
        self.assertIn("/x/b.m", tree.topLevelItem(3).toolTip(0))
        self.assertFalse(tree.topLevelItem(1).isExpanded())

    @covers("LLFR-00271", "LLFR-00277")
    def test_the_colors_of_the_states(self) -> None:
        """Yellow, green and red, behind the analyses too.

        Inputs: none.
        Outputs: none.
        """
        from view import theme
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        done, failed, _ = self.controller.progress_dict
        self.controller.set_progress(
            done, CaseProgress(DONE_STR, True, True))
        self.controller.set_progress(
            failed, CaseProgress(FAILED_STR, True))
        self.application.processEvents()
        tree = self.panel.case_tree
        for row_i, color_str in enumerate((
                theme.DONE_COLOR_STR, theme.FAILED_COLOR_STR,
                theme.WAITING_COLOR_STR)):
            item = tree.topLevelItem(row_i)
            for row_item in (item, item.child(0), item.child(1)):
                self.assertEqual(self.row_color(row_item), color_str)
        self.assertIn("Failed", tree.topLevelItem(1).toolTip(0))

    @covers("LLFR-00285", "LLFR-00286")
    def test_the_check_marks(self) -> None:
        """Each appears when its files are created, on one line only.

        Inputs: none.
        Outputs: none.
        """
        self.add_sets((PLAIN_CHOICE,))
        tree = self.panel.case_tree
        self.assertEqual([tree.headerItem().text(column_i)
                          for column_i in range(tree.columnCount())],
                         ["Case", "Linear models", "SISO matrix", "PNG"])
        case = next(iter(self.controller.progress_dict))
        for has_matrix_b, has_plots_b, text_list in (
                (False, False, ["", ""]), (True, False, ["✓", ""]),
                (True, True, ["✓", "✓"])):
            self.controller.set_progress(case, CaseProgress(
                WAITING_STR, has_matrix_b, has_plots_b))
            item = tree.topLevelItem(0)
            self.assertEqual([item.text(2), item.text(3)], text_list)
            self.assertEqual(item.child(0).text(2), "")

    @covers("LLFR-00279", "LLFR-00280", "LLFR-00281", "LLFR-00282")
    def test_the_user_adds_and_removes(self) -> None:
        """The buttons follow the sets and the selection.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        panel = self.panel
        self.assertFalse(panel.add_button.isEnabled())
        self.assertFalse(panel.remove_button.isEnabled())
        for button in (panel.add_button, panel.remove_button):
            self.assertEqual(button.text(), "")
            self.assertTrue(button.toolTip())
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        self.assertTrue(panel.add_button.isEnabled())
        tree = panel.case_tree
        self.click(tree.topLevelItem(0).child(1))
        self.assertEqual(tree.selected_positions(), [0])
        self.click(tree.topLevelItem(2),
                   Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(tree.selected_positions(), [0, 2])
        first, second, _ = self.controller.progress_dict
        panel.remove_button.click()
        self.assertEqual(list(self.controller.progress_dict), [second])
        self.assertFalse(panel.remove_button.isEnabled())
        panel.add_button.click()
        self.assertEqual(list(self.controller.progress_dict)[:2],
                         [second, first])

    @covers("LLFR-00283", "LLFR-00284")
    def test_the_right_button_on_the_cases(self) -> None:
        """It keeps a selection that it is over, or makes its own.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from view.widgets import remove_menu
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        right = Qt.MouseButton.RightButton
        self.click(tree.topLevelItem(0))
        self.click(tree.topLevelItem(1),
                   Qt.KeyboardModifier.ControlModifier)
        child = tree.topLevelItem(1).child(0)
        for item, position_list in ((child, [0, 1]),
                                    (tree.topLevelItem(2).child(0), [2])):
            self.click(item, button=right)
            menu = remove_menu(tree, tree.visualItemRect(item).center(),
                               self.panel.remove_selected, lambda: None,
                               tree.is_block_selected)
            self.assertEqual(tree.selected_positions(), position_list)
        menu.actions()[-2].trigger()
        self.assertEqual(len(self.controller.progress_dict), 2)
        self.assertIsNone(remove_menu(
            tree, QPoint(5, tree.viewport().height() - 2), None, None,
            None))

    @covers("LLFR-00401", "LLFR-00402", "LLFR-00403", "LLFR-00404",
            "LLFR-00405")
    def test_an_analysis_leaves_its_case(self) -> None:
        """Only the clicked one, also when other cases are selected.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMenu
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        first, second, third = self.session_controller.session.case_tuple
        self.controller.set_progress(second, CaseProgress(DONE_STR))
        self.controller.set_progress(third, CaseProgress(DONE_STR))
        self.controller.disable_cases([1], True)

        def texts_of(item) -> list:
            """Open the menu of a line and list its options.

            Inputs:
                item: the line.
            Outputs: the actions of the menu, which is closed.
            """
            tree.customContextMenuRequested.emit(
                tree.visualItemRect(item).center())
            menu = tree.findChildren(QMenu)[-1]
            action_list = menu.actions()
            text_list = [action.text() for action in action_list]
            if item.parent() is not None:
                action_list[0].trigger()
            menu.close()
            return text_list

        self.assertEqual(texts_of(tree.topLevelItem(1)),
                         ["Enable", "Remove", "Remove all"])
        tree.selectAll()
        self.assertEqual(
            texts_of(tree.topLevelItem(1).child(1)),
            [f"Remove {second.analysis_tuple[1].siso_name_str}, "
             f"{second.analysis_tuple[1].analysis_name_str}",
             "Disable", "Enable", "Remove case",
             "Remove all"])
        kept_tuple = (second.analysis_tuple[:1] + second.analysis_tuple[2:])
        changed = dataclasses.replace(second, analysis_tuple=kept_tuple)
        session = self.session_controller.session
        self.assertEqual(session.case_tuple, (first, changed, third))
        self.assertEqual(session.disabled_case_tuple, (changed,))
        self.assertEqual(session.analysis_set_tuple, ANALYSIS_TUPLE)
        self.assertEqual(
            [progress.state_str for progress
             in self.controller.progress_dict.values()],
            [WAITING_STR, WAITING_STR, DONE_STR])
        # The last analysis takes the case with it.
        for _ in kept_tuple:
            self.assertEqual(self.session_controller.session.case_tuple[2],
                             third)
            texts_of(tree.topLevelItem(1).child(0))
        self.assertEqual(self.session_controller.session.case_tuple,
                         (first, third))

    @covers("LLFR-00394", "LLFR-00395", "LLFR-00396")
    def test_the_disabled_cases(self) -> None:
        """The menu disables and enables; grey hides only the state.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QMenu
        from view import theme
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        case = self.session_controller.session.case_tuple[0]
        self.controller.set_progress(case, CaseProgress(DONE_STR))

        def choose(text_str: str, name_list: list) -> None:
            """Click an option of the menu of the first case.

            Inputs:
                text_str: its text.
                name_list: the texts that the menu must have.
            Outputs: none.
            """
            tree.customContextMenuRequested.emit(
                tree.visualItemRect(tree.topLevelItem(0)).center())
            menu = tree.findChildren(QMenu)[-1]
            self.assertEqual([action.text() for action in menu.actions()],
                             name_list)
            menu.actions()[name_list.index(text_str)].trigger()
            menu.close()
            tree.clearSelection()

        choose("Disable", ["Disable", "Remove", "Remove all"])
        self.assertEqual(
            self.session_controller.session.disabled_case_tuple, (case,))
        for item in (tree.topLevelItem(0), tree.topLevelItem(0).child(0)):
            self.assertEqual(self.row_color(item),
                             theme.DISABLED_CASE_COLOR_STR)
        self.assertIn("Disabled", tree.topLevelItem(0).toolTip(0))
        self.assertNotEqual(self.row_color(tree.topLevelItem(1)),
                            theme.DISABLED_CASE_COLOR_STR)
        choose("Enable", ["Enable", "Remove", "Remove all"])
        self.assertEqual(self.row_color(tree.topLevelItem(0)),
                         theme.DONE_COLOR_STR)
        # Both options when the selected cases differ.
        self.controller.disable_cases([1], True)
        self.click(tree.topLevelItem(0))
        self.click(tree.topLevelItem(1),
                   Qt.KeyboardModifier.ControlModifier)
        choose("Enable", ["Disable", "Enable", "Remove", "Remove all"])
        self.assertEqual(
            self.session_controller.session.disabled_case_tuple, ())

    @covers("LLFR-00283", "LLFR-00284")
    def test_the_right_button_on_both_sets(self) -> None:
        """The menu opens and removes only the line that was clicked.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMenu
        self.use_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        for list_widget, field_str, kept_tuple in (
                (self.window.filtering_panel.filter_set_list,
                 "filter_set_tuple", (FILTERED_CHOICE,)),
                (self.window.analysis_panel.analysis_set_list,
                 "analysis_set_tuple", ANALYSIS_TUPLE[:1])):
            with self.subTest(set=field_str):
                list_widget.item(0).setSelected(True)
                list_widget.customContextMenuRequested.emit(
                    list_widget.visualItemRect(list_widget.item(1)).center())
                menu = list_widget.findChildren(QMenu)[-1]
                self.assertEqual(menu.actions()[0].text(), "Remove")
                menu.actions()[0].trigger()
                menu.close()
                self.assertEqual(
                    getattr(self.session_controller.session, field_str),
                    kept_tuple)

    @covers("LLFR-00587", "LLFR-00588", "LLFR-00590", "LLFR-00591",
            "LLFR-00596", "LLFR-00186")
    def test_the_file_of_the_batch(self) -> None:
        """Its buttons, its dialogs and the opened cases in the list.

        Inputs: none.
        Outputs: none.
        """
        panel, view = self.panel, self.controller.view
        for button, icon_str in ((panel.save_batch_button, "save"),
                                 (panel.open_batch_button, "open")):
            self.assertEqual(button.icon_name_str, icon_str)
            self.assertEqual(button.text(), "")
            self.assertIn("batch", button.toolTip())
        self.session_controller.view.ask_moved_path.side_effect = (
            lambda path_str, kind_str: path_str)
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        case_list = list(self.controller.progress_dict)
        with tempfile.TemporaryDirectory() as folder_str:
            path_str = os.path.join(folder_str, "ExecutionBatch_a.mat")
            with mock.patch.object(view, "ask_save_path",
                                   return_value=path_str) as ask_path:
                panel.save_batch_button.click()
                panel.save_batch_button.click()
            self.assertEqual([call.args[2] for call
                              in ask_path.call_args_list],
                             ["ExecutionBatch_new.mat", path_str])
            self.click(panel.case_tree.topLevelItem(0))
            panel.remove_button.click()
            with mock.patch.object(view, "ask_unsaved",
                                   return_value="discard") as ask_unsaved:
                with mock.patch.object(view, "ask_open_path",
                                       return_value=path_str) as ask_path:
                    panel.open_batch_button.click()
        ask_unsaved.assert_called_once_with("execution batch")
        self.assertIn("(ExecutionBatch_*.mat)", ask_path.call_args.args[1])
        self.assertEqual(list(self.controller.progress_dict), case_list)
        self.assertEqual(panel.case_tree.topLevelItemCount(), 3)

    @covers("LLFR-00577", "LLFR-00578", "LLFR-00579", "LLFR-00580",
            "LLFR-00581")
    def test_remove_all(self) -> None:
        """The button and the menu of the three lists ask before.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMenu
        filtering, analysis = (self.window.filtering_panel,
                               self.window.analysis_panel)
        for panel, list_view, name_str, field_str in (
                (self.panel, self.panel.case_tree, "execution batch",
                 "case_tuple"),
                (filtering, filtering.filter_set_list, "filter set",
                 "filter_set_tuple"),
                (analysis, analysis.analysis_set_list, "analysis set",
                 "analysis_set_tuple")):
            with self.subTest(list=name_str):
                self.session_controller.change_session(Session())
                button = panel.remove_all_button
                self.assertEqual(button.icon_name_str, "remove_all")
                self.assertEqual(button.text(), "")
                self.assertIn("Remove all", button.toolTip())
                self.assertFalse(button.isEnabled())
                self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
                self.assertTrue(button.isEnabled())
                old_tuple = getattr(self.session_controller.session,
                                    field_str)
                model = list_view.model()
                list_view.customContextMenuRequested.emit(
                    list_view.visualRect(model.index(0, 0)).center())
                menu = list_view.findChildren(QMenu)[-1]
                self.assertEqual(menu.actions()[-1].text(), "Remove all")
                for is_sure_b, act in (
                        (False, menu.actions()[-1].trigger),
                        (True, button.click)):
                    with mock.patch("view.file_dialogs.FileDialogs.confirm",
                                    return_value=is_sure_b) as confirm:
                        act()
                    confirm.assert_called_once()
                    self.assertIn(name_str, confirm.call_args.args[0])
                    self.assertIn(f"{len(old_tuple)} line(s)",
                                  confirm.call_args.args[1])
                    self.assertEqual(
                        getattr(self.session_controller.session, field_str),
                        () if is_sure_b else old_tuple)
                menu.close()
                self.assertFalse(button.isEnabled())

    @covers("LLFR-00288", "LLFR-00293", "LLFR-00294", "LLFR-00297")
    def test_the_buttons_of_the_execution(self) -> None:
        """Below the title; play looks unavailable but takes clicks.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QLabel
        panel = self.panel
        button_list = [panel.play_button, panel.pause_button,
                       panel.cancel_button, panel.add_button,
                       panel.remove_button, panel.remove_all_button,
                       panel.save_batch_button, panel.open_batch_button]
        self.assertEqual(len({button.y() for button in button_list}), 1)
        title_label = next(label for label in panel.findChildren(QLabel)
                           if label.text() == "Execution batch")
        self.assertLessEqual(title_label.geometry().bottom(),
                             panel.play_button.y())
        self.assertLess(panel.open_batch_button.geometry().right(),
                        panel.width())
        x_list = [button.x() for button in button_list]
        self.assertEqual(x_list, sorted(x_list))
        for button in button_list:
            self.assertEqual(button.text(), "")
        self.assertEqual(panel.pause_button.icon_name_str, "pause")
        self.assertIn("Pause", panel.pause_button.toolTip())
        self.assertFalse(panel.pause_button.isEnabled())
        self.assertFalse(panel.cancel_button.isEnabled())
        self.controller.view.show_problem = mock.Mock()
        panel.play_button.set_available(True)
        available_image = panel.play_button.grab().toImage()
        self.session_controller.change_session(Session())
        self.assertNotEqual(panel.play_button.grab().toImage(),
                            available_image)
        self.assertTrue(panel.play_button.isEnabled())
        panel.play_button.click()
        self.controller.view.show_problem.assert_called_once()

    @covers("LLFR-00289", "LLFR-00293", "LLFR-00294", "LLFR-00299",
            "LLFR-00332")
    def test_what_is_locked_during_the_execution(self) -> None:
        """Nothing that changes the choices works until it ends.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        panel, top_panel = self.panel, self.window.top_panel
        self.add_sets((FILTERED_CHOICE,))
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session, output_folder_path_str="/x"))
        self.click(panel.case_tree.topLevelItem(0))
        widget_list = [
            self.window.filtering_panel, self.window.analysis_panel,
            top_panel.new_button, top_panel.open_button,
            top_panel.matlab_button, panel.folder_button,
            panel.play_button, panel.reuse_box, panel.add_button,
            panel.remove_button, panel.remove_all_button,
            panel.open_batch_button, *panel.option_box_dict.values()]
        self.assertTrue(all(widget.isEnabled() for widget in widget_list))
        self.controller.matlab_controller = mock.Mock()
        self.controller.view.run_in_background = mock.Mock()
        with mock.patch.object(self.controller, "settle_old_files",
                               return_value=True):
            panel.play_button.click()
        item = panel.case_tree.topLevelItem(0)
        self.assertEqual(item.text(2), "...")
        self.assertIn("Creating", item.toolTip(0))
        self.assertFalse(any(widget.isEnabled() for widget in widget_list))
        # A click on a line doesn't bring the remove button back.
        self.click(panel.case_tree.topLevelItem(1))
        self.assertFalse(panel.remove_button.isEnabled())
        self.assertEqual(panel.case_tree.contextMenuPolicy(),
                         Qt.ContextMenuPolicy.NoContextMenu)
        self.assertTrue(panel.pause_button.isEnabled())
        self.assertTrue(panel.cancel_button.isEnabled())
        panel.pause_button.click()
        self.assertEqual(item.text(2), "")
        self.assertTrue(all(widget.isEnabled() for widget in widget_list))
        self.assertFalse(panel.pause_button.isEnabled())
        self.assertTrue(panel.cancel_button.isEnabled())
        panel.cancel_button.click()
        self.assertFalse(panel.cancel_button.isEnabled())

    @covers("LLFR-00411", "LLFR-00415")
    def test_the_question_about_the_old_files(self) -> None:
        """Its buttons follow the reuse, and a return key keeps all.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        view = self.controller.view
        for reused_i, button_str, answer_str in (
                (None, "Clear", "clear"), (None, "Keep", "keep"),
                (2, "Keep only the reused", "clear"),
                (2, "Keep all", "keep"), (2, "Cancel", "cancel")):

            def answer(message_box) -> int:
                """Click a button in the place of the user.

                Inputs:
                    message_box: the question.
                Outputs: 0, which nobody reads.
                """
                self.assertIn("7", message_box.informativeText())
                self.assertIn("Keep", message_box.defaultButton().text())
                next(button for button in message_box.buttons()
                     if button.text().replace("&", "") == button_str).click()
                return 0

            with mock.patch.object(QMessageBox, "exec", answer):
                self.assertEqual(view.ask_old_files(7, reused_i), answer_str)

    @covers("LLFR-00673", "LLFR-00674")
    def test_the_question_about_the_versions(self) -> None:
        """It has three buttons, and the return key creates them again.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        view = self.controller.view
        text_list = [f"Case {number_i}:\n- it changed"
                     for number_i in range(7)]
        for button_str, answer_str in (
                ("Reuse", "reuse"), ("Create again", "create"),
                ("Cancel", "cancel")):

            def answer(message_box) -> int:
                """Click a button in the place of the user.

                Inputs:
                    message_box: the question.
                Outputs: 0, which nobody reads.
                """
                self.assertIn("Case 0", message_box.informativeText())
                self.assertNotIn("Case 6", message_box.informativeText())
                self.assertIn("Case 6", message_box.detailedText())
                self.assertEqual(message_box.defaultButton().text(),
                                 "Create again")
                next(button for button in message_box.buttons()
                     if button.text().replace("&", "") == button_str).click()
                return 0

            with mock.patch.object(QMessageBox, "exec", answer):
                self.assertEqual(view.ask_changed_versions(text_list),
                                 answer_str)

    @covers("LLFR-00682")
    def test_the_text_while_the_versions_are_read(self) -> None:
        """The progress window says what the app waits for.

        Inputs: none.
        Outputs: none.
        """
        self.controller.is_running_b = True
        self.controller.check_tuple = ({}, False)
        self.controller.show()
        self.assertIn(
            "Checking the versions",
            self.controller.view.progress_window.case_label.full_text_str)
        self.controller.interrupt(False)

    @covers("LLFR-00409", "LLFR-00414")
    def test_the_trash(self) -> None:
        """What can't be moved is given back.

        Inputs: none.
        Outputs: none.
        """
        with mock.patch("view.execute_panel.QFile") as file_mock:
            file_mock.return_value.moveToTrash.side_effect = [True, False]
            self.assertEqual(self.controller.view.move_to_trash(
                ["/x/a.mat", "/x/b.mat"]), ["/x/b.mat"])

    def running_window(self, count_i: int = 10):
        """Show an execution whose second case of three runs.

        Inputs:
            count_i: the number of linear models of each case, or None.
        Outputs: the progress window.
        """
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE), (
            *ANALYSIS_TUPLE, AnalysisElement("/x/b.m", "BL", "Bode")))
        controller = self.controller
        controller.matlab_controller = mock.Mock()
        controller.model_count_dict = dict.fromkeys(
            controller.progress_dict, count_i)
        first, second, _ = controller.progress_dict
        controller.is_running_b = True
        controller.set_progress(first, CaseProgress(DONE_STR, True))
        controller.set_progress(second, CaseProgress(RUNNING_STR))
        self.application.processEvents()
        return controller.view.progress_window

    @covers("LLFR-00336", "LLFR-00337", "LLFR-00338", "LLFR-00340",
            "LLFR-00341", "LLFR-00423", "LLFR-00653", "LLFR-00654",
            "LLFR-00714", "LLFR-00715")
    def test_the_progress_window(self) -> None:
        """The models of a case count at its end, once for each manager.

        Inputs: none.
        Outputs: none.
        """
        from view import theme
        self.assertIsNone(self.controller.view.progress_window)
        window = self.running_window()
        self.assertTrue(window.isVisible())
        self.assertFalse(window.isModal())
        self.assertFalse(window.pause_button.hasFocus())
        self.assertIsNot(window.focusWidget(), window.pause_button)
        self.assertEqual(window.matrix_label.text(),
                         "20 of 60 linear models")
        self.assertEqual((window.matrix_bar.value(),
                          window.matrix_bar.maximum()), (20, 60))
        self.assertEqual(window.case_label.full_text_str,
                         "Case 2 of 3, 10 linear models")
        self.assertEqual(window.name_label.full_text_str,
                         "a+b, EnvFilter_b, flap10")
        # LLFR-00714: a third of the main window at its start.
        self.assertEqual(window.width(), theme.WINDOW_WIDTH_I // 3)
        self.assertLess(window.matrix_bar.y(), window.analysis_bar.y())
        # LLFR-00654: 20 of 60 in both stages.
        self.assertEqual(window.percentage_label.text(), "33%")
        self.assertLess(window.percentage_label.y(), window.matrix_bar.y())
        self.assertEqual(window.analysis_label.text(),
                         "20 of 60 linear models")
        self.assertEqual((window.analysis_bar.value(),
                          window.analysis_bar.maximum()), (20, 60))
        # LLFR-00423: green at the left, where it is done.
        image = window.matrix_bar.grab().toImage()
        color_list = [
            image.pixelColor(int(image.width() * part_f),
                             image.height() // 2).name()
            for part_f in (0.1, 0.3, 0.4)]
        self.assertEqual(color_list, [theme.PROGRESS_COLOR_STR] * 2
                         + [theme.BUTTON_PRESSED_COLOR_STR])
        window.start_time_s -= 75
        window.show_time()
        self.assertEqual(window.time_label.text(), "Time: 1:15")

    @covers("LLFR-00527", "LLFR-00528", "LLFR-00529", "LLFR-00530")
    def test_the_cases_are_dragged(self) -> None:
        """A case moves with its analyses, and nothing during a run.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import (
            QEvent, QMimeData, QPoint, QPointF, Qt)
        from PyQt6.QtGui import QDragMoveEvent, QDropEvent, QMouseEvent
        from PyQt6.QtTest import QTest
        self.add_sets((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        first, second, third = self.controller.progress_dict
        self.controller.set_progress(second, CaseProgress(DONE_STR, True))

        def drag(event_type, y_i: int, source=tree) -> bool:
            """Send an event of a drag to the list.

            Inputs:
                event_type: QDragMoveEvent or QDropEvent.
                y_i: the height of the mouse in the list.
                source: where the drag comes from.
            Outputs: True when the list accepted it.
            """
            point = QPointF(10, y_i)
            if event_type is QDragMoveEvent:
                point = point.toPoint()
            mime_data = QMimeData()
            event = event_type(
                point, Qt.DropAction.CopyAction, mime_data,
                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            event.source = lambda: source
            event.ignore()
            (tree.dragMoveEvent if event_type is QDragMoveEvent
             else tree.dropEvent)(event)
            self.application.processEvents()
            return event.isAccepted()

        # The mouse takes the second case by the line of an analysis.
        place = tree.visualItemRect(tree.topLevelItem(1).child(1)).center()
        dragged_list = []
        with mock.patch.object(
                tree, "startDrag", side_effect=lambda action:
                dragged_list.append(tree.selected_positions())):
            QTest.mousePress(tree.viewport(), Qt.MouseButton.LeftButton,
                             pos=place)
            for distance_i in (15, 40):
                if dragged_list:
                    # Qt takes the mouse from here until the drop.
                    break
                point = place - QPoint(0, distance_i)
                self.application.sendEvent(tree.viewport(), QMouseEvent(
                    QEvent.Type.MouseMove, QPointF(point),
                    QPointF(tree.viewport().mapToGlobal(point)),
                    Qt.MouseButton.NoButton, Qt.MouseButton.LeftButton,
                    Qt.KeyboardModifier.NoModifier))
            QTest.mouseRelease(tree.viewport(), Qt.MouseButton.LeftButton,
                               pos=place)
        self.assertEqual(dragged_list[:1], [[1]])
        plain_image = tree.viewport().grab().toImage()
        block_rect = tree.block_rect(0)
        self.assertGreater(block_rect.height(),
                           2 * tree.visualItemRect(
                               tree.topLevelItem(0)).height())
        self.assertTrue(drag(QDragMoveEvent, block_rect.top() + 1))
        self.assertEqual(tree.drop_row_i, 0)
        self.assertNotEqual(tree.viewport().grab().toImage(), plain_image)
        # Below the middle of a case, the line goes under its analyses.
        drag(QDragMoveEvent, block_rect.bottom() - 1)
        self.assertEqual(tree.drop_row_i, 1)
        self.assertTrue(drag(QDropEvent, block_rect.top() + 1))
        self.assertIsNone(tree.drop_row_i)
        self.assertEqual(list(self.controller.progress_dict),
                         [second, first, third])
        self.assertEqual(self.row_color(tree.topLevelItem(0)),
                         self.row_color(tree.topLevelItem(0).child(0)))
        self.assertEqual(tree.topLevelItem(0).text(2), "✓")
        self.assertEqual(tree.topLevelItem(0).childCount(), 2)
        self.assertEqual(tree.selected_positions(), [0])
        # Several cases, one of them closed, go to the end.
        tree.topLevelItem(1).setExpanded(False)
        self.assertEqual(tree.block_rect(1),
                         tree.visualItemRect(tree.topLevelItem(1)))
        tree.topLevelItem(1).setSelected(True)
        drag(QDropEvent, tree.viewport().height() - 1)
        self.assertEqual(list(self.controller.progress_dict),
                         [third, second, first])
        self.assertFalse(tree.topLevelItem(2).isExpanded())
        self.assertFalse(drag(QDropEvent, 1, self.panel))
        self.controller.is_running_b = True
        self.controller.show()
        self.assertFalse(tree.dragEnabled())
        self.assertFalse(drag(QDropEvent, 1))
        self.assertEqual(list(self.controller.progress_dict),
                         [third, second, first])
        self.controller.is_running_b = False
        self.controller.show()
        self.assertTrue(tree.dragEnabled())

    @covers("LLFR-00341", "LLFR-00342", "LLFR-00498")
    def test_the_progress_window_after_a_pause(self) -> None:
        """It stays with a continue button, and its time stands still.

        Inputs: none.
        Outputs: none.
        """
        window = self.running_window()
        self.assertFalse(window.continue_button.isEnabled())
        self.assertEqual([button.text() for button in window.button_list],
                         ["Continue", "Pause", "Cancel"])
        window.start_time_s -= 75
        window.pause_button.click()
        self.assertTrue(self.controller.is_paused_b)
        self.assertIs(self.controller.view.progress_window, window)
        self.assertTrue(window.isVisible())
        self.assertTrue(window.continue_button.isEnabled())
        self.assertFalse(window.pause_button.isEnabled())
        self.assertTrue(window.cancel_button.isEnabled())
        self.assertEqual(window.case_label.full_text_str, "Paused")
        with mock.patch("view.progress_window.time.monotonic",
                        return_value=1e9):
            window.show_time()
        self.assertEqual(window.time_label.text(), "Time: 1:15")
        with mock.patch.object(self.controller,
                               "start_execution") as start:
            window.continue_button.click()
        start.assert_called_once_with()
        self.controller.is_running_b = True
        self.controller.is_paused_b = False
        self.controller.show()
        self.assertIs(self.controller.view.progress_window, window)
        self.assertEqual(window.time_label.text(), "Time: 1:15")
        self.assertFalse(window.continue_button.isEnabled())

    @covers("LLFR-00343", "LLFR-00710")
    def test_the_progress_window_after_a_full_run(self) -> None:
        """It comes back for the next execution of the panel.

        Inputs: none.
        Outputs: none.
        """
        self.running_window().pause_button.click()
        view, session = self.controller.view, self.controller.session()
        running_state = dataclasses.replace(
            self.controller.state(), is_running_b=True, is_paused_b=False)
        view.show_execution(session, dataclasses.replace(
            running_state, is_part_b=True))
        self.assertIsNone(view.progress_window)
        view.show_execution(session, dataclasses.replace(
            running_state, is_running_b=False))
        view.show_execution(session, running_state)
        self.assertTrue(view.progress_window.isVisible())

    @covers("LLFR-00342", "LLFR-00343", "LLFR-00344")
    def test_the_end_of_the_progress_window(self) -> None:
        """Its X only hides it; cancel and the end close it.

        Inputs: none.
        Outputs: none.
        """
        window = self.running_window(None)
        self.assertEqual(window.matrix_bar.maximum(), 1)
        window.close()
        self.assertTrue(self.controller.is_running_b)
        self.controller.show()
        self.assertFalse(window.isVisible())
        window.pause_button.click()
        self.assertFalse(self.controller.is_running_b)
        self.assertTrue(self.controller.is_paused_b)
        self.assertFalse(window.isVisible())
        self.controller.cancel_execution()
        self.assertIsNone(self.controller.view.progress_window)
        for end in (lambda: self.controller.view.progress_window
                    .cancel_button.click(),
                    self.controller.end_execution):
            self.controller.is_running_b = True
            self.controller.show()
            window = self.controller.view.progress_window
            self.assertTrue(window.isVisible())
            end()
            self.assertFalse(window.isVisible())
            self.assertFalse(self.controller.is_running_b)

    @covers("LLFR-00333", "LLFR-00334")
    def test_the_column_of_the_linear_models(self) -> None:
        """A number, or a dash when the files can't be used.

        Inputs: none.
        Outputs: none.
        """
        self.add_sets((PLAIN_CHOICE,))
        item = self.panel.case_tree.topLevelItem(0)
        self.assertEqual(item.text(1), "–")
        case, = self.controller.progress_dict
        self.controller.model_count_dict = {case: 0}
        self.controller.show()
        self.assertEqual(item.text(1), "0")
        self.assertEqual(item.child(0).text(1), "")

    @covers("LLFR-00300")
    def test_closing_the_window_during_the_execution(self) -> None:
        """The window stays open when the user doesn't agree.

        Inputs: none.
        Outputs: none.
        """
        self.controller.is_running_b = True
        self.controller.view.confirm = mock.Mock(return_value=False)
        self.assertFalse(self.window.close())
        self.assertTrue(self.window.isVisible())
        self.controller.view.confirm.return_value = True
        self.assertTrue(self.window.close())
        self.assertFalse(self.controller.is_running_b)

    @covers("LLFR-00314", "LLFR-00315", "LLFR-00346", "LLFR-00683")
    def test_the_reuse_box(self) -> None:
        """It is the last option, with a tip.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        self.assertGreater(panel.reuse_box.y(), max(
            box.y() for box in panel.option_box_dict.values()))
        self.assertEqual(panel.reuse_box.text(),
                         "Reuse the saved SISO matrices")
        self.assertTrue(panel.reuse_box.toolTip())
        self.assertFalse(panel.reuse_box.isChecked())
        panel.reuse_box.click()
        self.assertTrue(
            self.session_controller.session.reuses_matrices_b)
        self.session_controller.change_session(Session())
        self.assertFalse(panel.reuse_box.isChecked())

    @covers("LLFR-00329")
    def test_the_tip_of_a_failed_case(self) -> None:
        """It says why it failed.

        Inputs: none.
        Outputs: none.
        """
        self.add_sets((PLAIN_CHOICE,))
        case, = self.controller.progress_dict
        self.controller.set_progress(case, CaseProgress(
            FAILED_STR, problem_str="No linear model passes."))
        self.assertIn("Failed: No linear model passes.",
                      self.panel.case_tree.topLevelItem(0).toolTip(0))

    @covers("LLFR-00268")
    def test_the_text_without_cases(self) -> None:
        """It says which set is empty or that nothing is ticked.

        Inputs: none.
        Outputs: none.
        """
        label = self.panel.message_label
        unticked_choice = FilterChoice("/m", "/i.mat", "/e.mat")
        for set_tuple, word_list in (
                (((), ()), ["filter set", "analysis set"]),
                (((PLAIN_CHOICE,), ()), ["analysis set"]),
                (((), ANALYSIS_TUPLE), ["filter set"]),
                (((unticked_choice,), ANALYSIS_TUPLE),
                 ["ticked configuration"]),
                (((PLAIN_CHOICE,), ANALYSIS_TUPLE), ["Press +"])):
            with self.subTest(words=word_list):
                self.use_sets(*set_tuple)
                self.assertIs(self.panel.case_stack.currentWidget(),
                              label)
                for word_str in word_list:
                    self.assertIn(word_str, label.text())
