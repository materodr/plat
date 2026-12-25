"""The lists between which the user drags variables (LLFR-00153)."""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QAbstractItemView, QListWidget

from view import theme


class VariableList(QListWidget):
    """A list of variables that can be dragged to the other lists.

    Signals:
        variables_dropped(list): the names that the user dropped on this
            list from another one. The list itself doesn't change.
    """

    variables_dropped = pyqtSignal(list)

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

    def names(self) -> list:
        """Return the selected variables (LLFR-00153).

        Inputs: none.
        Outputs: their names, from top to bottom.
        """
        return [self.item(row_i).text() for row_i in range(self.count())
                if self.item(row_i).isSelected()]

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
        """Accept only what comes from another of these lists.

        Inputs:
            event: a drag over the list, or a drop (LLFR-00153).
        Outputs: True when it was accepted.
        """
        source = event.source()
        is_accepted_b = (isinstance(source, VariableList)
                         and source is not self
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
        """See a drag that moves over the list (LLFR-00153).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_variables(event)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell which variables were dropped (LLFR-00153).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over, because
            it can open a question.
        """
        if self.accept_variables(event):
            name_list = event.source().names()
            QTimer.singleShot(
                0, lambda: self.variables_dropped.emit(name_list))
