"""Tests of the icon and of the splash screen (HLFR-00229, HLFR-00230)."""

import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tests.support import covers, get_qt_application, requires_qt


@requires_qt
class SplashScreenTest(unittest.TestCase):
    """Start the app and look at its images."""

    def setUp(self) -> None:
        """Get the application of the tests.

        Inputs: none.
        Outputs: none.
        """
        self.application = get_qt_application()

    @covers("HLFR-00229", "LLFR-00726", "LLFR-00727")
    def test_the_icon(self) -> None:
        """Its image has red and orange fruits, and each system a file.

        Inputs: none.
        Outputs: none.
        """
        from view import splash_screen
        image = splash_screen.app_icon().pixmap(256, 256).toImage()
        # Beside the sepals of the red and of the orange pitanga.
        width_i = image.width()
        for x_f, y_f, hue_tuple in ((0.413, 0.365, (340, 20)),
                                    (0.555, 0.565, (20, 50))):
            hue_i = image.pixelColor(int(x_f * width_i),
                                     int(y_f * width_i)).hsvHue()
            low_i, high_i = hue_tuple
            self.assertTrue(low_i <= hue_i <= high_i if low_i < high_i
                            else hue_i >= low_i or hue_i <= high_i, hue_i)
        for name_str, start_bytes in (("app_icon.icns", b"icns"),
                                      ("app_icon.ico", b"\0\0\1\0")):
            with open(os.path.join(splash_screen.IMAGE_FOLDER_STR,
                                   name_str), "rb") as icon_file:
                self.assertEqual(icon_file.read(4), start_bytes)

    @covers("LLFR-00732")
    def test_the_outline_of_the_icon(self) -> None:
        """It has the corners and the margins of macOS, also in the file.

        Inputs: none.
        Outputs: none.
        """
        from PyQt6.QtGui import QImage
        from view import splash_screen
        with open(os.path.join(splash_screen.IMAGE_FOLDER_STR,
                               "app_icon.icns"), "rb") as icon_file:
            icon_bytes = icon_file.read()
        # The entry of 1024 pixels: its type, its length and a PNG. The
        # list at the start of the file can name the type before it.
        start_i = icon_bytes.rindex(b"ic10\0") + 8
        file_image = QImage.fromData(icon_bytes[start_i:])
        running_image = splash_screen.app_icon().pixmap(1024, 1024).toImage()
        margin_f = 0.098
        for image in (running_image, file_image):
            self.assertFalse(image.isNull())

            def is_filled(x_f: float, y_f: float) -> bool:
                """Tell whether the icon covers a point.

                Inputs:
                    x_f, y_f: the point, as a part of the outline.
                Outputs: True when it does.
                """
                side_f = image.width() * (1 - 2 * margin_f)
                start_f = image.width() * margin_f
                return image.pixelColor(
                    int(start_f + x_f * side_f),
                    int(start_f + y_f * side_f)).alpha() > 128

            for point_tuple in ((0.01, 0.5), (0.99, 0.5), (0.5, 0.01),
                                (0.5, 0.99), (0.1, 0.1), (0.9, 0.9)):
                self.assertTrue(is_filled(*point_tuple), point_tuple)
            for point_tuple in ((0.01, 0.01), (0.99, 0.99)):
                self.assertFalse(is_filled(*point_tuple), point_tuple)
            for point_tuple in ((-0.02, 0.5), (1.02, 0.5), (0.5, -0.02),
                                (0.5, 1.02)):
                self.assertFalse(is_filled(*point_tuple), point_tuple)

    @covers("HLFR-00230", "LLFR-00728", "LLFR-00729", "LLFR-00730",
            "LLFR-00735")
    def test_the_start_of_the_app(self) -> None:
        """The splash screen is there until the main window appears.

        Inputs: none.
        Outputs: none.
        """
        import app
        import main
        from model import library_warm_up
        from view.splash_screen import SplashScreen
        event_list = []
        window = mock.Mock()
        window.main_window.show = lambda: event_list.append("main window")
        icon_list = []

        class FollowedScreen(SplashScreen):
            """A splash screen that tells what happens to it."""

            def show_now(self) -> None:
                """Show it and tell it.

                Inputs: none.
                Outputs: none.
                """
                super().show_now()
                event_list.append(("splash screen", self.isVisible(),
                                   self.width(), self.height()))

            def close(self) -> bool:
                """Close it and tell it.

                Inputs: none.
                Outputs: what Qt gives.
                """
                event_list.append("closed")
                return super().close()

        application = mock.Mock(wraps=self.application)
        application.exec = lambda: 0
        application.setWindowIcon = icon_list.append
        with mock.patch.object(main, "QApplication",
                               return_value=application), \
                mock.patch.object(main, "SplashScreen", FollowedScreen), \
                mock.patch.object(main, "QTimer") as timer, \
                mock.patch.object(app, "App", side_effect=lambda: (
                    event_list.append("load"), window)[1]), \
                mock.patch("view.system_panels.load_panels_soon"):
            self.assertEqual(main.main(), 0)
        self.assertEqual(event_list, [("splash screen", True, 640, 360),
                                      "load", "main window", "closed"])
        self.assertFalse(icon_list[0].isNull())
        # LLFR-00735: only after the window.
        self.assertIn(library_warm_up.start_loading, [
            call.args[1] for call in timer.singleShot.call_args_list])

    @covers("LLFR-00729")
    def test_the_entry_point_loads_fast(self) -> None:
        """What is slow isn't loaded before the splash screen.

        Inputs: none.
        Outputs: none.
        """
        import main
        folder_str = os.path.dirname(main.__file__)
        result = subprocess.run(
            [sys.executable, "-c", "import sys; sys.path.insert(0, "
             f"{folder_str!r}); import main; print([name for name in "
             "('app', 'scipy', 'numpy', 'matplotlib') "
             "if name in sys.modules])"],
            capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.strip(), "[]")

    @covers("LLFR-00734")
    def test_the_window_opens_without_the_slow_libraries(self) -> None:
        """The whole app is there before any of them is loaded.

        Inputs: none.
        Outputs: none.
        """
        import main
        folder_str = os.path.dirname(main.__file__)
        result = subprocess.run(
            [sys.executable, "-c", "import sys; sys.path.insert(0, "
             f"{folder_str!r}); from PyQt6.QtWidgets import QApplication; "
             "application = QApplication([]); import app; "
             "window = app.App().main_window; window.show(); "
             "print([name for name in ('scipy.io', 'scipy.linalg', "
             "'scipy.optimize', 'matplotlib', 'PIL', 'reportlab', 'docx', "
             "'openpyxl') if name in sys.modules])"],
            capture_output=True, text=True, check=True,
            env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(result.stdout.strip(), "[]")

    @covers("LLFR-00735")
    def test_the_libraries_are_loaded_after_the_window(self) -> None:
        """A thread that doesn't keep the app open loads them.

        Inputs: none.
        Outputs: none.
        """
        from model import library_warm_up
        thread = library_warm_up.start_loading()
        self.assertTrue(thread.daemon)
        thread.join(60)
        for name_str in ("scipy.io", "scipy.linalg", "scipy.optimize",
                         "matplotlib.figure", "PIL.Image", "reportlab",
                         "docx", "openpyxl"):
            self.assertIn(name_str, sys.modules)
        # A library with a problem doesn't show an error here.
        with mock.patch.dict(sys.modules, {"scipy.io": None}):
            library_warm_up.load_libraries()

    @covers("LLFR-00736")
    def test_the_list_of_fonts_is_kept(self) -> None:
        """Only an executable needs it, and a full disk changes nothing.

        Inputs: none.
        Outputs: none.
        """
        from view import last_folders
        with tempfile.TemporaryDirectory() as folder_str, \
                mock.patch.dict(os.environ, {"MPLCONFIGDIR": "/x"}), \
                mock.patch.object(
                    last_folders, "last_session_path",
                    lambda: os.path.join(folder_str, "plat", "a.json")):
            last_folders.keep_plot_fonts()
            self.assertEqual(os.environ["MPLCONFIGDIR"], "/x")
            with mock.patch.object(sys, "frozen", True, create=True):
                with mock.patch.object(last_folders.os, "makedirs",
                                       side_effect=OSError):
                    last_folders.keep_plot_fonts()
                self.assertEqual(os.environ["MPLCONFIGDIR"], "/x")
                last_folders.keep_plot_fonts()
            kept_str = os.path.join(folder_str, "plat", "matplotlib")
            self.assertEqual(os.environ["MPLCONFIGDIR"], kept_str)
            self.assertTrue(os.path.isdir(kept_str))

    @covers("LLFR-00731")
    def test_without_the_images(self) -> None:
        """The app starts without them.

        Inputs: none.
        Outputs: none.
        """
        from view import splash_screen
        with mock.patch.object(splash_screen, "IMAGE_FOLDER_STR", "/lost"):
            self.assertTrue(splash_screen.app_icon().isNull())
            screen = splash_screen.SplashScreen()
            screen.show_now()
            self.assertFalse(screen.isVisible())


if __name__ == "__main__":
    unittest.main()
