"""Reviewer's check of #36: a release pull request into main that changes
no file of the list of LLPR-00031 skips the tests, so the `tests` check
needs no matrix of its run, and still checks the version (LLPR-00051)
and tests/not_implemented.txt (LLPR-00042)."""

import io
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from tests import check_pr_ready
from tests.check_version_file import VERSION_PATH_STR
from tests.support import covers


class ReleaseSkipTest(unittest.TestCase):
    """Run check_in_ci on a release branch in a temporary repository."""

    def setUp(self) -> None:
        """Create a repository whose first commit is origin/main.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder_str = folder.name
        self.git("init", "-q")
        for folder_str in ("tests", "src"):
            os.makedirs(os.path.join(self.folder_str, folder_str))
        self.write_file("src/code.py", "one\n")
        self.write_file(VERSION_PATH_STR, "1.0\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "first")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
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

    def release(self, version_str: str) -> tuple:
        """Commit a release that changes only documents and the version,
        then run check_in_ci into main with no matrix file.

        Inputs:
            version_str: the version number of the release.
        Outputs: the exit code and the printed text.
        """
        self.write_file("CLAUDE.md", "notes " + version_str + "\n")
        self.write_file(VERSION_PATH_STR, version_str + "\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "release " + version_str)
        output = io.StringIO()
        with mock.patch.object(check_pr_ready, "REPOSITORY_ROOT_STR",
                               self.folder_str), \
                mock.patch("sys.stdout", new=output):
            code_i = check_pr_ready.check_in_ci(
                "main", "HEAD", os.path.join(self.folder_str, "none.md"))
        return code_i, output.getvalue()

    @covers("LLPR-00031", "LLPR-00056")
    def test_skipped_release_needs_no_matrix(self) -> None:
        """A raised version with only documents passes with no matrix.

        Inputs: none.
        Outputs: none.
        """
        code_i, output_str = self.release("1.01")
        self.assertEqual(code_i, 0, output_str)
        self.assertIn("skipped", output_str)

    @covers("LLPR-00031", "LLPR-00051")
    def test_skipped_release_still_checks_the_version(self) -> None:
        """A skipped release whose version isn't raised still fails.

        Inputs: none.
        Outputs: none.
        """
        code_i, output_str = self.release("1.0")
        self.assertEqual(code_i, 1, output_str)
        self.assertIn("LLPR-00051", output_str)

    @covers("LLPR-00031", "LLPR-00042")
    def test_skipped_release_still_checks_the_list(self) -> None:
        """A skipped release fails while main lists an HLFR as not
        implemented, though the release itself doesn't touch the list.

        Inputs: none.
        Outputs: none.
        """
        self.write_file("tests/not_implemented.txt", "HLFR-00001 Later.\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "list")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        code_i, output_str = self.release("1.01")
        self.assertEqual(code_i, 1, output_str)
        self.assertIn("HLFR-00001", output_str)


if __name__ == "__main__":
    unittest.main()
