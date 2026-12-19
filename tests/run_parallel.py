"""Run the whole test suite locally in parallel shards (PCR-00052).

Usage:

    python tests/run_parallel.py [--jobs N] [--timeout SECONDS]
                                 [--skip MODULE ...] [--log-folder FOLDER]

The suite is split with the same balanced assignment as the CI shards
(tests/ci_shards.py, PCR-00044), and each shard runs in a process of its
own, at the same time. Each process writes one line per finished test,
so the results of a shard that crashes or stops are kept. A watchdog
stops a process when one test runs longer than the timeout and prints
where it was stuck. The modules of a shard that did not finish run
again, one module per process, so that one crash doesn't hide the rest
of its shard.

At the end the script prints the failed tests, apart from the known
macOS failures (tests/known_macos_failures.txt), and the tests that
stopped a process. It exits with 1 when a test failed that is not a
known macOS failure, or when a process stopped, and with 0 otherwise.

The script is a local tool: CI runs the shards as jobs of its own
(tests/build_test_matrix.py --shard K/N). Only the standard library is
used (COR-00012).
"""

import argparse
import faulthandler
import os
import subprocess
import sys
import tempfile
import time
import unittest

TESTS_FOLDER_STR = os.path.dirname(os.path.abspath(__file__))
ROOT_FOLDER_STR = os.path.dirname(TESTS_FOLDER_STR)
SOURCE_FOLDER_STR = os.path.join(ROOT_FOLDER_STR, "src")
KNOWN_FAILURES_PATH_STR = os.path.join(TESTS_FOLDER_STR,
                                       "known_macos_failures.txt")
# A test that runs longer than this stops its process (seconds). The
# slowest test takes about 150 s on a busy machine.
DEFAULT_TIMEOUT_S = 300.0
# The statuses written in the results files, one "status<TAB>id" line
# per finished test.
PASSED_STR = "passed"
FAILED_STR = "failed"
ERROR_STR = "error"
SKIPPED_STR = "skipped"
RESULTS_SUFFIX_STR = ".results"
LOG_SUFFIX_STR = ".log"
POLL_INTERVAL_S = 0.5

if ROOT_FOLDER_STR not in sys.path:
    sys.path.insert(0, ROOT_FOLDER_STR)
if SOURCE_FOLDER_STR not in sys.path:
    sys.path.insert(0, SOURCE_FOLDER_STR)

from tests import ci_shards  # noqa: E402


def default_job_count() -> int:
    """Return the number of shards to run at the same time.

    Inputs: none.
    Outputs: the number of processors minus 2, at least 1.
    """
    return max(1, (os.cpu_count() or 2) - 2)


def discovered_tests() -> list:
    """Discover every test of the suite.

    Inputs: none.
    Outputs: the test cases, in discovery order.
    """
    loader = unittest.TestLoader()
    return ci_shards.iterate_tests(loader.discover(
        TESTS_FOLDER_STR, top_level_dir=ROOT_FOLDER_STR))


def read_known_failures() -> set:
    """Read the tests known to fail on macOS (PCR-00055).

    Inputs: none.
    Outputs: the set of test IDs; empty on other systems.
    """
    if sys.platform != "darwin" or not os.path.exists(
            KNOWN_FAILURES_PATH_STR):
        return set()
    with open(KNOWN_FAILURES_PATH_STR, encoding="utf-8") as known_file:
        return {line_str.strip() for line_str in known_file
                if line_str.strip() and not line_str.startswith("#")}


