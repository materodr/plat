"""The filtering panel, on the left of the main window."""

import html
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QWidget)

from model.filtering import FilterData, FilterResult
from model.session import FilterChoice, Session
from view import theme
from view.file_dialogs import (
    ENVELOPE_FILTER_STR, INDEX_FILTER_STR, FileDialogs)
from view.icon_button import small_icon_button
from view.model_list_window import ModelListWindow
from view.rich_text_delegate import HTML_ROLE_I, RichTextDelegate
from view.set_list import SetList
from view.side_panels import SidePanel
from view.widgets import (
    ElidedLabel, action_button, add_remove_menu, file_name_html, name_of,
    titled_label)

NO_NUMBER_STR = "–"
SET_FILTER_STR = "plat filter set (*.platfilter)"
# LLFR-00427: files saved while it was called filter batch.
OLD_EXTENSION_STR = ".platbatch"
OPEN_SET_FILTER_STR = "plat filter set (*.platfilter *.platbatch)"
DEFAULT_SET_NAME_STR = "filter_set.platfilter"
# LLFR-00126, LLFR-00137: the number of each block, with the name of its
# list in FilterResult and its description.
FOLDER_NUMBER_TUPLE = ("folder_list", "Models in the folder")
INDEX_NUMBER_TUPLE = ("both_list", "Models in both the folder and the index")
ENVELOPE_NUMBER_TUPLE = (
    "envelope_list", "Models passing the envelope filter")
CONFIGURATION_NUMBER_TUPLE = (
    "configuration_list", "Models passing the configuration filter")


