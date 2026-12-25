"""The top panel, with the session buttons and the creation buttons."""

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton

from view import theme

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
        self.new_button = QPushButton("New")
        self.save_button = QPushButton("Save")
        self.open_button = QPushButton("Open")
        # LLFR-00005: the creation buttons, in this order.
        self.index_button = QPushButton("Index")
        self.envelope_filter_button = QPushButton("Envelope filter")
        self.criteria_table_button = QPushButton("Criteria table")
        self.new_button.setToolTip("Clear everything and start again")
        self.save_button.setToolTip("Save the current choices to a file")
        self.open_button.setToolTip("Open saved choices")
        # LLFR-00094: the criteria table isn't available yet. The windows
        # of the other two (LLFR-00014, LLFR-00041) are still to be made.
        creation_button_list = [self.index_button,
                                self.envelope_filter_button,
                                self.criteria_table_button]
        for button in creation_button_list:
            button.setEnabled(False)
            button.setToolTip(NOT_AVAILABLE_TEXT_STR)

        panel_layout = QHBoxLayout(self)
        panel_layout.setContentsMargins(*[theme.WINDOW_MARGIN_I] * 4)
        panel_layout.setSpacing(theme.GROUP_SPACING_I)
        for button_list in ([self.new_button, self.save_button,
                             self.open_button], creation_button_list):
            group_layout = QHBoxLayout()
            group_layout.setSpacing(theme.BUTTON_SPACING_I)
            for button in button_list:
                group_layout.addWidget(button)
            panel_layout.addLayout(group_layout)
        panel_layout.addStretch()
