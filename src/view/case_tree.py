"""The list of the cases, painted with their states."""

import os

from PyQt6.QtCore import (
    QEvent, QItemSelectionModel, QModelIndex, QPoint, QRect, Qt)
from PyQt6.QtGui import QBrush, QColor, QPainter
from PyQt6.QtWidgets import (
    QAbstractItemView, QHeaderView, QStyleOptionViewItem, QTreeWidget,
    QTreeWidgetItem)

from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR, Case,
    CaseProgress)
from view import theme
from view.widgets import name_of

# How a disabled case looks, whatever its state is (LLFR-00396).
DISABLED_STR = "disabled"
# LLFR-00277: the color of each state, and how the tip describes it.
STATE_COLOR_DICT = {WAITING_STR: theme.WAITING_COLOR_STR,
                    RUNNING_STR: theme.WAITING_COLOR_STR,
                    DONE_STR: theme.DONE_COLOR_STR,
                    FAILED_STR: theme.FAILED_COLOR_STR,
                    DISABLED_STR: theme.DISABLED_CASE_COLOR_STR}
STATE_TEXT_DICT = {WAITING_STR: "Waiting for the execution",
                   RUNNING_STR: "Creating the SISO matrix",
                   DONE_STR: "Done", FAILED_STR: "Failed",
                   DISABLED_STR: "Disabled: the execution skips it"}
ALL_MODELS_STR = "all the models"
CHECK_STR = "✓"
RUNNING_MARK_STR = "..."
# LLFR-00285: the titles of the columns.
COLUMN_TUPLE = ("Case", "Linear models", "SISO matrix", "PNG")
MATRIX_COLUMN_I = 2
UNKNOWN_NUMBER_STR = "–"


