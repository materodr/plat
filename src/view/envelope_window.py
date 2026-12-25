"""The envelope filter creation window."""

import os

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCloseEvent, QFocusEvent
from PyQt6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox,
    QHBoxLayout, QHeaderView, QLineEdit, QListWidget,
    QListWidgetItem, QStackedLayout, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget)

from model.envelope_filter import PASS_LIMITS_TUPLE
from model.envelope_filter_file import ENVELOPE_PREFIX_STR
from model.model_search import search_models
from model.numbers import number_text
from view import theme
from view.file_dialogs import (
    ENVELOPE_FILTER_STR, INDEX_FILTER_STR, MAT_FILTER_STR, FileDialogs)
from view.icon_button import (
    IconButton, add_button, add_joined_buttons, small_icon_button)
from view.side_panels import SidePanel
from view.variable_list import VariableList
from view.widgets import ElidedLabel, action_button, titled_label

ROUNDING_TEXT_STR = ("Values are rounded to three decimals. A limit can be a "
                     "number, Inf or -Inf.")
LIMIT_COLUMN_TUPLE = ("Variable", "Greater than\nor equal to",
                      "Less than\nor equal to", "Filter")
FILTER_COLUMN_I = 3


class LimitBox(QLineEdit):
    """The text box of one limit.

    Inputs:
        name_str: the flight envelope variable of the row.
        side_i: 0 for "greater than or equal to", 1 for "less than or
            equal to".

    Attributes:
        shown_text_str: the text of the limit that the filter holds.

    Signals:
        entered: the box received the focus.
    """

    entered = pyqtSignal()

    def __init__(self, name_str: str, side_i: int) -> None:
        """Create an empty box (LLFR-00067).

        Inputs:
            name_str, side_i: see the class.
        Outputs: none.
        """
        super().__init__()
        # LLFR-00146: the style sheet leaves space around the box.
        self.setObjectName("limit_box")
        self.name_str = name_str
        self.side_i = side_i
        self.shown_text_str = ""

    def focusInEvent(self, event: QFocusEvent) -> None:
        """Tell that the user is in the box (LLFR-00155).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().focusInEvent(event)
        self.entered.emit()

    def show_limit(self, value_f) -> None:
        """Show the limit that the filter holds (LLFR-00067, LLFR-00078).

        Inputs:
            value_f: the limit, or None when it is empty.
        Outputs: none.
        """
        self.shown_text_str = number_text(value_f)
        if self.text() != self.shown_text_str:
            self.setText(self.shown_text_str)


class CopyDialog(QDialog):
    """Let the user choose the configuration whose limits are copied.

    Inputs:
        target_str: the configuration that receives the limits.
        text_list: the other configurations.
        parent_widget: the envelope filter creation window.
    """

    def __init__(self, target_str: str, text_list: list,
                 parent_widget: QWidget) -> None:
        """Create the window with the first one selected (LLFR-00077).

        Inputs:
            target_str, text_list, parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.setWindowTitle("Copy limits from")
        self.resize(theme.MESSAGE_WIDTH_I, theme.MESSAGE_HEIGHT_I)
        self.source_list = QListWidget()
        self.source_list.addItems(text_list)
        self.source_list.setCurrentRow(0)
        self.source_list.itemDoubleClicked.connect(lambda _: self.accept())
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel)
        button_box.addButton("Copy", QDialogButtonBox.ButtonRole.AcceptRole)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        window_layout = QVBoxLayout(self)
        window_layout.addWidget(titled_label(
            f"Copy to {target_str} the limits of:", "hint"))
        window_layout.addWidget(self.source_list)
        window_layout.addWidget(button_box)


