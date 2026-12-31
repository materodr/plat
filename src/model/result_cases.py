"""The cases whose results are in a folder (HLFR-00140).

This module has no user interface code (COR-00009).
"""

import dataclasses
import io
import os
import re

import scipy

from model.analysis import ANALYSIS_NAME_TUPLE, AnalysisDefinition
from model.analysis_manager import (
    CUSTOM_COLUMNS_STR, CUSTOM_TITLE_TUPLE, DIAMOND_MATRIX_STR,
    IMAGE_FILES_STR, IMAGE_FILE_TITLE_TUPLE, KPI_MATRIX_NAME_STR,
    PLOT_FILES_STR, column_title,
    information_matrices, plot_name)
from model.criteria import CRITERIA_MATRIX_STR, criteria_of_cells
from model.custom_analysis import definition_of_row
from model.files import FileProblem
from model.mat_cells import cell_rows, read_mat_file
from model.model_index import SUBINDEX_NAME_STR
from model.result_files import (
    KPI_PREFIX_STR, MATRIX_PREFIX_STR, date_of, without_date)
from model.session import FilterChoice
from model.siso_matrix import (
    CONFIGURATION_ROW_STR, FOLDER_ROW_STR, INFORMATION_NAME_STR,
    MANAGER_INFORMATION_STR, MANAGER_ROW_STR, MATRIX_ROW_STR, base_name,
    choice_names)


@dataclasses.dataclass(frozen=True)
class ResultCase:
    """The results of a case with one analysis model manager.

    Inputs:
        name_str: the name of the case.
        kpi_path_str: the path of its partial KPI matrix file.
        matrix_path_str: the path of its SISO matrix file.
        manager_path_str: the path of the manager (LLFR-00452).
        information_tuple: tuples (name, value) about the case.
        manager_tuple: the same about the manager and its analysis model.
        kpi_array: the partial KPI matrix, as SciPy reads it.
        subindex_list: the rows of the subindex.
        custom_dict: tuples (SISO system, AnalysisDefinition) of the
            custom analyses, by the titles of their columns.
        plot_dict: the names of its PNG files, by the titles of their
            columns, or None in a file that doesn't say (LLFR-00686).
        section_str: the title of its section and of its tab (HLFR-00241).
        diamond_tuple: the titles of the columns with the diamonds of the
            criteria (LLFR-00749).
        criterion_tuple: the Criterion objects that the execution used
            (HLFR-00255), or () in a file that doesn't say.
        image_tuple: tuples (name of the PNG file, text) of its envelope
            images (LLFR-00843).
        tells_criteria_b: False when the file doesn't say which criteria
            the execution used (LLFR-00879).
    """

    name_str: str
    kpi_path_str: str
    matrix_path_str: str
    manager_path_str: str
    information_tuple: tuple
    manager_tuple: tuple
    kpi_array: object
    subindex_list: list
    custom_dict: dict = dataclasses.field(default_factory=dict)
    plot_dict: dict = None
    section_str: str = ""
    diamond_tuple: tuple = ()
    criterion_tuple: tuple = ()
    image_tuple: tuple = ()
    tells_criteria_b: bool = True

    def split_title(self, title) -> tuple:
        """Find what a column of KPIs is about (LLFR-00558).

        Inputs:
            title: the title of the column.
        Outputs: a tuple (SISO system, AnalysisDefinition). Raises
            FileProblem when it isn't the title of an analysis.
        """
        if title in self.custom_dict:
            return self.custom_dict[title]
        siso_str, analysis_str = split_title(title)
        return siso_str, AnalysisDefinition(analysis_str, analysis_str)

    def analysis_dict(self) -> dict:
        """List the analyses of each SISO system (LLFR-00458).

        Inputs: none.
        Outputs: the AnalysisDefinition objects, by the name of the SISO
            system, in the order of the columns.
        """
        result_dict = {}
        for title in cell_rows(self.kpi_array)[0][1:]:
            siso_str, definition = self.split_title(title)
            result_dict.setdefault(siso_str, []).append(definition)
        return result_dict


def split_title(title) -> tuple:
    """Split the title of a column of KPIs (LLFR-00361).

    Inputs:
        title: the title, such as "BL_at_elevator_Bode".
    Outputs: a tuple (SISO system, analysis). Raises FileProblem when it
        isn't such a title.
    """
    for analysis_str in ANALYSIS_NAME_TUPLE:
        end_str = column_title("", analysis_str)
        if isinstance(title, str) and title.endswith(end_str):
            return title[:-len(end_str)], analysis_str
    raise FileProblem(f"Its column {title} isn't one of an analysis.")


