"""The lists between which the user drags analyses (LLFR-00252)."""

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QDropEvent, QKeyEvent
from PyQt6.QtWidgets import QAbstractItemView, QListWidget

from view import theme
from view.set_list import SetList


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
    """The list of analyses, whose selected items can be dragged.

    Signals:
        analyses_chosen(): the user double-clicked an analysis, or pressed
            the Enter key, so the selected ones go where a drop would
            take them (LLFR-00584, LLFR-00585).
    """

    analyses_chosen = pyqtSignal()

    def __init__(self) -> None:
        """Create the empty list (LLFR-00252).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.itemDoubleClicked.connect(lambda _: self.choose_selected())

    def choose_selected(self) -> None:
        """Tell that the selected analyses were chosen (LLFR-00584).

        Inputs: none.
        Outputs: none.
        """
        if self.selectedItems():
            self.analyses_chosen.emit()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Choose with the Enter key (LLFR-00584, LLFR-00585).

        Inputs:
            event: the event of Qt.
        Outputs: none. A key that is held down counts once.
        """
        if event.key() not in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            super().keyPressEvent(event)
        elif not event.isAutoRepeat():
            self.choose_selected()

    def startDrag(self, action: Qt.DropAction) -> None:
        """Start a drag that only copies, so the list stays (LLFR-00252).

        Inputs:
            action: the actions that Qt proposes, not used.
        Outputs: none.
        """
        super().startDrag(Qt.DropAction.CopyAction)


class AnalysisDrop:
    """Accepts the analyses that are dragged from one list (LLFR-00252).

    The class that extends it comes from this one and from a view of Qt,
    in this order.

    Attributes:
        source_list: the only list whose items it accepts.
    """

    source_list = None

    def accept_analyses(self, event: QDropEvent) -> bool:
        """Accept only what comes from the list of analyses.

        Inputs:
            event: a drag over the view, or a drop (LLFR-00252,
                LLFR-00534).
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
        """See a drag that enters the view (LLFR-00252).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_analyses(event)

    def dragMoveEvent(self, event: QDropEvent) -> None:
        """See a drag that moves over the view (LLFR-00252).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.accept_analyses(event)


class AnalysisSetList(AnalysisDrop, SetList):
    """The analysis set, on which the user drops analyses.

    Its own elements can be dragged to another place too (LLFR-00649).

    Inputs:
        source_list: the other list whose items it accepts.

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
        self.setMinimumWidth(theme.LIST_MINIMUM_WIDTH_I)

    def dragEnterEvent(self, event: QDropEvent) -> None:
        """See a drag that enters the list (LLFR-00252, LLFR-00649).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if not self.accept_analyses(event):
            SetList.dragEnterEvent(self, event)

    def dragMoveEvent(self, event: QDropEvent) -> None:
        """See a drag over the list (LLFR-00252, LLFR-00650).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if not self.accept_analyses(event):
            SetList.dragMoveEvent(self, event)

    def dropEvent(self, event: QDropEvent) -> None:
        """Tell what was dropped (LLFR-00252, LLFR-00649).

        Inputs:
            event: the event of Qt.
        Outputs: none. The signal waits until the drag is over.
        """
        if self.accept_analyses(event):
            QTimer.singleShot(0, self.analyses_dropped.emit)
        else:
            SetList.dropEvent(self, event)
