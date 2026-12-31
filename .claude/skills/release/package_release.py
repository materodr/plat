"""Make the zips of a release of plat, one for each system.

Usage:
    python package_release.py <version> <builds> <test files> <output>

<builds> holds the folders macos, windows and linux, each with what
build_app.py of the rebuild skill made on that system. Unzipping
plat_v<version>_<system>.zip makes one folder of the same name, with the
app and files_for_test in it.

The zips are written here because the symbolic links and the executable
bits of the apps have to be kept, without the "._" files of macOS.
"""

import os
import pathlib
import stat
import sys
import time
import zipfile

SYSTEM_TUPLE = ("macos", "windows", "linux")
# What the folder of each zip has besides files_for_test.
APP_ITEM_DICT = {"windows": {"plat.exe", "_internal"},
                 "linux": {"plat", "_internal"}}
TEST_FOLDER_STR = "files_for_test"
# GitHub refuses a file of 2 GiB or more.
SIZE_LIMIT_I = 2 * 1024 ** 3


def add_path(zip_file, path: pathlib.Path, name_str: str) -> None:
    """Add a file, a link or a folder with its contents to a zip.

    Inputs:
        zip_file: the open ZipFile.
        path: what is added.
        name_str: its name in the zip.
    Outputs: none.
    """
    if path.name == ".DS_Store" or path.name.startswith("._"):
        return
    status = path.lstat()
    is_folder_b = stat.S_ISDIR(status.st_mode)
    info = zipfile.ZipInfo(name_str + "/" * is_folder_b,
                           time.localtime(status.st_mtime)[:6])
    info.create_system = 3  # Unix, whose modes the next line has.
    info.external_attr = status.st_mode << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    if is_folder_b:
        zip_file.writestr(info, b"")
        for child_path in sorted(path.iterdir()):
            add_path(zip_file, child_path, f"{name_str}/{child_path.name}")
    elif path.is_symlink():
        zip_file.writestr(info, os.readlink(path))
    else:
        zip_file.writestr(info, path.read_bytes())


def main() -> int:
    """Write and check the three zips.

    Inputs: none; the arguments are those of the usage above.
    Outputs: 0, or 1 when something is missing or wrong.
    """
    version_str = sys.argv[1]
    build_path, test_path, output_path = map(pathlib.Path, sys.argv[2:5])
    output_path.mkdir(parents=True, exist_ok=True)
    for system_str in SYSTEM_TUPLE:
        name_str = f"plat_v{version_str}_{system_str}"
        if system_str == "macos":
            item_dict = {f"plat_v{version_str}.app":
                         build_path / system_str / "plat.app"}
        else:
            folder_path = build_path / system_str / "plat"
            item_dict = {item_str: folder_path / item_str
                         for item_str in APP_ITEM_DICT[system_str]}
            if (folder_path.is_dir() and set(os.listdir(folder_path))
                    - {".DS_Store"} != set(item_dict)):
                print(f"Error: {folder_path} has other files")
                return 1
        item_dict[TEST_FOLDER_STR] = test_path
        for path in item_dict.values():
            if not path.exists():
                print(f"Error: {path} is missing")
                return 1
        zip_path = output_path / f"{name_str}.zip"
        with zipfile.ZipFile(zip_path, "x") as zip_file:
            for item_str, path in sorted(item_dict.items()):
                add_path(zip_file, path, f"{name_str}/{item_str}")
        size_i = zip_path.stat().st_size
        if size_i >= SIZE_LIMIT_I:
            print(f"Error: {zip_path} has 2 GiB or more")
            return 1
        print(f"{zip_path} {size_i / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
