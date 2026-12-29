"""Tests of the custom analysis window and of its choice in the panel."""

import os
import tempfile
import unittest
from unittest import mock

from tests.custom_samples import put_definitions, write_custom_analyses
from tests.support import covers, get_qt_application, requires_qt

from model.analysis import AnalysisDefinition, AnalysisState, SisoModel
from model.custom_analysis import read_custom_analyses

BODE = AnalysisDefinition("Bode mid", "Bode", 0.5, 20.0)


@requires_qt
class CustomAnalysisWindowTest(unittest.TestCase):
    """Use the window as the user does."""

    def setUp(self) -> None:
        """Open the app and the window.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        from main import App
        self.app = App()
        self.main_window = self.app.main_window
        self.main_window.show()
        self.panel = self.main_window.analysis_panel
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(self.close_app)
        self.path_str = os.path.join(
            folder.name, "CustomAnalysisAndCriteria_a.mat")
        self.main_window.top_panel.custom_analysis_button.click()
        self.window = self.app.custom_window
        self.window.activateWindow()
        self.application.processEvents()

    def close_app(self) -> None:
        """Close the windows without a question.

        Inputs: none.
        Outputs: none.
        """
        self.app.custom_window.close_without_question()
        self.main_window.may_close = None
        self.main_window.close()

    def write(self, row_i: int, column_i: int, text_str: str) -> None:
        """Write in a box of the table and leave it with the Tab key.

        Inputs:
            row_i, column_i: the place of the box.
            text_str: the text.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        box = self.window.custom_table.cellWidget(row_i, column_i)
        box.setFocus()
        box.selectAll()
        QTest.keyClicks(box, text_str)
        QTest.keyClick(box, Qt.Key.Key_Tab)
        self.application.processEvents()

    @covers("LLFR-00564", "LLFR-00534", "LLFR-00536", "LLFR-00563",
            "LLFR-00570", "LLFR-00190", "LLFR-00582", "LLFR-00583")
    def test_the_table(self) -> None:
        """The rows are added, written and removed.

        Inputs: none.
        Outputs: none.
        """
        window, table = self.window, self.window.custom_table
        self.assertEqual(window.windowTitle(),
                         "Custom analysis and criteria definition")
        self.assertTrue(self.main_window.top_panel
                        .custom_analysis_button.isChecked())
        self.assertIs(window.focusWidget(), window)
        self.assertEqual(window.file_label.full_text_str,
                         "New custom analyses and criteria")
        self.assertFalse(window.add_button.isEnabled())
        self.assertEqual([table.horizontalHeaderItem(column_i).text()
                          for column_i in range(4)],
                         ["Analysis", "Suffix", "From \u2265 (rad/s)",
                          "To \u2264 (rad/s)"])
        self.assertIn("inside the range", window.range_label.text())
        self.assertEqual([window.analysis_list.item(row_i).text()
                          for row_i in range(window.analysis_list.count())],
                         ["Bode", "Poles map", "Pole-zero map"])
        window.analysis_list.item(0).setSelected(True)
        window.add_button.click()
        window.add_button.click()
        self.assertEqual(table.rowCount(), 2)
        self.assertEqual([table.cellWidget(0, column_i).text()
                          for column_i in (1, 2, 3)], ["", "0", "Inf"])
        self.write(0, 1, "mid")
        # The Tab key leads to the next box.
        self.assertIs(window.focusWidget(), table.cellWidget(0, 2))
        self.write(0, 2, "0.5")
        self.write(0, 3, "20")
        self.assertEqual(window.controller.definition_list[0], BODE)
        window.show_problem = mock.Mock()
        self.write(0, 3, "fast")
        window.show_problem.assert_called_once()
        self.assertEqual(table.cellWidget(0, 3).text(), "20")
        # A click on a button takes the text that is being written.
        table.cellWidget(1, 1).setFocus()
        table.cellWidget(1, 1).setText("last")
        self.assertEqual(table.selected_rows(), [1])
        window.remove_button.click()
        self.assertEqual(window.controller.definition_list, [BODE])
        self.assertEqual(table.rowCount(), 1)

    @covers("LLFR-00584", "LLFR-00585")
    def test_the_double_click_and_the_enter_key(self) -> None:
        """They add as the button does, in the window and in the panel.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        panel, controller = self.panel, self.app.analysis_controller
        controller.change(manager_path_str="/x/a.m")
        controller.siso_model_dict["/x/a.m"] = (
            SisoModel("BL", "broken loop"),)
        controller.show()
        panel.siso_list.selectAll()

        def count_set() -> int:
            """Count the elements of the analysis set (LLFR-00584).

            Inputs: none.
            Outputs: the number.
            """
            return len(self.app.session_controller.session
                       .analysis_set_tuple)

        left = Qt.MouseButton.LeftButton
        for analysis_list, count in (
                (panel.analysis_list, count_set),
                (self.window.analysis_list,
                 self.window.custom_table.rowCount)):
            analysis_list.clearSelection()
            QTest.keyClick(analysis_list, Qt.Key.Key_Return)
            self.assertEqual(count(), 0)
            place = analysis_list.visualItemRect(
                analysis_list.item(1)).center()
            viewport = analysis_list.viewport()
            QTest.mouseClick(viewport, left, pos=place)
            self.assertEqual(count(), 0)
            QTest.mouseDClick(viewport, left, pos=place)
            self.assertEqual(count(), 1)
            analysis_list.clearSelection()
            for row_i in (0, 2):
                analysis_list.item(row_i).setSelected(True)
            QTest.keyClick(analysis_list, Qt.Key.Key_Return)
            self.assertEqual(count(), 3)
            QTest.keyClick(analysis_list, Qt.Key.Key_Enter)
        # The set holds each analysis once, and the table several times.
        self.assertEqual(count_set(), 3)
        self.assertEqual(self.window.custom_table.rowCount(), 5)

    @covers("LLFR-00534")
    def test_a_drag_to_the_table(self) -> None:
        """Only what comes from the list of analyses is accepted.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QMimeData, QPointF, Qt
        from PyQt6.QtGui import QDropEvent
        window = self.window
        window.analysis_list.item(1).setSelected(True)
        for source, count_i in ((self.panel.analysis_list, 0),
                                (window.analysis_list, 1)):
            mime_data = QMimeData()
            event = QDropEvent(
                QPointF(10, 10), Qt.DropAction.CopyAction, mime_data,
                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            event.source = lambda source=source: source
            window.custom_table.dragEnterEvent(event)
            self.assertEqual(event.isAccepted(), bool(count_i))
            window.custom_table.dropEvent(event)
            self.application.processEvents()
            self.assertEqual(window.custom_table.rowCount(), count_i)

    @covers("LLFR-00639", "LLFR-00640",
            "LLFR-00599", "LLFR-00604", "LLFR-00605", "LLFR-00606",
            "LLFR-00607", "LLFR-00608", "LLFR-00609", "LLFR-00190")
    def test_the_criteria_tab(self) -> None:
        """Add with Enter, a double-click, the button and a drop.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        window, tab = self.window, self.window.criteria_tab
        put_definitions(window.controller, [BODE])
        self.assertEqual([window.tab_bar.tabText(place_i)
                          for place_i in range(window.tab_bar.count())],
                         ["Custom analyses", "Criteria definition"])
        window.tab_bar.setCurrentIndex(1)
        self.application.processEvents()
        self.assertTrue(tab.isVisible())
        self.assertFalse(window.custom_table.isVisible())
        greater_table, lower_table = tab.table_list
        self.assertEqual(
            [[table.horizontalHeaderItem(column_i).text()
              for column_i in range(6)] for table in tab.table_list],
            [["KPI", "Satisfactory \u2265", "Unacceptable <", "NaN", "Inf",
              "Skip"],
             ["KPI", "Satisfactory \u2264", "Unacceptable >", "NaN", "Inf",
              "Skip"]])
        analysis_list = tab.analysis_list
        self.assertFalse(tab.add_button.isEnabled())

        def rows(table) -> list:
            """Read the first column of a table.

            Inputs:
                table: the table.
            Outputs: its texts.
            """
            return [table.item(row_i, 0).text().strip()
                    for row_i in range(table.rowCount())]

        analysis_list.setCurrentRow(1)
        QTest.keyClick(analysis_list, Qt.Key.Key_Return)
        self.assertEqual(rows(lower_table), [
            "Step input", "overshoot (%)", "undershoot (%)",
            "rise time (s)"])
        analysis_list.setCurrentRow(0)
        tab.add_button.click()
        analysis_list.setCurrentRow(1)
        greater_table.analyses_dropped.emit()
        self.assertEqual(rows(greater_table), [
            "Bode, Nichols", "gain margin (dB)", "phase margin (deg)",
            "Bode mid", "gain margin (dB)", "phase margin (deg)"])
        self.assertEqual([analysis_list.item(row_i).text()
                          for row_i in range(analysis_list.count())],
                         ["Maps"])
        # The Tab key goes from one box to the next.
        box = greater_table.cellWidget(1, 1)
        box.setFocus()
        QTest.keyClicks(box, "6")
        QTest.keyClick(box, Qt.Key.Key_Tab)
        self.assertIs(window.focusWidget(), greater_table.cellWidget(1, 2))
        QTest.keyClicks(window.focusWidget(), "3")
        greater_table.cellWidget(1, 3).activated.emit(1)
        criterion = window.controller.criteria_dict["Bode, Nichols"][0]
        self.assertEqual(
            (criterion.satisfactory_f, criterion.unacceptable_f,
             criterion.nan_result_str), (6.0, 3.0, "acceptable"))
        self.assertEqual(greater_table.cellWidget(1, 3).currentText(),
                         "Acceptable")
        # LLFR-00639: a skipped row is grey and locked, with its values.
        color = greater_table.item(1, 0).foreground().color()
        skip_box = greater_table.cellWidget(1, 5)
        self.assertFalse(skip_box.isChecked())
        for is_skipped_b in (True, False):
            skip_box.click()
            criterion = window.controller.criteria_dict["Bode, Nichols"][0]
            self.assertEqual(criterion.is_skipped_b, is_skipped_b)
            self.assertEqual(skip_box.isChecked(), is_skipped_b)
            self.assertEqual(criterion.satisfactory_f, 6.0)
            self.assertEqual(greater_table.cellWidget(1, 1).text(), "6")
            for column_i in range(1, 5):
                self.assertEqual(
                    greater_table.cellWidget(1, column_i).isEnabled(),
                    not is_skipped_b)
            self.assertTrue(skip_box.isEnabled())
            self.assertEqual(
                greater_table.item(1, 0).foreground().color() != color,
                is_skipped_b)
        window.show_problem = mock.Mock()
        box = greater_table.cellWidget(2, 1)
        box.setFocus()
        QTest.keyClicks(box, "abc")
        QTest.keyClick(box, Qt.Key.Key_Tab)
        window.show_problem.assert_called_once()
        self.assertEqual(box.text(), "")
        greater_table.clearSelection()
        lower_table.clearSelection()
        self.assertFalse(tab.remove_button.isEnabled())
        greater_table.selectRow(5)
        tab.remove_button.click()
        self.assertEqual(rows(greater_table), [
            "Bode, Nichols", "gain margin (dB)", "phase margin (deg)"])
        self.assertEqual(analysis_list.count(), 2)

    @covers("LLFR-00542", "LLFR-00560", "LLFR-00565", "LLFR-00186")
    def test_the_file(self) -> None:
        """The dialogs, and the question before changes are lost.

        Inputs: none.
        Outputs: none.
        """
        window = self.window
        window.controller.add_analyses(["Bode"])
        window.ask_unsaved = mock.Mock(return_value="cancel")
        self.assertFalse(window.close())
        self.assertFalse(self.main_window.close())
        put_definitions(window.controller, [BODE])
        with mock.patch.object(window, "ask_save_path",
                               return_value=self.path_str) as ask_path:
            window.save_button.click()
            window.save_button.click()
        self.assertEqual(ask_path.call_args_list[0].args[2],
                         "CustomAnalysisAndCriteria_new.mat")
        self.assertEqual(ask_path.call_args_list[1].args[2], self.path_str)
        self.assertEqual(read_custom_analyses(self.path_str), (BODE,))
        for view, function_str in ((window, "ask_custom_to_edit"),
                                   (self.app.analysis_view,
                                    "ask_custom_file")):
            with mock.patch.object(view, "ask_open_path") as ask_path:
                getattr(view, function_str)()
            self.assertIn("(CustomAnalysisAndCriteria_*.mat "
                          "CustomAnalysis_*.mat)",
                          ask_path.call_args.args[1])
        self.assertTrue(window.close())

    @covers("LLFR-00566", "LLFR-00567", "LLFR-00571", "LLFR-00545",
            "LLFR-00576", "LLFR-00562", "LLFR-00188")
    def test_the_choice_in_the_panel(self) -> None:
        """Below the manager; its name opens the window.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint
        panel = self.panel
        self.assertEqual(panel.custom_button.icon_name_str, "custom")
        self.assertEqual(panel.custom_button.text(), "")
        self.assertIn("Custom analyses", panel.custom_button.toolTip())
        top_list = [button.mapTo(panel, QPoint(0, 0)).y() for button in (
            panel.manager_button, panel.custom_button)]
        self.assertLess(0, top_list[1] - top_list[0])
        self.assertLess(top_list[1] - top_list[0], 50)
        self.assertEqual(panel.custom_label.full_text_str,
                         "No custom analyses or criteria")
        self.assertFalse(panel.remove_custom_button.isEnabled())
        write_custom_analyses(self.path_str, [BODE])
        self.app.analysis_view.ask_custom_file = lambda: self.path_str
        panel.custom_button.click()
        self.assertEqual(panel.custom_label.full_text_str,
                         "CustomAnalysisAndCriteria_a.mat")
        self.window.close_without_question()
        panel.custom_label.follow_link()
        window = self.app.custom_window
        self.assertTrue(window.isVisible())
        self.assertEqual(window.controller.definition_list, [BODE])
        # What the window saves is in the panel at once.
        window.controller.set_text(0, "other")
        window.ask_custom_to_save = lambda path_str: path_str
        window.ask_replacement = lambda path_str: True
        window.save_button.click()
        custom_tuple = self.app.analysis_controller.custom_analyses(
            self.path_str)
        self.assertEqual(custom_tuple[0].name_str, "Bode other")
        panel.show_analysis(AnalysisState(
            "/x/a.m", (SisoModel("BL", "broken loop"),),
            custom_path_str=self.path_str, custom_tuple=custom_tuple))
        panel.siso_list.selectAll()
        name_list = [panel.analysis_list.item(row_i).text()
                     for row_i in range(panel.analysis_list.count())]
        self.assertEqual(name_list[-1], "Bode other")
        self.assertEqual(len(name_list), 5)
        panel.remove_custom_button.click()
        self.assertFalse(panel.remove_custom_button.isEnabled())
        self.assertEqual(panel.analysis_list.count(), 0)
