"""The button that opens a session, with the list of the recent ones.

It looks like one button, as in pitangas_plot: the folder opens the file
dialog and the small arrow beside it opens the list (HLFR-00244).
"""

import html

from PyQt6.QtCore import QEvent, QPoint, QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import (
    QAction, QColor, QEnterEvent, QIcon, QMouseEvent, QPainter, QPaintEvent,
    QPen, QPolygonF)
from PyQt6.QtWidgets import (
    QLabel, QMenu, QStyle, QStyleOptionButton, QWidgetAction)

from model.recent_sessions import shown_sessions
from view import last_folders, theme
from view.icon_button import IconButton

BROWSE_STR = "Browse…"
CLEAR_STR = "Clear recent sessions"
NO_SESSION_STR = "No recent sessions"


class SessionRow(QLabel):
    """The line of a recent session (LLFR-00765, LLFR-00766).

    Inputs:
        path_str: the path of its file.
        choose: a function without inputs, called on a click.
        enter: a function without inputs, called when the mouse comes.
    """

    def __init__(self, path_str: str, choose, enter) -> None:
        """Write the name in bold and the folder paler (LLFR-00765).

        Inputs:
            path_str, choose, enter: see the class.
        Outputs: none.
        """
        super().__init__()
        self.choose = choose
        self.enter = enter
        # The path of a session that was opened on this computer.
        folder_str, _, name_str = path_str.replace("\\", "/").rpartition("/")
        folder_str = self.fontMetrics().elidedText(
            folder_str, Qt.TextElideMode.ElideMiddle,
            theme.RECENT_FOLDER_WIDTH_I)
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setText(f"<b>{html.escape(name_str)}</b>&nbsp;&nbsp;&nbsp;"
                     f"<span style='color: {theme.HINT_COLOR_STR}'>"
                     f"{html.escape(folder_str)}</span>")
        self.setToolTip(html.escape(path_str))
        self.setObjectName("recent_session")
        # Not in the style sheet, which comes after the menu measures it.
        self.setContentsMargins(*theme.RECENT_MARGIN_TUPLE)

    def show_active(self, is_active_b: bool) -> None:
        """Highlight the line or not (LLFR-00772).

        Inputs:
            is_active_b: True to highlight it.
        Outputs: none.
        """
        self.setProperty("active", "true" if is_active_b else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def enterEvent(self, event: QEnterEvent) -> None:
        """Highlight the line under the mouse (LLFR-00772).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.enter()
        super().enterEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Choose the session (LLFR-00767).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self.choose()


class OpenSessionButton(IconButton):
    """The open button of the top panel (LLFR-00758).

    Attributes:
        open_path: a function that opens the session of a path. The app
            sets it.
        is_over_arrow_b: True while the mouse is over the arrow, False
            over the folder and None outside the button.
    """

    def __init__(self) -> None:
        """Create the button, wider than the others (LLFR-00758).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("open", "Open saved session",
                         "The arrow shows the recent sessions")
        self.setFixedWidth(theme.JOINED_BUTTON_SIZE_I
                           + theme.ARROW_WIDTH_I)
        self.open_path = None
        self.is_over_arrow_b = None
        self.is_arrow_pressed_b = False
        self.setMouseTracking(True)

    def arrow_rect(self) -> QRect:
        """Return the place of the arrow (LLFR-00758).

        Inputs: none.
        Outputs: the right part of the button.
        """
        return self.rect().adjusted(
            self.width() - theme.ARROW_WIDTH_I, 0, 0, 0)

    # The list

    def create_menu(self, choose) -> QMenu:
        """Create the list of the recent sessions (LLFR-00764).

        Inputs:
            choose: a function that receives what the user chose: a
                function without inputs that does it.
        Outputs: the menu, not shown yet.
        """
        menu = QMenu(self)
        menu.setToolTipsVisible(True)
        menu.addAction(BROWSE_STR).triggered.connect(
            lambda: choose(self.click))
        menu.addSeparator()
        path_list = shown_sessions(last_folders.recent_sessions())
        for path_str in path_list:
            menu.addAction(self.create_row(menu, path_str, choose))
        if not path_list:
            # LLFR-00768: a pale text that does nothing.
            label = QLabel(NO_SESSION_STR)
            label.setContentsMargins(*theme.RECENT_MARGIN_TUPLE)
            label.setStyleSheet(f"color: {theme.DISABLED_TEXT_COLOR_STR};")
            action = QWidgetAction(menu)
            action.setText(NO_SESSION_STR)
            action.setDefaultWidget(label)
            action.setEnabled(False)
            menu.addAction(action)

        def show_active(active_action: QAction) -> None:
            """Highlight only the line of one action (LLFR-00772).

            Inputs:
                active_action: that of the mouse or of the arrow keys.
            Outputs: none.
            """
            for action in menu.actions():
                if action.data():
                    action.defaultWidget().show_active(
                        action is active_action)

        menu.hovered.connect(show_active)
        menu.addSeparator()
        menu.addAction(CLEAR_STR).triggered.connect(
            lambda: last_folders.keep_sessions([]))
        return menu

    def create_row(self, menu: QMenu, path_str: str, choose) -> QAction:
        """Create the line of a session (LLFR-00765, LLFR-00767).

        Inputs:
            menu, choose: see create_menu.
            path_str: the path of its file.
        Outputs: the action of the menu.
        """
        def open_session() -> None:
            """Open the session of the line (LLFR-00767).

            Inputs: none.
            Outputs: none.
            """
            choose(lambda: self.run(lambda: self.open_path(path_str)))

        def click_row() -> None:
            """Close the list and choose the line (LLFR-00767).

            Inputs: none.
            Outputs: none.
            """
            menu.close()
            open_session()

        def enter_row() -> None:
            """Make the line the active one of the list (LLFR-00772).

            Inputs: none.
            Outputs: none.
            """
            menu.setActiveAction(action)
            menu.hovered.emit(action)

        action = QWidgetAction(menu)
        action.setData(path_str)
        action.setDefaultWidget(SessionRow(
            path_str, click_row, enter_row))
        # The Enter key.
        action.triggered.connect(open_session)
        return action

    def show_list(self) -> None:
        """Show the list below the button (LLFR-00759, LLFR-00760).

        Inputs: none.
        Outputs: none. What the user chose runs after the list closes, as
            it can ask questions.
        """
        chosen_list = []
        menu = self.create_menu(chosen_list.append)
        self.active_timer.stop()
        self.setChecked(True)
        try:
            menu.exec(self.mapToGlobal(QPoint(0, self.height())))
        finally:
            self.show_state()
            menu.deleteLater()
        if chosen_list:
            chosen_list[0]()

    # The mouse

    def mousePressEvent(self, event: QMouseEvent) -> None:
        """Keep a click on the arrow from opening the dialog (LLFR-00759).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.is_arrow_pressed_b = (
            event.button() == Qt.MouseButton.LeftButton
            and self.arrow_rect().contains(event.position().toPoint()))
        if not self.is_arrow_pressed_b:
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        """Show the list after a click on the arrow (LLFR-00759).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if not self.is_arrow_pressed_b:
            super().mouseReleaseEvent(event)
            return
        self.is_arrow_pressed_b = False
        if self.arrow_rect().contains(event.position().toPoint()):
            self.show_list()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        """Follow the part under the mouse (LLFR-00769).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.is_over_arrow_b = self.arrow_rect().contains(
            event.position().toPoint())
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event: QEvent) -> None:
        """Forget the part under the mouse (LLFR-00769).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        self.is_over_arrow_b = None
        super().leaveEvent(event)

    def paintEvent(self, event: QPaintEvent) -> None:
        """Paint the folder and the arrow on one button (LLFR-00758).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        option = QStyleOptionButton()
        self.initStyleOption(option)
        option.icon = QIcon()
        # LLFR-00769: only one part is highlighted, below.
        option.state &= ~QStyle.StateFlag.State_MouseOver
        painter = QPainter(self)
        self.style().drawControl(QStyle.ControlElement.CE_PushButton,
                                 option, painter, self)
        folder_rect = self.rect().adjusted(0, 0, -theme.ARROW_WIDTH_I, 0)
        is_active_b = self.isChecked()
        if (self.isEnabled() and not is_active_b
                and self.is_over_arrow_b is not None):
            part_rect = (self.arrow_rect() if self.is_over_arrow_b
                         else folder_rect)
            painter.fillRect(part_rect.adjusted(1, 2, -2, -2),
                             QColor(theme.BUTTON_PRESSED_COLOR_STR))
        icon_rect = QRect(QPoint(0, 0), self.iconSize())
        icon_rect.moveCenter(folder_rect.center())
        self.icon().paint(
            painter, icon_rect, Qt.AlignmentFlag.AlignCenter,
            QIcon.Mode.Normal if self.isEnabled() else QIcon.Mode.Disabled,
            QIcon.State.On if is_active_b else QIcon.State.Off)
        color_str = theme.TEXT_COLOR_STR
        if not self.isEnabled():
            color_str = theme.DISABLED_TEXT_COLOR_STR
        elif is_active_b:
            color_str = theme.SURFACE_COLOR_STR
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(
            QColor(color_str), 1.5, Qt.PenStyle.SolidLine,
            Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        # A little to the left, nearer to its folder.
        center = QRectF(self.arrow_rect()).center() - QPointF(2.0, 0.0)
        painter.drawPolyline(QPolygonF([
            center + QPointF(-3.0, -1.75), center + QPointF(0.0, 1.75),
            center + QPointF(3.0, -1.75)]))
        painter.end()
