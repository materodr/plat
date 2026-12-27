"""The top panel: the session, the creation and the MATLAB buttons."""

import html

from PyQt6.QtWidgets import QFrame, QHBoxLayout

from model.matlab_program import MatlabProgram
from view import theme
from view.icon_button import IconButton, add_joined_buttons

NOT_AVAILABLE_TEXT_STR = "This function isn't available yet."
NO_MATLAB_STR = "No MATLAB chosen. Choose the file of the program"


class TopPanel(QFrame):
    """The horizontal panel at the top of the main window.

    Attributes:
        new_button, save_button, open_button: the first group.
        index_button, envelope_filter_button, criteria_table_button,
        summary_table_button: the second group.
        matlab_button: the third group.
    """

    def __init__(self) -> None:
        """Create the three groups of buttons.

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
        self.summary_table_button = IconButton(
            "create_summary", "Summary table definition",
            "Choose the variables that the summary tables show")
        # LLFR-00239: the choice of MATLAB, in a group of its own.
        self.matlab_button = IconButton("matlab", "MATLAB", "")
        self.show_matlab(None, False)

        panel_layout = QHBoxLayout(self)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.setSpacing(0)
        for button_list in (
                [self.new_button, self.save_button, self.open_button],
                [self.index_button, self.envelope_filter_button,
                 self.criteria_table_button, self.summary_table_button],
                [self.matlab_button]):
            add_joined_buttons(panel_layout, button_list)
            panel_layout.addSpacing(theme.GROUP_SPACING_I)
        panel_layout.addStretch()

    def show_matlab(self, program: MatlabProgram,
                    is_linked_b: bool) -> None:
        """Show the chosen MATLAB in the tip of its button (LLFR-00243).

        Inputs:
            program: the MATLAB, or None when none is chosen.
            is_linked_b: True for a green button (LLFR-00303).
        Outputs: none.
        """
        self.matlab_button.set_look("linked", is_linked_b)
        if program is None:
            self.matlab_button.show_detail(NO_MATLAB_STR)
            return
        self.matlab_button.show_detail(
            f"{program.release_str}<br>"
            f"{html.escape(program.chosen_path_str)}")
