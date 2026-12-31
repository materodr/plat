"""Test the names of the files of an execution."""

import datetime
import os
import tempfile
import unittest

from model.result_files import (
    date_of, date_text, find_results, remove_empty_folders, with_date,
    without_date)
from tests.support import covers


class ResultFilesTest(unittest.TestCase):
    """Check the dates and which files can be cleared."""

    @covers("LLFR-00406", "LLFR-00318")
    def test_the_date(self) -> None:
        """It is written, read and compared by time, not by letters.

        Inputs: none.
        Outputs: none.
        """
        date_str = date_text(datetime.datetime(2026, 12, 27, 13, 5))
        self.assertEqual(date_str, "_Dec-27-2026_13h05")
        name_str = with_date("/x.y/Siso_Matrix_a.b.mat", date_str)
        self.assertEqual(name_str,
                         "/x.y/Siso_Matrix_a.b_Dec-27-2026_13h05.mat")
        self.assertEqual(without_date(name_str), "/x.y/Siso_Matrix_a.b.mat")
        self.assertEqual(date_of(name_str), (2026, 12, 27, 13, 5))
        self.assertEqual(sorted([
            "a_Jan-02-2027_00h00.mat", "a_Dec-27-2026_13h05.mat", "a.mat",
            "a_Apr-30-2026_23h59.mat"], key=date_of), [
                "a.mat", "a_Apr-30-2026_23h59.mat",
                "a_Dec-27-2026_13h05.mat", "a_Jan-02-2027_00h00.mat"])

    @covers("LLFR-00408", "LLFR-00410")
    def test_what_can_be_cleared(self) -> None:
        """Other files stay, and so do the folders that have them.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as root_str:
            for name_str in (
                    "Siso_Matrix_top.mat", "a/Siso_Matrix_a.mat",
                    "a/BL_Bode_Dec-27-2026_13h05.png", "a/BL_Poles_map.png",
                    "a/.DS_Store", "b/photo.png",
                    "b/Envelope_image_1_Dec-27-2026_13h05.png",
                    "b/Envelope_image_x_Dec-27-2026_13h05.png",
                    "b/PartialKPIMatrix_b_2_Dec-27-2026_13h05.mat",
                    "b/AnalysisData_b_Dec-27-2026_13h05.mat", "b/Index_b.mat",
                    "c/BL_Nichols.png", "a/deep/Siso_Matrix_x.mat"):
                path_str = os.path.join(root_str, name_str)
                os.makedirs(os.path.dirname(path_str), exist_ok=True)
                open(path_str, "w").close()
            path_list = find_results(root_str)
            self.assertEqual([os.path.relpath(path_str, root_str)
                              .replace(os.sep, "/")
                              for path_str in path_list], [
                "a/BL_Bode_Dec-27-2026_13h05.png", "a/Siso_Matrix_a.mat",
                "b/AnalysisData_b_Dec-27-2026_13h05.mat",
                "b/Envelope_image_1_Dec-27-2026_13h05.png",
                "b/PartialKPIMatrix_b_2_Dec-27-2026_13h05.mat"])
            for path_str in path_list:
                os.unlink(path_str)
            os.unlink(os.path.join(root_str, "a/BL_Poles_map.png"))
            remove_empty_folders(path_list)
            self.assertTrue(os.path.isdir(os.path.join(root_str, "a")))
            os.unlink(os.path.join(root_str, "a/deep/Siso_Matrix_x.mat"))
            os.rmdir(os.path.join(root_str, "a/deep"))
            remove_empty_folders(path_list)
            self.assertEqual(sorted(os.listdir(root_str)),
                             ["Siso_Matrix_top.mat", "b", "c"])

    @covers("LLFR-00408")
    def test_the_files_of_the_user_stay(self) -> None:
        """A name that an execution never gives isn't cleared.

        Inputs: none.
        Outputs: none.
        """
        date_str = "_Dec-27-2026_13h05"
        with tempfile.TemporaryDirectory() as root_str:
            os.makedirs(os.path.join(root_str, "a"))
            for name_str in (
                    f"Siso_Matrix_a{date_str}.mat", "Siso_Matrix_a.mat",
                    "my_Bode_from_flight_test.png",
                    "AnalysisData_flight_test.mat"):
                open(os.path.join(root_str, "a", name_str), "w").close()
            self.assertEqual(
                [os.path.basename(path_str)
                 for path_str in find_results(root_str)],
                ["Siso_Matrix_a.mat", f"Siso_Matrix_a{date_str}.mat"])


if __name__ == "__main__":
    unittest.main()
