"""The analysis panel, on the right of the main window."""

import html
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout, QListWidget, QListWidgetItem, QStackedWidget, QVBoxLayout,
    QWidget)

from model.analysis import (
    AnalysisElement, AnalysisState, element_text, shared_analyses)
from view import theme
from view.analysis_lists import AnalysisSetList, AnalysisList, ChoiceList
from view.background import BackgroundRunner
from view.file_dialogs import (
    CUSTOM_FILTER_STR, MANAGER_FILTER_STR, FileDialogs)
from view.icon_button import small_icon_button
from view.rich_text_delegate import HTML_ROLE_I, RichTextDelegate
from view.side_panels import SidePanel
from view.widgets import (
    ElidedLabel, add_remove_menu, file_name_html, name_of, titled_label)

MANAGER_TIP_STR = (
    "The file must be a MATLAB class with the methods\n"
    "get_siso_model_names and get_siso_models.")
NO_MANAGER_STR = "No analysis model manager chosen"
NO_CUSTOM_STR = "No custom analyses or criteria"
NEEDS_MATLAB_STR = ("The list of SISO systems needs MATLAB.\nChoose it with "
                    "the MATLAB button of the top panel.")
UNAVAILABLE_STR = " unavailable"
SET_FILTER_STR = "plat analysis set (*.platanalysis)"
DEFAULT_SET_NAME_STR = "analysis_set.platanalysis"