class RecordingResult(unittest.TextTestResult):
    """A test result that writes each outcome to a file at once.

    The watchdog is set again before each test, so that only one test
    longer than the timeout stops the process.

    Attributes:
        results_file: the open results file.
        timeout_s: the watchdog time of one test.
    """

    results_file = None
    timeout_s = DEFAULT_TIMEOUT_S

    def record(self, status_str: str, test) -> None:
        """Write one outcome and flush it.

        Inputs:
            status_str: PASSED_STR, FAILED_STR, ERROR_STR or SKIPPED_STR.
            test: the test case.
        Outputs: none.
        """
        self.results_file.write(f"{status_str}\t{test.id()}\n")
        self.results_file.flush()

    def startTest(self, test) -> None:
        """Set the watchdog, then start the test.

        Inputs:
            test: the test case.
        Outputs: none.
        """
        faulthandler.cancel_dump_traceback_later()
        faulthandler.dump_traceback_later(self.timeout_s, exit=True)
        super().startTest(test)

    def addSuccess(self, test) -> None:
        """Record a passed test.

        Inputs:
            test: the test case.
        Outputs: none.
        """
        super().addSuccess(test)
        self.record(PASSED_STR, test)

    def addFailure(self, test, error_tuple) -> None:
        """Record a failed test.

        Inputs:
            test: the test case.
            error_tuple: the exception information.
        Outputs: none.
        """
        super().addFailure(test, error_tuple)
        self.record(FAILED_STR, test)

    def addError(self, test, error_tuple) -> None:
        """Record a test that raised an error.

        Inputs:
            test: the test case.
            error_tuple: the exception information.
        Outputs: none.
        """
        super().addError(test, error_tuple)
        self.record(ERROR_STR, test)

    def addSkip(self, test, reason_str) -> None:
        """Record a skipped test.

        Inputs:
            test: the test case.
            reason_str: why it was skipped.
        Outputs: none.
        """
        super().addSkip(test, reason_str)
        self.record(SKIPPED_STR, test)

    def addSubTest(self, test, subtest, error_tuple) -> None:
        """Record a failed or broken subtest under its test.

        Inputs:
            test: the test case.
            subtest: the subtest.
            error_tuple: None when it passed, else the exception
                information.
        Outputs: none.
        """
        super().addSubTest(test, subtest, error_tuple)
        if error_tuple is not None:
            failure_b = issubclass(error_tuple[0], test.failureException)
            self.record(FAILED_STR if failure_b else ERROR_STR, test)


def run_worker(module_list: list, results_path_str: str,
               timeout_s: float) -> int:
    """Run the tests of some modules in this process.

    Inputs:
        module_list: the dotted names of the test modules.
        results_path_str: the file of the outcomes.
        timeout_s: the watchdog time of one test.
    Outputs: 0 when every test passed, 1 otherwise.
    """
    # A crash of the process (a fault in Qt, for example) prints the
    # Python traceback of every thread in the shard's log.
    faulthandler.enable()
    module_set = set(module_list)
    suite = unittest.TestSuite(
        test for test in discovered_tests()
        if ci_shards.module_of(test) in module_set)
    with open(results_path_str, "w", encoding="utf-8") as results_file:
        RecordingResult.results_file = results_file
        RecordingResult.timeout_s = timeout_s
        runner = unittest.TextTestRunner(
            stream=sys.stdout, verbosity=2, resultclass=RecordingResult)
        result = runner.run(suite)
    faulthandler.cancel_dump_traceback_later()
    return 0 if result.wasSuccessful() else 1


def start_worker(name_str: str, module_list: list, log_folder_str: str,
                 timeout_s: float) -> tuple:
    """Start one process that runs some modules.

    Inputs:
        name_str: the name of its files, for example "shard3".
        module_list: the modules it runs.
        log_folder_str: the folder of its log and results files.
        timeout_s: the watchdog time of one test.
    Outputs: the tuple (process, results path, log path, module list).
    """
    results_path_str = os.path.join(log_folder_str,
                                    name_str + RESULTS_SUFFIX_STR)
    log_path_str = os.path.join(log_folder_str, name_str + LOG_SUFFIX_STR)
    environment_dict = dict(os.environ)
    environment_dict.setdefault("QT_QPA_PLATFORM", "offscreen")
    log_file = open(log_path_str, "w", encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "--worker",
         "--timeout", str(timeout_s), "--results", results_path_str,
         *module_list],
        cwd=ROOT_FOLDER_STR, env=environment_dict, stdout=log_file,
        stderr=subprocess.STDOUT)
    log_file.close()
    return (process, results_path_str, log_path_str, list(module_list))