class EnvelopeWindow(QWidget, FileDialogs):
    """The window in which the user creates and edits envelope filters.

    It has the functions that EnvelopeController asks of its view.

    Inputs:
        parent_widget: the main window.

    Attributes:
        available_list, configuration_list, envelope_list: the variables
            of the index that are free and the two lists of the filter.
        variable_search_box: filters available_list.
        breakpoint_list, breakpoint_box: the breakpoints of the variable
            selected in configuration_list, and a new one.
        configuration_menu: the drop-down menu of the configurations.
        limits_table: the limits of the configuration of the menu.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Create the window with an empty filter (LLFR-00041).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        QWidget.__init__(self, parent_widget, Qt.WindowType.Window)
        self.parent_widget = self
        self.may_leave_b = False
        self.controller = None
        self.shown_configuration_list = []
        self.setObjectName("creation_window")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        # LLFR-00041: the title of the window.
        self.setWindowTitle("Envelope filter creation")
        self.resize(theme.ENVELOPE_WINDOW_WIDTH_I,
                    theme.ENVELOPE_WINDOW_HEIGHT_I)
        body_layout = QHBoxLayout()
        body_layout.setSpacing(theme.PANEL_SPACING_I)
        body_layout.addWidget(self.create_variables_panel(), 1)
        body_layout.addWidget(self.create_configuration_panel(), 1)
        body_layout.addWidget(self.create_limits_panel(), 2)
        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(*[theme.WINDOW_MARGIN_I] * 4)
        window_layout.setSpacing(theme.PANEL_SPACING_I)
        window_layout.addLayout(self.create_file_row())
        window_layout.addLayout(body_layout, 1)
        # LLFR-00190: without this, Qt gives the focus to the first button.
        self.setFocus()

    # The parts of the window

    def create_file_row(self) -> QHBoxLayout:
        """Create the buttons of the filter file (LLFR-00043).

        Inputs: none.
        Outputs: the layout of the row.
        """
        # LLFR-00145: the icons and the order of the main window.
        self.new_button = IconButton(
            "new", "New", "Start an empty envelope filter")
        self.save_button = IconButton(
            "save", "Save", "Save the envelope filter to a file")
        self.open_button = IconButton(
            "open", "Open", "Open a saved envelope filter")
        self.new_button.connect_action(
            lambda: self.act(self.controller.new_filter))
        self.save_button.connect_action(
            lambda: self.act(self.controller.save_filter))
        self.open_button.connect_action(
            lambda: self.act(self.controller.open_filter))
        self.file_label = ElidedLabel()
        row_layout = QHBoxLayout()
        row_layout.setSpacing(0)
        add_joined_buttons(row_layout, [self.new_button, self.save_button,
                                        self.open_button])
        row_layout.addSpacing(theme.GROUP_SPACING_I)
        row_layout.addWidget(self.file_label, 1)
        return row_layout

    def create_variable_list(self, target_str: str) -> VariableList:
        """Create a list that receives dropped variables (LLFR-00153).

        Inputs:
            target_str: the name of the list for the controller.
        Outputs: the empty list.
        """
        variable_list = VariableList()
        variable_list.variables_dropped.connect(
            lambda name_list: self.act(self.controller.move_variables,
                                       name_list, target_str))
        return variable_list

    def create_variables_panel(self) -> QWidget:
        """Create the index and its variables (LLFR-00046).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Variables of the index")
        # LLFR-00178: the icon of a list, without the pencil.
        self.index_button = small_icon_button(
            "index", "Index", "Choose the index that gives the variables",
            lambda: self.act(self.controller.choose_index))
        self.index_label = ElidedLabel()
        index_layout = QHBoxLayout()
        index_layout.addWidget(self.index_button)
        index_layout.addWidget(self.index_label, 1)
        self.available_list = self.create_variable_list("available")
        # LLFR-00142: the same search as that of the model lists.
        self.no_variable_label = titled_label("No matching variables", "hint")
        self.no_variable_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.available_layout = QStackedLayout()
        self.available_layout.addWidget(self.available_list)
        self.available_layout.addWidget(self.no_variable_label)
        self.variable_search_box = QLineEdit()
        self.variable_search_box.setPlaceholderText("Search the variables")
        self.variable_search_box.setClearButtonEnabled(True)
        self.variable_search_box.textChanged.connect(
            lambda _: self.show_available_variables())
        self.add_configuration_button = add_button(
            "Add to configuration", lambda: self.act(
                self.controller.add_configuration_variables,
                selected_texts(self.available_list)))
        self.add_envelope_button = add_button(
            "Add to flight envelope", lambda: self.act(self.add_envelope))
        panel.panel_layout.addLayout(index_layout)
        panel.panel_layout.addLayout(self.available_layout, 1)
        panel.panel_layout.addWidget(self.variable_search_box)
        panel.panel_layout.addWidget(self.add_configuration_button)
        panel.panel_layout.addWidget(self.add_envelope_button)
        return panel

    def create_configuration_panel(self) -> QWidget:
        """Create the two lists and the breakpoints (LLFR-00051).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Configuration variables")
        self.configuration_list = self.create_variable_list("configuration")
        self.configuration_list.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.configuration_list.currentRowChanged.connect(
            lambda row_i: self.show_breakpoints())
        self.remove_configuration_button = small_icon_button(
            "remove", "Remove", "Remove the selected variable",
            lambda: self.act(
                self.controller.remove_configuration_variables,
                selected_texts(self.configuration_list)))
        self.breakpoint_label = titled_label("Breakpoints", "section_title")
        self.breakpoint_list = QListWidget()
        self.breakpoint_list.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        self.breakpoint_list.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)
        self.breakpoint_box = QLineEdit()
        self.breakpoint_box.setPlaceholderText("New breakpoint")
        self.breakpoint_box.returnPressed.connect(
            lambda: self.act(self.add_breakpoint))
        self.add_breakpoint_button = small_icon_button(
            "add", "Add", "Add the typed breakpoint",
            lambda: self.act(self.add_breakpoint))
        self.remove_breakpoint_button = small_icon_button(
            "remove", "Remove", "Remove the selected breakpoints",
            lambda: self.act(self.remove_breakpoints))
        self.autofill_button = small_icon_button(
            "autofill", "Autofill",
            "Use the different values that the variable has in the index",
            lambda: self.act(
                self.controller.autofill_breakpoints,
                self.selected_variable()))
        add_layout = QHBoxLayout()
        add_layout.addWidget(self.breakpoint_box, 1)
        for button in (self.add_breakpoint_button,
                       self.remove_breakpoint_button, self.autofill_button):
            add_layout.addWidget(button)
        self.envelope_list = self.create_variable_list("envelope")
        self.remove_envelope_button = small_icon_button(
            "remove", "Remove", "Remove the selected variables",
            lambda: self.act(self.remove_envelope))
        layout = panel.panel_layout
        left = Qt.AlignmentFlag.AlignLeft
        layout.addWidget(self.configuration_list, 2)
        layout.addWidget(self.remove_configuration_button, 0, left)
        layout.addWidget(self.breakpoint_label)
        layout.addWidget(self.breakpoint_list, 3)
        layout.addLayout(add_layout)
        layout.addWidget(titled_label("Flight envelope variables",
                                      "section_title"))
        layout.addWidget(self.envelope_list, 2)
        layout.addWidget(self.remove_envelope_button, 0, left)
        return panel

    def create_limits_panel(self) -> QWidget:
        """Create the menu and the limits table (LLFR-00067).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Limits of the configuration")
        self.configuration_menu = QComboBox()
        self.configuration_menu.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.configuration_menu.setMaxVisibleItems(20)
        self.configuration_menu.activated.connect(
            lambda row_i: self.act(self.controller.show_configuration,
                                   self.shown_configuration_list[row_i]))
        self.limits_table = QTableWidget(0, len(LIMIT_COLUMN_TUPLE))
        self.limits_table.setHorizontalHeaderLabels(LIMIT_COLUMN_TUPLE)
        self.limits_table.setObjectName("limits_table")
        # LLFR-00173: each title starts where its column starts.
        for column_i in range(len(LIMIT_COLUMN_TUPLE)):
            self.limits_table.horizontalHeaderItem(
                column_i).setTextAlignment(Qt.AlignmentFlag.AlignLeft
                                           | Qt.AlignmentFlag.AlignVCenter)
        # LLFR-00155: the Tab key goes through the boxes, not the cells.
        self.limits_table.setTabKeyNavigation(False)
        self.limits_table.verticalHeader().hide()
        self.limits_table.setShowGrid(False)
        self.limits_table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection)
        self.limits_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.limits_table.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
        header = self.limits_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(
            FILTER_COLUMN_I, QHeaderView.ResizeMode.Fixed)
        # LLFR-00175: the tick boxes with the space before them.
        header.resizeSection(FILTER_COLUMN_I, theme.FILTER_COLUMN_WIDTH_I)
        self.pass_button = action_button(
            "Pass all", lambda: self.act(self.controller.pass_all))
        self.block_button = action_button(
            "Block all", lambda: self.act(self.controller.block_all))
        self.copy_button = action_button(
            "Copy limits from…", lambda: self.act(self.controller.copy_limits))
        button_layout = QHBoxLayout()
        for button in (self.pass_button, self.block_button,
                       self.copy_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        panel.panel_layout.addWidget(self.configuration_menu)
        panel.panel_layout.addWidget(self.limits_table, 1)
        # LLFR-00079: the text about the rounding, next to the table.
        self.rounding_label = titled_label(ROUNDING_TEXT_STR, "hint")
        panel.panel_layout.addWidget(self.rounding_label)
        panel.panel_layout.addLayout(button_layout)
        return panel

    # What the user does

    def act(self, action, *input_tuple) -> None:
        """Take the limit being edited and then do what was clicked.

        Inputs:
            action: a function of the controller or of the window.
            input_tuple: its inputs.
        Outputs: none. The limit is checked first (LLFR-00069).
        """
        self.finish_editing()
        action(*input_tuple)

    def finish_editing(self) -> None:
        """Take the text of the limit box being edited (LLFR-00078).

        Inputs: none.
        Outputs: none.
        """
        box = self.focusWidget()
        if isinstance(box, LimitBox):
            self.leave_limit(box)

    def leave_limit(self, box: LimitBox) -> None:
        """Give the text of a box to the controller (LLFR-00069).

        Inputs:
            box: the box that the user leaves.
        Outputs: none. The box then shows what the filter holds.
        """
        if box.text() != box.shown_text_str:
            self.controller.set_limit(box.name_str, box.side_i, box.text())

    def add_envelope(self) -> None:
        """Add the selected variables to the envelope (LLFR-00064).

        Inputs: none.
        Outputs: none.
        """
        self.controller.set_envelope_variables(
            [*self.controller.envelope_filter.envelope_list,
             *selected_texts(self.available_list)])

    def remove_envelope(self) -> None:
        """Remove the selected envelope variables (LLFR-00065).

        Inputs: none.
        Outputs: none.
        """
        removed_list = selected_texts(self.envelope_list)
        self.controller.set_envelope_variables(
            [name_str for name_str
             in self.controller.envelope_filter.envelope_list
             if name_str not in removed_list])

    def selected_variable(self) -> str:
        """Return the variable whose breakpoints are shown (LLFR-00051).

        Inputs: none.
        Outputs: its name, or "" when there is none.
        """
        item = self.configuration_list.currentItem()
        return item.text() if item else ""

    def add_breakpoint(self) -> None:
        """Add the breakpoint that the user typed (LLFR-00051).

        Inputs: none.
        Outputs: none. The box is emptied for the next one.
        """
        text_str = self.breakpoint_box.text()
        if (self.selected_variable() and text_str.strip()
                and self.controller.add_breakpoint(self.selected_variable(),
                                                   text_str)):
            self.breakpoint_box.clear()
        self.breakpoint_box.setFocus()

    def remove_breakpoints(self) -> None:
        """Remove the selected breakpoints (LLFR-00056).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_breakpoints(
            self.selected_variable(),
            [item.data(Qt.ItemDataRole.UserRole)
             for item in self.breakpoint_list.selectedItems()])

    def closeEvent(self, event: QCloseEvent) -> None:
        """Close the window unless the user cancels (LLFR-00013).

        Inputs:
            event: the event of Qt, ignored to keep the window open.
        Outputs: none.
        """
        if self.may_leave_b or self.may_close():
            event.accept()
        else:
            event.ignore()

    def close_without_question(self) -> None:
        """Close the window after the user answered (LLFR-00013).

        Inputs: none.
        Outputs: none.
        """
        self.may_leave_b = True
        self.close()

    def may_close(self) -> bool:
        """Ask before unsaved changes are lost (LLFR-00013).

        Inputs: none.
        Outputs: True when the window can close.
        """
        self.finish_editing()
        return self.controller.may_leave_filter()

    # What the window shows

    def show_filter(self, controller) -> None:
        """Show the filter that the controller holds (LLFR-00067).

        Inputs:
            controller: the EnvelopeController.
        Outputs: none.
        """
        envelope_filter = controller.envelope_filter
        self.file_label.show_path(controller.filter_path_str, "New filter")
        self.index_label.show_path(controller.index_path_str,
                                   "No index chosen")
        self.show_available_variables()
        show_texts(self.envelope_list, envelope_filter.envelope_list)
        show_texts(self.configuration_list,
                   list(envelope_filter.breakpoint_dict))
        if (self.configuration_list.currentRow() < 0
                and self.configuration_list.count()):
            self.configuration_list.setCurrentRow(0)
        self.show_breakpoints()
        self.show_menu(controller)
        self.show_limits(controller)

    def show_available_variables(self) -> None:
        """Show the free variables that match the search (LLFR-00142).

        Inputs: none.
        Outputs: none.
        """
        # A variable is searched as a model without a path.
        variable_tuple_list = [
            (name_str, "") for name_str
            in self.controller.available_variables()]
        typed_str = self.variable_search_box.text()
        found_list = [name_str for name_str, _ in search_models(
            variable_tuple_list, typed_str)]
        show_texts(self.available_list, found_list)
        self.available_layout.setCurrentIndex(
            int(not found_list and bool(typed_str.strip())))

    def show_breakpoints(self) -> None:
        """Show the breakpoints of the selected variable (LLFR-00051).

        Inputs: none.
        Outputs: none.
        """
        name_str = self.selected_variable()
        value_list = self.controller.envelope_filter.breakpoint_dict.get(
            name_str, [])
        self.breakpoint_label.setText(
            f"Breakpoints of {name_str}" if name_str else "Breakpoints")
        show_texts(self.breakpoint_list,
                   [number_text(value_f) for value_f in value_list])
        for row_i, value_f in enumerate(value_list):
            self.breakpoint_list.item(row_i).setData(
                Qt.ItemDataRole.UserRole, value_f)
        for widget in (self.breakpoint_box, self.add_breakpoint_button,
                       self.remove_breakpoint_button):
            widget.setEnabled(bool(name_str))
        # LLFR-00062: the autofill needs the index.
        self.autofill_button.setEnabled(
            bool(name_str) and self.controller.index is not None)

    def show_menu(self, controller) -> None:
        """Show the configurations in the menu (LLFR-00066).

        Inputs:
            controller: the EnvelopeController.
        Outputs: none.
        """
        envelope_filter = controller.envelope_filter
        self.shown_configuration_list = list(envelope_filter.limit_dict)
        text_list = [envelope_filter.text_of(configuration_tuple)
                     for configuration_tuple
                     in self.shown_configuration_list]
        if text_list != [self.configuration_menu.itemText(row_i) for row_i
                         in range(self.configuration_menu.count())]:
            self.configuration_menu.clear()
            self.configuration_menu.addItems(text_list)
        has_configuration_b = controller.configuration_tuple is not None
        if has_configuration_b:
            self.configuration_menu.setCurrentIndex(
                self.shown_configuration_list.index(
                    controller.configuration_tuple))
        can_fill_b = has_configuration_b and bool(
            envelope_filter.envelope_list)
        self.pass_button.setEnabled(can_fill_b)
        self.block_button.setEnabled(can_fill_b)
        self.copy_button.setEnabled(can_fill_b and len(text_list) > 1)
        self.configuration_menu.setEnabled(has_configuration_b)

    def show_limits(self, controller) -> None:
        """Show the limits of the configuration of the menu (LLFR-00067).

        Inputs:
            controller: the EnvelopeController.
        Outputs: none.
        """
        row_dict = controller.envelope_filter.limit_dict.get(
            controller.configuration_tuple, {})
        shown_list = [self.limits_table.item(row_i, 0).text()
                      for row_i in range(self.limits_table.rowCount())]
        # The boxes stay while the variables are the same, so the user
        # can go from one to the next with the Tab key.
        if shown_list != list(row_dict):
            self.create_rows(list(row_dict))
        for row_i, limits_tuple in enumerate(row_dict.values()):
            for side_i, value_f in enumerate(limits_tuple):
                self.limits_table.cellWidget(row_i, side_i + 1).show_limit(
                    value_f)
            # LLFR-00075: a row that passes everything has no filter.
            self.limits_table.cellWidget(row_i, FILTER_COLUMN_I).setChecked(
                limits_tuple != PASS_LIMITS_TUPLE)
        self.show_ranges(controller)

    def show_ranges(self, controller) -> None:
        """Give each row a tip with its values in the index (LLFR-00152).

        Inputs:
            controller: the EnvelopeController.
        Outputs: none. Without an index there is no tip (LLFR-00174).
        """
        for row_i in range(self.limits_table.rowCount()):
            name_item = self.limits_table.item(row_i, 0)
            range_tuple = controller.index_range(name_item.text())
            tip_str = ""
            if range_tuple:
                tip_str = (f"{name_item.text()} in the index\n"
                           f"Minimum: {number_text(range_tuple[0])}\n"
                           f"Maximum: {number_text(range_tuple[1])}")
            name_item.setToolTip(tip_str)
            for column_i in range(1, self.limits_table.columnCount()):
                self.limits_table.cellWidget(row_i, column_i).setToolTip(
                    tip_str)

    def create_rows(self, name_list: list) -> None:
        """Create one row for each envelope variable (LLFR-00067).

        Inputs:
            name_list: the names of the variables.
        Outputs: none.
        """
        self.limits_table.setRowCount(0)
        self.limits_table.setRowCount(len(name_list))
        box_list = []
        for row_i, name_str in enumerate(name_list):
            name_item = QTableWidgetItem(name_str)
            name_font = self.limits_table.font()
            name_font.setBold(True)
            name_item.setFont(name_font)
            self.limits_table.setItem(row_i, 0, name_item)
            for side_i in range(2):
                box = LimitBox(name_str, side_i)
                box.editingFinished.connect(
                    lambda box=box: self.leave_limit(box))
                box.entered.connect(
                    lambda name_item=name_item:
                    self.limits_table.scrollToItem(name_item))
                box_list.append(box)
                self.limits_table.setCellWidget(row_i, side_i + 1, box)
            # LLFR-00075, LLFR-00076: turns the filter of the row off/on.
            tick_box = QCheckBox("On")
            tick_box.setObjectName("row_filter")
            tick_box.setFocusPolicy(Qt.FocusPolicy.ClickFocus)
            tick_box.clicked.connect(
                lambda is_on_b, name_str=name_str: self.act(
                    self.controller.set_row_filter, name_str, is_on_b))
            self.limits_table.setCellWidget(row_i, FILTER_COLUMN_I, tick_box)
        self.limits_table.resizeRowsToContents()
        # LLFR-00155: from left to right, and then to the next row.
        for box, next_widget in zip(box_list,
                                    [*box_list[1:], self.pass_button]):
            self.setTabOrder(box, next_widget)

    # The questions of the controller

    def ask_filter_index(self) -> str:
        """Ask for the index of the variables (LLFR-00046).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the index", INDEX_FILTER_STR)

    def ask_filter_to_edit(self) -> str:
        """Ask for the filter file to open (LLFR-00043).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open envelope filter",
                                  ENVELOPE_FILTER_STR)

    def ask_filter_to_save(self, path_str: str) -> str:
        """Ask for the file in which the filter is saved (LLFR-00080).

        Inputs:
            path_str: the path of the opened file, or "".
        Outputs: the path, or "" when the user cancels.
        """
        return self.ask_save_path("Save envelope filter", MAT_FILTER_STR,
                                  path_str or ENVELOPE_PREFIX_STR
                                  + "new.mat")

    def ask_unsaved_filter(self) -> str:
        """Ask what to do with the unsaved filter (LLFR-00013).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("envelope filter")

    def ask_copy_source(self, target_str: str, text_list: list):
        """Ask which configuration gives its limits (LLFR-00077).

        Inputs:
            target_str: the configuration that receives them.
            text_list: the other configurations.
        Outputs: the position of the chosen one, or None on cancel.
        """
        dialog = CopyDialog(target_str, text_list, self)
        position_i = dialog.source_list.currentRow
        return position_i() if dialog.exec() and position_i() >= 0 else None


def selected_texts(list_widget: QListWidget) -> list:
    """Return the selected rows of a list (LLFR-00049).

    Inputs:
        list_widget: the list.
    Outputs: their texts, from top to bottom.
    """
    return [list_widget.item(row_i).text()
            for row_i in range(list_widget.count())
            if list_widget.item(row_i).isSelected()]


def show_texts(list_widget: QListWidget, text_list: list) -> None:
    """Show texts in a list, which keeps its selection if they are the same.

    Inputs:
        list_widget: the list.
        text_list: the texts (LLFR-00046, LLFR-00051).
    Outputs: none.
    """
    if text_list == [list_widget.item(row_i).text()
                     for row_i in range(list_widget.count())]:
        return
    current_item = list_widget.currentItem()
    current_str = current_item.text() if current_item else ""
    list_widget.blockSignals(True)
    list_widget.clear()
    list_widget.addItems(text_list)
    if (current_str in text_list and list_widget.selectionMode()
            == QAbstractItemView.SelectionMode.SingleSelection):
        list_widget.setCurrentRow(text_list.index(current_str))
    list_widget.blockSignals(False)