def find_kpi_files(folder_path_str: str) -> list:
    """List the results that a folder has (LLFR-00448, LLFR-00449).

    Inputs:
        folder_path_str: the results folder.
    Outputs: the paths of the partial KPI matrix files of the folder and
        of its subfolders of every depth, only the most recent of each
        name in each folder. Raises OSError when the folder can't be read.
    """
    # os.walk leaves out the folders that can't be read, also the first.
    os.listdir(folder_path_str)
    newest_dict = {}
    for folder_str, subfolder_list, name_list in os.walk(folder_path_str):
        subfolder_list.sort()
        for name_str in sorted(name_list):
            if (name_str.startswith(KPI_PREFIX_STR)
                    and name_str.lower().endswith(".mat")):
                path_str = os.path.join(folder_str, name_str)
                old_str = newest_dict.setdefault(without_date(path_str),
                                                 path_str)
                if date_of(path_str) > date_of(old_str):
                    newest_dict[without_date(path_str)] = path_str
    return list(newest_dict.values())


def find_missing_kpis(folder_path_str: str, kpi_path_list: list) -> dict:
    """List the cases without their KPIs (LLFR-00690).

    Inputs:
        folder_path_str: the results folder.
        kpi_path_list: the paths that find_kpi_files gave.
    Outputs: the path of the most recent SISO matrix file of each case that
        has no KPIs or only older ones, by the path that the partial KPI
        matrix file would have.
    """
    date_dict = {}
    for path_str in kpi_path_list:
        plain_str = os.path.splitext(without_date(path_str))[0]
        # LLFR-00429: a number may tell two cases of one matrix apart.
        for start_str in {plain_str, re.sub(r"_\d+$", "", plain_str)}:
            date_dict[start_str] = max(date_of(path_str),
                                       date_dict.get(start_str, ()))
    missing_dict = {}
    for folder_str, subfolder_list, name_list in os.walk(folder_path_str):
        subfolder_list.sort()
        for name_str in sorted(name_list):
            if (name_str.startswith(MATRIX_PREFIX_STR)
                    and name_str.lower().endswith(".mat")):
                kpi_str = os.path.join(folder_str, without_date(
                    KPI_PREFIX_STR + name_str[len(MATRIX_PREFIX_STR):]))
                # LLFR-00407: the KPIs of a matrix never have an older date.
                kpi_date_tuple = date_dict.get(os.path.splitext(kpi_str)[0])
                if ((kpi_date_tuple is None
                     or date_of(name_str) > kpi_date_tuple)
                        and date_of(name_str) >= date_of(
                            missing_dict.get(kpi_str, ""))):
                    missing_dict[kpi_str] = os.path.join(folder_str,
                                                         name_str)
    return missing_dict


def count_kpi_models(kpi_path_str: str) -> int:
    """Count the linear models of a partial KPI matrix (LLFR-00711).

    Inputs:
        kpi_path_str: the path of its file. Only the size of the matrix is
            read, which is fast.
    Outputs: the number, or 0 when the file can't be read.
    """
    try:
        with open(kpi_path_str, "rb") as mat_file:
            size_dict = {name_str: size_tuple for name_str, size_tuple, _
                         in scipy.io.whosmat(mat_file)}
    except Exception:
        # The case itself says later what is wrong (LLFR-00476).
        return 0
    return max(size_dict.get(KPI_MATRIX_NAME_STR, (1,))[0] - 1, 0)


def folder_prefixes(folder_path_str: str, path_list: list) -> dict:
    """Tell the cases of the same name apart (LLFR-00517).

    Inputs:
        folder_path_str: the results folder.
        path_list: the paths that find_kpi_files gave.
    Outputs: what comes before the name of each case, by its path: a text
        such as "run_2/", or "" when no other subfolder has that name.
    """
    folder_dict = {}
    name_dict = {}
    for path_str in path_list:
        folder_str = os.path.dirname(path_str)
        # A manager can end the name of the file, but not of the subfolder.
        name_dict[path_str] = {case_name(path_str),
                               os.path.basename(folder_str)}
        for name_str in name_dict[path_str]:
            folder_dict.setdefault(name_str, set()).add(folder_str)
    prefix_dict = {}
    for path_str in path_list:
        prefix_dict[path_str] = ""
        if any(len(folder_dict[name_str]) > 1
               for name_str in name_dict[path_str]):
            part_list = os.path.relpath(
                os.path.dirname(path_str), folder_path_str).split(os.sep)
            if (part_list == [os.curdir]
                    or case_name(path_str).startswith(part_list[-1])):
                part_list.pop()
            prefix_dict[path_str] = "".join(
                f"{part_str}/" for part_str in part_list)
    return prefix_dict


