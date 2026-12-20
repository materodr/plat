"""Reviewer's tests of the split of a long matrix (LLPR-00038): for every
limit, wherever the cut falls (on a table header, on its separator, in a
row, between tables, on a line longer than the limit), the comments give
back the whole matrix, and a part never cuts a line."""

import unittest

from tests.split_matrix_comment import MARKER_STR, split_matrix
from tests.support import covers

FIRST_HEADER_STR = "| HLFR | LLFR | Tests | Result |\n|---|---|---|---|\n"
SECOND_HEADER_STR = "| Test | Status |\n|---|---|\n"


def two_table_matrix() -> str:
    """Build a matrix with two tables, text between them and one long
    line.

    Inputs: none.
    Outputs: the matrix text.
    """
    first_row_str = "".join(f"| HLFR-{index_i:05d} | LLFR-{index_i:05d} | "
                            f"t{index_i}: passed | pass |\n"
                            for index_i in range(12))
    second_row_str = "".join(f"| tests.t.T.test_{index_i} | passed |\n"
                             for index_i in range(9))
    return ("# Test matrix\n\nSource hash: `abc`\n\n" + FIRST_HEADER_STR
            + first_row_str + "\n" + "x" * 300 + "\n\n" + SECOND_HEADER_STR
            + second_row_str + "\nLLFRs without a test: none.")


def part_body(comment_str: str) -> str:
    """Take the heading off one comment.

    Inputs:
        comment_str: the text of one comment of split_matrix.
    Outputs: the matrix text that the comment carries, repeated table
        header included.
    """
    body_str = comment_str.split("\n\n", 1)[1]
    if body_str.startswith("_Test matrix, part"):
        body_str = body_str.split("\n\n", 1)[1]
    return body_str


class SplitEveryLimitTest(unittest.TestCase):
    """Check the split for every limit from tiny to larger than the
    matrix."""

    @covers("LLPR-00038")
    def test_nothing_lost_for_any_limit(self) -> None:
        """Joined in order, without repeated headers, the parts give
        back the matrix exactly, and each part ends at a line end.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = two_table_matrix()
        line_set = set(matrix_str.splitlines())
        for limit_i in range(1, len(matrix_str) + 50, 7):
            with self.subTest(limit_i=limit_i):
                comment_list = split_matrix(matrix_str, "c" * 40, limit_i)
                rebuilt_str = ""
                for part_i, comment_str in enumerate(comment_list, 1):
                    self.assertTrue(comment_str.startswith(
                        f"{MARKER_STR}\nCI run for commit {'c' * 40}\n"))
                    body_str = part_body(comment_str)
                    rest_str = matrix_str[len(rebuilt_str):]
                    if part_i > 1 and not rest_str.startswith(body_str):
                        for header_str in (FIRST_HEADER_STR,
                                           SECOND_HEADER_STR):
                            if body_str.startswith(header_str):
                                body_str = body_str[len(header_str):]
                                break
                    self.assertTrue(rest_str.startswith(body_str))
                    for line_str in body_str.splitlines():
                        self.assertIn(line_str, line_set)
                    rebuilt_str += body_str
                self.assertEqual(rebuilt_str, matrix_str)

    @covers("LLPR-00038")
    def test_part_numbers_match_count(self) -> None:
        """With several parts, each names its number and the count; with
        one, none does.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = two_table_matrix()
        self.assertNotIn("_Test matrix, part",
                         split_matrix(matrix_str, "c")[0])
        comment_list = split_matrix(matrix_str, "c", 200)
        self.assertGreater(len(comment_list), 2)
        for part_i, comment_str in enumerate(comment_list, 1):
            self.assertIn(f"_Test matrix, part {part_i} of "
                          f"{len(comment_list)}._", comment_str)

    @covers("LLPR-00038")
    def test_empty_matrix_is_one_comment(self) -> None:
        """An empty matrix still gives one comment with the marker.

        Inputs: none.
        Outputs: none.
        """
        comment_list = split_matrix("", "c")
        self.assertEqual(len(comment_list), 1)
        self.assertTrue(comment_list[0].startswith(MARKER_STR))


if __name__ == "__main__":
    unittest.main()
