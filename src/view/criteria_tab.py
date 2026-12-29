"""The tab of the criteria definition (HLFR-00185)."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QFocusEvent, QWheelEvent
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QHBoxLayout, QTableWidgetItem, QWidget)

from model.criteria import RESULT_TUPLE, limit_text
from view import theme
from view.analysis_lists import AnalysisList
from view.creation_window import show_texts
from view.icon_button import add_button, small_icon_button
from view.row_table import DropTable, RowBox
from view.side_panels import SidePanel
from view.widgets import titled_label

NAN_TIP_STR = ("The result of a KPI that doesn't exist, such as the "
               "overshoot of an unstable response")
INFINITE_TIP_STR = ("The result of an infinite value, such as the margin of "
                    "a curve that never reaches it")
SKIP_TIP_STR = ("Tick it to leave the criteria out: the KPI then has no "
                "color and doesn't count for its curve or linear model")
# LLFR-00608: the title of each table, its signs and what they mean.
TABLE_TUPLE = (
    ("Greater is better", "\u2265", "<",
     "The values greater than or equal to this one are green",
     "The values less than this one are red"),
    ("Lower is better", "\u2264", ">",
     "The values less than or equal to this one are green",
     "The values greater than this one are red"))
COLOR_TEXT_STR = (
    "Satisfactory results are green, unacceptable ones are red and those in "
    "between, which are acceptable, are yellow. A margin counts without its "
    "sign, and is always red when the closed loop is unstable.")
# The columns with the values and with the results.
LIMIT_COLUMN_TUPLE = (1, 2)
RESULT_COLUMN_TUPLE = (3, 4)
SKIP_COLUMN_I = 5


class LimitBox(RowBox):
    """The box of a value of a KPI.

    Inputs:
        row_i, column_i: see RowBox.
        key: the analysis, as CustomAnalysisController knows it.
        kpi_str: the KPI.
    """

    def __init__(self, row_i: int, column_i: int, key, kpi_str: str) -> None:
        """Create an empty box (LLFR-00610).

        Inputs:
            row_i, column_i, key, kpi_str: see the class.
        Outputs: none.
        """
        super().__init__(row_i, column_i)
        self.key = key
        self.kpi_str = kpi_str


class ResultMenu(QComboBox):
    """The choice of the result of a NaN or of an infinite value.

    Inputs:
        entered: a function without inputs, called when the menu receives
            the focus.
    """

    def __init__(self, entered) -> None:
        """Create the menu with the three results (HLFR-00191, LLFR-00613).

        Inputs:
            entered: see the class.
        Outputs: none.
        """
        super().__init__()
        self.entered = entered
        for result_str in RESULT_TUPLE:
            self.addItem(result_str.capitalize(), result_str)
        self.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)

    def focusInEvent(self, event: QFocusEvent) -> None:
        """Tell that the user is in the menu (LLFR-00607).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().focusInEvent(event)
        self.entered()

    def wheelEvent(self, event: QWheelEvent) -> None:
        """Let the wheel scroll the table (LLFR-00613).

        Inputs:
            event: the event of Qt.
        Outputs: none. A choice never changes by accident.
        """
        event.ignore()


