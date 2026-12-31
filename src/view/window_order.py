"""The order of two windows on macOS, which Qt can't fix.

After a dialog, macOS can show the main window over the window that opened
the dialog (HLFR-00209).
"""

import ctypes
import ctypes.util

from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QWidget

# The name of macOS in Qt. The tests use another one, without real windows.
MAC_PLATFORM_STR = "cocoa"
# NSWindowAbove: the attached window stays over the other one.
ABOVE_I = 1


def send(receiver, method_bytes: bytes, *value_tuple):
    """Call a method of an object of macOS (LLFR-00869).

    Inputs:
        receiver: the address of the object.
        method_bytes: the name of the method.
        value_tuple: its inputs, all addresses or whole numbers.
    Outputs: the address that it returns, or None.
    """
    runtime = ctypes.CDLL(ctypes.util.find_library("objc"))
    runtime.sel_registerName.restype = ctypes.c_void_p
    runtime.sel_registerName.argtypes = [ctypes.c_char_p]
    # Each call has its own types, so the function isn't shared.
    prototype = ctypes.CFUNCTYPE(
        ctypes.c_void_p, *[ctypes.c_void_p] * (2 + len(value_tuple)))
    return prototype(("objc_msgSend", runtime))(
        receiver, runtime.sel_registerName(method_bytes), *value_tuple)


def native_window(widget: QWidget):
    """Return the window of macOS of a window of Qt (LLFR-00869).

    Inputs:
        widget: a window that was already shown.
    Outputs: its address, or None.
    """
    return send(int(widget.winId()), b"window")


def attach_window(widget: QWidget) -> None:
    """Keep a window over its main window (LLFR-00869).

    Inputs:
        widget: a window that is open, with the main window as its parent.
    Outputs: none. Other systems need nothing.
    """
    if (QGuiApplication.platformName() != MAC_PLATFORM_STR
            or widget.parentWidget() is None or not widget.isVisible()
            or widget.isMinimized()):
        return
    try:
        window = native_window(widget)
        main_window = native_window(widget.parentWidget().window())
        if window and main_window and not send(window, b"parentWindow"):
            send(main_window, b"addChildWindow:ordered:", window, ABOVE_I)
    except (OSError, AttributeError, TypeError):
        # The dialog opens anyway; only the order may change.
        return


def detach_window(widget: QWidget) -> None:
    """Let the user order the two windows again (LLFR-00869).

    An attached window would also move with the main window.

    Inputs:
        widget: see attach_window. It may be closed already.
    Outputs: none.
    """
    if QGuiApplication.platformName() != MAC_PLATFORM_STR:
        return
    window = native_window(widget)
    main_window = window and send(window, b"parentWindow")
    if main_window:
        send(main_window, b"removeChildWindow:", window)
