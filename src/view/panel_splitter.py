"""The border between two panels, with the blue line of pitangas_plot."""

from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtGui import QColor, QMouseEvent, QPainter, QPaintEvent
from PyQt6.QtWidgets import QSplitter, QSplitterHandle

from view import theme


class PanelSplitterHandle(QSplitterHandle):
    """A border that shows a blue line only while it can be used.

    Attributes:
        is_hovered_b: True while the mouse is over the border.
        is_dragged_b: True while the user drags it.
    """

    def __init__(self, orientation: Qt.Orientation,
                 splitter: QSplitter) -> None:
        """Create the border without its line (LLFR-00171).

        Inputs:
            orientation: that of the splitter.
            splitter: the splitter that it belongs to.
        Outputs: none.
        """
        super().__init__(orientation, splitter)
        self.is_hovered_b = False
        self.is_dragged_b = False
        self.setCursor(Qt.CursorShape.SplitHCursor)

    def is_line_shown(self) -> bool:
        """Tell whether the blue line is drawn (LLFR-00171).

        Inputs: none.
        Outputs: True while the mouse is over the border or drags it.
        """
        return self.is_hovered_b or self.is_dragged_b

    def event(self, event: QEvent) -> bool:
        """Follow the mouse as it comes and goes (LLFR-00171).

        Inputs:
            event: the event of Qt.
        Outputs: True when the event was used.
        """
        if event.type() in (QEvent.Type.Enter, QEvent.Type.Leave):
            self.is_hovered_b = event.type() == QEvent.Type.Enter
            self.update()
        return super().event(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Keep the line during a drag (LLFR-00171).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().mousePressEvent(event)
        self.is_dragged_b = event.button() == Qt.MouseButton.LeftButton
        self.update()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """End a drag (LLFR-00171).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().mouseReleaseEvent(event)
        self.is_dragged_b = False
        self.is_hovered_b = self.rect().contains(event.position().toPoint())
        self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the line in the middle of the border (LLFR-00171).

        Inputs:
            event: the event of Qt.
        Outputs: none. Nothing is drawn while the line is hidden.
        """
        if self.is_line_shown():
            left_i = (self.width() - theme.DIVIDER_WIDTH_I) // 2
            painter = QPainter(self)
            painter.fillRect(left_i, 0, theme.DIVIDER_WIDTH_I, self.height(),
                             QColor(theme.DIVIDER_COLOR_STR))
            painter.end()


class PanelSplitter(QSplitter):
    """Two panels side by side, with a PanelSplitterHandle between them."""

    def createHandle(self) -> QSplitterHandle:
        """Give Qt the border to use (LLFR-00171).

        Inputs: none.
        Outputs: the border.
        """
        return PanelSplitterHandle(self.orientation(), self)
