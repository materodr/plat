"""Tests of the matrix comments of a pull request (LLPR-00070): the split
of a long matrix, and the step of the "tests" job that posts it."""

import importlib.util
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

from tests.split_matrix_comment import MARKER_STR, split_matrix
from tests.support import covers

REPOSITORY_ROOT_STR = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
WORKFLOW_PATH_STR = os.path.join(REPOSITORY_ROOT_STR, ".github",
                                 "workflows", "tests.yml")
YAML_AVAILABLE_B = importlib.util.find_spec("yaml") is not None
BASH_AVAILABLE_B = shutil.which("bash") is not None
POST_STEP_NAME_STR = "Post the test matrix on the pull request"
HEADER_STR = ("| HLFR | LLFR | Tests (last run status) | Result |\n"
              "|---|---|---|---|\n")


def sample_matrix(row_count_i: int) -> str:
    """Build a matrix text with a table of a given number of rows.

    Inputs:
        row_count_i: the number of rows of the table.
    Outputs: the matrix text.
    """
    row_str = "".join(f"| HLFR-{index_i:05d} | LLFR-{index_i:05d} | "
                      f"tests.test_x.T.test_{index_i}: passed | pass |\n"
                      for index_i in range(row_count_i))
    return ("# Test matrix\n\nSource hash: `abc`\n\n" + HEADER_STR + row_str
            + "\nLLFRs without a test: none.\n")


def strip_part(comment_str: str) -> str:
    """Take the heading and a repeated table header off one comment.

    Inputs:
        comment_str: the text of one comment of split_matrix.
    Outputs: the part of the matrix that the comment carries.
    """
    body_str = comment_str.split("\n\n", 1)[1]
    if body_str.startswith("_Test matrix, part"):
        body_str = body_str.split("\n\n", 1)[1]
    return body_str


class SplitMatrixTest(unittest.TestCase):
    """Check the split of a matrix into comments."""

    @covers("LLPR-00070")
    def test_short_matrix_is_one_comment(self) -> None:
        """A matrix that fits stays one comment, with no part line.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = sample_matrix(3)
        comment_list = split_matrix(matrix_str, "abc123")
        self.assertEqual(len(comment_list), 1)
        self.assertTrue(comment_list[0].startswith(
            f"{MARKER_STR}\nCI run for commit abc123\n"))
        self.assertNotIn("part 1", comment_list[0])
        self.assertTrue(comment_list[0].endswith(matrix_str))

    @covers("LLPR-00070")
    def test_long_matrix_is_split_and_nothing_is_lost(self) -> None:
        """Every comment fits, names its part and repeats the table
        header; together they give back the whole matrix.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = sample_matrix(400)
        limit_i = 2000
        comment_list = split_matrix(matrix_str, "abc", limit_i)
        self.assertGreater(len(comment_list), 5)
        rebuilt_str = ""
        for part_i, comment_str in enumerate(comment_list, start=1):
            with self.subTest(part_i=part_i):
                self.assertTrue(comment_str.startswith(MARKER_STR))
                self.assertIn(f"part {part_i} of {len(comment_list)}",
                              comment_str)
                part_str = strip_part(comment_str)
                self.assertLessEqual(len(part_str), limit_i)
                if part_i > 1:
                    self.assertTrue(part_str.startswith(HEADER_STR))
                    part_str = part_str[len(HEADER_STR):]
                rebuilt_str += part_str
        self.assertEqual(rebuilt_str, matrix_str)

    @covers("LLPR-00070")
    def test_real_limit_fits_github(self) -> None:
        """With the default limit, each comment stays under GitHub's
        262144 characters.

        Inputs: none.
        Outputs: none.
        """
        comment_list = split_matrix(sample_matrix(8000), "a" * 40)
        self.assertGreater(len(comment_list), 1)
        for comment_str in comment_list:
            self.assertLess(len(comment_str), 262144)


@unittest.skipUnless(YAML_AVAILABLE_B and BASH_AVAILABLE_B,
                     "needs PyYAML and bash")
