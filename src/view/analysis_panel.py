"""The analysis panel, on the right of the main window."""

import html

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QHBoxLayout, QListWidget, QListWidgetItem, QStackedWidget, QVBoxLayout,
    QWidget)

from model.analysis import (
    AnalysisElement, AnalysisState, element_text, shared_analyses)
from view import theme
from view.analysis_lists import AnalysisBatchList, AnalysisList, ChoiceList
from view.background import BackgroundRunner
from view.file_dialogs import MANAGER_FILTER_STR, FileDialogs
from view.icon_button import small_icon_button
from view.rich_text_delegate import HTML_ROLE_I, RichTextDelegate
from view.side_panels import SidePanel
from view.widgets import (
    ElidedLabel, add_remove_menu, file_name_html, name_of, titled_label)

MANAGER_TIP_STR = (
    "The file must be a MATLAB class with the methods\n"
    "get_siso_model_names and get_siso_models.")
NO_MANAGER_STR = "No analysis model manager chosen"
NEEDS_MATLAB_STR = ("The list of SISO models needs MATLAB.\nChoose it with "
                    "the MATLAB button of the top panel.")
UNAVAILABLE_STR = " unavailable"
BATCH_FILTER_STR = "plat analysis batch (*.platanalysis)"
DEFAULT_BATCH_NAME_STR = "analysis_batch.platanalysis"


