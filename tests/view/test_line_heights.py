"""Tests of the lines of every list and table at several widths."""

import unittest
from unittest import mock

from tests.support import (
    covers, get_qt_application, requires_qt, wait_until)

from model.analysis import AnalysisElement
from model.execution import Case, CaseProgress
from model.session import FilterChoice

LONG_TEXT_STR = ("a long text with several words that needs more than one "
                 "line when the list is narrow")
ROW_COUNT_I = 4
WIDE_I, NARROW_I = 900, 200


@requires_qt
class LineHeightTest(unittest.TestCase):
    """Change the width of every list, table and tree of the app."""

    def setUp(self) -> None:
        """Open every window that has a list or a table.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()
        from app import App
        from view.custom_analysis_window import CustomAnalysisWindow
        from view.definition_window import DefinitionWindow
        from view.envelope_window import EnvelopeWindow
        from view.index_window import WarningList
        from view.model_list_window import ModelListWindow
        self.app = App()
        main_window = self.app.main_window
        self.addCleanup(main_window.close)
        main_window.may_close = None
        self.window_list = [main_window]
        for window_class in (EnvelopeWindow, DefinitionWindow,
                             CustomAnalysisWindow):
            window = window_class(None)
            # A list alone gets the focus, and its row asks for contents.
            window.controller = mock.MagicMock()
            self.addCleanup(window.close_without_question)
            self.window_list.append(window)
        name_tuple = (LONG_TEXT_STR, LONG_TEXT_STR)
        for window in (
                WarningList("", [(LONG_TEXT_STR,) * 2] * ROW_COUNT_I, None),
                ModelListWindow("", [("", [name_tuple] * ROW_COUNT_I)], None)):
            self.addCleanup(window.close)
            self.window_list.append(window)

    def fill(self, view) -> None:
        """Give long texts to a list or table that the user fills.

        Inputs:
            view: the view of Qt.
        Outputs: none.
        """
        from PyQt6.QtWidgets import (
            QListWidget, QTableWidget, QTableWidgetItem)
        from view.case_tree import CaseTree
        from view.rich_text_delegate import HTML_ROLE_I
        view.blockSignals(True)
        if isinstance(view, QListWidget):
            view.clear()
            view.addItems([LONG_TEXT_STR] * ROW_COUNT_I)
            for row_i in range(ROW_COUNT_I):
                view.item(row_i).setData(HTML_ROLE_I, LONG_TEXT_STR)
        elif isinstance(view, CaseTree):
            progress_dict = {
                Case(FilterChoice(f"/x/{row_i} {LONG_TEXT_STR}"),
                     (AnalysisElement("/x/a.m", "BL", "Bode"),)):
                CaseProgress() for row_i in range(ROW_COUNT_I)}
            view.show_cases(progress_dict, dict.fromkeys(progress_dict, 1),
                            False, ())
            view.collapseAll()
        elif isinstance(view, QTableWidget) and not view.rowCount():
            view.setRowCount(ROW_COUNT_I)
            for row_i in range(ROW_COUNT_I):
                view.setItem(row_i, 0, QTableWidgetItem(LONG_TEXT_STR))
        view.blockSignals(False)

    def rows(self, view) -> list:
        """Return the place of each row.

        Inputs:
            view: the view of Qt.
        Outputs: tuples (top, height).
        """
        from PyQt6.QtWidgets import QTableView
        if isinstance(view, QTableView):
            return [(view.rowViewportPosition(row_i), view.rowHeight(row_i))
                    for row_i in range(ROW_COUNT_I)]
        rect_list = [view.visualRect(view.model().index(row_i, 0))
                     for row_i in range(ROW_COUNT_I)]
        return [(rect.y(), rect.height()) for rect in rect_list]

    def heights(self, view, width_i: int) -> list:
        """Change the width of a view and wait for its rows.

        Inputs:
            view: the view of Qt.
            width_i: its new width, in pixels.
        Outputs: the heights of the rows, which have no space between
            them and don't cover each other.
        """
        def is_joined() -> bool:
            """Tell whether each row starts where another one ends.

            Inputs: none.
            Outputs: True without spaces or overlaps.
            """
            row_list = self.rows(view)
            return all(top_i + height_i == next_tuple[0]
                       for (top_i, height_i), next_tuple
                       in zip(row_list, row_list[1:]))

        view.resize(width_i, 300)
        # The limits table fits its rows in a later event.
        for _ in range(5):
            self.application.processEvents()
        self.assertTrue(wait_until(is_joined, 1000),
                        (width_i, self.rows(view)))
        return [height_i for _, height_i in self.rows(view)]

    @covers("LLFR-00597", "LLFR-00598")
    def test_every_list_and_table_follows_its_width(self) -> None:
        """A wide view has the same rows before and after a narrow one.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtWidgets import QAbstractItemView, QHeaderView
        view_list = [
            view for window in self.window_list
            for view in window.findChildren(QAbstractItemView)
            if not isinstance(view, QHeaderView) and view.window() is window]
        # The user sees them all; a new one is checked too.
        self.assertGreaterEqual(len(view_list), 20)
        growing_set = set()
        for view in view_list:
            name_str = (view.accessibleName() or view.objectName()
                        or type(view).__name__)
            with self.subTest(view=name_str):
                # Alone, no layout changes its width.
                view.setParent(None)
                self.addCleanup(view.close)
                view.setMinimumWidth(0)
                view.resize(NARROW_I, 300)
                view.show()
                self.fill(view)
                wide_list = self.heights(view, WIDE_I)
                narrow_list = self.heights(view, NARROW_I)
                self.assertEqual(self.heights(view, WIDE_I), wide_list)
                if narrow_list[0] > wide_list[0]:
                    growing_set.add(name_str)
        # These show the whole text; the others cut it with three dots.
        self.assertEqual(growing_set, {"Analyses", "Analysis set",
                                       "Analyses without criteria",
                                       "Filter set", "limits_table"})