def find_matrix(kpi_path_str: str) -> str:
    """Find the SISO matrix of older results (LLFR-00451).

    Inputs:
        kpi_path_str: the path of a partial KPI matrix file.
    Outputs: the path of the most recent SISO matrix file of the same
        name that isn't newer. Raises FileProblem when there is none.
    """
    folder_str, name_str = os.path.split(without_date(kpi_path_str))
    end_str = base_name(name_str)[len(KPI_PREFIX_STR):]
    # LLFR-00429: a number may tell two cases of one matrix apart.
    for own_str in (end_str, re.sub(r"_\d+$", "", end_str)):
        path_list = [
            os.path.join(folder_str, other_str)
            for other_str in os.listdir(folder_str)
            if without_date(other_str) == f"{MATRIX_PREFIX_STR}{own_str}.mat"
            and date_of(other_str) <= date_of(kpi_path_str)]
        if path_list:
            return max(path_list, key=date_of)
    raise FileProblem("Its SISO matrix file wasn't found.")


def case_name(kpi_path_str: str, manager_path_str: str = "") -> str:
    """Name a case from its file (LLFR-00458).

    Inputs:
        kpi_path_str: the path of its partial KPI matrix file.
        manager_path_str: the path of its manager, whose name ends that
            of the file when the case has several.
    Outputs: a name such as "EnvFilter_new_flap15".
    """
    name_str = base_name(without_date(kpi_path_str))[len(KPI_PREFIX_STR):]
    end_str = f"_{base_name(manager_path_str)}"
    if manager_path_str and name_str.endswith(end_str):
        return name_str[:-len(end_str)]
    return name_str


def section_name(name_str: str, information_dict: dict) -> str:
    """Name a case without its manager (HLFR-00241, LLFR-00458).

    Inputs:
        name_str: the whole name of the case.
        information_dict: the information of its SISO matrix.
    Outputs: the names of its envelope filter and of its configuration,
        with the number of the subfolder, or those of LLFR-00750. A name
        that doesn't have them stays whole.
    """
    text_list = [value if isinstance(value, str) else "" for value in map(
        information_dict.get, (FOLDER_ROW_STR, "index", "envelope filter",
                               CONFIGURATION_ROW_STR))]
    end_str = "_".join(choice_names(FilterChoice(
        *text_list[:3], tuple(filter(None, text_list[3].split(", "))))))
    place_i = name_str.rfind(f"_{end_str}")
    return name_str[place_i + 1:]


def read_case(kpi_path_str: str, prefix_str: str = "") -> ResultCase:
    """Read the results of a case (HLFR-00149).

    Inputs:
        kpi_path_str: the path of its partial KPI matrix file.
        prefix_str: what comes before its name (LLFR-00517).
    Outputs: the ResultCase. Raises OSError when a file can't be read and
        FileProblem when it can't be used (LLFR-00476).
    """
    content_dict = read_mat_file(kpi_path_str, [
        KPI_MATRIX_NAME_STR, SUBINDEX_NAME_STR, INFORMATION_NAME_STR,
        MANAGER_INFORMATION_STR, CUSTOM_COLUMNS_STR, PLOT_FILES_STR,
        DIAMOND_MATRIX_STR, CRITERIA_MATRIX_STR, IMAGE_FILES_STR])
    kpi_array = content_dict.get(KPI_MATRIX_NAME_STR)
    kpi_list = cell_rows(kpi_array)
    if len(kpi_list) < 2 or len(kpi_list[0]) < 2:
        raise FileProblem("It has no partial KPI matrix.")
    information_list = cell_rows(content_dict.get(INFORMATION_NAME_STR))
    manager_list = cell_rows(content_dict.get(MANAGER_INFORMATION_STR))
    matrix_str = dict_of(information_list).get(MATRIX_ROW_STR)
    if matrix_str:
        # LLFR-00450: the file is in the same folder (LLFR-00358).
        matrix_path_str = os.path.join(os.path.dirname(kpi_path_str),
                                       matrix_str)
        if not os.path.isfile(matrix_path_str):
            raise FileProblem(f"Its SISO matrix file, {matrix_str}, wasn't "
                              "found.")
    else:
        matrix_path_str = find_matrix(kpi_path_str)
        row_dict = information_matrices(matrix_path_str)
        information_list = row_dict[INFORMATION_NAME_STR]
        manager_list = row_dict.get(MANAGER_INFORMATION_STR, [])
    manager_path_str = dict_of(information_list).get(MANAGER_ROW_STR)
    if not manager_path_str:
        raise FileProblem("It doesn't say which analysis model manager its "
                          "results are from.")
    if not isinstance(manager_path_str, str) or not all(
            row and row[0] and isinstance(row[0], str)
            for row in manager_list):
        raise FileProblem("The information of its analysis model manager "
                          "is damaged.")
    name_str = case_name(kpi_path_str, manager_path_str)
    custom_dict = read_custom_columns(content_dict.get(CUSTOM_COLUMNS_STR))
    return ResultCase(
        prefix_str + name_str, kpi_path_str,
        matrix_path_str, manager_path_str,
        tuple(map(tuple, information_list)),
        tuple(map(tuple, manager_list)), kpi_array,
        cell_rows(content_dict.get(SUBINDEX_NAME_STR)),
        custom_dict,
        # The first row has the titles.
        dict_of(cell_rows(content_dict[PLOT_FILES_STR])[1:])
        if PLOT_FILES_STR in content_dict else None,
        prefix_str + section_name(name_str, dict_of(information_list)),
        tuple(row[0] for row in cell_rows(
            content_dict.get(DIAMOND_MATRIX_STR))[1:]),
        criteria_of_cells(
            content_dict.get(CRITERIA_MATRIX_STR),
            [definition for _, definition in custom_dict.values()]),
        read_image_files(content_dict.get(IMAGE_FILES_STR)),
        CRITERIA_MATRIX_STR in content_dict)


