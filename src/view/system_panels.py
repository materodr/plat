"""Loading of the file panels of macOS before the first click.

The first dialog of a program is slow, because macOS loads its panels
then (HLFR-00227). This is the solution of pitangas_plot.
"""

import ctypes
import ctypes.util
import sys

from PyQt6.QtCore import QTimer

# LLFR-00725: the class and the method that create each panel.
SYSTEM_PANEL_TUPLE = ((b"NSOpenPanel", b"openPanel"),
                      (b"NSSavePanel", b"savePanel"))
# The main window is drawn first.
START_TIME_MS_I = 250
# The panels stay in memory, so that macOS keeps what it loaded.
KEPT_PANEL_LIST = []


def load_panel(class_bytes: bytes, method_bytes: bytes) -> bool:
    """Create a panel of macOS without showing it (LLFR-00725).

    Inputs:
        class_bytes, method_bytes: a pair of SYSTEM_PANEL_TUPLE.
    Outputs: False when macOS doesn't give it. The dialogs work then too,
        and only the first one is slower.
    """
    try:
        runtime = ctypes.CDLL(ctypes.util.find_library("objc"))
        runtime.objc_getClass.restype = ctypes.c_void_p
        runtime.objc_getClass.argtypes = [ctypes.c_char_p]
        runtime.sel_registerName.restype = ctypes.c_void_p
        runtime.sel_registerName.argtypes = [ctypes.c_char_p]
        send_message = runtime.objc_msgSend
        send_message.restype = ctypes.c_void_p
        send_message.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        panel_class = runtime.objc_getClass(class_bytes)
        if not panel_class:
            return False
        panel = send_message(panel_class,
                             runtime.sel_registerName(method_bytes))
        if not panel:
            return False
        KEPT_PANEL_LIST.append(send_message(
            panel, runtime.sel_registerName(b"retain")))
    except (OSError, AttributeError, TypeError):
        return False
    return True


def load_panels_soon(platform_str: str = sys.platform) -> None:
    """Load the panels once the main window is there (LLFR-00725).

    Inputs:
        platform_str: the name of the system, as in sys.platform.
    Outputs: none. Other systems need nothing.
    """
    if platform_str != "darwin":
        return
    for number_i, panel_tuple in enumerate(SYSTEM_PANEL_TUPLE, 1):
        # One at a time, so that a click in between is answered.
        QTimer.singleShot(number_i * START_TIME_MS_I,
                          lambda names=panel_tuple: load_panel(*names))
