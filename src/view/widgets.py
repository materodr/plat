"""Small widgets that several windows use."""

import html
import os

from PyQt6.QtCore import QPoint, QSize, Qt
from PyQt6.QtGui import QResizeEvent
from PyQt6.QtWidgets import (
    QAbstractItemView, QFrame, QLabel, QMenu, QPushButton, QSizePolicy)

from view import theme
from view.file_dialogs import FileDialogs
from view.file_manager import show_in_file_manager

NOTHING_CHOSEN_STR = "None chosen"


class ElidedLabel(QLabel):
    """A label of one line that cuts a long text in its middle.

    The whole text is in its tip, so names such as those of the plant
    linear models never widen the panel (LLFR-00128). The name of a file
    or folder is blue and underlined (LLFR-00156), and a click on it opens
    the folder in the file manager (LLFR-00179).

    Attributes:
        path_str: the path of the file or folder shown, or "".
        full_text_str: the whole text that the user reads.
        open_path: a function of the path that a click on the name calls
            instead, or None (LLFR-00442).
    """

    def __init__(self, text_str: str = "") -> None:
        """Create the label.

        Inputs:
            text_str: the whole text (LLFR-00128).
        Outputs: none.
        """
        super().__init__()
        self.path_str = ""
        self.open_path = None
        self.setTextFormat(Qt.TextFormat.RichText)
        self.linkActivated.connect(lambda _: self.follow_link())
        # LLFR-00168: the name ends where the button beside it ends.
        self.setAlignment(Qt.AlignmentFlag.AlignLeft
                          | Qt.AlignmentFlag.AlignBottom)
        # The space below the text of the numbers, which end there too.
        self.setContentsMargins(0, 0, 0, 1)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,
                           QSizePolicy.Policy.Preferred)
        self.set_full_text(text_str)

    def set_full_text(self, text_str: str, tip_str: str = "") -> None:
        """Change the text (LLFR-00128).

        Inputs:
            text_str: the whole text.
            tip_str: the tip, or "" to show the whole text in it.
        Outputs: none.
        """
        self.full_text_str = text_str
        self.name_str = ""
        self.path_str = ""
        self.setToolTip(tip_str or text_str)
        self.elide()

    def show_path(self, path_str: str, empty_str: str = NOTHING_CHOSEN_STR,
                  detail_str: str = "") -> None:
        """Show the name of a file or folder (LLFR-00128, LLFR-00156).

        Inputs:
            path_str: its path, which becomes the tip, or "".
            empty_str: the text shown without a path.
            detail_str: a text after the name.
        Outputs: none.
        """
        name_str = name_of(path_str)
        self.set_full_text(name_str + detail_str if name_str else empty_str,
                           path_str)
        self.name_str = name_str
        self.path_str = path_str
        self.elide()

    def elide(self) -> None:
        """Cut the text to the width of the label (LLFR-00128).

        Inputs: none.
        Outputs: none.
        """
        metrics = self.fontMetrics()
        detail_str = self.full_text_str[len(self.name_str):]
        if not self.name_str:
            self.setText(html.escape(metrics.elidedText(
                detail_str, Qt.TextElideMode.ElideMiddle, self.width())))
            return
        name_str = metrics.elidedText(
            self.name_str, Qt.TextElideMode.ElideMiddle,
            self.width() - metrics.horizontalAdvance(detail_str))
        self.setText(f"<a href='show'>{file_name_html(name_str)}</a>"
                     + html.escape(detail_str))

    def follow_link(self) -> None:
        """Do what a click on the name does (LLFR-00179, LLFR-00442).

        Inputs: none.
        Outputs: none.
        """
        if self.open_path is None:
            self.show_place()
        else:
            self.open_path(self.path_str)

    def show_place(self) -> None:
        """Open the folder in the file manager (LLFR-00179).

        Inputs: none.
        Outputs: none. The user is told when it can't be shown
            (LLFR-00181).
        """
        if not show_in_file_manager(self.path_str):
            FileDialogs(self.window()).show_file_problem(
                self.path_str, f"It couldn't be shown:\n{self.path_str}\n\n"
                "It may have been moved, renamed or deleted.")

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Cut the text again at the new width (LLFR-00128).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().resizeEvent(event)
        self.elide()

    def minimumSizeHint(self) -> QSize:
        """Let the label become narrow (LLFR-00128).

        Inputs: none.
        Outputs: a small width with the usual height.
        """
        return QSize(40, super().minimumSizeHint().height())