def read_plot(case: ResultCase, title_str: str) -> bytes:
    """Read the PNG file of an analysis (HLFR-00217, LLFR-00687).

    Inputs:
        case: the results.
        title_str: the title of the column of the analysis.
    Outputs: the content of the file that the execution of these results
        saved, or b"" when it is missing or damaged (LLFR-00688).
    """
    if case.plot_dict is not None:
        name_list = [case.plot_dict.get(title_str, "")]
    else:
        # LLFR-00686: the names of the earlier versions, with their date.
        kpi_str = os.path.splitext(os.path.basename(case.kpi_path_str))[0]
        start_str = os.path.splitext(without_date(kpi_str + ".mat"))[0]
        name_list = [
            plot_name(title_str + end_str) + kpi_str[len(start_str):]
            + ".png" for end_str in (
                f"_{base_name(case.manager_path_str)}", "")]
    return read_png(case, name_list)


def read_image_files(value) -> tuple:
    """Read which envelope images a file has (LLFR-00843).

    Inputs:
        value: the cell matrix as SciPy reads it, or None.
    Outputs: tuples (name of the PNG file, text). Raises FileProblem when
        a row is damaged.
    """
    # The first row has the titles.
    row_tuple = tuple(map(tuple, cell_rows(value)[1:]))
    if not all(len(row) == len(IMAGE_FILE_TITLE_TUPLE)
               and all(isinstance(text, str) for text in row)
               for row in row_tuple):
        raise FileProblem("Its envelope images are damaged.")
    return row_tuple


def read_png(case: ResultCase, name_list: list) -> bytes:
    """Read a PNG file of an execution (LLFR-00688, LLFR-00844).

    Inputs:
        case: the results.
        name_list: the names that the file can have.
    Outputs: the content of the first one that can be read, or b"".
    """
    # LLFR-00734: not needed to open the app.
    from PIL import Image
    for name_str in filter(None, name_list):
        try:
            with open(os.path.join(os.path.dirname(case.kpi_path_str),
                                   name_str), "rb") as plot_file:
                content_bytes = plot_file.read()
            with Image.open(io.BytesIO(content_bytes)) as image:
                image.load()
            return content_bytes
        except (OSError, SyntaxError, ValueError):
            continue
    return b""


def read_custom_columns(value) -> dict:
    """Read what the custom columns of a file are (LLFR-00558).

    Inputs:
        value: the cell matrix as SciPy reads it, or None.
    Outputs: tuples (SISO system, AnalysisDefinition), by the titles of
        the columns. Raises FileProblem when a row is damaged.
    """
    custom_dict = {}
    for row in cell_rows(value)[1:]:
        if len(row) != len(CUSTOM_TITLE_TUPLE) or not all(
                isinstance(text, str) for text in row[:2]):
            raise FileProblem("Its custom analyses are damaged.")
        custom_dict[row[0]] = (row[1], definition_of_row(row[2:]))
    return custom_dict


def dict_of(row_list: list) -> dict:
    """Turn the rows of an information into a dict (LLFR-00313).

    Inputs:
        row_list: rows (name, value).
    Outputs: the value of each name; rows of another length are left out.
    """
    return {row[0]: row[1] for row in row_list if len(row) == 2}
