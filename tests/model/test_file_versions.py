"""Tests of the versions of the files of a case (LLFR-00790 to 00794)."""

import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from tests.result_samples import DATE_STR, write_results
from tests.support import covers

from model import working_copy
from model.analysis import AnalysisElement
from model.analysis_manager import information_matrices
from model.documentation import case_details
from model.execution import Case
from model.session import FilterChoice
from model.siso_matrix import (
    create_matrices, find_saved, parts_of, target_paths, with_versions)
from model.working_copy import file_version, path_in_working_copy

NOT_VERSIONED_TUPLE = ("none", "", "")
LINK_STR = "https://x.org/nasa.git"


@unittest.skipUnless(shutil.which("git"), "Git isn't installed")
class GitVersionTest(unittest.TestCase):
    """The versions that a real repository gives."""

    def setUp(self) -> None:
        """Create a repository with a linear model and an index.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = os.path.join(os.path.realpath(folder.name), "nasa")
        self.folder_str = os.path.join(self.root_str, "models")
        os.makedirs(os.path.join(self.folder_str, "sub"))
        self.index_str = self.write("Index_a.mat")
        self.model_str = self.write(os.path.join("sub", "PLM_a.mat"))
        self.git("init", "--quiet")
        self.git("remote", "add", "origin",
                 "https://user:sec@ret@x.org/nasa.git")
        self.commit()

    def write(self, name_str: str, text_str: str = "1") -> str:
        """Write a file of the model folder.

        Inputs:
            name_str: its name.
            text_str: its content.
        Outputs: its path.
        """
        path_str = os.path.join(self.folder_str, name_str)
        with open(path_str, "w", encoding="utf-8") as text_file:
            text_file.write(text_str)
        return path_str

    def git(self, *argument_tuple) -> str:
        """Run Git in the repository.

        Inputs:
            argument_tuple: the command.
        Outputs: its answer.
        """
        return subprocess.run(
            ("git", "-c", "user.name=a", "-c", "user.email=a@x.org",
             "-c", "commit.gpgsign=false", *argument_tuple),
            cwd=self.root_str, check=True, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL).stdout.decode().strip()

    def commit(self) -> str:
        """Commit every file.

        Inputs: none.
        Outputs: the revision.
        """
        self.git("add", ".")
        self.git("commit", "--quiet", "-m", "a")
        return self.git("rev-parse", "HEAD")

    @covers("LLFR-00790")
    def test_the_version_of_a_file(self) -> None:
        """It has the last change of the file, without the password.

        Inputs: none.
        Outputs: none.
        """
        first_str = self.git("rev-parse", "HEAD")
        self.write("other.txt")
        self.commit()
        self.assertEqual(file_version(self.index_str),
                         ("Git", LINK_STR, first_str))
        self.write("Index_a.mat", "2")
        self.assertEqual(file_version(self.index_str),
                         ("Git", LINK_STR, first_str + " (modified)"))
        self.git("remote", "remove", "origin")
        self.assertEqual(file_version(self.index_str)[1], "")
        # A file that isn't committed, whose name Git could read as a rule.
        self.assertEqual(file_version(self.write("Index_[a].mat")),
                         NOT_VERSIONED_TUPLE)
        self.assertEqual(file_version(os.path.join(self.root_str, "no")), ())

    @covers("LLFR-00790", "LLFR-00785")
    def test_the_version_of_a_model_folder(self) -> None:
        """Only its linear models count, in the subfolders too.

        Inputs: none.
        Outputs: none.
        """
        first_str = self.git("rev-parse", "HEAD")
        self.write("Index_a.mat", "2")
        self.commit()
        self.write("Index_b.mat")
        version_tuple = ("Git", LINK_STR, first_str)
        self.assertEqual(file_version(self.folder_str), version_tuple)
        self.assertEqual(file_version(self.root_str), version_tuple)
        self.assertEqual(path_in_working_copy(self.folder_str),
                         os.path.join("nasa", "models"))
        self.assertEqual(path_in_working_copy(self.root_str), "nasa")
        # A linear model that Git ignores isn't in the revision.
        with open(os.path.join(self.root_str, ".gitignore"), "w",
                  encoding="utf-8") as text_file:
            text_file.write("plm_*\n")
        new_str = self.write("plm_b.mat")
        self.assertEqual(file_version(self.folder_str)[2],
                         first_str + " (modified)")
        os.unlink(new_str)
        self.write(os.path.join("sub", "PLM_a.mat"), "2")
        self.assertEqual(file_version(self.folder_str)[2],
                         first_str + " (modified)")
        self.git("rm", "--quiet", "--cached", "-r", "models/sub")
        self.assertEqual(file_version(self.folder_str), NOT_VERSIONED_TUPLE)

    @covers("LLFR-00790")
    def test_a_version_that_cannot_be_known(self) -> None:
        """Without Git, a file isn't called one that has no version.

        Inputs: none.
        Outputs: none.
        """
        for error in (OSError(), subprocess.TimeoutExpired("git", 1),
                      subprocess.CalledProcessError(128, "git")):
            with mock.patch("model.working_copy.subprocess.run",
                            side_effect=error):
                self.assertEqual(file_version(self.index_str), ())


class SvnVersionTest(unittest.TestCase):
    """The versions of SVN, with the answers that its program gives."""

    @covers("LLFR-00790")
    def test_the_version(self) -> None:
        """Only the changes of the linear models modify a folder.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        os.mkdir(os.path.join(folder.name, ".svn"))
        os.mkdir(os.path.join(folder.name, "new"))
        path_str = os.path.join(folder.name, "Index_a.mat")
        for file_str in (path_str,
                         os.path.join(folder.name, "new", "plm_b.mat")):
            with open(file_str, "w", encoding="utf-8"):
                pass
        answer_dict = {"--version": "1.14", "url": "svn://x/a",
                       "last-changed-revision": "7"}

        def answer(_, *argument_tuple) -> str:
            """Take the place of SVN.

            Inputs:
                argument_tuple: the command.
            Outputs: its answer.
            """
            return next(text_str for name_str, text_str
                        in answer_dict.items() if name_str in argument_tuple)

        with mock.patch.object(working_copy, "ask", side_effect=answer):
            for status_str, file_str, folder_str in (
                    ("", "7", "7"),
                    ("M       Index_a.mat", "7 (modified)", "7"),
                    (" M      .", "7 (modified)", "7"),
                    ("?       new", "7 (modified)", "7 (modified)"),
                    ("M       sub/plm_a.mat", "7 (modified)",
                     "7 (modified)"),
                    # Changelists have empty lines and lines of names.
                    ("M       a.txt\n\n--- Changelist 'x':\n"
                     "M       b.txt", "7 (modified)", "7"),
                    ("--- Changelist 'x':\n        Index_a.mat", "7", "7"),
                    ("\n--- Changelist 'x':\nM       plm_a.mat",
                     "7 (modified)", "7 (modified)"),
                    # A locked file isn't a modified one.
                    ("     K  plm_a.mat", "7", "7")):
                answer_dict["status"] = status_str
                self.assertEqual(file_version(path_str),
                                 ("SVN", "svn://x/a", file_str))
                self.assertEqual(file_version(folder.name),
                                 ("SVN", "svn://x/a", folder_str))