class FilteringPanel(SidePanel):
    """The panel where the user chooses the models.

    connect_controller gives it the controller that its buttons call.

    Attributes:
        folder_button, index_button, envelope_button: choose the files.
        folder_label, index_label, envelope_label: their names.
        number_button_dict: from the name of each list of FilterResult to
            the button that shows its number.
        tick_list: one tick box for each configuration.
        add_button, remove_button, remove_all_button, save_set_button,
            open_set_button:
            the buttons of the filter set.
        filter_set_list: the elements of the filter set.
    """

    def __init__(self) -> None:
        """Create the parts, from top to bottom (LLFR-00132).

        Inputs: none.
        Outputs: none.
        """
        super().__init__("filtering_panel", "Filtering")
        self.controller = None
        self.shown_name_dict = {}
        self.panel_layout.setSpacing(theme.BLOCK_SPACING_I)
        self.number_button_dict = {}
        # LLFR-00176: icons without the pencil, with names in the tips.
        self.folder_button = small_icon_button(
            "open", "Model folder",
            "Choose the folder of the plant linear models",
            lambda: self.controller.choose_folder())
        self.index_button = small_icon_button(
            "index", "Index", "Choose the index of the models",
            lambda: self.controller.choose_index())
        self.envelope_button = small_icon_button(
            "envelope_filter", "Envelope filter",
            "Choose the envelope filter to apply",
            lambda: self.controller.choose_envelope_filter())
        self.folder_label = ElidedLabel()
        self.index_label = ElidedLabel()
        self.envelope_label = ElidedLabel()
        # LLFR-00137: one block for each filter, with its number.
        for button, label, number_tuple in (
                (self.folder_button, self.folder_label, FOLDER_NUMBER_TUPLE),
                (self.index_button, self.index_label, INDEX_NUMBER_TUPLE),
                (self.envelope_button, self.envelope_label,
                 ENVELOPE_NUMBER_TUPLE)):
            self.create_choice(button, label,
                               self.create_number(*number_tuple))
            self.add_line()
        self.create_ticks(self.create_number(*CONFIGURATION_NUMBER_TUPLE))
        self.add_line()
        self.create_set()

    def create_choice(self, button: QPushButton, label: ElidedLabel,
                      number_button: QPushButton) -> None:
        """Add a button, the name of what it chose and its number.

        Inputs:
            button: chooses the folder or a file.
            label: shows its name.
            number_button: its number of models (LLFR-00137).
        Outputs: none.
        """
        choice_layout = QHBoxLayout()
        choice_layout.addWidget(button)
        choice_layout.addWidget(label, 1)
        # LLFR-00166: the number ends where the button ends.
        choice_layout.addWidget(number_button, 0,
                                Qt.AlignmentFlag.AlignBottom)
        self.panel_layout.addLayout(choice_layout)

    def create_number(self, field_str: str, text_str: str) -> QPushButton:
        """Create the number of one block (LLFR-00137).

        Inputs:
            field_str: the name of its list in FilterResult.
            text_str: its description, which is its tip (LLFR-00163).
        Outputs: the button that shows it.
        """
        button = action_button(
            NO_NUMBER_STR,
            lambda: self.controller.show_models(field_str, text_str),
            "number_button")
        button.setToolTip(text_str)
        button.setAccessibleName(text_str)
        self.number_button_dict[field_str] = button
        return button

    def create_ticks(self, number_button: QPushButton) -> None:
        """Create the list of the tick boxes (LLFR-00121).

        Inputs:
            number_button: its number of models (LLFR-00137).
        Outputs: none.
        """
        title_layout = QHBoxLayout()
        title_layout.addWidget(titled_label("Configurations",
                                            "section_title"), 1)
        title_layout.addWidget(number_button, 0,
                               Qt.AlignmentFlag.AlignBottom)
        self.panel_layout.addLayout(title_layout)
        self.tick_list = QListWidget()
        self.tick_list.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection)
        # LLFR-00169: a low box, which scrolls when it is full.
        self.tick_list.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)
        self.tick_list.setMaximumHeight(theme.TICK_LIST_HEIGHT_I)
        self.tick_list.itemChanged.connect(self.tick_changed)
        self.panel_layout.addWidget(self.tick_list)

    def create_set(self) -> None:
        """Create the filter set, the last part (LLFR-00132).

        Inputs: none.
        Outputs: none.
        """
        self.panel_layout.addWidget(titled_label("Filter set",
                                                 "section_title"))
        self.add_button = small_icon_button(
            "add", "Add to set", "Add the current choices to the set",
            lambda: self.controller.add_to_set())
        self.remove_button = small_icon_button(
            "remove", "Remove", "Remove the selected elements of the set",
            self.remove_selected)
        self.remove_all_button = small_icon_button(
            "remove_all", "Remove all", "Remove all the elements of the set",
            lambda: self.controller.remove_all())
        # LLFR-00172: icons, so the row fits in a narrow panel.
        self.save_set_button = small_icon_button(
            "save", "Save set", "Save the filter set to a file",
            lambda: self.controller.save_set())
        self.open_set_button = small_icon_button(
            "open", "Open set", "Open a saved filter set",
            lambda: self.controller.open_set())
        button_layout = QHBoxLayout()
        for button in (self.add_button, self.remove_button,
                       self.remove_all_button, self.save_set_button,
                       self.open_set_button):
            button_layout.addWidget(button)
        button_layout.addStretch()
        self.panel_layout.addLayout(button_layout)
        self.filter_set_list = SetList()
        self.filter_set_list.setAccessibleName("Filter set")
        self.filter_set_list.elements_placed.connect(
            lambda position_list, row_i:
            self.filter_set_list.place_elements(
                self.controller.place_in_set, position_list, row_i))
        self.filter_set_list.itemSelectionChanged.connect(
            self.show_remove_button)
        self.show_remove_button()
        self.filter_set_list.setItemDelegate(
            RichTextDelegate(self.filter_set_list))
        add_remove_menu(self.filter_set_list, self.remove_selected,
                        lambda: self.controller.remove_all())
        self.panel_layout.addWidget(self.filter_set_list, 1)

    def remove_selected(self) -> None:
        """Remove the selected elements (LLFR-00143, LLFR-00283).

        Inputs: none.
        Outputs: none.
        """
        self.controller.remove_from_set(self.selected_positions())

    def selected_positions(self) -> list:
        """Return the selected elements of the set (LLFR-00143).

        Inputs: none.
        Outputs: their positions, from top to bottom.
        """
        return self.filter_set_list.selected_positions()

    def show_remove_button(self) -> None:
        """Enable the remove buttons (LLFR-00143, LLFR-00580).

        Inputs: none.
        Outputs: none.
        """
        self.remove_button.setEnabled(bool(self.selected_positions()))
        self.remove_all_button.setEnabled(
            self.filter_set_list.count() > 0)

    def connect_controller(self, controller) -> None:
        """Set what the buttons call (LLFR-00095).

        Inputs:
            controller: the FilteringController.
        Outputs: none.
        """
        self.controller = controller

    def tick_changed(self, item: QListWidgetItem) -> None:
        """Tell the controller that a tick box changed (LLFR-00125).

        Inputs:
            item: the tick box.
        Outputs: none.
        """
        self.controller.set_tick(
            item.data(Qt.ItemDataRole.UserRole),
            item.checkState() == Qt.CheckState.Checked)

    def show_choices(self, session: Session, filter_data: FilterData,
                     result: FilterResult) -> None:
        """Show the choices, the numbers and the filter set.

        Inputs:
            session: the current session.
            filter_data: what the files of its choices hold.
            result: the models behind each number.
        Outputs: none.
        """
        choice = session.choice
        # LLFR-00128: the names, with the whole path in the tip.
        for label, path_str, empty_str in (
                (self.folder_label, choice.folder_path_str,
                 "No model folder chosen"),
                (self.index_label, choice.index_path_str,
                 "No index chosen"),
                (self.envelope_label, choice.envelope_filter_path_str,
                 "No envelope filter chosen")):
            label.show_path(path_str, empty_str)
        for field_str, button in self.number_button_dict.items():
            model_list = getattr(result, field_str)
            button.setEnabled(model_list is not None)
            button.setText(NO_NUMBER_STR if model_list is None
                           else str(len(model_list)))
        self.show_ticks(filter_data, choice.ticked_name_tuple)
        # LLFR-00130: an element needs a folder, and a filter an index.
        self.add_button.setEnabled(choice.is_complete())
        self.show_set(session.filter_set_tuple)

    def show_ticks(self, filter_data: FilterData,
                   ticked_name_tuple: tuple) -> None:
        """Show one tick box for each configuration (LLFR-00122).

        Inputs:
            filter_data: holds the envelope filter.
            ticked_name_tuple: the names of the ticked configurations.
        Outputs: none.
        """
        self.tick_list.blockSignals(True)
        # The boxes stay while the filter is the same, so the list keeps
        # its position when the user ticks one.
        if filter_data.name_dict != self.shown_name_dict:
            self.shown_name_dict = filter_data.name_dict
            self.tick_list.clear()
            for configuration_tuple, name_str in (
                    filter_data.name_dict.items()):
                item = QListWidgetItem(
                    filter_data.envelope_filter.text_of(configuration_tuple),
                    self.tick_list)
                item.setData(Qt.ItemDataRole.UserRole, name_str)
                item.setToolTip(item.text())
        ticked_name_set = set(ticked_name_tuple)
        for row_i in range(self.tick_list.count()):
            item = self.tick_list.item(row_i)
            is_ticked_b = (item.data(Qt.ItemDataRole.UserRole)
                           in ticked_name_set)
            item.setCheckState(Qt.CheckState.Checked if is_ticked_b
                               else Qt.CheckState.Unchecked)
        self.tick_list.blockSignals(False)

    def show_set(self, filter_set_tuple: tuple) -> None:
        """Show the elements of the filter set (LLFR-00131).

        Inputs:
            filter_set_tuple: the FilterChoice of each element.
        Outputs: none.
        """
        text_list = [filter_set_text(choice) for choice in filter_set_tuple]
        shown_list = [self.filter_set_list.item(row_i).text()
                      for row_i in range(self.filter_set_list.count())]
        if text_list != shown_list:
            self.filter_set_list.clear()
            for text_str, choice in zip(text_list, filter_set_tuple):
                item = QListWidgetItem(text_str)
                item.setData(HTML_ROLE_I, filter_set_text(choice, True))
                self.filter_set_list.addItem(item)
            if len(text_list) > len(shown_list):
                self.filter_set_list.scrollToBottom()
            self.show_remove_button()


