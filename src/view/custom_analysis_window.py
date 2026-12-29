"""The custom analysis and criteria definition window (HLFR-00169)."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout, QStackedWidget, QTabBar, QTableWidgetItem, QVBoxLayout,
    QWidget)

from model.analysis import CUSTOMIZABLE_TUPLE
from model.custom_analysis import (
    CUSTOM_PREFIX_STR, TEXT_LENGTH_I, custom_text, frequency_text,
    with_new_prefix)
from view import theme
from view.analysis_lists import AnalysisList
from view.creation_window import CreationWindow, selected_texts
from view.criteria_tab import CriteriaTab, LimitBox
from view.file_dialogs import CUSTOM_FILTER_STR, MAT_FILTER_STR
from view.icon_button import add_button, small_icon_button
from view.row_table import DropTable, RowBox
from view.side_panels import SidePanel
from view.widgets import titled_label

# LLFR-00582, LLFR-00583: the signs say that the limits are included.
COLUMN_TUPLE = ("Analysis", "Suffix", "From \u2265 (rad/s)",
                "To \u2264 (rad/s)")
COLUMN_TIP_TUPLE = (
    "The original analysis",
    "The text after the name of the original analysis, such as \"up to "
    "5\" in \"Poles map up to 5\"",
    "The analysis has the frequencies greater than or equal to this one",
    "The analysis has the frequencies less than or equal to this one")
TEXT_COLUMN_I = 1
# LLFR-00599: the titles of the tabs.
TAB_TITLE_TUPLE = ("Custom analyses", "Criteria definition")
RANGE_TEXT_STR = (
    "A frequency equal to From or To is inside the range. From 0 or to Inf "
    "means no limit. The frequency of a pole or zero is its distance from "
    "the origin.")


class CustomAnalysisWindow(CreationWindow):
    """Create analyses for a frequency range and criteria (HLFR-00185).

    It has the functions that CustomAnalysisController asks of its view.

    Inputs:
        parent_widget: the main window.

    Attributes:
        tab_bar, page_stack: the two tabs and what they show.
        criteria_tab: the tab of the criteria.
        analysis_list: the analyses that can be customized.
        custom_table: a row for each custom analysis.
        add_button, remove_button: change the rows.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Create the window with an empty table (LLFR-00564).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget,
                         "Custom analysis and criteria definition",
                         "custom analysis and criteria file")
        self.resize(theme.CUSTOM_WINDOW_WIDTH_I,
                    theme.CUSTOM_WINDOW_HEIGHT_I)
        self.place_parts(
            (lambda: self.controller.new_file(),
             lambda: self.controller.save_file(),
             lambda: self.controller.open_file()),
            [(self.create_tabs(), 1)])

    # The parts of the window

    def create_tabs(self) -> QWidget:
        """Create the two tabs (HLFR-00185, LLFR-00599).

        Inputs: none.
        Outputs: the widget with the tabs above their contents.
        """
        analyses_page = QWidget()
        page_layout = QHBoxLayout(analyses_page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(theme.PANEL_SPACING_I)
        page_layout.addWidget(self.create_analyses_panel(), 1)
        page_layout.addWidget(self.create_table_panel(), 3)
        self.criteria_tab = CriteriaTab(self)
        self.tab_bar = QTabBar()
        self.tab_bar.setExpanding(False)
        self.tab_bar.setDrawBase(False)
        self.page_stack = QStackedWidget()
        for title_str, page in zip(TAB_TITLE_TUPLE,
                                   (analyses_page, self.criteria_tab)):
            self.tab_bar.addTab(title_str)
            self.page_stack.addWidget(page)
        self.tab_bar.currentChanged.connect(
            lambda place_i: self.act(self.page_stack.setCurrentIndex,
                                     place_i))
        tabs_widget = QWidget()
        tabs_layout = QVBoxLayout(tabs_widget)
        tabs_layout.setContentsMargins(0, 0, 0, 0)
        tabs_layout.setSpacing(theme.PANEL_SPACING_I)
        tabs_layout.addWidget(self.tab_bar)
        tabs_layout.addWidget(self.page_stack, 1)
        return tabs_widget

    def create_analyses_panel(self) -> QWidget:
        """Create the list of the original analyses (LLFR-00534).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Analyses")
        self.analysis_list = AnalysisList()
        self.analysis_list.setAccessibleName("Analyses")
        self.analysis_list.addItems(CUSTOMIZABLE_TUPLE)
        self.analysis_list.setToolTip(
            "Drag an analysis to the table, double-click it or press Enter.")
        # LLFR-00585: it adds as the button does.
        self.analysis_list.analyses_chosen.connect(
            lambda: self.act(self.add_selected))
        self.analysis_list.itemSelectionChanged.connect(self.show_buttons)
        self.add_button = add_button(
            "Add to the table", lambda: self.act(self.add_selected))
        panel.panel_layout.addWidget(self.analysis_list, 1)
        panel.panel_layout.addWidget(self.add_button)
        return panel

    def create_table_panel(self) -> QWidget:
        """Create the table of the custom analyses (LLFR-00534).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Custom analyses")
        self.custom_table = DropTable(
            self.analysis_list, "Custom analyses", COLUMN_TUPLE,
            COLUMN_TIP_TUPLE)
        self.custom_table.set_column_widths({
            column_i: theme.CUSTOM_COLUMN_WIDTH_I
            for column_i in range(len(COLUMN_TUPLE))
            if column_i != TEXT_COLUMN_I})
        # HLFR-00170: a drop adds as the button does.
        self.custom_table.analyses_dropped.connect(
            lambda: self.act(self.add_selected))
        self.custom_table.itemSelectionChanged.connect(self.show_buttons)
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected custom analyses",
            lambda: self.act(self.remove_selected))
        # LLFR-00535: what the limits mean.
        self.range_label = titled_label(RANGE_TEXT_STR, "hint")
        self.range_label.setWordWrap(True)
        panel.panel_layout.addWidget(self.custom_table, 1)
        panel.panel_layout.addWidget(self.range_label)
        panel.panel_layout.addWidget(self.remove_button, 0,
                                     Qt.AlignmentFlag.AlignLeft)
        return panel

    # What the user does

    def finish_editing(self) -> None:
        """Take the text of the box being edited (LLFR-00536, LLFR-00609).

        Inputs: none.
        Outputs: none.
        """
        box = self.focusWidget()
        if isinstance(box, LimitBox):
            self.criteria_tab.leave_box(box)
        elif isinstance(box, RowBox):
            self.leave_box(box)

    def leave_box(self, box: RowBox) -> None:
        """Give the text of a box to the controller (LLFR-00536).

        Inputs:
            box: the box that the user leaves.
        Outputs: none. The box then shows what the controller holds.
        """
        text_str = box.text()
        if text_str == box.shown_text_str:
            return
        # A message takes the focus, and Qt would call this again.
        box.show_text(box.shown_text_str)
        if box.column_i == TEXT_COLUMN_I:
            self.controller.set_text(box.row_i, text_str)
        else:
            self.controller.set_frequency(
                box.row_i, box.column_i - TEXT_COLUMN_I - 1, text_str)

    def add_selected(self) -> None:
        """Add the selected analyses to the table (LLFR-00534).

        Inputs: none.
        Outputs: none. The user can write the name of the first new one.
        """
        old_count_i = self.custom_table.rowCount()
        self.controller.add_analyses(selected_texts(self.analysis_list))
        if self.custom_table.rowCount() > old_count_i:
            self.custom_table.cellWidget(old_count_i,
                                         TEXT_COLUMN_I).setFocus()

    def remove_selected(self) -> None:
        """Remove the selected rows (LLFR-00563).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_analyses(self.custom_table.selected_rows())

    # What the window shows

    def show_custom_analyses(self, controller) -> None:
        """Show what the controller holds (LLFR-00534).

        Inputs:
            controller: the CustomAnalysisController.
        Outputs: none.
        """
        self.file_label.show_path(controller.custom_path_str,
                                  "New custom analyses and criteria")
        table = self.custom_table
        original_list = [definition.original_name_str
                         for definition in controller.definition_list]
        # The boxes stay while the rows are the same, so the user can go
        # from one to the next with the Tab key.
        if original_list != [table.item(row_i, 0).text()
                             for row_i in range(table.rowCount())]:
            self.create_rows(original_list)
        for row_i, definition in enumerate(controller.definition_list):
            for column_i, text_str in enumerate((
                    custom_text(definition),
                    frequency_text(definition.minimum_rads),
                    frequency_text(definition.maximum_rads)),
                    TEXT_COLUMN_I):
                table.cellWidget(row_i, column_i).show_text(text_str)
        self.criteria_tab.show_criteria(controller)
        self.show_buttons()

    def create_rows(self, original_list: list) -> None:
        """Create one row for each custom analysis (LLFR-00534).

        Inputs:
            original_list: the names of the original analyses.
        Outputs: none.
        """
        table = self.custom_table
        table.setRowCount(0)
        table.setRowCount(len(original_list))
        box_list = []
        for row_i, original_str in enumerate(original_list):
            name_item = QTableWidgetItem(original_str)
            name_font = table.font()
            name_font.setBold(True)
            name_item.setFont(name_font)
            table.setItem(row_i, 0, name_item)
            for column_i in range(TEXT_COLUMN_I, len(COLUMN_TUPLE)):
                box = RowBox(row_i, column_i)
                box.setAccessibleName(
                    f"{COLUMN_TUPLE[column_i]}, row {row_i + 1}")
                if column_i == TEXT_COLUMN_I:
                    box.setPlaceholderText("such as: up to 5")
                    box.setMaxLength(TEXT_LENGTH_I)
                box.editingFinished.connect(
                    lambda box=box: self.leave_box(box))
                box.entered.connect(
                    lambda row_i=row_i: table.selectRow(row_i))
                table.setCellWidget(row_i, column_i, box)
                box_list.append(box)
        table.resizeRowsToContents()
        for box, next_box in zip(box_list, box_list[1:]):
            self.setTabOrder(box, next_box)

    def show_buttons(self) -> None:
        """Enable the buttons that have something to do (LLFR-00563).

        Inputs: none.
        Outputs: none.
        """
        self.add_button.setEnabled(bool(selected_texts(self.analysis_list)))
        self.remove_button.setEnabled(
            bool(self.custom_table.selected_rows()))

    # The questions of the controller

    def ask_custom_to_edit(self) -> str:
        """Ask for the custom analysis file to open (LLFR-00565).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open custom analyses and criteria",
                                  CUSTOM_FILTER_STR)

    def ask_custom_to_save(self, path_str: str) -> str:
        """Ask where the custom analyses are saved (LLFR-00560).

        Inputs:
            path_str: the path of the opened file, or "".
        Outputs: the path, or "" when the user cancels.
        """
        # LLFR-00600: a file with the earlier prefix gets the new one.
        return self.ask_save_path(
            "Save custom analyses and criteria", MAT_FILTER_STR,
            with_new_prefix(path_str) or CUSTOM_PREFIX_STR + "new.mat")

    def ask_unsaved_custom(self) -> str:
        """Ask what to do with unsaved custom analyses (LLFR-00542).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved(self.subject_str)