class CaseVersionTest(unittest.TestCase):
    """The versions in the files of a case and in its introduction."""

    def setUp(self) -> None:
        """Create a folder.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = os.path.realpath(folder.name)

    @covers("LLFR-00791", "LLFR-00794")
    def test_the_moment_of_each_version(self) -> None:
        """The analyses only read the index and the filter again.

        Inputs: none.
        Outputs: none.
        """
        row_tuple = (("model folder", "/m"),
                     ("model folder version control", "Git"),
                     ("model folder link", "l"),
                     ("model folder revision", "1"),
                     ("index", "/i"), ("index version control", "Git"),
                     ("index link", "l"), ("index revision", "1"),
                     ("envelope filter", ""), ("configuration", ""))
        with mock.patch("model.analysis_manager.read_information",
                        side_effect=[row_tuple, ()]), \
                mock.patch("model.siso_matrix.file_version",
                           return_value=("Git", "l", "2")):
            row_list = information_matrices("/o/Siso_Matrix_a.mat")[
                "information"]
        self.assertEqual(row_list, [
            *(list(row) for row in row_tuple[:7]), ["index revision", "2"],
            ["envelope filter", ""], ["configuration", ""],
            ["SISO matrix file", "Siso_Matrix_a.mat"]])

    @covers("LLFR-00795")
    def test_a_reused_matrix_without_versions(self) -> None:
        """The version of its model folder is read with the others.

        Inputs: none.
        Outputs: none.
        """
        with mock.patch("model.analysis_manager.read_information",
                        side_effect=[(("model folder", "/m"),
                                      ("index", "/i")), ()]), \
                mock.patch("model.siso_matrix.file_version",
                           return_value=("none", "", "")):
            row_list = information_matrices("/o/Siso_Matrix_a.mat")[
                "information"]
        self.assertEqual(row_list, [
            ["model folder", "/m"], ["model folder version control", "none"],
            ["model folder link", ""], ["model folder revision", ""],
            ["index", "/i"], ["index version control", "none"],
            ["index link", ""], ["index revision", ""],
            ["SISO matrix file", "Siso_Matrix_a.mat"]])

    @covers("LLFR-00790", "LLFR-00791")
    def test_the_information_that_a_new_matrix_gets(self) -> None:
        """MATLAB receives the versions with the rest of the information.

        Inputs: none.
        Outputs: none.
        """
        case = Case(FilterChoice("/m", "/i"),
                    (AnalysisElement("/x/a.m", "BL", "Bode"),))
        link = mock.Mock()
        with mock.patch("model.siso_matrix.case_models", return_value=[]), \
                mock.patch("model.siso_matrix.index_of"), \
                mock.patch("model.siso_matrix.subindex_rows"), \
                mock.patch("model.siso_matrix.file_version",
                           return_value=("Git", "l", "2")):
            create_matrices(link, self.root_str, case, DATE_STR, {})
        part = link.create_siso_matrix.call_args[0][0]
        self.assertEqual(part.information_tuple[:9], (
            ("model folder", "/m"), ("model folder version control", "Git"),
            ("model folder link", "l"), ("model folder revision", "2"),
            ("index", "/i"), ("index version control", "Git"),
            ("index link", "l"), ("index revision", "2"),
            ("envelope filter", "")))

    @covers("LLFR-00790")
    def test_the_versions_do_not_change_the_case(self) -> None:
        """A case still finds its subfolder after a new revision.

        Inputs: none.
        Outputs: none.
        """
        with mock.patch("tests.result_samples.parts_of",
                        side_effect=versioned_parts):
            path_str = write_results(self.root_str)
        saved, = find_saved(self.root_str)
        case = Case(
            FilterChoice("/models",
                         os.path.join(self.root_str, "Index_i.mat")),
            tuple(AnalysisElement("/x/a.m", siso_str, analysis_str)
                  for siso_str, analysis_str in (
                      ("BL", "Bode"), ("BL", "Nichols"),
                      ("cmd", "Step input"))))
        self.assertEqual(saved.information_tuple,
                         parts_of(case)[0].information_tuple)
        self.assertEqual(target_paths(self.root_str, case, DATE_STR),
                         [path_str])

    @covers("LLFR-00792", "LLFR-00793")
    def test_the_lines_of_a_case(self) -> None:
        """Each file has its path in one line and its version in another.

        Inputs: none.
        Outputs: none.
        """
        folder_str = os.path.join(self.root_str, "nasa")
        os.makedirs(os.path.join(folder_str, ".git"))
        path_list = [os.path.join(folder_str, name_str)
                     for name_str in ("models", "Index_a.mat")]

        def lines(*version_tuple) -> list:
            """Write the lines of a case.

            Inputs:
                version_tuple: the version of its files.
            Outputs: the lines before that of the configuration.
            """
            with mock.patch("model.siso_matrix.file_version",
                            return_value=version_tuple):
                row_tuple = with_versions((
                    ("model folder", path_list[0]), ("index", path_list[1]),
                    ("envelope filter", ""), ("configuration", "")))
            case = mock.Mock(information_tuple=row_tuple, kpi_array=None,
                             kpi_path_str="/o/a" + DATE_STR + ".mat")
            detail_list = list(case_details(case))
            return detail_list[:detail_list.index(("Configuration", "none"))]

        end_list = [os.path.join("nasa", "models"),
                    os.path.join("nasa", "Index_a.mat")]
        self.assertEqual(lines("Git", LINK_STR, "12ab"), [
            ("Model folder", end_list[0]),
            ("Model folder version", LINK_STR + " - 12ab"),
            ("Index", end_list[1]),
            ("Index version", LINK_STR + " - 12ab"),
            ("Envelope filter", "none")])
        self.assertEqual(lines(*NOT_VERSIONED_TUPLE), [
            ("Model folder", path_list[0]),
            ("Model folder version", "Not versioned"),
            ("Index", path_list[1]), ("Index version", "Not versioned"),
            ("Envelope filter", "none")])
        # Results of an earlier version.
        self.assertEqual(lines(), [
            ("Model folder", path_list[0]), ("Index", path_list[1]),
            ("Envelope filter", "none")])


def versioned_parts(case: Case) -> list:
    """Split a case as an execution whose files have versions.

    Inputs:
        case: the case.
    Outputs: its parts, with the versions in their information.
    """
    with mock.patch("model.siso_matrix.file_version",
                    return_value=("Git", "l", "1")):
        return [mock.Mock(information_tuple=with_versions(
            part.information_tuple)) for part in parts_of(case)]


if __name__ == "__main__":
    unittest.main()
