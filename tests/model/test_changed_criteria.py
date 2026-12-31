"""Tests of the criteria that changed after the execution (HLFR-00267)."""

import dataclasses
import os
import tempfile
import unittest

from tests.result_samples import write_results
from tests.support import covers

from model.analysis import AnalysisDefinition
from model.changed_criteria import changed_analyses
from model.criteria import Criterion
from model.custom_analysis import CustomContent, write_custom_file
from model.documentation import DocumentationRun
from model.files import write_file
from model.mat_cells import mat_file_bytes, read_mat_file
from model.result_cases import find_kpi_files
from model.session import DocumentationChoice

DAMPING = Criterion("Maps", "lowest damping", 0.5, 0.25)
OWN = dataclasses.replace(DAMPING, analysis_name_str="Poles map a")
MAP = AnalysisDefinition("Poles map", "Poles map")
OWN_MAP = AnalysisDefinition("Poles map a", "Poles map", 0.0, 5.0)
RAMP = AnalysisDefinition("Ramp input", "Ramp input")


class ChangedCriteriaTest(unittest.TestCase):
    """The comparison and the results that don't say their criteria."""

    @covers("HLFR-00267", "LLFR-00871")
    def test_what_is_compared(self) -> None:
        """The values and the results, only of the analyses of the case.

        Inputs: none.
        Outputs: none.
        """
        skipped = dataclasses.replace(DAMPING, is_skipped_b=True)
        for used_tuple, chosen_tuple, name_list in (
                ((), (), []),
                ((DAMPING, OWN), (OWN, DAMPING), []),
                ((), (DAMPING,), ["Poles map"]),
                ((OWN,), (), ["Poles map a"]),
                ((DAMPING,), (dataclasses.replace(
                    DAMPING, satisfactory_f=0.6),), ["Poles map"]),
                ((DAMPING,), (dataclasses.replace(
                    DAMPING, unacceptable_f=0.2),), ["Poles map"]),
                ((DAMPING,), (dataclasses.replace(
                    DAMPING, nan_result_str="satisfactory"),),
                 ["Poles map"]),
                ((DAMPING,), (dataclasses.replace(
                    DAMPING, infinite_result_str="satisfactory"),),
                 ["Poles map"]),
                ((DAMPING,), (skipped,), ["Poles map"]),
                ((skipped,), (), []),
                # The case has no step input.
                ((), (Criterion("Step input", "overshoot (%)", 1.0, 2.0),),
                 [])):
            with self.subTest(used=used_tuple, chosen=chosen_tuple):
                self.assertEqual(changed_analyses(
                    used_tuple, chosen_tuple, [MAP, OWN_MAP, RAMP, MAP]),
                    name_list)

    @covers("LLFR-00879")
    def test_results_that_do_not_say_their_criteria(self) -> None:
        """Older results still give their document.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as root_str:
            criteria_str = os.path.join(root_str,
                                        "CustomAnalysisAndCriteria_a.mat")
            write_custom_file(criteria_str, CustomContent((), (DAMPING,)))
            write_results(root_str, analysis_list=[("BL", "Poles map")])
            choice = DocumentationChoice(
                root_str, creates_tables_b=False,
                criteria_path_str=criteria_str)
            kpi_str, = find_kpi_files(root_str)
            for has_matrix_b, changed_list in ((True, [["Poles map"]]),
                                               (False, [])):
                with self.subTest(has_matrix=has_matrix_b):
                    run = DocumentationRun(choice, "_Jan-02-2027_08h00")
                    for _ in run.steps():
                        pass
                    self.assertEqual(list(run.changed_dict.values()),
                                     changed_list)
                    self.assertEqual(len(run.file_dict),
                                     len(changed_list) == 0)
                    self.assertEqual(run.left_out_list, [])
                name_list = [name_str for name_str in (
                    "partial_kpi_matrix", "subindex", "information",
                    "manager_information", "png_files")]
                write_file(kpi_str, mat_file_bytes(
                    read_mat_file(kpi_str, name_list)))
