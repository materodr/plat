"""The top panel: its four groups of buttons and the author."""

import html

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QResizeEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel

from model.full_run import FullRunState
from model.matlab_program import MatlabProgram
from model.version import read_version
from view import theme
from view.icon_button import IconButton, add_joined_buttons
from view.open_session_button import OpenSessionButton

NO_MATLAB_STR = "No MATLAB chosen. Choose the file of the program"


class TopPanel(QFrame):
    """The horizontal panel at the top of the main window.

    Attributes:
        new_button, save_button, open_button: the first group.
        index_button, envelope_filter_button, summary_table_button,
        custom_analysis_button: the second group.
        play_button, pause_button, cancel_button, matlab_button: the third
            group.
        information_button: the fourth group.
        credit_label: the author and the version, at the right end.
    """

    def __init__(self) -> None:
        """Create the four groups of buttons.

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.setObjectName("top_panel")
        # LLFR-00004: the session buttons, in this order.
        self.new_button = IconButton(
            "new", "New session", "Clear everything and start again")
        self.save_button = IconButton(
            "save", "Save session", "")
        self.open_button = OpenSessionButton()
        # LLFR-00005: the creation buttons, in this order.
        self.index_button = IconButton(
            "create_index", "Index", "Create an index of plant linear models")
        self.envelope_filter_button = IconButton(
            "create_filter", "Envelope filter",
            "Create or edit an envelope filter")
        self.summary_table_button = IconButton(
            "create_summary", "Summary table definition",
            "Choose the variables that the summary tables show")
        self.custom_analysis_button = IconButton(
            "create_custom", "Custom analysis and criteria",
            "Create analyses for a frequency range and define the criteria\n"
            "of the KPIs")
        # LLFR-00239: the full run and the choice of MATLAB, in this order.
        self.play_button = IconButton(
            "play", "Play",
            "Run the execution and then create the documentation")
        self.pause_button = IconButton(
            "pause", "Pause", "Pause the execution, to continue it later")
        self.cancel_button = IconButton(
            "cancel", "Cancel", "Cancel what is running")
        self.matlab_button = IconButton("matlab", "MATLAB", "")
        self.show_matlab(None, False)
        # LLFR-00718: the information, in a group of its own.
        self.information_button = IconButton(
            "information", "Information",
            "See the author, the terms of use and the command line")

        panel_layout = QHBoxLayout(self)
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel_layout.setSpacing(0)
        for button_list in (
                [self.new_button, self.save_button, self.open_button],
                [self.index_button, self.envelope_filter_button,
                 self.summary_table_button, self.custom_analysis_button],
                [self.play_button, self.pause_button, self.cancel_button,
                 self.matlab_button],
                [self.information_button]):
            add_joined_buttons(panel_layout, button_list)
            panel_layout.addSpacing(theme.GROUP_SPACING_I)
        panel_layout.addStretch()
        # Outside the layout, so that it never moves a button (LLFR-00717).
        self.credit_label = QLabel(credit_text(), self)
        self.credit_label.setObjectName("credit")
        self.credit_label.setAlignment(Qt.AlignmentFlag.AlignRight
                                       | Qt.AlignmentFlag.AlignVCenter)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Keep the author at the right end (HLFR-00225, LLFR-00717).

        Inputs:
            event: the event of Qt.
        Outputs: none. Without room for it, the author is hidden.
        """
        super().resizeEvent(event)
        width_i = self.credit_label.sizeHint().width()
        left_i = self.width() - width_i
        self.credit_label.setGeometry(left_i, 0, width_i, self.height())
        self.credit_label.setVisible(
            left_i >= self.information_button.geometry().right()
            + theme.GROUP_SPACING_I)

    def show_full_run(self, state: FullRunState) -> None:
        """Show what the buttons of the full run can do (LLFR-00697).

        Inputs:
            state: the FullRunState.
        Outputs: none.
        """
        # LLFR-00696: a click still says what is missing.
        self.play_button.set_available(state.can_start_b)
        self.play_button.setEnabled(not state.execution.is_running_b
                                    and not state.is_documenting_b)
        self.play_button.show_busy(state.is_running_b())
        self.pause_button.setEnabled(state.can_pause_b())
        self.cancel_button.setEnabled(state.can_cancel_b())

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


def credit_text() -> str:
    """Write the author and the version (HLFR-00225, LLFR-00716).

    Inputs: none.
    Outputs: a rich text of two lines, or of one when the version can't be
        read.
    """
    text_str = "Designed by <u>Mateus Rodrigues</u>"
    try:
        return f"{text_str}<br>v{html.escape(read_version())}"
    except (OSError, ValueError):
        return text_str
