"""Tests of the criteria that changed after the execution (HLFR-00267)."""

import dataclasses
import os
import tempfile
import types
import unittest
from unittest import mock

from tests.result_samples import write_results
from tests.support import covers

from model.analysis import AnalysisDefinition, AnalysisElement
from model.changed_criteria import changed_analyses, session_changes
from model.criteria import Criterion
from model.custom_analysis import CustomContent, write_custom_file
from model.documentation import DocumentationRun
from model.execution import Case
from model.files import write_file
from model.mat_cells import mat_file_bytes, read_mat_file
from model.result_cases import find_kpi_files
from model.session import DocumentationChoice, FilterChoice, Session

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

    @covers("LLFR-00873", "LLFR-00876", "LLFR-00877", "LLFR-00881")
    def test_the_managers_of_a_full_run(self) -> None:
        """Each analysis counts for its own manager, and no case is lost.

        Inputs: none.
        Outputs: none.
        """
        def case_of(*pair_tuple: tuple) -> Case:
            """Build a case.

            Inputs:
                pair_tuple: tuples (name of the manager, analysis).
            Outputs: the case.
            """
            return Case(FilterChoice("/models"), tuple(
                AnalysisElement(f"/x/{manager_str}.m", "S", name_str,
                                "/x/lost.mat" if name_str == "Bode a" else "")
                for manager_str, name_str in pair_tuple))
        with tempfile.TemporaryDirectory() as root_str:
            criteria_str = os.path.join(root_str,
                                        "CustomAnalysisAndCriteria_a.mat")
            write_custom_file(criteria_str, CustomContent((), (
                DAMPING, Criterion("Step input", "overshoot (%)", 1.0, 2.0))))
            session = Session(documentation=DocumentationChoice(
                criteria_path_str=criteria_str))
            for case_list, changed_dict, has_documents_b in (
                    ([case_of(("a", "Poles map"))],
                     {"a, models": ["Poles map"]}, False),
                    ([case_of(("a", "Poles map")),
                      case_of(("b", "Ramp input"))],
                     {"a, models": ["Poles map"]}, True),
                    # The same line, with other analyses.
                    ([case_of(("a", "Poles map")),
                      case_of(("a", "Step input"), ("a", "Poles map"))],
                     {"a, models": ["Poles map", "Step input"]}, False),
                    # A case with two managers.
                    ([case_of(("a", "Poles map"), ("b", "Ramp input"))],
                     {"a+b, models": ["Poles map"]}, True),
                    # A case that can't run hides no other one.
                    ([case_of(("b", "Bode a")), case_of(("a", "Poles map"))],
                     {"a, models": ["Poles map"]}, False)):
                with self.subTest(cases=case_list):
                    self.assertEqual(session_changes(session, case_list),
                                     (changed_dict, has_documents_b))

    @covers("LLFR-00873")
    def test_results_of_the_same_name(self) -> None:
        """The warning has the analyses of both managers of a case.

        Inputs: none.
        Outputs: none.
        """
        run = DocumentationRun(DocumentationChoice("/results"), "_D")
        run.criterion_tuple = (DAMPING,)
        run.prefix_dict = {"1": "", "2": ""}
        case_dict = {path_str: types.SimpleNamespace(
            name_str="a+b, models", manager_path_str=manager_str,
            tells_criteria_b=True, criterion_tuple=(DAMPING, OWN, *more),
            analysis_dict=lambda analysis=analysis: {"S": [analysis]})
            for path_str, manager_str, analysis, more in (
                ("1", "/x/a.m", OWN_MAP, ()),
                ("2", "/x/b.m", MAP, (dataclasses.replace(
                    DAMPING, satisfactory_f=0.6),)))}
        with mock.patch("model.documentation.read_case",
                        side_effect=lambda path_str, _: case_dict[path_str]):
            run.find_changes(["1", "2"])
        self.assertEqual(run.changed_dict,
                         {"a+b, models": ["Poles map a", "Poles map"]})
        self.assertFalse(run.has_documents_left())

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