def filter_set_text(choice: FilterChoice, is_html_b: bool = False) -> str:
    """Describe an element of the filter set (LLFR-00131).

    Inputs:
        choice: the choices that the element holds.
        is_html_b: True for HTML with the names in blue (LLFR-00156).
    Outputs: its text, in one line for each choice.
    """
    show_name = file_name_html if is_html_b else str
    line_list = [f"Folder: {show_name(name_of(choice.folder_path_str))}"]
    if choice.index_path_str:
        line_list.append(f"Index: {show_name(name_of(choice.index_path_str))}")
    if choice.envelope_filter_path_str:
        name_str = name_of(choice.envelope_filter_path_str)
        ticks_str = ", ".join(choice.ticked_name_tuple) or "none"
        line_list += [
            f"Envelope filter: {show_name(name_str)}",
            f"Configurations: {html.escape(ticks_str)}"]
    return ("<br>" if is_html_b else "\n").join(line_list)


class FilteringView(FileDialogs):
    """The panel with its dialogs, as FilteringController needs them.

    Inputs:
        parent_widget: the main window.
        panel: its filtering panel.
    """

    def __init__(self, parent_widget: QWidget,
                 panel: FilteringPanel) -> None:
        """Keep the panel (LLFR-00125).

        Inputs:
            parent_widget, panel: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.show_choices = panel.show_choices

    def ask_model_folder(self) -> str:
        """Ask for the model folder (LLFR-00095).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_folder("Choose the folder of the plant linear models")

    def ask_index_to_use(self) -> str:
        """Ask for the index file (LLFR-00097).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the index", INDEX_FILTER_STR)

    def ask_filter_to_use(self) -> str:
        """Ask for the envelope filter file (LLFR-00116).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Choose the envelope filter",
                                  ENVELOPE_FILTER_STR)

    def ask_set_to_save(self, path_str: str) -> str:
        """Ask for the file in which the set is saved (LLFR-00133).

        Inputs:
            path_str: the file proposed, or "".
        Outputs: its path, or "" when the user cancels.
        """
        # LLFR-00426: an old file is saved as a new one beside it.
        start_str, extension_str = os.path.splitext(path_str)
        if extension_str == OLD_EXTENSION_STR:
            path_str = start_str + ".platfilter"
        return self.ask_save_path("Save filter set", SET_FILTER_STR,
                                  path_str or DEFAULT_SET_NAME_STR)

    def ask_set_to_open(self) -> str:
        """Ask for the filter set file to open (LLFR-00134).

        Inputs: none.
        Outputs: its path, or "" when the user cancels.
        """
        return self.ask_open_path("Open filter set", OPEN_SET_FILTER_STR)

    def ask_unsaved_set(self) -> str:
        """Ask what to do with the unsaved set (LLFR-00012).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("filter set")

    def show_models(self, title_str: str, section_list: list,
                    find_reasons=None) -> None:
        """Open a window that lists models (LLFR-00100).

        Inputs:
            title_str: the description of the number.
            section_list, find_reasons: see ModelListWindow.
        Outputs: none.
        """
        window = ModelListWindow(title_str, section_list,
                                 self.parent_widget, find_reasons)
        # LLFR-00167: it takes the place of the one with the old list.
        for old_window in self.parent_widget.findChildren(ModelListWindow):
            if (old_window is not window and old_window.isVisible()
                    and old_window.windowTitle() == title_str):
                window.setGeometry(old_window.geometry())
                old_window.close()
        window.show()
