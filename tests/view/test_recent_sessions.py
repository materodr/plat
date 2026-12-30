"""Tests of the list of recent sessions (HLFR-00244 to HLFR-00248)."""

import os
from unittest import mock

from tests.support import covers, requires_qt
from tests.view.test_creation_windows import CreationWindowTest

from model.recent_sessions import valid_paths, with_session
from model.session import FilterChoice, Session
from model.session_file import write_session


@requires_qt
class RecentSessionsTest(CreationWindowTest):
    """Use the arrow of the open button of the top panel."""

    def setUp(self) -> None:
        """Write twelve sessions and forget those of other tests.

        Inputs: none.
        Outputs: none.
        """
        super().setUp()
        from view import last_folders
        self.last_folders = last_folders
        last_folders.keep_sessions([])
        self.addCleanup(last_folders.keep_sessions, [])
        self.path_list = []
        for count_i in range(12):
            path_str = os.path.join(self.root_str, f"s{count_i}.plat")
            write_session(path_str, Session(
                FilterChoice(folder_path_str=self.root_str)))
            self.path_list.append(path_str)
        self.controller = self.app.session_controller
        self.button = self.app.main_window.top_panel.open_button

    def shown_paths(self) -> list:
        """Return the paths that the list shows.

        Inputs: none.
        Outputs: the paths, from top to bottom.
        """
        menu = self.button.create_menu(mock.Mock())
        self.addCleanup(menu.deleteLater)
        return [action.data() for action in menu.actions() if action.data()]

    def click_arrow(self, act) -> None:
        """Click the arrow and use the list that opens.

        Inputs:
            act: a function that receives the menu in place of the user.
        Outputs: none.
        """
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        from view import open_session_button

        class Menu(open_session_button.QMenu):
            """A menu that doesn't wait for the user."""

            def exec(menu, place) -> None:
                """Use the menu at once.

                Inputs:
                    place: where it would open.
                Outputs: none.
                """
                menu.place = place
                act(menu)

        with mock.patch.object(open_session_button, "QMenu", Menu):
            QTest.mouseClick(self.button, Qt.MouseButton.LeftButton,
                             pos=self.button.arrow_rect().center())

    @covers("LLFR-00761", "LLFR-00762", "LLFR-00763", "LLFR-00767")
    def test_the_opened_and_saved_sessions_are_listed(self) -> None:
        """The most recent first, ten at most, each one once.

        Inputs: none.
        Outputs: none.
        """
        for path_str in self.path_list:
            self.controller.open_path(path_str)
        self.assertEqual(self.controller.session_path_str,
                         self.path_list[-1])
        self.assertEqual(self.shown_paths(), self.path_list[:1:-1])
        # A session that is opened again goes to the top.
        self.controller.open_path(self.path_list[5])
        self.assertEqual(self.shown_paths()[0], self.path_list[5])
        self.assertEqual(self.shown_paths().count(self.path_list[5]), 1)
        # A saved session enters too.
        new_str = os.path.join(self.root_str, "new.plat")
        self.controller.view.ask_session_to_save = mock.Mock(
            return_value=new_str)
        self.controller.save_session()
        self.assertEqual(self.shown_paths()[0], new_str)
        # A missing file leaves its place to another and comes back.
        os.rename(new_str, new_str + "x")
        self.assertNotIn(new_str, self.shown_paths())
        self.assertEqual(len(self.shown_paths()), 10)
        os.rename(new_str + "x", new_str)
        self.assertEqual(self.shown_paths()[0], new_str)

    @covers("LLFR-00761")
    def test_a_session_that_does_not_open_is_not_listed(self) -> None:
        """A bad file and a cancelled question change nothing.

        Inputs: none.
        Outputs: none.
        """
        view = self.controller.view
        view.show_file_problem = mock.Mock()
        bad_str = os.path.join(self.root_str, "bad.plat")
        with open(bad_str, "w", encoding="utf-8") as bad_file:
            bad_file.write("bad")
        self.controller.open_path(bad_str)
        view.show_file_problem.assert_called_once()
        self.controller.change_session(Session(FilterChoice("/other")))
        view.ask_unsaved_changes = mock.Mock(return_value="")
        self.controller.open_path(self.path_list[0])
        view.ask_unsaved_changes.assert_called_once_with()
        self.assertEqual(self.controller.session.choice.folder_path_str,
                         "/other")
        self.assertEqual(self.shown_paths(), [])

    @covers("LLFR-00761", "LLFR-00763")
    def test_the_remembered_paths(self) -> None:
        """Twenty at most, and a damaged setting counts as none.

        Inputs: none.
        Outputs: none.
        """
        path_list = []
        for count_i in range(25):
            path_list = with_session(path_list, f"/s{count_i}.plat")
        self.assertEqual(len(path_list), 20)
        self.assertTrue(path_list[0].endswith("s24.plat"))
        for value in (None, "a", {"a": 1}, 3):
            self.assertEqual(valid_paths(value), [])
        self.assertEqual(valid_paths(["a", 1, "", "a", "b"]), ["a", "b"])
        settings = self.last_folders.open_settings()
        settings.setValue("recent_sessions", "[damaged")
        settings.sync()
        self.assertEqual(self.last_folders.recent_sessions(), [])

    @covers("LLFR-00759", "LLFR-00760", "LLFR-00764", "LLFR-00765",
            "LLFR-00766", "LLFR-00767")
    def test_the_arrow_shows_the_list(self) -> None:
        """The parts, the lines and a click on one of them.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        self.last_folders.remember_session(self.path_list[0])
        self.last_folders.remember_session(self.path_list[1])

        def choose_second(menu) -> None:
            """Look at the list and click its second session.

            Inputs:
                menu: the list.
            Outputs: none.
            """
            self.assertTrue(self.button.isChecked())
            self.assertEqual(menu.place, self.button.mapToGlobal(
                QPoint(0, self.button.height())))
            action_list = menu.actions()
            self.assertEqual(
                ["-" if action.isSeparator() else action.data()
                 or action.text() for action in action_list],
                ["Browse…", "-", self.path_list[1], self.path_list[0], "-",
                 "Clear recent sessions"])
            row = action_list[3].defaultWidget()
            self.assertIn("<b>s0.plat</b>", row.text())
            self.assertIn("color:", row.text().partition("</b>")[2])
            self.assertEqual(row.toolTip(), self.path_list[0])
            QTest.mouseClick(row, Qt.MouseButton.LeftButton)
            # It opens only after the list closes.
            self.assertEqual(self.controller.session_path_str, "")

        self.click_arrow(choose_second)
        self.assertEqual(self.controller.session_path_str,
                         self.path_list[0])

    @covers("LLFR-00758", "LLFR-00764", "LLFR-00768")
    def test_browse_clear_and_the_empty_list(self) -> None:
        """Browse and the folder open the dialog; Clear keeps the files.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtTest import QTest
        ask = mock.Mock(return_value="")
        self.controller.view.ask_session_to_open = ask
        QTest.mouseClick(self.button, Qt.MouseButton.LeftButton,
                         pos=QPoint(10, 10))
        ask.assert_called_once_with()
        self.click_arrow(lambda menu: menu.actions()[0].trigger())
        self.assertEqual(ask.call_count, 2)
        self.last_folders.remember_session(self.path_list[0])
        self.click_arrow(lambda menu: menu.actions()[-1].trigger())
        self.assertEqual(self.shown_paths(), [])
        self.assertTrue(os.path.isfile(self.path_list[0]))

        def look_empty(menu) -> None:
            """Look at the list without sessions.

            Inputs:
                menu: the list.
            Outputs: none.
            """
            self.assertEqual(menu.actions()[2].text(), "No recent sessions")
            self.assertFalse(menu.actions()[2].isEnabled())

        self.click_arrow(look_empty)
        self.assertEqual(ask.call_count, 2)

    @covers("LLFR-00299", "LLFR-00758", "LLFR-00769")
    def test_the_two_parts_of_the_button(self) -> None:
        """Only the part under the mouse is darker; disabled, no list.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual((self.button.width(), self.button.height()),
                         (50, 36))
        color_list = []
        for is_over_arrow_b in (None, False, True):
            self.button.is_over_arrow_b = is_over_arrow_b
            image = self.button.grab().toImage()
            ratio_f = image.devicePixelRatio()
            color_list.append([
                image.pixelColor(int(x_i * ratio_f), int(6 * ratio_f)).name()
                for x_i in (6, 42)])
        plain_list, folder_list, arrow_list = color_list
        self.assertNotEqual(folder_list[0], plain_list[0])
        self.assertEqual(folder_list[1], plain_list[1])
        self.assertEqual(arrow_list[0], plain_list[0])
        self.assertNotEqual(arrow_list[1], plain_list[1])
        act = mock.Mock()
        self.button.setEnabled(False)
        self.click_arrow(act)
        act.assert_not_called()

    @covers("LLFR-00767", "LLFR-00772")
    def test_the_highlight_follows_the_keys_and_the_mouse(self) -> None:
        """Only one session is highlighted, the one that Enter opens.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtCore import QPoint, QPointF, Qt
        from PyQt6.QtGui import QEnterEvent
        from PyQt6.QtTest import QTest
        for path_str in self.path_list[:2]:
            self.last_folders.remember_session(path_str)
        choose = mock.Mock()
        menu = self.button.create_menu(choose)
        self.addCleanup(menu.deleteLater)
        row_list = [action.defaultWidget() for action in menu.actions()
                    if action.data()]
        menu.popup(QPoint(0, 0))
        self.addCleanup(menu.close)

        def highlighted() -> list:
            """Tell which lines have the color of a selected line.

            Inputs: none.
            Outputs: True or False for each line.
            """
            from view import theme
            return [row.grab().toImage().pixelColor(3, 3).name()
                    == theme.SELECTED_COLOR_STR for row in row_list]

        self.assertEqual(highlighted(), [False, False])
        for expected_list in ([False, False], [True, False], [False, True],
                              [False, False]):
            QTest.keyClick(menu, Qt.Key.Key_Down)
            self.assertEqual(highlighted(), expected_list)
        # The mouse takes it from the keys.
        point = QPointF(5.0, 5.0)
        self.application.sendEvent(row_list[1], QEnterEvent(
            point, point, point))
        self.assertEqual(highlighted(), [False, True])
        QTest.keyClick(menu, Qt.Key.Key_Up)
        self.assertEqual(highlighted(), [True, False])
        QTest.keyClick(menu, Qt.Key.Key_Return)
        choose.assert_called_once()
        choose.call_args.args[0]()
        self.assertEqual(self.controller.session_path_str,
                         self.path_list[1])

    @covers("LLFR-00761")
    def test_the_last_session_reopened_is_listed(self) -> None:
        """It counts as an opened one.

        Inputs: none.
        Outputs: none.
        """
        self.controller.open_path(self.path_list[0])
        self.controller.last_path_str = os.path.join(self.root_str, "last")
        self.controller.save_last_session()
        self.last_folders.keep_sessions([])
        self.controller.view.ask_last_session = mock.Mock(return_value=True)
        self.controller.reopen_last_session()
        self.assertEqual(self.shown_paths(), [self.path_list[0]])
