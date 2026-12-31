"""Build the executable of plat for the system that runs this script.

Usage: python build_app.py <output folder>

The rebuild skill and the workflow of the release skill use it, so both
build the app in the same way. The output folder gets plat.app on macOS,
and the folder plat, with the executable and _internal, on Windows and
Linux.
"""

import os
import pathlib
import subprocess
import sys
import tempfile

ROOT_PATH = pathlib.Path(__file__).resolve().parents[3]


def main() -> int:
    """Run PyInstaller.

    Inputs: none; the output folder is the first argument.
    Outputs: the exit code of PyInstaller.
    """
    source_path = ROOT_PATH / "src"
    image_path = source_path / "view" / "images"
    # LLFR-00727: PyInstaller ignores the icon on Linux.
    icon_str = "app_icon.icns" if sys.platform == "darwin" else "app_icon.ico"
    with tempfile.TemporaryDirectory() as work_str:
        return subprocess.call([
            sys.executable, "-m", "PyInstaller", "--name", "plat",
            "--onedir", "--windowed", "--noconfirm",
            "--icon", str(image_path / icon_str),
            "--distpath", os.path.abspath(sys.argv[1]),
            "--workpath", os.path.join(work_str, "build"),
            "--specpath", work_str,
            "--paths", str(source_path), "--collect-data", "docx",
            "--add-data", f"{source_path / 'version_counter'}{os.pathsep}.",
            "--add-data", f"{image_path}{os.pathsep}view/images",
            "--osx-bundle-identifier", "local.plat.app",
            str(source_path / "main.py")])


if __name__ == "__main__":
    sys.exit(main())
