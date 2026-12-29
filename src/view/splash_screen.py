"""The icon of the app and the screen that shows while it starts.

This module loads fast, because it comes before all the others.
"""

import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap
from PyQt6.QtWidgets import QApplication, QLabel

IMAGE_FOLDER_STR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "images")
ICON_FILE_STR = "app_icon.png"
SPLASH_FILE_STR = "splash_screen.png"
# The image has twice the pixels, for the screens that show them.
IMAGE_SCALE_F = 2.0


def app_icon() -> QIcon:
    """Read the icon of the app (LLFR-00726).

    Inputs: none.
    Outputs: the icon, an empty one when its file is missing (LLFR-00731).
    """
    return QIcon(QPixmap(os.path.join(IMAGE_FOLDER_STR, ICON_FILE_STR)))


class SplashScreen(QLabel):
    """The image that shows while the app starts (LLFR-00728)."""

    def __init__(self) -> None:
        """Read the image into a window without a frame (LLFR-00728).

        Inputs: none.
        Outputs: none.
        """
        super().__init__(None, Qt.WindowType.FramelessWindowHint
                         | Qt.WindowType.SplashScreen)
        # The corners of the image are round.
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        image = QPixmap(os.path.join(IMAGE_FOLDER_STR, SPLASH_FILE_STR))
        image.setDevicePixelRatio(IMAGE_SCALE_F)
        self.setPixmap(image)

    def show_now(self) -> None:
        """Show it in the middle of the screen at once (LLFR-00729).

        Inputs: none.
        Outputs: none. Without its image, nothing shows (LLFR-00731).
        """
        if self.pixmap().isNull():
            return
        # Qt itself would cut it on a small screen.
        self.setFixedSize(self.pixmap().deviceIndependentSize().toSize())
        place = self.frameGeometry()
        place.moveCenter(
            QApplication.primaryScreen().availableGeometry().center())
        self.move(place.topLeft())
        self.show()
        # The app loads the rest without going back to Qt.
        self.repaint()
        QApplication.processEvents()
