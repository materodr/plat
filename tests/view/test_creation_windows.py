"""Tests of the two creation windows (HLFR-00007 to 11, 19 to 38)."""

import math
import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import (
    write_model, write_sample_filter, write_sample_index)
from tests.support import (
    REPOSITORY_ROOT_STR, covers, get_qt_application, requires_qt,
    wait_until)


class CreationWindowTest(unittest.TestCase):
    """Open the creation windows from the main window."""

    def setUp(self) -> None:
        """Show the main window and make a folder for the files.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.application = get_qt_application()
        import app
        self.app = app.App()
        self.app.main_window.show()
        self.addCleanup(self.close_window)

    def close_window(self) -> None:
        """Close the main window without questions.

        Inputs: none.
        Outputs: none.
        """
        # A window that a test left open would take the focus from the next.
        for window in (self.app.index_window, self.app.envelope_window,
                       self.app.definition_window, self.app.custom_window):
            if window is not None:
                window.hide()
        self.app.main_window.may_close = None
        self.app.main_window.close()


@requires_qt
class FocusTest(CreationWindowTest):
    """See which widget has the keyboard focus."""

    @covers("LLFR-00190")
    def test_no_button_has_the_focus_at_the_start(self) -> None:
        """A click gives it to a button, but the opening doesn't.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.app.open_index_window()
        self.app.open_envelope_window()
        self.app.open_custom_window()
        for window in (self.app.main_window, self.app.index_window,
                       self.app.envelope_window, self.app.custom_window):
            self.addCleanup(window.close)
            window.activateWindow()
            self.application.processEvents()
            self.assertIs(window.focusWidget(), window)
        window = self.app.main_window
        window.activateWindow()
        button = window.filtering_panel.folder_button
        with mock.patch.object(self.app.filtering_controller,
                               "choose_folder"):
            QTest.mouseClick(button, Qt.MouseButton.LeftButton)
        self.assertIs(window.focusWidget(), button)


@requires_qt
class ClosingTest(CreationWindowTest):
    """Close the app with an envelope filter that isn't saved."""

    @covers("LLFR-00013", "LLFR-00520")
    def test_the_filter_is_asked_about_once(self) -> None:
        """A cancel keeps both windows, and a second question never comes.

        Inputs: none.
        Outputs: none.
        """
        self.app.open_envelope_window()
        window = self.app.envelope_window
        self.addCleanup(window.close_without_question)
        window.controller.add_configuration_variables(["flap"])
        window.ask_unsaved_filter = mock.Mock(return_value="discard")
        leave_session = mock.Mock(return_value=False)
        self.app.session_controller.save_last_session = leave_session
        self.assertFalse(self.app.main_window.close())
        self.assertTrue(window.isVisible())
        self.assertEqual(
            list(window.controller.envelope_filter.breakpoint_dict),
            ["flap"])
        leave_session.return_value = True
        window.ask_unsaved_filter = mock.Mock(
            side_effect=["discard", "cancel"])
        self.assertTrue(self.app.main_window.close())
        self.application.processEvents()
        self.assertFalse(window.isVisible())
        window.ask_unsaved_filter.assert_called_once()


