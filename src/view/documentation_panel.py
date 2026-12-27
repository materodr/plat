"""The documentation panel, on the right of the execute panel."""

from PyQt6.QtCore import Qt

from view import theme
from view.side_panels import SidePanel
from view.widgets import titled_label


class DocumentationPanel(SidePanel):
    """The panel for the documentation, which isn't available yet.

    Attributes:
        message_label: the text that says so.
    """

    def __init__(self) -> None:
        """Create the title and the text (LLFR-00392, LLFR-00393).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("documentation_panel", "Documentation")
        self.setMinimumWidth(theme.DOCUMENTATION_MINIMUM_WIDTH_I)
        self.message_label = titled_label("Not available yet", "hint")
        self.message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.panel_layout.addWidget(self.message_label, 1)
