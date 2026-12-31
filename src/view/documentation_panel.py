"""The documentation panel, on the right of the execute panel."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QHBoxLayout, QMenu, QVBoxLayout, QWidget)

from model.documentation import DocumentationState
from model.session import (
    PDF_FORMAT_STR, WORD_FORMAT_STR, DocumentationChoice)
from view import theme
from view.background import BackgroundRunner
from view.file_dialogs import (
    CUSTOM_FILTER_STR, DEFINITION_FILTER_STR, ENVELOPE_FILTER_STR,
    FileDialogs)
from view.file_manager import open_file
from view.icon_button import small_icon_button
from view.progress_window import DocumentationWindow
from view.side_panels import SidePanel
from view.widgets import ElidedLabel, titled_label

NO_FOLDER_STR = "No results folder chosen"
NO_CRITERIA_STR = "No criteria"
NO_SUB_FILTER_STR = "No sub-filter"
NO_DEFINITION_STR = "No definition"
FORMAT_TEXT_TUPLE = ((PDF_FORMAT_STR, "PDF"), (WORD_FORMAT_STR, "Word"))


class DocumentationPanel(SidePanel):
    """The panel that generates the documentation (HLFR-00139).

    connect_controller gives it the controller that its parts call.

    Attributes:
        folder_button, folder_label: choose the results folder and show it.
        criteria_button, criteria_label, remove_criteria_button: the
            custom analysis and criteria file.
        format_box_dict: the tick box of each format.
        tables_box: tells whether the summary tables are created.
        sub_filter_button, sub_filter_label, remove_sub_filter_button:
            the sub-filter.
        definition_button, definition_label, remove_definition_button:
            the summary table definition.
        play_button, cancel_button: control the generation.
        created_label_list: the names of the files of the last one.
    """

    def __init__(self) -> None:
        """Create the four blocks (LLFR-00392, LLFR-00430).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("documentation_panel", "Documentation")
        self.setMinimumWidth(theme.DOCUMENTATION_MINIMUM_WIDTH_I)
        self.controller = None
        self.created_label_list = []
        self.panel_layout.setSpacing(theme.BLOCK_SPACING_I)
        # LLFR-00431: the results folder.
        self.folder_button = small_icon_button(
            "open", "Results folder",
            "Choose the folder from which the results are read",
            lambda: self.controller.choose_results_folder())
        self.folder_label = ElidedLabel(NO_FOLDER_STR)
        self.add_choice(self.folder_button, self.folder_label)
        # HLFR-00196: directly below the results folder.
        self.criteria_button = small_icon_button(
            "custom", "Custom analyses and criteria",
            "Choose the file with the criteria that color the summary\n"
            "tables. Without one, they have no colors. The plots keep the\n"
            "colors that they got in the execution.",
            lambda: self.controller.choose_criteria())
        self.criteria_label = ElidedLabel(NO_CRITERIA_STR)
        self.remove_criteria_button = small_icon_button(
            "remove", "Remove", "Remove the criteria",
            lambda: self.controller.change_choice(criteria_path_str=""))
        self.add_choice(self.criteria_button, self.criteria_label,
                        self.remove_criteria_button)
        self.add_line()
        self.create_documents()
        self.add_line()
        self.create_summary_table()
        self.add_line()
        self.create_generation()

    def add_choice(self, *widget_tuple) -> None:
        """Add the line of a file or folder (LLFR-00433, LLFR-00439).

        Inputs:
            widget_tuple: its button, its name and the button that removes
                it, if there is one.
        Outputs: none.
        """
        choice_layout = QHBoxLayout()
        for widget in widget_tuple:
            choice_layout.addWidget(widget,
                                    int(isinstance(widget, ElidedLabel)))
        self.panel_layout.addLayout(choice_layout)

    def create_documents(self) -> None:
        """Create the tick boxes of the files (LLFR-00435, LLFR-00436).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Documents",
                                                 "section_title"))
        self.format_box_dict = {}
        format_layout = QHBoxLayout()
        format_layout.setSpacing(theme.FORMAT_SPACING_I)
        for format_str, text_str in FORMAT_TEXT_TUPLE:
            format_box = QCheckBox(text_str)
            # On macOS, Qt would put it 2 pixels to the left of the titles.
            format_box.setAttribute(
                Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
            format_box.toggled.connect(
                lambda is_ticked_b, name_str=format_str:
                self.controller.set_format(name_str, is_ticked_b))
            self.format_box_dict[format_str] = format_box
            format_layout.addWidget(format_box)
        format_layout.addStretch()
        self.panel_layout.addLayout(format_layout)
        self.tables_box = QCheckBox("Create the summary tables")
        self.tables_box.setAttribute(
            Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
        self.tables_box.toggled.connect(
            lambda is_ticked_b: self.controller.change_choice(
                creates_tables_b=is_ticked_b))
        self.panel_layout.addWidget(self.tables_box)

    def create_summary_table(self) -> None:
        """Create the sub-filter and the definition (LLFR-00438).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Summary table",
                                                 "section_title"))
        self.sub_filter_button = small_icon_button(
            "envelope_filter", "Sub-filter",
            "Choose the envelope filter of the summary tables.\n"
            "Without one, they have all the linear models.",
            lambda: self.controller.choose_sub_filter())
        self.sub_filter_label = ElidedLabel(NO_SUB_FILTER_STR)
        self.remove_sub_filter_button = small_icon_button(
            "remove", "Remove", "Remove the sub-filter",
            lambda: self.controller.change_choice(sub_filter_path_str=""))
        self.add_choice(self.sub_filter_button, self.sub_filter_label,
                        self.remove_sub_filter_button)
        self.definition_button = small_icon_button(
            "columns", "Summary table definition",
            "Choose the variables of the summary tables.\n"
            "Without a definition, they have only the KPIs.",
            lambda: self.controller.choose_definition())
        self.definition_label = ElidedLabel(NO_DEFINITION_STR)
        self.remove_definition_button = small_icon_button(
            "remove", "Remove", "Remove the definition",
            lambda: self.controller.change_choice(definition_path_str=""))
        self.add_choice(self.definition_button, self.definition_label,
                        self.remove_definition_button)

    def create_generation(self) -> None:
        """Create the buttons and the created files (LLFR-00469).

        Inputs: none.
        Outputs: none.
        """
        self.play_button = small_icon_button(
            "play", "Play", "Generate the documentation",
            lambda: self.controller.start_generation())
        self.cancel_button = small_icon_button(
            "cancel", "Cancel", "Cancel the documentation",
            lambda: self.controller.cancel_generation())
        title_layout = QHBoxLayout()
        title_layout.addWidget(titled_label("Generation", "section_title"),
                               1)
        for button in (self.play_button, self.cancel_button):
            title_layout.addWidget(button)
        self.panel_layout.addLayout(title_layout)
        self.created_title_label = titled_label("Created files:", "hint")
        self.panel_layout.addWidget(self.created_title_label)
        self.created_layout = QVBoxLayout()
        self.panel_layout.addLayout(self.created_layout)
        self.panel_layout.addStretch(1)

    def connect_controller(self, controller) -> None:
        """Set what the buttons and the choices call (LLFR-00431).

        Inputs:
            controller: the DocumentationController.
        Outputs: none.
        """
        self.controller = controller

    def show_documentation(self, choice: DocumentationChoice,
                           state: DocumentationState) -> None:
        """Show the choices and the generation (LLFR-00444).

        Inputs:
            choice: the choices of the session.
            state: what the user can do.
        Outputs: none.
        """
        # LLFR-00432, LLFR-00433, LLFR-00628: the names, with the paths in
        # the tips.
        for label, path_str, empty_str in (
                (self.folder_label, choice.results_folder_path_str,
                 NO_FOLDER_STR),
                (self.criteria_label, choice.criteria_path_str,
                 NO_CRITERIA_STR),
                (self.sub_filter_label, choice.sub_filter_path_str,
                 NO_SUB_FILTER_STR),
                (self.definition_label, choice.definition_path_str,
                 NO_DEFINITION_STR)):
            label.show_path(path_str, empty_str)
        for box, is_ticked_b in (
                *((box, format_str in choice.format_tuple)
                  for format_str, box in self.format_box_dict.items()),
                (self.tables_box, choice.creates_tables_b)):
            box.blockSignals(True)
            box.setChecked(is_ticked_b)
            box.blockSignals(False)
        # LLFR-00478: nothing changes until the generation ends.
        is_free_b = not state.is_running_b
        for widget in (self.folder_button, self.criteria_button,
                       self.tables_box,
                       *self.format_box_dict.values(),
                       self.sub_filter_button, self.definition_button):
            widget.setEnabled(is_free_b)
        self.remove_criteria_button.setEnabled(
            is_free_b and bool(choice.criteria_path_str))
        self.remove_sub_filter_button.setEnabled(
            is_free_b and bool(choice.sub_filter_path_str))
        self.remove_definition_button.setEnabled(
            is_free_b and bool(choice.definition_path_str))
        # LLFR-00471: a click still says what is missing.
        self.play_button.set_available(state.can_start_b)
        self.play_button.setEnabled(is_free_b)
        self.cancel_button.setEnabled(not is_free_b)
        self.show_created(state.created_tuple)

    def show_created(self, path_tuple: tuple) -> None:
        """Show the names of the created files (LLFR-00483).

        Inputs:
            path_tuple: their paths.
        Outputs: none. A click on a name opens the file (HLFR-00210), and
            the right button has the folder (HLFR-00211).
        """
        self.created_title_label.setVisible(bool(path_tuple))
        if path_tuple == tuple(label.path_str
                               for label in self.created_label_list):
            return
        for label in self.created_label_list:
            self.created_layout.removeWidget(label)
            label.hide()
            label.deleteLater()
        self.created_label_list = []
        for path_str in path_tuple:
            label = CreatedLabel()
            label.show_path(path_str)
            self.created_layout.addWidget(label)
            self.created_label_list.append(label)


