"""The lists between which the user drags analyses (LLFR-00252)."""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent
from PyQt6.QtWidgets import QAbstractItemView, QListWidget

from view import theme


class ChoiceList(QListWidget):
    """A list that selects several items with Ctrl and Shift."""

    def __init__(self) -> None:
        """Create the empty list (LLFR-00209).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setObjectName("choice_list")
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)
        # LLFR-00253: narrow panels keep the ratio of the two lists.
        self.setMinimumWidth(theme.LIST_MINIMUM_WIDTH_I)


class AnalysisList(ChoiceList):
    """The list of analyses, whose selected items can be dragged."""

    def __init__(self) -> None:
        """Create the empty list (LLFR-00252).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)

    def startDrag(self, action: Qt.DropAction) -> None:
        """Start a drag that only copies, so the list stays (LLFR-00252).

        Inputs:
            action: the actions that Qt proposes, not used.
        Outputs: none.
        """
        super().startDrag(Qt.DropAction.CopyAction)


class AnalysisBatchList(ChoiceList):
    """The analysis batch, on which the user drops analyses.

    Inputs:
        source_list: the only list whose items it accepts.

    Signals:
        analyses_dropped(): the user dropped the selected analyses of
            source_list. The list itself doesn't change.
    """

    analyses_dropped = pyqtSignal()

    def __init__(self, source_list: AnalysisList) -> None:
        """Create the empty list (LLFR-00252).

        Inputs:
            source_list: see the class.
        Outputs: none.
        """
        super().__init__()
        self.source_list = source_list
        self.setDragDropMode(QAbstractItemView.DragDropMode.DropOnly)
        self.setDropIndicatorShown(False)

    def accept_analyses(self, event: QDropEvent) -> bool:
        """Accept only what comes from the list of analyses.

        Inputs:
            event: a drag over the list, or a drop (LLFR-00252).
        Outputs: True when it was accepted.
        """
        is_accepted_b = event.source() is self.source_list
        if is_accepted_b:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()
        return is_accepted_b

    def dragEnterEvent(self, event: QDropEvent) -> None:
        """See a drag that enters the list (LLFR-00252).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_analyses(event)

    def dragMoveEvent(self, event: QDropEvent) -> None:
        """See a drag that moves over the list (LLFR-00252).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_analyses(event)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell that analyses were dropped (LLFR-00252).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over.
        """
        if self.accept_analyses(event):
            QTimer.singleShot(0, self.analyses_dropped.emit)