class AnalysisPanel(SidePanel):
    """The panel where the user chooses the analyses.

    connect_controller gives it the controller that its buttons call.

    Attributes:
        manager_title_label: the title of the first block, with its tip.
        manager_button, manager_label: choose the manager and show it.
        siso_list, analysis_list: the SISO models and their analyses.
        siso_message_label: the text shown in place of both lists.
        siso_stack: shows the lists or that text.
        add_button, remove_button, save_batch_button, open_batch_button:
            the buttons of the analysis batch.
        batch_list: the elements of the analysis batch.
    """

    def __init__(self) -> None:
        """Create the three blocks (LLFR-00191).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("analysis_panel", "Analysis")
        self.controller = None
        self.siso_model_tuple = ()
        self.shown_path_str = ""
        self.panel_layout.setSpacing(theme.BLOCK_SPACING_I)
        self.create_manager()
        self.add_line()
        self.create_siso_models()
        self.add_line()
        self.create_batch()
        self.show_analysis(AnalysisState())

    def create_manager(self) -> None:
        """Create the block of the manager (LLFR-00192, LLFR-00194).

        Inputs: none.
        Outputs: none.
        """
        self.manager_title_label = titled_label("Analysis model manager",
                                                "section_title")
        self.manager_title_label.setToolTip(MANAGER_TIP_STR)
        # Only the text of the title shows the tip, not the empty space.
        self.panel_layout.addWidget(self.manager_title_label, 0,
                                    Qt.AlignmentFlag.AlignLeft)
        self.manager_button = small_icon_button(
            "manager", "Analysis model manager",
            "Choose the .m file of the manager",
            lambda: self.controller.choose_manager())
        self.manager_label = ElidedLabel()
        choice_layout = QHBoxLayout()
        choice_layout.addWidget(self.manager_button)
        choice_layout.addWidget(self.manager_label, 1)
        self.panel_layout.addLayout(choice_layout)

    def create_siso_models(self) -> None:
        """Create the block with both lists (LLFR-00209).

        Inputs: none.
        Outputs: none.
        """
        self.siso_list = ChoiceList()
        self.siso_list.setAccessibleName("SISO models")
        self.siso_list.itemSelectionChanged.connect(self.show_analyses)
        self.analysis_list = AnalysisList()
        self.analysis_list.setAccessibleName("Analyses")
        self.analysis_list.itemSelectionChanged.connect(
            self.show_add_button)
        lists_widget = QWidget()
        lists_layout = QHBoxLayout(lists_widget)
        lists_layout.setContentsMargins(0, 0, 0, 0)
        # LLFR-00253: the names of the analyses need less space.
        for title_str, list_widget, part_i in zip(
                ("SISO models", "Analyses"),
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

    def create_batch(self) -> None:
        """Create the block of the analysis batch (LLFR-00222).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Analysis batch",
                                                 "section_title"))
        self.add_button = small_icon_button(
            "add", "Add to batch", "Add the selected analyses to the batch",
            self.add_selected)
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected elements of the batch",
            self.remove_selected)
        self.save_batch_button = small_icon_button(
            "save", "Save batch", "Save the analysis batch to a file",
            lambda: self.controller.save_batch())
        self.open_batch_button = small_icon_button(
            "open", "Open batch", "Open a saved analysis batch",
            lambda: self.controller.open_batch())
        button_layout = QHBoxLayout()
        for button in (self.add_button, self.remove_button,
                       self.save_batch_button, self.open_batch_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        self.panel_layout.addLayout(button_layout)
        self.batch_list = AnalysisBatchList(self.analysis_list)
        # LLFR-00252: a drop adds as the button does.
        self.batch_list.analyses_dropped.connect(self.add_selected)
        self.batch_list.setObjectName("batch_list")
        self.batch_list.setAccessibleName("Analysis batch")
        self.batch_list.setItemDelegate(RichTextDelegate(self.batch_list))
        self.batch_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.batch_list.setAlternatingRowColors(True)
        add_remove_menu(self.batch_list, self.remove_selected)
        self.batch_list.itemSelectionChanged.connect(
            self.show_remove_button)
        self.show_remove_button()
        self.panel_layout.addWidget(self.batch_list, 1)

    def add_selected(self) -> None:
        """Add the selected analyses to the batch (LLFR-00214, LLFR-00252).

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_to_batch(selected_texts(self.siso_list),
                                     selected_texts(self.analysis_list))

    def remove_selected(self) -> None:
        """Remove the selected elements (LLFR-00221, LLFR-00283).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_from_batch(selected_rows(self.batch_list))

    def connect_controller(self, controller) -> None:
        """Set what the buttons call (LLFR-00213, LLFR-00221).

        Inputs:
            controller: the AnalysisController.
        Outputs: none.
        """
        self.controller = controller

    def show_analysis(self, state: AnalysisState) -> None:
        """Show the manager, its SISO models and the batch.

        Inputs:
            state: what to show.
        Outputs: none.
        """
        # LLFR-00203, LLFR-00204: the name, with the path in the tip.
        self.manager_label.show_path(state.manager_path_str, NO_MANAGER_STR)
        self.show_siso_models(state)
        # LLFR-00207, LLFR-00247: why there is no list yet.
        message_str = ""
        if state.loading_path_str:
            message_str = ("Loading the SISO models of "
                           f"{name_of(state.loading_path_str)}…\n"
                           "The first time, MATLAB takes some seconds to "
                           "start.")
        elif state.needs_matlab_b:
            message_str = NEEDS_MATLAB_STR
        self.siso_message_label.setText(message_str)
        self.siso_stack.setCurrentIndex(1 if message_str else 0)
        self.show_add_button()
        self.show_batch(state.batch_tuple, state.unavailable_set)

    def show_siso_models(self, state: AnalysisState) -> None:
        """List the SISO models of the manager (LLFR-00206).

        Inputs:
            state: holds the manager and its SISO models.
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
        """List the analyses of the selected SISO models (LLFR-00211).

        Inputs: none.
        Outputs: none. The analyses that are still listed stay selected
            (LLFR-00212).
        """
        name_list = selected_texts(self.siso_list)
        analysis_tuple = shared_analyses([
            siso_model for siso_model in self.siso_model_tuple
            if siso_model.name_str in name_list])
        selected_list = selected_texts(self.analysis_list)
        self.analysis_list.blockSignals(True)
        self.analysis_list.clear()
        for name_str in analysis_tuple:
            item = QListWidgetItem(name_str, self.analysis_list)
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
        """Enable the button while an element is selected (LLFR-00221).

        Inputs: none.
        Outputs: none.
        """
        self.remove_button.setEnabled(bool(selected_rows(self.batch_list)))

    def show_batch(self, batch_tuple: tuple,
                   unavailable_set: frozenset) -> None:
        """Show the elements of the analysis batch (LLFR-00218).

        Inputs:
            batch_tuple: the AnalysisElement of each element.
            unavailable_set: those that can't be used.
        Outputs: none.
        """
        row_list = [(element, element in unavailable_set)
                    for element in batch_tuple]
        shown_list = [
            self.batch_list.item(row_i).data(Qt.ItemDataRole.UserRole + 1)
            for row_i in range(self.batch_list.count())]
        if row_list == shown_list:
            return
        selected_list = [shown_list[row_i][0]
                         for row_i in selected_rows(self.batch_list)]
        is_longer_b = len(row_list) > len(shown_list)
        self.batch_list.blockSignals(True)
        self.batch_list.clear()
        for row_tuple in row_list:
            item = QListWidgetItem(batch_text(*row_tuple), self.batch_list)
            item.setData(HTML_ROLE_I, batch_text(*row_tuple, True))
            item.setData(Qt.ItemDataRole.UserRole + 1, row_tuple)
            item.setToolTip(row_tuple[0].manager_path_str)
            item.setSelected(row_tuple[0] in selected_list)
        self.batch_list.blockSignals(False)
        if is_longer_b:
            self.batch_list.scrollToBottom()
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


def batch_text(element: AnalysisElement, is_unavailable_b: bool,
               is_html_b: bool = False) -> str:
    """Describe an element of the analysis batch (LLFR-00218).

    Inputs:
        element: the element.
        is_unavailable_b: True when it can't be used (LLFR-00220,
            LLFR-00234).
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

    def ask_batch_to_save(self, path_str: str) -> str:
        """Ask for the file in which the batch is saved (LLFR-00223).

        Inputs:
            path_str: the file proposed, or "".
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_save_path("Save analysis batch", BATCH_FILTER_STR,
                                  path_str or DEFAULT_BATCH_NAME_STR)

    def ask_batch_to_open(self) -> str:
        """Ask for the analysis batch file to open (LLFR-00224).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open analysis batch", BATCH_FILTER_STR)

    def ask_unsaved_batch(self) -> str:
        """Ask what to do with the unsaved batch (LLFR-00226).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("analysis batch")
