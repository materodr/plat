"""The main window, with its three panels."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QMainWindow, QSplitter, QVBoxLayout, QWidget

from view import theme
from view.side_panels import AnalysisPanel, FilteringPanel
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
        self.setMinimumSize(theme.WINDOW_MINIMUM_WIDTH_I,
                            theme.WINDOW_MINIMUM_HEIGHT_I)
        self.top_panel = TopPanel()
        self.filtering_panel = FilteringPanel()
        self.analysis_panel = AnalysisPanel()
        # LLFR-00002: the filtering panel on the left and the analysis
        # panel on the right, sharing the space below the top panel.
        self.side_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.side_splitter.setHandleWidth(theme.PANEL_SPACING_I)
        self.side_splitter.setChildrenCollapsible(False)
        self.side_splitter.addWidget(self.filtering_panel)
        self.side_splitter.addWidget(self.analysis_panel)
        self.side_splitter.setSizes([theme.WINDOW_WIDTH_I // 2] * 2)
        # LLFR-00001: the top panel, across the window, above them.
        central_widget = QWidget()
        window_layout = QVBoxLayout(central_widget)
        window_layout.setContentsMargins(*[theme.WINDOW_MARGIN_I] * 4)
        window_layout.setSpacing(theme.PANEL_SPACING_I)
        window_layout.addWidget(self.top_panel)
        window_layout.addWidget(self.side_splitter, 1)
        self.setCentralWidget(central_widget)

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
