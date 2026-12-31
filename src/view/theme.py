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
ACTIVE_COLOR_STR = "#2a3744"
DISABLED_COLOR_STR = "#fbfcfd"
DISABLED_TEXT_COLOR_STR = "#87929d"
DISABLED_BORDER_COLOR_STR = "#dfe4e9"
FOCUS_COLOR_STR = "#4b7aa8"
SELECTED_COLOR_STR = "#d3e2f1"
LINK_COLOR_STR = "#2f6395"
# The pencil of an icon on the dark background of an active button.
ACTIVE_PENCIL_COLOR_STR = "#8fbdea"
DIVIDER_COLOR_STR = FOCUS_COLOR_STR
HINT_COLOR_STR = "#5d6975"
# LLFR-00277: the states of a case.
WAITING_COLOR_STR = "#fff3bf"
DONE_COLOR_STR = "#d3f2d8"
FAILED_COLOR_STR = "#fbd5d3"
DISABLED_CASE_COLOR_STR = "#e6e9ec"
# LLFR-00423: what is already done in a progress bar.
PROGRESS_COLOR_STR = "#34a853"

WINDOW_WIDTH_I = 1405
WINDOW_HEIGHT_I = 800
WINDOW_MINIMUM_WIDTH_I = 1120
WINDOW_MARGIN_I = 12
PANEL_SPACING_I = 10
DIVIDER_WIDTH_I = 2
# LLFR-00254: the corners of the panels, lists, tables and buttons.
CORNER_RADIUS_I = 8
# LLFR-00170: the parts of the width of the four side panels, and those
# of the list of SISO systems and of the list of analyses.
PANEL_WIDTH_TUPLE = (20, 28, 34, 18)
ANALYSIS_LIST_WIDTH_TUPLE = (2, 1)
PANEL_PADDING_I = 14
BLOCK_SPACING_I = 5
LINE_MARGIN_I = 2
PANEL_MINIMUM_WIDTH_I = 260
EXECUTE_MINIMUM_WIDTH_I = 380
DOCUMENTATION_MINIMUM_WIDTH_I = 160
GROUP_SPACING_I = 16
EXECUTION_SPACING_I = 8
FORMAT_SPACING_I = 12
# LLFR-00714: a third of the main window.
PROGRESS_WINDOW_WIDTH_I = WINDOW_WIDTH_I // 3
PROGRESS_BAR_HEIGHT_I = 10
# LLFR-00189: the joined buttons are bigger than the other icon buttons.
JOINED_BUTTON_SIZE_I = 36
JOINED_ICON_SIZE_I = 24
# LLFR-00758, LLFR-00765: the arrow of the open button and its list.
ARROW_WIDTH_I = 14
RECENT_FOLDER_WIDTH_I = 420
RECENT_MARGIN_TUPLE = (18, 4, 16, 4)
ICON_BUTTON_SIZE_I = 30
ICON_SIZE_I = 20
SMALL_ICON_SIZE_I = 16
ACTIVE_TIME_MS_I = 300
MESSAGE_WIDTH_I = 560
INFORMATION_WINDOW_WIDTH_I = 520
MESSAGE_HEIGHT_I = 420
MODEL_LIST_WIDTH_I = 760
MODEL_LIST_HEIGHT_I = 560
INDEX_WINDOW_WIDTH_I = 560
INDEX_WINDOW_MINIMUM_WIDTH_I = 472
ENVELOPE_WINDOW_WIDTH_I = 1120
ENVELOPE_WINDOW_HEIGHT_I = 720
# LLFR-00839: the preview with one and two images.
PREVIEW_WIDTH_TUPLE = (760, 1120)
PREVIEW_HEIGHT_TUPLE = (640, 560)
PREVIEW_MINIMUM_I = 180
IMAGE_COLUMN_MINIMUM_I = 40
DEFINITION_WINDOW_WIDTH_I = 720
DEFINITION_WINDOW_HEIGHT_I = 560
CUSTOM_WINDOW_WIDTH_I = 1070
CUSTOM_WINDOW_HEIGHT_I = 680
CRITERIA_COLUMN_WIDTH_I = 126
SKIP_COLUMN_WIDTH_I = 52
CUSTOM_COLUMN_WIDTH_I = 130
LIST_MINIMUM_HEIGHT_I = 56
LIST_MINIMUM_WIDTH_I = 40
TICK_LIST_HEIGHT_I = 110
FILTER_COLUMN_WIDTH_I = 80
TREE_INDENTATION_I = 18
SELECTED_BAR_WIDTH_I = 3
# The percentage given to QColor.darker for a selected case.
SELECTED_DARKNESS_I = 110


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
        QMainWindow, QWidget#creation_window {{
            background: {WINDOW_COLOR_STR};
        }}
        QWidget {{ color: {TEXT_COLOR_STR}; }}
        QDialog, QToolTip {{ background: {SURFACE_COLOR_STR}; }}
        QLabel#qt_msgbox_informativelabel {{ font-weight: normal; }}
        QFrame#filtering_panel, QFrame#analysis_panel, QFrame#execute_panel,
        QFrame#documentation_panel, QFrame#window_panel {{
            background: {SURFACE_COLOR_STR};
            border: 1px solid {HAIRLINE_COLOR_STR};
            border-radius: {CORNER_RADIUS_I}px;
        }}
        QProgressBar {{
            background: {BUTTON_PRESSED_COLOR_STR};
            border: none;
            border-radius: {PROGRESS_BAR_HEIGHT_I // 2}px;
            min-height: {PROGRESS_BAR_HEIGHT_I}px;
            max-height: {PROGRESS_BAR_HEIGHT_I}px;
        }}
        QProgressBar::chunk {{
            background: {PROGRESS_COLOR_STR};
            border-radius: {PROGRESS_BAR_HEIGHT_I // 2}px;
        }}
        QFrame#thin_line {{
            background: {HAIRLINE_COLOR_STR};
            border: none;
        }}
        QLabel#panel_title {{ font-size: 15px; font-weight: 600; }}
        QLabel#section_title {{ font-weight: 600; }}
        QLabel#credit {{ color: {HINT_COLOR_STR}; font-size: 12px; }}
        QLabel#hint {{ color: {HINT_COLOR_STR}; }}
        QListWidget, QTreeWidget, QTableView, QTableWidget, QPlainTextEdit {{
            background: {SURFACE_COLOR_STR};
            border: 1px solid {HAIRLINE_COLOR_STR};
            border-radius: {CORNER_RADIUS_I}px;
        }}
        QHeaderView::section {{
            background: {BUTTON_COLOR_STR};
            border: none;
            border-bottom: 1px solid {HAIRLINE_COLOR_STR};
            padding: 5px 8px;
            font-weight: 600;
        }}
        QHeaderView {{ background: transparent; border: none; }}
        QHeaderView::section:horizontal:first {{
            border-top-left-radius: {CORNER_RADIUS_I - 1}px;
        }}
        QHeaderView::section:horizontal:last {{
            border-top-right-radius: {CORNER_RADIUS_I - 1}px;
        }}
        QHeaderView::section:horizontal:only-one {{
            border-top-left-radius: {CORNER_RADIUS_I - 1}px;
            border-top-right-radius: {CORNER_RADIUS_I - 1}px;
        }}
        QTableWidget#custom_table QHeaderView::section,
        QTableWidget#limits_table QHeaderView::section {{
            font-size: 14px;
            font-weight: 600;
            padding: 5px 4px;
        }}
        QHeaderView#divided_header::section {{
            border-right: 1px solid {DISABLED_TEXT_COLOR_STR};
        }}
        QHeaderView#divided_header::section:last {{ border-right: none; }}
        QTableWidget#limits_table QHeaderView::section:last {{
            padding-left: 16px;
        }}
        QTableWidget#custom_table::item:selected {{
            background: {SELECTED_COLOR_STR};
            color: {TEXT_COLOR_STR};
        }}
        QCheckBox#row_filter {{ margin-left: 16px; }}
        QListWidget#set_list::item:selected,
        QListWidget#choice_list::item:selected {{
            background: {SELECTED_COLOR_STR};
            color: {TEXT_COLOR_STR};
        }}
        QTreeWidget {{ show-decoration-selected: 0; outline: 0; }}
        QTreeWidget::item:selected {{
            background: transparent;
            color: {TEXT_COLOR_STR};
        }}
        QLineEdit {{
            background: {SURFACE_COLOR_STR};
            border: 1px solid {BUTTON_BORDER_COLOR_STR};
            border-radius: 5px;
            padding: 4px 6px;
        }}
        QLineEdit#limit_box {{ margin: 6px 4px; }}
        QLineEdit:focus {{ border-color: {FOCUS_COLOR_STR}; }}
        QPushButton {{
            background: {BUTTON_COLOR_STR};
            border: 1px solid {BUTTON_BORDER_COLOR_STR};
            border-radius: {CORNER_RADIUS_I}px;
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
        QPushButton#number_button {{
            background: transparent;
            border: none;
            color: {LINK_COLOR_STR};
            font-weight: 600;
            padding: 1px 4px;
            text-align: right;
        }}
        QPushButton#number_button:hover, QPushButton#number_button:focus {{
            text-decoration: underline;
        }}
        QPushButton#number_button:disabled {{
            color: {DISABLED_TEXT_COLOR_STR};
        }}
        QPushButton#icon_button {{ padding: 0px; }}
        QLabel#recent_session[active="true"] {{
            background: {SELECTED_COLOR_STR};
        }}
        QPushButton#icon_button[linked="true"],
        QPushButton#icon_button[linked="true"]:disabled {{
            background: {DONE_COLOR_STR};
        }}
        QPushButton#icon_button[unavailable="true"] {{
            background: {DISABLED_COLOR_STR};
            border-color: {DISABLED_BORDER_COLOR_STR};
        }}
        QPushButton#icon_button:checked {{
            background: {ACTIVE_COLOR_STR};
            border-color: {ACTIVE_COLOR_STR};
        }}
        QPushButton#icon_button[segment="first"] {{
            border-top-right-radius: 0px;
            border-bottom-right-radius: 0px;
        }}
        QPushButton#icon_button[segment="middle"],
        QPushButton#icon_button[segment="last"] {{
            border-left-width: 0px;
            border-top-left-radius: 0px;
            border-bottom-left-radius: 0px;
        }}
        QPushButton#icon_button[segment="middle"] {{ border-radius: 0px; }}
        QPushButton#main_button {{
            background: {LINK_COLOR_STR};
            border-color: {LINK_COLOR_STR};
            color: {SURFACE_COLOR_STR};
            font-weight: 600;
        }}
    """
