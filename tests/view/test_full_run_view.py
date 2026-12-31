"""Tests of the full run, the author and the information in the window."""

import sys
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt

from model.documentation import DocumentationState
from model.execution import ExecutionState
from model.full_run import FullRunState
from model.version import read_version

NOTHING = ExecutionState({}, False, False, False, False, {}, ())
RUNNING = ExecutionState({}, False, True, True, False, {}, ())
PAUSED = ExecutionState({}, False, True, False, True, {}, ())
FREE = DocumentationState(False)


@requires_qt
class FullRunViewTest(unittest.TestCase):
    """Show states of the full run in the app."""

    def setUp(self) -> None:
        """Show the window of the app.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        import app
        self.app = app.App()
        self.window = self.app.main_window
        self.panel = self.window.top_panel
        self.view = self.app.full_run_controller.view
        self.window.show()
        self.application.processEvents()
        self.addCleanup(self.close_window)

    def close_window(self) -> None:
        """Close the windows without questions.

        Inputs: none.
        Outputs: none.
        """
        self.view.show_full_run(FullRunState(NOTHING, FREE))
        if self.app.information_window is not None:
            self.app.information_window.close()
        self.window.may_close = None
        self.window.close()

    def enabled(self) -> list:
        """Tell which buttons of the full run are enabled.

        Inputs: none.
        Outputs: a bool for play, pause and cancel.
        """
        return [button.isEnabled() for button in (
            self.panel.play_button, self.panel.pause_button,
            self.panel.cancel_button)]

    @covers("LLFR-00697", "LLFR-00707", "LLFR-00708", "LLFR-00141")
    def test_the_buttons(self) -> None:
        """What each one can do before, during and after a pause.

        Inputs: none.
        Outputs: none.
        """
        play_button = self.panel.play_button
        self.view.show_full_run(FullRunState(NOTHING, FREE))
        self.assertEqual(play_button.property("unavailable"), "true")
        self.assertEqual(self.enabled(), [True, False, False])
        with mock.patch.object(self.view, "show_problem") as show_problem:
            play_button.click()
        show_problem.assert_called_once()
        self.view.show_full_run(FullRunState(NOTHING, FREE, can_start_b=True))
        self.assertEqual(play_button.property("unavailable"), "false")
        self.view.show_full_run(FullRunState(RUNNING, FREE, True))
        self.assertEqual(self.enabled(), [False, True, True])
        self.assertTrue(play_button.isChecked())
        self.view.show_full_run(FullRunState(PAUSED, FREE, True))
        self.assertEqual(self.enabled(), [True, False, True])
        self.assertFalse(play_button.isChecked())
        self.view.show_full_run(FullRunState(
            NOTHING, DocumentationState(False, True), True, True))
        self.assertEqual(self.enabled(), [False, False, True])

    @covers("LLFR-00710", "LLFR-00711", "LLFR-00713", "LLFR-00714",
            "LLFR-00715")
    def test_the_progress_window(self) -> None:
        """Three bars, the running case and the buttons.

        Inputs: none.
        Outputs: none.
        """
        self.view.show_full_run(FullRunState(RUNNING, FREE, True))
        window = self.view.progress_window
        self.assertTrue(window.isVisible())
        self.assertEqual(window.width(), self.window.width() // 3)
        self.assertEqual(len(window.stage_list), 3)
        self.assertEqual([button.isEnabled() for button
                          in window.button_list], [False, True, True])
        self.view.show_full_run(FullRunState(
            NOTHING, DocumentationState(
                False, True, 1, 3, "a_EnvFilter_b_flap10", (), 12, 36, True),
            True, True))
        label, bar = window.stage_list[2]
        self.assertEqual((bar.value(), bar.maximum()), (12, 36))
        self.assertEqual(label.text(), "12 of 36 linear models")
        self.assertEqual(window.case_label.full_text_str, "Case 2 of 3")
        self.assertEqual(window.name_label.full_text_str,
                         "a_EnvFilter_b_flap10")
        self.assertEqual(window.percentage_label.text(), "11%")
        # A window that the user closed stays closed until a pause ends.
        window.close()
        self.view.show_full_run(FullRunState(RUNNING, FREE, True))
        self.assertFalse(window.isVisible())
        self.view.show_full_run(FullRunState(PAUSED, FREE, True))
        self.assertEqual(window.case_label.full_text_str, "Paused")
        self.view.show_full_run(FullRunState(RUNNING, FREE, True))
        self.assertTrue(window.isVisible())
        controller = self.app.full_run_controller
        with mock.patch.object(controller.execution_controller,
                               "pause_execution") as pause:
            window.pause_button.click()
        pause.assert_called_once_with()
        with mock.patch.object(controller.execution_controller,
                               "cancel_execution") as cancel:
            window.cancel_button.click()
        cancel.assert_called_once_with()
        self.view.show_full_run(FullRunState(NOTHING, FREE))
        self.assertIsNone(self.view.progress_window)
        self.assertFalse(window.isVisible())

    @covers("LLFR-00867")
    def test_no_progress_during_the_question(self) -> None:
        """The window hides, and comes back when the cases run.

        Inputs: none.
        Outputs: none.
        """
        for is_asking_b in (True, False, True, False):
            self.view.show_full_run(FullRunState(
                ExecutionState(is_running_b=not is_asking_b, is_part_b=True,
                               is_asking_b=is_asking_b), FREE, True))
            self.assertEqual(self.view.progress_window.isVisible(),
                             not is_asking_b)

    @covers("LLFR-00698")
    def test_the_answers_about_the_png_files(self) -> None:
        """Each button gives its answer.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QMessageBox
        for button_str, answer_str in (
                ("Tick it and start", "tick"),
                ("Start without it", "without"), ("Cancel", "cancel")):
            def answer(message_box) -> int:
                """Click the button.

                Inputs:
                    message_box: the question.
                Outputs: a code that isn't used.
                """
                next(button for button in message_box.buttons()
                     if button.text().replace("&", "") == button_str).click()
                return 0

            with mock.patch.object(QMessageBox, "exec", answer):
                self.assertEqual(self.view.ask_plots(), answer_str)

    @covers("HLFR-00225", "LLFR-00716", "LLFR-00717")
    def test_the_author_and_the_version(self) -> None:
        """At the right end, and hidden when there is no room.

        Inputs: none.
        Outputs: none.
        """
        label = self.panel.credit_label
        self.assertEqual(
            label.text(), "Designed by <u>Mateus Rodrigues</u><br>"
            f"v{read_version()}")
        for width_i in (1405, 1120):
            self.window.resize(width_i, 800)
            self.application.processEvents()
            self.assertTrue(label.isVisible())
            self.assertEqual(label.geometry().right(),
                             self.panel.width() - 1)
        self.panel.resize(560, self.panel.height())
        self.assertFalse(label.isVisible())
        with mock.patch("view.top_panel.read_version", side_effect=OSError):
            from view.top_panel import credit_text
            self.assertNotIn("<br>", credit_text())

    @covers("HLFR-00226", "LLFR-00718", "LLFR-00719", "LLFR-00720",
            "LLFR-00721", "LLFR-00722", "LLFR-00723", "LLFR-00724")
    def test_the_information_window(self) -> None:
        """Its three parts, the mail link and the texts to copy.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtWidgets import QLabel
        self.panel.information_button.click()
        window = self.app.information_window
        self.assertTrue(window.isVisible())
        self.assertTrue(self.panel.information_button.isChecked())
        title_list = sorted(window.findChildren(QLabel, "panel_title"),
                            key=lambda label: label.y())
        self.assertEqual([label.text() for label in title_list],
                         ["Author", "Terms of use", "Command line"])
        author, terms, command = window.text_list
        self.assertIn("mailto:materodr@outlook.com", author.text())
        self.assertTrue(terms.text().startswith("\u00a9 2026 Mateus"))
        self.assertIn("You may not sell it", terms.text())
        self.assertIn("later version", command.text())
        for label in window.text_list:
            self.assertTrue(label.textInteractionFlags()
                            & Qt.TextInteractionFlag.TextSelectableByMouse)
        with mock.patch("view.information_window.QDesktopServices.openUrl",
                        side_effect=[True, False]) as open_url, \
                mock.patch("view.information_window.FileDialogs."
                           "show_problem") as show_problem:
            author.linkActivated.emit("mailto:materodr@outlook.com")
            show_problem.assert_not_called()
            author.linkActivated.emit("mailto:materodr@outlook.com")
        self.assertEqual(open_url.call_args[0][0].scheme(), "mailto")
        self.assertIn("materodr@outlook.com", show_problem.call_args[0][1])


@requires_qt
class SystemPanelsTest(unittest.TestCase):
    """Load the file panels of macOS in advance."""

    @covers("HLFR-00227", "LLFR-00725")
    def test_the_panels_are_loaded_after_the_window(self) -> None:
        """One at a time on macOS, and none on other systems.

        Inputs: none.
        Outputs: none.
        """
        from view import system_panels
        with mock.patch.object(system_panels, "QTimer") as timer, \
                mock.patch.object(system_panels, "load_panel") as load:
            system_panels.load_panels_soon("win32")
            timer.singleShot.assert_not_called()
            system_panels.load_panels_soon("darwin")
            for call in timer.singleShot.call_args_list:
                self.assertGreater(call.args[0], 0)
                call.args[1]()
        self.assertEqual([call.args for call in load.call_args_list],
                         [(b"NSOpenPanel", b"openPanel"),
                          (b"NSSavePanel", b"savePanel")])

    @covers("LLFR-00725")
    def test_a_panel_that_the_system_does_not_have(self) -> None:
        """The app goes on without it.

        Inputs: none.
        Outputs: none.
        """
        from view.system_panels import load_panel
        with mock.patch("view.system_panels.ctypes.CDLL",
                        side_effect=OSError):
            self.assertFalse(load_panel(b"NSOpenPanel", b"openPanel"))
        if sys.platform == "darwin":
            self.assertFalse(load_panel(b"NoSuchPanel", b"openPanel"))


if __name__ == "__main__":
    unittest.main()