def name_of(path_str: str) -> str:
    """Return the name of a file or folder (LLFR-00128).

    Inputs:
        path_str: its path, or "".
    Outputs: the name without the path that leads to it.
    """
    return os.path.basename(os.path.normpath(path_str)) if path_str else ""


def file_name_html(name_str: str) -> str:
    """Write the name of a file or folder in blue (LLFR-00156).

    Inputs:
        name_str: the name.
    Outputs: the underlined name, as HTML.
    """
    return (f"<span style='color: {theme.LINK_COLOR_STR}; text-decoration: "
            f"underline'>{html.escape(name_str)}</span>")


def action_button(text_str: str, action, name_str: str = "") -> QPushButton:
    """Create a button that takes the focus when it is clicked.

    On macOS a button doesn't take the focus by itself, and the text box
    being edited would keep a value that wasn't checked yet (LLFR-00069,
    LLFR-00078).

    Inputs:
        text_str: the text of the button.
        action: a function without inputs, called on a click.
        name_str: its name in the style sheet, or "".
    Outputs: the button.
    """
    button = QPushButton(text_str)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setAutoDefault(False)
    button.setObjectName(name_str)
    button.clicked.connect(lambda: action())
    return button


def titled_label(text_str: str, name_str: str) -> QLabel:
    """Create a label with a style of its own (LLFR-00079).

    Inputs:
        text_str: the text.
        name_str: "section_title" or "hint".
    Outputs: the label.
    """
    label = QLabel(text_str)
    label.setObjectName(name_str)
    label.setWordWrap(name_str == "hint")
    return label


def thin_line() -> QFrame:
    """Create the line that separates two blocks (LLFR-00137).

    Inputs: none.
    Outputs: a horizontal line, one pixel thick.
    """
    line = QFrame()
    line.setObjectName("thin_line")
    line.setFixedHeight(1)
    return line


def add_remove_menu(list_view: QAbstractItemView, remove, remove_all,
                    is_selected=lambda item: item.isSelected(),
                    more_actions=lambda item: (),
                    remove_text=lambda item: "Remove") -> None:
    """Let the right button remove lines of a list (LLFR-00283).

    Inputs:
        list_view: a QListWidget or a QTreeWidget.
        remove: a function without inputs, which removes the selected
            lines.
        remove_all: a function without inputs, which removes all the
            lines (LLFR-00578).
        is_selected: tells whether a line counts as selected.
        more_actions: gives, for the line under the mouse, tuples (text,
            function without inputs), shown above it (LLFR-00394).
        remove_text: gives the text of the option for that line
            (LLFR-00402).
    Outputs: none.
    """
    def open_menu(position: QPoint) -> None:
        """Open the menu at the mouse (LLFR-00283).

        Inputs:
            position: the place of the click in the list.
        Outputs: none.
        """
        menu = remove_menu(list_view, position, remove, remove_all,
                           is_selected, more_actions, remove_text)
        if menu is not None:
            menu.popup(list_view.viewport().mapToGlobal(position))

    list_view.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
    list_view.customContextMenuRequested.connect(open_menu)


def remove_menu(list_view: QAbstractItemView, position: QPoint, remove,
                remove_all, is_selected, more_actions=lambda item: (),
                remove_text=lambda item: "Remove"):
    """Create the menu of the line under the mouse (LLFR-00283).

    Inputs:
        list_view, remove, remove_all, is_selected, more_actions,
            remove_text: see add_remove_menu.
        position: the place of the click in the list.
    Outputs: the QMenu, or None when there is no line there.
    """
    item = list_view.itemAt(position)
    if item is None:
        return None
    if not is_selected(item):
        # LLFR-00284: the menu is about the line that was clicked.
        list_view.clearSelection()
        item.setSelected(True)
    menu = QMenu(list_view)
    menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    for text_str, action in more_actions(item):
        menu.addAction(text_str, action)
    menu.addAction(remove_text(item), remove)
    menu.addAction("Remove all", remove_all)
    return menu
