"""Check the version number of src/version_counter (PCR-00120, PCR-00121).

Usage:
    python tests/check_version_file.py [PATH]

PCR-00120: the file can be read as UTF-8 text, and its content, without
the spaces and line breaks at its ends, is one or more digits, optionally
followed by a dot and one or more digits, for example `1.0` or `1.01`.
PCR-00121: the release pull request from develop to main raises that
number; version_value() gives the decimal number that is compared.

The script prints the result for PATH, src/version_counter by default,
and exits with 1 when the file fails the rule. It uses only the standard
library, so the `tests` job runs it with no other package.
"""

import decimal
import os
import re
import sys

TESTS_FOLDER_STR = os.path.dirname(os.path.abspath(__file__))
REPOSITORY_ROOT_STR = os.path.dirname(TESTS_FOLDER_STR)
# COR-00022: the file that holds the version number.
VERSION_PATH_STR = "src/version_counter"
# PCR-00120: digits, then at most one dot followed by digits. Only ASCII
# digits count, so that a digit of another script never passes.
HEALTHY_VERSION_PATTERN_STR = r"[0-9]+(\.[0-9]+)?"


def version_content_problem(content_bytes: bytes) -> str:
    """Tell what is wrong with the content of a version file (PCR-00120).

    Inputs:
        content_bytes: the bytes of the file.
    Outputs: "" when the content passes the rule, otherwise a sentence
        that gives the reason.
    """
    try:
        text_str = content_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return "it can't be read as UTF-8 text."
    number_str = text_str.strip()
    if not number_str:
        return "it holds no number."
    if not re.fullmatch(HEALTHY_VERSION_PATTERN_STR, number_str):
        return (f"its content {number_str!r} is not one or more digits, "
                "optionally followed by a dot and one or more digits.")
    return ""


def version_value(content_bytes: bytes) -> decimal.Decimal:
    """Return the number of a version file as a decimal (PCR-00121).

    Inputs:
        content_bytes: the bytes of a file that passes PCR-00120.
    Outputs: the number, so that 1.10 is greater than 1.09 and equal to
        1.1. Raises ValueError when the content fails PCR-00120.
    """
    problem_str = version_content_problem(content_bytes)
    if problem_str:
        raise ValueError(problem_str)
    return decimal.Decimal(content_bytes.decode("utf-8").strip())


def version_file_problem(path_str: str) -> str:
    """Tell what is wrong with a version file on disk (PCR-00120).

    Inputs:
        path_str: the path of the file.
    Outputs: "" when the file passes the rule, otherwise the reason.
    """
    try:
        with open(path_str, "rb") as version_file:
            content_bytes = version_file.read()
    except OSError as error:
        return f"it can't be read: {error}."
    return version_content_problem(content_bytes)


def main() -> int:
    """Print the result of the check for one version file.

    Inputs: an optional path on the command line.
    Outputs: the process exit code, 0 when the file passes PCR-00120.
    """
    path_str = (sys.argv[1] if len(sys.argv) > 1
                else os.path.join(REPOSITORY_ROOT_STR, VERSION_PATH_STR))
    problem_str = version_file_problem(path_str)
    if problem_str:
        print(f"Result: fail, {path_str} fails PCR-00120: {problem_str}")
        return 1
    print(f"Result: pass, {path_str} holds a healthy version number "
          "(PCR-00120).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
