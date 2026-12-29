"""The tables of the custom analysis and criteria definition window."""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent, QFocusEvent
from PyQt6.QtWidgets import (
    QAbstractItemView, QHeaderView, QLineEdit, QTableWidget)

from view.analysis_lists import AnalysisDrop, AnalysisList


class RowBox(QLineEdit):
    """A text box of a row of a table.

    Inputs:
        row_i: the row.
        column_i: its column.

    Attributes:
        shown_text_str: the text that the controller holds.

    Signals:
        entered: the box received the focus.
    """

    entered = pyqtSignal()

    def __init__(self, row_i: int, column_i: int) -> None:
        """Create an empty box (LLFR-00534, LLFR-00610).

        Inputs:
            row_i, column_i: see the class.
        Outputs: none.
        """
        super().__init__()
        # The same space around the box as in the limits table.
        self.setObjectName("limit_box")
        # What is dragged over the box is for the table.
        self.setAcceptDrops(False)
        self.row_i = row_i
        self.column_i = column_i
        self.shown_text_str = ""

    def focusInEvent(self, event: QFocusEvent) -> None:
        """Tell that the user is in the box (LLFR-00563, LLFR-00607).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().focusInEvent(event)
        self.entered.emit()

    def show_text(self, text_str: str) -> None:
        """Show what the controller holds (LLFR-00536, LLFR-00609).

        Inputs:
            text_str: the text.
        Outputs: none.
        """
        self.shown_text_str = text_str
        if self.text() != text_str:
            self.setText(text_str)


class DropTable(AnalysisDrop, QTableWidget):
    """A table with boxes, on which analyses are dropped.

    Inputs:
        source_list: the only list whose items it accepts.
        name_str: its name for the programs that read the screen.
        title_tuple: the titles of its columns.
        tip_tuple: the tip of each title.

    Signals:
        analyses_dropped(): the user dropped the selected analyses of
            source_list. The table itself doesn't change.
    """

    analyses_dropped = pyqtSignal()

    def __init__(self, source_list: AnalysisList, name_str: str,
                 title_tuple: tuple, tip_tuple: tuple) -> None:
        """Create the empty table (LLFR-00534, LLFR-00608).

        Inputs:
            source_list, name_str, title_tuple, tip_tuple: see the class.
        Outputs: none.
        """
        super().__init__(0, len(title_tuple))
        self.source_list = source_list
        self.setObjectName("custom_table")
        self.setAccessibleName(name_str)
        self.setHorizontalHeaderLabels(title_tuple)
        for column_i, tip_str in enumerate(tip_tuple):
            self.horizontalHeaderItem(column_i).setToolTip(tip_str)
            self.horizontalHeaderItem(column_i).setTextAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.verticalHeader().hide()
        self.setShowGrid(False)
        self.setTabKeyNavigation(False)
        self.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDropIndicatorShown(False)
        self.horizontalHeader().setHighlightSections(False)
        # A long name takes more lines in a narrower column. The timer
        # waits until every column has its new width.
        self.height_timer = QTimer(self)
        self.height_timer.setSingleShot(True)
        self.height_timer.timeout.connect(self.resizeRowsToContents)
        self.horizontalHeader().sectionResized.connect(
            lambda: self.height_timer.start(0))

    def set_column_widths(self, width_dict: dict) -> None:
        """Fix the width of some columns (LLFR-00534, LLFR-00608).

        Inputs:
            width_dict: the widths in pixels, by the columns. The others
                share the rest.
        Outputs: none.
        """
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for column_i, width_i in width_dict.items():
            header.setSectionResizeMode(column_i,
                                        QHeaderView.ResizeMode.Fixed)
            header.resizeSection(column_i, width_i)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell that analyses were dropped (LLFR-00534, LLFR-00605).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over.
        """
        if self.accept_analyses(event):
            QTimer.singleShot(0, self.analyses_dropped.emit)

    def selected_rows(self) -> list:
        """Return the selected rows (LLFR-00563, LLFR-00607).

        Inputs: none.
        Outputs: their positions, from top to bottom.
        """
        return sorted({index.row() for index
                       in self.selectionModel().selectedIndexes()})
