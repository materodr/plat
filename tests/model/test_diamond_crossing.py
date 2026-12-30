"""Tests of the diamond crossing and of the titles of the documentation."""

import os
import tempfile
import unittest

from tests.model.test_analyses import LOOP_TUPLE
from tests.model.test_plot_regions import criteria_of
from tests.result_samples import DATE_STR, passing_models, write_results
from tests.support import covers

from model.analyses import ANALYSIS_CLASS_DICT
from model.analysis import AnalysisElement
from model.analysis_manager import run_analyses
from model.criteria import (
    ACCEPTABLE_STR, SATISFACTORY_STR, UNACCEPTABLE_STR, Criterion,
    classify_kpis, worst_result)
from model.custom_analysis import CustomContent, write_custom_file
from model.documentation import DocumentationRun
from model.execution import Case
from model.linear_system import LinearSystem
from model.mat_cells import cell_rows, read_mat_file
from model.result_cases import find_kpi_files, read_case, section_name
from model.session import (
    DocumentationChoice, ExecutionOptions, FilterChoice)

KPI_STR = "diamond crossing"


def crossing(name_str: str, criterion_dict: dict) -> tuple:
    """Run an analysis of a loop with margins of 9.54 dB and 32.6 deg.

    Inputs:
        name_str: the name of the analysis.
        criterion_dict: the criteria.
    Outputs: a tuple (the text of the KPI, the results of all of them).
    """
    analysis = ANALYSIS_CLASS_DICT[name_str]()
    kpi_tuple = analysis.extract_kpis(
        analysis.get_response(LinearSystem(*LOOP_TUPLE)), criterion_dict)
    return dict(kpi_tuple)[KPI_STR], classify_kpis(
        criterion_dict, kpi_tuple, False)


