"""Tests of the choice of MATLAB and of the MATLAB in the background."""

import os
import sys
import tempfile
import unittest
from unittest import mock

from tests.matlab_samples import write_matlab
from tests.support import REPOSITORY_ROOT_STR, covers

from model import matlab_link, matlab_program
from model.analysis import SisoModel
from model.files import FileProblem
from model.matlab_link import (
    MatlabLink, MatlabProblem, check_class_file, clean_environment,
    matlab_environment)
from model.matlab_program import find_program, usual_folder
from model.matlab_server_code import SERVER_CODE_STR


class MatlabProgramTest(unittest.TestCase):
    """Check the files that the user may choose as MATLAB."""

    def setUp(self) -> None:
        """Make a folder for the installations.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name

    @covers("LLFR-00241", "LLFR-00243")
    def test_the_mac_app_and_the_program_inside_it_are_accepted(
            self) -> None:
        """Both lead to the program and to its version.

        Inputs: none.
        Outputs: none.
        """
        app_str = os.path.join(self.folder_str, "MATLAB_R2026b.app")
        with mock.patch.object(sys, "platform", "linux"):
            path_str = write_matlab(app_str)
            for chosen_str in (app_str, app_str + "/", path_str):
                with self.subTest(chosen=chosen_str):
                    program = find_program(chosen_str)
                    self.assertEqual(program.program_path_str, path_str)
                    self.assertEqual(program.release_str, "R2026b")
                    self.assertEqual(program.chosen_path_str, chosen_str)

    @covers("LLFR-00241")
    def test_a_link_and_the_windows_program_are_accepted(self) -> None:
        """A link to matlab and matlab.exe in bin or bin/win64 work.

        Inputs: none.
        Outputs: none.
        """
        root_str = os.path.join(self.folder_str, "R2025a")
        with mock.patch.object(sys, "platform", "linux"):
            path_str = write_matlab(root_str, "R2025a")
            link_str = os.path.join(self.folder_str, "matlab")
            os.symlink(path_str, link_str)
            self.assertEqual(find_program(link_str).release_str, "R2025a")
        with mock.patch.object(sys, "platform", "win32"):
            os.makedirs(os.path.join(root_str, "bin", "win64"))
            for part_list in (["bin"], ["bin", "win64"]):
                exe_str = os.path.join(root_str, *part_list, "MATLAB.exe")
                with open(exe_str, "wb"):
                    pass
                self.assertEqual(find_program(exe_str).release_str,
                                 "R2025a")

    @covers("LLFR-00242")
    def test_other_files_are_refused(self) -> None:
        """Another app, a wrong name and a missing file aren't MATLAB.

        Inputs: none.
        Outputs: none.
        """
        other_str = os.path.join(self.folder_str, "Other.app")
        os.makedirs(os.path.join(other_str, "bin"))
        loose_str = os.path.join(other_str, "bin", "matlab")
        with open(loose_str, "wb"):
            pass
        for path_str in (other_str, loose_str, __file__, "/missing/matlab"):
            with self.subTest(path=path_str):
                with self.assertRaisesRegex(FileProblem, "MATLAB"):
                    find_program(path_str)

    @covers("LLFR-00251")
    def test_the_usual_folder_depends_on_the_system(self) -> None:
        """Each system has its folder, used only when it exists.

        Inputs: none.
        Outputs: none.
        """
        for system_str, folder_str in (
                ("darwin", "/Applications"),
                ("win32", r"C:\Program Files\MATLAB"),
                ("linux", "/usr/local/MATLAB")):
            with mock.patch.object(sys, "platform", system_str):
                with mock.patch.object(matlab_program.os.path, "isdir",
                                       return_value=True):
                    self.assertEqual(usual_folder(), folder_str)
                with mock.patch.object(matlab_program.os.path, "isdir",
                                       return_value=False):
                    self.assertEqual(usual_folder(), "")


@unittest.skipIf(sys.platform == "win32", "the stand-in is a shell script")
class MatlabLinkTest(unittest.TestCase):
    """Talk to a program that takes the place of MATLAB."""

    def setUp(self) -> None:
        """Write the program and its link.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.program = find_program(write_matlab(
            os.path.join(folder.name, "it's MATLAB")))
        self.link = MatlabLink(self.program)
        self.addCleanup(self.link.close)

    @covers("LLFR-00199", "LLFR-00200", "LLFR-00205", "LLFR-00206")
    def test_one_matlab_reads_every_manager(self) -> None:
        """It starts at the first reading and is then kept.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(self.link.is_running())
        model_tuple = self.link.read_siso_models("/a.m")
        self.assertEqual(model_tuple, (SisoModel("BL", "broken loop"),
                                       SisoModel("cmd", "command")))
        process = self.link.process
        self.assertEqual(self.link.read_siso_models("/é/b.m"), model_tuple)
        self.assertIs(self.link.process, process)

    @covers("LLFR-00195", "LLFR-00196")
    def test_managers_that_can_not_be_used_say_why(self) -> None:
        """A wrong manager gives its reason, and MATLAB stays.

        Inputs: none.
        Outputs: none.
        """
        for name_str, reason_str in (("lacks", "no method"),
                                     ("type", "\"loop\""),
                                     ("twice", "repeated")):
            with self.subTest(name=name_str):
                with self.assertRaisesRegex(FileProblem, reason_str):
                    self.link.read_siso_models(f"/{name_str}.m")
        self.assertTrue(self.link.is_running())
        with self.assertRaisesRegex(FileProblem, "no name"):
            matlab_link.checked_models([" "], ["command"])

    @covers("LLFR-00200", "LLFR-00235")
    def test_a_matlab_that_closed_starts_again(self) -> None:
        """The next reading starts another MATLAB.

        Inputs: none.
        Outputs: none.
        """
        with self.assertRaisesRegex(FileProblem, "closed"):
            self.link.read_siso_models("/closes.m")
        self.assertEqual(len(self.link.read_siso_models("/a.m")), 2)

    @covers("LLFR-00201", "LLFR-00235")
    def test_a_matlab_that_can_not_start_says_why(self) -> None:
        """The reason is what MATLAB wrote, and the next try can work.

        Inputs: none.
        Outputs: none.
        """
        broken_str = os.path.join(
            os.path.dirname(self.program.program_path_str), "broken")
        with open(broken_str, "wb"):
            pass
        with self.assertRaisesRegex(MatlabProblem, "License checkout"):
            self.link.read_siso_models("/a.m")
        os.unlink(broken_str)
        self.assertEqual(len(self.link.read_siso_models("/a.m")), 2)
        self.link.stop_process()
        os.chmod(self.program.program_path_str, 0o644)
        with self.assertRaises(MatlabProblem):
            self.link.read_siso_models("/a.m")

    @covers("LLFR-00200", "LLFR-00244")
    def test_close_ends_the_matlab_and_its_files(self) -> None:
        """Nothing of it is left, and it doesn't start again.

        Inputs: none.
        Outputs: none.
        """
        self.link.read_siso_models("/a.m")
        process, folder_str = self.link.process, self.link.folder_str
        self.link.close()
        self.assertIsNotNone(process.poll())
        self.assertFalse(os.path.exists(folder_str))
        with self.assertRaises(MatlabProblem):
            self.link.read_siso_models("/a.m")

    @covers("LLFR-00196")
    def test_a_manager_that_never_answers_is_given_up(self) -> None:
        """The wait has a limit, and that MATLAB is closed.

        Inputs: none.
        Outputs: none.
        """
        self.link.start()
        with mock.patch.object(matlab_link, "ANSWER_LIMIT_S", 0.0):
            with self.assertRaisesRegex(FileProblem, "didn't answer"):
                self.link.read_siso_models("/a.m")
        self.assertFalse(self.link.is_running())

    @covers("LLFR-00250")
    def test_a_file_without_classdef_is_not_a_class(self) -> None:
        """Without MATLAB, only the classdef line is checked.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(self.folder_str, "a.m")
        for text_str, is_class_b in (
                ("% x\n  classdef a < handle\nend", True),
                ("% classdef\nx = 1;", False), ("", False)):
            with open(path_str, "w", encoding="utf-8") as manager_file:
                manager_file.write(text_str)
            with self.subTest(text=text_str):
                if is_class_b:
                    check_class_file(path_str)
                else:
                    with self.assertRaisesRegex(FileProblem, "class"):
                        check_class_file(path_str)

    @covers("LLFR-00428")
    def test_the_matlab_code_checks_the_names(self) -> None:
        """It does so before it reads the numbers of the matrix.

        Inputs: none.
        Outputs: none.
        """
        place_list = [SERVER_CODE_STR.index(call_str) for call_str in (
            "    check_names(siso_matrix,models,siso_names);",
            "    a_b_c_d_matrix = read_numbers(siso_matrix,")]
        self.assertLess(*place_list)
        for text_str in ("siso_matrix(2:end,1)", "siso_matrix(1,2:end)",
                         "in the order in which plat asked for them."):
            self.assertIn(text_str, SERVER_CODE_STR)

    @covers("LLFR-00499", "LLFR-00501", "LLFR-00502", "LLFR-00680")
    def test_the_matlab_code_reads_the_second_output(self) -> None:
        """The name of the manager is there when it has only one.

        Inputs: none.
        Outputs: none.
        """
        place_list = [SERVER_CODE_STR.index(call_str) for call_str in (
            "    manager_information = {'analysis model manager',",
            "        if returns_information",
            "            [siso_matrix,manager_information] = ...",
            "    manager_information = read_information(",
            "    save(fullfile(folder,'matrix.mat'), ...")]
        self.assertEqual(place_list, sorted(place_list))
        self.assertIn("numel(methods(1).OutputNames) > 1", SERVER_CODE_STR)
        for origin_str in ("'The second output of its method get_siso_models",
                           "'The output of its method get_information'",
                           "~ismethod(manager,'get_information')",
                           "'siso_types','subindex',"):
            self.assertIn(origin_str, SERVER_CODE_STR)

    @covers("LLFR-00503", "LLFR-00681")
    def test_the_managers_of_the_repository(self) -> None:
        """Both give their information, and no command waits for a key.

        Git shows a log in a pager, which would stop MATLAB for good.

        Inputs: none.
        Outputs: none.
        """
        folder_str = os.path.join(
            REPOSITORY_ROOT_STR, "models", "nasa_gtm",
            "new_files_created_to_test_plat", "model_manager")
        text_dict = {}
        for name_str in ("vs_analysis_model_manager",
                         "alt_analysis_model_manager",
                         "version_information"):
            with open(os.path.join(folder_str, f"{name_str}.m"),
                      encoding="utf-8") as code_file:
                text_dict[name_str] = code_file.read()
        code_str = text_dict.pop("version_information")
        for text_str in text_dict.values():
            self.assertIn("[models,information] = get_siso_models",
                          text_str)
            self.assertIn("information = get_information(manager)", text_str)
            self.assertIn("information = manager.get_information();",
                          text_str)
            for kind_str in ("analysis model manager", "analysis model"):
                self.assertIn(f"version_information('{kind_str}'", text_str)
        self.assertIn("git --no-pager", code_str)
        self.assertIn("</dev/null", code_str)
        self.assertNotIn("ask(folder,'git", code_str)

    @covers("LLFR-00195", "LLFR-00199")
    def test_the_matlab_code_and_the_environment(self) -> None:
        """MATLAB checks both methods, with its own libraries.

        Inputs: none.
        Outputs: none.
        """
        for name_str in ("get_siso_model_names", "get_siso_models"):
            self.assertIn(f"'{name_str}'", SERVER_CODE_STR)
        with mock.patch.dict(os.environ, {
                "LD_LIBRARY_PATH": "/app", "LD_LIBRARY_PATH_ORIG": "/own"}):
            self.assertEqual(clean_environment()["LD_LIBRARY_PATH"], "/own")

    @covers("LLFR-00870")
    def test_the_user_folder_of_matlab(self) -> None:
        """Only macOS asks for the access to Documents.

        Inputs: none.
        Outputs: none.
        """
        name_str = "MATLAB_USERWORKDIR"
        with mock.patch.dict(os.environ, {name_str: "/own"}):
            for platform_str, folder_str in (
                    ("darwin", "/exchange"), ("win32", "/own"),
                    ("linux", "/own")):
                self.assertEqual(matlab_environment(
                    "/exchange", platform_str)[name_str], folder_str)


if __name__ == "__main__":
    unittest.main()
