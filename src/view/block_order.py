"""The drag that changes the order of the blocks of a list.

A block is what moves as one: a variable of a summary table definition,
or a case of the execution batch with its analyses.
"""

from PyQt6.QtCore import QRect
from PyQt6.QtGui import (
    QColor, QDragLeaveEvent, QDropEvent, QPainter, QPaintEvent, QPen)

from view import theme


class BlockOrder:
    """Shows where the dragged blocks of a list or tree of Qt would go.

    The class that extends it comes from this one and from a view of Qt,
    in this order, and has the functions block_count and block_rect.

    Attributes:
        drop_row_i: the block before which the dragged ones would go, or
            None.
    """

    drop_row_i = None

    def block_count(self) -> int:
        """Return the number of blocks (LLFR-00513, LLFR-00527).

        Inputs: none.
        Outputs: the number.
        """
        raise NotImplementedError

    def block_rect(self, row_i: int) -> QRect:
        """Return the place of a block (LLFR-00513, LLFR-00527).

        Inputs:
            row_i: its position.
        Outputs: its rectangle in the viewport.
        """
        raise NotImplementedError

    def drop_position(self, event: QDropEvent) -> int:
        """Find the place that is nearest to the mouse (LLFR-00513).

        Inputs:
            event: a drag over the view, or a drop.
        Outputs: the block before which a drop goes, or their number.
        """
        y_i = event.position().toPoint().y()
        for row_i in range(self.block_count()):
            if y_i < self.block_rect(row_i).center().y():
                return row_i
        return self.block_count()

    def follow_drag(self, event: QDropEvent) -> None:
        """Move the line of the new place (LLFR-00514, LLFR-00528).

        Inputs:
            event: a drag over the view.
        Outputs: none. Near an end, the view scrolls to what follows.
        """
        y_i = event.position().toPoint().y()
        margin_i = self.autoScrollMargin()
        step_i = (int(y_i > self.viewport().height() - margin_i)
                  - int(y_i < margin_i))
        scroll_bar = self.verticalScrollBar()
        scroll_bar.setValue(scroll_bar.value()
                            + step_i * scroll_bar.singleStep())
        self.show_drop_row(self.drop_position(event))

    def show_drop_row(self, row_i) -> None:
        """Show the line before a block (LLFR-00514, LLFR-00528).

        Inputs:
            row_i: the position of the block, or None for no line.
        Outputs: none.
        """
        if row_i != self.drop_row_i:
            self.drop_row_i = row_i
            self.viewport().update()

    def dragLeaveEvent(self, event: QDragLeaveEvent) -> None:
        """Hide the line when the drag leaves (LLFR-00514, LLFR-00528).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.show_drop_row(None)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw the line of the new place (LLFR-00514, LLFR-00528).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().paintEvent(event)
        count_i = self.block_count()
        if self.drop_row_i is None or not count_i:
            return
        if self.drop_row_i < count_i:
            y_i = max(self.block_rect(self.drop_row_i).top(), 1)
        else:
            y_i = min(self.block_rect(count_i - 1).bottom(),
                      self.viewport().height() - 1)
        painter = QPainter(self.viewport())
        painter.setPen(QPen(QColor(theme.LINK_COLOR_STR), 2))
        painter.drawLine(0, y_i, self.viewport().width(), y_i)
        painter.end()
