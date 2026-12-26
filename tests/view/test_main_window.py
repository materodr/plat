"""Tests of the main window and its panels (HLFR-00001, HLFR-00002)."""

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
        import main
        self.app = main.App()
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
    def test_the_three_panels_are_in_their_places(self) -> None:
        """Top panel across the window; the others side by side below.

        Inputs: none.
        Outputs: none.
        """
        for width_i, height_i in ((1200, 760), (860, 520), (1700, 1000)):
            with self.subTest(width=width_i):
                self.window.resize(width_i, height_i)
                self.application.processEvents()
                top = self.place_of(self.window.top_panel)
                left = self.place_of(self.window.filtering_panel)
                right = self.place_of(self.window.analysis_panel)
                self.assertEqual(top.left(), left.left())
                self.assertEqual(top.right(), right.right())
                self.assertGreater(top.width(), width_i - 40)
                self.assertLess(top.bottom(), left.top())
                self.assertLess(left.right(), right.left())
                self.assertEqual((left.top(), left.bottom()),
                                 (right.top(), right.bottom()))
                self.assertGreater(left.bottom(), height_i - 40)

    @covers("LLFR-00170")
    def test_the_filtering_panel_starts_with_30_percent(self) -> None:
        """The widths follow the share, also when the window grows.

        Inputs: none.
        Outputs: none.
        """
        for width_i in (1200, 1800):
            self.window.resize(width_i, 800)
            self.application.processEvents()
            left_i, right_i = self.window.side_splitter.sizes()
            self.assertAlmostEqual(left_i / (left_i + right_i), 0.3, 2)

    @covers("LLFR-00171")
    def test_the_blue_line_of_the_border(self) -> None:
        """It is there under the mouse and during a drag, not before.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QEvent, QPoint, Qt
        from PyQt6.QtTest import QTest
        from view import theme
        handle = self.window.side_splitter.handle(1)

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
            "LLFR-00140", "LLFR-00239")
    def test_the_buttons_are_in_three_ordered_groups(self) -> None:
        """The buttons follow their order, with a gap between the groups.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QPushButton
        button_list = sorted(
            self.window.top_panel.findChildren(QPushButton),
            key=lambda button: button.x())
        self.assertEqual([button.accessibleName() for button in button_list],
                         ["New", "Save", "Open", "Index", "Envelope filter",
                          "Criteria table", "MATLAB"])
        gap_list = [right.x() - left.geometry().right() - 1
                    for left, right in zip(button_list, button_list[1:])]
        self.assertEqual(gap_list, [0, 0, 16, 0, 0, 16])
        for button in button_list:
            self.assertEqual(button.text(), "")
            self.assertFalse(button.icon().isNull())
            self.assertIn(button.accessibleName(), button.toolTip())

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
                (top_panel.criteria_table_button, 36, 24),
                (envelope_window.save_button, 36, 24),
                (filtering_panel.folder_button, 30, 20),
                (filtering_panel.add_button, 30, 20),
                (envelope_window.index_button, 30, 20)):
            self.assertEqual((button.width(), button.height()),
                             (size_i, size_i))
            self.assertEqual(button.iconSize().width(), icon_size_i)

    @covers("LLFR-00188")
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
        for button in (panel.index_button, panel.envelope_filter_button,
                       panel.criteria_table_button):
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

    @covers("LLFR-00094")
    def test_the_criteria_table_button_is_disabled(self) -> None:
        """The button is disabled and its tip says why.

        Inputs: none.
        Outputs: none.
        """
        button = self.window.top_panel.criteria_table_button
        self.assertFalse(button.isEnabled())
        self.assertIn("isn't available yet", button.toolTip())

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

    @covers("LLFR-00011")
    def test_closing_asks_about_unsaved_changes(self) -> None:
        """Cancel keeps the window open and Discard closes it.

        Inputs: none.
        Outputs: none.
        """
        from model.session import FilterChoice, Session
        self.controller.change_session(Session(FilterChoice("/models")))
        self.controller.view.ask_unsaved_changes.return_value = "cancel"
        self.assertFalse(self.window.close())
        self.assertTrue(self.window.isVisible())
        self.controller.view.ask_unsaved_changes.return_value = "discard"
        self.assertTrue(self.window.close())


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


if __name__ == "__main__":
    unittest.main()
