"""The lists between which the user drags variables (LLFR-00153)."""

from PyQt6.QtCore import QRect, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QAbstractItemView, QListWidget

from view import theme
from view.block_order import BlockOrder


class VariableList(BlockOrder, QListWidget):
    """A list of variables that can be dragged to the other lists.

    Signals:
        variables_dropped(list): the names that the user dropped on this
            list from another one. The list itself doesn't change.
        variables_placed(list, int): the names that the user dropped on
            their own list, and the row before which they go.

    Attributes:
        can_reorder_b: True when the variables can move inside the list
            (LLFR-00513).
    """

    variables_dropped = pyqtSignal(list)
    variables_placed = pyqtSignal(list, int)

    def __init__(self) -> None:
        """Create the empty list (LLFR-00153).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragDrop)
        self.setDropIndicatorShown(False)
        self.can_reorder_b = False

    def names(self) -> list:
        """Return the selected variables (LLFR-00153).

        Inputs: none.
        Outputs: their names, from top to bottom.
        """
        return [self.item(row_i).text() for row_i in range(self.count())
                if self.item(row_i).isSelected()]

    def select_names(self, name_list: list) -> None:
        """Select the variables that the list still has (LLFR-00516).

        Inputs:
            name_list: their names.
        Outputs: none.
        """
        item_list = [self.item(row_i) for row_i in range(self.count())
                     if self.item(row_i).text() in name_list]
        for item in item_list:
            item.setSelected(True)
        if item_list:
            self.scrollToItem(item_list[0])

    def block_count(self) -> int:
        """Return the number of variables (LLFR-00513).

        Inputs: none.
        Outputs: the number.
        """
        return self.count()

    def block_rect(self, row_i: int) -> QRect:
        """Return the place of a variable (LLFR-00513).

        Inputs:
            row_i: its position.
        Outputs: its rectangle in the viewport.
        """
        return self.visualItemRect(self.item(row_i))

    def startDrag(self, action: Qt.DropAction) -> None:
        """Start a drag that only copies (LLFR-00153).

        Qt would delete the rows itself after a move, also when the user
        then cancels the change.

        Inputs:
            action: the actions that Qt proposes, not used.
        Outputs: none.
        """
        super().startDrag(Qt.DropAction.CopyAction)

    def accept_variables(self, event: QDropEvent) -> bool:
        """Accept only what comes from these lists.

        Inputs:
            event: a drag over the list, or a drop (LLFR-00153,
                LLFR-00513).
        Outputs: True when it was accepted.
        """
        source = event.source()
        is_accepted_b = (isinstance(source, VariableList)
                         and (self.can_reorder_b or source is not self)
                         and source.window() is self.window())
        if is_accepted_b:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()
        return is_accepted_b

    def dragEnterEvent(self, event: QDropEvent) -> None:
        """See a drag that enters the list (LLFR-00153).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_variables(event)

    def dragMoveEvent(self, event: QDropEvent) -> None:
        """See a drag that moves over the list (LLFR-00153, LLFR-00514).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if self.accept_variables(event) and event.source() is self:
            self.follow_drag(event)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell which variables were dropped (LLFR-00153, LLFR-00513).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over, because
            it can open a question.
        """
        self.show_drop_row(None)
        if not self.accept_variables(event):
            return
        name_list = event.source().names()
        if event.source() is self:
            row_i = self.drop_position(event)
            QTimer.singleShot(
                0, lambda: self.variables_placed.emit(name_list, row_i))
        else:
            QTimer.singleShot(
                0, lambda: self.variables_dropped.emit(name_list))
