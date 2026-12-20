"""Split the test matrix into pull request comments (LLPR-00038).

Usage:
    python tests/split_matrix_comment.py --matrix PATH --commit SHA
        [--limit CHARACTERS] [--output-prefix PREFIX]

The test matrix of each release must be kept complete in the comments
that CI posts on its release pull request (LLPR-00038). GitHub refuses a
comment longer than 262144 characters, so a longer matrix is split, at
line ends, across several comments, none of which is cut. Each comment
starts with the marker `<!-- test-matrix -->`, which the workflow uses
to find the comments of an earlier run, and names its part. A part that
starts inside a table repeats the two header lines of that table, so
that each comment shows a readable table.

The script writes the comments to <prefix>1.md, <prefix>2.md, ... and
prints their number. It uses only the standard library.
"""

import argparse
import sys

MARKER_STR = "<!-- test-matrix -->"
# LLPR-00038: GitHub's limit is 262144 characters; the rest is room for
# the heading of each part.
DEFAULT_LIMIT_I = 255000
DEFAULT_OUTPUT_PREFIX_STR = "matrix_comment_"


def table_header(line_list: list, index_i: int) -> list:
    """Find the header lines of the table that a line belongs to.

    Inputs:
        line_list: the lines of the matrix.
        index_i: the index of a line.
    Outputs: the two header lines (the column names and the separator)
        of the table that holds the line, or an empty list when the
        line isn't the row of a table.
    """
    if not line_list[index_i].startswith("|"):
        return []
    start_i = index_i
    while start_i > 0 and line_list[start_i - 1].startswith("|"):
        start_i -= 1
    if start_i == index_i or index_i - start_i < 2:
        return []
    return line_list[start_i:start_i + 2]


def split_matrix(matrix_str: str, commit_str: str,
                 limit_i: int = DEFAULT_LIMIT_I) -> list:
    """Split the matrix of a CI run into the texts of its comments.

    Inputs:
        matrix_str: the whole test matrix built by the run.
        commit_str: the commit that the run tested.
        limit_i: the most characters of matrix text in one comment.
    Outputs: the list of comment texts, at least one. Each starts with
        the marker and the commit; with several parts, each names its
        part. Joined in order, without their headings and repeated
        table headers, the parts give back the whole matrix (LLPR-00038).
        A single line longer than the limit stays whole in its part.
    """
    line_list = matrix_str.splitlines(keepends=True)
    body_list = []
    current_list = []
    current_size_i = 0
    for index_i, line_str in enumerate(line_list):
        if current_list and current_size_i + len(line_str) > limit_i:
            body_list.append("".join(current_list))
            current_list = list(table_header(
                [text_str.rstrip("\n") for text_str in line_list], index_i))
            current_list = [text_str + "\n" for text_str in current_list]
            current_size_i = sum(len(text_str) for text_str in current_list)
        current_list.append(line_str)
        current_size_i += len(line_str)
    body_list.append("".join(current_list))
    part_count_i = len(body_list)
    comment_list = []
    for part_i, body_str in enumerate(body_list, start=1):
        heading_str = f"{MARKER_STR}\nCI run for commit {commit_str}\n"
        if part_count_i > 1:
            heading_str += (f"\n_Test matrix, part {part_i} of "
                            f"{part_count_i}._\n")
        comment_list.append(heading_str + "\n" + body_str)
    return comment_list


def main() -> int:
    """Write the comment files of a matrix and print their number.

    Inputs: command-line arguments (see module docstring).
    Outputs: the process exit code, always 0.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--matrix", required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT_I)
    parser.add_argument("--output-prefix", default=DEFAULT_OUTPUT_PREFIX_STR)
    argument_namespace = parser.parse_args()
    with open(argument_namespace.matrix, encoding="utf-8") as matrix_file:
        matrix_str = matrix_file.read()
    comment_list = split_matrix(matrix_str, argument_namespace.commit,
                                argument_namespace.limit)
    for part_i, comment_str in enumerate(comment_list, start=1):
        with open(f"{argument_namespace.output_prefix}{part_i}.md", "w",
                  encoding="utf-8") as comment_file:
            comment_file.write(comment_str)
    print(len(comment_list))
    return 0


if __name__ == "__main__":
    sys.exit(main())