def run_workers(worker_list: list, job_count_i: int) -> list:
    """Run worker specifications, at most job_count_i at the same time.

    Inputs:
        worker_list: (name, module list) tuples.
        job_count_i: the most processes at the same time.
    Outputs: one (return code, results path, log path, module list)
        tuple per worker, in the order of worker_list.
    """
    pending_list = list(enumerate(worker_list))
    running_list = []
    finished_dict = {}
    while pending_list or running_list:
        while pending_list and len(running_list) < job_count_i:
            index_i, (name_str, module_list) = pending_list.pop(0)
            running_list.append((index_i, start_worker(
                name_str, module_list, run_workers.log_folder_str,
                run_workers.timeout_s)))
        still_list = []
        for index_i, worker_tuple in running_list:
            return_code_value = worker_tuple[0].poll()
            if return_code_value is None:
                still_list.append((index_i, worker_tuple))
            else:
                finished_dict[index_i] = (return_code_value,
                                          *worker_tuple[1:])
        running_list = still_list
        if running_list:
            time.sleep(POLL_INTERVAL_S)
    return [finished_dict[index_i] for index_i in range(len(worker_list))]


def read_results(results_path_str: str) -> dict:
    """Read the outcomes written by a worker.

    Inputs:
        results_path_str: its results file.
    Outputs: test ID -> status; a failure of a subtest wins over the
        later outcome of its test. Empty when the file is missing.
    """
    status_dict = {}
    if not os.path.exists(results_path_str):
        return status_dict
    with open(results_path_str, encoding="utf-8") as results_file:
        for line_str in results_file:
            status_str, _, test_id_str = line_str.rstrip("\n").partition(
                "\t")
            if status_dict.get(test_id_str) in (FAILED_STR, ERROR_STR):
                continue
            status_dict[test_id_str] = status_str
    return status_dict


def stopped_test_str(log_path_str: str, status_dict: dict) -> str:
    """Return the test that was running when a worker stopped.

    Inputs:
        log_path_str: the log of the worker.
        status_dict: the outcomes it wrote.
    Outputs: the ID of the last started test without an outcome, or "".
    """
    started_str = ""
    with open(log_path_str, encoding="utf-8", errors="replace") as log_file:
        for line_str in log_file:
            # The verbose runner starts each test with "name (id) ...".
            if " (tests." in line_str and line_str.startswith("test"):
                name_str = line_str.split(" ", 1)[0]
                class_str = line_str.split("(", 1)[1].split(")", 1)[0]
                started_str = f"{class_str}.{name_str}"
    if started_str and started_str not in status_dict:
        return started_str
    return ""


def unfinished_modules(module_list: list, status_dict: dict,
                       count_dict: dict) -> list:
    """Return the modules of a stopped worker that did not finish.

    Inputs:
        module_list: the modules of the worker.
        status_dict: the outcomes it wrote.
        count_dict: module -> number of discovered tests.
    Outputs: the modules with fewer outcomes than tests.
    """
    done_dict = {}
    for test_id_str in status_dict:
        module_str = test_id_str.rsplit(".", 2)[0]
        done_dict[module_str] = done_dict.get(module_str, 0) + 1
    return [module_str for module_str in module_list
            if done_dict.get(module_str, 0) < count_dict.get(module_str, 0)]


