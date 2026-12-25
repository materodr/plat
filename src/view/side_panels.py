"""The filtering panel and the analysis panel."""

from PyQt6.QtWidgets import QFrame, QLabel, QVBoxLayout

from view import theme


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
        # LLFR-00003: the title, the only content of the analysis panel.
        self.title_label = QLabel(title_str)
        self.title_label.setObjectName("panel_title")
        self.panel_layout = QVBoxLayout(self)
        self.panel_layout.setContentsMargins(*[theme.PANEL_PADDING_I] * 4)
        self.panel_layout.addWidget(self.title_label)
        self.panel_layout.addStretch()


class FilteringPanel(SidePanel):
    """The panel on the left, where the user chooses the models."""

    def __init__(self) -> None:
        """Create the panel (LLFR-00002).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("filtering_panel", "Filtering")


class AnalysisPanel(SidePanel):
    """The panel on the right, where the user chooses the analyses."""

    def __init__(self) -> None:
        """Create the panel, with only its title (LLFR-00003).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("analysis_panel", "Analysis")
