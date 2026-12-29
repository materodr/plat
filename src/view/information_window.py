"""The information window: author, terms and command line (HLFR-00226)."""

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget)

from view import theme
from view.file_dialogs import FileDialogs
from view.widgets import thin_line, titled_label

AUTHOR_EMAIL_STR = "materodr@outlook.com"
# LLFR-00721: the terms of use.
TERMS_STR = (
    "\u00a9 2026 Mateus Rodrigues. plat is free to use and to share. You "
    "may copy and redistribute it, unchanged and with this notice, at no "
    "charge. You may not sell it, alone or as part of any product, package "
    "or paid service.")
# LLFR-00722: its place is ready for the instructions.
COMMAND_LINE_STR = ("The use of plat from the command line will come in a "
                    "later version.")


class InformationWindow(QDialog):
    """Show who made plat and how it can be used (LLFR-00719).

    Inputs:
        parent_widget: the main window.

    Attributes:
        text_list: the labels of the three parts, from top to bottom.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Create the three parts (LLFR-00719).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.setWindowTitle("Information")
        self.setFixedWidth(theme.INFORMATION_WINDOW_WIDTH_I)
        self.text_list = []
        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(*[theme.PANEL_PADDING_I] * 4)
        window_layout.setSpacing(theme.PANEL_SPACING_I)
        # LLFR-00720: a click on the address writes to the author.
        link_str = (f"Mateus Rodrigues, <a href='mailto:{AUTHOR_EMAIL_STR}' "
                    f"style='color: {theme.LINK_COLOR_STR}'>"
                    f"{AUTHOR_EMAIL_STR}</a>")
        for title_str, text_str in (("Author", link_str),
                                    ("Terms of use", TERMS_STR),
                                    ("Command line", COMMAND_LINE_STR)):
            if self.text_list:
                window_layout.addWidget(thin_line())
            window_layout.addWidget(titled_label(title_str, "panel_title"))
            label = QLabel(text_str)
            label.setWordWrap(True)
            # LLFR-00724: the texts can be copied.
            label.setTextInteractionFlags(
                Qt.TextInteractionFlag.TextSelectableByMouse
                | Qt.TextInteractionFlag.LinksAccessibleByMouse)
            label.linkActivated.connect(self.open_mail)
            window_layout.addWidget(label)
            self.text_list.append(label)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.close)
        window_layout.addWidget(button_box)
        # Without this, Qt leaves empty space around the short texts.
        self.setFixedHeight(window_layout.totalHeightForWidth(self.width()))

    def open_mail(self, link_str: str) -> None:
        """Start a message to the author (LLFR-00720, LLFR-00723).

        Inputs:
            link_str: the link that was clicked.
        Outputs: none.
        """
        if not QDesktopServices.openUrl(QUrl(link_str)):
            FileDialogs(self).show_problem(
                "The mail program can't be opened",
                f"Write to {AUTHOR_EMAIL_STR}.")
