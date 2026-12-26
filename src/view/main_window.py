"""The main window, with its three panels."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from view import theme
from view.analysis_panel import AnalysisPanel
from view.filtering_panel import FilteringPanel
from view.panel_splitter import PanelSplitter
from view.top_panel import TopPanel


class MainWindow(QMainWindow):
    """The window of the app.

    Attributes:
        top_panel, filtering_panel, analysis_panel: the three panels.
        may_close: a function without inputs that returns True when the
            window can close. The app sets it to the question about
            unsaved changes (LLFR-00011).
    """

    def __init__(self) -> None:
        """Create the window and place its panels.

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.may_close = None
        self.setWindowTitle("plat")
        self.setStyleSheet(theme.style_sheet())
        self.resize(theme.WINDOW_WIDTH_I, theme.WINDOW_HEIGHT_I)
        # LLFR-00137: the least height is what the panels need, so their
        # parts never overlap.
        self.setMinimumWidth(theme.WINDOW_MINIMUM_WIDTH_I)
        self.top_panel = TopPanel()
        self.filtering_panel = FilteringPanel()
        self.analysis_panel = AnalysisPanel()
        # LLFR-00002: the filtering panel on the left and the analysis
        # panel on the right, sharing the space below the top panel.
        self.side_splitter = PanelSplitter(Qt.Orientation.Horizontal)
        self.side_splitter.setHandleWidth(theme.PANEL_SPACING_I)
        self.side_splitter.setChildrenCollapsible(False)
        self.side_splitter.addWidget(self.filtering_panel)
        self.side_splitter.addWidget(self.analysis_panel)
        # LLFR-00170: Qt shares the width in proportion to these sizes.
        width_i = theme.WINDOW_WIDTH_I - 2 * theme.WINDOW_MARGIN_I
        filtering_width_i = width_i * theme.FILTERING_WIDTH_PERCENT_I // 100
        self.side_splitter.setSizes([filtering_width_i,
                                     width_i - filtering_width_i])
        # LLFR-00001: the top panel, across the window, above them.
        central_widget = QWidget()
        window_layout = QVBoxLayout(central_widget)
        window_layout.setContentsMargins(*[theme.WINDOW_MARGIN_I] * 4)
        window_layout.setSpacing(theme.PANEL_SPACING_I)
        window_layout.addWidget(self.top_panel)
        window_layout.addWidget(self.side_splitter, 1)
        self.setCentralWidget(central_widget)
        # LLFR-00190: without this, Qt gives the focus to the first button.
        self.setFocus()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Close the window unless the user cancels (LLFR-00011).

        Inputs:
            event: the event of Qt, ignored to keep the window open.
        Outputs: none.
        """
        if self.may_close is None or self.may_close():
            event.accept()
        else:
            event.ignore()
