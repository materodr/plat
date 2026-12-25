"""Colors, sizes and style sheet of the interface, kept in one place.

The look follows that of pitangas_plot: white panels on a light, cool
grey, with dark ink for the text.
"""

from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication

WINDOW_COLOR_STR = "#eceff2"
SURFACE_COLOR_STR = "#ffffff"
TEXT_COLOR_STR = "#24303b"
HAIRLINE_COLOR_STR = "#d5dbe1"
BUTTON_COLOR_STR = "#f6f7f9"
BUTTON_HOVER_COLOR_STR = "#ffffff"
BUTTON_PRESSED_COLOR_STR = "#e4e8ec"
BUTTON_BORDER_COLOR_STR = "#c3cbd3"
DISABLED_COLOR_STR = "#fbfcfd"
DISABLED_TEXT_COLOR_STR = "#87929d"
DISABLED_BORDER_COLOR_STR = "#dfe4e9"
FOCUS_COLOR_STR = "#4b7aa8"

WINDOW_WIDTH_I = 1200
WINDOW_HEIGHT_I = 760
WINDOW_MINIMUM_WIDTH_I = 860
WINDOW_MINIMUM_HEIGHT_I = 520
WINDOW_MARGIN_I = 12
PANEL_SPACING_I = 10
PANEL_PADDING_I = 14
PANEL_MINIMUM_WIDTH_I = 300
BUTTON_SPACING_I = 6
GROUP_SPACING_I = 28


def apply_light_palette(application: QApplication) -> None:
    """Give every window and dialog the light colors of the app.

    Without it, a dark theme of the system would leave dark text on a
    dark background in the file dialogs that Qt draws (LLFR-00007,
    LLFR-00008).

    Inputs:
        application: the QApplication.
    Outputs: none.
    """
    roles = QPalette.ColorRole
    color_dict = {
        roles.Window: WINDOW_COLOR_STR,
        roles.Base: SURFACE_COLOR_STR,
        roles.AlternateBase: BUTTON_COLOR_STR,
        roles.Button: BUTTON_COLOR_STR,
        roles.ToolTipBase: SURFACE_COLOR_STR,
        roles.Text: TEXT_COLOR_STR,
        roles.WindowText: TEXT_COLOR_STR,
        roles.ButtonText: TEXT_COLOR_STR,
        roles.ToolTipText: TEXT_COLOR_STR,
        roles.PlaceholderText: DISABLED_TEXT_COLOR_STR,
        roles.Highlight: FOCUS_COLOR_STR,
        roles.HighlightedText: SURFACE_COLOR_STR,
    }
    palette = QPalette(QColor(BUTTON_COLOR_STR), QColor(WINDOW_COLOR_STR))
    for role, color_str in color_dict.items():
        palette.setColor(role, QColor(color_str))
    for role in (roles.Text, roles.WindowText, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role,
                         QColor(DISABLED_TEXT_COLOR_STR))
    application.setPalette(palette)


def style_sheet() -> str:
    """Return the style sheet of the whole app.

    Inputs: none.
    Outputs: the Qt style sheet of the window, the panels (LLFR-00001,
        LLFR-00002) and the buttons (LLFR-00004, LLFR-00005).
    """
    return f"""
        QMainWindow {{ background: {WINDOW_COLOR_STR}; }}
        QWidget {{ color: {TEXT_COLOR_STR}; }}
        QDialog, QToolTip {{ background: {SURFACE_COLOR_STR}; }}
        QLabel#qt_msgbox_informativelabel {{ font-weight: normal; }}
        QFrame#top_panel, QFrame#filtering_panel, QFrame#analysis_panel {{
            background: {SURFACE_COLOR_STR};
            border: 1px solid {HAIRLINE_COLOR_STR};
            border-radius: 8px;
        }}
        QLabel#panel_title {{ font-size: 15px; font-weight: 600; }}
        QPushButton {{
            background: {BUTTON_COLOR_STR};
            border: 1px solid {BUTTON_BORDER_COLOR_STR};
            border-radius: 6px;
            padding: 6px 16px;
        }}
        QPushButton:hover {{ background: {BUTTON_HOVER_COLOR_STR}; }}
        QPushButton:pressed {{ background: {BUTTON_PRESSED_COLOR_STR}; }}
        QPushButton:focus {{ border-color: {FOCUS_COLOR_STR}; }}
        QPushButton:disabled {{
            background: {DISABLED_COLOR_STR};
            border-color: {DISABLED_BORDER_COLOR_STR};
            color: {DISABLED_TEXT_COLOR_STR};
        }}
    """
