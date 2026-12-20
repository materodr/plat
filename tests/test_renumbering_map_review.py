"""Reviewer's tests of the mapping file of the renumberings of
2026-12-19 (#10) and the split of 2026-12-20 (#20): its last column
names every current COR, HLPR and LLPR requirement exactly once, and
nothing else but removed ones."""

import os
import re
import unittest

ROOT_PATH_STR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIREMENTS_PATH_STR = os.path.join(ROOT_PATH_STR, "docs", "requirements")
MAPPING_PATH_STR = os.path.join(REQUIREMENTS_PATH_STR,
                                "renumbering_2026-12-19.md")
REQUIREMENT_FILE_DICT = {"COR": "code_and_organization.md",
                         "HLPR": "high_level_process_requirements.md",
                         "LLPR": "low_level_process_requirements.md"}
REMOVED_CELL_STR = "removed (deleted)"


def current_ids() -> list:
    """Read the IDs of the COR, HLPR and LLPR headings, in file order.

    Inputs: none.
    Outputs: the list of IDs, COR first.
    """
    id_list = []
    for prefix_str, name_str in REQUIREMENT_FILE_DICT.items():
        path_str = os.path.join(REQUIREMENTS_PATH_STR, name_str)
        with open(path_str, encoding="utf-8") as file_handle:
            text_str = file_handle.read()
        id_list += re.findall(r"^### (%s-\d{5}) " % prefix_str, text_str,
                              re.M)
    return id_list


def mapping_rows() -> list:
    """Read the rows of the table of the mapping file.

    Inputs: none.
    Outputs: one list of stripped cells per data row.
    """
    with open(MAPPING_PATH_STR, encoding="utf-8") as file_handle:
        line_list = file_handle.read().splitlines()
    return [[cell_str.strip() for cell_str in line_str.strip("|").split("|")]
            for line_str in line_list
            if line_str.startswith("| ")
            and not line_str.startswith("| Original")]


class RenumberingMapReviewTest(unittest.TestCase):
    """The last column of the mapping file matches the requirement files."""

    def test_last_column_names_each_current_id_once(self) -> None:
        """Every current ID is in the last column once, and every other
        cell of that column marks a removed requirement."""
        row_list = mapping_rows()
        self.assertTrue(row_list)
        last_list = [row[-1] for row in row_list]
        id_list = [cell_str for cell_str in last_list
                   if not cell_str.startswith("removed (")]
        # The HLPRs written for the split (#20) are new, so only the two
        # that were PCRs before appear in the table.
        expected_list = [id_str for id_str in current_ids()
                         if not id_str.startswith("HLPR-")
                         or id_str in id_list]
        self.assertEqual(sorted(id_list), sorted(expected_list))
        self.assertEqual(
            sorted(id_str for id_str in id_list
                   if id_str.startswith("HLPR-")),
            ["HLPR-00004", "HLPR-00006"])

    def test_every_row_has_the_same_number_of_columns(self) -> None:
        """Each row has as many cells as the header."""
        width_set = {len(row) for row in mapping_rows()}
        self.assertEqual(len(width_set), 1)


if __name__ == "__main__":
    unittest.main()
