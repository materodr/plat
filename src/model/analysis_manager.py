"""The analysis manager and the files that it gives (HLFR-00121).

This module has no user interface code (COR-00009).
"""

import dataclasses
import functools
import os
import re

import numpy as np

from model.analyses import create_analysis
from model.analysis import TYPE_ANALYSIS_DICT
from model.analysis_plots import draw_with_header, plot_bytes
from model.case_images import case_images
from model.criteria import (
    CRITERIA_MATRIX_STR, GROUP_DICT, GROUP_KPI_DICT, analysis_criteria,
    classify_kpis, criteria_name, criteria_rows, diamond_sizes, worst_result)
from model.custom_analysis import (
    TITLE_TUPLE, definition_rows, element_definitions, read_criteria,
    specification_text)
from model.execution import Case
from model.files import FileProblem, write_file
from model.linear_system import LinearSystem
from model.mat_cells import (
    cell_rows, mat_file_bytes, read_mat_file, saved_bytes)
from model.model_index import subindex_matrices
from model.result_files import (
    DATA_PREFIX_STR, IMAGE_PREFIX_STR, KPI_PREFIX_STR, MATRIX_PREFIX_STR,
    with_date, without_date)
from model.session import ExecutionOptions
from model.siso_matrix import (
    FILTER_ROW_STR, FOLDER_ROW_STR, INDEX_ROW_STR, INFORMATION_NAME_STR,
    MANAGER_INFORMATION_STR, MANAGER_ROW_STR, MATRIX_ROW_STR,
    NUMBERS_NAME_STR, TYPES_NAME_STR, base_name, case_models, file_names,
    index_of, matching_places, parts_of, read_information, with_versions,
    without_versions)

KPI_MATRIX_NAME_STR = "partial_kpi_matrix"
NO_KPIS_STR = "no KPIs"
# LLFR-00558: the custom analyses that the columns are from.
CUSTOM_COLUMNS_STR = "custom_analyses"
# LLFR-00686: the PNG files that the documents use.
PLOT_FILES_STR = "png_files"
PLOT_TITLE_TUPLE = ("column", "PNG file")
# LLFR-00843: the envelope images of the case, with their points.
IMAGE_FILES_STR = "envelope_image_files"
IMAGE_FILE_TITLE_TUPLE = ("PNG file", "text")
# LLFR-00749: the two diamonds of the columns whose margins have criteria.
DIAMOND_MATRIX_STR = "diamond_criteria"
DIAMOND_TITLE_TUPLE = (
    "column", "acceptable gain margin (dB)", "acceptable phase margin (deg)",
    "unacceptable gain margin (dB)", "unacceptable phase margin (deg)")
