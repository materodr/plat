"""Tests of the main window and its panels (HLFR-00001, HLFR-00002)."""

import os
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt


@requires_qt
class MainWindowTest(unittest.TestCase):
    """Build the app as src/main.py does, with dialogs that answer."""

    def setUp(self) -> None:
        """Show the window of the app.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        import app
        self.app = app.App()
        self.window = self.app.main_window
        self.controller = self.app.session_controller
        self.controller.view = mock.Mock()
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

    def place_of(self, widget):
        """Return where a widget is in the window.

        Inputs:
            widget: a widget of the window.
        Outputs: its QRect, in the coordinates of the window.
        """
        from PyQt6.QtCore import QPoint, QRect
        return QRect(widget.mapTo(self.window, QPoint(0, 0)), widget.size())

    @covers("LLFR-00001", "LLFR-00002")
    def test_the_panels_are_in_their_places(self) -> None:
        """Top panel across the window; the others side by side below.

        Inputs: none.
        Outputs: none.
        """
        for width_i, height_i in ((1200, 760), (1120, 520), (1700, 1000)):
            with self.subTest(width=width_i):
                self.window.resize(width_i, height_i)
                self.application.processEvents()
                top = self.place_of(self.window.top_panel)
                left = self.place_of(self.window.filtering_panel)
                middle = self.place_of(self.window.analysis_panel)
                third = self.place_of(self.window.execute_panel)
                right = self.place_of(self.window.documentation_panel)
                self.assertEqual(top.left(), left.left())
                self.assertEqual(top.right(), right.right())
                self.assertGreater(top.width(), width_i - 40)
                self.assertLess(top.bottom(), left.top())
                self.assertLess(left.right(), middle.left())
                self.assertLess(middle.right(), third.left())
                self.assertLess(third.right(), right.left())
                for panel in (middle, third, right):
                    self.assertEqual((left.top(), left.bottom()),
                                     (panel.top(), panel.bottom()))
                self.assertGreater(left.bottom(), height_i - 40)

    @covers("LLFR-00392")
    def test_the_documentation_panel(self) -> None:
        """Its title is at its top.

        Inputs: none.
        Outputs: none.
        """
        panel = self.window.documentation_panel
        self.assertEqual(panel.title_label.text(), "Documentation")
        self.assertIs(panel.layout().itemAt(0).widget(), panel.title_label)

    @covers("LLFR-00170")
    def test_the_widths_at_the_start(self) -> None:
        """20, 28, 34 and 18%, also when the window grows.

        Inputs: none.
        Outputs: none.
        """
        for width_i in (1405, 1800):
            self.window.resize(width_i, 800)
            self.application.processEvents()
            size_list = self.window.side_splitter.sizes()
            for size_i, part_f in zip(size_list, (
                    0.2, 0.28, 0.34, 0.18)):
                self.assertAlmostEqual(size_i, part_f * sum(size_list),
                                       delta=3)

    @covers("LLFR-00303")
    def test_the_linked_matlab_button_is_green(self) -> None:
        """Only while the MATLAB is linked.

        Inputs: none.
        Outputs: none.
        """
        from view import theme
        top_panel = self.window.top_panel
        for is_linked_b in (True, False):
            top_panel.show_matlab(None, is_linked_b)
            image = top_panel.matlab_button.grab().toImage()
            color_str = image.pixelColor(image.width() // 2,
                                         image.height() // 8).name()
            self.assertEqual(color_str == theme.DONE_COLOR_STR, is_linked_b)

    @covers("LLFR-00171")
    def test_the_blue_line_of_the_border(self) -> None:
        """It is there under the mouse and during a drag, not before.

        Inputs: none.
        Outputs: none.
        """
        for border_i in (1, 2):
            with self.subTest(border=border_i):
                self.check_border(border_i)

    def check_border(self, border_i: int) -> None:
        """Hover, drag and leave one border.

        Inputs:
            border_i: its number in the splitter, from 1.
        Outputs: none.
        """
        from PyQt6.QtCore import QEvent, QPoint, Qt
        from PyQt6.QtTest import QTest
        from view import theme
        handle = self.window.side_splitter.handle(border_i)

        def is_blue(y_i: int) -> bool:
            """Look at the middle of the border.

            Inputs:
                y_i: the height at which to look.
            Outputs: True when it has the color of the line.
            """
            image = handle.grab().toImage()
            ratio_f = image.devicePixelRatio()
            color = image.pixelColor(int(handle.width() / 2 * ratio_f),
                                     int(y_i * ratio_f))
            return color.name() == theme.DIVIDER_COLOR_STR

        last_i = handle.height() - 1
        self.assertFalse(is_blue(last_i))
        self.application.sendEvent(handle, QEvent(QEvent.Type.Enter))
        self.assertTrue(is_blue(0) and is_blue(last_i))
        left = Qt.MouseButton.LeftButton
        QTest.mousePress(handle, left)
        self.application.sendEvent(handle, QEvent(QEvent.Type.Leave))
        self.assertTrue(is_blue(last_i))
        QTest.mouseRelease(handle, left, pos=QPoint(-50, 0))
        self.assertFalse(is_blue(last_i))

    @covers("LLFR-00003")
    def test_the_analysis_panel_has_its_title_at_the_top(self) -> None:
        """The title is above everything else in the analysis panel.

        Inputs: none.
        Outputs: none.
        """
        panel = self.window.analysis_panel
        panel.grab()  # places the widgets
        self.assertEqual(panel.title_label.text(), "Analysis")
        self.assertIs(panel.layout().itemAt(0).widget(), panel.title_label)
        self.assertEqual(panel.title_label.y(), panel.contentsRect().top()
                         + panel.layout().contentsMargins().top())

    @covers("LLFR-00004", "LLFR-00005", "LLFR-00138", "LLFR-00139",
            "LLFR-00140", "LLFR-00239", "LLFR-00718")
    def test_the_buttons_are_in_four_ordered_groups(self) -> None:
        """The buttons follow their order, with a gap between the groups.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QPushButton
        button_list = sorted(
            self.window.top_panel.findChildren(QPushButton),
            key=lambda button: button.x())
        self.assertEqual([button.accessibleName() for button in button_list],
                         ["New session", "Save session",
                          "Open saved session", "Index", "Envelope filter",
                          "Summary table definition",
                          "Custom analysis and criteria", "Play", "Pause",
                          "Cancel", "MATLAB", "Information"])
        gap_list = [right.x() - left.geometry().right() - 1
                    for left, right in zip(button_list, button_list[1:])]
        self.assertEqual(gap_list, [0, 0, 16, 0, 0, 0, 16, 0, 0, 0, 16])
        for button in button_list:
            self.assertEqual(button.text(), "")
            self.assertFalse(button.icon().isNull())
            self.assertIn(button.accessibleName(), button.toolTip())

    @covers("LLFR-00254", "LLFR-00140")
    def test_the_groups_have_the_corners_of_the_panels(self) -> None:
        """The outer corners are as round, and the inner ones are square.

        Inputs: none.
        Outputs: none.
        """
        top_panel = self.window.top_panel
        radius_i = corner_width(self.window.filtering_panel)
        self.assertGreater(radius_i, 4)
        self.assertEqual(corner_width(self.window.analysis_panel), radius_i)
        for button, left_i, right_i in (
                (top_panel.new_button, radius_i, 0),
                (top_panel.save_button, 0, 0),
                (top_panel.open_button, 0, radius_i),
                (top_panel.index_button, radius_i, 0),
                (top_panel.matlab_button, 0, radius_i),
                (top_panel.information_button, radius_i, radius_i)):
            with self.subTest(button=button.accessibleName()):
                self.assertEqual(corner_width(button), left_i)
                self.assertEqual(corner_width(button, True), right_i)

    @covers("LLFR-00254")
    def test_every_window_has_the_same_corners(self) -> None:
        """The panels, lists, tables and buttons are all as round.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import (
            QFrame, QListWidget, QPushButton, QTableWidget)
        from view.custom_analysis_window import CustomAnalysisWindow
        from view.definition_window import DefinitionWindow
        from view.envelope_window import EnvelopeWindow
        from view.index_window import IndexWindow
        envelope_window = EnvelopeWindow(self.window)
        self.addCleanup(envelope_window.close_without_question)
        index_window = IndexWindow(self.window)
        self.addCleanup(index_window.close)
        definition_window = DefinitionWindow(self.window)
        self.addCleanup(definition_window.close_without_question)
        custom_window = CustomAnalysisWindow(self.window)
        self.addCleanup(custom_window.close_without_question)
        radius_i = corner_width(self.window.filtering_panel)
        for window in (self.window, envelope_window, index_window,
                       definition_window, custom_window):
            window.show()
            self.application.processEvents()
            widget_list = [
                widget for widget in window.findChildren(
                    (QPushButton, QListWidget, QTableWidget))
                + [frame for frame in window.findChildren(QFrame)
                   if frame.objectName().endswith("_panel")]
                if widget.isVisible() and widget.window() is window
                and widget.property("segment") is None
                and widget.objectName() not in ("number_button",
                                                "top_panel")]
            self.assertGreater(len(widget_list), 2)
            for widget in widget_list:
                with self.subTest(widget=type(widget).__name__,
                                  name=widget.accessibleName()):
                    self.assertEqual(corner_width(widget), radius_i)
                    self.assertEqual(corner_width(widget, True), radius_i)
        # The grey header follows the corners of its table.
        table = envelope_window.limits_table
        image = table.grab().toImage()
        header_color = image.pixelColor(table.width() // 2, 4)
        for x_i in (1, table.width() - 2):
            self.assertNotEqual(image.pixelColor(x_i, 1), header_color)

    @covers("LLFR-00145", "LLFR-00189")
    def test_the_top_panel_has_bigger_buttons(self) -> None:
        """36 pixels with icons of 24, and 30 with 20 in the filtering panel.

        Inputs: none.
        Outputs: none.
        """
        from view.envelope_window import EnvelopeWindow
        envelope_window = EnvelopeWindow(None)
        self.addCleanup(envelope_window.close_without_question)
        top_panel = self.window.top_panel
        filtering_panel = self.window.filtering_panel
        for button, size_i, icon_size_i in (
                (top_panel.new_button, 36, 24),
                (top_panel.summary_table_button, 36, 24),
                (envelope_window.save_button, 36, 24),
                (filtering_panel.folder_button, 30, 20),
                (filtering_panel.add_button, 30, 20),
                (envelope_window.index_button, 30, 20)):
            self.assertEqual((button.width(), button.height()),
                             (size_i, size_i))
            self.assertEqual(button.iconSize().width(), icon_size_i)

    @covers("LLFR-00188", "LLFR-00595")
    def test_the_pencil_of_the_creation_buttons(self) -> None:
        """Only these icons have it, blue unless the button is disabled.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtGui import QIcon

        def blue_places(button, mode, state) -> list:
            """Find the blue pixels of an icon.

            Inputs:
                button: the button.
                mode, state: those of the icon of Qt.
            Outputs: a list with the x and y of each, from 0 to 47.
            """
            image = button.icon().pixmap(48, mode, state).toImage()
            ratio_f = image.width() / 48
            place_list = []
            for x_i in range(48):
                for y_i in range(48):
                    color = image.pixelColor(int(x_i * ratio_f),
                                             int(y_i * ratio_f))
                    if (color.alpha() > 200
                            and color.blue() - color.red() > 60):
                        place_list.append((x_i, y_i))
            return place_list

        panel = self.window.top_panel
        modes, states = QIcon.Mode, QIcon.State
        right_list = [max(blue_places(button, modes.Normal, states.Off))[0]
                      for button in (panel.index_button,
                                     panel.envelope_filter_button,
                                     panel.summary_table_button,
                                     panel.custom_analysis_button)]
        self.assertGreater(right_list[-1], max(right_list[:-1]))
        for button in (panel.index_button, panel.envelope_filter_button,
                       panel.summary_table_button,
                       panel.custom_analysis_button):
            for state in (states.Off, states.On):
                place_list = blue_places(button, modes.Normal, state)
                self.assertGreater(len(place_list), 20)
                self.assertGreater(min(map(min, place_list)), 21)
            self.assertEqual(
                blue_places(button, modes.Disabled, states.Off), [])
        for button in (panel.new_button, panel.save_button,
                       panel.open_button):
            self.assertEqual(
                blue_places(button, modes.Normal, states.Off), [])

    @covers("LLFR-00141")
    def test_a_button_is_active_while_it_works(self) -> None:
        """Active while the function runs or the window is open.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtTest import QTest
        panel = self.window.top_panel
        state_list = []
        self.controller.view.ask_session_to_open.side_effect = (
            lambda: state_list.append(panel.open_button.isChecked()) or "")
        panel.open_button.click()
        self.assertEqual(state_list, [True])
        panel.index_button.click()
        QTest.qWait(400)
        self.assertFalse(panel.open_button.isChecked())
        self.assertTrue(panel.index_button.isChecked())
        # A second click brings the window to the front.
        panel.index_button.click()
        self.assertTrue(panel.index_button.isChecked())
        self.app.index_window.close()
        QTest.qWait(400)
        self.assertFalse(panel.index_button.isChecked())

    @covers("LLFR-00006", "LLFR-00007", "LLFR-00008")
    def test_the_session_buttons_run_the_controller(self) -> None:
        """Each session button asks the question of its action.

        Inputs: none.
        Outputs: none.
        """
        from model.session import FilterChoice, Session
        panel = self.window.top_panel
        view = self.controller.view
        view.ask_session_to_save.return_value = ""
        view.ask_session_to_open.return_value = ""
        panel.save_button.click()
        view.ask_session_to_save.assert_called_once_with("")
        panel.open_button.click()
        view.ask_session_to_open.assert_called_once_with()
        self.controller.change_session(Session(FilterChoice("/models")))
        view.ask_unsaved_changes.return_value = "discard"
        panel.new_button.click()
        self.assertEqual(self.controller.session, Session())

    @covers("LLFR-00518", "LLFR-00522")
    def test_closing_saves_the_session(self) -> None:
        """The next start offers the same session, without a question.

        Inputs: none.
        Outputs: none.
        """
        import app
        from model.session import Session
        session = Session(output_folder_path_str=os.path.dirname(
            os.path.abspath(__file__)))
        self.controller.change_session(session)
        self.assertTrue(self.window.close())
        self.controller.view.ask_unsaved_changes.assert_not_called()
        controller = app.App().session_controller
        controller.view = mock.Mock()
        controller.view.ask_last_session.return_value = True
        controller.reopen_last_session()
        self.assertEqual(controller.session, session)


@requires_qt
class SessionDialogsTest(unittest.TestCase):
    """Check the answers and texts of the dialogs, without showing them."""

    def setUp(self) -> None:
        """Make the dialogs.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        from view.session_dialogs import SessionDialogs
        self.dialogs = SessionDialogs(None)

    @covers("LLFR-00521", "LLFR-00522")
    def test_the_question_about_the_last_session(self) -> None:
        """Reopen is the default, and Esc starts an empty session.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QApplication
        text_list = []

        def answer(button_i: int) -> None:
            """Answer the question that is open.

            Inputs:
                button_i: 0 for the default button, 1 for the Esc key.
            Outputs: none.
            """
            message_box = QApplication.activeModalWidget()
            text_list.append(message_box.informativeText())
            if button_i:
                message_box.reject()
            else:
                message_box.defaultButton().click()

        for button_i, path_str in enumerate(("/x/vs.plat", "")):
            QTimer.singleShot(0, lambda number_i=button_i: answer(number_i))
            self.assertIs(self.dialogs.ask_last_session(path_str),
                          button_i == 0)
        self.assertIn('"vs.plat"', text_list[0])

    @covers("LLFR-00011")
    def test_the_answers_to_the_unsaved_changes(self) -> None:
        """Save, Discard and Cancel give the answers of the controller.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        buttons = QMessageBox.StandardButton
        for button, answer_str in ((buttons.Save, "save"),
                                   (buttons.Discard, "discard"),
                                   (buttons.Cancel, "cancel")):
            with mock.patch.object(QMessageBox, "exec",
                                   return_value=button.value):
                self.assertEqual(self.dialogs.ask_unsaved_changes(),
                                 answer_str)

    @covers("LLFR-00007", "LLFR-00008")
    def test_the_light_palette_replaces_a_dark_one(self) -> None:
        """Texts stay readable when the system has a dark theme.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtGui import QColor, QPalette
        from view import theme
        old_palette = self.application.palette()
        self.addCleanup(self.application.setPalette, old_palette)
        self.application.setPalette(QPalette(QColor("#202020")))
        theme.apply_light_palette(self.application)
        palette = self.application.palette()
        roles = QPalette.ColorRole
        for background, text in ((roles.Window, roles.WindowText),
                                 (roles.Base, roles.Text),
                                 (roles.Button, roles.ButtonText),
                                 (roles.ToolTipBase, roles.ToolTipText)):
            self.assertGreater(palette.color(background).lightness(), 200)
            self.assertLess(palette.color(text).lightness(), 100)

    @covers("LLFR-00135")
    def test_a_file_problem_names_the_file_and_the_reason(self) -> None:
        """The message holds the name of the file and the reason.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        text_list = []

        def read_texts(message_box) -> int:
            """Keep the texts of the message box that would be shown.

            Inputs:
                message_box: the QMessageBox.
            Outputs: 0, as if the user closed it.
            """
            text_list.extend([message_box.text(),
                              message_box.informativeText()])
            return 0

        with mock.patch.object(QMessageBox, "exec", read_texts):
            self.dialogs.show_file_problem("/files/a.plat", "No space left.")
        self.assertIn("a.plat", text_list[0])
        self.assertEqual(text_list[1], "No space left.")


def corner_width(widget, is_right_b: bool = False) -> int:
    """Measure where the straight top border of a widget starts.

    Inputs:
        widget: a button, a list, a table or a panel.
        is_right_b: True to measure from its right side.
    Outputs: the distance from the side, in pixels.
    """
    image = widget.grab().toImage().mirrored(is_right_b, False)
    border_color = image.pixelColor(image.width() // 2, 0)
    return next(x_i for x_i in range(image.width())
                if image.pixelColor(x_i, 0) == border_color)


if __name__ == "__main__":
    unittest.main()