class CriteriaTab(QWidget):
    """Set the criteria of the KPIs (HLFR-00187).

    Inputs:
        window: the CustomAnalysisWindow, whose controller it uses.

    Attributes:
        analysis_list: the analyses without criteria.
        table_list: the tables of HLFR-00189, in their order.
        key_list: for each table, the analysis of each of its rows.
        add_button, remove_button: change the criteria.
    """

    def __init__(self, window) -> None:
        """Create the tab without criteria (LLFR-00604, LLFR-00606).

        Inputs:
            window: see the class.
        Outputs: none.
        """
        super().__init__()
        self.window_widget = window
        self.table_list = []
        self.key_list = [[], []]
        self.shown_list = None
        tab_layout = QHBoxLayout(self)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.setSpacing(theme.PANEL_SPACING_I)
        tab_layout.addWidget(self.create_analyses_panel(), 1)
        tab_layout.addWidget(self.create_tables_panel(), 3)

    def create_analyses_panel(self) -> QWidget:
        """Create the list of the analyses to add (LLFR-00604, LLFR-00605).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Analyses")
        self.analysis_list = AnalysisList()
        self.analysis_list.setAccessibleName("Analyses without criteria")
        self.analysis_list.setToolTip(
            "Drag an analysis to a table, double-click it or press Enter.")
        self.analysis_list.setWordWrap(True)
        self.analysis_list.analyses_chosen.connect(
            lambda: self.window_widget.act(self.add_selected))
        self.analysis_list.itemSelectionChanged.connect(self.show_buttons)
        self.add_button = add_button(
            "Add its criteria",
            lambda: self.window_widget.act(self.add_selected))
        panel.panel_layout.addWidget(self.analysis_list, 1)
        panel.panel_layout.addWidget(self.add_button)
        return panel

    def create_tables_panel(self) -> QWidget:
        """Create the two tables (HLFR-00189, LLFR-00608).

        Inputs: none.
        Outputs: the panel.
        """
        panel = SidePanel("window_panel", "Criteria")
        for (title_str, good_str, bad_str, good_tip_str,
             bad_tip_str) in TABLE_TUPLE:
            table = DropTable(
                self.analysis_list, title_str,
                ("KPI", f"Satisfactory {good_str}",
                 f"Unacceptable {bad_str}", "NaN", "Inf", "Skip"),
                ("The KPIs of each analysis", good_tip_str, bad_tip_str,
                 NAN_TIP_STR, INFINITE_TIP_STR, SKIP_TIP_STR))
            table.set_column_widths({
                **dict.fromkeys(
                    (*LIMIT_COLUMN_TUPLE, *RESULT_COLUMN_TUPLE),
                    theme.CRITERIA_COLUMN_WIDTH_I),
                SKIP_COLUMN_I: theme.SKIP_COLUMN_WIDTH_I})
            table.analyses_dropped.connect(
                lambda: self.window_widget.act(self.add_selected))
            table.itemSelectionChanged.connect(self.show_buttons)
            self.table_list.append(table)
            panel.panel_layout.addWidget(titled_label(title_str,
                                                      "section_title"))
            panel.panel_layout.addWidget(table, 1)
        color_label = titled_label(COLOR_TEXT_STR, "hint")
        color_label.setWordWrap(True)
        self.remove_button = small_icon_button(
            "remove", "Remove",
            "Remove the criteria of the selected analyses",
            lambda: self.window_widget.act(self.remove_selected))
        panel.panel_layout.addWidget(color_label)
        panel.panel_layout.addWidget(self.remove_button, 0,
                                     Qt.AlignmentFlag.AlignLeft)
        return panel

    # What the user does

    def add_selected(self) -> None:
        """Add the criteria of the selected analyses (LLFR-00605).

        Inputs: none.
        Outputs: none. The user can write the first new value.
        """
        controller = self.window_widget.controller
        available_list = controller.available_criteria()
        key_list = [available_list[index.row()][0] for index in sorted(
            self.analysis_list.selectedIndexes(),
            key=lambda index: index.row())]
        controller.add_criteria(key_list)
        for box in self.boxes():
            if box.key in key_list:
                box.setFocus()
                break

    def remove_selected(self) -> None:
        """Remove the criteria of the selected rows (LLFR-00607).

        Inputs: none.
        Outputs: none.
        """
        self.window_widget.controller.remove_criteria(self.selected_keys())

    def leave_box(self, box: LimitBox) -> None:
        """Give the text of a box to the controller (LLFR-00609).

        Inputs:
            box: the box that the user leaves.
        Outputs: none. The box then shows what the controller holds.
        """
        text_str = box.text()
        if text_str == box.shown_text_str:
            return
        # A message takes the focus, and Qt would call this again.
        box.show_text(box.shown_text_str)
        self.window_widget.controller.set_limit(
            box.key, box.kpi_str, LIMIT_COLUMN_TUPLE.index(box.column_i),
            text_str)

    # What the tab shows

    def boxes(self) -> list:
        """List the boxes of the values (LLFR-00610).

        Inputs: none.
        Outputs: the LimitBox objects, from top to bottom.
        """
        return [table.cellWidget(row_i, column_i)
                for table in self.table_list
                for row_i in range(table.rowCount())
                for column_i in LIMIT_COLUMN_TUPLE
                if table.cellWidget(row_i, column_i) is not None]

    def selected_keys(self) -> list:
        """List the analyses with a selected row (LLFR-00607).

        Inputs: none.
        Outputs: their keys, each once.
        """
        return list(dict.fromkeys(
            key_list[row_i]
            for table, key_list in zip(self.table_list, self.key_list)
            for row_i in table.selected_rows()))

    def show_criteria(self, controller) -> None:
        """Show what the controller holds (LLFR-00604, LLFR-00606).

        Inputs:
            controller: the CustomAnalysisController.
        Outputs: none.
        """
        show_texts(self.analysis_list, [
            name_str for _, name_str in controller.available_criteria()])
        shown_list = [
            (key, name_str, controller.criteria_dict[key])
            for key, name_str in controller.named_analyses()
            if key in controller.criteria_dict]
        # The boxes stay while the rows are the same, so the user can go
        # from one to the next with the Tab key.
        row_list = [(key, name_str) for key, name_str, _ in shown_list]
        if row_list != self.shown_list:
            self.shown_list = row_list
            for table_i in range(len(self.table_list)):
                self.create_rows(table_i, [
                    shown_tuple for shown_tuple in shown_list
                    if shown_tuple[2][0].is_greater_better()
                    == (table_i == 0)])
        criterion_dict = {
            (key, criterion.kpi_str): criterion
            for key, _, criterion_tuple in shown_list
            for criterion in criterion_tuple}
        for box in self.boxes():
            criterion = criterion_dict[(box.key, box.kpi_str)]
            box.show_text(limit_text(
                (criterion.satisfactory_f, criterion.unacceptable_f)[
                    LIMIT_COLUMN_TUPLE.index(box.column_i)]))
            table = self.table_list[int(not criterion.is_greater_better())]
            for column_i, result_str in zip(RESULT_COLUMN_TUPLE, (
                    criterion.nan_result_str,
                    criterion.infinite_result_str)):
                table.cellWidget(box.row_i, column_i).setCurrentIndex(
                    RESULT_TUPLE.index(result_str))
            # LLFR-00639: the values stay, grey and locked.
            table.cellWidget(box.row_i, SKIP_COLUMN_I).setChecked(
                criterion.is_skipped_b)
            table.item(box.row_i, 0).setForeground(QBrush(QColor(
                theme.HINT_COLOR_STR if criterion.is_skipped_b
                else theme.TEXT_COLOR_STR)))
            for column_i in (*LIMIT_COLUMN_TUPLE, *RESULT_COLUMN_TUPLE):
                table.cellWidget(box.row_i, column_i).setEnabled(
                    not criterion.is_skipped_b)
        self.show_buttons()

    def create_rows(self, table_i: int, shown_list: list) -> None:
        """Create the rows of a table (LLFR-00606).

        Inputs:
            table_i: its position.
            shown_list: tuples (key, name, Criterion objects) of its
                analyses.
        Outputs: none.
        """
        table = self.table_list[table_i]
        table.clearSpans()
        table.setRowCount(0)
        self.key_list[table_i] = []
        for key, name_str, criterion_tuple in shown_list:
            name_item = QTableWidgetItem(name_str)
            name_font = table.font()
            name_font.setBold(True)
            name_item.setFont(name_font)
            row_i = table.rowCount()
            table.insertRow(row_i)
            table.setItem(row_i, 0, name_item)
            table.setSpan(row_i, 0, 1, table.columnCount())
            for criterion in criterion_tuple:
                self.create_kpi_row(table, table.rowCount(), key, name_str,
                                    criterion.kpi_str)
            self.key_list[table_i] += [key] * (len(criterion_tuple) + 1)
        table.resizeRowsToContents()

    def create_kpi_row(self, table: DropTable, row_i: int, key,
                       name_str: str, kpi_str: str) -> None:
        """Create the row of a KPI (LLFR-00606, LLFR-00608).

        Inputs:
            table: its table.
            row_i: its position.
            key, name_str: its analysis.
            kpi_str: its name.
        Outputs: none.
        """
        table.insertRow(row_i)
        # The space puts the KPI below the name of its analysis.
        table.setItem(row_i, 0, QTableWidgetItem("    " + kpi_str))
        for column_i in range(1, table.columnCount()):
            if column_i in LIMIT_COLUMN_TUPLE:
                widget = LimitBox(row_i, column_i, key, kpi_str)
                widget.editingFinished.connect(
                    lambda box=widget: self.leave_box(box))
                widget.entered.connect(lambda: table.selectRow(row_i))
            elif column_i == SKIP_COLUMN_I:
                widget = QCheckBox()
                # The place and the look of those of the limits table.
                widget.setObjectName("row_filter")
                widget.clicked.connect(
                    lambda is_skipped_b: self.window_widget.act(
                        self.window_widget.controller.set_skipped, key,
                        kpi_str, is_skipped_b))
            else:
                widget = ResultMenu(lambda: table.selectRow(row_i))
                widget.activated.connect(
                    lambda place_i, side_i=column_i - RESULT_COLUMN_TUPLE[0]:
                    self.window_widget.act(
                        self.window_widget.controller.set_result, key,
                        kpi_str, side_i, RESULT_TUPLE[place_i]))
            title_str = table.horizontalHeaderItem(column_i).text()
            widget.setAccessibleName(f"{title_str}, {name_str}, {kpi_str}")
            table.setCellWidget(row_i, column_i, widget)

    def show_buttons(self) -> None:
        """Enable the buttons that have something to do (LLFR-00607).

        Inputs: none.
        Outputs: none.
        """
        self.add_button.setEnabled(bool(self.analysis_list.selectedItems()))
        self.remove_button.setEnabled(bool(self.selected_keys()))
