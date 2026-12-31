"""Tests of the documentation panel and its windows (HLFR-00139)."""

import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import sample_filter, write_sample_filter
from tests.support import covers, get_qt_application, requires_qt

from model.criteria import Criterion
from model.custom_analysis import CustomContent, write_custom_file
from model.session import FORMAT_TUPLE, WORD_FORMAT_STR
from model.session_file import session_from_dict, session_to_dict
from model.table_definition import write_definition


@requires_qt
class DocumentationPanelTest(unittest.TestCase):
    """Use the panel in the main window."""

    def setUp(self) -> None:
        """Show the app, whose generation only waits.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.application = get_qt_application()
        import app
        self.app = app.App()
        self.window = self.app.main_window
        self.panel = self.window.documentation_panel
        self.controller = self.app.documentation_controller
        self.view = self.controller.view
        self.background_list = []
        self.view.run_in_background = (
            lambda task, when_done: self.background_list.append(when_done))
        self.window.show()
        self.application.processEvents()
        self.addCleanup(self.close_window)

    def close_window(self) -> None:
        """Close all the windows without questions.

        Inputs: none.
        Outputs: none.
        """
        # A window that a test left open would take the focus from the next.
        for window in (self.app.index_window, self.app.envelope_window,
                       self.app.definition_window, self.app.custom_window):
            if window is not None:
                window.hide()
        for window in (self.app.envelope_window, self.app.definition_window):
            if window is not None:
                window.close_without_question()
        self.controller.cancel_generation()
        self.window.may_close = None
        self.window.close()

    def click_name(self, label) -> None:
        """Click the name of a file.

        Inputs:
            label: the ElidedLabel.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        self.application.processEvents()
        QTest.mouseClick(label, Qt.MouseButton.LeftButton,
                         pos=QPoint(8, label.height() - 8))

    @covers("LLFR-00430", "LLFR-00431", "LLFR-00432", "LLFR-00434",
            "LLFR-00435", "LLFR-00436", "LLFR-00437", "LLFR-00438",
            "LLFR-00469")
    def test_the_blocks_at_the_start(self) -> None:
        """Four blocks with their lines, PDF marked and nothing chosen.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint
        from PyQt6.QtWidgets import QFrame
        panel = self.panel
        line_list = panel.findChildren(QFrame, "thin_line")
        self.assertEqual(len(line_list), 3)
        pdf_box, word_box = panel.format_box_dict.values()
        self.assertEqual([button.text() for button
                          in (pdf_box, word_box)], ["PDF", "Word"])

        def height_of(widget) -> int:
            """Return how far a widget is from the top.

            Inputs:
                widget: a part of the panel.
            Outputs: the distance, in pixels.
            """
            return widget.mapTo(panel, QPoint(0, 0)).y()

        height_list = [height_of(widget) for widget in (
            panel.folder_button, line_list[0], pdf_box, panel.tables_box,
            line_list[1], panel.sub_filter_button, panel.definition_button,
            line_list[2], panel.play_button)]
        self.assertEqual(height_list, sorted(height_list))
        self.assertEqual(height_of(pdf_box), height_of(word_box))
        self.assertEqual(height_of(panel.play_button),
                         height_of(panel.cancel_button))
        self.assertTrue(pdf_box.isChecked())
        self.assertFalse(word_box.isChecked())
        self.assertTrue(panel.tables_box.isChecked())
        self.assertEqual(panel.tables_box.text(),
                         "Create the summary tables")
        self.assertIn("No results folder", panel.folder_label.full_text_str)
        for button, icon_str in (
                (panel.folder_button, "open"),
                (panel.sub_filter_button, "envelope_filter"),
                (panel.definition_button, "columns"),
                (panel.play_button, "play"),
                (panel.cancel_button, "cancel")):
            self.assertEqual(button.icon_name_str, icon_str)
            self.assertEqual(button.text(), "")
            self.assertIn(button.accessibleName(), button.toolTip())

    @covers("LLFR-00433", "LLFR-00435", "LLFR-00439", "LLFR-00444")
    def test_the_user_chooses(self) -> None:
        """Each control changes the session, which the panel shows.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        self.view.ask_results_folder = lambda: self.root_str
        panel.folder_button.click()
        self.assertEqual(panel.folder_label.full_text_str,
                         os.path.basename(self.root_str))
        pdf_box, word_box = panel.format_box_dict.values()
        word_box.click()
        self.assertTrue(pdf_box.isChecked())
        self.assertEqual(self.controller.choice().format_tuple, FORMAT_TUPLE)
        pdf_box.click()
        panel.tables_box.click()
        choice = self.controller.choice()
        self.assertEqual(choice.format_tuple, (WORD_FORMAT_STR,))
        self.assertFalse(choice.creates_tables_b)
        self.assertFalse(panel.remove_definition_button.isEnabled())
        definition_str = os.path.join(self.root_str,
                                      "SummaryTableDefinition_d.mat")
        write_definition(definition_str, ["eas"])
        self.view.ask_definition = lambda: definition_str
        panel.definition_button.click()
        self.assertEqual(panel.definition_label.full_text_str,
                         "SummaryTableDefinition_d.mat")
        panel.remove_definition_button.click()
        self.assertEqual(self.controller.choice().definition_path_str, "")

    @covers("LLFR-00625", "LLFR-00626", "LLFR-00627", "LLFR-00628",
            "LLFR-00629", "LLFR-00443", "LLFR-00565")
    def test_the_criteria(self) -> None:
        """Directly below the folder; the name opens the window.

        Inputs: none.
        Outputs: none.
        """
        panel = self.panel
        self.assertEqual(panel.criteria_label.full_text_str, "No criteria")
        self.assertEqual(panel.criteria_button.accessibleName(),
                         "Custom analyses and criteria")
        self.assertGreater(panel.criteria_button.y(),
                           panel.folder_button.y())
        self.assertLess(panel.criteria_button.y(), panel.tables_box.y())
        path_str = os.path.join(self.root_str,
                                "CustomAnalysisAndCriteria_a.mat")
        self.view.ask_criteria = lambda: path_str
        self.view.show_file_problem = mock.Mock()
        panel.criteria_button.click()
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.controller.choice().criteria_path_str, "")
        write_custom_file(path_str, CustomContent((), (Criterion(
            "Maps", "lowest damping", 0.5, 0.2),)))
        panel.criteria_button.click()
        self.assertEqual(self.controller.choice().criteria_path_str,
                         path_str)
        session = self.app.session_controller.session
        self.assertEqual(session_from_dict(session_to_dict(session)), session)
        self.click_name(panel.criteria_label)
        custom_window = self.app.custom_window
        self.addCleanup(custom_window.close_without_question)
        self.assertEqual(custom_window.controller.custom_path_str, path_str)
        self.assertEqual(list(custom_window.controller.criteria_dict),
                         ["Maps"])
        panel.remove_criteria_button.click()
        self.assertEqual(self.controller.choice().criteria_path_str, "")
        self.assertFalse(panel.remove_criteria_button.isEnabled())

    @covers("LLFR-00441", "LLFR-00183", "LLFR-00147")
    def test_the_files_that_the_dialogs_offer(self) -> None:
        """Only those with the right prefix.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        self.app.open_definition_window()
        for ask, pattern_str in (
                (self.view.ask_sub_filter, "(EnvFilter_*.mat)"),
                (self.view.ask_definition, "(SummaryTableDefinition_*.mat)"),
                (self.app.definition_window.ask_definition_to_edit,
                 "(SummaryTableDefinition_*.mat)")):
            with mock.patch.object(QFileDialog, "getOpenFileName",
                                   return_value=("", "")) as dialog:
                ask()
            self.assertTrue(dialog.call_args.args[3].endswith(pattern_str))

    def check_created_label(self, label) -> None:
        """Click on a created file with both buttons (LLFR-00656).

        Inputs:
            label: the name of the file.
        Outputs: none.
        """
        from view import file_manager
        from view.file_dialogs import FileDialogs
        with mock.patch.object(file_manager.QDesktopServices, "openUrl",
                               return_value=True) as open_url:
            label.follow_link()
            self.assertEqual(open_url.call_args.args[0].toLocalFile(),
                             os.path.abspath(label.path_str))
            with mock.patch.object(FileDialogs,
                                   "show_file_problem") as show_problem:
                open_url.return_value = False
                label.follow_link()
                open_url.return_value = True
                label.path_str = "/lost/Documentation_a.pdf"
                label.follow_link()
            self.assertEqual(show_problem.call_count, 2)
            self.assertIn("/lost/Documentation_a.pdf",
                          show_problem.call_args.args[1])
        shown_list = []
        with mock.patch.object(label, "show_place",
                               lambda: shown_list.append(label.path_str)):
            action, = label.folder_menu().actions()
            self.assertEqual(action.text(), "Open the folder")
            action.trigger()
        self.assertEqual(shown_list, [label.path_str])

    @covers("LLFR-00880")
    def test_the_progress_during_the_warning(self) -> None:
        """The window is hidden, and comes when the user goes on.

        Inputs: none.
        Outputs: none.
        """
        self.controller.change_choice(results_folder_path_str=self.root_str)
        self.panel.play_button.click()
        self.assertTrue(self.view.progress_window.isVisible())
        self.controller.is_asking_b = True
        self.controller.show()
        self.assertIsNone(self.view.progress_window)
        self.assertFalse(self.panel.play_button.isEnabled())
        self.controller.is_asking_b = False
        self.controller.show()
        self.assertTrue(self.view.progress_window.isVisible())

    @covers("LLFR-00656", "LLFR-00657", "LLFR-00660",
            "LLFR-00478", "LLFR-00479", "LLFR-00480", "LLFR-00481",
            "LLFR-00483", "LLFR-00506", "LLFR-00507", "LLFR-00508")
    def test_the_generation(self) -> None:
        """What is locked, the progress window and the created files.

        Inputs: none.
        Outputs: none.
        """
        panel, top_panel = self.panel, self.window.top_panel
        self.controller.change_choice(results_folder_path_str=self.root_str)
        panel.play_button.click()
        window = self.view.progress_window
        self.assertTrue(window.isVisible())
        self.assertFalse(window.isModal())
        locked_list = [panel.folder_button, panel.tables_box,
                       panel.definition_button, panel.sub_filter_button,
                       *panel.format_box_dict.values(),
                       top_panel.new_button, top_panel.open_button]
        self.assertFalse(any(widget.isEnabled() for widget in locked_list))
        self.assertIn("documentation", " ".join(
            self.app.execution_controller.missing_list()))
        run = self.controller.run
        run.name_list, run.done_i = ["one", "two", "three"], 1
        self.controller.show()
        _, bar = window.stage_list[0]
        self.assertEqual((bar.value(), bar.maximum()), (1, 3))
        self.assertEqual(window.case_label.full_text_str, "Case 2 of 3")
        self.assertEqual(window.name_label.full_text_str, "two")
        # Only a cancel, here and in the panel.
        self.assertEqual([button.text() for button in window.button_list],
                         ["Cancel"])
        self.assertFalse(panel.play_button.isEnabled())
        window.close()
        self.controller.show()
        self.assertFalse(window.isVisible())
        run.file_dict = {os.path.join(self.root_str, "Documentation_a.pdf"):
                         b"%PDF"}
        self.background_list.pop()(None, None)
        self.assertIsNone(self.view.progress_window)
        self.assertFalse(window.isVisible())
        self.assertTrue(all(widget.isEnabled() for widget in locked_list))
        self.assertEqual([label.full_text_str for label
                          in panel.created_label_list],
                         ["Documentation_a.pdf"])
        self.assertTrue(panel.created_title_label.isVisible())
        self.check_created_label(panel.created_label_list[0])
        panel.play_button.click()
        self.view.progress_window.cancel_button.click()
        self.assertIsNone(self.controller.run)
        self.assertIsNone(self.view.progress_window)
        panel.play_button.click()
        window = self.view.progress_window
        self.assertEqual(window.case_label.full_text_str,
                         "Looking for the results")
        window.cancel_button.click()
        self.assertIsNone(self.controller.run)
        self.assertFalse(window.isVisible())

    @covers("LLFR-00470", "LLFR-00471")
    def test_the_play_button_without_a_folder(self) -> None:
        """It looks unavailable, and a click says why.

        Inputs: none.
        Outputs: none.
        """
        self.view.show_problem = mock.Mock()
        self.assertEqual(self.panel.play_button.property("unavailable"),
                         "true")
        self.panel.play_button.click()
        self.view.show_problem.assert_called_once()

    @covers("LLFR-00504", "LLFR-00505", "LLFR-00511")
    def test_a_click_on_an_envelope_filter(self) -> None:
        """It is edited, and unsaved changes are never lost.

        Inputs: none.
        Outputs: none.
        """
        path_list = [os.path.join(self.root_str, f"EnvFilter_{name_str}.mat")
                     for name_str in "ab"]
        for path_str in path_list:
            write_sample_filter(path_str, [0.0], (0.0, 1.0))
        self.app.open_envelope_window()
        window = self.app.envelope_window
        self.assertEqual(window.file_label.full_text_str, "New filter")
        filtering_label = self.window.filtering_panel.envelope_label
        filtering_label.show_path(path_list[0])
        self.click_name(filtering_label)
        self.assertIs(self.app.envelope_window, window)
        self.assertEqual(window.file_label.full_text_str, "EnvFilter_a.mat")
        self.assertEqual(window.controller.envelope_filter,
                         sample_filter([0.0], (0.0, 1.0)))
        window.controller.add_breakpoint("flap", "5")
        window.ask_unsaved_filter = mock.Mock(return_value="cancel")
        self.click_name(filtering_label)
        window.ask_unsaved_filter.assert_not_called()
        self.controller.change_choice(sub_filter_path_str=path_list[1])
        self.click_name(self.panel.sub_filter_label)
        window.ask_unsaved_filter.assert_called_once()
        self.assertEqual(window.controller.filter_path_str, path_list[0])
        window.ask_unsaved_filter.return_value = "discard"
        self.click_name(self.panel.sub_filter_label)
        self.assertEqual(window.file_label.full_text_str, "EnvFilter_b.mat")
        # The name in the window itself leads to the folder.
        with mock.patch("view.widgets.show_in_file_manager",
                        return_value=True) as show_folder:
            self.click_name(window.file_label)
        show_folder.assert_called_once_with(path_list[1])

    @covers("LLFR-00442", "LLFR-00484", "LLFR-00485", "LLFR-00486",
            "LLFR-00487", "LLFR-00490", "LLFR-00491")
    def test_the_definition_window(self) -> None:
        """A click on the name opens it, and its lists change it.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(self.root_str, "SummaryTableDefinition_d.mat")
        write_definition(path_str, ["eas"])
        self.controller.change_choice(definition_path_str=path_str)
        self.click_name(self.panel.definition_label)
        window = self.app.definition_window
        self.assertEqual(window.windowTitle(), "Summary table definition")
        self.assertEqual(window.file_label.full_text_str,
                         "SummaryTableDefinition_d.mat")
        self.assertTrue(
            self.window.top_panel.summary_table_button.isChecked())
        self.assertEqual([button.icon_name_str for button in (
            window.new_button, window.save_button, window.open_button)],
            ["new", "save", "open"])
        window.controller.index_variable_list = ["eas", "Alt", "mach"]
        window.controller.refresh()
        window.variable_search_box.setText("al")
        self.assertEqual(window.available_list.count(), 1)
        window.available_list.selectAll()
        window.add_button.click()
        self.assertEqual(window.controller.variable_list, ["eas", "Alt"])
        window.definition_list.item(0).setSelected(True)
        window.remove_button.click()
        self.assertEqual([window.definition_list.item(row_i).text()
                          for row_i in range(window.definition_list.count())],
                         ["Alt"])
        with mock.patch("view.widgets.show_in_file_manager",
                        return_value=True) as show_folder:
            self.click_name(window.file_label)
        show_folder.assert_called_once_with(path_str)

    @covers("LLFR-00513", "LLFR-00514", "LLFR-00515", "LLFR-00516",
            "LLFR-00493")
    def test_the_order_of_the_definition(self) -> None:
        """The buttons and a drag inside the list change it.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QMimeData, QPointF, Qt
        from PyQt6.QtGui import QDragMoveEvent, QDropEvent
        self.app.open_definition_window()
        window = self.app.definition_window
        controller, variable_list = window.controller, window.definition_list
        controller.add_variables(["a", "b", "c", "d"])
        controller.saved_list = ["a", "b", "c", "d"]
        for row_i in (1, 2):
            variable_list.item(row_i).setSelected(True)
        for button, order_str in (
                (window.up_button, "bcad"), (window.up_button, "bcad"),
                (window.down_button, "abcd"), (window.down_button, "adbc"),
                (window.down_button, "adbc")):
            button.click()
            self.assertEqual("".join(controller.variable_list), order_str)
            self.assertEqual(variable_list.names(), ["b", "c"])
        window.ask_unsaved_definition = mock.Mock(return_value="cancel")
        self.assertFalse(window.close())
        self.application.processEvents()

        def event_at(event_type, y_i: int, source=variable_list):
            """Make an event of a drag.

            Inputs:
                event_type: QDragMoveEvent or QDropEvent.
                y_i: the height of the mouse in the list.
                source: the list from which the drag comes.
            Outputs: the event.
            """
            point = QPointF(10, y_i)
            if event_type is QDragMoveEvent:
                point = point.toPoint()
            # Qt doesn't keep the data of the event alive.
            self.mime_data = QMimeData()
            event = event_type(
                point, Qt.DropAction.CopyAction, self.mime_data,
                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
            event.source = lambda: source
            return event

        first_rect = variable_list.visualItemRect(variable_list.item(0))
        plain_image = variable_list.grab().toImage()
        variable_list.dragMoveEvent(event_at(QDragMoveEvent, 1))
        self.assertEqual(variable_list.drop_row_i, 0)
        self.assertNotEqual(variable_list.grab().toImage(), plain_image)
        variable_list.dragMoveEvent(event_at(
            QDragMoveEvent, first_rect.bottom()))
        self.assertEqual(variable_list.drop_row_i, 1)
        variable_list.dropEvent(event_at(QDropEvent, first_rect.bottom()))
        self.assertIsNone(variable_list.drop_row_i)
        self.application.processEvents()
        self.assertEqual("".join(controller.variable_list), "abcd")
        self.assertEqual(variable_list.names(), ["b", "c"])
        variable_list.dropEvent(event_at(
            QDropEvent, variable_list.viewport().height() - 1))
        self.application.processEvents()
        self.assertEqual("".join(controller.variable_list), "adbc")
        # The variables of the index have no order of their own.
        available_list = window.available_list
        available_list.dragMoveEvent(event_at(
            QDragMoveEvent, 1, available_list))
        self.assertIsNone(available_list.drop_row_i)
        window.ask_unsaved_definition.return_value = "discard"

    @covers("LLFR-00515", "LLFR-00487")
    def test_a_clicked_variable_moves(self) -> None:
        """A click makes a variable the current one, unlike a selection.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.app.open_definition_window()
        window = self.app.definition_window
        window.controller.add_variables(["a", "b", "c"])
        self.application.processEvents()
        variable_list = window.definition_list
        QTest.mouseClick(
            variable_list.viewport(), Qt.MouseButton.LeftButton,
            pos=variable_list.visualItemRect(variable_list.item(1)).center())
        self.assertEqual(variable_list.currentItem().text(), "b")
        for button, order_str in ((window.up_button, "bac"),
                                  (window.down_button, "abc"),
                                  (window.down_button, "acb"),
                                  (window.remove_button, "ac")):
            QTest.mouseClick(button, Qt.MouseButton.LeftButton)
            self.assertEqual("".join(window.controller.variable_list),
                             order_str)

    @covers("LLFR-00190", "LLFR-00493")
    def test_the_definition_window_opens_and_closes(self) -> None:
        """No button has the focus, and unsaved changes keep it open.

        Inputs: none.
        Outputs: none.
        """
        self.window.top_panel.summary_table_button.click()
        window = self.app.definition_window
        window.activateWindow()
        self.application.processEvents()
        self.assertIs(window.focusWidget(), window)
        window.controller.add_variables(["eas"])
        window.ask_unsaved_definition = mock.Mock(return_value="cancel")
        self.assertFalse(window.close())
        self.assertFalse(self.window.close())
        self.assertTrue(self.window.isVisible())
        window.ask_unsaved_definition.return_value = "discard"
        self.assertTrue(window.close())


if __name__ == "__main__":
    unittest.main()
