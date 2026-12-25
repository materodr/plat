"""Tests of the index creation (HLFR-00008 to 18)."""

import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import write_cells, write_model
from tests.support import covers

from controller import index_controller
from controller.index_controller import IndexController
from model.model_index import read_index


def run_to_the_end(creation) -> bool:
    """Process every model, as the progress window does.

    Inputs:
        creation: the IndexCreation.
    Outputs: True, because nobody cancels.
    """
    while not creation.is_finished():
        creation.process_next()
    return True


class IndexControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Write two models and a seed outside their folder.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.folder_str = os.path.join(folder.name, "models")
        self.seed_str = write_model(folder.name, "plm_seed.mat", 9.0, 9.0)
        self.model_list = [write_model(self.folder_str, "plm_a.mat",
                                       1.0, 2.0),
                           write_model(self.folder_str, "plm_b.mat",
                                       3.0, 4.0)]
        self.index_str = os.path.join(folder.name, "Index_a.mat")
        self.view = mock.Mock()
        self.view.ask_seed_model.return_value = self.seed_str
        self.view.ask_index_folder.return_value = self.folder_str
        self.view.ask_index_models.return_value = self.model_list
        self.view.ask_index_to_save.return_value = os.path.join(
            folder.name, "a.mat")
        self.view.run_creation.side_effect = run_to_the_end
        self.file_saved = mock.Mock()
        self.controller = IndexController(self.view, self.file_saved)

    @covers("LLFR-00015", "LLFR-00016", "LLFR-00021", "LLFR-00022",
            "LLFR-00037")
    def test_an_index_of_a_folder(self) -> None:
        """The seed gives only the variables, and the name its prefix.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(self.controller.can_start())
        self.controller.choose_seed()
        self.assertFalse(self.controller.can_start())
        self.controller.choose_folder()
        self.assertTrue(self.controller.can_start())
        self.controller.start()
        self.assertEqual(read_index(self.index_str).value_dict,
                         {"plm_a.mat": [1.0, 2.0], "plm_b.mat": [3.0, 4.0]})
        self.view.show_index_result.assert_called_once_with(
            self.index_str, 2, [])
        self.file_saved.assert_called_once_with(self.index_str)

    @covers("LLFR-00017", "LLFR-00018", "LLFR-00020")
    def test_selected_files_replace_the_folder(self) -> None:
        """Only the plant models of the selection are used.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_folder()
        other_str = os.path.join(self.folder_str, "other.mat")
        self.view.ask_index_models.return_value = [self.model_list[1],
                                                   other_str]
        self.controller.choose_files()
        self.assertEqual(self.controller.path_list, ["plm_b.mat"])
        self.assertIn("plm",
                      self.view.show_file_problem.call_args.args[1])
        self.view.ask_index_models.return_value = [other_str]
        self.controller.choose_files()
        self.assertEqual(self.controller.path_list, ["plm_b.mat"])
        self.controller.choose_folder()
        self.assertEqual(self.controller.path_list,
                         ["plm_a.mat", "plm_b.mat"])

    @covers("LLFR-00020", "LLFR-00026", "LLFR-00135")
    def test_a_wrong_seed_is_refused(self) -> None:
        """The earlier seed stays, and the message names the file.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_seed()
        wrong_list = [
            write_model(self.root_str, "seed.mat", 1.0, 2.0),
            write_cells(os.path.join(self.root_str, "plm_x.mat"),
                        {"other": [[1.0]]}),
            os.path.join(self.root_str, "plm_missing.mat")]
        for path_str in wrong_list:
            with self.subTest(path=path_str):
                self.view.ask_seed_model.return_value = path_str
                self.controller.choose_seed()
                self.assertEqual(
                    self.view.show_file_problem.call_args.args[0], path_str)
                self.assertEqual(self.controller.seed_path_str,
                                 self.seed_str)

    @covers("LLFR-00016")
    def test_a_folder_without_models_is_refused(self) -> None:
        """The user is told, and nothing is chosen.

        Inputs: none.
        Outputs: none.
        """
        empty_str = os.path.join(self.root_str, "empty")
        os.mkdir(empty_str)
        self.view.ask_index_folder.return_value = empty_str
        self.controller.choose_folder()
        self.view.show_file_problem.assert_called_once()
        self.assertEqual(self.controller.path_list, [])

    @covers("LLFR-00023", "LLFR-00025", "LLFR-00038")
    def test_nothing_is_written_when_the_user_cancels(self) -> None:
        """Cancelling the name, the replacement or the reading stops it.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_seed()
        self.controller.choose_folder()
        self.view.ask_index_to_save.return_value = ""
        self.controller.start()
        self.view.run_creation.assert_not_called()
        self.view.ask_index_to_save.return_value = os.path.join(
            self.root_str, "a.mat")
        self.view.run_creation.side_effect = None
        self.view.run_creation.return_value = False
        self.controller.start()
        self.assertFalse(os.path.exists(self.index_str))
        with open(self.index_str, "wb"):
            pass
        self.view.run_creation.reset_mock()
        self.view.ask_replacement.return_value = False
        self.controller.start()
        self.view.ask_replacement.assert_called_once_with(self.index_str)
        self.view.run_creation.assert_not_called()

    @covers("LLFR-00033")
    def test_no_model_left(self) -> None:
        """The warning list is shown and no file is written.

        Inputs: none.
        Outputs: none.
        """
        for path_str in self.model_list:
            write_model(self.folder_str, os.path.basename(path_str), 1.0)
        self.controller.choose_seed()
        self.controller.choose_folder()
        self.controller.start()
        path_str, count_i, warning_list = (
            self.view.show_index_result.call_args.args)
        self.assertEqual((path_str, count_i, len(warning_list)), ("", 0, 2))
        self.assertFalse(os.path.exists(self.index_str))

    @covers("LLFR-00038")
    def test_another_form_of_the_same_path_asks_nothing(self) -> None:
        """Windows can write the same folder with other separators.

        Inputs: none.
        Outputs: none.
        """
        ask_replacement = mock.Mock(return_value=False)
        chosen_str = os.path.join(self.root_str, "Index_b.mat")
        with open(chosen_str, "wb"):
            pass
        other_str = f"{self.root_str}//Index_b.mat"
        with mock.patch("controller.index_controller.path_with_prefix",
                        return_value=other_str):
            self.assertEqual(index_controller.ask_prefixed_path(
                chosen_str, "Index_", ask_replacement), other_str)
        ask_replacement.assert_not_called()


if __name__ == "__main__":
    unittest.main()
