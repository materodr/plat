"""Decide whether a pull request must run every test (PCR-00078).

Usage:
    python tests/ci_changed_files.py --base BRANCH --head COMMIT
        [--head-branch NAME] [--github-output PATH]

A pull request into develop runs every test when its branch changes a
file of the list of PCR-00078: a file under src/, tests/ (the sample
files of tests/user_tests included), bin/ or .github/workflows/, a
build script (build_executable.py, rebuild_and_launch.py,
package_release.py), a requirements*.txt file, or the HLFR or LLFR file.
Otherwise the tests are skipped (PCR-00079), and the requirement checks
still run (PCR-00080). A pull request into develop that changes only
tests/test_matrix.md, and the matrix pull request into main from a test
matrix branch (PCR-00002, PCR-00061, PCR-00085), skip the tests too
(PCR-00083). A pull request into develop that changes only
src/version_counter runs only the version file test (PCR-00131,
PCR-00132) and skips the requirement and PEP 8 checks (PCR-00134); one
that changes only files outside the list of PCR-00078 besides it, which
leaves the version file out, runs only the version file test too
(PCR-00137). A pull request into develop that changes only files under
tutorials/ or .claude/skills/tutorial-videos/, besides
src/version_counter, skips the requirement and PEP 8 checks too
(PCR-00140).
Every other pull request into main, the release pull request from
develop included, runs every test (PCR-00058).

The script compares the head of the pull request with its base branch
and prints its decision and the changed files. With --github-output it
also appends `full_suite=true` or `full_suite=false`, and
`version_only=true` or `version_only=false`, `version_test=true` or
`version_test=false`, and `tutorial_only=true` or `tutorial_only=false`,
to that file, the
$GITHUB_OUTPUT of a GitHub Actions step. When git can't tell the
changed files, or nothing changed, it decides to run every test, so
that a doubt never skips a test. The workflow treats a missing decision
the same way: only an explicit `false` skips.

It uses only the standard library, so any Python 3 can run it.
"""

import argparse
import fnmatch
import os
import subprocess
import sys

TESTS_FOLDER_STR = os.path.dirname(os.path.abspath(__file__))
REPOSITORY_ROOT_STR = os.path.dirname(TESTS_FOLDER_STR)
if REPOSITORY_ROOT_STR not in sys.path:
    sys.path.insert(0, REPOSITORY_ROOT_STR)

from tests.find_affected_requirements import (  # noqa
    HIGH_LEVEL_PATH_STR, LOW_LEVEL_PATH_STR, run_git)

MAIN_BRANCH_STR = "main"
MATRIX_PATH_STR = "tests/test_matrix.md"
# PCR-00131: the file whose change alone runs only the version file test.
VERSION_PATH_STR = "src/version_counter"
# PCR-00002: the branches of the matrix pull requests of PCR-00061 and
# PCR-00085.
TEST_MATRIX_BRANCH_PREFIX_STR = "test-matrix/"
# PCR-00078: the folders, files and file patterns whose change runs every
# test. The sample files are under tests/user_tests.
FULL_SUITE_FOLDER_TUPLE = ("src/", "tests/", "bin/", ".github/workflows/")
FULL_SUITE_FILE_TUPLE = ("build_executable.py", "rebuild_and_launch.py",
                         "package_release.py",
                         HIGH_LEVEL_PATH_STR, LOW_LEVEL_PATH_STR)
FULL_SUITE_PATTERN_TUPLE = ("requirements*.txt",)
# PCR-00140: the folders whose change alone, besides src/version_counter,
# skips the requirement and PEP 8 checks.
TUTORIAL_FOLDER_TUPLE = ("tutorials/", ".claude/skills/tutorial-videos/")


