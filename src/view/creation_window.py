"""The base of the windows that create files from the variables of an index.

They are the envelope filter and the summary table definition windows.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QLineEdit, QListWidget, QStackedLayout,
    QStackedWidget, QTabBar, QVBoxLayout, QWidget)

from model.model_search import search_models
from view import theme
from view.file_dialogs import (
    CREATION_FLAGS, INDEX_FILTER_STR, FileDialogs)
from view.icon_button import (
    IconButton, add_joined_buttons, small_icon_button)
from view.side_panels import SidePanel
from view.variable_list import VariableList
from view.widgets import ElidedLabel, titled_label


class CreationWindow(QWidget, FileDialogs):
    """A window with the buttons of a file and the variables of an index.

    The window that extends it creates its parts and shows what its
    controller holds.

    Inputs:
        parent_widget: the main window.
        title_str: the title of the window.
        subject_str: what the window creates, such as "envelope filter".

    Attributes:
        controller: has the functions available_variables, choose_index
            and move_variables.
        new_button, save_button, open_button, file_label: the file.
        index_button, index_label: the index.
        available_list, variable_search_box: the free variables of the
            index and the box that filters them.
    """

    def __init__(self, parent_widget: QWidget, title_str: str,
                 subject_str: str) -> None:
        """Create the empty window (LLFR-00041, LLFR-00484).

        Inputs:
            parent_widget, title_str, subject_str: see the class.
        Outputs: none.
        """
        QWidget.__init__(self, parent_widget, CREATION_FLAGS)
        self.parent_widget = self
        self.subject_str = subject_str
        self.may_leave_b = False
        self.controller = None
        self.setObjectName("creation_window")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
        self.setWindowTitle(title_str)

    # The parts of the window

    def place_parts(self, action_tuple: tuple, panel_list: list) -> None:
        """Place the row of the file above the panels (LLFR-00145).

        Inputs:
            action_tuple: functions without inputs that start, save and
                open a file.
            panel_list: tuples (panel, its part of the width).
        Outputs: none.
        """
        body_layout = QHBoxLayout()
        body_layout.setSpacing(theme.PANEL_SPACING_I)
        for panel, part_i in panel_list:
            body_layout.addWidget(panel, part_i)
        window_layout = QVBoxLayout(self)
        window_layout.setContentsMargins(*[theme.WINDOW_MARGIN_I] * 4)
        window_layout.setSpacing(theme.PANEL_SPACING_I)
        window_layout.addLayout(self.create_file_row(action_tuple))
        window_layout.addLayout(body_layout, 1)
        # LLFR-00190: without this, Qt gives the focus to the first button.
        self.setFocus()

    def create_tabs(self, page_list: list) -> QWidget:
        """Place pages under tabs (LLFR-00599, LLFR-00822).

        Inputs:
            page_list: tuples (title of the tab, widget of the page).
        Outputs: the widget with the tabs above their contents.
        """
        self.tab_bar = QTabBar()
        self.tab_bar.setExpanding(False)
        self.tab_bar.setDrawBase(False)
        self.page_stack = QStackedWidget()
        for title_str, page in page_list:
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

    def create_file_row(self, action_tuple: tuple) -> QHBoxLayout:
        """Create the buttons of the file (LLFR-00043, LLFR-00490).

        Inputs:
            action_tuple: see place_parts.
        Outputs: the layout of the row.
        """
        # LLFR-00145: the icons and the order of the main window.
        self.new_button = IconButton(
            "new", "New", f"Start an empty {self.subject_str}")
        self.save_button = IconButton(
            "save", "Save", f"Save the {self.subject_str} to a file")
        self.open_button = IconButton(
            "open", "Open", f"Open a saved {self.subject_str}")
        button_list = [self.new_button, self.save_button, self.open_button]
        for button, action in zip(button_list, action_tuple):
            button.connect_action(
                lambda function=action: self.act(function))
        # LLFR-00491, LLFR-00511: the name, which leads to the folder.
        self.file_label = ElidedLabel()
        row_layout = QHBoxLayout()
        row_layout.setSpacing(0)
        add_joined_buttons(row_layout, button_list)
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

    def create_index_row(self) -> tuple:
        """Create the button and the name of the index (LLFR-00178).

        Inputs: none.
        Outputs: a tuple (button, label, layout with both).
        """
        index_button = small_icon_button(
            "index", "Index", "Choose the index that gives the variables",
            lambda: self.act(self.controller.choose_index))
        index_label = ElidedLabel()
        index_layout = QHBoxLayout()
        index_layout.addWidget(index_button)
        index_layout.addWidget(index_label, 1)
        return index_button, index_label, index_layout

    def create_variables_panel(self, button_list: list) -> QWidget:
        """Create the index and its variables (LLFR-00046, LLFR-00485).

        Inputs:
            button_list: the buttons that add the selected variables.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Variables of the index")
        # LLFR-00178: the icon of a list, without the pencil.
        self.index_button, self.index_label, index_layout = (
            self.create_index_row())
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
        panel.panel_layout.addLayout(index_layout)
        panel.panel_layout.addLayout(self.available_layout, 1)
        panel.panel_layout.addWidget(self.variable_search_box)
        for button in button_list:
            panel.panel_layout.addWidget(button)
        return panel

    # What the user does

    def act(self, action, *input_tuple) -> None:
        """Take what is being edited and then do what was clicked.

        Inputs:
            action: a function of the controller or of the window.
            input_tuple: its inputs.
        Outputs: none. A limit is checked first (LLFR-00069).
        """
        self.finish_editing()
        action(*input_tuple)

    def finish_editing(self) -> None:
        """Take the text being edited, when the window has one (LLFR-00078).

        Inputs: none.
        Outputs: none.
        """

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
        """Ask before unsaved changes are lost (LLFR-00013, LLFR-00493).

        Inputs: none.
        Outputs: True when the window can close.
        """
        self.finish_editing()
        return self.controller.may_leave()

    # What the window shows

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

    # The questions of the controller

    def ask_index(self) -> str:
        """Ask for the index of the variables (LLFR-00046, LLFR-00485).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the index", INDEX_FILTER_STR)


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
