"""Rows of a list with texts of several styles (LLFR-00156)."""

import math

from PyQt6.QtCore import QModelIndex, QSize, Qt
from PyQt6.QtGui import QPainter, QTextDocument
from PyQt6.QtWidgets import (
    QListView, QStyle, QStyledItemDelegate, QStyleOptionViewItem)

HTML_ROLE_I = Qt.ItemDataRole.UserRole.value
ROW_MARGIN_F = 3.0


class RichTextDelegate(QStyledItemDelegate):
    """Draw the HTML that each row keeps in HTML_ROLE_I.

    Inputs:
        list_view: the list, whose width the texts follow.
    """

    def __init__(self, list_view: QListView) -> None:
        """Keep the list (LLFR-00156).

        Inputs:
            list_view: see the class.
        Outputs: none.
        """
        super().__init__(list_view)
        self.list_view = list_view
        # LLFR-00597: without it, Qt keeps the old places of the rows when
        # only the width of the list changes.
        list_view.setWordWrap(True)

    def document(self, index: QModelIndex) -> QTextDocument:
        """Lay out the text of a row (LLFR-00156).

        Inputs:
            index: the row.
        Outputs: the text, wrapped at the width of the list.
        """
        document = QTextDocument()
        document.setDefaultFont(self.list_view.font())
        document.setDocumentMargin(ROW_MARGIN_F)
        document.setHtml(index.data(HTML_ROLE_I) or "")
        document.setTextWidth(self.list_view.viewport().width())
        return document

    def sizeHint(self, option: QStyleOptionViewItem,
                 index: QModelIndex) -> QSize:
        """Return the size of a row (LLFR-00156).

        Inputs:
            option: not used.
            index: the row.
        Outputs: the size of its text.
        """
        document = self.document(index)
        return QSize(math.ceil(document.idealWidth()),
                     math.ceil(document.size().height()))

    def paint(self, painter: QPainter, option: QStyleOptionViewItem,
              index: QModelIndex) -> None:
        """Draw the background of a row and its text (LLFR-00156).

        Inputs:
            painter: the painter of Qt.
            option: the place and the state of the row.
            index: the row.
        Outputs: none.
        """
        row_option = QStyleOptionViewItem(option)
        self.initStyleOption(row_option, index)
        row_option.text = ""
        self.list_view.style().drawControl(
            QStyle.ControlElement.CE_ItemViewItem, row_option, painter,
            self.list_view)
        painter.save()
        painter.translate(option.rect.topLeft().toPointF())
        self.document(index).drawContents(painter)
        painter.restore()