def main(argument_list: list) -> int:
    """Run the suite in parallel shards and print the summary.

    Inputs:
        argument_list: the command-line arguments, without the script.
    Outputs: the exit code.
    """
    parser = argparse.ArgumentParser(
        description="Run the test suite in parallel shards.")
    parser.add_argument("--jobs", type=int, default=default_job_count(),
                        help="shards run at the same time")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_S,
                        help="seconds one test may run")
    parser.add_argument("--skip", nargs="*", default=[],
                        help="test modules to leave out")
    parser.add_argument("--log-folder", default="",
                        help="folder of the logs (a new one by default)")
    parser.add_argument("--worker", action="store_true",
                        help=argparse.SUPPRESS)
    parser.add_argument("--results", default="", help=argparse.SUPPRESS)
    parser.add_argument("modules", nargs="*", help=argparse.SUPPRESS)
    argument_space = parser.parse_args(argument_list)
    if argument_space.worker:
        return run_worker(argument_space.modules, argument_space.results,
                          argument_space.timeout)
    job_count_i = max(1, argument_space.jobs)
    log_folder_str = argument_space.log_folder or tempfile.mkdtemp(
        prefix="plot_tool_tests_")
    os.makedirs(log_folder_str, exist_ok=True)
    run_workers.log_folder_str = log_folder_str
    run_workers.timeout_s = argument_space.timeout
    start_s = time.perf_counter()
    skip_set = set(argument_space.skip)
    test_list = [test for test in discovered_tests()
                 if ci_shards.module_of(test) not in skip_set]
    count_dict = ci_shards.module_test_counts(test_list)
    seconds_dict = ci_shards.expected_seconds(count_dict,
                                              ci_shards.read_durations())
    shard_list = [module_list for module_list in ci_shards.assign_shards(
        seconds_dict, job_count_i) if module_list]
    print(f"{len(test_list)} tests in {len(shard_list)} shards; logs in "
          f"{log_folder_str}", flush=True)
    finished_list = run_workers(
        [(f"shard{index_i + 1}", module_list)
         for index_i, module_list in enumerate(shard_list)], job_count_i)
    status_dict = {}
    stopped_list = []
    rerun_list = []
    for return_code_i, results_path_str, log_path_str, module_list in (
            finished_list):
        worker_status_dict = read_results(results_path_str)
        status_dict.update(worker_status_dict)
        left_list = unfinished_modules(module_list, worker_status_dict,
                                       count_dict)
        if left_list:
            stopped_str = stopped_test_str(log_path_str, worker_status_dict)
            stopped_list.append((stopped_str or "(unknown test)",
                                 log_path_str))
            rerun_list.extend(left_list)
    # The modules of a stopped shard run again, one per process.
    if rerun_list:
        print(f"{len(rerun_list)} modules of stopped shards run again, one "
              "per process.", flush=True)
        for return_code_i, results_path_str, log_path_str, module_list in (
                run_workers([(f"module_{module_str}", [module_str])
                             for module_str in rerun_list], job_count_i)):
            worker_status_dict = read_results(results_path_str)
            for test_id_str, test_status_str in worker_status_dict.items():
                if status_dict.get(test_id_str) not in (FAILED_STR,
                                                        ERROR_STR):
                    status_dict[test_id_str] = test_status_str
            if unfinished_modules(module_list, worker_status_dict,
                                  count_dict):
                stopped_str = stopped_test_str(log_path_str,
                                               worker_status_dict)
                stopped_list.append((stopped_str or "(unknown test)",
                                     log_path_str))
    known_set = read_known_failures()
    failed_list = sorted(test_id_str for test_id_str, test_status_str
                         in status_dict.items()
                         if test_status_str in (FAILED_STR, ERROR_STR))
    new_list = [test_id_str for test_id_str in failed_list
                if test_id_str not in known_set]
    known_list = [test_id_str for test_id_str in failed_list
                  if test_id_str in known_set]
    missing_count_i = len(test_list) - len(status_dict)
    print()
    print(f"Ran {len(status_dict)} of {len(test_list)} tests in "
          f"{time.perf_counter() - start_s:.0f} s; {len(failed_list)} "
          f"failed, {len(known_list)} of them known macOS failures.")
    for test_id_str in new_list:
        print(f"FAILED {test_id_str}")
    for stopped_str, log_path_str in stopped_list:
        print(f"STOPPED {stopped_str} (log: {log_path_str})")
    if missing_count_i > 0:
        print(f"{missing_count_i} tests have no outcome.")
    return 1 if new_list or stopped_list or missing_count_i > 0 else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