class AnalysisPanel(SidePanel):
    """The panel where the user chooses the analyses.

    connect_controller gives it the controller that its buttons call.

    Attributes:
        manager_button, manager_label: choose the manager and show it.
        custom_button, custom_label, remove_custom_button: the same for
            the custom analysis file.
        siso_list, analysis_list: the SISO systems and their analyses.
        siso_message_label: the text shown in place of both lists.
        siso_stack: shows the lists or that text.
        add_button, remove_button, remove_all_button, save_set_button,
            open_set_button:
            the buttons of the analysis set.
        analysis_set_list: the elements of the analysis set.
    """

    def __init__(self) -> None:
        """Create the three blocks (LLFR-00191).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("analysis_panel", "Analysis")
        self.controller = None
        self.siso_model_tuple = ()
        self.custom_tuple = ()
        self.shown_path_str = ""
        self.panel_layout.setSpacing(theme.BLOCK_SPACING_I)
        self.create_manager()
        self.add_line()
        self.create_siso_models()
        self.add_line()
        self.create_set()
        self.show_analysis(AnalysisState())

    def create_manager(self) -> None:
        """Create the block of the manager and the custom analyses.

        They are LLFR-00192 and LLFR-00194, and below LLFR-00566.

        Inputs: none.
        Outputs: none.
        """
        self.manager_button = small_icon_button(
            "manager", "Analysis model manager",
            f"Choose the .m file of the manager.\n{MANAGER_TIP_STR}",
            lambda: self.controller.choose_manager())
        self.manager_label = ElidedLabel()
        choice_layout = QHBoxLayout()
        choice_layout.addWidget(self.manager_button)
        choice_layout.addWidget(self.manager_label, 1)
        self.panel_layout.addLayout(choice_layout)
        # HLFR-00176: the custom analyses, directly below the manager.
        self.custom_button = small_icon_button(
            "custom", "Custom analyses and criteria",
            "Choose a file with analyses for a frequency range and with\n"
            "the criteria that color the PNG files.",
            lambda: self.controller.choose_custom_file())
        self.custom_label = ElidedLabel()
        self.remove_custom_button = small_icon_button(
            "remove", "Remove", "Stop using the custom analyses and criteria",
            lambda: self.controller.remove_custom_file())
        custom_layout = QHBoxLayout()
        custom_layout.addWidget(self.custom_button)
        custom_layout.addWidget(self.custom_label, 1)
        custom_layout.addWidget(self.remove_custom_button)
        self.panel_layout.addLayout(custom_layout)

    def create_siso_models(self) -> None:
        """Create the block with both lists (LLFR-00209).

        Inputs: none.
        Outputs: none.
        """
        self.siso_list = ChoiceList()
        self.siso_list.setAccessibleName("SISO systems")
        self.siso_list.itemSelectionChanged.connect(self.show_analyses)
        self.analysis_list = AnalysisList()
        self.analysis_list.setAccessibleName("Analyses")
        # LLFR-00545: the end of a long custom name is what tells it apart.
        self.analysis_list.setWordWrap(True)
        self.analysis_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.analysis_list.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.analysis_list.itemSelectionChanged.connect(
            self.show_add_button)
        lists_widget = QWidget()
        lists_layout = QHBoxLayout(lists_widget)
        lists_layout.setContentsMargins(0, 0, 0, 0)
        # LLFR-00253: the names of the analyses need less space.
        for title_str, list_widget, part_i in zip(
                ("SISO systems", "Analyses"),
                (self.siso_list, self.analysis_list),
                theme.ANALYSIS_LIST_WIDTH_TUPLE):
            column_layout = QVBoxLayout()
            column_layout.setSpacing(theme.BLOCK_SPACING_I)
            column_layout.addWidget(titled_label(title_str,
                                                 "section_title"))
            column_layout.addWidget(list_widget)
            lists_layout.addLayout(column_layout, part_i)
        # LLFR-00207, LLFR-00247: a text takes the place of the lists.
        self.siso_message_label = titled_label("", "hint")
        self.siso_message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.siso_stack = QStackedWidget()
        self.siso_stack.addWidget(lists_widget)
        self.siso_stack.addWidget(self.siso_message_label)
        self.panel_layout.addWidget(self.siso_stack, 1)

    def create_set(self) -> None:
        """Create the block of the analysis set (LLFR-00222).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Analysis set",
                                                 "section_title"))
        self.add_button = small_icon_button(
            "add", "Add to set", "Add the selected analyses to the set",
            self.add_selected)
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected elements of the set",
            self.remove_selected)
        self.remove_all_button = small_icon_button(
            "remove_all", "Remove all", "Remove all the elements of the set",
            lambda: self.controller.remove_all())
        self.save_set_button = small_icon_button(
            "save", "Save set", "Save the analysis set to a file",
            lambda: self.controller.save_set())
        self.open_set_button = small_icon_button(
            "open", "Open set", "Open a saved analysis set",
            lambda: self.controller.open_set())
        button_layout = QHBoxLayout()
        for button in (self.add_button, self.remove_button,
                       self.remove_all_button, self.save_set_button,
                       self.open_set_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        self.panel_layout.addLayout(button_layout)
        self.analysis_set_list = AnalysisSetList(self.analysis_list)
        # LLFR-00252: a drop adds as the button does.
        self.analysis_set_list.analyses_dropped.connect(self.add_selected)
        # LLFR-00584: so do a double-click and the Enter key.
        self.analysis_list.analyses_chosen.connect(self.add_selected)
        self.analysis_set_list.elements_placed.connect(
            lambda position_list, row_i:
            self.analysis_set_list.place_elements(
                self.controller.place_in_set, position_list, row_i))
        self.analysis_set_list.setAccessibleName("Analysis set")
        self.analysis_set_list.setItemDelegate(
            RichTextDelegate(self.analysis_set_list))
        add_remove_menu(self.analysis_set_list, self.remove_selected,
                        lambda: self.controller.remove_all())
        self.analysis_set_list.itemSelectionChanged.connect(
            self.show_remove_button)
        self.show_remove_button()
        self.panel_layout.addWidget(self.analysis_set_list, 1)

    def add_selected(self) -> None:
        """Add the selected analyses to the set (LLFR-00214, LLFR-00252).

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_to_set(selected_texts(self.siso_list),
                                   selected_texts(self.analysis_list))

    def remove_selected(self) -> None:
        """Remove the selected elements (LLFR-00221, LLFR-00283).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_from_set(selected_rows(self.analysis_set_list))

    def connect_controller(self, controller) -> None:
        """Set what the buttons call (LLFR-00213, LLFR-00221).

        Inputs:
            controller: the AnalysisController.
        Outputs: none.
        """
        self.controller = controller

    def show_analysis(self, state: AnalysisState) -> None:
        """Show the manager, its SISO systems and the set.

        Inputs:
            state: what to show.
        Outputs: none.
        """
        # LLFR-00203, LLFR-00204: the name, with the path in the tip.
        self.manager_label.show_path(state.manager_path_str, NO_MANAGER_STR)
        self.custom_label.show_path(state.custom_path_str, NO_CUSTOM_STR)
        # LLFR-00567: it only has something to remove with a file.
        self.remove_custom_button.setEnabled(bool(state.custom_path_str))
        has_new_custom_b = state.custom_tuple != self.custom_tuple
        self.custom_tuple = state.custom_tuple
        self.show_siso_models(state)
        if has_new_custom_b:
            self.show_analyses()
        # LLFR-00207, LLFR-00247: why there is no list yet.
        message_str = ""
        if state.loading_path_str:
            message_str = ("Loading the SISO systems of "
                           f"{name_of(state.loading_path_str)}…\n"
                           "The first time, MATLAB takes some seconds to "
                           "start.")
        elif state.needs_matlab_b:
            message_str = NEEDS_MATLAB_STR
        self.siso_message_label.setText(message_str)
        self.siso_stack.setCurrentIndex(1 if message_str else 0)
        self.show_add_button()
        self.show_set(state.analysis_set_tuple, state.unavailable_set)

    def show_siso_models(self, state: AnalysisState) -> None:
        """List the SISO systems of the manager (LLFR-00206).

        Inputs:
            state: holds the manager and its SISO systems.
        Outputs: none. The selection stays while they are the same.
        """
        if (state.siso_model_tuple == self.siso_model_tuple
                and state.manager_path_str == self.shown_path_str):
            return
        self.siso_model_tuple = state.siso_model_tuple
        self.shown_path_str = state.manager_path_str
        self.siso_list.clear()
        for siso_model in state.siso_model_tuple:
            item = QListWidgetItem(siso_model.name_str, self.siso_list)
            item.setToolTip(f"{siso_model.name_str} "
                            f"({siso_model.type_str})")
        self.show_analyses()

    def show_analyses(self) -> None:
        """List the analyses of the selected SISO systems (LLFR-00211).

        Inputs: none.
        Outputs: none. The analyses that are still listed stay selected
            (LLFR-00212).
        """
        name_list = selected_texts(self.siso_list)
        analysis_tuple = shared_analyses([
            siso_model for siso_model in self.siso_model_tuple
            if siso_model.name_str in name_list], self.custom_tuple)
        selected_list = selected_texts(self.analysis_list)
        self.analysis_list.blockSignals(True)
        self.analysis_list.clear()
        for name_str in analysis_tuple:
            item = QListWidgetItem(name_str, self.analysis_list)
            # The list is narrow, and custom names can be long.
            item.setToolTip(name_str)
            item.setSelected(name_str in selected_list)
        self.analysis_list.blockSignals(False)
        self.show_add_button()

    def show_add_button(self) -> None:
        """Enable the button while an analysis is selected (LLFR-00213).

        Inputs: none.
        Outputs: none.
        """
        self.add_button.setEnabled(
            self.siso_stack.currentIndex() == 0
            and bool(selected_rows(self.analysis_list)))

    def show_remove_button(self) -> None:
        """Enable the remove buttons (LLFR-00221, LLFR-00580).

        Inputs: none.
        Outputs: none.
        """
        self.remove_button.setEnabled(
            bool(selected_rows(self.analysis_set_list)))
        self.remove_all_button.setEnabled(
            self.analysis_set_list.count() > 0)

    def show_set(self, analysis_set_tuple: tuple,
                 unavailable_set: frozenset) -> None:
        """Show the elements of the analysis set (LLFR-00218).

        Inputs:
            analysis_set_tuple: the AnalysisElement of each element.
            unavailable_set: those that can't be used.
        Outputs: none.
        """
        row_list = [(element, element in unavailable_set)
                    for element in analysis_set_tuple]
        shown_list = [
            self.analysis_set_list.item(
                row_i).data(Qt.ItemDataRole.UserRole + 1)
            for row_i in range(self.analysis_set_list.count())]
        if row_list == shown_list:
            return
        selected_list = [shown_list[row_i][0]
                         for row_i in selected_rows(self.analysis_set_list)]
        is_longer_b = len(row_list) > len(shown_list)
        self.analysis_set_list.blockSignals(True)
        self.analysis_set_list.clear()
        for row_tuple in row_list:
            item = QListWidgetItem(
                analysis_set_text(*row_tuple), self.analysis_set_list)
            item.setData(HTML_ROLE_I, analysis_set_text(*row_tuple, True))
            item.setData(Qt.ItemDataRole.UserRole + 1, row_tuple)
            item.setToolTip("\n".join(filter(None, (
                row_tuple[0].manager_path_str,
                row_tuple[0].custom_path_str))))
            item.setSelected(row_tuple[0] in selected_list)
        self.analysis_set_list.blockSignals(False)
        if is_longer_b:
            self.analysis_set_list.scrollToBottom()
        self.show_remove_button()


def selected_rows(list_widget: QListWidget) -> list:
    """Return the selected rows of a list (LLFR-00209, LLFR-00221).

    Inputs:
        list_widget: the list.
    Outputs: their positions, from top to bottom.
    """
    return [row_i for row_i in range(list_widget.count())
            if list_widget.item(row_i).isSelected()]


def selected_texts(list_widget: QListWidget) -> list:
    """Return the selected texts of a list (LLFR-00214).

    Inputs:
        list_widget: the list.
    Outputs: the texts, from top to bottom.
    """
    return [list_widget.item(row_i).text()
            for row_i in selected_rows(list_widget)]


def analysis_set_text(element: AnalysisElement, is_unavailable_b: bool,
                      is_html_b: bool = False) -> str:
    """Describe an element of the analysis set (LLFR-00218).

    Inputs:
        element: the element.
        is_unavailable_b: True when it can't be used (LLFR-00220,
            LLFR-00234, LLFR-00549).
        is_html_b: True for HTML with the manager in blue (LLFR-00156).
    Outputs: its text, in one line.
    """
    manager_str, rest_str = element_text(element)
    end_str = UNAVAILABLE_STR if is_unavailable_b else ""
    if not is_html_b:
        return manager_str + rest_str + end_str
    return (file_name_html(manager_str) + html.escape(rest_str)
            + f"<span style='color: {theme.HINT_COLOR_STR}'><i>{end_str}"
            "</i></span>")


class AnalysisView(FileDialogs):
    """The panel with its dialogs, as AnalysisController needs them.

    Inputs:
        parent_widget: the main window.
        panel: its analysis panel.
    """

    def __init__(self, parent_widget: QWidget,
                 panel: AnalysisPanel) -> None:
        """Keep the panel (LLFR-00208).

        Inputs:
            parent_widget, panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.show_analysis = panel.show_analysis
        self.background_runner = BackgroundRunner(panel)
        self.run_in_background = self.background_runner.run_in_background

    def ask_manager(self) -> str:
        """Ask for the analysis model manager (LLFR-00193).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the analysis model manager",
                                  MANAGER_FILTER_STR)

    def ask_empty_set(self, path_str: str, count_i: int) -> bool:
        """Warn that another manager empties the set (LLFR-00643).

        Inputs:
            path_str: the new manager.
            count_i: how many elements the set has.
        Outputs: True to go on.
        """
        return self.confirm(
            "Empty the analysis set?",
            "The analysis set can only have the analyses of one analysis "
            f"model manager, and it has {count_i} of another one. If "
            f"you choose \"{os.path.basename(path_str)}\", the set is "
            "emptied. The execution batch stays.", "Empty the set")

    def ask_custom_file(self) -> str:
        """Ask for the custom analysis file (LLFR-00565).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the custom analyses and criteria",
                                  CUSTOM_FILTER_STR)

    def ask_set_to_save(self, path_str: str) -> str:
        """Ask for the file in which the set is saved (LLFR-00223).

        Inputs:
            path_str: the file proposed, or "".
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_save_path("Save analysis set", SET_FILTER_STR,
                                  path_str or DEFAULT_SET_NAME_STR)

    def ask_set_to_open(self) -> str:
        """Ask for the analysis set file to open (LLFR-00224).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open analysis set", SET_FILTER_STR)

    def ask_unsaved_set(self) -> str:
        """Ask what to do with the unsaved set (LLFR-00226).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("analysis set")
