"""Tests of the SISO systems and of the analysis set."""

import unittest

from tests.support import covers

from model.analysis import (
    BROKEN_LOOP_STR, COMMAND_STR, AnalysisElement,
    SisoModel, add_elements, element_text, shared_analyses)

LOOP = SisoModel("BL_at_elevator", BROKEN_LOOP_STR)
COMMAND = SisoModel("vs_cmd_to_vs_fts", COMMAND_STR)


class AnalysisTest(unittest.TestCase):
    """Find the analyses and build the elements."""

    @covers("LLFR-00210", "LLFR-00211")
    def test_the_analyses_follow_the_types(self) -> None:
        """Mixed types show only the analyses that they share.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(shared_analyses([]), ())
        self.assertEqual(shared_analyses([LOOP]), (
            "Bode", "Nichols", "Poles map", "Pole-zero map"))
        self.assertEqual(shared_analyses([COMMAND]), (
            "Step input", "Ramp input", "Poles map", "Pole-zero map"))
        self.assertEqual(shared_analyses([COMMAND, LOOP]),
                         ("Poles map", "Pole-zero map"))
        self.assertEqual(shared_analyses([COMMAND, COMMAND]),
                         shared_analyses([COMMAND]))

    @covers("LLFR-00214", "LLFR-00215", "LLFR-00216", "LLFR-00217")
    def test_elements_are_added_once_and_at_the_end(self) -> None:
        """Each SISO system gets each analysis, without repetitions.

        Inputs: none.
        Outputs: none.
        """
        first_tuple = add_elements((), "/a.m", ["y"], ["Nichols"])
        self.assertEqual(first_tuple, (AnalysisElement(
            manager_path_str="/a.m", siso_name_str="y",
            analysis_name_str="Nichols"),))
        analysis_set_tuple = add_elements(first_tuple, "/a.m", ["x", "y"],
                                          ["Bode", "Nichols"])
        self.assertEqual(analysis_set_tuple, (
            AnalysisElement("/a.m", "y", "Nichols"),
            AnalysisElement("/a.m", "x", "Bode"),
            AnalysisElement("/a.m", "x", "Nichols"),
            AnalysisElement("/a.m", "y", "Bode")))
        self.assertEqual(
            len(add_elements(analysis_set_tuple, "/b.m", ["y"], ["Bode"])), 5)

    @covers("LLFR-00218")
    def test_the_text_has_the_manager_the_model_and_the_analysis(
            self) -> None:
        """The text follows the example of the requirement.

        Inputs: none.
        Outputs: none.
        """
        element = AnalysisElement("/x/vs_analysis_model_manager.m",
                                  "BL_at_elevator", "Nichols")
        self.assertEqual("".join(element_text(element)),
                         "vs_analysis_model_manager, BL_at_elevator, "
                         "Nichols")


if __name__ == "__main__":
    unittest.main()