class CaseTree(QTreeWidget):
    """One row for each case, with its analyses below it.

    Attributes:
        progress_dict: the CaseProgress of each Case that is shown.
        disabled_tuple: those that are disabled.
    """

    def __init__(self) -> None:
        """Create the empty list (LLFR-00265).

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.progress_dict = {}
        self.disabled_tuple = ()
        self.setHeaderLabels(COLUMN_TUPLE)
        header = self.header()
        header.setStretchLastSection(False)
        header.setSectionsMovable(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column_i in range(1, len(COLUMN_TUPLE)):
            self.headerItem().setTextAlignment(
                column_i, Qt.AlignmentFlag.AlignCenter)
        self.setIndentation(theme.TREE_INDENTATION_I)
        self.setUniformRowHeights(True)
        self.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.ExtendedSelection)
        # A double click would close a case by accident.
        self.setExpandsOnDoubleClick(False)
        # LLFR-00282: the whole case changes its look.
        self.itemSelectionChanged.connect(self.viewport().update)
        self.setMinimumHeight(theme.LIST_MINIMUM_HEIGHT_I)

    def show_cases(self, progress_dict: dict, model_count_dict: dict,
                   saves_plots_b: bool, disabled_tuple: tuple) -> None:
        """Show the cases and their progress (LLFR-00277).

        Inputs:
            progress_dict: the CaseProgress of each Case, in their order.
            model_count_dict: the number of linear models of each Case, or
                None.
            saves_plots_b: True when the PNG files are created
                (LLFR-00390).
            disabled_tuple: the cases that the execution skips.
        Outputs: none. What the user closed or selected stays so.
        """
        old_list = list(self.progress_dict)
        is_same_b = list(progress_dict) == old_list
        if not is_same_b:
            closed_set = {case for row_i, case
                          in enumerate(old_list)
                          if not self.topLevelItem(row_i).isExpanded()}
            selected_set = {old_list[row_i]
                            for row_i in self.selected_positions()}
            scroll_i = self.verticalScrollBar().value()
            self.blockSignals(True)
            self.clear()
            self.addTopLevelItems([case_item(case)
                                   for case in progress_dict])
            for row_i, case in enumerate(progress_dict):
                item = self.topLevelItem(row_i)
                item.setExpanded(case not in closed_set)
                item.setSelected(case in selected_set)
            self.blockSignals(False)
            self.verticalScrollBar().setValue(scroll_i)
        self.progress_dict = progress_dict
        self.disabled_tuple = disabled_tuple
        for row_i, (case, progress) in enumerate(
                progress_dict.items()):
            item = self.topLevelItem(row_i)
            is_disabled_b = case in disabled_tuple
            look_str = DISABLED_STR if is_disabled_b else progress.state_str
            item.setData(0, Qt.ItemDataRole.UserRole, look_str)
            item.setToolTip(0, case_tip(case, progress, look_str))
            text_brush = QBrush(QColor(
                theme.HINT_COLOR_STR if is_disabled_b
                else theme.TEXT_COLOR_STR))
            for line in (item, *(item.child(child_i) for child_i
                                 in range(item.childCount()))):
                for column_i in range(len(COLUMN_TUPLE)):
                    line.setForeground(column_i, text_brush)
            # LLFR-00333, LLFR-00334: what the manager gets.
            count_i = model_count_dict.get(case)
            item.setText(1, UNKNOWN_NUMBER_STR if count_i is None
                         else str(count_i))
            item.setToolTip(MATRIX_COLUMN_I,
                            "\n".join(progress.matrix_path_tuple))
            # LLFR-00286: only the line of the case has them.
            for column_i, is_created_b in enumerate(
                    (progress.has_matrix_b, progress.has_plots_b),
                    MATRIX_COLUMN_I):
                item.setText(column_i, CHECK_STR if is_created_b else "")
            if progress.state_str == RUNNING_STR:
                # LLFR-00332: what is being created.
                if not progress.has_matrix_b:
                    item.setText(MATRIX_COLUMN_I, RUNNING_MARK_STR)
                elif saves_plots_b and not progress.has_plots_b:
                    item.setText(MATRIX_COLUMN_I + 1, RUNNING_MARK_STR)
        if len(progress_dict) > len(old_list):
            # LLFR-00266: the new ones are at the end.
            self.scrollToBottom()
        self.viewport().update()

    def selected_positions(self) -> list:
        """Return the selected cases (LLFR-00281, LLFR-00282).

        Inputs: none.
        Outputs: their positions, from top to bottom.
        """
        return sorted({
            self.indexOfTopLevelItem(item.parent() or item)
            for item in self.selectedItems()})

    def disabled_positions(self) -> list:
        """Return the disabled cases (LLFR-00395).

        Inputs: none.
        Outputs: their positions, from top to bottom.
        """
        return [row_i for row_i, case in enumerate(self.progress_dict)
                if case in self.disabled_tuple]

    def selectionCommand(self, index: QModelIndex, event: QEvent = None
                         ) -> QItemSelectionModel.SelectionFlag:
        """Keep the selection on a right click over it (LLFR-00284).

        Inputs:
            index: the line under the mouse or that the keys reach.
            event: the event of Qt, or None.
        Outputs: what Qt does with the selection.
        """
        if (event is not None
                and event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.RightButton
                and self.is_block_selected(self.itemFromIndex(index))):
            return QItemSelectionModel.SelectionFlag.NoUpdate
        return super().selectionCommand(index, event)

    def is_block_selected(self, item: QTreeWidgetItem) -> bool:
        """Tell whether the case of a line is selected.

        Inputs:
            item: any line, or None (LLFR-00282).
        Outputs: True when it or one of its analyses is selected.
        """
        if item is None:
            return False
        top_item = item.parent() or item
        return top_item.isSelected() or any(
            top_item.child(row_i).isSelected()
            for row_i in range(top_item.childCount()))

    def drawRow(self, painter: QPainter, option: QStyleOptionViewItem,
                index: QModelIndex) -> None:
        """Paint the state behind the whole row (LLFR-00277).

        Inputs:
            painter: the painter of Qt.
            option: the place of the row.
            index: a case or one of its analyses.
        Outputs: none.
        """
        item = self.itemFromIndex(index)
        color = QColor(STATE_COLOR_DICT[
            (item.parent() or item).data(0, Qt.ItemDataRole.UserRole)])
        is_selected_b = self.is_block_selected(item)
        if is_selected_b:
            color = color.darker(theme.SELECTED_DARKNESS_I)
        # A white line separates each case from the one above.
        top_i = int(not index.parent().isValid() and index.row() > 0)
        row_rect = option.rect.adjusted(0, top_i, 0, 0)
        painter.fillRect(row_rect, color)
        if is_selected_b:
            # LLFR-00282: the color of the state stays visible.
            row_rect.setWidth(theme.SELECTED_BAR_WIDTH_I)
            painter.fillRect(row_rect, QColor(theme.FOCUS_COLOR_STR))
        super().drawRow(painter, option, index)

    def drawBranches(self, painter: QPainter, rect: QRect,
                     index: QModelIndex) -> None:
        """Join each analysis to its case (LLFR-00265).

        Inputs:
            painter: the painter of Qt.
            rect: the space before the text of the row.
            index: the row.
        Outputs: none.
        """
        if not index.parent().isValid():
            super().drawBranches(painter, rect, index)
            return
        line_x_i = rect.left() + self.indentation() // 2
        middle_y_i = rect.center().y()
        is_last_b = index.row() == index.model().rowCount(index.parent()) - 1
        painter.save()
        painter.setPen(QColor(theme.HINT_COLOR_STR))
        painter.drawLine(line_x_i, rect.top(), line_x_i,
                         middle_y_i if is_last_b else rect.bottom())
        painter.drawLine(QPoint(line_x_i, middle_y_i),
                         QPoint(rect.right() - 2, middle_y_i))
        painter.restore()


def case_item(case: Case) -> QTreeWidgetItem:
    """Create the rows of a case (LLFR-00265).

    Inputs:
        case: the case.
    Outputs: its row, which holds one row for each analysis.
    """
    item = QTreeWidgetItem([case_text(case)])
    for column_i in range(1, len(COLUMN_TUPLE)):
        item.setTextAlignment(column_i, Qt.AlignmentFlag.AlignCenter)
    # The manager is named only when it tells two analyses apart.
    has_managers_b = len({element.manager_path_str for element
                          in case.analysis_tuple}) > 1
    for element in case.analysis_tuple:
        text_list = [element.siso_name_str, element.analysis_name_str]
        if has_managers_b:
            text_list.insert(0, base_name(element.manager_path_str))
        child_item = QTreeWidgetItem(item, [", ".join(text_list)])
        child_item.setToolTip(
            0, f"{', '.join(text_list)}\n{element.manager_path_str}")
    return item


def base_name(path_str: str) -> str:
    """Return the name of a file without its extension (LLFR-00269).

    Inputs:
        path_str: its path.
    Outputs: the name.
    """
    return os.path.splitext(name_of(path_str))[0]


def case_text(case: Case) -> str:
    """Describe the models of a case (LLFR-00269).

    Inputs:
        case: the case.
    Outputs: the names of its folder, index and envelope filter and its
        configuration, in one line.
    """
    choice = case.choice
    text_list = [name_of(choice.folder_path_str)]
    text_list += [base_name(path_str) for path_str in (
        choice.index_path_str, choice.envelope_filter_path_str) if path_str]
    # LLFR-00264: without a filter there are no configurations.
    text_list += (choice.ticked_name_tuple
                  if choice.envelope_filter_path_str else [ALL_MODELS_STR])
    return ", ".join(text_list)


def case_tip(case: Case, progress: CaseProgress, look_str: str) -> str:
    """Write the tip of a case (LLFR-00269).

    Inputs:
        case: the case.
        progress: how its execution goes.
        look_str: its state, or DISABLED_STR.
    Outputs: its state, with the reason of a failure (LLFR-00329), its
        text and the paths of its files.
    """
    choice = case.choice
    state_str = STATE_TEXT_DICT[look_str]
    if look_str == DISABLED_STR:
        pass
    elif progress.problem_str:
        state_str += f": {progress.problem_str}"
    elif progress.is_reused_b:
        state_str += ", with a saved SISO matrix"
    return "\n".join([state_str, case_text(case)] + [
        path_str for path_str in (
            choice.folder_path_str, choice.index_path_str,
            choice.envelope_filter_path_str) if path_str])