CUSTOM_TITLE_TUPLE = ("column", "siso system", *TITLE_TUPLE)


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

    def with_models(self, name_list: list) -> "SisoMatrix":
        """Keep only the linear models that are needed (LLFR-00669).

        Inputs:
            name_list: their file names.
        Outputs: a SisoMatrix without the others. Raises FileProblem when
            one of them is missing (LLFR-00670).
        """
        place_list = matching_places(list(self.model_name_tuple), name_list)
        if place_list is None:
            raise FileProblem("Its SISO matrix lacks linear models that "
                              "pass the filters now. Run the case again.")
        new_place_dict = {
            old_i: new_i for new_i, old_i in enumerate(place_list)}
        return SisoMatrix(
            tuple(self.model_name_tuple[place_i] for place_i in place_list),
            self.type_dict,
            {(new_place_dict[old_i], name_str): matrix_array
             for (old_i, name_str), matrix_array in self.system_dict.items()
             if old_i in new_place_dict})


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
        analysis_dict: the AnalysisDefinition objects of each SISO
            system, by the name of the system (LLFR-00357).
        criterion_tuple: the Criterion objects that color the plots
            (HLFR-00195).

    Attributes:
        column_dict: the cells of each column of the partial KPI matrix
            that is ready, by its title.
        signal_dict: the vectors of the analysis data (LLFR-00372).
        result_dict: for each linear model of a column with criteria, the
            result of each KPI, by the title of the column (HLFR-00193).
    """

    def __init__(self, siso_matrix: SisoMatrix, analysis_dict: dict,
                 criterion_tuple: tuple = ()) -> None:
        """Start without results (LLFR-00357).

        Inputs:
            siso_matrix, analysis_dict, criterion_tuple: see the class.
        Outputs: none.
        """
        self.siso_matrix = siso_matrix
        self.analysis_dict = analysis_dict
        self.criterion_tuple = criterion_tuple
        self.column_dict = {}
        self.signal_dict = {}
        self.result_dict = {}

    def run_all(self) -> list:
        """Run all the analyses of the SISO matrix (LLFR-00357).

        Inputs: none.
        Outputs: the partial KPI matrix.
        """
        for siso_name_str in self.analysis_dict:
            self.run_system(siso_name_str)
        return self.partial_kpi_matrix()

    def run_system(self, siso_name_str: str,
                   options: ExecutionOptions = ExecutionOptions()
                   ) -> dict:
        """Run the analyses of one SISO system (LLFR-00357).

        Inputs:
            siso_name_str: its name.
            options: which files are saved (HLFR-00111).
        Outputs: the content of the PNG file of each analysis, by the
            title of its column, or {} without that option. Raises FileProblem
            when the matrix lacks the system (LLFR-00386) or it can't be
            analysed (LLFR-00352).
        """
        type_str = self.siso_matrix.type_dict.get(siso_name_str)
        system_list = self.systems(siso_name_str)
        response_dict = {}
        plot_dict = {}
        for definition in self.analysis_dict[siso_name_str]:
            analysis_name_str = definition.name_str
            analysis = create_analysis(definition)
            criterion_dict = analysis_criteria(self.criterion_tuple,
                                               definition)
            title_str = column_title(siso_name_str, analysis_name_str)
            if (definition.original_name_str
                    not in TYPE_ANALYSIS_DICT.get(type_str, ())):
                raise FileProblem(
                    f"The {analysis_name_str} analysis isn't available for "
                    f"{siso_name_str}, whose type is {type_str}.")
            try:
                key_tuple = analysis.response_key()
                if key_tuple not in response_dict:
                    response_dict[key_tuple] = [
                        analysis.get_response(system)
                        for system in system_list]
                response_list = response_dict[key_tuple]
                self.column_dict[title_str] = [
                    [list(kpi_tuple) for kpi_tuple
                     in analysis.extract_kpis(
                         response, criterion_dict)] or NO_KPIS_STR
                    for response in response_list]
                result_list = self.classify(
                    title_str, definition, system_list, self.column_dict)
                if options.saves_plots_b:
                    plot_dict[title_str] = plot_bytes(functools.partial(
                        draw_with_header, draw=functools.partial(
                            analysis.plot, response_list=response_list,
                            result_list=result_list,
                            criterion_dict=criterion_dict),
                        criterion_dict=criterion_dict,
                        specification_str=specification_text(definition)))
            except (ArithmeticError, ValueError,
                    np.linalg.LinAlgError) as error:
                raise FileProblem(f"The {analysis_name_str} analysis of "
                                  f"{siso_name_str} failed: {error}.") from (
                                      error)
            if options.saves_data_b:
                self.keep_signals(title_str, analysis, response_list)
        return plot_dict

    def classify(self, title_str: str, definition, system_list: list,
                 kpi_dict: dict) -> list:
        """Find the results of the linear models (HLFR-00195).

        Inputs:
            title_str: the title of the column of the analysis.
            definition: its AnalysisDefinition.
            system_list: the LinearSystem of each linear model.
            kpi_dict: the KPIs, as column_dict.
        Outputs: the worst result of each linear model, or an empty list
            for an analysis without criteria (LLFR-00622). result_dict
            gets those of each KPI.
        """
        criterion_dict = analysis_criteria(self.criterion_tuple, definition)
        if not criterion_dict:
            return []
        self.result_dict[title_str] = [
            # HLFR-00201: only the margins use the closed loop.
            classify_kpis(criterion_dict, kpi_list,
                          system.is_closed_loop_unstable())
            for system, kpi_list in zip(system_list, kpi_dict[title_str])]
        return [worst_result(model_dict.values())
                for model_dict in self.result_dict[title_str]]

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

    def custom_matrices(self) -> dict:
        """Say what the custom columns are (LLFR-00558).

        Inputs: none.
        Outputs: the rows of the cell matrix by its name, or {} without a
            custom analysis.
        """
        row_list = [
            [column_title(siso_name_str, definition.name_str),
             siso_name_str, *definition_rows([definition])[0]]
            for siso_name_str, definition_list in self.analysis_dict.items()
            for definition in definition_list if definition.is_custom()]
        return ({CUSTOM_COLUMNS_STR: [list(CUSTOM_TITLE_TUPLE), *row_list]}
                if row_list else {})

    def used_criteria(self) -> list:
        """List the criteria of the analyses (LLFR-00796).

        Inputs: none.
        Outputs: the Criterion objects, the skipped ones too, that have
            the name and the KPIs of one of the analyses.
        """
        pair_set = {
            (criteria_name(definition), kpi_str)
            for definition_list in self.analysis_dict.values()
            for definition in definition_list
            for kpi_str in GROUP_KPI_DICT.get(
                GROUP_DICT.get(definition.original_name_str), ())}
        return [criterion for criterion in self.criterion_tuple if (
            criterion.analysis_name_str, criterion.kpi_str) in pair_set]

    def diamond_rows(self) -> list:
        """Say which diamonds the KPIs are about (LLFR-00749).

        Inputs: none.
        Outputs: the rows of the cell matrix, the first with its titles.
        """
        row_list = [list(DIAMOND_TITLE_TUPLE)]
        for siso_name_str, definition_list in self.analysis_dict.items():
            for definition in definition_list:
                size_tuple = diamond_sizes(analysis_criteria(
                    self.criterion_tuple, definition))
                if size_tuple:
                    row_list.append([
                        column_title(siso_name_str, definition.name_str),
                        *size_tuple[0], *size_tuple[1]])
        return row_list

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


def plot_name(name_str: str) -> str:
    """Make the name of a PNG file valid on every system (LLFR-00374).

    Inputs:
        name_str: the title of its column, with what follows it.
    Outputs: the name, without its date and its extension.
    """
    return re.sub(r'[\\/:*?"<>|]', "_", name_str)


def result_paths(matrix_path_str: str, date_str: str, case: Case,
                 written_dict: dict) -> list:
    """Name the two files of results (LLFR-00358, LLFR-00359, LLFR-00371).

    Inputs:
        matrix_path_str: the path of the SISO matrix file.
        date_str, case, written_dict: see free_paths.
    Outputs: the paths of the partial KPI matrix and of the analysis data,
        in the same folder.
    """
    folder_str, name_str = os.path.split(matrix_path_str)
    end_str = base_name(without_date(name_str)[len(MATRIX_PREFIX_STR):])
    return free_paths(folder_str, [KPI_PREFIX_STR + end_str,
                                   DATA_PREFIX_STR + end_str],
                      ".mat", date_str, case, written_dict)


def free_paths(folder_str: str, name_list: list, extension_str: str,
               date_str: str, case: Case, written_dict: dict) -> list:
    """Name files that no other case has written (LLFR-00429).

    Inputs:
        folder_str: the folder of the files.
        name_list: their names, without a date and an extension.
        extension_str: their extension.
        date_str: when the case started (LLFR-00407).
        case: the case of the results.
        written_dict: the case of each path, without its date, that this
            execution already gave. The new ones are added to it.
    Outputs: the paths, with a number when two cases reuse the same SISO
        matrix.
    """
    number_i = 1
    while True:
        number_str = f"_{number_i}" if number_i > 1 else ""
        path_list = [os.path.join(folder_str, name_str + number_str
                                  + extension_str) for name_str in name_list]
        # After a pause, a case may write its own files again.
        if all(written_dict.get(path_str, case) == case
               for path_str in path_list):
            written_dict.update(dict.fromkeys(path_list, case))
            return [with_date(path_str, date_str) for path_str in path_list]
        number_i += 1


def information_matrices(matrix_path_str: str) -> dict:
    """Copy the information of a SISO matrix file (HLFR-00154).

    Inputs:
        matrix_path_str: the path of the file.
    Outputs: the rows of the two cell matrices, by their names. A file of
        an earlier version only has the path of its manager.
    """
    # LLFR-00791, LLFR-00794: the linear models are those of the SISO
    # matrix, but the index and the envelope filter are read again.
    row_tuple = read_information(matrix_path_str)
    name_tuple = (INDEX_ROW_STR, FILTER_ROW_STR)
    if without_versions(row_tuple, (FOLDER_ROW_STR,)) == row_tuple:
        # LLFR-00795: a file of an earlier version of plat.
        name_tuple += (FOLDER_ROW_STR,)
    row_list = [list(row) for row in with_versions(row_tuple, name_tuple)]
    manager_list = [
        list(row) for row in read_information(matrix_path_str,
                                              MANAGER_INFORMATION_STR)] or [
        [MANAGER_ROW_STR, os.path.basename(path_str)]
        for name_str, path_str in row_list if name_str == MANAGER_ROW_STR]
    # LLFR-00450: the SISO matrix that the results come from.
    matrix_dict = {INFORMATION_NAME_STR: [
        *row_list, [MATRIX_ROW_STR, os.path.basename(matrix_path_str)]]}
    if manager_list:
        matrix_dict[MANAGER_INFORMATION_STR] = manager_list
    return matrix_dict


def run_analyses(case: Case, matrix_path_tuple: tuple,
                 options: ExecutionOptions, date_str: str,
                 folder_index_dict: dict, written_dict: dict,
                 criteria_path_str: str = ""):
    """Run the analyses of a case, one SISO system at a time.

    Inputs:
        case: the case.
        matrix_path_tuple: the SISO matrix file of each manager.
        options: which files are saved besides the partial KPI matrix
            (LLFR-00301).
        date_str: when the case started (LLFR-00407).
        folder_index_dict: see siso_matrix.index_of.
        written_dict: see free_paths.
        criteria_path_str: the file with the criteria that color the PNG
            files and the KPIs, or "" (LLFR-00623).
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
    # LLFR-00547: the custom analyses as their files are now.
    definition_dict = element_definitions(case.analysis_tuple)
    # LLFR-00624: the KPIs use them too, not only the PNG files.
    criterion_tuple = read_criteria(criteria_path_str)
    # HLFR-00121: a reused matrix may have other linear models too.
    model_name_list = [os.path.basename(path_str) for path_str
                       in case_models(case.choice)]
    information_list = [information_matrices(path_str)
                        for path_str in matrix_path_tuple]
    # HLFR-00111, HLFR-00264: only with the option of the PNG files.
    image_list = (case_images(case.choice, index, model_name_list)
                  if options.saves_plots_b else [])
    analysed_i = 0
    manager_list = []
    for part, path_str, end_str in zip(part_list, matrix_path_tuple,
                                       end_list):
        analysis_dict = {}
        for element in case.analysis_tuple:
            if element.manager_path_str == part.manager_path_str:
                analysis_dict.setdefault(element.siso_name_str, []).append(
                    definition_dict[element])
        manager = AnalysisManager(
            read_siso_matrix(path_str).with_models(model_name_list),
            analysis_dict, criterion_tuple)
        # LLFR-00686: the documents use these files.
        plot_row_list = [list(PLOT_TITLE_TUPLE)]
        image_row_list = [list(IMAGE_FILE_TITLE_TUPLE)]
        for image_i, image in enumerate(image_list, 1):
            image_path_str, = free_paths(
                os.path.dirname(path_str),
                [plot_name(f"{IMAGE_PREFIX_STR}{image_i}{end_str}")],
                ".png", date_str, case, written_dict)
            write_file(image_path_str, image.content_bytes)
            image_row_list.append([os.path.basename(image_path_str),
                                   image.note_str])
        manager_list.append((manager, path_str, plot_row_list,
                             image_row_list))
        for siso_name_str in analysis_dict:
            for title_str, content_bytes in manager.run_system(
                    siso_name_str, options).items():
                plot_path_str, = free_paths(
                    os.path.dirname(path_str),
                    [plot_name(title_str + end_str)],
                    ".png", date_str, case, written_dict)
                write_file(plot_path_str, content_bytes)
                plot_row_list.append([title_str,
                                      os.path.basename(plot_path_str)])
            analysed_i += 1
            yield analysed_i
    for ((manager, path_str, plot_row_list, image_row_list),
         information_dict) in zip(manager_list, information_list):
        kpi_path_str, data_path_str = result_paths(path_str, date_str,
                                                   case, written_dict)
        write_file(kpi_path_str,
                   mat_file_bytes({
                       KPI_MATRIX_NAME_STR: manager.partial_kpi_matrix(),
                       PLOT_FILES_STR: plot_row_list,
                       IMAGE_FILES_STR: image_row_list,
                       DIAMOND_MATRIX_STR: manager.diamond_rows(),
                       CRITERIA_MATRIX_STR: criteria_rows(
                           manager.used_criteria()),
                       **manager.custom_matrices(),
                       **information_dict,
                       **subindex_matrices(
                           index, manager.siso_matrix.model_name_tuple)}))
        if manager.signal_dict:
            write_file(data_path_str, saved_bytes(manager.signal_dict))
