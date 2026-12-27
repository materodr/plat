"""Tests of the filtering panel and the filter batch (HLFR-00046 to 66)."""

import itertools
import os
import tempfile
import unittest
from unittest import mock

from tests.mat_samples import (
    write_model, write_sample_filter, write_sample_index)
from tests.support import covers

from controller.filtering_controller import FilteringController
from controller.session_controller import SessionController
from model.filtering import FilterData
from model.session import FilterChoice, Session
from model.session_file import read_filter_batch, write_filter_batch


class FilteringControllerTest(unittest.TestCase):
    """Run the controller with a view that answers for the user."""

    def setUp(self) -> None:
        """Write two models, their index and a filter.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name
        self.folder_str = os.path.join(folder.name, "models")
        write_model(self.folder_str, "plm_a.mat", 0.0, 1.0)
        write_model(self.folder_str, "plm_b.mat", 10.0, 2.0)
        self.index_str = write_sample_index(
            os.path.join(folder.name, "Index_a.mat"),
            {"plm_a.mat": [0.0, 1.0], "plm_b.mat": [10.0, 2.0]})
        self.filter_str = write_sample_filter(
            os.path.join(folder.name, "EnvFilter_a.mat"), [0.0, 10.0])
        self.batch_str = os.path.join(folder.name, "a.platbatch")
        self.view = mock.Mock()
        self.view.ask_model_folder.return_value = self.folder_str
        self.view.ask_index_to_use.return_value = self.index_str
        self.view.ask_filter_to_use.return_value = self.filter_str
        self.view.ask_batch_to_save.return_value = self.batch_str
        self.view.ask_batch_to_open.return_value = self.batch_str
        self.session_view = mock.Mock()
        self.session_controller = SessionController(self.session_view)
        self.controller = FilteringController(self.session_controller,
                                              self.view)

    def choose_all(self) -> None:
        """Choose the folder, the index and the filter.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_folder()
        self.controller.choose_index()
        self.controller.choose_envelope_filter()

    def last_count(self) -> int:
        """Return the number of models that pass both filters.

        Inputs: none.
        Outputs: the number.
        """
        return len(self.controller.result.configuration_list)

    @covers("LLFR-00095", "LLFR-00121", "LLFR-00125")
    def test_each_choice_updates_the_numbers(self) -> None:
        """A new filter is all ticked, and each tick changes the number.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        choice = self.controller.current_choice()
        self.assertEqual(choice, FilterChoice(
            self.folder_str, self.index_str, self.filter_str,
            ("flap0", "flap10")))
        self.assertEqual(self.last_count(), 2)
        self.controller.set_tick("flap0", False)
        self.assertEqual(self.last_count(), 1)
        self.controller.set_tick("flap10", False)
        self.assertEqual(self.last_count(), 0)
        self.controller.set_tick("flap10", True)
        self.controller.set_tick("flap0", True)
        self.assertEqual(self.controller.current_choice(), choice)
        self.assertIs(self.view.show_choices.call_args.args[2],
                      self.controller.result)

    @covers("LLFR-00115", "LLFR-00121", "LLFR-00125", "LLFR-00130",
            "LLFR-00255")
    def test_the_choices_can_come_in_any_order(self) -> None:
        """The last of the three choices brings the same numbers.

        Inputs: none.
        Outputs: none.
        """
        controller = self.controller
        for action_tuple in itertools.permutations((
                controller.choose_folder, controller.choose_index,
                controller.choose_envelope_filter)):
            with self.subTest(order=[action.__name__
                                     for action in action_tuple]):
                self.session_controller.change_session(
                    Session(), FilterData())
                for action in action_tuple:
                    action()
                self.assertEqual(
                    controller.current_choice(), FilterChoice(
                        self.folder_str, self.index_str, self.filter_str,
                        ("flap0", "flap10")))
                self.assertEqual(self.last_count(), 2)
        self.session_controller.change_session(Session(), FilterData())
        controller.choose_envelope_filter()
        controller.choose_folder()
        self.assertIsNone(controller.result.envelope_list)
        controller.add_to_batch()
        self.assertEqual(
            self.session_controller.session.filter_batch_tuple, ())
        self.view.show_file_problem.assert_not_called()

    @covers("LLFR-00097", "LLFR-00116", "LLFR-00117")
    def test_a_wrong_file_changes_nothing(self) -> None:
        """The earlier choice stays, and the user is told.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        choice = self.controller.current_choice()
        self.view.ask_index_to_use.return_value = self.filter_str
        self.controller.choose_index()
        self.view.ask_filter_to_use.return_value = self.index_str
        self.controller.choose_envelope_filter()
        self.view.ask_filter_to_use.return_value = write_sample_filter(
            os.path.join(self.root_str, "EnvFilter_b.mat"), [0.0],
            envelope_str="Mach")
        self.controller.choose_envelope_filter()
        self.assertEqual(self.controller.current_choice(), choice)
        self.assertEqual(self.view.show_file_problem.call_count, 3)
        self.assertIn("Mach", self.view.show_file_problem.call_args.args[1])

    @covers("LLFR-00117")
    def test_a_new_index_can_refuse_the_filter(self) -> None:
        """The filter leaves the choices when the index lacks a variable.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        self.view.ask_index_to_use.return_value = write_sample_index(
            os.path.join(self.root_str, "Index_b.mat"),
            {"plm_a.mat": [0.0]}, ["flap"])
        self.controller.choose_index()
        self.assertEqual(
            self.controller.current_choice(),
            FilterChoice(self.folder_str,
                         self.view.ask_index_to_use.return_value))
        self.assertIn("Alt", self.view.show_file_problem.call_args.args[1])

    @covers("LLFR-00125")
    def test_a_file_saved_again_updates_the_numbers(self) -> None:
        """The ticks stay unless the configurations changed.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        self.controller.set_tick("flap10", False)
        write_sample_filter(self.filter_str, [0.0, 10.0], (5.0, 6.0))
        self.controller.file_saved(self.filter_str)
        self.assertEqual(self.controller.result.envelope_list, [])
        self.assertEqual(self.controller.current_choice().ticked_name_tuple,
                         ("flap0",))
        write_sample_filter(self.filter_str, [0.0, 10.0, 20.0])
        self.controller.file_saved(self.filter_str)
        self.assertEqual(self.controller.current_choice().ticked_name_tuple,
                         ("flap0", "flap10", "flap20"))

    @covers("LLFR-00100")
    def test_the_lists_of_models(self) -> None:
        """A number opens its list; an unknown number opens nothing.

        Inputs: none.
        Outputs: none.
        """
        self.controller.show_models("folder_list", "Models")
        self.view.show_models.assert_not_called()
        self.controller.choose_folder()
        self.controller.show_models("folder_list", "Models")
        self.view.show_models.assert_called_once_with(
            "Models", [("Models", [("plm_a.mat", "plm_a.mat"),
                                   ("plm_b.mat", "plm_b.mat")])], None)

    @covers("LLFR-00121", "LLFR-00164")
    def test_a_click_on_a_number_reads_the_disk_again(self) -> None:
        """Moved models and a changed filter are in the new list.

        Inputs: none.
        Outputs: none.
        """
        def listed(field_str: str) -> list:
            """Click a number.

            Inputs:
                field_str: its list in FilterResult.
            Outputs: the paths in each tab of the window.
            """
            self.controller.show_models(field_str, "Models")
            return [[path_str or name_str for name_str, path_str in models]
                    for _, models in self.view.show_models.call_args.args[1]]

        self.choose_all()
        self.controller.set_tick("flap10", False)
        session = self.session_controller.session
        os.makedirs(os.path.join(self.folder_str, "x"))
        os.rename(os.path.join(self.folder_str, "plm_a.mat"),
                  os.path.join(self.folder_str, "x", "plm_a.mat"))
        self.assertEqual(listed("folder_list"), [["plm_b.mat",
                                                  "x/plm_a.mat"]])
        os.remove(os.path.join(self.folder_str, "plm_b.mat"))
        self.assertEqual(listed("both_list"),
                         [["x/plm_a.mat"], ["plm_b.mat"], []])
        write_sample_filter(self.filter_str, [0.0, 10.0], (5.0, 6.0))
        self.assertEqual(listed("envelope_list"), [[], ["x/plm_a.mat"]])
        # Reading again is not a change of the user.
        self.assertEqual(self.session_controller.session, session)
        write_sample_filter(self.filter_str, [0.0, 20.0])
        self.assertEqual(listed("configuration_list"), [["x/plm_a.mat"]])
        self.assertEqual(self.controller.current_choice().ticked_name_tuple,
                         ("flap0", "flap20"))

    @covers("LLFR-00165")
    def test_a_lost_file_keeps_the_choices(self) -> None:
        """The user is told, and no list opens.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        session = self.session_controller.session
        result = self.controller.result
        for path_str in (self.filter_str, self.folder_str):
            os.rename(path_str, path_str + "_moved")
            self.controller.show_models("both_list", "Models")
            self.assertEqual(self.view.show_file_problem.call_args.args[0],
                             path_str)
        self.assertEqual(self.view.show_file_problem.call_count, 2)
        self.view.show_models.assert_not_called()
        self.assertEqual(self.session_controller.session, session)
        self.assertEqual(self.controller.result, result)

    @covers("LLFR-00143")
    def test_elements_are_removed_from_the_batch(self) -> None:
        """Only the chosen ones go, and that is an unsaved change.

        Inputs: none.
        Outputs: none.
        """
        self.controller.choose_folder()
        self.controller.add_to_batch()
        self.controller.add_to_batch()
        self.controller.choose_index()
        self.controller.add_to_batch()
        self.assertTrue(self.controller.save_batch())
        choice = self.session_controller.session.choice
        self.controller.remove_from_batch([0, 2])
        self.assertEqual(self.session_controller.session,
                         Session(choice, (FilterChoice(self.folder_str),)))
        self.view.ask_unsaved_batch.return_value = "cancel"
        self.assertFalse(self.controller.may_leave_batch())

    @covers("LLFR-00129", "LLFR-00130", "LLFR-00133", "LLFR-00134")
    def test_the_filter_batch_is_saved_and_opened(self) -> None:
        """The elements keep their order, and the choices don't change.

        Inputs: none.
        Outputs: none.
        """
        self.controller.add_to_batch()
        self.assertEqual(self.session_controller.session, Session())
        self.controller.choose_folder()
        self.controller.add_to_batch()
        self.controller.choose_index()
        self.controller.add_to_batch()
        batch_tuple = (FilterChoice(self.folder_str),
                       FilterChoice(self.folder_str, self.index_str))
        self.assertTrue(self.controller.save_batch())
        self.assertEqual(read_filter_batch(self.batch_str), batch_tuple)
        self.session_view.ask_unsaved_changes.return_value = "discard"
        self.session_controller.new_session()
        self.controller.open_batch()
        self.view.ask_unsaved_batch.assert_not_called()
        self.assertEqual(self.session_controller.session,
                         Session(FilterChoice(), batch_tuple))

    @covers("LLFR-00012")
    def test_opening_asks_about_an_unsaved_batch(self) -> None:
        """Saved in either kind of file, the batch isn't asked about.

        Inputs: none.
        Outputs: none.
        """
        write_filter_batch(self.batch_str, ())
        self.controller.choose_folder()
        self.controller.add_to_batch()
        self.view.ask_unsaved_batch.return_value = "cancel"
        self.controller.open_batch()
        self.view.ask_batch_to_open.assert_not_called()
        self.session_view.ask_session_to_save.return_value = os.path.join(
            self.root_str, "a.plat")
        self.session_controller.save_session()
        self.view.ask_unsaved_batch.reset_mock()
        self.controller.open_batch()
        self.view.ask_unsaved_batch.assert_not_called()
        self.assertEqual(
            self.session_controller.session.filter_batch_tuple, ())

    @covers("LLFR-00009", "LLFR-00010")
    def test_moved_files_of_a_batch(self) -> None:
        """The new path is used everywhere, or nothing changes.

        Inputs: none.
        Outputs: none.
        """
        lost = FilterChoice("/lost/models")
        write_filter_batch(self.batch_str, (lost, lost))
        self.session_view.ask_moved_path.return_value = ""
        self.controller.open_batch()
        self.assertEqual(self.session_controller.session, Session())
        self.session_view.ask_moved_path.return_value = self.folder_str
        self.controller.open_batch()
        self.assertEqual(
            self.session_controller.session.filter_batch_tuple,
            (FilterChoice(self.folder_str),) * 2)

    @covers("LLFR-00134", "LLFR-00135")
    def test_a_wrong_batch_file_is_refused(self) -> None:
        """The message names the file, and the batch stays.

        Inputs: none.
        Outputs: none.
        """
        self.view.ask_batch_to_open.return_value = self.index_str
        self.controller.open_batch()
        self.assertEqual(self.view.show_file_problem.call_args.args[0],
                         self.index_str)

    @covers("LLFR-00006", "LLFR-00008")
    def test_a_session_brings_the_choices_back(self) -> None:
        """New empties the panel and Open fills it again.

        Inputs: none.
        Outputs: none.
        """
        self.choose_all()
        self.controller.set_tick("flap0", False)
        session = self.session_controller.session
        path_str = os.path.join(self.root_str, "a.plat")
        self.session_view.ask_session_to_save.return_value = path_str
        self.session_view.ask_session_to_open.return_value = path_str
        self.session_controller.save_session()
        self.session_controller.new_session()
        self.assertIsNone(self.controller.result.folder_list)
        self.session_controller.open_session()
        self.assertEqual(self.session_controller.session, session)
        self.assertEqual(self.last_count(), 1)
        self.assertFalse(self.session_controller.has_unsaved_changes())


if __name__ == "__main__":
    unittest.main()
