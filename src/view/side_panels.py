"""The base of the side panels."""

from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout

from view import theme
from view.widgets import thin_line


class SidePanel(QFrame):
    """A vertical panel with a title at its top.

    Inputs:
        name_str: the name of the panel in the style sheet.
        title_str: the title that the user sees.

    Attributes:
        title_label: the title.
        panel_layout: where the contents of the panel go, below the title.
    """

    def __init__(self, name_str: str, title_str: str) -> None:
        """Create the panel with its title.

        Inputs:
            name_str, title_str: see the class.
        Outputs: none.
        """
        super().__init__()
        self.setObjectName(name_str)
        self.setMinimumWidth(theme.PANEL_MINIMUM_WIDTH_I)
        # LLFR-00003: the title, at the top of the panel.
        self.title_label = QLabel(title_str)
        self.title_label.setObjectName("panel_title")
        self.panel_layout = QVBoxLayout(self)
        self.panel_layout.setContentsMargins(*[theme.PANEL_PADDING_I] * 4)
        self.panel_layout.addWidget(self.title_label)

    def add_line(self) -> None:
        """End a block with a line (LLFR-00137, LLFR-00191, LLFR-00257).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addSpacing(theme.LINE_MARGIN_I)
        self.panel_layout.addWidget(thin_line())
        self.panel_layout.addSpacing(theme.LINE_MARGIN_I)
