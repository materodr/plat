"""The list of a set, whose elements the user drags to another place."""

from PyQt6.QtCore import QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QAbstractItemView, QListWidget

from view import theme
from view.block_order import BlockOrder


class SetList(BlockOrder, QListWidget):
    """The elements of the filter set or of the analysis set.

    Signals:
        elements_placed(list, int): the positions of the elements that the
            user dropped, and the position before which they go. The list
            itself doesn't change.
    """

    elements_placed = pyqtSignal(list, int)

    def __init__(self) -> None:
        """Create the empty list (LLFR-00649).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setObjectName("set_list")
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setAlternatingRowColors(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDropIndicatorShown(False)

    def selected_positions(self) -> list:
        """Return the selected elements (LLFR-00143, LLFR-00221).

        Inputs: none.
        Outputs: their positions, from top to bottom.
        """
        return [row_i for row_i in range(self.count())
                if self.item(row_i).isSelected()]

    def place_elements(self, place, position_list: list, row_i: int) -> None:
        """Move elements and keep them selected (LLFR-00649, LLFR-00651).

        Inputs:
            place: the function of the controller that moves them.
            position_list, row_i: see elements_placed.
        Outputs: none.
        """
        place(position_list, row_i)
        first_i = row_i - sum(position_i < row_i
                              for position_i in position_list)
        self.clearSelection()
        for position_i in range(first_i, first_i + len(position_list)):
            self.item(position_i).setSelected(True)
        self.scrollToItem(self.item(first_i))

    def block_count(self) -> int:
        """Return the number of elements (LLFR-00649).

        Inputs: none.
        Outputs: the number.
        """
        return self.count()

    def block_rect(self, row_i: int) -> QRect:
        """Return the place of an element (LLFR-00650).

        Inputs:
            row_i: its position.
        Outputs: its rectangle in the viewport.
        """
        return self.visualItemRect(self.item(row_i))

    def startDrag(self, action: Qt.DropAction) -> None:
        """Start a drag that only copies (LLFR-00649).

        Qt would delete the rows itself after a move.

        Inputs:
            action: the actions that Qt proposes, not used.
        Outputs: none.
        """
        super().startDrag(Qt.DropAction.CopyAction)

    def accept_elements(self, event: QDropEvent) -> bool:
        """Accept only the elements of this list (LLFR-00649).

        Inputs:
            event: a drag over the list, or a drop.
        Outputs: True when it was accepted. During the execution the panel
            is disabled, so there is no drag (LLFR-00652).
        """
        is_accepted_b = event.source() is self
        if is_accepted_b:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()
        return is_accepted_b

    def dragEnterEvent(self, event: QDropEvent) -> None:
        """See a drag that enters the list (LLFR-00649).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_elements(event)

    def dragMoveEvent(self, event: QDropEvent) -> None:
        """Show where the elements would go (LLFR-00650).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if self.accept_elements(event):
            self.follow_drag(event)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell which elements were dropped, and where (LLFR-00649).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over, because
            the list is then filled again.
        """
        self.show_drop_row(None)
        if self.accept_elements(event):
            position_list = self.selected_positions()
            row_i = self.drop_position(event)
            QTimer.singleShot(
                0, lambda: self.elements_placed.emit(position_list, row_i))
