"""The buttons with an icon, in the style of pitangas_plot."""

from PyQt6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QWidget

from view import theme
from view.icons import IconEngine
from view.widgets import action_button


class IconButton(QPushButton):
    """A square button that shows an icon, as those of pitangas_plot.

    It is active, with a dark background, while its function runs or its
    window is open (LLFR-00141).

    Inputs:
        icon_name_str: a name of view.icon_shapes.
        name_str: the name of the button.
        detail_str: what the button does.
    """

    def __init__(self, icon_name_str: str, name_str: str,
                 detail_str: str) -> None:
        """Create the button (LLFR-00138, LLFR-00139).

        Inputs:
            icon_name_str, name_str, detail_str: see the class.
        Outputs: none.
        """
        super().__init__(QIcon(IconEngine(icon_name_str)), "")
        self.icon_name_str = icon_name_str
        self.window_shown = None
        self.is_busy_b = False
        self.setObjectName("icon_button")
        self.setAccessibleName(name_str)
        self.show_detail(detail_str)
        self.setCheckable(True)
        self.set_size(theme.JOINED_BUTTON_SIZE_I, theme.JOINED_ICON_SIZE_I)
        # The user sees the active color also when the function is fast.
        self.active_timer = QTimer(self)
        self.active_timer.setSingleShot(True)
        self.active_timer.setInterval(theme.ACTIVE_TIME_MS_I)
        self.active_timer.timeout.connect(self.show_state)

    def set_size(self, button_size_i: int, icon_size_i: int) -> None:
        """Set the sizes of the button and of its icon (LLFR-00189).

        Inputs:
            button_size_i, icon_size_i: the sides, in pixels.
        Outputs: none.
        """
        self.setFixedSize(button_size_i, button_size_i)
        self.setIconSize(QSize(icon_size_i, icon_size_i))

    def show_detail(self, detail_str: str) -> None:
        """Set the tip: the name and a text below it (LLFR-00139).

        Inputs:
            detail_str: what the button does, why it is disabled, or ""
                when the name already says it.
        Outputs: none.
        """
        if detail_str:
            detail_str = (f"<br><span style='color: {theme.HINT_COLOR_STR}'>"
                          f"{detail_str}</span>")
        self.setToolTip("<p style='white-space: pre'>"
                        f"{self.accessibleName()}{detail_str}</p>")

    def set_look(self, property_str: str, is_on_b: bool) -> None:
        """Turn on or off a look of the style sheet.

        Inputs:
            property_str: "linked" (LLFR-00303) or "unavailable"
                (LLFR-00297).
            is_on_b: True to turn it on.
        Outputs: none.
        """
        self.setProperty(property_str, "true" if is_on_b else "false")
        self.style().unpolish(self)
        self.style().polish(self)

    def set_available(self, is_available_b: bool) -> None:
        """Look disabled but still take clicks (LLFR-00297).

        Inputs:
            is_available_b: False to look disabled.
        Outputs: none.
        """
        self.setIcon(QIcon(IconEngine(self.icon_name_str,
                                      not is_available_b)))
        self.set_look("unavailable", not is_available_b)

    def connect_action(self, action) -> None:
        """Set what a click does (LLFR-00141).

        Inputs:
            action: a function without inputs.
        Outputs: none.
        """
        self.clicked.connect(lambda: self.run(action))

    def run(self, action) -> None:
        """Be active while the function runs (LLFR-00141).

        Inputs:
            action: a function without inputs.
        Outputs: none.
        """
        self.active_timer.stop()
        self.setChecked(True)
        self.repaint()
        try:
            action()
        finally:
            self.active_timer.start()

    def follow_window(self, window: QWidget) -> None:
        """Be active while a window is open (LLFR-00141).

        Inputs:
            window: the window that the button opens.
        Outputs: none.
        """
        self.window_shown = window
        window.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """See that the window opens or closes (LLFR-00141).

        Inputs:
            watched: the window.
            event: what happens to it.
        Outputs: False, so the window still receives the event.
        """
        if (watched is self.window_shown
                and event.type() in (QEvent.Type.Show, QEvent.Type.Hide)):
            self.setChecked(event.type() == QEvent.Type.Show)
        return False

    def show_busy(self, is_busy_b: bool) -> None:
        """Be active while a long function runs (LLFR-00141).

        Inputs:
            is_busy_b: True while it runs.
        Outputs: none.
        """
        if is_busy_b != self.is_busy_b:
            self.is_busy_b = is_busy_b
            self.show_state()

    def show_state(self) -> None:
        """Stay active while the function runs or the window is open.

        Inputs: none.
        Outputs: none (LLFR-00141).
        """
        self.setChecked(self.is_busy_b or (
            self.window_shown is not None and self.window_shown.isVisible()))


def add_joined_buttons(layout: QHBoxLayout, button_list: list) -> None:
    """Add a group of buttons that touch each other (LLFR-00140).

    Inputs:
        layout: a row without spacing.
        button_list: the IconButton objects, at least one.
    Outputs: none.
    """
    segment_list = ["first", *["middle"] * (len(button_list) - 2), "last"]
    if len(button_list) == 1:
        segment_list = ["single"]
    for button, segment_str in zip(button_list, segment_list):
        button.setProperty("segment", segment_str)
        layout.addWidget(button)


def small_icon_button(icon_name_str: str, name_str: str, detail_str: str,
                      action) -> IconButton:
    """Create a button that shows only its icon (LLFR-00144).

    Inputs:
        icon_name_str, name_str, detail_str: see IconButton.
        action: a function without inputs, called on a click.
    Outputs: the button, which never stays active.
    """
    button = IconButton(icon_name_str, name_str, detail_str)
    button.set_size(theme.ICON_BUTTON_SIZE_I, theme.ICON_SIZE_I)
    button.setCheckable(False)
    button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    button.setAutoDefault(False)
    button.clicked.connect(lambda: action())
    return button


def add_button(text_str: str, action) -> QPushButton:
    """Create a button with the add icon beside its text (LLFR-00144).

    Inputs:
        text_str: the text, which says where the button adds.
        action: a function without inputs, called on a click.
    Outputs: the button.
    """
    button = action_button(text_str, action)
    button.setIcon(QIcon(IconEngine("add")))
    button.setIconSize(QSize(theme.SMALL_ICON_SIZE_I,
                             theme.SMALL_ICON_SIZE_I))
    return button
