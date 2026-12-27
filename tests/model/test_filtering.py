"""Tests of the filters of the filtering panel (HLFR-00047 to 61)."""

import os
import tempfile
import unittest

from tests.mat_samples import (
    write_model, write_sample_filter, write_sample_index)
from tests.support import covers

from model.filtering import (
    FilterData, filter_models, load_choice, rejection_reasons)
from model.session import FilterChoice


class FilteringTest(unittest.TestCase):
    """Filter four models, one of them with a repeated name."""

    def setUp(self) -> None:
        """Write the models, their index and a filter.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.folder_str = os.path.join(folder.name, "models")
        for path_str in ("plm_a.mat", "x/plm_a.mat", "x/plm_b.mat",
                         "plm_new.mat"):
            write_model(self.folder_str, path_str, 0.0, 0.0)
        self.index_str = write_sample_index(
            os.path.join(folder.name, "Index_a.mat"),
            {"plm_a.mat": [0.0004, 1000.0], "plm_b.mat": [10.0, 3000.0],
             "plm_lost.mat": [0.0, 1000.0]})
        self.filter_str = write_sample_filter(
            os.path.join(folder.name, "EnvFilter_a.mat"), [0.0, 10.0, 20.0],
            (1000.0, 3000.0))

    def names(self, *choice_tuple) -> list:
        """Filter with some choices.

        Inputs:
            choice_tuple: the fields of FilterChoice.
        Outputs: the relative paths, or names, of each list; None for a
            number that isn't known.
        """
        choice, filter_data, _ = load_choice(FilterChoice(*choice_tuple))
        result = filter_models(filter_data, choice.ticked_name_tuple)
        return [None if model_list is None
                else [path_str or name_str
                      for name_str, path_str in model_list]
                for model_list in vars(result).values()]

    @covers("LLFR-00096", "LLFR-00123", "LLFR-00126")
    def test_without_an_index_every_model_passes(self) -> None:
        """Repeated names count, and the later numbers repeat the first.

        Inputs: none.
        Outputs: none.
        """
        path_list = ["plm_a.mat", "plm_new.mat", "x/plm_a.mat",
                     "x/plm_b.mat"]
        self.assertEqual(self.names(self.folder_str),
                         [path_list, path_list, None, None, path_list,
                          None, path_list])
        self.assertEqual(self.names(), [None] * 7)

    @covers("LLFR-00115", "LLFR-00255")
    def test_a_filter_without_an_index_waits(self) -> None:
        """Its configurations are known, but not which models pass.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(
            self.names(self.folder_str, "", self.filter_str)[4:],
            [None] * 3)
        self.assertEqual(
            len(self.names(self.folder_str, "", self.filter_str)[0]), 4)
        choice = FilterChoice("", "", self.filter_str, ("flap10",))
        usable_choice, filter_data, problem_list = load_choice(choice)
        self.assertEqual((usable_choice, problem_list), (choice, []))
        self.assertEqual(list(filter_data.name_dict.values()),
                         ["flap0", "flap10", "flap20"])

    @covers("LLFR-00034", "LLFR-00098", "LLFR-00099", "LLFR-00102",
            "LLFR-00124", "LLFR-00126")
    def test_the_index_and_the_folder_are_compared(self) -> None:
        """Each name counts once, with its first path.

        Inputs: none.
        Outputs: none.
        """
        both_list = ["plm_a.mat", "x/plm_b.mat"]
        self.assertEqual(
            self.names(self.folder_str, self.index_str)[1:],
            [both_list, ["plm_lost.mat"], ["plm_new.mat"], both_list,
             None, both_list])

    @covers("LLFR-00118", "LLFR-00119", "LLFR-00120", "LLFR-00160",
            "LLFR-00161")
    def test_the_two_filters(self) -> None:
        """Rounded values, equal limits and ticks decide what passes.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(
            self.names(self.folder_str, self.index_str, self.filter_str,
                       ("flap10", "flap20"))[4:],
            [["plm_a.mat", "x/plm_b.mat"], [], ["x/plm_b.mat"]])
        write_sample_filter(self.filter_str, [0.0, 5.0])
        self.assertEqual(
            self.names(self.folder_str, self.index_str, self.filter_str,
                       ("flap0", "flap5"))[4:],
            [["plm_a.mat"], ["x/plm_b.mat"], ["plm_a.mat"]])
        _, filter_data, _ = load_choice(FilterChoice(
            self.folder_str, self.index_str, self.filter_str))
        self.assertEqual(rejection_reasons(filter_data, "plm_a.mat"), [])
        self.assertIn("flap 10",
                      rejection_reasons(filter_data, "plm_b.mat")[0])

    @covers("LLFR-00097", "LLFR-00116", "LLFR-00117", "LLFR-00135")
    def test_files_that_can_not_be_used_leave_the_choices(self) -> None:
        """Each problem names its file, and the rest stays.

        Inputs: none.
        Outputs: none.
        """
        choice, _, problem_list = load_choice(FilterChoice(
            self.folder_str, self.filter_str, self.filter_str, ("flap0",)))
        self.assertEqual(choice, FilterChoice(
            self.folder_str, "", self.filter_str, ("flap0",)))
        self.assertEqual([path_str for path_str, _ in problem_list],
                         [self.filter_str])
        write_sample_filter(self.filter_str, [0.0], envelope_str="Mach")
        choice, _, problem_list = load_choice(FilterChoice(
            self.folder_str, self.index_str, self.filter_str))
        self.assertEqual(choice,
                         FilterChoice(self.folder_str, self.index_str))
        self.assertIn("Mach", problem_list[0][1])

    @covers("LLFR-00123")
    def test_nothing_chosen(self) -> None:
        """An empty choice has no data and no problem.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(load_choice(FilterChoice()),
                         (FilterChoice(), FilterData(), []))


if __name__ == "__main__":
    unittest.main()
