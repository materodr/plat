"""Folders with results of executions, for the tests of the documentation."""

import os
from unittest import mock

from tests.support import SOURCE_FOLDER_STR  # noqa: F401, puts src on path

from model.analysis import AnalysisElement
from model.analysis_manager import run_analyses
from model.execution import Case
from model.files import write_file
from model.mat_cells import mat_file_bytes
from model.session import ExecutionOptions, FilterChoice
from model.siso_matrix import parts_of, target_paths

from tests.mat_samples import write_sample_index

MODEL_LIST = ["plm_a.mat", "plm_b.mat"]
DATE_STR = "_Dec-27-2026_13h05"
MANAGER_ROW_LIST = [["analysis model manager", "a.m"],
                    ["analysis model", "sample.slx"],
                    ["analysis model link", ""],
                    ["analysis model revision", 12.0]]


def passing_models(name_list: list = None):
    """Take the place of the filters of cases whose files don't exist.

    Inputs:
        name_list: the file names of the linear models that pass, or None
            for MODEL_LIST.
    Outputs: the patch, which works as a context manager.
    """
    return mock.patch("model.analysis_manager.case_models",
                      return_value=name_list or MODEL_LIST)


def write_results(folder_str: str, manager_str: str = "/x/a.m",
                  index_name_str: str = "Index_i.mat",
                  analysis_list: list = None, date_str: str = DATE_STR,
                  manager_row_list: list = None,
                  saves_plots_b: bool = True,
                  filter_tuple: tuple = (),
                  criteria_path_str: str = "") -> str:
    """Write the results of a case as an execution does.

    Inputs:
        folder_str: the output folder.
        manager_str: the path of the analysis model manager.
        index_name_str: the name of the index, which names the case. The
            index has the variables flap and Alt of two models.
        analysis_list: tuples (SISO system, analysis), or None for Bode
            and Nichols of BL and the step of cmd.
        date_str: the date of the files.
        manager_row_list: the information of the manager, or None for
            MANAGER_ROW_LIST; an empty one is left out of the file.
        saves_plots_b: the option of the PNG files.
        filter_tuple: a tuple (path of the envelope filter, name of the
            configuration), or () for a case without a filter.
        criteria_path_str: the file with the criteria of the plots, or "".
    Outputs: the path of the SISO matrix file.
    """
    os.makedirs(folder_str, exist_ok=True)
    index_str = write_sample_index(
        os.path.join(folder_str, index_name_str),
        {"plm_a.mat": [0.0, 100.0], "plm_b.mat": [10.0, 200.0]})
    case = Case(FilterChoice(
        "/models", index_str, *(filter_tuple and (
            filter_tuple[0], (filter_tuple[1],)))), tuple(
        AnalysisElement(manager_str, siso_str, analysis_str)
        for siso_str, analysis_str in analysis_list or (
            ("BL", "Bode"), ("BL", "Nichols"), ("cmd", "Step input"))))
    siso_list = list(dict.fromkeys(
        element.siso_name_str for element in case.analysis_tuple))
    path_str, = target_paths(folder_str, case, date_str)
    matrix_dict = {
        "information": [list(row) for row
                        in parts_of(case)[0].information_tuple],
        "manager_information": (MANAGER_ROW_LIST if manager_row_list is None
                                else manager_row_list),
        "siso_matrix": [["model", *siso_list]] + [
            [name_str, *[1.0] * len(siso_list)] for name_str in MODEL_LIST],
        # 2 / (s + 1), as {A, B, C, D}.
        "a_b_c_d_matrix": [["model", *siso_list]] + [
            [name_str] + [[[-1.0, 1.0, 2.0, 0.0]]] * len(siso_list)
            for name_str in MODEL_LIST],
        "siso_types": [[name_str, "command" if name_str == "cmd"
                        else "broken loop"] for name_str in siso_list]}
    if not matrix_dict["manager_information"]:
        del matrix_dict["manager_information"]
    os.makedirs(os.path.dirname(path_str), exist_ok=True)
    write_file(path_str, mat_file_bytes(matrix_dict))
    with passing_models():
        for _ in run_analyses(case, (path_str,),
                              ExecutionOptions(saves_plots_b=saves_plots_b),
                              date_str, {}, {}, criteria_path_str):
            pass
    return path_str
