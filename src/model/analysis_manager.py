"""The analysis manager and the files that it gives (HLFR-00121).

This module has no user interface code (COR-00009).
"""

import dataclasses
import functools
import os
import re

import numpy as np

from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import TYPE_ANALYSIS_DICT
from model.analysis_plots import plot_bytes
from model.execution import Case
from model.files import FileProblem, reason_of, write_file
from model.linear_system import LinearSystem
from model.mat_cells import (
    cell_rows, mat_file_bytes, read_mat_file, saved_bytes)
from model.model_index import (
    ModelIndex, create_folder_index, read_index, subindex_matrices)
from model.result_files import (
    DATA_PREFIX_STR, KPI_PREFIX_STR, MATRIX_PREFIX_STR, with_date,
    without_date)
from model.session import ExecutionOptions
from model.siso_matrix import (
    INFORMATION_NAME_STR, MANAGER_INFORMATION_STR, MANAGER_ROW_STR,
    MATRIX_ROW_STR, NUMBERS_NAME_STR, TYPES_NAME_STR, base_name, file_names,
    parts_of, read_information)

KPI_MATRIX_NAME_STR = "partial_kpi_matrix"
NO_KPIS_STR = "no KPIs"


@dataclasses.dataclass(frozen=True)
class SisoMatrix:
    """The numbers of a SISO matrix file (LLFR-00351).

    Inputs:
        model_name_tuple: the file names of the linear models.
        type_dict: the type of each SISO system, by its name.
        system_dict: the four matrices of each system, by the tuple (place
            of the linear model, name of the SISO system).
    """

    model_name_tuple: tuple
    type_dict: dict
    system_dict: dict


def read_siso_matrix(path_str: str) -> SisoMatrix:
    """Read the numbers of a SISO matrix file (LLFR-00351, LLFR-00384).

    Inputs:
        path_str: the path of the file.
    Outputs: the SisoMatrix. Raises OSError when the file can't be read
        and FileProblem when it has no numbers.
    """
    content_dict = read_mat_file(path_str,
                                 [NUMBERS_NAME_STR, TYPES_NAME_STR])
    cell_array = content_dict.get(NUMBERS_NAME_STR)
    row_list = cell_rows(cell_array)
    type_list = cell_rows(content_dict.get(TYPES_NAME_STR))
    if len(row_list) < 2 or any(len(row) != 2 for row in type_list):
        raise FileProblem(f"{os.path.basename(path_str)} doesn't have the "
                          "numbers of its SISO systems.")
    return SisoMatrix(
        tuple(str(row[0]) for row in row_list[1:]),
        {name_str: type_str for name_str, type_str in type_list},
        {(row_i - 1, name_str): cell_array[row_i, column_i]
         for row_i in range(1, len(row_list))
         for column_i, name_str in enumerate(row_list[0]) if column_i})


