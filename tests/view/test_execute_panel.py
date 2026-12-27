"""Tests of the execute panel (HLFR-00092 to HLFR-00099)."""

import dataclasses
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
        import main
        self.app = main.App()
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

    def use_batches(self, filter_batch_tuple: tuple,
                    analysis_batch_tuple: tuple = ANALYSIS_TUPLE) -> None:
        """Change the batches as the other panels do.

        Inputs:
            filter_batch_tuple, analysis_batch_tuple: the new batches.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session,
            filter_batch_tuple=filter_batch_tuple,
            analysis_batch_tuple=analysis_batch_tuple))
        self.application.processEvents()

    def add_batches(self, filter_batch_tuple: tuple,
                    analysis_batch_tuple: tuple = ANALYSIS_TUPLE) -> None:
        """Change the batches and click the add button.

        Inputs:
            filter_batch_tuple, analysis_batch_tuple: the new batches.
        Outputs: none.
        """
        self.use_batches(filter_batch_tuple, analysis_batch_tuple)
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
            "LLFR-00261", "LLFR-00262")
    def test_the_blocks_at_the_start(self) -> None:
        """Title, output folder, options and cases, with lines.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint
        from PyQt6.QtWidgets import QFrame
        panel = self.panel
        self.assertEqual(panel.title_label.text(), "Execute")
        line_list = panel.findChildren(QFrame, "thin_line")
        box_list = list(panel.option_box_dict.values())
        widget_list = [panel.title_label, panel.folder_button, line_list[0],
                       *box_list, line_list[1], panel.case_stack]
        y_list = [widget.mapTo(panel, QPoint(0, 0)).y()
                  for widget in widget_list]
        self.assertEqual(len(line_list), 2)
        self.assertEqual(y_list, sorted(y_list))
        for box, word_str in zip(box_list, ("SISO", "PNG", "PDF", "Word")):
            self.assertIn(word_str, box.text())
            self.assertFalse(box.isChecked())
        self.assertEqual(len(box_list), 4)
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
                         ExecutionOptions(True, True, True, True))
        self.session_controller.change_session(Session())
        self.assertFalse(any(box.isChecked() for box
                             in self.panel.option_box_dict.values()))

    @covers("LLFR-00265", "LLFR-00269", "LLFR-00270")
    def test_the_rows_of_the_cases(self) -> None:
        """Each one names its models and has all the analyses below it.

        Inputs: none.
        Outputs: none.
        """
        self.add_batches((FILTERED_CHOICE, PLAIN_CHOICE))
        tree = self.panel.case_tree
        self.assertIs(self.panel.case_stack.currentWidget(), tree)
        item_list = [tree.topLevelItem(row_i)
                     for row_i in range(tree.topLevelItemCount())]
        self.assertEqual([item.text(0) for item in item_list],
                         ["models, Index_a, EnvFilter_b, flap0",
                          "models, Index_a, EnvFilter_b, flap10",
                          "models, all the models"])
        for item in item_list:
            self.assertTrue(item.isExpanded())
            self.assertEqual([item.child(row_i).text(0)
                              for row_i in range(item.childCount())],
                             ["BL, Bode", "BL, Nichols"])
        item_list[1].setExpanded(False)
        self.add_batches((PLAIN_CHOICE,), ANALYSIS_TUPLE + (
            AnalysisElement("/x/b.m", "BL", "Bode"),))
        self.assertEqual(tree.topLevelItemCount(), 4)
        self.assertEqual(tree.topLevelItem(3).child(2).text(0),
                         "b, BL, Bode")
        self.assertFalse(tree.topLevelItem(1).isExpanded())

    @covers("LLFR-00271", "LLFR-00277")
    def test_the_colors_of_the_states(self) -> None:
        """Yellow, green and red, behind the analyses too.

        Inputs: none.
        Outputs: none.
        """
        from view import theme
        self.add_batches((FILTERED_CHOICE, PLAIN_CHOICE))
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
        self.add_batches((PLAIN_CHOICE,))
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
        """The buttons follow the batches and the selection.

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
        self.add_batches((FILTERED_CHOICE, PLAIN_CHOICE))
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
        self.add_batches((FILTERED_CHOICE, PLAIN_CHOICE))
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
                               self.panel.remove_selected,
                               tree.is_block_selected)
            self.assertEqual(tree.selected_positions(), position_list)
        menu.actions()[0].trigger()
        self.assertEqual(len(self.controller.progress_dict), 2)
        self.assertIsNone(remove_menu(
            tree, QPoint(5, tree.viewport().height() - 2), None, None))

    @covers("LLFR-00283", "LLFR-00284")
    def test_the_right_button_on_both_batches(self) -> None:
        """The menu opens and removes only the line that was clicked.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMenu
        self.use_batches((FILTERED_CHOICE, PLAIN_CHOICE))
        for list_widget, field_str, kept_tuple in (
                (self.window.filtering_panel.batch_list,
                 "filter_batch_tuple", (FILTERED_CHOICE,)),
                (self.window.analysis_panel.batch_list,
                 "analysis_batch_tuple", ANALYSIS_TUPLE[:1])):
            with self.subTest(batch=field_str):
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

    @covers("LLFR-00288", "LLFR-00293", "LLFR-00294", "LLFR-00297")
    def test_the_buttons_of_the_execution(self) -> None:
        """On the title line; play looks unavailable but takes clicks.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        button_list = [panel.play_button, panel.stop_button,
                       panel.cancel_button, panel.add_button,
                       panel.remove_button]
        self.assertEqual(len({button.y() for button in button_list}), 1)
        x_list = [button.x() for button in button_list]
        self.assertEqual(x_list, sorted(x_list))
        for button in button_list:
            self.assertEqual(button.text(), "")
        self.assertFalse(panel.stop_button.isEnabled())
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
        self.add_batches((FILTERED_CHOICE,))
        self.session_controller.change_session(dataclasses.replace(
            self.session_controller.session, output_folder_path_str="/x"))
        self.click(panel.case_tree.topLevelItem(0))
        widget_list = [
            self.window.filtering_panel, self.window.analysis_panel,
            top_panel.new_button, top_panel.open_button,
            top_panel.matlab_button, panel.folder_button,
            panel.play_button, panel.reuse_box, panel.add_button,
            panel.remove_button, *panel.option_box_dict.values(),
            *panel.level_button_dict.values()]
        self.assertTrue(all(widget.isEnabled() for widget in widget_list))
        self.controller.matlab_controller = mock.Mock()
        self.controller.view.run_in_background = mock.Mock()
        with mock.patch.object(self.controller, "may_replace",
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
        self.assertTrue(panel.stop_button.isEnabled())
        self.assertTrue(panel.cancel_button.isEnabled())
        panel.stop_button.click()
        self.assertEqual(item.text(2), "")
        self.assertTrue(all(widget.isEnabled() for widget in widget_list))
        self.assertFalse(panel.stop_button.isEnabled())
        self.assertTrue(panel.cancel_button.isEnabled())
        panel.cancel_button.click()
        self.assertFalse(panel.cancel_button.isEnabled())

    def running_window(self, count_i: int = 10):
        """Show an execution whose second case of three runs.

        Inputs:
            count_i: the number of linear models of each case, or None.
        Outputs: the progress window.
        """
        self.add_batches((FILTERED_CHOICE, PLAIN_CHOICE), (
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

    @covers("LLFR-00336", "LLFR-00337", "LLFR-00340", "LLFR-00341")
    def test_the_progress_window(self) -> None:
        """The models of a case count at its end, once for each manager.

        Inputs: none.
        Outputs: none.
        """
        self.assertIsNone(self.controller.view.progress_window)
        window = self.running_window()
        self.assertTrue(window.isVisible())
        self.assertFalse(window.isModal())
        self.assertFalse(window.stop_button.hasFocus())
        self.assertIsNot(window.focusWidget(), window.stop_button)
        self.assertEqual(window.matrix_label.text(),
                         "20 of 60 linear models")
        self.assertEqual((window.matrix_bar.value(),
                          window.matrix_bar.maximum()), (20, 60))
        self.assertEqual(window.case_label.full_text_str,
                         "Case 2 of 3, 10 linear models: "
                         "EnvFilter_b_flap10")
        self.assertLess(window.matrix_bar.y(), window.plot_bar.y())
        self.assertLess(window.plot_bar.y(), window.document_bar.y())
        for label in (window.plot_label, window.document_label):
            self.assertEqual(label.text(), "Not available yet")
        window.start_time_s -= 75
        window.show_time()
        self.assertEqual(window.time_label.text(), "Time: 1:15")

    @covers("LLFR-00342", "LLFR-00343", "LLFR-00344")
    def test_the_end_of_the_progress_window(self) -> None:
        """Its X only hides it; stop, cancel and the end close it.

        Inputs: none.
        Outputs: none.
        """
        window = self.running_window(None)
        self.assertEqual(window.matrix_bar.maximum(), 1)
        window.close()
        self.assertTrue(self.controller.is_running_b)
        self.controller.show()
        self.assertFalse(window.isVisible())
        window.stop_button.click()
        self.assertFalse(self.controller.is_running_b)
        self.assertTrue(self.controller.is_stopped_b)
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
        self.add_batches((PLAIN_CHOICE,))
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

    @covers("LLFR-00314", "LLFR-00315", "LLFR-00322", "LLFR-00323",
            "LLFR-00324", "LLFR-00346")
    def test_the_reuse_box_and_the_levels(self) -> None:
        """One line at the end of the options, with a tip each.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QLabel
        panel = self.panel
        level_list = list(panel.level_button_dict.values())
        self.assertIn("Reuse match level:", [
            label.text() for label in panel.findChildren(QLabel)])
        self.assertEqual([button.text() for button in level_list],
                         ["High", "Medium", "Low"])
        self.assertEqual(len({button.y() for button in level_list}), 1)
        self.assertGreater(level_list[0].y(), max(
            box.y() for box in panel.option_box_dict.values()))
        self.assertTrue(all(button.toolTip() for button in level_list))
        self.assertTrue(level_list[0].isChecked())
        level_list[2].click()
        self.assertEqual(self.session_controller.session.match_level_str,
                         "low")
        self.session_controller.change_session(Session())
        self.assertTrue(level_list[0].isChecked())
        self.assertEqual(panel.reuse_box.text(), "Reuse")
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
        self.add_batches((PLAIN_CHOICE,))
        case, = self.controller.progress_dict
        self.controller.set_progress(case, CaseProgress(
            FAILED_STR, problem_str="No linear model passes."))
        self.assertIn("Failed: No linear model passes.",
                      self.panel.case_tree.topLevelItem(0).toolTip(0))

    @covers("LLFR-00268")
    def test_the_text_without_cases(self) -> None:
        """It says which batch is empty or that nothing is ticked.

        Inputs: none.
        Outputs: none.
        """
        label = self.panel.message_label
        unticked_choice = FilterChoice("/m", "/i.mat", "/e.mat")
        for batch_tuple, word_list in (
                (((), ()), ["filter batch", "analysis batch"]),
                (((PLAIN_CHOICE,), ()), ["analysis batch"]),
                (((), ANALYSIS_TUPLE), ["filter batch"]),
                (((unticked_choice,), ANALYSIS_TUPLE),
                 ["ticked configuration"]),
                (((PLAIN_CHOICE,), ANALYSIS_TUPLE), ["Press +"])):
            with self.subTest(words=word_list):
                self.use_batches(*batch_tuple)
                self.assertIs(self.panel.case_stack.currentWidget(),
                              label)
                for word_str in word_list:
                    self.assertIn(word_str, label.text())
