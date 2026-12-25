"""Tests of the plant linear models and of the index (HLFR-00012 to 17)."""

import math
import os
import tempfile
import unittest

from tests.mat_samples import write_cells, write_model
from tests.support import covers

from model.files import FileProblem, path_with_prefix
from model.mat_cells import cell_rows, read_mat_file
from model.model_index import (
    IndexCreation, ModelIndex, read_index, write_index)
from model.plant_models import (
    find_plant_models, is_plant_model, read_seed_variables)


class ModelIndexTest(unittest.TestCase):
    """Create indexes of small models in a temporary folder."""

    def setUp(self) -> None:
        """Make the folder of the models.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name

    def create(self, variable_list: list = None) -> IndexCreation:
        """Read all the models of the folder.

        Inputs:
            variable_list: the variables, or None for flap and Alt.
        Outputs: the finished creation.
        """
        creation = IndexCreation(variable_list or ["flap", "Alt"],
                                 self.folder_str,
                                 find_plant_models(self.folder_str))
        while not creation.is_finished():
            creation.process_next()
        return creation

    @covers("LLFR-00019")
    def test_the_names_of_plant_models(self) -> None:
        """Only .mat files that start with plm count, in any case.

        Inputs: none.
        Outputs: none.
        """
        for name_str, expected_b in (
                ("plm_a.mat", True), ("PLM_A.MAT", True), ("plm.mat", True),
                ("aplm.mat", False), ("plm_a.m", False), ("plm.mat.txt",
                                                          False)):
            with self.subTest(name=name_str):
                self.assertEqual(is_plant_model("/x/" + name_str),
                                 expected_b)

    @covers("LLFR-00028", "LLFR-00096")
    def test_models_of_every_depth_are_found(self) -> None:
        """Subfolders of every depth count, and repeated names too.

        Inputs: none.
        Outputs: none.
        """
        for path_str in ("plm_b.mat", "a/plm_a.mat", "a/b/c/d/plm_a.mat",
                         "a/other.mat"):
            write_model(self.folder_str, path_str, 1.0, 2.0)
        self.assertEqual(find_plant_models(self.folder_str),
                         ["a/b/c/d/plm_a.mat", "a/plm_a.mat", "plm_b.mat"])

    @covers("LLFR-00026", "LLFR-00135")
    def test_a_seed_needs_y_trim_with_two_columns(self) -> None:
        """The seed gives its variables, or is refused with a reason.

        Inputs: none.
        Outputs: none.
        """
        good_str = write_model(self.folder_str, "plm_a.mat", 1.0, 2.0)
        self.assertEqual(read_seed_variables(good_str), ["flap", "Alt"])
        for matrix_dict in ({"other": [["a", 1.0]]},
                            {"y_trim": [["a", 1.0, 2.0]]},
                            {"y_trim": [["a"]]}):
            with self.subTest(matrix=matrix_dict):
                path_str = write_cells(
                    os.path.join(self.folder_str, "plm_x.mat"), matrix_dict)
                with self.assertRaisesRegex(FileProblem, "y_trim"):
                    read_seed_variables(path_str)

    @covers("LLFR-00027", "LLFR-00029")
    def test_values_are_exact_whatever_their_row(self) -> None:
        """Each value comes from the row of its name, without rounding.

        Inputs: none.
        Outputs: none.
        """
        write_cells(os.path.join(self.folder_str, "plm_a.mat"), {
            "y_trim": [["Alt", 0.123456789], ["x", "text"], ["flap", 7]]})
        self.assertEqual(self.create().value_dict,
                         {"plm_a.mat": [7.0, 0.123456789]})

    @covers("LLFR-00030", "LLFR-00031", "LLFR-00032", "LLFR-00039",
            "LLFR-00040")
    def test_the_skipped_models_and_their_reasons(self) -> None:
        """Incomplete, wrong and damaged models go to the warning list.

        Inputs: none.
        Outputs: none.
        """
        write_model(self.folder_str, "plm_good.mat", 1.0, 2.0)
        write_model(self.folder_str, "plm_less.mat", 1.0)
        for name_str, value in (("text", "high"), ("nan", math.nan),
                                ("inf", math.inf), ("minus", -math.inf)):
            write_model(self.folder_str, f"plm_{name_str}.mat", 1.0, value)
        write_cells(os.path.join(self.folder_str, "plm_none.mat"),
                    {"other": [[1.0]]})
        with open(os.path.join(self.folder_str, "plm_bad.mat"),
                  "wb") as bad_file:
            bad_file.write(b"not a MAT file")
        creation = self.create()
        self.assertEqual(list(creation.value_dict), ["plm_good.mat"])
        self.assertEqual(dict(creation.warning_list), {
            "plm_less.mat": "missing variables: Alt",
            "plm_text.mat": "value that isn't a number: Alt",
            "plm_nan.mat": "value that isn't a number: Alt",
            "plm_inf.mat": "value that isn't a number: Alt",
            "plm_minus.mat": "value that isn't a number: Alt",
            "plm_none.mat": "no y_trim",
            "plm_bad.mat": "file that can't be read"})

    @covers("LLFR-00034", "LLFR-00039")
    def test_the_first_of_the_repeated_names_is_used(self) -> None:
        """The first path in alphabetical order enters the index.

        Inputs: none.
        Outputs: none.
        """
        write_model(self.folder_str, "b/plm_a.mat", 2.0, 2.0)
        write_model(self.folder_str, "a/plm_a.mat", 1.0, 1.0)
        creation = self.create()
        self.assertEqual(creation.value_dict, {"plm_a.mat": [1.0, 1.0]})
        self.assertEqual(creation.warning_list,
                         [("b/plm_a.mat", "repeated file name")])

    @covers("LLFR-00035", "LLFR-00036", "LLFR-00154")
    def test_the_index_file_holds_its_cell_matrices(self) -> None:
        """The first one is named index and starts with the text model.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(self.folder_str, "Index_a.mat")
        index = ModelIndex(["flap", "Alt"], {"plm_a.mat": [1.0, 0.1234567]})
        write_index(path_str, index)
        content_dict = read_mat_file(path_str)
        self.assertEqual(list(content_dict), ["index", "ranges"])
        self.assertEqual(cell_rows(content_dict["ranges"]),
                         [["variable", "minimum", "maximum"],
                          ["flap", 1.0, 1.0],
                          ["Alt", 0.1234567, 0.1234567]])
        self.assertEqual(cell_rows(content_dict["index"]),
                         [["model", "flap", "Alt"],
                          ["plm_a.mat", 1.0, 0.1234567]])
        self.assertEqual(read_index(path_str), index)

    @covers("LLFR-00097", "LLFR-00135")
    def test_a_file_that_is_not_an_index_is_refused(self) -> None:
        """Other matrices, damaged values and other files are refused.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(self.folder_str, "Index_a.mat")
        for matrix_dict in ({"other": [["model", "a"], ["m", 1.0]]},
                            {"index": [["model", "a"]]},
                            {"index": [["model", "a", "a"],
                                       ["m", 1.0, 2.0]]},
                            {"index": [["model", "a"], ["m", 1.0],
                                       ["m", 2.0]]},
                            {"index": [["model", "a"], ["m", "x"]]}):
            with self.subTest(matrix=matrix_dict):
                write_cells(path_str, matrix_dict)
                with self.assertRaises(FileProblem):
                    read_index(path_str)
        with open(path_str, "wb") as empty_file:
            empty_file.write(b"")
        with self.assertRaises(FileProblem):
            read_index(path_str)

    @covers("LLFR-00059")
    def test_the_distinct_values_are_rounded(self) -> None:
        """Values that are equal after rounding count once, in order.

        Inputs: none.
        Outputs: none.
        """
        index = ModelIndex(["a"], {"x": [10.0004], "y": [0.0], "z": [10.0],
                                   "w": [-0.0001]})
        self.assertEqual(index.distinct_values("a"), [0.0, 10.0])

    @covers("LLFR-00152", "LLFR-00154", "LLFR-00185")
    def test_the_range_of_a_variable(self) -> None:
        """It comes from the file or, in an older file, from the models.

        Inputs: none.
        Outputs: none.
        """
        index = ModelIndex(["a", "b"], {"x": [5.0, 1.0], "y": [-2.0004, 1.0],
                                        "z": [10.0006, 1.0]})
        self.assertEqual(index.value_range("a"), (-2.0004, 10.0006))
        self.assertEqual(index.value_range("b"), (1.0, 1.0))
        path_str = os.path.join(self.folder_str, "Index_a.mat")
        row_list = [["model", "a"], ["m", 1.0], ["n", 2.0]]
        title_list = ["variable", "minimum", "maximum"]
        for range_list, expected_tuple in (
                ([title_list, ["a", 0.5, 9.0]], (0.5, 9.0)),
                ([title_list, ["b", 0.5, 9.0]], (1.0, 2.0)),
                ([title_list, ["a", "x", 9.0]], (1.0, 2.0)),
                ([["x", "y", "z"], ["a", 0.5, 9.0]], (1.0, 2.0)),
                ([title_list, ["a", 5.0, -5.0]], (1.0, 2.0)),
                ([["variable"], ["a"]], (1.0, 2.0)),
                ([[], []], (1.0, 2.0))):
            write_cells(path_str, {"index": row_list, "ranges": range_list})
            self.assertEqual(read_index(path_str).value_range("a"),
                             expected_tuple)
        write_cells(path_str, {"index": row_list})
        self.assertEqual(read_index(path_str).value_range("a"), (1.0, 2.0))

    @covers("LLFR-00037", "LLFR-00093")
    def test_the_prefix_is_added_only_when_missing(self) -> None:
        """The names get their prefix and the ending of a MAT file.

        Inputs: none.
        Outputs: none.
        """
        for name_str, prefix_str, expected_str in (
                ("a.mat", "Index_", "Index_a.mat"),
                ("Index_a.mat", "Index_", "Index_a.mat"),
                ("low", "EnvFilter_", "EnvFilter_low.mat"),
                ("EnvFilter_low.mat", "EnvFilter_", "EnvFilter_low.mat")):
            with self.subTest(name=name_str):
                self.assertEqual(
                    path_with_prefix(os.path.join("d", name_str),
                                     prefix_str),
                    os.path.join("d", expected_str))


if __name__ == "__main__":
    unittest.main()
