"""Reviewer's check of #34: once the shards are gone, no code, workflow
or test names the deleted rule of the parallel shards or the removed
shard machinery (LLPR-00046, LLPR-00031)."""

import os
import re
import subprocess
import unittest

from tests.build_test_matrix import REPOSITORY_ROOT_STR
from tests.support import covers

# Built from parts, so that this file doesn't match its own patterns.
LEFTOVER_PATTERN_STR = "|".join([
    r"LLPR-0003" + "2", r"ci_" + "shards", r"run_" + "parallel",
    r"ci_test_" + "durations", r"--from-" + "results", r"test-" + "shard"])
CHECKED_FOLDER_LIST = ["src", "tests", ".github", "docs/process_images"]


def tracked_files() -> list:
    """List the files that git tracks in the checked folders.

    Inputs: none.
    Outputs: the paths, relative to the repository root.
    """
    output_str = subprocess.run(
        ["git", "ls-files", "--", *CHECKED_FOLDER_LIST],
        cwd=REPOSITORY_ROOT_STR, capture_output=True, text=True,
        check=True).stdout
    return [path_str for path_str in output_str.splitlines()
            if path_str.endswith((".py", ".yml", ".yaml", ".md", ".txt",
                                  ".json", ".svg"))]


class NoShardLeftoversTest(unittest.TestCase):
    """No file names the deleted requirement or the removed scripts."""

    @covers("LLPR-00031")
    def test_no_leftover_mention(self) -> None:
        """Each tracked text file is free of the shard names.

        Inputs: none.
        Outputs: none.
        """
        pattern = re.compile(LEFTOVER_PATTERN_STR)
        found_list = []
        for path_str in tracked_files():
            with open(os.path.join(REPOSITORY_ROOT_STR, path_str),
                      encoding="utf-8", errors="replace") as text_file:
                for number_i, line_str in enumerate(text_file, 1):
                    if pattern.search(line_str):
                        found_list.append(f"{path_str}:{number_i}")
        self.assertEqual(found_list, [])


if __name__ == "__main__":
    unittest.main()