def path_needs_full_suite(path_str: str) -> bool:
    """Tell whether a change to one file runs every test (PCR-00078).

    Inputs:
        path_str: the path of the file, relative to the repository root,
            with "/" between folders, as git prints it.
    Outputs: True when the file is in the list of PCR-00078, which
        leaves out src/version_counter.
    """
    # PCR-00078, PCR-00137: every pull request into develop raises the
    # version (PCR-00135), so the version file isn't code.
    if path_str == VERSION_PATH_STR:
        return False
    return (path_str.startswith(FULL_SUITE_FOLDER_TUPLE)
            or path_str in FULL_SUITE_FILE_TUPLE
            or any(fnmatch.fnmatchcase(path_str, pattern_str)
                   for pattern_str in FULL_SUITE_PATTERN_TUPLE))


def is_test_matrix_branch(branch_str: str) -> bool:
    """Tell whether a branch is a test matrix branch (PCR-00002).

    Inputs:
        branch_str: the name of the head branch of a pull request.
    Outputs: True when its name starts with `test-matrix/`.
    """
    return branch_str.startswith(TEST_MATRIX_BRANCH_PREFIX_STR)


def is_version_only(changed_path_list: list, base_str: str) -> bool:
    """Tell whether a pull request runs only the version file test.

    Inputs:
        changed_path_list: the files that the branch changes.
        base_str: the branch the pull request goes into.
    Outputs: True for a pull request into a branch other than main whose
        branch changes only src/version_counter (PCR-00131). A release
        pull request into main runs every test (PCR-00058).
    """
    return (base_str != MAIN_BRANCH_STR and bool(changed_path_list)
            and all(path_str == VERSION_PATH_STR
                    for path_str in changed_path_list))


def is_tutorial_only(changed_path_list: list, base_str: str) -> bool:
    """Tell whether a pull request skips the checks of PCR-00140.

    Inputs:
        changed_path_list: the files that the branch changes.
        base_str: the branch the pull request goes into.
    Outputs: True for a pull request into a branch other than main whose
        branch changes only files under tutorials/ or
        .claude/skills/tutorial-videos/, besides src/version_counter, and
        at least one of them (PCR-00140). A release pull request into
        main runs every check (PCR-00058, PCR-00080).
    """
    tutorial_path_list = [path_str for path_str in changed_path_list
                          if path_str.startswith(TUTORIAL_FOLDER_TUPLE)]
    return (base_str != MAIN_BRANCH_STR and bool(tutorial_path_list)
            and all(path_str == VERSION_PATH_STR
                    or path_str.startswith(TUTORIAL_FOLDER_TUPLE)
                    for path_str in changed_path_list))


def needs_version_test(changed_path_list: list, base_str: str,
                       head_branch_str: str = "") -> bool:
    """Tell whether a pull request runs the version file test alone.

    Inputs:
        changed_path_list: the files that the branch changes.
        base_str: the branch the pull request goes into.
        head_branch_str: the name of the branch of the pull request.
    Outputs: True when the branch changes src/version_counter and the
        pull request skips the tests (PCR-00131, PCR-00137).
    """
    return (VERSION_PATH_STR in changed_path_list
            and not needs_full_suite(changed_path_list, base_str,
                                     head_branch_str))


def needs_full_suite(changed_path_list: list, base_str: str,
                     head_branch_str: str = "") -> bool:
    """Tell whether a pull request runs every test.

    Inputs:
        changed_path_list: the files that the branch changes, added and
            deleted files included.
        base_str: the branch the pull request goes into.
        head_branch_str: the name of the branch of the pull request, if
            known.
    Outputs: True when no file changed. Into main, False only for a test
        matrix branch that changes only tests/test_matrix.md (PCR-00083),
        and True otherwise (PCR-00058). Into any other branch, False when
        only tests/test_matrix.md changed (PCR-00083) or when every file
        is outside the list of PCR-00078 (PCR-00079) or when only
        src/version_counter changed (PCR-00131), and True otherwise.
    """
    if not changed_path_list:
        return True
    matrix_only_b = all(path_str == MATRIX_PATH_STR
                        for path_str in changed_path_list)
    if base_str == MAIN_BRANCH_STR:
        return not (matrix_only_b and is_test_matrix_branch(head_branch_str))
    if matrix_only_b or is_version_only(changed_path_list, base_str):
        return False
    return any(path_needs_full_suite(path_str)
               for path_str in changed_path_list)


