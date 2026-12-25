"""The top panel, with the session buttons and the creation buttons."""

from PyQt6.QtWidgets import QFrame, QHBoxLayout

from view import theme
from view.icon_button import IconButton, add_joined_buttons

NOT_AVAILABLE_TEXT_STR = "This function isn't available yet."


class TopPanel(QFrame):
    """The horizontal panel at the top of the main window.

    Attributes:
        new_button, save_button, open_button: the first group.
        index_button, envelope_filter_button, criteria_table_button: the
            second group.
    """

    def __init__(self) -> None:
        """Create the two groups of buttons.

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setObjectName("top_panel")
        # LLFR-00004: the session buttons, in this order.
        self.new_button = IconButton(
            "new", "New", "Clear everything and start again")
        self.save_button = IconButton(
            "save", "Save", "Save the current choices to a file")
        self.open_button = IconButton("open", "Open", "Open saved choices")
        # LLFR-00005: the creation buttons, in this order.
        self.index_button = IconButton(
            "create_index", "Index", "Create an index of plant linear models")
        self.envelope_filter_button = IconButton(
            "create_filter", "Envelope filter",
            "Create or edit an envelope filter")
        # LLFR-00094: the criteria table isn't available yet.
        self.criteria_table_button = IconButton(
            "create_criteria", "Criteria table", NOT_AVAILABLE_TEXT_STR)
        self.criteria_table_button.setEnabled(False)

        panel_layout = QHBoxLayout(self)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.setSpacing(0)
        for button_list in (
                [self.new_button, self.save_button, self.open_button],
                [self.index_button, self.envelope_filter_button,
                 self.criteria_table_button]):
            add_joined_buttons(panel_layout, button_list)
            panel_layout.addSpacing(theme.GROUP_SPACING_I)
        panel_layout.addStretch()