class AnalysisManager:
    """Run the chosen analyses on the systems of a SISO matrix.

    Inputs:
        siso_matrix: the SisoMatrix.
        analysis_dict: the names of the analyses of each SISO system, by
            the name of the system (LLFR-00357).

    Attributes:
        column_dict: the cells of each column of the partial KPI matrix
            that is ready, by its title.
        signal_dict: the vectors of the analysis data (LLFR-00372).
    """

    def __init__(self, siso_matrix: SisoMatrix, analysis_dict: dict) -> None:
        """Start without results (LLFR-00357).

        Inputs:
            siso_matrix, analysis_dict: see the class.
        Outputs: none.
        """
        self.siso_matrix = siso_matrix
        self.analysis_dict = analysis_dict
        self.column_dict = {}
        self.signal_dict = {}

    def run_all(self) -> list:
        """Run all the analyses of the SISO matrix (LLFR-00357).

        Inputs: none.
        Outputs: the partial KPI matrix.
        """
        for siso_name_str in self.analysis_dict:
            self.run_system(siso_name_str)
        return self.partial_kpi_matrix()

    def run_system(self, siso_name_str: str,
                   options: ExecutionOptions = ExecutionOptions(),
                   extracts_kpis_b: bool = True) -> dict:
        """Run the analyses of one SISO system (LLFR-00357).

        Inputs:
            siso_name_str: its name.
            options: which files are saved (HLFR-00111).
            extracts_kpis_b: False when only the plots are needed
                (HLFR-00149).
        Outputs: the content of the PNG file of each analysis, by the
            title of its column, or {} without that option. Raises FileProblem
            when the matrix lacks the system (LLFR-00386) or it can't be
            analysed (LLFR-00352).
        """
        type_str = self.siso_matrix.type_dict.get(siso_name_str)
        system_list = self.systems(siso_name_str)
        response_dict = {}
        plot_dict = {}
        for analysis_name_str in self.analysis_dict[siso_name_str]:
            analysis = ANALYSIS_CLASS_DICT[analysis_name_str]()
            title_str = column_title(siso_name_str, analysis_name_str)
            if analysis_name_str not in TYPE_ANALYSIS_DICT.get(type_str, ()):
                raise FileProblem(
                    f"The {analysis_name_str} analysis isn't available for "
                    f"{siso_name_str}, whose type is {type_str}.")
            try:
                if analysis.kind_str not in response_dict:
                    response_dict[analysis.kind_str] = [
                        analysis.get_response(system)
                        for system in system_list]
                response_list = response_dict[analysis.kind_str]
                if extracts_kpis_b:
                    self.column_dict[title_str] = [
                        [list(kpi_tuple) for kpi_tuple
                         in analysis.extract_kpis(response)] or NO_KPIS_STR
                        for response in response_list]
                if options.saves_plots_b:
                    plot_dict[title_str] = plot_bytes(functools.partial(
                        analysis.plot, response_list=response_list,
                        siso_name_str=siso_name_str))
            except (ArithmeticError, ValueError,
                    np.linalg.LinAlgError) as error:
                raise FileProblem(f"The {analysis_name_str} analysis of "
                                  f"{siso_name_str} failed: {error}.") from (
                                      error)
            if options.saves_data_b:
                self.keep_signals(title_str, analysis, response_list)
        return plot_dict

    def systems(self, siso_name_str: str) -> list:
        """Build a SISO system for each linear model (LLFR-00351).

        Inputs:
            siso_name_str: its name.
        Outputs: the LinearSystem objects. Raises FileProblem as in
            run_system.
        """
        system_list = []
        for place_i, model_name_str in enumerate(
                self.siso_matrix.model_name_tuple):
            matrix_array = self.siso_matrix.system_dict.get(
                (place_i, siso_name_str))
            if (matrix_array is None
                    or siso_name_str not in self.siso_matrix.type_dict):
                raise FileProblem("The SISO matrix doesn't have the SISO "
                                  f"system {siso_name_str}.")
            try:
                system_list.append(LinearSystem(*np.ravel(matrix_array)))
            except (TypeError, ValueError) as error:
                raise FileProblem(f"{siso_name_str} of {model_name_str} "
                                  "can't be analysed: its matrices A, B, C "
                                  "and D aren't valid.") from error
        return system_list

    def keep_signals(self, title_str: str, analysis,
                     response_list: list) -> None:
        """Keep the vectors of the responses (LLFR-00372).

        Inputs:
            title_str: the SISO system and the analysis.
            analysis: the object of the analysis.
            response_list: the response of each linear model.
        Outputs: none.
        """
        for model_name_str, response in zip(
                self.siso_matrix.model_name_tuple, response_list):
            for vector_str, value_array in analysis.vectors(
                    response).items():
                name_str = re.sub(
                    r"[^A-Za-z0-9_]", "_",
                    f"{base_name(model_name_str)}_{title_str}_{vector_str}")
                while name_str in self.signal_dict:
                    # Two names may only differ in a replaced character.
                    name_str += "_2"
                self.signal_dict[name_str] = value_array

    def partial_kpi_matrix(self) -> list:
        """Give the KPIs that are ready (HLFR-00123, LLFR-00361).

        Inputs: none.
        Outputs: the rows of the matrix: the titles, and then the name and
            the KPIs of each linear model. A cell is NO_KPIS_STR or a list
            of rows [name of the KPI, value] (LLFR-00362, LLFR-00363).
        """
        return [["model", *self.column_dict]] + [
            [model_name_str, *(cell_list[place_i] for cell_list
                               in self.column_dict.values())]
            for place_i, model_name_str in enumerate(
                self.siso_matrix.model_name_tuple)]


def column_title(siso_name_str: str, analysis_name_str: str) -> str:
    """Name a column of the partial KPI matrix (LLFR-00361).

    Inputs:
        siso_name_str: the name of the SISO system.
        analysis_name_str: the name of the analysis.
    Outputs: a title such as "BL_at_elevator_Pole_zero_map".
    """
    return f"{siso_name_str}_{re.sub('[ -]', '_', analysis_name_str)}"


def result_paths(matrix_path_str: str, date_str: str, case: Case,
                 written_dict: dict) -> list:
    """Name the two files of results (LLFR-00358, LLFR-00359, LLFR-00371).

    Inputs:
        matrix_path_str: the path of the SISO matrix file.
        date_str: when the case started (LLFR-00407).
        case: the case of the results.
        written_dict: the case of each path that this execution already
            gave. The new ones are added to it.
    Outputs: the paths of the partial KPI matrix and of the analysis data,
        in the same folder.
    """
    folder_str, name_str = os.path.split(matrix_path_str)
    end_str = base_name(without_date(name_str)[len(MATRIX_PREFIX_STR):])
    number_i = 1
    while True:
        # LLFR-00429: two cases may reuse the same SISO matrix.
        number_str = f"_{number_i}" if number_i > 1 else ""
        path_list = [os.path.join(folder_str, with_date(
            f"{prefix_str}{end_str}{number_str}.mat", date_str))
            for prefix_str in (KPI_PREFIX_STR, DATA_PREFIX_STR)]
        # After a pause, a case may write its own files again.
        if all(written_dict.get(path_str, case) == case
               for path_str in path_list):
            written_dict.update(dict.fromkeys(path_list, case))
            return path_list
        number_i += 1


