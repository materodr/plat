"""Self-tests for tests/ci_changed_files.py (PCR-00057, PCR-00058,
PCR-00078 to PCR-00080, PCR-00083)."""

import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from tests import ci_changed_files
from tests.ci_changed_files import (branch_needs_full_suite, changed_paths,
                                    is_test_matrix_branch,
                                    needs_full_suite, path_needs_full_suite)
from tests.support import covers

REPOSITORY_ROOT_STR = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
WORKFLOW_FOLDER_STR = os.path.join(REPOSITORY_ROOT_STR, ".github",
                                   "workflows")


def workflow_paths_filter(workflow_text_str: str) -> list:
    """Read the paths filter of the pull_request trigger of a workflow.

    Inputs:
        workflow_text_str: the text of a workflow file.
    Outputs: the entries of the first `paths:` list of the file, in their
        order, without their "- " and surrounding quotes.
    """
    path_list = []
    in_paths_b = False
    for line_str in workflow_text_str.splitlines():
        if re.match(r"^\s+paths:\s*$", line_str):
            in_paths_b = True
            continue
        if not in_paths_b:
            continue
        entry_match = re.match(r"^\s+-\s+['\"]?([^'\"]+?)['\"]?\s*$",
                               line_str)
        if not entry_match:
            break
        path_list.append(entry_match.group(1))
    return path_list