@requires_qt
class IndexWindowTest(CreationWindowTest):
    """Use the index creation window."""

    def setUp(self) -> None:
        """Open the window and write two models.

        Inputs: none.
        Outputs: none.
        """
        super().setUp()
        self.app.main_window.top_panel.index_button.click()
        self.window = self.app.index_window
        self.model_str = write_model(self.root_str, "plm_a.mat", 1.0, 2.0)
        write_model(self.root_str, "x/plm_b.mat", 1.0)

    @covers("LLFR-00014", "LLFR-00015", "LLFR-00016", "LLFR-00022")
    def test_the_start_button_appears_with_the_choices(self) -> None:
        """The buttons fill the choices, and then Start is shown.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(self.window.isVisible())
        self.assertEqual(self.window.windowTitle(), "Index creation")
        self.window.ask_open_path = mock.Mock(return_value=self.model_str)
        self.window.ask_folder = mock.Mock(return_value=self.root_str)
        self.assertFalse(self.window.start_button.isVisible())
        self.window.seed_button.click()
        self.assertFalse(self.window.start_button.isVisible())
        self.window.folder_button.click()
        self.assertTrue(self.window.start_button.isVisible())
        self.assertIn("2 models", self.window.models_label.full_text_str)

    @covers("LLFR-00017", "LLFR-00018")
    def test_several_files_can_be_selected(self) -> None:
        """The dialog for several files gives the models to index.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        with mock.patch.object(QFileDialog, "getOpenFileNames",
                               return_value=([self.model_str], "")):
            self.window.files_button.click()
        self.assertEqual(self.window.controller.path_list, ["plm_a.mat"])

    @covers("LLFR-00024", "LLFR-00025")
    def test_the_progress_window(self) -> None:
        """It shows both numbers, finishes by itself and can cancel.

        Inputs: none.
        Outputs: none.
        """
        from model.model_index import IndexCreation
        from view.index_window import CreationProgress
        creation = IndexCreation(["flap"], self.root_str,
                                 ["plm_a.mat", "x/plm_b.mat"])
        progress = CreationProgress(creation, self.window)
        self.assertEqual(progress.number_label.text(), "0 of 2 models")
        self.assertTrue(progress.exec())
        self.assertEqual(progress.number_label.text(), "2 of 2 models")
        creation = mock.Mock(processed_i=0, total_i=5)
        creation.is_finished.return_value = False
        progress = CreationProgress(creation, self.window)
        creation.process_next.side_effect = progress.cancel_button.click
        self.assertFalse(progress.exec())
        self.assertFalse(progress.timer.isActive())

    @covers("LLFR-00033", "LLFR-00039", "LLFR-00040")
    def test_the_warning_list(self) -> None:
        """Each skipped model has a row with its reason.

        Inputs: none.
        Outputs: none.
        """
        from view.index_window import WarningList
        warning_list = WarningList("Done", [
            ("x/plm_b.mat", "missing variables: Alt")], self.window)
        self.assertEqual([warning_list.table.item(0, column_i).text()
                          for column_i in range(2)],
                         ["x/plm_b.mat", "missing variables: Alt"])

    @covers("LLFR-00151")
    def test_the_window_stays_when_the_index_is_created(self) -> None:
        """It stays with and without an index.

        Inputs: none.
        Outputs: none.
        """
        from view.index_window import WarningList
        with mock.patch.object(WarningList, "exec") as shown:
            self.window.show_index_result("", 0, [])
            self.assertTrue(self.window.isVisible())
            self.window.show_index_result("/files/Index_a.mat", 2, [])
            self.assertTrue(self.window.isVisible())
        self.assertEqual(shown.call_count, 2)

    @covers("LLFR-00849")
    def test_the_windows_over_a_full_screen(self) -> None:
        """Without a full screen button, macOS shows them over it.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        self.app.open_index_window()
        self.app.open_envelope_window()
        self.app.open_custom_window()
        self.app.open_definition_window()
        for window in (self.app.index_window, self.app.envelope_window,
                       self.app.custom_window, self.app.definition_window):
            flags = window.windowFlags()
            self.assertTrue(flags & Qt.WindowType.CustomizeWindowHint)
            self.assertTrue(flags & Qt.WindowType.WindowCloseButtonHint)
            self.assertFalse(
                flags & Qt.WindowType.WindowFullscreenButtonHint)

    @covers("LLFR-00869")
    def test_the_window_is_attached_during_a_dialog(self) -> None:
        """It is attached before the dialog and let go after it.

        Inputs: none.
        Outputs: none.
        """
        event_list = []
        with mock.patch("view.file_dialogs.attach_window",
                        lambda widget: event_list.append("attach")), \
                mock.patch("view.file_dialogs.detach_window",
                           lambda widget: event_list.append("detach")):
            answer = self.window.run_dialog(
                lambda: event_list.append("dialog") or "answer")
            self.assertEqual(answer, "answer")
            self.assertEqual(event_list, ["attach", "dialog"])
            self.window.come_to_front()
            self.assertEqual(event_list, ["attach", "dialog", "detach"])

    @covers("LLFR-00869")
    def test_the_window_is_let_go_during_another_dialog(self) -> None:
        """Only its own dialogs keep it attached.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QApplication, QDialog
        own_dialog = QDialog(self.window)
        for dialog, is_let_go_b in (
                (own_dialog, False), (QDialog(own_dialog), False),
                (QDialog(self.window.parentWidget()), True)):
            with mock.patch.object(QApplication, "activeModalWidget",
                                   return_value=dialog), \
                    mock.patch("view.file_dialogs.detach_window") as detach:
                self.window.come_to_front()
            self.assertEqual(detach.called, is_let_go_b)

    @covers("LLFR-00869")
    def test_a_window_that_macos_does_not_attach(self) -> None:
        """The dialog opens without the attachment too.

        Inputs: none.
        Outputs: none.
        """
        from view import window_order
        self.window.show()
        with mock.patch.object(window_order, "send",
                               side_effect=OSError) as send_mock, \
                mock.patch.object(window_order.QGuiApplication,
                                  "platformName", return_value="cocoa"):
            window_order.attach_window(self.window)
            send_mock.assert_called_once()

    @covers("LLFR-00869")
    def test_the_messages_of_macos(self) -> None:
        """Only a window that isn't attached yet is attached.

        Inputs: none.
        Outputs: none.
        """
        from view import window_order
        self.window.show()
        for is_attached_b in (False, True):
            call_list = []

            def send(receiver, method_bytes: bytes, *value_tuple):
                """Answer as macOS would.

                Inputs:
                    receiver, method_bytes, value_tuple: see send.
                Outputs: an address, or None.
                """
                call_list.append(method_bytes)
                if method_bytes == b"parentWindow":
                    return 7 if is_attached_b else None
                return 5
            with mock.patch.object(window_order, "send", send), \
                    mock.patch.object(window_order.QGuiApplication,
                                      "platformName", return_value="cocoa"):
                window_order.attach_window(self.window)
                self.assertEqual(b"addChildWindow:ordered:" in call_list,
                                 not is_attached_b)
                window_order.detach_window(self.window)
                self.assertEqual(b"removeChildWindow:" in call_list,
                                 is_attached_b)
        # Without the windows of macOS, nothing is called.
        with mock.patch.object(window_order, "send") as send_mock, \
                mock.patch.object(window_order.QGuiApplication,
                                  "platformName", return_value="windows"):
            window_order.attach_window(self.window)
            window_order.detach_window(self.window)
            send_mock.assert_not_called()

    @covers("LLFR-00655", "LLFR-00661", "LLFR-00850")
    def test_the_focus_returns_after_each_dialog(self) -> None:
        """Every dialog and message gives it back to the window.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog, QMessageBox
        window = self.window
        window.activateWindow = mock.Mock()
        window.isActiveWindow = mock.Mock(return_value=False)
        window.raise_ = mock.Mock()
        with mock.patch.object(QMessageBox, "exec", return_value=0), \
                mock.patch.object(QFileDialog, "exec", return_value=0), \
                mock.patch.object(QFileDialog, "getOpenFileName",
                                  return_value=("", "")), \
                mock.patch.object(QFileDialog, "getOpenFileNames",
                                  return_value=([], "")), \
                mock.patch.object(QFileDialog, "getExistingDirectory",
                                  return_value=""):
            for ask in (
                    lambda: window.ask_save_path("Save", "*.mat", "a.mat"),
                    lambda: window.ask_open_path("Open", "*.mat"),
                    lambda: window.ask_open_paths("Open", "*.mat"),
                    lambda: window.ask_folder("Folder"),
                    lambda: window.confirm("Sure?", "Really", "Go"),
                    lambda: window.ask_unsaved("filter"),
                    lambda: window.show_problem("Problem", "why"),
                    lambda: window.show_file_problem("/a.mat", "why")):
                window.activateWindow.reset_mock()
                ask()
                window.activateWindow.assert_called()
            # macOS may take the focus later, so it is asked for again.
            window.activateWindow.reset_mock()
            self.assertTrue(wait_until(
                lambda: window.activateWindow.called, 2000))
            # A window that has the focus is left alone.
            window.isActiveWindow.return_value = True
            window.activateWindow.reset_mock()
            window.show_problem("Problem", "why")
            window.activateWindow.assert_not_called()
            window.isActiveWindow.return_value = False
            # The window is raised only after the dialog has faded out.
            window.raise_.reset_mock()
            window.show_problem("Problem", "why")
            window.raise_.assert_not_called()
            self.assertTrue(wait_until(
                lambda: window.raise_.called, 2000))
            window.close()
            window.activateWindow.reset_mock()
            window.show_problem("Problem", "why")
            window.activateWindow.assert_not_called()


@requires_qt
class EnvelopeWindowTest(CreationWindowTest):
    """Use the envelope filter window."""

    def setUp(self) -> None:
        """Open the window with a filter of flap 0 and 10, and Alt.

        Inputs: none.
        Outputs: none.
        """
        super().setUp()
        self.app.main_window.top_panel.envelope_filter_button.click()
        self.window = self.app.envelope_window
        self.window.show_problem = mock.Mock()
        self.window.ask_unsaved_filter = mock.Mock(return_value="discard")
        self.index_str = write_sample_index(
            os.path.join(self.root_str, "Index_a.mat"),
            {"plm_a.mat": [0.0, 1.0], "plm_b.mat": [10.0, 2.0]})
        self.window.ask_open_path = mock.Mock(return_value=self.index_str)
        self.window.index_button.click()

    def select(self, list_widget, name_str: str) -> None:
        """Select one row of a list.

        Inputs:
            list_widget: the list.
            name_str: the text of the row.
        Outputs: none.
        """
        for row_i in range(list_widget.count()):
            item = list_widget.item(row_i)
            item.setSelected(item.text() == name_str)

    def make_filter(self) -> None:
        """Put flap in the configuration and Alt in the envelope.

        Inputs: none.
        Outputs: none.
        """
        self.select(self.window.available_list, "flap")
        self.window.add_configuration_button.click()
        self.window.autofill_button.click()
        self.select(self.window.available_list, "Alt")
        self.window.add_envelope_button.click()

    def box(self, side_i: int):
        """Return a limit box of the first row.

        Inputs:
            side_i: 0 or 1.
        Outputs: the LimitBox.
        """
        return self.window.limits_table.cellWidget(0, side_i + 1)

    def cell_texts(self, row_i: int) -> list:
        """Return the texts of a line of the images.

        Inputs:
            row_i: the row.
        Outputs: the texts.
        """
        table = self.window.images_tab.images_table
        return [table.item(row_i, column_i).text()
                for column_i in range(table.columnCount())]

    @covers("LLFR-00822", "LLFR-00823", "LLFR-00825", "LLFR-00826",
            "LLFR-00828")
    def test_the_tab_of_the_images(self) -> None:
        """Each cell of a line opens its own choice.

        Inputs: none.
        Outputs: none.
        """
        window, tab = self.window, self.window.images_tab
        self.assertEqual([window.tab_bar.tabText(tab_i) for tab_i
                          in range(window.tab_bar.count())],
                         ["Filter creation", "Envelope images"])
        window.tab_bar.setCurrentIndex(1)
        self.assertTrue(tab.empty_label.isVisible())
        self.make_filter()
        table = tab.images_table
        self.assertTrue(table.isVisible())
        self.assertEqual(self.cell_texts(1), [
            "flap 10", *["Choose\u2026", "", ""] * 2, ""])
        window.ask_open_path = mock.Mock(return_value=os.path.join(
            REPOSITORY_ROOT_STR, "tests", "figures", "env_eas_alt.fig"))
        table.cellClicked.emit(1, 1)
        self.assertEqual(window.ask_open_path.call_args.args[1],
                         "MATLAB figures (*.fig)")
        self.assertEqual(self.cell_texts(1)[1:4],
                         ["env_eas_alt.fig", "Choose\u2026", "Choose\u2026"])
        for column_i, name_str in ((2, "flap"), (3, "Alt")):
            tab.show_menu = mock.Mock()
            table.cellClicked.emit(1, column_i)
            action_list = tab.show_menu.call_args.args[0].actions()
            self.assertEqual([action.text() for action in action_list],
                             ["flap", "Alt"])
            next(action for action in action_list
                 if action.text() == name_str).trigger()
        self.assertEqual(self.cell_texts(1)[1:4],
                         ["env_eas_alt.fig", "flap", "Alt"])
        window.show_preview = mock.Mock()
        table.cellClicked.emit(1, 7)
        window.show_preview.assert_called_once()
        tab.show_menu = mock.Mock()
        tab.open_menu(table.visualItemRect(table.item(1, 4)).center())
        tab.show_menu.assert_not_called()
        tab.open_menu(table.visualItemRect(table.item(1, 1)).center())
        tab.show_menu.call_args.args[0].actions()[0].trigger()
        self.assertEqual(self.cell_texts(1)[1], "Choose\u2026")

    @covers("LLFR-00851", "LLFR-00852", "LLFR-00855")
    def test_the_widths_of_the_columns(self) -> None:
        """A drag changes one column, and all of them stay visible.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        self.window.tab_bar.setCurrentIndex(1)
        self.make_filter()
        self.application.processEvents()
        table = self.window.images_tab.images_table
        header = table.horizontalHeader()

        def widths() -> list:
            """Read the widths, which fill the table.

            Inputs: none.
            Outputs: the widths of the columns.
            """
            width_list = [table.columnWidth(column_i)
                          for column_i in range(table.columnCount())]
            self.assertEqual(sum(width_list), table.viewport().width())
            return width_list

        def send(type_i, x_i: int, button) -> None:
            """Move the mouse over the header.

            Inputs:
                type_i: the kind of event.
                x_i: the place.
                button: the button that is pressed.
            Outputs: none.
            """
            point = QPointF(x_i, 8)
            self.application.sendEvent(header.viewport(), QMouseEvent(
                type_i, point, QPointF(header.viewport().mapToGlobal(
                    QPoint(x_i, 8))), Qt.MouseButton.LeftButton, button,
                Qt.KeyboardModifier.NoModifier))

        start_list = widths()
        border_i = header.sectionViewportPosition(2) - 1
        left = Qt.MouseButton.LeftButton
        send(QEvent.Type.MouseButtonPress, border_i, left)
        send(QEvent.Type.MouseMove, border_i + 90, left)
        wide_list = widths()
        self.assertEqual(wide_list[1], start_list[1] + 90)
        self.assertEqual(wide_list[0], start_list[0])
        # More than there is: the titles of the others stay whole.
        send(QEvent.Type.MouseMove, border_i + 5000, left)
        for column_i, width_i in enumerate(widths()):
            self.assertGreaterEqual(width_i,
                                    header.sectionSizeHint(column_i))
        # Back to where the drag began.
        send(QEvent.Type.MouseMove, border_i, left)
        self.assertEqual(widths(), start_list)
        send(QEvent.Type.MouseMove, border_i + 90, left)
        send(QEvent.Type.MouseButtonRelease, border_i + 90,
             Qt.MouseButton.NoButton)
        self.window.controller.refresh()
        self.assertEqual(widths(), wide_list)
        for change_i in (150, -250):
            self.window.resize(self.window.width() + change_i,
                               self.window.height())
            self.application.processEvents()
            self.assertGreater(widths()[1], widths()[2])

    @covers("LLFR-00855")
    def test_which_columns_give_their_width(self) -> None:
        """Those with room for more than their texts, from the right.

        Inputs: none.
        Outputs: none.
        """
        from view.column_widths import drag_widths
        least_list, needed_list = [20] * 4, [80, 80, 50, 90]
        for column_i, width_i, new_list in (
                (1, 130, [100, 130, 70, 100]),
                (1, 170, [100, 170, 47, 83]),
                (1, 230, [100, 230, 28, 42]),
                (1, 900, [20, 340, 20, 20]),
                (1, 60, [100, 60, 120, 120]),
                (3, 60, [113, 113, 114, 60])):
            with self.subTest(width_i):
                result_list = drag_widths([100] * 4, column_i, width_i,
                                          least_list, needed_list)
                self.assertEqual(sum(result_list), 400)
                for value_i, expected_i in zip(result_list, new_list):
                    self.assertAlmostEqual(value_i, expected_i, delta=8)

    @covers("LLFR-00853")
    def test_the_lines_of_the_header(self) -> None:
        """Each border between two titles has a darker line.

        Inputs: none.
        Outputs: none.
        """
        self.window.tab_bar.setCurrentIndex(1)
        self.make_filter()
        self.application.processEvents()
        header = self.window.images_tab.images_table.horizontalHeader()
        picture = header.grab().toImage()
        scale_f = picture.width() / header.width()
        for column_i in range(header.count() - 1):
            border_f = scale_f * header.sectionViewportPosition(column_i + 1)
            # Near the top there are no letters.
            line_i, beside_i = (
                picture.pixelColor(int(border_f + shift_f * scale_f),
                                   int(3 * scale_f)).lightness()
                for shift_f in (-0.5, -3))
            self.assertLess(line_i, beside_i - 40)

    @covers("LLFR-00839")
    def test_the_preview_window(self) -> None:
        """The images are side by side, with their names.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QLabel
        from model.envelope_image import EnvelopeImage, preview_image
        from model.model_index import ModelIndex
        from view.images_tab import PreviewDialog, ScaledPicture
        with open(os.path.join(REPOSITORY_ROOT_STR, "tests", "figures",
                               "env_eas_alt.fig"), "rb") as figure_file:
            content_bytes = figure_file.read()
        index = ModelIndex(["eas", "Alt"], {"plm_a.mat": [80.0, 1000.0]})
        preview_list = [preview_image(
            EnvelopeImage(name_str, content_bytes, ("eas", "Alt")), index,
            list(index.value_dict.values()))
            for name_str in ("one.fig", "two.fig")]
        dialog = PreviewDialog("Preview", preview_list, self.window)
        dialog.show()
        self.application.processEvents()
        left, right = dialog.findChildren(ScaledPicture)
        self.assertLess(left.geometry().right(), right.geometry().left())
        self.assertFalse(left.pixmap().isNull())
        text_list = [label.text() for label in dialog.findChildren(QLabel)]
        self.assertIn("one.fig", text_list)
        self.assertIn("two.fig", text_list)
        dialog.close()

    @covers("LLFR-00144", "LLFR-00145", "LLFR-00146", "LLFR-00178")
    def test_the_icons_and_the_space_of_the_table(self) -> None:
        """The buttons have icons and the boxes don't touch the header.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtGui import QIcon
        from view.icons import IconEngine
        window = self.window
        self.make_filter()
        self.application.processEvents()
        file_button_list = [window.new_button, window.save_button,
                            window.open_button]
        for button, name_str in zip(file_button_list,
                                    ("New", "Save", "Open")):
            self.assertEqual(button.accessibleName(), name_str)
        for left, right in zip(file_button_list, file_button_list[1:]):
            self.assertEqual(left.geometry().right() + 1, right.x())
        for button in (*file_button_list, window.add_configuration_button,
                       window.add_envelope_button,
                       window.add_breakpoint_button,
                       window.remove_breakpoint_button,
                       window.remove_configuration_button,
                       window.remove_envelope_button,
                       window.autofill_button):
            self.assertFalse(button.icon().isNull())
        self.assertEqual(window.index_button.text(), "")
        self.assertEqual(window.index_button.icon().pixmap(24).toImage(),
                         QIcon(IconEngine("index")).pixmap(24).toImage())
        # The style sheet keeps 6 pixels free above and below each box.
        box = self.box(0)
        plain_box = type(box)("Alt", 0)
        plain_box.setObjectName("")
        plain_box.setParent(window)
        self.assertEqual(box.sizeHint().height(),
                         plain_box.sizeHint().height() + 12)
        self.assertGreaterEqual(box.height(), box.sizeHint().height())

    @covers("LLFR-00152", "LLFR-00174")
    def test_the_tip_of_a_row(self) -> None:
        """The whole row tells the values of the index.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        tip_str = "Alt in the index\nMinimum: 1\nMaximum: 2"
        table = self.window.limits_table
        self.assertEqual(table.item(0, 0).toolTip(), tip_str)
        for column_i in range(1, 4):
            self.assertEqual(table.cellWidget(0, column_i).toolTip(),
                             tip_str)
        self.window.controller.index = None
        self.window.controller.refresh()
        self.assertEqual(table.item(0, 0).toolTip(), "")
        for column_i in range(1, 4):
            self.assertEqual(table.cellWidget(0, column_i).toolTip(), "")

    @covers("LLFR-00153")
    def test_variables_are_dropped_on_a_list(self) -> None:
        """Only a drop from another list moves the selected variables.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QListWidget
        window = self.window
        self.select(window.available_list, "Alt")
        for source in (None, window.envelope_list, QListWidget()):
            event = mock.Mock()
            event.source.return_value = source
            window.envelope_list.dropEvent(event)
            event.ignore.assert_called_once_with()
        event = mock.Mock()
        event.source.return_value = window.available_list
        window.envelope_list.dragEnterEvent(event)
        window.envelope_list.dragMoveEvent(event)
        window.envelope_list.dropEvent(event)
        event.ignore.assert_not_called()
        self.application.processEvents()
        self.assertEqual(window.envelope_list.item(0).text(), "Alt")
        self.assertEqual(window.available_list.count(), 1)
        self.assertFalse(window.breakpoint_list.dragEnabled())

    @covers("LLFR-00142")
    def test_the_variables_are_searched(self) -> None:
        """The search filters the list and only what is shown is added.

        Inputs: none.
        Outputs: none.
        """
        window = self.window
        window.available_list.selectAll()
        window.variable_search_box.setText("FLA")
        self.assertEqual(window.available_list.count(), 1)
        window.available_list.selectAll()
        window.add_configuration_button.click()
        self.assertEqual(window.configuration_list.item(0).text(), "flap")
        self.assertEqual(window.configuration_list.count(), 1)
        self.assertTrue(window.no_variable_label.isVisible())
        window.variable_search_box.clear()
        self.assertEqual(window.available_list.item(0).text(), "Alt")
        self.assertTrue(window.available_list.isVisible())
        self.assertGreaterEqual(window.variable_search_box.geometry().top(),
                                window.available_list.geometry().bottom())

    @covers("LLFR-00041", "LLFR-00046", "LLFR-00049", "LLFR-00063",
            "LLFR-00064", "LLFR-00066", "LLFR-00067")
    def test_the_lists_fill_the_menu_and_the_table(self) -> None:
        """The variables move between the lists as they are used.

        Inputs: none.
        Outputs: none.
        """
        window = self.window
        self.assertEqual(window.windowTitle(), "Envelope filter")
        self.assertEqual(window.available_list.count(), 2)
        self.make_filter()
        self.assertEqual(window.available_list.count(), 0)
        self.assertEqual([window.configuration_menu.itemText(row_i)
                          for row_i in range(2)], ["flap 0", "flap 10"])
        self.assertEqual(window.limits_table.rowCount(), 1)
        self.assertEqual(window.limits_table.item(0, 0).text(), "Alt")
        self.select(window.envelope_list, "Alt")
        window.remove_envelope_button.click()
        self.assertEqual(window.limits_table.rowCount(), 0)

    @covers("LLFR-00067", "LLFR-00069", "LLFR-00070", "LLFR-00078")
    def test_leaving_a_limit_box(self) -> None:
        """The number is rounded, and a wrong text empties the box.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.box(0).setText("1.23456")
        self.box(0).editingFinished.emit()
        self.assertEqual(self.box(0).text(), "1.235")
        self.box(1).setText("wrong")
        self.box(1).editingFinished.emit()
        self.assertEqual(self.box(1).text(), "")
        self.window.show_problem.assert_called_once()
        self.window.configuration_menu.setCurrentIndex(1)
        self.window.configuration_menu.activated.emit(1)
        self.assertEqual(self.box(0).text(), "")
        self.assertEqual(
            self.window.controller.envelope_filter.limit_dict[(0.0,)],
            {"Alt": (1.235, None)})

    @covers("LLFR-00073", "LLFR-00074", "LLFR-00075", "LLFR-00076",
            "LLFR-00077")
    def test_the_buttons_of_the_limits(self) -> None:
        """Pass, Block, the tick of the row and Copy change the boxes.

        Inputs: none.
        Outputs: none.
        """
        from view.envelope_window import CopyDialog, FILTER_COLUMN_I
        self.make_filter()

        def texts() -> list:
            """Return the texts of the two boxes.

            Inputs: none.
            Outputs: the texts.
            """
            return [self.box(0).text(), self.box(1).text()]

        tick_box = self.window.limits_table.cellWidget(0, FILTER_COLUMN_I)
        self.assertTrue(tick_box.isChecked())
        self.window.block_button.click()
        self.assertEqual(texts(), ["Inf", "-Inf"])
        self.window.pass_button.click()
        self.assertEqual(texts(), ["-Inf", "Inf"])
        self.assertFalse(tick_box.isChecked())
        tick_box.click()
        self.assertEqual(texts(), ["", ""])
        tick_box.click()
        self.assertEqual(texts(), ["-Inf", "Inf"])

        # The other configuration takes the limits of this one.
        controller = self.window.controller
        controller.show_configuration((10.0,))
        self.assertEqual(texts(), ["", ""])
        for answer_i, expected_list in ((0, ["", ""]), (1, ["-Inf", "Inf"])):
            with mock.patch.object(CopyDialog, "exec",
                                   return_value=answer_i):
                self.window.copy_button.click()
            self.assertEqual(texts(), expected_list)

    @covers("LLFR-00155", "LLFR-00187", "LLFR-00158",
            "LLFR-00173")
    def test_the_tab_key_and_the_look_of_the_table(self) -> None:
        """Tab goes right and then to the next row, past the tick box.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.make_filter()
        controller = self.window.controller
        controller.envelope_filter.set_envelope_variables(["Alt", "Mach"])
        controller.refresh()
        self.window.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(self.window))
        table = self.window.limits_table
        box_list = [table.cellWidget(row_i, column_i)
                    for row_i in range(2) for column_i in (1, 2)]
        box_list[0].setFocus()
        for box, value_str in zip(box_list, ("1", "2", "3", "4")):
            self.assertIs(self.window.focusWidget(), box)
            QTest.keyClicks(box, value_str)
            QTest.keyClick(box, Qt.Key.Key_Tab)
        self.assertIs(self.window.focusWidget(), self.window.pass_button)
        self.assertEqual(controller.envelope_filter.limit_dict[(0.0,)],
                         {"Alt": (1.0, 2.0), "Mach": (3.0, 4.0)})
        QTest.keyClick(self.window.pass_button, Qt.Key.Key_Backtab)
        self.assertIs(self.window.focusWidget(), box_list[3])
        self.assertTrue(table.item(0, 0).font().bold())
        for column_i in range(table.columnCount()):
            self.assertTrue(
                table.horizontalHeaderItem(column_i).textAlignment()
                & Qt.AlignmentFlag.AlignLeft)

    @covers("LLFR-00051", "LLFR-00056", "LLFR-00062")
    def test_the_breakpoints(self) -> None:
        """Typed breakpoints are added, and selected ones removed.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.window.breakpoint_box.setText("5")
        self.window.add_breakpoint_button.click()
        self.assertEqual(self.window.breakpoint_list.count(), 3)
        self.assertEqual(self.window.breakpoint_box.text(), "")
        self.window.confirm = mock.Mock(return_value=True)
        self.select(self.window.breakpoint_list, "0")
        self.window.remove_breakpoint_button.click()
        self.assertEqual(
            self.window.controller.envelope_filter.breakpoint_dict,
            {"flap": [5.0, 10.0]})
        self.assertTrue(self.window.autofill_button.isEnabled())
        self.window.controller.index = None
        self.window.controller.refresh()
        self.assertFalse(self.window.autofill_button.isEnabled())

    @covers("LLFR-00051", "LLFR-00054")
    def test_a_breakpoint_is_added_after_a_click(self) -> None:
        """The list is filled again while it has a current row.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.make_filter()
        self.application.processEvents()
        breakpoint_list = self.window.breakpoint_list
        QTest.mouseClick(
            breakpoint_list.viewport(), Qt.MouseButton.LeftButton,
            pos=breakpoint_list.visualItemRect(
                breakpoint_list.item(1)).center())
        self.assertIsNotNone(breakpoint_list.currentItem())
        self.window.breakpoint_box.setText("5")
        self.window.add_breakpoint_button.click()
        self.assertEqual(
            self.window.controller.envelope_filter.breakpoint_dict,
            {"flap": [0.0, 5.0, 10.0]})
        self.assertEqual(breakpoint_list.count(), 3)

    @covers("LLFR-00079")
    def test_the_rounding_is_told(self) -> None:
        """The text about three decimals is visible.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(self.window.rounding_label.isVisible())
        self.assertIn("three decimals", self.window.rounding_label.text())

    @covers("LLFR-00042", "LLFR-00043")
    def test_open_and_new(self) -> None:
        """Open fills the window with a filter, and New empties it.

        Inputs: none.
        Outputs: none.
        """
        self.window.ask_open_path.return_value = write_sample_filter(
            os.path.join(self.root_str, "EnvFilter_a.mat"), [0.0, 5.0],
            (1.0, 2.0))
        self.window.open_button.click()
        self.assertEqual([self.box(0).text(), self.box(1).text()],
                         ["1", "2"])
        self.assertEqual(self.window.configuration_menu.count(), 2)
        self.window.new_button.click()
        for list_widget in (self.window.configuration_list,
                            self.window.envelope_list,
                            self.window.configuration_menu):
            self.assertEqual(list_widget.count(), 0)
        self.assertEqual(self.window.limits_table.rowCount(), 0)

    @covers("LLFR-00013")
    def test_closing_asks_about_unsaved_changes(self) -> None:
        """Cancel keeps both windows open.

        Inputs: none.
        Outputs: none.
        """
        self.make_filter()
        self.window.ask_unsaved_filter.return_value = "cancel"
        self.assertFalse(self.window.close())
        self.assertFalse(self.app.main_window.close())
        self.assertTrue(self.app.main_window.isVisible())
        self.window.ask_unsaved_filter.return_value = "discard"
        self.assertTrue(self.window.close())


if __name__ == "__main__":
    unittest.main()
