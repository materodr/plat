"""The main window, with its five panels."""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent
from PyQt6.QtWidgets import QMainWindow, QVBoxLayout, QWidget

from view import theme
from view.analysis_panel import AnalysisPanel
from view.documentation_panel import DocumentationPanel
from view.execute_panel import ExecutePanel
from view.filtering_panel import FilteringPanel
from view.panel_splitter import PanelSplitter
from view.top_panel import TopPanel

TOOL_NAME_STR = "Plat"
SESSION_EXTENSION_STR = ".plat"


class MainWindow(QMainWindow):
    """The window of the app.

    Attributes:
        top_panel, filtering_panel, analysis_panel, execute_panel,
            documentation_panel: the panels.
        may_close: a function without inputs that returns True when the
            window can close. The app sets it to the automatic save and
            the questions about the windows (LLFR-00013, LLFR-00518).
    """

    def __init__(self) -> None:
        """Create the window and place its panels.

        Inputs: none.
        Outputs: none.
        """
        super().__init__()
        self.may_close = None
        self.is_executing_b = False
        self.is_documenting_b = False
        # LLFR-00773: the system chooses the place of the title.
        self.show_session("")
        self.setStyleSheet(theme.style_sheet())
        self.resize(theme.WINDOW_WIDTH_I, theme.WINDOW_HEIGHT_I)
        # LLFR-00137: the least height is what the panels need, so their
        # parts never overlap.
        self.setMinimumWidth(theme.WINDOW_MINIMUM_WIDTH_I)
        self.top_panel = TopPanel()
        self.filtering_panel = FilteringPanel()
        self.analysis_panel = AnalysisPanel()
        self.execute_panel = ExecutePanel()
        self.documentation_panel = DocumentationPanel()
        # LLFR-00002: the side panels, from left to right, share the space
        # below the top panel.
        self.side_splitter = PanelSplitter(Qt.Orientation.Horizontal)
        self.side_splitter.setHandleWidth(theme.PANEL_SPACING_I)
        self.side_splitter.setChildrenCollapsible(False)
        self.side_splitter.addWidget(self.filtering_panel)
        self.side_splitter.addWidget(self.analysis_panel)
        self.side_splitter.addWidget(self.execute_panel)
        self.side_splitter.addWidget(self.documentation_panel)
        # LLFR-00170: Qt shares the width in proportion to these sizes.
        self.side_splitter.setSizes([
            theme.WINDOW_WIDTH_I * part_i
            for part_i in theme.PANEL_WIDTH_TUPLE])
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

    def show_session(self, path_str: str) -> None:
        """Show the name of the session in the title bar (LLFR-00776).

        Inputs:
            path_str: the path of the file of the session, or "".
        Outputs: none.
        """
        self.setWindowTitle(window_title(path_str))

    def lock_choices(self, is_locked_b: bool) -> None:
        """Keep the choices from being changed (LLFR-00299).

        Inputs:
            is_locked_b: True while an execution runs.
        Outputs: none. The execute panel locks its own parts.
        """
        self.is_executing_b = is_locked_b
        for widget in (self.filtering_panel, self.analysis_panel,
                       self.top_panel.matlab_button):
            widget.setEnabled(not is_locked_b)
        self.lock_session()

    def lock_documentation(self, is_locked_b: bool) -> None:
        """Keep the session from being replaced (LLFR-00478).

        Inputs:
            is_locked_b: True while the generation of the documentation
                runs.
        Outputs: none. The documentation panel locks its own parts.
        """
        self.is_documenting_b = is_locked_b
        self.lock_session()

    def lock_session(self) -> None:
        """Enable New and Open when nothing runs (LLFR-00299, LLFR-00478).

        Inputs: none.
        Outputs: none.
        """
        for button in (self.top_panel.new_button,
                       self.top_panel.open_button):
            button.setEnabled(not self.is_executing_b
                              and not self.is_documenting_b)

    def closeEvent(self, event: QCloseEvent) -> None:
        """Close the window unless the user cancels (LLFR-00013).

        Inputs:
            event: the event of Qt, ignored to keep the window open.
        Outputs: none.
        """
        if self.may_close is None or self.may_close():
            event.accept()
        else:
            event.ignore()


def window_title(path_str: str) -> str:
    """Return the title of the main window (HLFR-00249, HLFR-00250).

    Inputs:
        path_str: the path of the file of the session, or "".
    Outputs: the name of the tool and, with a file, that of the session
        (LLFR-00774, LLFR-00775).
    """
    if not path_str:
        return TOOL_NAME_STR
    name_str, extension_str = os.path.splitext(os.path.basename(path_str))
    if extension_str.lower() != SESSION_EXTENSION_STR:
        name_str += extension_str
    # Qt hides a single "[*]", its sign of the unsaved changes.
    name_str = name_str.replace("[*]", "[*][*]")
    return f"{TOOL_NAME_STR} - {name_str}"