class PathRuleTest(unittest.TestCase):
    """Check which changed files run every test."""

    @covers("PCR-00078")
    def test_code_tests_and_build_files_run_every_test(self) -> None:
        """Each kind of file of PCR-00078 runs every test.

        Inputs: none.
        Outputs: none.
        """
        for path_str in (
                "src/main.py", "src/view/plot_view.py", "tests/support.py",
                "tests/test_matrix.md", "tests/user_tests/good/signals.csv",
                "tests/user_tests/bad/empty.xlsx", "bin/.gitkeep",
                ".github/workflows/tests.yml", "build_executable.py",
                "rebuild_and_launch.py", "package_release.py",
                "requirements.txt",
                "requirements-build.txt",
                "docs/requirements/high_level_functional_requirements.md",
                "docs/requirements/low_level_functional_requirements.md"):
            with self.subTest(path_str=path_str):
                self.assertTrue(path_needs_full_suite(path_str))

    @covers("PCR-00079")
    def test_other_files_run_no_test(self) -> None:
        """COR, PCR, CLAUDE.md, skills and other Markdown files skip.

        Inputs: none.
        Outputs: none.
        """
        for path_str in (
                "docs/requirements/code_and_organization.md",
                "docs/requirements/process_of_collaboration.md",
                "docs/requirements/README.md", "CLAUDE.md", "README.md",
                ".claude/skills/requirement-validation/SKILL.md",
                ".claude/settings.json", ".github/ISSUE_TEMPLATE/fix.yml",
                ".github/CODEOWNERS", ".gitignore", "notes/src/x.py",
                "docs/src/requirements.txt"):
            with self.subTest(path_str=path_str):
                self.assertFalse(path_needs_full_suite(path_str))

    @covers("PCR-00078")
    def test_prefixes_match_whole_folder_names(self) -> None:
        """A file whose name only starts like a folder doesn't count.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(path_needs_full_suite("srcnotes.md"))
        self.assertFalse(path_needs_full_suite("tests.md"))
        self.assertFalse(path_needs_full_suite(
            "docs/requirements/high_level_functional_requirements.md.bak"))


class DecisionTest(unittest.TestCase):
    """Check the decision for a whole pull request."""

    @covers("PCR-00079")
    def test_only_other_files_skip_the_tests(self) -> None:
        """A branch that changes only PCR and COR files runs no test.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(needs_full_suite(
            ["docs/requirements/code_and_organization.md",
             "docs/requirements/process_of_collaboration.md"], "develop"))

    @covers("PCR-00078")
    def test_one_listed_file_runs_every_test(self) -> None:
        """One file of PCR-00078 among others runs every test.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(needs_full_suite(
            ["CLAUDE.md",
             "docs/requirements/low_level_functional_requirements.md"],
            "develop"))

    @covers("PCR-00058")
    def test_main_always_runs_every_test(self) -> None:
        """A pull request into main runs every test, whatever it changes.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(needs_full_suite(["CLAUDE.md"], "main"))

    @covers("PCR-00083")
    def test_matrix_only_change_into_develop_skips(self) -> None:
        """A pull request into develop that changes only the matrix skips.

        Inputs: none.
        Outputs: none.
        """
        for head_branch_str in ("test-matrix/254-develop", "feature/1-x", ""):
            with self.subTest(head_branch_str=head_branch_str):
                self.assertFalse(needs_full_suite(
                    ["tests/test_matrix.md"], "develop", head_branch_str))
        self.assertTrue(needs_full_suite(
            ["tests/test_matrix.md", "src/main.py"], "develop"))

    @covers("PCR-00083", "PCR-00058")
    def test_matrix_only_into_main_skips_only_from_a_matrix_branch(
            self) -> None:
        """Into main, only the matrix pull request of PCR-00061 skips.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(needs_full_suite(
            ["tests/test_matrix.md"], "main", "test-matrix/254-main"))
        for head_branch_str in ("develop", "feature/1-x", ""):
            with self.subTest(head_branch_str=head_branch_str):
                self.assertTrue(needs_full_suite(
                    ["tests/test_matrix.md"], "main", head_branch_str))
        self.assertTrue(needs_full_suite(
            ["tests/test_matrix.md", "CLAUDE.md"], "main",
            "test-matrix/254-main"))

    @covers("PCR-00002")
    def test_test_matrix_branch_names(self) -> None:
        """Only names under test-matrix/ are test matrix branches.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(is_test_matrix_branch("test-matrix/254-main"))
        self.assertFalse(is_test_matrix_branch("feature/262-test-matrix"))
        self.assertFalse(is_test_matrix_branch(""))

    @covers("PCR-00057")
    def test_no_changed_file_runs_every_test(self) -> None:
        """With no changed file to judge, every test runs.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(needs_full_suite([], "develop"))


class VersionFileNotCodeTest(unittest.TestCase):
    """The version file doesn't count as code (PCR-00078, PCR-00079)."""

    @covers("PCR-00078", "PCR-00079")
    def test_version_alone_or_with_docs_skips_the_suite(self) -> None:
        """The version file alone, or with documents, skips the tests.

        Inputs: none.
        Outputs: none.
        """
        self.assertFalse(path_needs_full_suite("src/version_counter"))
        for path_list in (["src/version_counter"],
                          ["CLAUDE.md", "src/version_counter"]):
            with self.subTest(path_list=path_list):
                self.assertFalse(needs_full_suite(path_list, "develop"))

    @covers("PCR-00078")
    def test_code_and_version_run_every_test(self) -> None:
        """Code plus the version file runs every test.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(needs_full_suite(
            ["src/main.py", "src/version_counter"], "develop"))
        self.assertTrue(path_needs_full_suite("src/version_counter.bak"))

    @covers("PCR-00058")
    def test_release_runs_every_test(self) -> None:
        """Into main, the version file alone or with docs runs every test.

        Inputs: none.
        Outputs: none.
        """
        for path_list in (["src/version_counter"],
                          ["CLAUDE.md", "src/version_counter"]):
            with self.subTest(path_list=path_list):
                self.assertTrue(needs_full_suite(path_list, "main"))


class TutorialFilesTest(unittest.TestCase):
    """Tutorial files are files outside the list of PCR-00078."""

    @covers("PCR-00079", "PCR-00078")
    def test_tutorial_files_skip_the_tests(self) -> None:
        """Files under tutorials/ or a tutorial skill skip the tests,
        like any other file outside the list, and with a file of the
        list they run every test.

        Inputs: none.
        Outputs: none.
        """
        tutorial_list = ["tutorials/tutorial_script.md",
                         ".claude/skills/tutorial-videos/SKILL.md"]
        self.assertFalse(needs_full_suite(tutorial_list, "develop"))
        self.assertTrue(needs_full_suite(tutorial_list + ["src/main.py"],
                                         "develop"))


class MacosFilterTest(unittest.TestCase):
    """Check that the macOS build filter agrees with PCR-00078."""

    @covers("PCR-00078")
    @unittest.skipUnless(
        os.path.exists(os.path.join(WORKFLOW_FOLDER_STR, "macos_build.yml")),
        "macos_build.yml comes with the executables feature")
    def test_macos_build_paths_also_run_every_test(self) -> None:
        """Every file that starts the macOS build also runs every test.

        Inputs: none.
        Outputs: none.
        """
        with open(os.path.join(WORKFLOW_FOLDER_STR, "macos_build.yml"),
                  encoding="utf-8") as workflow_file:
            path_list = workflow_paths_filter(workflow_file.read())
        self.assertGreater(len(path_list), 0)
        self.assertEqual(
            [path_str for path_str in path_list
             if not path_needs_full_suite(path_str)], [])


class ChangedPathsTest(unittest.TestCase):
    """Check the changed files read from a real temporary repository."""

    def setUp(self) -> None:
        """Create a repository whose first commit is origin/develop.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.git("init", "-q")
        os.makedirs(os.path.join(self.folder_str, "src"))
        self.write_file("src/code.py", "one\n")
        self.write_file("CLAUDE.md", "rules\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "first")
        self.git("update-ref", "refs/remotes/origin/develop", "HEAD")

    def git(self, *argument_tuple: str) -> None:
        """Run git in the temporary repository.

        Inputs:
            argument_tuple: the arguments of git.
        Outputs: none.
        """
        subprocess.run(["git", "-C", self.folder_str, "-c", "user.name=t",
                        "-c", "user.email=t@t"] + list(argument_tuple),
                       check=True, capture_output=True)

    def write_file(self, path_str: str, text_str: str) -> None:
        """Write a file of the temporary repository.

        Inputs:
            path_str: the path relative to the repository.
            text_str: the file's text.
        Outputs: none.
        """
        with open(os.path.join(self.folder_str, path_str), "w",
                  encoding="utf-8") as text_file:
            text_file.write(text_str)

    @covers("PCR-00079")
    def test_docs_only_branch_skips(self) -> None:
        """A commit that changes only CLAUDE.md runs no test.

        Inputs: none.
        Outputs: none.
        """
        self.write_file("CLAUDE.md", "more rules\n")
        self.git("commit", "-q", "-am", "docs")
        self.assertEqual(changed_paths("develop", "HEAD", self.folder_str),
                         ["CLAUDE.md"])
        self.assertFalse(branch_needs_full_suite("develop", "HEAD",
                                                 self.folder_str))

    @covers("PCR-00078")
    def test_renamed_code_file_runs_every_test(self) -> None:
        """Moving a file out of src counts both its old and new path.

        Inputs: none.
        Outputs: none.
        """
        self.git("mv", "src/code.py", "code.md")
        self.git("commit", "-q", "-m", "move")
        self.assertEqual(
            sorted(changed_paths("develop", "HEAD", self.folder_str)),
            ["code.md", "src/code.py"])
        self.assertTrue(branch_needs_full_suite("develop", "HEAD",
                                                self.folder_str))

    @covers("PCR-00078")
    def test_deleted_code_file_runs_every_test(self) -> None:
        """Deleting a file under src counts as a change of src.

        Inputs: none.
        Outputs: none.
        """
        self.git("rm", "-q", "src/code.py")
        self.git("commit", "-q", "-m", "delete")
        self.assertEqual(changed_paths("develop", "HEAD", self.folder_str),
                         ["src/code.py"])
        self.assertTrue(branch_needs_full_suite("develop", "HEAD",
                                                self.folder_str))

    @covers("PCR-00079", "PCR-00058")
    def test_version_only_branch_writes_its_decision(self) -> None:
        """A branch that changes only src/version_counter skips the tests
        into develop and runs every test into main; main() writes only
        full_suite.

        Inputs: none.
        Outputs: none.
        """
        self.write_file("src/version_counter", "1.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version file")
        self.git("update-ref", "refs/remotes/origin/develop", "HEAD")
        self.write_file("src/version_counter", "1.01\n")
        self.git("commit", "-q", "-am", "raise the version")
        self.assertEqual(changed_paths("develop", "HEAD", self.folder_str),
                         ["src/version_counter"])
        self.assertFalse(branch_needs_full_suite("develop", "HEAD",
                                                 self.folder_str))
        for base_str, expected_list in (
                ("develop", ["full_suite=false"]),
                ("main", ["full_suite=true"])):
            with self.subTest(base_str=base_str):
                self.git("update-ref", f"refs/remotes/origin/{base_str}",
                         "HEAD~1")
                output_path_str = os.path.join(self.folder_str, "out.txt")
                argument_list = ["ci_changed_files.py", "--base", base_str,
                                 "--head", "HEAD", "--github-output",
                                 output_path_str]
                with mock.patch.object(ci_changed_files,
                                       "REPOSITORY_ROOT_STR",
                                       self.folder_str), \
                        mock.patch.object(sys, "argv", argument_list), \
                        mock.patch("sys.stdout", new=io.StringIO()):
                    self.assertEqual(ci_changed_files.main(), 0)
                with open(output_path_str, encoding="utf-8") as output_file:
                    self.assertEqual(output_file.read().split(),
                                     expected_list)
                os.remove(output_path_str)

    @covers("PCR-00079", "PCR-00058")
    def test_tutorial_branch_writes_its_decision(self) -> None:
        """A branch that changes a tutorial script and the version file
        skips the tests into develop, and every test runs into main.

        Inputs: none.
        Outputs: none.
        """
        self.write_file("src/version_counter", "1.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version file")
        self.git("update-ref", "refs/remotes/origin/develop", "HEAD")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        os.makedirs(os.path.join(self.folder_str, "tutorials"))
        self.write_file("tutorials/tutorial_script.md", "script\n")
        self.write_file("src/version_counter", "1.001\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "tutorials")
        for base_str, expected_list in (
                ("develop", ["full_suite=false"]),
                ("main", ["full_suite=true"])):
            with self.subTest(base_str=base_str):
                output_path_str = os.path.join(self.folder_str, "out.txt")
                argument_list = ["ci_changed_files.py", "--base", base_str,
                                 "--head", "HEAD", "--github-output",
                                 output_path_str]
                with mock.patch.object(ci_changed_files,
                                       "REPOSITORY_ROOT_STR",
                                       self.folder_str), \
                        mock.patch.object(sys, "argv", argument_list), \
                        mock.patch("sys.stdout", new=io.StringIO()):
                    self.assertEqual(ci_changed_files.main(), 0)
                with open(output_path_str, encoding="utf-8") as output_file:
                    self.assertEqual(output_file.read().split(),
                                     expected_list)
                os.remove(output_path_str)

    @covers("PCR-00078")
    def test_renamed_version_file_runs_every_test(self) -> None:
        """Moving src/version_counter changes two paths, so every test runs.

        Inputs: none.
        Outputs: none.
        """
        self.write_file("src/version_counter", "1.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "version file")
        self.git("update-ref", "refs/remotes/origin/develop", "HEAD")
        self.git("mv", "src/version_counter", "src/version_number")
        self.git("commit", "-q", "-m", "move")
        self.assertTrue(branch_needs_full_suite("develop", "HEAD",
                                                self.folder_str))

    @covers("PCR-00078")
    def test_git_failure_runs_every_test(self) -> None:
        """When git can't compare with the base, every test runs.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(branch_needs_full_suite("no-such-branch", "HEAD",
                                                self.folder_str))


if __name__ == "__main__":
    unittest.main()