def changed_paths(base_str: str, head_str: str, folder_str: str) -> list:
    """List the files that a branch changes since it left its base.

    Inputs:
        base_str: the branch the pull request goes into; its copy
            origin/<base_str> is compared.
        head_str: the branch or commit of the pull request.
        folder_str: a folder of the git checkout.
    Outputs: the paths of the changed files, in git's order. A renamed
        file gives both its old and its new path. Raises OSError or
        subprocess.CalledProcessError when git fails.
    """
    diff_str = run_git(folder_str, "diff", "--name-only", "--no-renames",
                       f"origin/{base_str}...{head_str}")
    return [line_str for line_str in diff_str.splitlines() if line_str]


def branch_needs_full_suite(base_str: str, head_str: str, folder_str: str,
                            head_branch_str: str = "") -> bool:
    """Tell whether the pull request of a branch runs every test.

    Inputs:
        base_str: the branch the pull request goes into.
        head_str: the branch or commit of the pull request.
        folder_str: a folder of the git checkout.
        head_branch_str: the name of the branch of the pull request, if
            known.
    Outputs: the decision of needs_full_suite, or True when git can't
        list the changed files.
    """
    try:
        changed_path_list = changed_paths(base_str, head_str, folder_str)
    except (OSError, subprocess.CalledProcessError):
        return True
    return needs_full_suite(changed_path_list, base_str, head_branch_str)


def main() -> int:
    """Print the decision for a pull request, and write it for CI.

    Inputs: command-line arguments (see module docstring).
    Outputs: the process exit code, always 0.
    """
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--head-branch", default="")
    parser.add_argument("--github-output", default="")
    argument_namespace = parser.parse_args()
    base_str = argument_namespace.base
    try:
        changed_path_list = changed_paths(base_str, argument_namespace.head,
                                          REPOSITORY_ROOT_STR)
    except (OSError, subprocess.CalledProcessError) as error:
        print(f"git can't list the changed files: {error}")
        changed_path_list = []
    full_suite_b = needs_full_suite(changed_path_list, base_str,
                                    argument_namespace.head_branch)
    version_only_b = is_version_only(changed_path_list, base_str)
    version_test_b = needs_version_test(changed_path_list, base_str,
                                        argument_namespace.head_branch)
    tutorial_only_b = is_tutorial_only(changed_path_list, base_str)
    for path_str in changed_path_list:
        mark_str = "runs tests" if path_needs_full_suite(path_str) else "-"
        print(f"{mark_str:>10}  {path_str}")
    if full_suite_b:
        print("Result: every test runs (PCR-00057, PCR-00058, PCR-00078).")
    elif version_only_b:
        print("Result: only src/version_counter changed, so only the version "
              "file test runs (PCR-00131, PCR-00132), and the requirement "
              "and PEP 8 checks are skipped (PCR-00134).")
    elif tutorial_only_b:
        print("Result: only the tutorial files changed, besides "
              "src/version_counter, so the tests are skipped (PCR-00079), "
              "the version file test runs if src/version_counter changed "
              "(PCR-00137), and the requirement and PEP 8 checks are "
              "skipped (PCR-00140).")
    elif version_test_b:
        print("Result: the tests are skipped (PCR-00079), and the version "
              "file test runs because src/version_counter changed "
              "(PCR-00137). The requirement checks still run (PCR-00080).")
    else:
        print("Result: the tests are skipped, because every changed file is "
              "outside the list of PCR-00078 (PCR-00079) or only the test "
              "matrix changed (PCR-00083). The requirement checks still run "
              "(PCR-00080).")
    if argument_namespace.github_output:
        with open(argument_namespace.github_output, "a",
                  encoding="utf-8") as output_file:
            output_file.write(
                f"full_suite={'true' if full_suite_b else 'false'}\n"
                f"version_only={'true' if version_only_b else 'false'}\n"
                f"version_test={'true' if version_test_b else 'false'}\n"
                f"tutorial_only={'true' if tutorial_only_b else 'false'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
