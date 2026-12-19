"""Tests of the version file rules (PCR-00131 to PCR-00133, COR-00026).

VersionFileHealthTest is the version file test of PCR-00132: it is the
only test of the CI run of a pull request into develop that changes only
src/version_counter (PCR-00131), so it needs only the standard library.
VersionRuleTest checks the rule itself on the cases the owner settled in
#289, and the comparison of PCR-00133.
"""

import os
import tempfile
import unittest

from tests.check_version_file import (
    REPOSITORY_ROOT_STR, VERSION_PATH_STR, version_content_problem,
    version_file_problem, version_value)
from tests.support import covers

# The owner's answers of 2026-11-07 in #289.
HEALTHY_LIST = ["1.0", "1.01", "2", "10.25", "0", "0.0", "01.0",
                " 1.01\n", "1.0\r\n"]
UNHEALTHY_LIST = ["", " \n", "nan", "inf", "-1.0", "1e3", "1_0", "2.3.1",
                  "v1.0", "1,01", ".5", "1.", "+1", "1.0-beta", "1.0\n2.0",
                  "1 0", "١.0"]


class VersionFileHealthTest(unittest.TestCase):
    """The version file test of PCR-00132."""

    @covers("PCR-00132", "PCR-00131", "COR-00026", "HLFR-00172")
    def test_version_file_is_healthy(self) -> None:
        """src/version_counter can be read and holds a number that the
        top panel can show.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(REPOSITORY_ROOT_STR, VERSION_PATH_STR)
        self.assertEqual(version_file_problem(path_str), "")


class VersionRuleTest(unittest.TestCase):
    """The rule of PCR-00132 and the comparison of PCR-00133."""

    @covers("PCR-00132")
    def test_healthy_values(self) -> None:
        """Digits with at most one dot and digits after it pass.

        Inputs: none.
        Outputs: none.
        """
        for text_str in HEALTHY_LIST:
            with self.subTest(text_str=text_str):
                self.assertEqual(
                    version_content_problem(text_str.encode("utf-8")), "")

    @covers("PCR-00132")
    def test_unhealthy_values(self) -> None:
        """Every other content fails, with a reason.

        Inputs: none.
        Outputs: none.
        """
        for text_str in UNHEALTHY_LIST:
            with self.subTest(text_str=text_str):
                self.assertNotEqual(
                    version_content_problem(text_str.encode("utf-8")), "")

    @covers("PCR-00132")
    def test_unreadable_files(self) -> None:
        """A missing file and a file that isn't UTF-8 fail.

        Inputs: none.
        Outputs: none.
        """
        with tempfile.TemporaryDirectory() as folder_str:
            path_str = os.path.join(folder_str, "version_counter")
            self.assertIn("can't be read", version_file_problem(path_str))
            with open(path_str, "wb") as version_file:
                version_file.write(b"\xff\xfe1.0")
            self.assertIn("UTF-8", version_file_problem(path_str))

    @covers("PCR-00133")
    def test_decimal_comparison(self) -> None:
        """Numbers compare as decimals: 1.10 > 1.09, 1.10 == 1.1.

        Inputs: none.
        Outputs: none.
        """
        self.assertGreater(version_value(b"1.01"), version_value(b"1.0"))
        self.assertGreater(version_value(b"1.10"), version_value(b"1.09"))
        self.assertEqual(version_value(b"1.10"), version_value(b"1.1"))
        self.assertGreater(version_value(b"1.2"), version_value(b"1.10"))
        with self.assertRaises(ValueError):
            version_value(b"nan")


if __name__ == "__main__":
    unittest.main()
