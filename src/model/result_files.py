"""The names of the files of an execution, and those that it can clear.

This module is pure Python and has no user interface code (COR-00009).
"""

import datetime
import os
import re

MATRIX_PREFIX_STR = "Siso_Matrix_"
# LLFR-00359, LLFR-00371: the prefixes of the files of the results.
KPI_PREFIX_STR = "PartialKPIMatrix_"
DATA_PREFIX_STR = "AnalysisData_"
# LLFR-00406: the same names whatever the language of the computer is.
MONTH_TUPLE = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
DATE_PATTERN = re.compile(
    rf"_({'|'.join(MONTH_TUPLE)})-(\d\d)-(\d{{4}})_(\d\d)h(\d\d)$")
# LLFR-00842: the start of the names of the envelope images.
IMAGE_PREFIX_STR = "Envelope_image_"
# LLFR-00408: how the names of the PNG files of the analyses go on after
# the SISO system, and those of the envelope images.
PLOT_PATTERN = re.compile(
    r"(_(Step_input|Ramp_input|Bode|Nichols|Poles_map|Pole_zero_map)"
    rf"|^{IMAGE_PREFIX_STR}\d)(_.*)?$")
# Files that the operating systems leave in the folders that they show.
SYSTEM_FILE_SET = {".DS_Store", "Thumbs.db", "desktop.ini"}


def date_text(moment: datetime.datetime) -> str:
    """Write the end of the name of a file (LLFR-00406).

    Inputs:
        moment: the date and the time.
    Outputs: a text such as "_Dec-27-2026_13h05".
    """
    return (f"_{MONTH_TUPLE[moment.month - 1]}-{moment.day:02d}-"
            f"{moment.year:04d}_{moment.hour:02d}h{moment.minute:02d}")


def date_of(path_str: str) -> tuple:
    """Read the date in the name of a file (HLFR-00135, LLFR-00318).

    Inputs:
        path_str: its path.
    Outputs: a tuple (year, month, day, hour, minute), or (), which comes
        before all of them, when the name has no date.
    """
    match = DATE_PATTERN.search(os.path.splitext(path_str)[0])
    if match is None:
        return ()
    month_str, day_str, year_str, hour_str, minute_str = match.groups()
    return (int(year_str), MONTH_TUPLE.index(month_str) + 1, int(day_str),
            int(hour_str), int(minute_str))


def without_date(path_str: str) -> str:
    """Take the date out of the name of a file (LLFR-00406).

    Inputs:
        path_str: its path or name.
    Outputs: the same one, without the date when it has one.
    """
    start_str, extension_str = os.path.splitext(path_str)
    return DATE_PATTERN.sub("", start_str) + extension_str


def with_date(path_str: str, date_str: str) -> str:
    """Put a date at the end of the name of a file (LLFR-00406).

    Inputs:
        path_str: its path or name, without a date.
        date_str: what date_text gave.
    Outputs: the path with the date before the extension.
    """
    start_str, extension_str = os.path.splitext(path_str)
    return start_str + date_str + extension_str


def is_result(folder_name_str: str, name_str: str) -> bool:
    """Tell whether an execution gives names like this one (LLFR-00408).

    Inputs:
        folder_name_str: the name of the subfolder of the file.
        name_str: the name of the file.
    Outputs: True for a SISO matrix, the KPIs, the data, a plot and
        an envelope image.
    """
    start_str, extension_str = os.path.splitext(without_date(name_str))
    has_date_b = bool(date_of(name_str))
    if extension_str.lower() == ".png":
        return has_date_b and PLOT_PATTERN.search(start_str) is not None
    # LLFR-00318: only a SISO matrix of an earlier version has no date.
    prefix_tuple = ((MATRIX_PREFIX_STR, KPI_PREFIX_STR, DATA_PREFIX_STR)
                    if has_date_b else (MATRIX_PREFIX_STR,))
    # The name of the manager or a number may come after the subfolder.
    return extension_str.lower() == ".mat" and any(
        f"{start_str}_".startswith(f"{prefix_str}{folder_name_str}_")
        for prefix_str in prefix_tuple)


def find_results(output_path_str: str) -> list:
    """List the files of the executions of a folder (LLFR-00408).

    Inputs:
        output_path_str: the path of the output folder.
    Outputs: the paths of those in its subfolders. What isn't a file of an
        execution, or can't be read, is left out.
    """
    path_list = []
    try:
        folder_list = sorted(os.listdir(output_path_str))
    except OSError:
        return []
    for folder_str in folder_list:
        folder_path_str = os.path.join(output_path_str, folder_str)
        try:
            name_list = sorted(os.listdir(folder_path_str))
        except OSError:
            continue
        result_list = [
            name_str for name_str in name_list
            if is_result(folder_str, name_str)
            and os.path.isfile(os.path.join(folder_path_str, name_str))]
        # A PNG file alone may be of another program: an execution always
        # leaves a .mat file beside its plots.
        if any(name_str.lower().endswith(".mat")
               for name_str in result_list):
            path_list += [os.path.join(folder_path_str, name_str)
                          for name_str in result_list]
    return path_list


def files_of_run(matrix_path_tuple: tuple, date_str: str) -> set:
    """List the files that a case gave in its last run (LLFR-00412).

    Inputs:
        matrix_path_tuple: the paths of its SISO matrix files.
        date_str: the date of the run, as date_text gave it.
    Outputs: the paths of those files and of the results beside them with
        the same date.
    """
    path_set = set(matrix_path_tuple)
    for folder_str in {os.path.dirname(path_str)
                       for path_str in matrix_path_tuple}:
        try:
            name_list = os.listdir(folder_str)
        except OSError:
            continue
        path_set |= {
            os.path.join(folder_str, name_str) for name_str in name_list
            if date_str
            and os.path.splitext(name_str)[0].endswith(date_str)}
    return path_set


def remove_empty_folders(path_list: list) -> None:
    """Remove the subfolders that a clearing left empty (LLFR-00410).

    Inputs:
        path_list: the paths of the files that were cleared.
    Outputs: none. A folder with anything else stays.
    """
    for folder_str in {os.path.dirname(path_str) for path_str in path_list}:
        try:
            name_list = os.listdir(folder_str)
            if set(name_list) <= SYSTEM_FILE_SET:
                for name_str in name_list:
                    os.unlink(os.path.join(folder_str, name_str))
                os.rmdir(folder_str)
        except OSError:
            # It isn't worth a message: the folder only stays there.
            continue
