"""The tab of the envelope images and their preview (HLFR-00257)."""

from PyQt6.QtCore import QEvent, QObject, QPoint, QSize, Qt
from PyQt6.QtGui import (
    QBrush, QColor, QKeyEvent, QPixmap, QResizeEvent)
from PyQt6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView,
    QLabel, QMenu, QSizePolicy, QStackedLayout, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget)

from model.envelope_filter import IMAGE_COUNT_I
from view import theme
from view.column_widths import change_widths, drag_widths, share
from view.side_panels import SidePanel
from view.widgets import titled_label

CHOOSE_STR = "Choose…"
PREVIEW_STR = "Preview"
HINT_TEXT_STR = (
    "Click a cell to choose a figure of MATLAB (.fig) and the variables of "
    "its axes. Click an image with the right mouse button to remove it. The "
    "preview and the documents show the points of the linear models, but the "
    "filter file keeps the figures without them.")
EMPTY_TEXT_STR = ("There is no configuration yet. Create them in the tab "
                  "Filter creation.")
# Each image has a column for its name and one for each variable.
COLUMNS_OF_IMAGE_I = 3
PREVIEW_COLUMN_I = 1 + IMAGE_COUNT_I * COLUMNS_OF_IMAGE_I


class ImagesTable(QTableWidget):
    """The table with a line for each configuration (HLFR-00260).

    Inputs:
        open_cell: a function of the row and the column that the user
            clicked.

    Attributes:
        has_own_widths_b: True once the user changed a width.
        width_list: the widths of the columns, which fill the table.
        drag_tuple: these widths when a drag began, with those of
            text_widths, or ().
    """

    def __init__(self, open_cell) -> None:
        """Create the empty table (HLFR-00260, LLFR-00823).

        Inputs:
            open_cell: see the class.
        Outputs: none.
        """
        title_list = ["Configuration"]
        for place_i in range(1, IMAGE_COUNT_I + 1):
            title_list += [f"Image {place_i}", f"X {place_i}", f"Y {place_i}"]
        super().__init__(0, PREVIEW_COLUMN_I + 1)
        self.open_cell = open_cell
        self.has_own_widths_b = False
        self.is_fitting_b = False
        self.width_list = []
        self.drag_tuple = ()
        self.setObjectName("custom_table")
        self.setAccessibleName("Envelope images")
        self.setHorizontalHeaderLabels([*title_list, ""])
        self.verticalHeader().hide()
        self.setShowGrid(False)
        self.setTabKeyNavigation(False)
        self.setWordWrap(False)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        for column_i in range(self.columnCount()):
            self.horizontalHeaderItem(column_i).setTextAlignment(
                Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        header = self.horizontalHeader()
        header.setHighlightSections(False)
        # LLFR-00851: the user drags the borders of the titles.
        # LLFR-00853: the style of the app draws the lines.
        header.setObjectName("divided_header")
        header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        header.setMinimumSectionSize(1)
        header.sectionResized.connect(self.share_drag)
        header.viewport().installEventFilter(self)
        # LLFR-00855: the columns always fit.
        self.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.cellClicked.connect(open_cell)

    def text_widths(self) -> tuple:
        """Measure the texts of the columns (LLFR-00855).

        Inputs: none.
        Outputs: a tuple (the smallest widths, which show the titles, and
            the widths that the texts need).
        """
        header = self.horizontalHeader()
        column_range = range(self.columnCount())
        least_list = [max(header.sectionSizeHint(column_i),
                          theme.IMAGE_COLUMN_MINIMUM_I)
                      for column_i in column_range]
        needed_list = [max(least_i, self.sizeHintForColumn(column_i))
                       for column_i, least_i in zip(column_range,
                                                    least_list)]
        # The button of the preview is always whole.
        least_list[PREVIEW_COLUMN_I] = needed_list[PREVIEW_COLUMN_I]
        return least_list, needed_list

    def set_widths(self, width_list: list) -> None:
        """Give the columns their widths (LLFR-00852, LLFR-00855).

        Inputs:
            width_list: the widths.
        Outputs: none.
        """
        self.width_list = width_list
        self.is_fitting_b = True
        for column_i, width_i in enumerate(width_list):
            self.setColumnWidth(column_i, width_i)
        self.is_fitting_b = False

    def share_drag(self, column_i: int, _, width_i: int) -> None:
        """Fit the other columns to the dragged one (LLFR-00855).

        Inputs:
            column_i: the column whose width the user changes.
            width_i: its new width; the old one before it isn't used.
        Outputs: none.
        """
        if self.is_fitting_b or not self.width_list:
            return
        self.has_own_widths_b = True
        if not self.drag_tuple:
            # Each move starts from here, so a drag back undoes itself.
            self.drag_tuple = (self.width_list, *self.text_widths())
        start_list, least_list, needed_list = self.drag_tuple
        self.set_widths(drag_widths(start_list, column_i, width_i,
                                    least_list, needed_list))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        """Notice the end of a drag in the header (LLFR-00855).

        Inputs:
            watched: the header.
            event: the event of Qt.
        Outputs: what Qt gives; no event is taken.
        """
        if event.type() in (QEvent.Type.MouseButtonPress,
                            QEvent.Type.MouseButtonRelease):
            self.drag_tuple = ()
        return super().eventFilter(watched, event)

    def fit_columns(self) -> None:
        """Make the columns fill the table exactly (LLFR-00852).

        Inputs: none.
        Outputs: none. The columns that the user changed keep their
            proportions as far as they fit.
        """
        room_i = self.viewport().width()
        least_list, needed_list = self.text_widths()
        if self.has_own_widths_b:
            width_list = share(room_i, self.width_list)
            missing_i = 0
            for place_i, least_i in enumerate(least_list):
                missing_i += max(least_i - width_list[place_i], 0)
                width_list[place_i] = max(least_i, width_list[place_i])
            change_widths(width_list, -missing_i, least_list, needed_list,
                          list(range(len(width_list))))
        else:
            width_list = list(least_list)
            change_widths(width_list, room_i - sum(width_list), least_list,
                          needed_list, list(range(PREVIEW_COLUMN_I)))
        if sum(width_list) > room_i:
            # A very narrow table: no column leaves it.
            width_list = share(max(room_i, 0), width_list)
        self.set_widths(width_list)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Fit the columns to the new width (LLFR-00852).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().resizeEvent(event)
        self.fit_columns()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """Open the current cell with the Enter key (LLFR-00823).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        if (event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
                and self.currentItem() is not None):
            self.open_cell(self.currentRow(), self.currentColumn())
        else:
            super().keyPressEvent(event)


class ImagesTab(QWidget):
    """Choose the images of each configuration (HLFR-00258).

    Inputs:
        window: the EnvelopeWindow, whose controller it uses.

    Attributes:
        images_table: the lines of the configurations.
        index_button, index_label: the index, as in the other tab.
        shown_list: the texts of the rows that the table has.
        configuration_list: the configuration of each row.
    """

    def __init__(self, window) -> None:
        """Create the tab without configurations (LLFR-00822).

        Inputs:
            window: see the class.
        Outputs: none.
        """
        super().__init__()
        self.window_widget = window
        self.shown_list = []
        self.configuration_list = []
        panel = SidePanel("window_panel", "Images of the configurations")
        # LLFR-00826: the variables of the axes are those of the index.
        self.index_button, self.index_label, index_layout = (
            window.create_index_row())
        self.images_table = ImagesTable(self.open_cell)
        self.images_table.customContextMenuRequested.connect(self.open_menu)
        self.empty_label = titled_label(EMPTY_TEXT_STR, "hint")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table_layout = QStackedLayout()
        self.table_layout.addWidget(self.empty_label)
        self.table_layout.addWidget(self.images_table)
        hint_label = titled_label(HINT_TEXT_STR, "hint")
        hint_label.setWordWrap(True)
        panel.panel_layout.addLayout(index_layout)
        panel.panel_layout.addLayout(self.table_layout, 1)
        panel.panel_layout.addWidget(hint_label)
        tab_layout = QVBoxLayout(self)
        tab_layout.setContentsMargins(0, 0, 0, 0)
        tab_layout.addWidget(panel)

    # What the user does

    def image_place(self, row_i: int, column_i: int) -> tuple:
        """Tell which image a cell belongs to (LLFR-00823).

        Inputs:
            row_i, column_i: the cell.
        Outputs: a tuple (configuration, place of the image, part), where
            the part is 0 for the name, 1 for x and 2 for y; or () for
            the other cells.
        """
        if not 0 < column_i < PREVIEW_COLUMN_I or row_i < 0:
            return ()
        return (self.configuration_list[row_i],
                *divmod(column_i - 1, COLUMNS_OF_IMAGE_I))

    def open_cell(self, row_i: int, column_i: int) -> None:
        """Do what the clicked cell is for (LLFR-00823).

        Inputs:
            row_i, column_i: the cell.
        Outputs: none. An empty cell does nothing.
        """
        window = self.window_widget
        if not self.images_table.item(row_i, column_i).text():
            return
        if column_i == PREVIEW_COLUMN_I:
            window.act(window.controller.preview_images,
                       self.configuration_list[row_i])
        elif column_i:
            configuration_tuple, place_i, part_i = self.image_place(
                row_i, column_i)
            if not part_i:
                window.act(window.controller.choose_image,
                           configuration_tuple, place_i)
            elif window.controller.can_choose_variable():
                self.open_variables(row_i, column_i)

    def open_variables(self, row_i: int, column_i: int) -> None:
        """Open the list of the variables of the index (LLFR-00823).

        Inputs:
            row_i, column_i: the cell of the variable.
        Outputs: none.
        """
        configuration_tuple, place_i, part_i = self.image_place(row_i,
                                                                column_i)
        controller = self.window_widget.controller
        menu = QMenu(self)
        chosen_str = self.images_table.item(row_i, column_i).text()
        for name_str in controller.index.variable_list:
            action = menu.addAction(name_str)
            action.setCheckable(True)
            action.setChecked(name_str == chosen_str)
            action.triggered.connect(
                lambda _, name_str=name_str: self.window_widget.act(
                    controller.set_image_variable, configuration_tuple,
                    place_i, part_i - 1, name_str))
        self.show_menu(menu, self.images_table.visualRect(
            self.images_table.model().index(row_i, column_i)).bottomLeft())

    def open_menu(self, position: QPoint) -> None:
        """Offer to remove the image under the mouse (LLFR-00825).

        Inputs:
            position: the place of the click in the table.
        Outputs: none. There is no menu where there is no image.
        """
        index = self.images_table.indexAt(position)
        place_tuple = self.image_place(index.row(), index.column())
        controller = self.window_widget.controller
        if not place_tuple:
            return
        configuration_tuple, place_i, _ = place_tuple
        if controller.envelope_filter.images_of(
                configuration_tuple)[place_i] is None:
            return
        menu = QMenu(self)
        menu.addAction("Remove the image").triggered.connect(
            lambda: self.window_widget.act(
                controller.remove_image, configuration_tuple, place_i))
        self.show_menu(menu, position)

    def show_menu(self, menu: QMenu, position: QPoint) -> None:
        """Show a menu over the table (LLFR-00825, LLFR-00826).

        Inputs:
            menu: the menu.
            position: its place in the table.
        Outputs: none. It returns when the menu closes.
        """
        menu.exec(self.images_table.viewport().mapToGlobal(position))
        menu.deleteLater()

    # What the tab shows

    def show_images(self, controller) -> None:
        """Show the images that the controller holds (LLFR-00823).

        Inputs:
            controller: the EnvelopeController.
        Outputs: none.
        """
        self.index_label.show_path(controller.index_path_str,
                                   "No index chosen")
        envelope_filter = controller.envelope_filter
        self.configuration_list = list(envelope_filter.limit_dict)
        row_list = [
            row_texts(envelope_filter.text_of(configuration_tuple),
                      envelope_filter.images_of(configuration_tuple))
            for configuration_tuple in self.configuration_list]
        self.table_layout.setCurrentIndex(int(bool(row_list)))
        if len(row_list) != len(self.shown_list):
            self.shown_list = []
            self.images_table.setRowCount(0)
            self.images_table.setRowCount(len(row_list))
        for row_i, text_list in enumerate(row_list):
            # Only the rows that changed, because there can be 2,000.
            if (row_i >= len(self.shown_list)
                    or text_list != self.shown_list[row_i]):
                self.show_row(row_i, text_list)
        self.shown_list = row_list
        self.images_table.fit_columns()

    def show_row(self, row_i: int, text_list: list) -> None:
        """Write the cells of a configuration (HLFR-00260).

        Inputs:
            row_i: its row.
            text_list: the texts of its cells.
        Outputs: none.
        """
        for column_i, text_str in enumerate(text_list):
            item = QTableWidgetItem(text_str)
            font = self.images_table.font()
            if column_i == 0:
                font.setBold(True)
            elif text_str != CHOOSE_STR:
                font.setUnderline(bool(text_str))
            # LLFR-00823: what can be clicked is blue, and what is still
            # to be chosen is pale.
            if column_i:
                item.setForeground(QBrush(QColor(
                    theme.HINT_COLOR_STR if text_str == CHOOSE_STR
                    else theme.LINK_COLOR_STR)))
            item.setFont(font)
            item.setToolTip("" if text_str == CHOOSE_STR else text_str)
            self.images_table.setItem(row_i, column_i, item)


def row_texts(name_str: str, image_tuple: tuple) -> list:
    """Write the line of a configuration (HLFR-00260, LLFR-00823).

    Inputs:
        name_str: the text of the configuration.
        image_tuple: its images, each an EnvelopeImage or None.
    Outputs: the texts of its cells. The variables of a missing image are
        empty, and so is the preview without images.
    """
    text_list = [name_str]
    for image in image_tuple:
        text_list += ([CHOOSE_STR, "", ""] if image is None else [
            image.name_str, *(variable_str or CHOOSE_STR for variable_str
                              in image.variable_tuple)])
    return [*text_list, PREVIEW_STR if any(image_tuple) else ""]


class ScaledPicture(QLabel):
    """A picture that fills its place without being deformed.

    Inputs:
        content_bytes: the content of a PNG file.
    """

    def __init__(self, content_bytes: bytes) -> None:
        """Keep the picture (LLFR-00839).

        Inputs:
            content_bytes: see the class.
        Outputs: none.
        """
        super().__init__()
        self.whole_pixmap = QPixmap()
        self.whole_pixmap.loadFromData(content_bytes)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(theme.PREVIEW_MINIMUM_I, theme.PREVIEW_MINIMUM_I)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,
                           QSizePolicy.Policy.Ignored)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """Fit the picture to its new place (LLFR-00839).

        Inputs:
            event: the event of Qt.
        Outputs: none.
        """
        super().resizeEvent(event)
        ratio_f = self.devicePixelRatioF()
        pixmap = self.whole_pixmap.scaled(
            QSize(round(self.width() * ratio_f),
                  round(self.height() * ratio_f)),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        pixmap.setDevicePixelRatio(ratio_f)
        self.setPixmap(pixmap)


class PreviewDialog(QDialog):
    """The images of a configuration with its linear models (HLFR-00261).

    Inputs:
        title_str: the title of the window.
        preview_list: the ImagePreview objects, from left to right.
        parent_widget: the envelope filter window.
    """

    def __init__(self, title_str: str, preview_list: list,
                 parent_widget: QWidget) -> None:
        """Place the images side by side (LLFR-00839).

        Inputs:
            title_str, preview_list, parent_widget: see the class.
        Outputs: none.
        """
        super().__init__(parent_widget)
        self.setWindowTitle(title_str)
        self.resize(theme.PREVIEW_WIDTH_TUPLE[len(preview_list) - 1],
                    theme.PREVIEW_HEIGHT_TUPLE[len(preview_list) - 1])
        self.text_list = []
        images_layout = QHBoxLayout()
        for preview in preview_list:
            image_layout = QVBoxLayout()
            name_label = titled_label(preview.name_str, "section_title")
            text_label = titled_label(preview.text_str, "hint")
            for label in (name_label, text_label):
                label.setTextFormat(Qt.TextFormat.PlainText)
                label.setWordWrap(True)
            self.text_list.append(preview.text_str)
            image_layout.addWidget(name_label)
            image_layout.addWidget(ScaledPicture(preview.content_bytes), 1)
            image_layout.addWidget(text_label)
            images_layout.addLayout(image_layout, 1)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        button_box.rejected.connect(self.reject)
        window_layout = QVBoxLayout(self)
        window_layout.addLayout(images_layout, 1)
        window_layout.addWidget(button_box)
