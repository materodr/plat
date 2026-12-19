"""Tests for the local parallel test runner (tests/run_parallel.py).

Only the bookkeeping is tested here: the outcome files, the modules of
a stopped worker and the test it stopped in. No test process is started.
"""

import os
import tempfile
import unittest

from tests import run_parallel


class RunParallelTest(unittest.TestCase):
    """The outcome files of the workers."""

    def setUp(self) -> None:
        """Create a folder for the files.

        Inputs: none.
        Outputs: none.
        """
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def write(self, name_str: str, text_str: str) -> str:
        """Write a file of the folder.

        Inputs:
            name_str: its name.
            text_str: its content.
        Outputs: its path.
        """
        path_str = os.path.join(self.folder.name, name_str)
        with open(path_str, "w", encoding="utf-8") as output_file:
            output_file.write(text_str)
        return path_str

    def test_failed_subtest_wins_over_its_test(self) -> None:
        """A failed subtest keeps its test failed; a missing file is
        empty.

        Inputs: none.
        Outputs: none.
        """
        path_str = self.write("a.results", (
            "failed\ttests.view.test_a.A.test_x\n"
            "passed\ttests.view.test_a.A.test_x\n"
            "passed\ttests.view.test_a.A.test_y\n"))
        self.assertEqual(run_parallel.read_results(path_str), {
            "tests.view.test_a.A.test_x": "failed",
            "tests.view.test_a.A.test_y": "passed"})
        self.assertEqual(run_parallel.read_results(
            os.path.join(self.folder.name, "missing.results")), {})

    def test_stopped_worker(self) -> None:
        """The modules left unfinished and the test that stopped.

        Inputs: none.
        Outputs: none.
        """
        status_dict = {"tests.view.test_a.A.test_x": "passed"}
        self.assertEqual(run_parallel.unfinished_modules(
            ["tests.view.test_a", "tests.view.test_b"], status_dict,
            {"tests.view.test_a": 2, "tests.view.test_b": 1}),
            ["tests.view.test_a", "tests.view.test_b"])
        self.assertEqual(run_parallel.unfinished_modules(
            ["tests.view.test_a"], status_dict, {"tests.view.test_a": 1}),
            [])
        log_path_str = self.write("a.log", (
            "test_x (tests.view.test_a.A) ... ok\n"
            "test_y (tests.view.test_a.A)\nTraceback\n"))
        self.assertEqual(run_parallel.stopped_test_str(log_path_str,
                                                       status_dict),
                         "tests.view.test_a.A.test_y")
        self.assertEqual(run_parallel.stopped_test_str(
            log_path_str, dict(status_dict, **{
                "tests.view.test_a.A.test_y": "failed"})), "")


if __name__ == "__main__":
    unittest.main()
