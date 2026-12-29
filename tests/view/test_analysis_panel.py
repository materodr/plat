"""Tests of the analysis panel and of the MATLAB button in the window."""

import os
import sys
import tempfile
import threading
import unittest
from unittest import mock

from tests.matlab_samples import write_matlab
from tests.support import (
    covers, get_qt_application, requires_qt, wait_until)

from model.analysis import AnalysisElement, AnalysisState, SisoModel
from model.session import FilterChoice, Session

# HLFR-00080: the analyses of a broken loop.
LOOP_NAME_LIST = ["Bode", "Nichols", "Poles map", "Pole-zero map"]
MODEL_TUPLE = (SisoModel("BL_a", "broken loop"),
               SisoModel("BL_b", "broken loop"), SisoModel("cmd", "command"))


@requires_qt
class AnalysisPanelTest(unittest.TestCase):
    """Use the panel as the user does."""

    def setUp(self) -> None:
        """Open the app without a MATLAB.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        from main import App
        from view import last_folders
        last_folders.open_settings().clear()
        self.app = App()
        self.window = self.app.main_window
        self.panel = self.window.analysis_panel
        self.window.show()
        self.application.processEvents()
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(self.close_app)
        self.folder_str = folder.name
        self.manager_str = os.path.join(folder.name, "a_manager.m")
        with open(self.manager_str, "w", encoding="utf-8") as manager_file:
            manager_file.write("classdef a_manager\nend\n")

    def close_app(self) -> None:
        """Close the window and its MATLAB without a question.

        Inputs: none.
        Outputs: none.
        """
        self.app.matlab_controller.close()
        self.app.analysis_view.background_runner.wait_for_all()
        self.window.may_close = None
        self.window.close()

    def show_models(self) -> None:
        """Show a manager with three SISO systems.

        Inputs: none.
        Outputs: none.
        """
        self.panel.show_analysis(AnalysisState("/x/a.m", MODEL_TUPLE))

    def analysis_names(self) -> list:
        """Return the analyses that are listed.

        Inputs: none.
        Outputs: their names.
        """
        analysis_list = self.panel.analysis_list
        return [analysis_list.item(row_i).text()
                for row_i in range(analysis_list.count())]

    @covers("LLFR-00191", "LLFR-00192", "LLFR-00194", "LLFR-00203",
            "LLFR-00204")
    def test_the_blocks_follow_their_order(self) -> None:
        """The manager, the SISO systems and the set, with lines.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint
        from PyQt6.QtWidgets import QFrame
        panel = self.panel
        line_list = panel.findChildren(QFrame, "thin_line")
        self.assertEqual(len(line_list), 2)
        y_list = [widget.mapTo(panel, QPoint(0, 0)).y() for widget in (
            panel.title_label, panel.manager_button, line_list[0],
            panel.siso_list,
            line_list[1], panel.add_button, panel.analysis_set_list)]
        self.assertEqual(y_list, sorted(y_list))
        for name_str in ("get_siso_model_names", "get_siso_models"):
            self.assertIn(name_str, panel.manager_button.toolTip())
        self.assertEqual(panel.manager_button.text(), "")
        self.assertIn("Analysis model manager",
                      panel.manager_button.toolTip())
        self.assertIn("No analysis model manager",
                      panel.manager_label.full_text_str)
        self.show_models()
        self.assertEqual(panel.manager_label.full_text_str, "a.m")
        self.assertEqual(panel.manager_label.toolTip(), "/x/a.m")

    @covers("LLFR-00206", "LLFR-00209", "LLFR-00210", "LLFR-00211",
            "LLFR-00212", "LLFR-00213")
    def test_the_analyses_follow_the_selection(self) -> None:
        """Clicks with Ctrl and Shift select, and what is shared stays.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        self.show_models()
        panel = self.panel
        siso_list = panel.siso_list
        self.assertEqual([siso_list.item(row_i).text()
                          for row_i in range(3)], ["BL_a", "BL_b", "cmd"])
        self.assertEqual(self.analysis_names(), [])

        def click(row_i: int, modifier_str: str = "NoModifier") -> None:
            """Click a SISO system.

            Inputs:
                row_i: its position.
                modifier_str: the name of the key held.
            Outputs: none.
            """
            place = siso_list.visualItemRect(siso_list.item(row_i)).center()
            QTest.mouseClick(
                siso_list.viewport(), Qt.MouseButton.LeftButton,
                getattr(Qt.KeyboardModifier, modifier_str), place)

        click(2)
        self.assertEqual(len(self.analysis_names()), 4)
        self.assertFalse(panel.add_button.isEnabled())
        panel.analysis_list.item(0).setSelected(True)
        panel.analysis_list.item(2).setSelected(True)
        self.assertTrue(panel.add_button.isEnabled())
        click(0, "ShiftModifier")
        self.assertEqual(len(siso_list.selectedItems()), 3)
        self.assertEqual(self.analysis_names(),
                         ["Poles map", "Pole-zero map"])
        self.assertEqual([item.text() for item
                          in panel.analysis_list.selectedItems()],
                         ["Poles map"])
        click(1, "ControlModifier")
        self.assertEqual(len(siso_list.selectedItems()), 2)
        siso_list.clearSelection()
        self.assertEqual(self.analysis_names(), [])
        self.assertFalse(panel.add_button.isEnabled())

    @covers("LLFR-00207", "LLFR-00247")
    def test_a_text_takes_the_place_of_the_lists(self) -> None:
        """It says that the list loads or that it needs MATLAB.

        Inputs: none.
        Outputs: none.
        """
        for state, text_str in (
                (AnalysisState(loading_path_str="/x/a.m"), "Loading"),
                (AnalysisState("/x/a.m", needs_matlab_b=True),
                 "needs MATLAB")):
            with self.subTest(text=text_str):
                self.panel.show_analysis(state)
                self.assertTrue(self.panel.siso_message_label.isVisible())
                self.assertFalse(self.panel.siso_list.isVisible())
                self.assertIn(text_str,
                              self.panel.siso_message_label.text())
        self.show_models()
        self.assertTrue(self.panel.siso_list.isVisible())

    @covers("LLFR-00218", "LLFR-00220", "LLFR-00221", "LLFR-00222",
            "LLFR-00234", "LLFR-00156")
    def test_the_set_shows_and_removes_its_elements(self) -> None:
        """The buttons add and remove what is selected.

        Inputs: none.
        Outputs: none.
        """
        panel, controller = self.panel, self.app.analysis_controller
        controller.change(manager_path_str=self.manager_str)
        controller.siso_model_dict[self.manager_str] = MODEL_TUPLE
        controller.show()
        for button in (panel.add_button, panel.remove_button,
                       panel.save_set_button, panel.open_set_button):
            self.assertEqual(button.text(), "")
            self.assertFalse(button.icon().isNull())
            self.assertIn(button.accessibleName(), button.toolTip())
        panel.siso_list.item(0).setSelected(True)
        panel.analysis_list.selectAll()
        panel.add_button.click()
        analysis_set_list = panel.analysis_set_list
        self.assertEqual([analysis_set_list.item(row_i).text()
                          for row_i in range(analysis_set_list.count())],
                         ["a_manager, BL_a, Bode",
                          "a_manager, BL_a, Nichols",
                          "a_manager, BL_a, Poles map",
                          "a_manager, BL_a, Pole-zero map"])
        self.assertFalse(panel.remove_button.isEnabled())
        analysis_set_list.item(0).setSelected(True)
        self.assertTrue(panel.remove_button.isEnabled())
        controller.siso_model_dict[self.manager_str] = MODEL_TUPLE[1:]
        controller.show()
        self.assertTrue(analysis_set_list.item(0).text().endswith(
            "Bode unavailable"))
        self.assertTrue(analysis_set_list.item(0).isSelected())
        from view.rich_text_delegate import HTML_ROLE_I
        self.assertIn("underline'>a_manager<",
                      analysis_set_list.item(0).data(HTML_ROLE_I))
        panel.remove_button.click()
        self.assertEqual(analysis_set_list.count(), 3)

    @covers("LLFR-00597")
    def test_the_lines_follow_the_width_of_the_sets(self) -> None:
        """No space is left, and no text is covered, at another width.

        Inputs: none.
        Outputs: none.
        """
        self.app.session_controller.view = mock.Mock()
        self.app.session_controller.change_session(Session(
            filter_set_tuple=(FilterChoice(
                "/x/a folder with a long name of several words"),) * 3,
            analysis_set_tuple=tuple(
                AnalysisElement("/x/a_manager_with_a_long_name.m",
                                "BL_at_a_long_place", name_str)
                for name_str in LOOP_NAME_LIST)))
        for set_list in (self.panel.analysis_set_list,
                         self.window.filtering_panel.filter_set_list):
            set_list.setMinimumWidth(0)
            height_list = []
            for width_i in (700, 180, 700):
                set_list.resize(width_i, set_list.height())
                rect_list = []

                def is_joined() -> bool:
                    """Tell whether each row starts where one ends.

                    Inputs: none.
                    Outputs: True without spaces or overlaps (LLFR-00597).
                    """
                    rect_list[:] = [
                        set_list.visualItemRect(set_list.item(row_i))
                        for row_i in range(set_list.count())]
                    return all(
                        upper.y() + upper.height() == lower.y()
                        for upper, lower in zip(rect_list, rect_list[1:]))

                self.assertTrue(wait_until(is_joined, 2000),
                                (width_i, rect_list))
                height_list.append(rect_list[0].height())
            self.assertGreater(height_list[1], height_list[0])
            self.assertEqual(height_list[2], height_list[0])

    @covers("LLFR-00253")
    def test_the_analyses_have_half_the_width(self) -> None:
        """The two lists keep their ratio when the window grows.

        Inputs: none.
        Outputs: none.
        """
        self.show_models()
        for width_i in (1006, 1600):
            self.window.resize(width_i, 800)
            self.application.processEvents()
            self.assertAlmostEqual(self.panel.siso_list.width(),
                                   2 * self.panel.analysis_list.width(),
                                   delta=3)

    @covers("LLFR-00252", "LLFR-00214")
    def test_analyses_are_dropped_on_the_set(self) -> None:
        """Only a drop from the list of analyses adds the selected ones.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        panel, controller = self.panel, self.app.analysis_controller
        controller.change(manager_path_str=self.manager_str)
        controller.siso_model_dict[self.manager_str] = MODEL_TUPLE
        controller.show()
        for row_i in (0, 1):
            panel.siso_list.item(row_i).setSelected(True)
        panel.analysis_list.selectAll()
        analysis_set_list = panel.analysis_set_list
        for source in (panel.siso_list, None):
            event = mock.Mock()
            event.source.return_value = source
            analysis_set_list.dropEvent(event)
            event.ignore.assert_called_with()
            event.accept.assert_not_called()
        self.application.processEvents()
        self.assertEqual(analysis_set_list.count(), 0)
        event = mock.Mock()
        event.source.return_value = panel.analysis_list
        analysis_set_list.dragEnterEvent(event)
        analysis_set_list.dragMoveEvent(event)
        analysis_set_list.dropEvent(event)
        self.assertEqual(event.accept.call_count, 3)
        event.setDropAction.assert_called_with(Qt.DropAction.CopyAction)
        self.assertTrue(wait_until(
            lambda: analysis_set_list.count() == 8, 2000))
        self.assertEqual([element.analysis_name_str for element in
                          controller.session().analysis_set_tuple],
                         LOOP_NAME_LIST * 2)
        self.assertEqual(self.analysis_names(), LOOP_NAME_LIST)
        self.assertTrue(panel.analysis_list.dragEnabled())
        self.assertTrue(analysis_set_list.viewport().acceptDrops())
        self.assertFalse(panel.siso_list.dragEnabled())

    @covers("LLFR-00252")
    def test_the_mouse_drags_every_selected_analysis(self) -> None:
        """Pressing one of several selected analyses keeps them all.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        self.show_models()
        self.panel.siso_list.item(0).setSelected(True)
        analysis_list = self.panel.analysis_list
        analysis_list.selectAll()
        name_list = []
        place = analysis_list.visualItemRect(analysis_list.item(1)).center()
        with mock.patch.object(
                analysis_list, "startDrag",
                side_effect=lambda action: name_list.extend(
                    item.text() for item in analysis_list.selectedItems())):
            viewport = analysis_list.viewport()
            QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=place)
            for distance_i in (15, 40):
                self.send_move(viewport, place + QPoint(0, distance_i))
            QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton,
                               pos=place)
        self.assertEqual(sorted(set(name_list)), sorted(LOOP_NAME_LIST))

    def send_move(self, widget, place) -> None:
        """Move the mouse with the left button held.

        Inputs:
            widget: the widget under the mouse.
            place: the QPoint in it.
        Outputs: none.
        """
        from PyQt6.QtCore import QEvent, QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        self.application.sendEvent(widget, QMouseEvent(
            QEvent.Type.MouseMove, QPointF(place),
            QPointF(widget.mapToGlobal(place)), Qt.MouseButton.NoButton,
            Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))

    @covers("LLFR-00199", "LLFR-00202", "LLFR-00208", "LLFR-00239",
            "LLFR-00240", "LLFR-00243", "LLFR-00245", "LLFR-00249")
    @unittest.skipIf(sys.platform == "win32", "the stand-in is a script")
    def test_the_matlab_button_brings_the_siso_models(self) -> None:
        """The manager comes first, then MATLAB, which "New" keeps.

        Inputs: none.
        Outputs: none.
        """
        button = self.window.top_panel.matlab_button
        self.assertIn("No MATLAB", button.toolTip())
        self.assertFalse(button.icon().isNull())
        self.app.analysis_view.ask_manager = lambda: self.manager_str
        self.panel.manager_button.click()
        self.assertIn("needs MATLAB", self.panel.siso_message_label.text())
        self.assertTrue(
            self.window.filtering_panel.folder_button.isEnabled())
        matlab_str = write_matlab(os.path.join(self.folder_str, "R2026b"))
        self.app.matlab_controller.view.ask_matlab = lambda: matlab_str
        button.click()
        self.assertIn("Loading", self.panel.siso_message_label.text())
        self.assertTrue(wait_until(
            lambda: self.panel.siso_list.count() == 2, 20000))
        self.assertIn("R2026b", button.toolTip())
        self.app.session_controller.view.ask_unsaved_changes = (
            lambda: "discard")
        self.app.session_controller.new_session()
        self.assertEqual(self.panel.siso_list.count(), 0)
        self.assertEqual(self.app.matlab_controller.view.last_matlab(),
                         matlab_str)
        process = self.app.matlab_controller.link.process
        self.assertTrue(self.app.may_close())
        self.assertIsNotNone(process.poll())

    @covers("LLFR-00200", "LLFR-00244")
    @unittest.skipIf(sys.platform == "win32", "the stand-in is a script")
    def test_the_app_closes_while_a_manager_is_read(self) -> None:
        """The threads end with MATLAB, so the app can close.

        Inputs: none.
        Outputs: none.
        """
        matlab_str = write_matlab(os.path.join(self.folder_str, "R2026b"))
        self.app.matlab_controller.view.keep_matlab(matlab_str)
        self.app.analysis_view.ask_manager = lambda: self.manager_str
        self.panel.manager_button.click()
        self.assertTrue(self.app.may_close())
        # The reading that was interrupted reports back only now.
        self.assertTrue(wait_until(
            lambda: not self.app.analysis_controller.reading_path_str, 5000))
        self.assertIsNone(self.app.matlab_controller.link)

    @covers("LLFR-00208")
    def test_a_task_runs_in_another_thread(self) -> None:
        """The result and the exception come back to the window.

        Inputs: none.
        Outputs: none.
        """
        runner = self.app.analysis_view.background_runner
        answer_list = []
        runner.run_in_background(
            threading.get_ident,
            lambda result, error: answer_list.append(
                (result != threading.get_ident(), error,
                 threading.get_ident())))
        self.assertTrue(wait_until(lambda: answer_list, 5000))
        self.assertEqual(answer_list,
                         [(True, None, threading.get_ident())])
        runner.run_in_background(
            lambda: 1 / 0,
            lambda result, error: answer_list.append((result, error)))
        self.assertTrue(wait_until(lambda: len(answer_list) == 2, 5000))
        self.assertIsNone(answer_list[1][0])
        self.assertIsInstance(answer_list[1][1], ZeroDivisionError)

    @covers("LLFR-00193", "LLFR-00147", "LLFR-00251")
    def test_the_dialogs_offer_their_files(self) -> None:
        """The manager is a .m file, and MATLAB starts where it usually is.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QFileDialog
        matlab_view = self.app.matlab_controller.view
        with mock.patch.object(QFileDialog, "getOpenFileName",
                               return_value=(self.manager_str, "")) as ask:
            self.assertEqual(self.app.analysis_view.ask_manager(),
                             self.manager_str)
            self.assertIn("(*.m)", ask.call_args.args[3])
            with mock.patch("view.matlab_dialogs.usual_folder",
                            return_value="/usual"):
                matlab_view.ask_matlab()
                self.assertEqual(ask.call_args.args[2], "/usual")
                matlab_view.ask_matlab()
            self.assertEqual(ask.call_args.args[2], self.folder_str)

    @covers("LLFR-00186", "LLFR-00222", "LLFR-00226")
    def test_the_dialogs_of_the_set(self) -> None:
        """A saved set proposes its file again.

        Inputs: none.
        Outputs: none.
        """
        view = self.app.analysis_view
        with mock.patch.object(view, "ask_save_path") as ask_save, \
                mock.patch.object(view, "ask_open_path") as ask_open, \
                mock.patch.object(view, "ask_unsaved") as ask_unsaved:
            view.ask_set_to_save("/x/a.platanalysis")
            self.assertEqual(ask_save.call_args.args[2],
                             "/x/a.platanalysis")
            view.ask_set_to_save("")
            self.assertEqual(ask_save.call_args.args[2],
                             "analysis_set.platanalysis")
            view.ask_set_to_open()
            self.assertIn("*.platanalysis", ask_open.call_args.args[1])
            view.ask_unsaved_set()
            ask_unsaved.assert_called_once_with("analysis set")

    @covers("LLFR-00217")
    def test_the_tip_of_an_element_has_the_whole_path(self) -> None:
        """Two managers with the same name can be told apart.

        Inputs: none.
        Outputs: none.
        """
        element = AnalysisElement("/x/a.m", "BL", "Bode")
        self.panel.show_analysis(AnalysisState(analysis_set_tuple=(element,)))
        self.assertEqual(self.panel.analysis_set_list.item(0).toolTip(),
                         "/x/a.m")


if __name__ == "__main__":
    unittest.main()
