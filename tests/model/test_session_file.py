"""Tests of the session and its file (HLFR-00004, HLFR-00005)."""

import json
import os
import stat
import tempfile
import unittest
from unittest import mock

from tests.support import covers

from model.analysis import AnalysisElement
from model.files import FileProblem
from model.session import (
    PDF_FORMAT_STR, WORD_FORMAT_STR, DocumentationChoice, FilterChoice,
    Session, missing_paths, with_new_paths)
from model.session_file import (
    elements_from_list, read_filter_set, read_session, write_filter_set,
    write_session)

FULL_CHOICE = FilterChoice("/models", "/files/Index_a.mat",
                           "/files/EnvFilter_a.mat",
                           ("flap0_slat0", "flap10_slat20"))
FULL_SESSION = Session(FULL_CHOICE, (FULL_CHOICE, FilterChoice("/ção"),
                                     FilterChoice("/m\udcff")))


class SessionFileTest(unittest.TestCase):
    """Check what a session file holds and which files are refused."""

    def setUp(self) -> None:
        """Make a temporary folder.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.path_str = os.path.join(folder.name, "a.plat")

    @covers("LLFR-00007", "LLFR-00008")
    def test_a_session_comes_back_as_it_was_saved(self) -> None:
        """Paths, ticks and set survive a save and an opening.

        Inputs: none.
        Outputs: none.
        """
        for session in (FULL_SESSION, Session()):
            write_session(self.path_str, session)
            self.assertEqual(read_session(self.path_str), session)

    @covers("LLFR-00816", "LLFR-00434")
    def test_the_formats_of_earlier_versions(self) -> None:
        """One format was a text, and the order doesn't matter.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, Session())
        with open(self.path_str, encoding="utf-8") as session_file:
            content_dict = json.load(session_file)
        both_tuple = (PDF_FORMAT_STR, WORD_FORMAT_STR)
        for value, format_tuple in (
                ("word", (WORD_FORMAT_STR,)), ("pdf", (PDF_FORMAT_STR,)),
                (["word", "pdf"], both_tuple), ([], ())):
            content_dict["documentation"] = {"format": value}
            with open(self.path_str, "w", encoding="utf-8") as session_file:
                json.dump(content_dict, session_file)
            self.assertEqual(read_session(self.path_str)
                             .documentation.format_tuple, format_tuple)

    @covers("LLFR-00434", "LLFR-00443", "LLFR-00444", "LLFR-00447")
    def test_the_choices_of_the_documentation(self) -> None:
        """They come back, are those of the start or are refused.

        Inputs: none.
        Outputs: none.
        """
        session = Session(documentation=DocumentationChoice(
            "/results", (PDF_FORMAT_STR, WORD_FORMAT_STR), True,
            "/x/EnvFilter_s.mat", "/x/SummaryTableDefinition_d.mat"))
        write_session(self.path_str, session)
        self.assertEqual(read_session(self.path_str), session)
        with open(self.path_str, encoding="utf-8") as session_file:
            content_dict = json.load(session_file)
        for value, is_valid_b in (
                (None, True), ({}, True), ([], False),
                ({"format": "txt"}, False), ({"format": ["pdf"]}, True),
                ({"format": ["txt"]}, False),
                ({"format": 3}, False), ({"format": [["pdf"]]}, False),
                ({"create_summary_tables": "yes"}, False),
                ({"results_folder": 3}, False)):
            with self.subTest(value=value):
                content_dict.pop("documentation", None)
                if value is not None:
                    content_dict["documentation"] = value
                with open(self.path_str, "w",
                          encoding="utf-8") as session_file:
                    json.dump(content_dict, session_file)
                if is_valid_b:
                    self.assertEqual(read_session(self.path_str), Session())
                else:
                    with self.assertRaises(FileProblem):
                        read_session(self.path_str)

    @covers("LLFR-00007")
    def test_the_file_holds_the_five_contents(self) -> None:
        """The file holds the three paths, the ticks and the set.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, FULL_SESSION)
        with open(self.path_str, encoding="utf-8") as session_file:
            content_dict = json.load(session_file)
        self.assertEqual(content_dict["choices"], {
            "model_folder": "/models",
            "index_file": "/files/Index_a.mat",
            "envelope_filter_file": "/files/EnvFilter_a.mat",
            "ticked_configurations": ["flap0_slat0", "flap10_slat20"]})
        self.assertEqual(len(content_dict["filter_batch"]), 3)

    @covers("LLFR-00129", "LLFR-00133", "LLFR-00134")
    def test_a_filter_set_file_keeps_its_order(self) -> None:
        """The elements come back whole, and a session isn't a set.

        Inputs: none.
        Outputs: none.
        """
        set_tuple = (FilterChoice("/b", "/i", "/f", ("flap0",)),
                     FilterChoice("/a"), FilterChoice("/b"))
        write_filter_set(self.path_str, set_tuple)
        self.assertEqual(read_filter_set(self.path_str), set_tuple)
        with self.assertRaises(FileProblem):
            read_session(self.path_str)
        write_session(self.path_str, FULL_SESSION)
        with self.assertRaises(FileProblem):
            read_filter_set(self.path_str)

    @covers("LLFR-00007")
    @unittest.skipIf(os.name == "nt", "Windows has no such permissions")
    def test_the_file_has_the_usual_permissions(self) -> None:
        """A new file follows the umask and an old one keeps its mode.

        Inputs: none.
        Outputs: none.
        """
        plain_path_str = os.path.join(self.folder_str, "plain")
        with open(plain_path_str, "w", encoding="utf-8"):
            pass
        write_session(self.path_str, FULL_SESSION)
        self.assertEqual(os.stat(self.path_str).st_mode,
                         os.stat(plain_path_str).st_mode)
        os.chmod(self.path_str, 0o664)
        write_session(self.path_str, Session())
        self.assertEqual(stat.S_IMODE(os.stat(self.path_str).st_mode), 0o664)

    @covers("LLFR-00007")
    @unittest.skipIf(os.name == "nt", "Windows restricts links")
    def test_a_link_still_points_to_its_file(self) -> None:
        """Saving through a link changes the file that it points to.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, Session())
        link_path_str = os.path.join(self.folder_str, "link.plat")
        os.symlink(self.path_str, link_path_str)
        write_session(link_path_str, FULL_SESSION)
        self.assertTrue(os.path.islink(link_path_str))
        self.assertEqual(read_session(self.path_str), FULL_SESSION)

    @covers("LLFR-00007")
    def test_a_failed_save_keeps_the_old_file(self) -> None:
        """An error in the middle of a save leaves the old file whole.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, FULL_SESSION)
        with mock.patch("model.files.os.replace",
                        side_effect=OSError("disk")):
            with self.assertRaises(OSError):
                write_session(self.path_str, Session())
        self.assertEqual(read_session(self.path_str), FULL_SESSION)
        self.assertEqual(os.listdir(self.folder_str), ["a.plat"])

    @covers("LLFR-00008")
    def test_files_that_are_not_sessions_are_refused(self) -> None:
        """Other texts and damaged sessions raise FileProblem.

        Inputs: none.
        Outputs: none.
        """
        write_session(self.path_str, FULL_SESSION)
        with open(self.path_str, encoding="utf-8") as session_file:
            good_dict = json.load(session_file)
        bad_text_list = [
            "", "hello", "[]", "{}",
            json.dumps({**good_dict, "version": 2}),
            json.dumps({**good_dict, "choices": None}),
            json.dumps({**good_dict, "filter_batch": None}),
            json.dumps({**good_dict, "filter_batch": [{}]}),
            json.dumps({**good_dict, "choices": {
                **good_dict["choices"], "index_file": 3}}),
            json.dumps({**good_dict, "choices": {
                **good_dict["choices"], "ticked_configurations": [1]}})]
        for text_str in bad_text_list:
            with self.subTest(text=text_str[:60]):
                with open(self.path_str, "w", encoding="utf-8") as bad_file:
                    bad_file.write(text_str)
                with self.assertRaises(FileProblem):
                    read_session(self.path_str)

    @covers("LLFR-00230", "LLFR-00232")
    def test_a_session_from_before_the_analysis_panel_opens(self) -> None:
        """Without its keys, the manager and the analysis set are empty.

        Inputs: none.
        Outputs: none.
        """
        element = AnalysisElement("/a.m", "BL", "Bode")
        write_session(self.path_str, Session(
            manager_path_str="/a.m", analysis_set_tuple=(element,)))
        with open(self.path_str, encoding="utf-8") as session_file:
            content_dict = json.load(session_file)
        self.assertEqual(content_dict.pop("analysis_model_manager"), "/a.m")
        self.assertEqual(len(content_dict.pop("analysis_batch")), 1)
        with open(self.path_str, "w", encoding="utf-8") as session_file:
            json.dump(content_dict, session_file)
        self.assertEqual(read_session(self.path_str), Session())

    @covers("LLFR-00223", "LLFR-00225")
    def test_a_damaged_analysis_set_is_refused(self) -> None:
        """Each element needs its three texts and a known analysis.

        Inputs: none.
        Outputs: none.
        """
        whole_dict = {"analysis_model_manager": "/a.m", "siso_model": "BL",
                      "analysis": "Bode"}
        for value in (None, {}, [1], [{**whole_dict, "analysis": "Other"}],
                      [{**whole_dict, "siso_model": 3}]):
            with self.subTest(value=value):
                with self.assertRaises(FileProblem):
                    elements_from_list(value)
        self.assertEqual(elements_from_list([whole_dict, whole_dict]),
                         (AnalysisElement("/a.m", "BL", "Bode"),))


class MissingPathsTest(unittest.TestCase):
    """Check how the moved files of a session are found and replaced."""

    @covers("LLFR-00009")
    def test_missing_paths_are_listed_once_and_replaced(self) -> None:
        """Only missing paths are listed, and replaced wherever used.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as folder_str:
            present = FilterChoice(folder_path_str=folder_str)
            lost = FilterChoice("/lost/models", "/lost/Index_a.mat")
            session = Session(lost, (present, lost))
            self.assertEqual(missing_paths(session),
                             [("/lost/models", "folder"),
                              ("/lost/Index_a.mat", "index")])
            found = with_new_paths(session, {
                ("/lost/models", "folder"): folder_str,
                ("/lost/Index_a.mat", "index"): "/new/Index_a.mat"})
            new_choice = FilterChoice(folder_str, "/new/Index_a.mat")
            self.assertEqual(found,
                             Session(new_choice, (present, new_choice)))

    @covers("LLFR-00009", "LLFR-00444")
    def test_the_moved_files_of_the_documentation(self) -> None:
        """The three paths of its panel are found and replaced.

        Inputs: none.
        Outputs: none.
        """
        session = Session(documentation=DocumentationChoice(
            "/lost/r", sub_filter_path_str="/lost/f",
            definition_path_str="/lost/d"))
        lost_list = missing_paths(session)
        self.assertEqual(lost_list, [
            ("/lost/r", "results folder"), ("/lost/f", "envelope filter"),
            ("/lost/d", "summary table definition")])
        found = with_new_paths(session, {
            lost_tuple: lost_tuple[0].replace("lost", "new")
            for lost_tuple in lost_list})
        self.assertEqual(found.documentation, DocumentationChoice(
            "/new/r", sub_filter_path_str="/new/f",
            definition_path_str="/new/d"))

    @covers("LLFR-00009")
    def test_a_file_in_place_of_a_folder_is_missing(self) -> None:
        """A model folder that is now a file counts as missing.

        Inputs: none.
        Outputs: none.
        """
        session = Session(FilterChoice(folder_path_str=__file__))
        self.assertEqual(missing_paths(session), [(__file__, "folder")])
        self.assertEqual(missing_paths(Session()), [])


if __name__ == "__main__":
    unittest.main()