class PostStepTest(unittest.TestCase):
    """Run the post step of tests.yml with a fake gh."""

    def run_step(self, matrix_str: str, existing_id_list: list) -> list:
        """Run the step in a temporary folder and log the calls of gh.

        Inputs:
            matrix_str: the matrix that the run built.
            existing_id_list: the ids of the matrix comments of an
                earlier run.
        Outputs: the list of logged gh calls, one text per call.
        """
        import yaml
        with open(WORKFLOW_PATH_STR, encoding="utf-8") as workflow_file:
            workflow_dict = yaml.safe_load(workflow_file)
        step_list = [step_dict for step_dict
                     in workflow_dict["jobs"]["tests"]["steps"]
                     if step_dict.get("name") == POST_STEP_NAME_STR]
        self.assertEqual(len(step_list), 1)
        script_str = step_list[0]["run"].replace(
            "${{ github.event.pull_request.head.sha }}", "f" * 40)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        folder_str = folder.name
        os.makedirs(os.path.join(folder_str, "tests"))
        shutil.copy(os.path.join(REPOSITORY_ROOT_STR, "tests",
                                 "split_matrix_comment.py"),
                    os.path.join(folder_str, "tests"))
        with open(os.path.join(folder_str, "test_matrix_ci.md"), "w",
                  encoding="utf-8") as matrix_file:
            matrix_file.write(matrix_str)
        bin_str = os.path.join(folder_str, "bin")
        os.makedirs(bin_str)
        log_str = os.path.join(folder_str, "gh.log")
        gh_path_str = os.path.join(bin_str, "gh")
        with open(gh_path_str, "w", encoding="utf-8") as gh_file:
            gh_file.write("#!/bin/bash\n"
                          f"echo \"$*\" >> {log_str}\n"
                          "case \"$*\" in *--jq*) printf '%s\\n' "
                          + " ".join(str(id_i) for id_i in existing_id_list)
                          + " | tr ' ' '\\n' | grep . ;; esac\n"
                          "exit 0\n")
        os.chmod(gh_path_str, os.stat(gh_path_str).st_mode | stat.S_IEXEC)
        python_bin_str = os.path.join(folder_str, "pybin")
        os.makedirs(python_bin_str)
        os.symlink(sys.executable, os.path.join(python_bin_str, "python"))
        environment_dict = dict(os.environ, REPOSITORY="o/r", PULL_NUMBER="7",
                                PATH=f"{bin_str}:{python_bin_str}:"
                                     + os.environ["PATH"])
        subprocess.run(["bash", "-e", "-c", script_str], cwd=folder_str,
                       env=environment_dict, check=True,
                       capture_output=True)
        with open(log_str, encoding="utf-8") as log_file:
            return [line_str for line_str in log_file.read().splitlines()
                    if "--jq" not in line_str]

    @covers("LLPR-00070")
    def test_first_run_posts_one_comment(self) -> None:
        """With no earlier comment, one comment is created.

        Inputs: none.
        Outputs: none.
        """
        call_list = self.run_step(sample_matrix(3), [])
        self.assertEqual(len(call_list), 1)
        self.assertIn("issues/7/comments", call_list[0])
        self.assertIn("matrix_comment_1.md", call_list[0])

    @covers("LLPR-00070")
    def test_later_run_updates_and_deletes_extra_comments(self) -> None:
        """A shorter matrix updates the first comment and deletes the
        comments of the earlier run that are left over.

        Inputs: none.
        Outputs: none.
        """
        call_list = self.run_step(sample_matrix(3), [11, 12, 13])
        self.assertEqual(len(call_list), 3)
        self.assertIn("PATCH", call_list[0])
        self.assertIn("comments/11", call_list[0])
        self.assertTrue(all("DELETE" in call_str
                            for call_str in call_list[1:]))
        self.assertIn("comments/12", call_list[1])
        self.assertIn("comments/13", call_list[2])

    @covers("LLPR-00070")
    def test_long_matrix_posts_every_part(self) -> None:
        """A matrix longer than one comment posts each part, updating
        the earlier comment first.

        Inputs: none.
        Outputs: none.
        """
        call_list = self.run_step(sample_matrix(6000), [21])
        self.assertGreater(len(call_list), 1)
        self.assertIn("PATCH", call_list[0])
        self.assertIn("comments/21", call_list[0])
        for part_i, call_str in enumerate(call_list[1:], start=2):
            self.assertNotIn("PATCH", call_str)
            self.assertNotIn("DELETE", call_str)
            self.assertIn(f"matrix_comment_{part_i}.md", call_str)


if __name__ == "__main__":
    unittest.main()
