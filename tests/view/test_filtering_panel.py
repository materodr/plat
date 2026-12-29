"""Tests of the filtering panel and the model lists (HLFR-00046 to 64)."""

import dataclasses
import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import (
    write_model, write_sample_filter, write_sample_index)
from tests.support import covers, get_qt_application, requires_qt

from model.analysis import AnalysisElement
from model.session import FilterChoice


@requires_qt
class FilteringPanelTest(unittest.TestCase):
    """Use the panel of the main window on two models."""

    def setUp(self) -> None:
        """Write the files and show the main window.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = os.path.join(folder.name, "models")
        write_model(self.folder_str, "plm_a.mat", 0.0, 1.0)
        write_model(self.folder_str, "x/plm_b.mat", 10.0, 2.0)
        self.index_str = write_sample_index(
            os.path.join(folder.name, "Index_a.mat"),
            {"plm_a.mat": [0.0, 1.0], "plm_b.mat": [10.0, 2.0],
             "plm_lost.mat": [0.0, 1.0]})
        self.filter_str = write_sample_filter(
            os.path.join(folder.name, "EnvFilter_a.mat"), [0.0, 10.0, 20.0])
        self.application = get_qt_application()
        import main
        self.app = main.App()
        self.window = self.app.main_window
        self.panel = self.window.filtering_panel
        self.view = self.app.filtering_controller.view
        self.view.ask_folder = mock.Mock(return_value=self.folder_str)
        self.window.show()
        self.addCleanup(self.close_window)

    def close_window(self) -> None:
        """Close the window without questions.

        Inputs: none.
        Outputs: none.
        """
        self.window.may_close = None
        self.window.close()

    def choose_all(self) -> None:
        """Choose the folder, the index and the filter.

        Inputs: none.
        Outputs: none.
        """
        self.panel.folder_button.click()
        for button, path_str in ((self.panel.index_button, self.index_str),
                                 (self.panel.envelope_button,
                                  self.filter_str)):
            self.view.ask_open_path = mock.Mock(return_value=path_str)
            button.click()

    def numbers(self) -> list:
        """Return the numbers of the panel.

        Inputs: none.
        Outputs: their texts, from top to bottom.
        """
        button_list = sorted(self.panel.number_button_dict.values(),
                             key=lambda button: button.y())
        return [button.text() for button in button_list]

    @covers("LLFR-00095", "LLFR-00115", "LLFR-00125", "LLFR-00126",
            "LLFR-00128", "LLFR-00130", "LLFR-00255")
    def test_the_choices_and_the_numbers(self) -> None:
        """The names, the numbers and the buttons follow the choices.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        self.assertEqual(self.numbers(), ["–"] * 4)
        self.assertTrue(panel.envelope_button.isEnabled())
        self.assertFalse(panel.add_button.isEnabled())
        panel.folder_button.click()
        self.assertEqual(self.numbers(), ["2", "2", "2", "2"])
        self.assertTrue(panel.add_button.isEnabled())
        self.view.ask_open_path = mock.Mock(return_value=self.filter_str)
        panel.envelope_button.click()
        self.assertEqual(self.numbers(), ["2", "2", "–", "–"])
        self.assertEqual(panel.tick_list.count(), 3)
        self.assertFalse(panel.add_button.isEnabled())
        self.choose_all()
        self.assertEqual(self.numbers(), ["2", "2", "2", "2"])
        self.assertTrue(panel.add_button.isEnabled())
        self.assertEqual([label.full_text_str for label in (
            panel.folder_label, panel.index_label, panel.envelope_label)],
            ["models", "Index_a.mat", "EnvFilter_a.mat"])

    @covers("LLFR-00156")
    def test_the_names_are_blue_and_underlined(self) -> None:
        """Only the names have the look, also in the filter set.

        Inputs: none.
        Outputs: none.
        """
        from view.rich_text_delegate import HTML_ROLE_I
        from view.widgets import file_name_html
        panel = self.panel
        self.assertEqual(panel.index_label.text(), "No index chosen")
        self.choose_all()
        panel.add_button.click()
        self.assertIn("underline", file_name_html("a"))
        self.assertIn(file_name_html("Index_a.mat"),
                      panel.index_label.text())
        html_str = panel.filter_set_list.item(0).data(HTML_ROLE_I)
        for name_str in ("models", "Index_a.mat", "EnvFilter_a.mat"):
            self.assertIn(f": {file_name_html(name_str)}", html_str)
        self.application.processEvents()
        row_height_i = panel.filter_set_list.visualItemRect(
            panel.filter_set_list.item(0)).height()
        self.assertGreater(row_height_i,
                           4 * panel.filter_set_list.fontMetrics().height())

    @covers("LLFR-00163")
    def test_the_descriptions_are_only_tips(self) -> None:
        """No label repeats what the tip of a number says.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QLabel
        tip_list = [button.toolTip() for button
                    in self.panel.number_button_dict.values()]
        self.assertEqual(tip_list, [
            "Models in the folder",
            "Models in both the folder and the index",
            "Models passing the envelope filter",
            "Models passing the configuration filter"])
        for label in self.panel.findChildren(QLabel):
            self.assertNotIn(label.text(), tip_list)

    @covers("LLFR-00159", "LLFR-00160", "LLFR-00161", "LLFR-00162")
    def test_the_rejected_models_and_the_menu(self) -> None:
        """The menu copies the name and explains only a rejection.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        from view.model_list_window import ModelListWindow
        write_sample_filter(self.filter_str, [0.0, 10.0], (0.0, 1.5))
        self.choose_all()
        self.panel.number_button_dict["envelope_list"].click()
        window = self.window.findChildren(ModelListWindow)[-1]
        self.addCleanup(window.close)
        self.assertEqual(
            [window.tab_bar.tabText(tab_i) for tab_i in range(2)],
            ["Passed (1)", "Rejected (1)"])

        def open_menu() -> list:
            """Click the first line with the right button.

            Inputs: none.
            Outputs: the actions of the menu.
            """
            rectangle = window.table_view.visualRect(
                window.model_table.index(0, 0))
            with mock.patch("view.model_list_window.QMenu.popup"):
                window.table_view.customContextMenuRequested.emit(
                    rectangle.center())
            from PyQt6.QtWidgets import QMenu
            return window.findChildren(QMenu)[-1].actions()

        copy_action, = open_menu()
        self.assertEqual(copy_action.text(), "Copy name")
        window.tab_bar.setCurrentIndex(1)
        copy_action, reason_action = open_menu()
        copy_action.trigger()
        # Only the name, although the line shows x/plm_b.mat.
        self.assertEqual(self.application.clipboard().text(), "plm_b.mat")
        shown_list = []
        with mock.patch.object(
                QMessageBox, "exec",
                lambda box: shown_list.append(box.informativeText())):
            reason_action.trigger()
        self.assertEqual(shown_list, ["Alt is 2, above the maximum of 1.5."])

    @covers("LLFR-00137", "LLFR-00166")
    def test_the_four_blocks(self) -> None:
        """Each number is beside its choice, and a line ends each block.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFrame
        self.application.processEvents()
        panel = self.panel
        line_list = sorted(panel.findChildren(QFrame, "thin_line"),
                           key=lambda line: line.y())
        self.assertEqual(len(line_list), 4)
        number_dict = panel.number_button_dict
        button_list = [panel.folder_button, panel.index_button,
                       panel.envelope_button]
        expected_list = [
            panel.folder_button, line_list[0], panel.index_button,
            line_list[1], panel.envelope_button, line_list[2],
            number_dict["configuration_list"], panel.tick_list,
            line_list[3], panel.add_button, panel.filter_set_list]
        for height_i in (800, 300):
            self.window.resize(1200, height_i)
            self.application.processEvents()
            for upper, lower in zip(expected_list, expected_list[1:]):
                self.assertLess(upper.geometry().bottom(),
                                lower.geometry().top())
            for button, field_str in zip(button_list, (
                    "folder_list", "both_list", "envelope_list")):
                number_button = number_dict[field_str]
                self.assertEqual(number_button.geometry().bottom(),
                                 button.geometry().bottom())
                self.assertGreater(number_button.x(), button.x())

    @covers("LLFR-00168", "LLFR-00169", "LLFR-00172",
            "LLFR-00184")
    def test_the_names_the_small_box_and_the_icons(self) -> None:
        """Names end with their buttons, and the box stays low.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        self.choose_all()
        self.window.resize(1800, 1000)
        self.application.processEvents()
        panel = self.panel
        for button, label in (
                (panel.folder_button, panel.folder_label),
                (panel.index_button, panel.index_label),
                (panel.envelope_button, panel.envelope_label)):
            self.assertEqual(label.geometry().bottom(),
                             button.geometry().bottom())
            self.assertTrue(label.alignment() & Qt.AlignmentFlag.AlignBottom)
        self.assertEqual(panel.tick_list.width(),
                         panel.filter_set_list.width())
        self.assertLessEqual(panel.tick_list.height(), 110)
        for button in (panel.add_button, panel.remove_button,
                       panel.save_set_button, panel.open_set_button):
            self.assertEqual(button.text(), "")
            self.assertIn("set", button.toolTip())
            self.assertFalse(button.icon().isNull())

    @covers("LLFR-00176", "LLFR-00177")
    def test_the_icons_of_the_choices(self) -> None:
        """Icons without the pencil, names in the tips and clear texts.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtGui import QIcon
        from view.icons import IconEngine
        panel = self.panel
        self.assertEqual(
            [label.full_text_str for label in (
                panel.folder_label, panel.index_label,
                panel.envelope_label)],
            ["No model folder chosen", "No index chosen",
             "No envelope filter chosen"])
        self.assertIn("Choose the envelope filter",
                      panel.envelope_button.toolTip())
        self.choose_all()
        for button, icon_str, name_str in (
                (panel.folder_button, "open", "Model folder"),
                (panel.index_button, "index", "Index"),
                (panel.envelope_button, "envelope_filter",
                 "Envelope filter")):
            self.assertEqual(button.text(), "")
            self.assertIn(name_str, button.toolTip())
            self.assertNotIn("first", button.toolTip())
            self.assertEqual(button.icon().pixmap(24).toImage(),
                             QIcon(IconEngine(icon_str)).pixmap(24).toImage())

    @covers("LLFR-00167")
    def test_a_second_click_replaces_the_window(self) -> None:
        """Only one window for each number stays open.

        Inputs: none.
        Outputs: none.
        """
        from view.model_list_window import ModelListWindow
        self.choose_all()
        for field_str in ("folder_list", "both_list", "folder_list"):
            self.panel.number_button_dict[field_str].click()
        open_list = [window for window
                     in self.window.findChildren(ModelListWindow)
                     if window.isVisible()]
        for window in open_list:
            self.addCleanup(window.close)
        self.assertEqual([window.windowTitle() for window in open_list],
                         ["Models in both the folder and the index",
                          "Models in the folder"])

    @covers("LLFR-00121", "LLFR-00122", "LLFR-00125")
    def test_the_tick_boxes(self) -> None:
        """All start ticked, also one without models, and they filter.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        self.choose_all()
        item_list = [self.panel.tick_list.item(row_i) for row_i
                     in range(self.panel.tick_list.count())]
        self.assertEqual([item.text() for item in item_list],
                         ["flap 0", "flap 10", "flap 20"])
        self.assertTrue(all(item.checkState() == Qt.CheckState.Checked
                            for item in item_list))
        item_list[0].setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(self.numbers()[2:], ["2", "1"])

    @covers("LLFR-00131", "LLFR-00132")
    def test_the_filter_set(self) -> None:
        """The list is the last part and describes each element.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        self.panel.add_button.click()
        self.assertEqual(self.panel.filter_set_list.item(0).text(),
                         "Folder: models\nIndex: Index_a.mat\n"
                         "Envelope filter: EnvFilter_a.mat\n"
                         "Configurations: flap0, flap10, flap20")
        self.application.processEvents()
        bottom_i = self.panel.filter_set_list.geometry().bottom()
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QWidget
        self.assertEqual(bottom_i, max(
            child.geometry().bottom() for child in self.panel.findChildren(
                QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly)))

    @covers("LLFR-00649", "LLFR-00650", "LLFR-00651", "LLFR-00652")
    def test_the_elements_of_both_sets_are_dragged(self) -> None:
        """They go to the blue line and stay selected.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QMimeData, QPointF, Qt
        from PyQt6.QtGui import QDragMoveEvent, QDropEvent
        session_controller = self.app.session_controller
        window = self.app.main_window
        session_controller.change_session(dataclasses.replace(
            session_controller.session,
            filter_set_tuple=tuple(FilterChoice(f"/x/{name_str}")
                                   for name_str in "abcd"),
            analysis_set_tuple=tuple(
                AnalysisElement("/x/m.m", name_str, "Bode")
                for name_str in "abcd")))
        self.application.processEvents()
        for set_list, names in (
                (window.filtering_panel.filter_set_list, lambda: [
                    choice.folder_path_str[-1] for choice
                    in session_controller.session.filter_set_tuple]),
                (window.analysis_panel.analysis_set_list, lambda: [
                    element.siso_name_str for element
                    in session_controller.session.analysis_set_tuple])):
            set_list.item(0).setSelected(True)
            set_list.item(2).setSelected(True)
            set_list.scrollToBottom()
            bottom_i = set_list.block_rect(3).bottom() - 1
            mime_data = QMimeData()
            for source, order_str in ((window, "abcd"), (set_list, "bdac")):
                for event_type in (QDragMoveEvent, QDropEvent):
                    point = QPointF(10, bottom_i)
                    event = event_type(
                        point.toPoint() if event_type is QDragMoveEvent
                        else point, Qt.DropAction.CopyAction, mime_data,
                        Qt.MouseButton.LeftButton,
                        Qt.KeyboardModifier.NoModifier)
                    event.source = lambda source=source: source
                    if event_type is QDragMoveEvent:
                        set_list.dragMoveEvent(event)
                        self.assertEqual(
                            set_list.drop_row_i,
                            4 if source is set_list else None)
                    else:
                        set_list.dropEvent(event)
                    self.assertEqual(event.isAccepted(), source is set_list)
                self.application.processEvents()
                self.assertIsNone(set_list.drop_row_i)
                self.assertEqual(names(), list(order_str))
            self.assertEqual(set_list.selected_positions(), [2, 3])
            set_list.place_elements(
                self.app.filtering_controller.place_in_set
                if set_list is window.filtering_panel.filter_set_list
                else self.app.analysis_controller.place_in_set, [2, 3], 0)
            self.assertEqual(names(), list("acbd"))
            self.assertEqual(set_list.selected_positions(), [0, 1])
            window.lock_choices(True)
            self.assertFalse(set_list.isEnabled())
            window.lock_choices(False)

    @covers("LLFR-00143", "LLFR-00144")
    def test_the_selected_element_is_removed(self) -> None:
        """The button works while an element is selected.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        self.assertFalse(panel.remove_button.isEnabled())
        panel.folder_button.click()
        panel.add_button.click()
        self.choose_all()
        panel.add_button.click()
        self.assertFalse(panel.remove_button.isEnabled())
        panel.filter_set_list.item(0).setSelected(True)
        self.assertTrue(panel.remove_button.isEnabled())
        panel.remove_button.click()
        self.assertEqual(panel.filter_set_list.count(), 1)
        self.assertIn("EnvFilter_a.mat", panel.filter_set_list.item(0).text())
        self.assertFalse(panel.remove_button.isEnabled())
        for button in (panel.add_button, panel.remove_button):
            self.assertFalse(button.icon().isNull())

    @covers("LLFR-00100", "LLFR-00101", "LLFR-00102", "LLFR-00103",
            "LLFR-00104", "LLFR-00105", "LLFR-00106")
    def test_the_model_list_window(self) -> None:
        """A click opens the list, which the search box filters.

        Inputs: none.
        Outputs: none.
        """
        from view.model_list_window import ModelListWindow
        self.choose_all()
        self.panel.number_button_dict["folder_list"].click()
        window = self.window.findChildren(ModelListWindow)[-1]
        self.addCleanup(window.close)
        self.assertEqual(window.windowTitle(), "Models in the folder")

        def rows() -> list:
            """Return the texts of the table.

            Inputs: none.
            Outputs: the text of each row.
            """
            table = window.model_table
            self.assertEqual(table.columnCount(), 1)
            return [table.data(table.index(row_i, 0))
                    for row_i in range(table.rowCount())]

        all_list = ["plm_a.mat", "x/plm_b.mat"]
        self.assertFalse(window.tab_bar.isVisible())
        self.assertEqual(rows(), all_list)
        window.search_box.setText("x")
        self.assertEqual(rows(), all_list[1:])
        window.search_box.setText("zz")
        self.assertTrue(window.no_match_label.isVisible())
        self.assertEqual(window.no_match_label.text(), "No matching models")
        window.search_box.setText(" ")
        self.assertEqual(rows(), all_list)
        self.assertTrue(window.table_view.isVisible())
        self.assertGreaterEqual(window.search_box.geometry().top(),
                                window.table_view.geometry().bottom())

    @covers("LLFR-00099", "LLFR-00102", "LLFR-00127")
    def test_the_missing_models_have_their_tabs(self) -> None:
        """The window of both shows also the missing models.

        Inputs: none.
        Outputs: none.
        """
        from view.model_list_window import ModelListWindow
        write_model(self.folder_str, "plm_new.mat", 0.0, 1.0)
        self.choose_all()
        self.panel.number_button_dict["both_list"].click()
        window = self.window.findChildren(ModelListWindow)[-1]
        self.addCleanup(window.close)
        self.assertTrue(window.tab_bar.isVisible())
        self.assertEqual(
            [window.tab_bar.tabText(tab_i) for tab_i in range(3)],
            ["In both (2)", "Missing from the folder (1)",
             "Missing from the index (1)"])
        table = window.model_table
        for tab_i, expected_str in ((1, "plm_lost.mat"), (2, "plm_new.mat")):
            window.tab_bar.setCurrentIndex(tab_i)
            self.assertEqual(table.rowCount(), 1)
            self.assertEqual(table.data(table.index(0, 0)), expected_str)
        # The search stays when the user changes the tab.
        window.search_box.setText("new")
        window.tab_bar.setCurrentIndex(0)
        self.assertTrue(window.no_match_label.isVisible())

    @covers("LLFR-00426", "LLFR-00427")
    def test_the_dialogs_of_the_filter_set(self) -> None:
        """An old file can be opened, and is saved with the new extension.

        Inputs: none.
        Outputs: none.
        """
        view = self.view
        with mock.patch.object(view, "ask_save_path") as ask_save, \
                mock.patch.object(view, "ask_open_path") as ask_open:
            for old_str, proposed_str in (
                    ("", "filter_set.platfilter"),
                    ("/x/a.platfilter", "/x/a.platfilter"),
                    ("/x/a.b.platbatch", "/x/a.b.platfilter")):
                view.ask_set_to_save(old_str)
                self.assertEqual(ask_save.call_args.args[1:], (
                    "plat filter set (*.platfilter)", proposed_str))
            view.ask_set_to_open()
            self.assertIn("(*.platfilter *.platbatch)",
                          ask_open.call_args.args[1])


if __name__ == "__main__":
    unittest.main()