def index_of(case: Case, folder_index_dict: dict) -> ModelIndex:
    """Find the index of the linear models of a case (HLFR-00138).

    Inputs:
        case: the case.
        folder_index_dict: the indexes already created, by the path of
            their folder. A new one is added to it (LLFR-00421).
    Outputs: the index. Raises FileProblem when the index file can't be
        read (LLFR-00422).
    """
    path_str = case.choice.index_path_str
    if path_str:
        try:
            return read_index(path_str)
        except (OSError, FileProblem) as error:
            raise FileProblem(f"{os.path.basename(path_str)}: "
                              f"{reason_of(error)}") from error
    # LLFR-00419: a case without an index file.
    folder_str = os.path.normpath(case.choice.folder_path_str)
    if folder_str not in folder_index_dict:
        folder_index_dict[folder_str] = create_folder_index(folder_str)
    return folder_index_dict[folder_str]


def information_matrices(matrix_path_str: str) -> dict:
    """Copy the information of a SISO matrix file (HLFR-00154).

    Inputs:
        matrix_path_str: the path of the file.
    Outputs: the rows of the two cell matrices, by their names. A file of
        an earlier version only has the path of its manager.
    """
    row_list = [list(row) for row in read_information(matrix_path_str)]
    manager_list = [
        list(row) for row in read_information(matrix_path_str,
                                              MANAGER_INFORMATION_STR)] or [
        [MANAGER_ROW_STR, os.path.basename(path_str)]
        for name_str, path_str in row_list if name_str == MANAGER_ROW_STR]
    # LLFR-00450: where the plots of a document come from.
    matrix_dict = {INFORMATION_NAME_STR: [
        *row_list, [MATRIX_ROW_STR, os.path.basename(matrix_path_str)]]}
    if manager_list:
        matrix_dict[MANAGER_INFORMATION_STR] = manager_list
    return matrix_dict


def run_analyses(case: Case, matrix_path_tuple: tuple,
                 options: ExecutionOptions, date_str: str,
                 folder_index_dict: dict, written_dict: dict):
    """Run the analyses of a case, one SISO system at a time.

    Inputs:
        case: the case.
        matrix_path_tuple: the SISO matrix file of each manager.
        options: which files are saved besides the partial KPI matrix
            (LLFR-00301).
        date_str: when the case started (LLFR-00407).
        folder_index_dict: see index_of.
        written_dict: see result_paths.
    Outputs: a generator that gives, after each SISO system, how many are
        analysed (LLFR-00338). Before it ends, it writes the partial KPI
        matrix and the analysis data. Raises OSError and FileProblem when
        the case fails.
    """
    part_list = parts_of(case)
    # LLFR-00374: "" or "_" and the name of the manager.
    end_list = [base_name(name_str)[len(MATRIX_PREFIX_STR):]
                for name_str in file_names("", part_list)]
    index = index_of(case, folder_index_dict)
    analysed_i = 0
    manager_list = []
    for part, path_str, end_str in zip(part_list, matrix_path_tuple,
                                       end_list):
        analysis_dict = {}
        for element in case.analysis_tuple:
            if element.manager_path_str == part.manager_path_str:
                analysis_dict.setdefault(element.siso_name_str, []).append(
                    element.analysis_name_str)
        manager = AnalysisManager(read_siso_matrix(path_str), analysis_dict)
        manager_list.append((manager, path_str))
        for siso_name_str in analysis_dict:
            for title_str, content_bytes in manager.run_system(
                    siso_name_str, options).items():
                write_file(os.path.join(
                    os.path.dirname(path_str),
                    re.sub(r'[\\/:*?"<>|]', "_", title_str + end_str)
                    + date_str + ".png"), content_bytes)
            analysed_i += 1
            yield analysed_i
    for manager, path_str in manager_list:
        kpi_path_str, data_path_str = result_paths(path_str, date_str,
                                                   case, written_dict)
        write_file(kpi_path_str,
                   mat_file_bytes({
                       KPI_MATRIX_NAME_STR: manager.partial_kpi_matrix(),
                       **information_matrices(path_str),
                       **subindex_matrices(
                           index, manager.siso_matrix.model_name_tuple)}))
        if manager.signal_dict:
            write_file(data_path_str, saved_bytes(manager.signal_dict))
