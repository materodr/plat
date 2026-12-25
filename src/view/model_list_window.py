"""The window that lists the models behind a number."""

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QPoint, Qt
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QHeaderView, QLabel, QLineEdit, QMenu,
    QMessageBox, QStackedLayout, QTabBar, QTableView, QVBoxLayout, QWidget)

from model.model_search import search_models
from view import theme

NO_MATCH_TEXT_STR = "No matching models"


class ModelTable(QAbstractTableModel):
    """Give the models to the table, which draws only the visible ones.

    Attributes:
        model_list: tuples (file name, relative path) (LLFR-00101).
    """

    def __init__(self, model_list: list) -> None:
        """Keep the models.

        Inputs:
            model_list: see the class (LLFR-00101).
        Outputs: none.
        """
        super().__init__()
        self.model_list = model_list

    def show_models(self, model_list: list) -> None:
        """Replace the models (LLFR-00104).

        Inputs:
            model_list: the models that match.
        Outputs: none.
        """
        self.beginResetModel()
        self.model_list = model_list
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Return the number of rows (LLFR-00101).

        Inputs:
            parent: not used by a table.
        Outputs: the number of models.
        """
        return 0 if parent.isValid() else len(self.model_list)

    def columnCount(self, parent: QModelIndex = QModelIndex()) -> int:
        """Return the number of columns (LLFR-00101).

        Inputs:
            parent: not used by a table.
        Outputs: 1.
        """
        return 0 if parent.isValid() else 1

    def data(self, index: QModelIndex, role_i: int = 0):
        """Return the text of a model (LLFR-00101, LLFR-00102).

        Inputs:
            index: the cell.
            role_i: what Qt asks for.
        Outputs: its relative path, which ends with its file name, or
            the file name alone without a path. It is also the tip.
        """
        if role_i in (Qt.ItemDataRole.DisplayRole,
                      Qt.ItemDataRole.ToolTipRole):
            name_str, path_str = self.model_list[index.row()]
            return path_str or name_str
        return None


class ModelListWindow(QDialog):
    """List models and search them.

    Inputs:
        title_str: the description of the number (LLFR-00100).
        section_list: tuples (text, models), one for each tab; the models
            are tuples (file name, relative path).
        parent_widget: the main window.
        find_reasons: a function of the file name of a model that lists
            why the envelope filter rejects it, or None.
    """

    def __init__(self, title_str: str, section_list: list,
                 parent_widget: QWidget, find_reasons=None) -> None:
        """Create the window with all the models of its first tab.

        Inputs:
            title_str, section_list, parent_widget, find_reasons: see
                the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.setWindowTitle(title_str)
        self.resize(theme.MODEL_LIST_WIDTH_I, theme.MODEL_LIST_HEIGHT_I)
        self.section_list = section_list
        self.find_reasons = find_reasons
        # LLFR-00127, LLFR-00160: one tab for each list; a
        # single list needs none.
        self.tab_bar = QTabBar()
        self.tab_bar.setExpanding(False)
        self.tab_bar.setDrawBase(False)
        for text_str, model_list in section_list:
            self.tab_bar.addTab(f"{text_str} ({len(model_list)})")
        self.tab_bar.setVisible(len(section_list) > 1)
        self.tab_bar.currentChanged.connect(
            lambda _: self.search(self.search_box.text()))
        self.model_table = ModelTable(section_list[0][1])
        self.table_view = QTableView()
        self.table_view.setModel(self.model_table)
        self.table_view.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table_view.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        # LLFR-00159: the menu of the right button.
        self.table_view.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu)
        self.table_view.customContextMenuRequested.connect(self.open_menu)
        self.table_view.verticalHeader().hide()
        self.table_view.horizontalHeader().hide()
        self.table_view.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table_view.setShowGrid(False)
        self.table_view.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        # LLFR-00106: it takes the place of the table.
        self.no_match_label = QLabel(NO_MATCH_TEXT_STR)
        self.no_match_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stacked_layout = QStackedLayout()
        self.stacked_layout.addWidget(self.table_view)
        self.stacked_layout.addWidget(self.no_match_label)
        # LLFR-00103: the search box, directly below the list.
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search the models")
        self.search_box.setClearButtonEnabled(True)
        self.search_box.textChanged.connect(self.search)
        window_layout = QVBoxLayout(self)
        window_layout.addWidget(self.tab_bar)
        window_layout.addLayout(self.stacked_layout, 1)
        window_layout.addWidget(self.search_box)
        self.search_box.setFocus()

    def search(self, typed_str: str) -> None:
        """Show only the models of the tab that match (LLFR-00104).

        Inputs:
            typed_str: the text of the search box.
        Outputs: none.
        """
        model_list = self.section_list[self.tab_bar.currentIndex()][1]
        found_list = search_models(model_list, typed_str)
        self.model_table.show_models(found_list)
        has_no_match_b = not found_list and bool(typed_str.strip())
        self.stacked_layout.setCurrentIndex(int(has_no_match_b))

    def open_menu(self, position: QPoint) -> None:
        """Open the menu of the line under the mouse (LLFR-00159).

        Inputs:
            position: the place of the click in the table.
        Outputs: none.
        """
        index = self.table_view.indexAt(position)
        if index.isValid():
            name_str = self.model_table.model_list[index.row()][0]
            self.create_menu(name_str).popup(
                self.table_view.viewport().mapToGlobal(position))

    def create_menu(self, name_str: str) -> QMenu:
        """Create the menu of a model (LLFR-00159, LLFR-00161).

        Inputs:
            name_str: the file name of the model.
        Outputs: the menu, with the reason only for a rejected model.
        """
        menu = QMenu(self)
        menu.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        menu.addAction("Copy name", lambda:
                       QGuiApplication.clipboard().setText(name_str))
        reason_list = self.find_reasons(name_str) if self.find_reasons else []
        if reason_list:
            menu.addAction("Why was it rejected?", lambda:
                           self.show_reasons(name_str, reason_list))
        return menu

    def show_reasons(self, name_str: str, reason_list: list) -> None:
        """Show why a model was rejected (LLFR-00162).

        Inputs:
            name_str: the file name of the model.
            reason_list: the sentences to show.
        Outputs: none.
        """
        message_box = QMessageBox(self)
        message_box.setIcon(QMessageBox.Icon.Information)
        message_box.setWindowTitle("Rejected model")
        message_box.setTextFormat(Qt.TextFormat.PlainText)
        message_box.setText(f"The envelope filter rejected {name_str}.")
        message_box.setInformativeText("\n".join(reason_list))
        message_box.exec()
