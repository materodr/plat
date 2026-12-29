"""The summary table definition window."""

from PyQt6.QtWidgets import QHBoxLayout, QWidget

from model.table_definition import DEFINITION_PREFIX_STR
from view import theme
from view.creation_window import (
    CreationWindow, selected_texts, show_texts)
from view.file_dialogs import DEFINITION_FILTER_STR, MAT_FILTER_STR
from view.icon_button import add_button, small_icon_button
from view.side_panels import SidePanel


class DefinitionWindow(CreationWindow):
    """Choose the flight condition variables of the summary tables.

    It has the functions that TableDefinitionController asks of its view.

    Inputs:
        parent_widget: the main window.

    Attributes:
        definition_list: the variables of the definition (HLFR-00159).
        add_button, remove_button, up_button, down_button: change it.
    """

    def __init__(self, parent_widget: QWidget) -> None:
        """Create the window with an empty definition (LLFR-00484).

        Inputs:
            parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget, "Summary table definition",
                         "summary table definition")
        self.resize(theme.DEFINITION_WINDOW_WIDTH_I,
                    theme.DEFINITION_WINDOW_HEIGHT_I)
        self.add_button = add_button(
            "Add to the summary table", lambda: self.act(
                self.controller.add_variables,
                selected_texts(self.available_list)))
        self.place_parts(
            (lambda: self.controller.new_definition(),
             lambda: self.controller.save_definition(),
             lambda: self.controller.open_definition()),
            [(self.create_variables_panel([self.add_button]), 1),
             (self.create_definition_panel(), 1)])

    def create_definition_panel(self) -> QWidget:
        """Create the list of the definition (LLFR-00486, LLFR-00515).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Variables of the summary table")
        self.definition_list = self.create_variable_list("definition")
        # LLFR-00513: the variables also move inside this list.
        self.definition_list.can_reorder_b = True
        self.definition_list.variables_placed.connect(
            lambda name_list, row_i: self.act(
                self.controller.place_variables, name_list, row_i))
        self.definition_list.setToolTip(
            "Drag the variables to change the order of the columns.")
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected variables",
            lambda: self.act(self.controller.remove_variables,
                             selected_texts(self.definition_list)))
        self.up_button, self.down_button = [
            small_icon_button(
                name_str.lower(), name_str,
                f"Move the selected variables {name_str.lower()}",
                lambda step_i=step_i: self.act(
                    self.controller.shift_variables,
                    selected_texts(self.definition_list), step_i))
            for name_str, step_i in (("Up", -1), ("Down", 1))]
        button_layout = QHBoxLayout()
        for button in (self.remove_button, self.up_button,
                       self.down_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        panel.panel_layout.addWidget(self.definition_list, 1)
        panel.panel_layout.addLayout(button_layout)
        return panel

    def show_definition(self, controller) -> None:
        """Show the definition that the controller holds (LLFR-00491).

        Inputs:
            controller: the TableDefinitionController.
        Outputs: none.
        """
        self.file_label.show_path(controller.definition_path_str,
                                  "New definition")
        self.index_label.show_path(controller.index_path_str,
                                   "No index chosen")
        self.show_available_variables()
        # LLFR-00516: several clicks move the same variables further.
        selected_list = selected_texts(self.definition_list)
        show_texts(self.definition_list, controller.variable_list)
        self.definition_list.select_names(selected_list)

    # The questions of the controller

    def ask_definition_to_edit(self) -> str:
        """Ask for the definition file to open (LLFR-00441).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open summary table definition",
                                  DEFINITION_FILTER_STR)

    def ask_definition_to_save(self, path_str: str) -> str:
        """Ask where the definition is saved (LLFR-00186, LLFR-00496).

        Inputs:
            path_str: the path of the opened file, or "".
        Outputs: the path, or "" when the user cancels.
        """
        return self.ask_save_path("Save summary table definition",
                                  MAT_FILTER_STR, path_str
                                  or DEFINITION_PREFIX_STR + "new.mat")

    def ask_unsaved_definition(self) -> str:
        """Ask what to do with the unsaved definition (LLFR-00493).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved(self.subject_str)
