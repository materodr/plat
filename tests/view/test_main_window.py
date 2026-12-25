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
        self.window, self.controller = main.build_app()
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

    @covers("LLFR-00003")
    def test_the_analysis_panel_shows_only_its_title(self) -> None:
        """The title is the only widget of the analysis panel.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QWidget
        panel = self.window.analysis_panel
        self.assertEqual(panel.findChildren(QWidget), [panel.title_label])
        self.assertEqual(panel.title_label.text(), "Analysis")

    @covers("LLFR-00004", "LLFR-00005")
    def test_the_buttons_are_in_two_ordered_groups(self) -> None:
        """The buttons follow their order, with a gap between the groups.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QPushButton
        button_list = sorted(
            self.window.top_panel.findChildren(QPushButton),
            key=lambda button: button.x())
        self.assertEqual([button.text() for button in button_list],
                         ["New", "Save", "Open", "Index", "Envelope filter",
                          "Criteria table"])
        gap_list = [right.x() - left.geometry().right() - 1
                    for left, right in zip(button_list, button_list[1:])]
        group_gap_i = gap_list.pop(2)
        self.assertGreater(group_gap_i, 2 * max(gap_list))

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
        """Each session button asks the controller for its action.

        Inputs: none.
        Outputs: none.
        """
        panel = self.window.top_panel
        for button, name_str in ((panel.new_button, "new_session"),
                                 (panel.save_button, "save_session"),
                                 (panel.open_button, "open_session")):
            with mock.patch.object(self.controller, name_str) as action:
                button.click()
                action.assert_called_once_with()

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