class CreatedLabel(ElidedLabel):
    """The name of a file that the generation created."""

    def __init__(self) -> None:
        """Create the label without a file (LLFR-00656, LLFR-00660).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.open_path = self.open_document
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(
            lambda position: self.folder_menu().popup(
                self.mapToGlobal(position)))

    def open_document(self, path_str: str) -> None:
        """Open the file with its program (LLFR-00656).

        Inputs:
            path_str: its path.
        Outputs: none. The user is told when it can't be opened
            (LLFR-00657).
        """
        if not open_file(path_str):
            FileDialogs(self.window()).show_file_problem(
                path_str, f"It couldn't be opened:\n{path_str}\n\n"
                "It may have been moved, renamed or deleted, or no program "
                "opens this type of file.")

    def folder_menu(self) -> QMenu:
        """Create the menu of the right button (LLFR-00660).

        Inputs: none.
        Outputs: the menu.
        """
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.addAction("Open the folder", self.show_place)
        return menu


class DocumentationView(FileDialogs):
    """The panel with its dialogs, as DocumentationController needs them.

    Inputs:
        parent_widget: the main window.
        panel: its documentation panel.
    """

    def __init__(self, parent_widget: QWidget,
                 panel: DocumentationPanel) -> None:
        """Keep the panel (LLFR-00444).

        Inputs:
            parent_widget, panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.panel = panel
        self.progress_window = None
        self.background_runner = BackgroundRunner(panel)
        self.run_in_background = self.background_runner.run_in_background

    def show_documentation(self, choice: DocumentationChoice,
                           state: DocumentationState) -> None:
        """Show the generation in the whole window (LLFR-00478).

        Inputs:
            choice, state: see DocumentationPanel.show_documentation.
        Outputs: none.
        """
        self.panel.show_documentation(choice, state)
        self.parent_widget.lock_documentation(state.is_running_b)
        # LLFR-00710: the full run has a window of its own.
        # LLFR-00880: the warning comes before the progress.
        is_shown_b = (state.is_running_b and not state.is_part_b
                      and not state.is_asking_b)
        if is_shown_b and self.progress_window is None:
            # LLFR-00508: the same as the button of the panel.
            self.progress_window = DocumentationWindow(
                self.parent_widget, self.panel.cancel_button.click)
            # LLFR-00506: a window that the user closed stays closed until
            # the next generation.
            self.progress_window.show()
        if is_shown_b:
            self.progress_window.show_progress(state)
        elif self.progress_window is not None:
            # LLFR-00507: there is nothing left to show.
            self.progress_window.close()
            self.progress_window.deleteLater()
            self.progress_window = None

    def ask_results_folder(self) -> str:
        """Ask for the results folder (LLFR-00431).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_folder("Choose the results folder")

    def ask_criteria(self) -> str:
        """Ask for the custom analysis and criteria file (LLFR-00565).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the custom analyses and criteria",
                                  CUSTOM_FILTER_STR)

    def ask_sub_filter(self) -> str:
        """Ask for the sub-filter (LLFR-00183, LLFR-00438).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the sub-filter",
                                  ENVELOPE_FILTER_STR)

    def ask_definition(self) -> str:
        """Ask for the summary table definition (LLFR-00441).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the summary table definition",
                                  DEFINITION_FILTER_STR)