class DiamondCrossingTest(unittest.TestCase):
    """Check the text and the result of the KPI."""

    @covers("HLFR-00238", "HLFR-00239", "HLFR-00240", "LLFR-00366",
            "LLFR-00746")
    def test_the_three_texts(self) -> None:
        """The worst diamond counts, also between the two axes.

        Inputs: none.
        Outputs: none.
        """
        for name_str in ("Bode", "Nichols"):
            for limit_dict, text_str, result_str in (
                    ({"gain": (6, 3), "phase": (20, 10)}, "none",
                     SATISFACTORY_STR),
                    ({"gain": (6, 3), "phase": (45, 20)},
                     "acceptable diamond", ACCEPTABLE_STR),
                    ({"gain": (6, 3), "phase": (60, 45)},
                     "unacceptable diamond", UNACCEPTABLE_STR),
                    ({"gain": (0, 0), "phase": (0, 0)}, "none",
                     SATISFACTORY_STR)):
                with self.subTest(name_str=name_str, limit_dict=limit_dict):
                    found_str, result_dict = crossing(
                        name_str, criteria_of(**limit_dict))
                    self.assertEqual(found_str, text_str)
                    self.assertEqual(result_dict[KPI_STR], result_str)
            # Good margins, but the curve crosses a side of the diamond.
            text_str, result_dict = crossing(name_str, criteria_of(
                gain=(9.5, 9.5), phase=(32.6, 32.6)))
            self.assertEqual(text_str, "unacceptable diamond")
            self.assertEqual(sorted(result_dict.values()), [
                SATISFACTORY_STR, SATISFACTORY_STR, UNACCEPTABLE_STR])
            self.assertEqual(worst_result(list(result_dict.values())),
                             UNACCEPTABLE_STR)

    @covers("LLFR-00747", "LLFR-00748")
    def test_the_diamond_without_criteria(self) -> None:
        """Without both margins, it is that of 6 dB and 45 deg.

        Inputs: none.
        Outputs: none.
        """
        for criterion_dict in ({}, criteria_of(gain=(60, 50)),
                               criteria_of(phase=(1, 1))):
            text_str, result_dict = crossing("Bode", criterion_dict)
            self.assertEqual(text_str, "6 dB, 45 deg diamond")
            self.assertNotIn(KPI_STR, result_dict)

    @covers("LLFR-00749", "LLFR-00748", "LLFR-00624")
    def test_the_results(self) -> None:
        """The files keep the diamonds, which the tables color.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as root_str:
            matrix_str = write_results(root_str,
                                       analysis_list=[("BL", "Bode")])
            path_str = os.path.join(root_str,
                                    "CustomAnalysisAndCriteria_a.mat")
            write_custom_file(path_str, CustomContent((), tuple(
                Criterion("Bode, Nichols", kpi_str, *limit_tuple)
                for kpi_str, limit_tuple in (
                    ("gain margin (dB)", (6.0, 3.0)),
                    ("phase margin (deg)", (45.0, 30.0))))))
            case = Case(
                FilterChoice("/models",
                             os.path.join(root_str, "Index_i.mat")),
                (AnalysisElement("/x/a.m", "BL", "Bode"),))
            for criteria_str, row_list, color_str in (
                    ("", [], ""),
                    (path_str, [["BL_Bode", 6.0, 45.0, 3.0, 30.0]],
                     SATISFACTORY_STR)):
                with passing_models():
                    # Also without the PNG files.
                    for _ in run_analyses(case, (matrix_str,),
                                          ExecutionOptions(
                                              saves_plots_b=False),
                                          DATE_STR, {}, {}, criteria_str):
                        pass
                kpi_str, = find_kpi_files(root_str)
                self.assertEqual(cell_rows(read_mat_file(
                    kpi_str, ["diamond_criteria"])["diamond_criteria"])[1:],
                    row_list)
                run = DocumentationRun(DocumentationChoice(
                    root_str, creates_tables_b=True,
                    criteria_path_str=path_str), DATE_STR)
                for _ in run.steps():
                    pass
                self.assertEqual(run.left_out_list, [])
                (table,), = run.table_dict.values()
                place_i = table.row_list[0].index(f"BL, {KPI_STR}")
                self.assertEqual(table.row_list[1][place_i], "none")
                self.assertEqual(table.result_list[1][place_i], color_str)


class SectionNameTest(unittest.TestCase):
    """Check the names of the sections and of the tabs."""

    @covers("HLFR-00241", "LLFR-00458", "LLFR-00750")
    def test_the_names(self) -> None:
        """The manager is left out, and the number of the subfolder stays.

        Inputs: none.
        Outputs: none.
        """
        for name_str, value_tuple, expected_str in (
                ("m_EnvFilter_n_flap15", ("/f", "/Index_i.mat",
                                          "/EnvFilter_n.mat", "flap15"),
                 "EnvFilter_n_flap15"),
                ("m_EnvFilter_n_flap15_2", (
                    "/f", "/Index_i.mat", "C:\\d\\EnvFilter_n.mat",
                    "flap15"), "EnvFilter_n_flap15_2"),
                ("a+b_Index_i", ("/f", "/Index_i.mat", None, None),
                 "Index_i"),
                ("m_gtm", ("/x/gtm", None, None, None), "gtm"),
                ("other", ("/x/gtm", None, None, None), "other")):
            self.assertEqual(section_name(name_str, dict(zip(
                ("model folder", "index", "envelope filter",
                 "configuration"), value_tuple))), expected_str)

    @covers("LLFR-00751")
    def test_two_sections_of_the_same_name(self) -> None:
        """The second one has the whole name of its case.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as root_str:
            matrix_str = write_results(root_str,
                                       analysis_list=[("BL", "Bode")])
            folder_str = os.path.dirname(matrix_str)
            # As a case that had two managers.
            other_str = os.path.join(root_str, "a+b_Index_i")
            os.mkdir(other_str)
            for name_str in os.listdir(folder_str):
                with open(os.path.join(folder_str, name_str),
                          "rb") as old_file:
                    content_bytes = old_file.read()
                with open(os.path.join(other_str, name_str.replace(
                        "PartialKPIMatrix_a_", "PartialKPIMatrix_a+b_")),
                        "wb") as new_file:
                    new_file.write(content_bytes)
            self.assertEqual(
                {read_case(path_str).section_str
                 for path_str in find_kpi_files(root_str)}, {"Index_i"})
            run = DocumentationRun(DocumentationChoice(root_str), DATE_STR)
            for _ in run.steps():
                pass
            section_list, = run.section_dict.values()
            self.assertEqual([section.title_str for section
                              in section_list], ["Index_i", "a_Index_i"])


if __name__ == "__main__":
    unittest.main()
