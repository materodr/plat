"""Static checks of .github/workflows/tests.yml: when the tests run, the
cancel of an earlier run, the end check of the "tests" job and the
requirement checks (LLPR-00031, LLPR-00045, LLPR-00051, COR-00002)."""

import importlib.util
import json
import os
import shutil
import subprocess
import unittest

from tests.build_test_matrix import REPOSITORY_ROOT_STR
from tests.support import covers

WORKFLOW_FOLDER_STR = os.path.join(REPOSITORY_ROOT_STR, ".github",
                                   "workflows")
YAML_AVAILABLE_B = importlib.util.find_spec("yaml") is not None
BASH_AVAILABLE_B = shutil.which("bash") is not None
CHANGES_CHECK_NAME_STR = "Check that the changes job succeeded"
RUN_STEP_NAME_STR = "Run every test and build the test matrix"


def read_workflow(file_name_str: str) -> dict:
    """Read one workflow of .github/workflows.

    Inputs:
        file_name_str: the file name, for example "tests.yml".
    Outputs: the workflow as a dict.
    """
    import yaml
    with open(os.path.join(WORKFLOW_FOLDER_STR, file_name_str),
              encoding="utf-8") as workflow_file:
        return yaml.safe_load(workflow_file)


def find_step(step_list: list, name_str: str) -> dict:
    """Find a step by its name.

    Inputs:
        step_list: the steps of a job.
        name_str: the step name.
    Outputs: the step dict, or an empty dict when there is none.
    """
    for step_dict in step_list:
        if step_dict.get("name") == name_str:
            return step_dict
    return {}


@unittest.skipUnless(YAML_AVAILABLE_B, "PyYAML is not installed")
class TestsJobTest(unittest.TestCase):
    """Check the jobs of the Tests workflow."""

    def setUp(self) -> None:
        """Read the workflow.

        Inputs: none.
        Outputs: none.
        """
        self.workflow_dict = read_workflow("tests.yml")
        self.job_dict = self.workflow_dict["jobs"]

    @covers("LLPR-00031")
    def test_runs_only_on_pull_requests(self) -> None:
        """The workflow runs only on pull requests, so a merge starts no
        run, and it makes no screenshots (#14).

        Inputs: none.
        Outputs: none.
        """
        # PyYAML reads the key "on" as True.
        trigger_dict = self.workflow_dict.get(
            "on", self.workflow_dict.get(True))
        self.assertEqual(list(trigger_dict), ["pull_request"])
        self.assertNotIn("screenshot", json.dumps(self.workflow_dict))

    @covers("LLPR-00031")
    def test_tests_run_unless_the_decision_is_false(self) -> None:
        """The "tests" job runs after the decision, also when it failed,
        and runs every test unless the decision is exactly "false".

        Inputs: none.
        Outputs: none.
        """
        tests_dict = self.job_dict["tests"]
        self.assertEqual(tests_dict["needs"], "changes")
        self.assertEqual(
            tests_dict["if"],
            "${{ !cancelled() && github.event_name == 'pull_request' }}")
        self.assertEqual(tests_dict["env"]["FULL_SUITE"],
                         "${{ needs.changes.outputs.full_suite }}")
        run_dict = find_step(tests_dict["steps"], RUN_STEP_NAME_STR)
        self.assertEqual(run_dict["if"], "env.FULL_SUITE != 'false'")
        self.assertIn("tests/build_test_matrix.py --require-qt",
                      run_dict["run"])
        self.assertIn("--base", run_dict["run"])

    @covers("LLPR-00040")
    def test_environment_limit_only_from_a_failed_install(self) -> None:
        """--environment-limit is passed only when the install step set
        PLAT_ENVIRONMENT_LIMIT, and only into develop.

        Inputs: none.
        Outputs: none.
        """
        step_list = self.job_dict["tests"]["steps"]
        install_str = find_step(step_list, "Install Python packages")["run"]
        self.assertIn('[ "$BASE_BRANCH" != "develop" ]', install_str)
        self.assertIn("PLAT_ENVIRONMENT_LIMIT=", install_str)
        run_str = find_step(step_list, RUN_STEP_NAME_STR)["run"]
        self.assertIn('if [ -n "$PLAT_ENVIRONMENT_LIMIT" ]', run_str)

    @covers("LLPR-00051")
    def test_one_concurrency_group_for_every_job(self) -> None:
        """The cancel is set for the whole workflow, not per job.

        Inputs: none.
        Outputs: none.
        """
        self.assertTrue(
            self.workflow_dict["concurrency"]["cancel-in-progress"])
        for job_str, job_dict in self.job_dict.items():
            with self.subTest(job_str=job_str):
                self.assertNotIn("concurrency", job_dict)

    @covers("LLPR-00031")
    def test_no_push(self) -> None:
        """No job of the Tests workflow pushes.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual([job_str for job_str, job_dict
                          in self.job_dict.items()
                          if "git push" in json.dumps(job_dict)], [])


@unittest.skipUnless(YAML_AVAILABLE_B and BASH_AVAILABLE_B,
                     "PyYAML or bash is not installed")
class ChangesCheckStepTest(unittest.TestCase):
    """Run the last step of the "tests" job with the decision's result."""

    @covers("LLPR-00031")
    def test_outcomes(self) -> None:
        """Only a succeeded decision passes; a failed one ran every test
        and then fails the check.

        Inputs: none.
        Outputs: none.
        """
        step_dict = find_step(read_workflow("tests.yml")["jobs"]["tests"]
                              ["steps"], CHANGES_CHECK_NAME_STR)
        self.assertEqual(step_dict["if"], "always()")
        for changes_str, exit_i in (("success", 0), ("failure", 1),
                                    ("cancelled", 1)):
            with self.subTest(changes=changes_str):
                environment_dict = dict(os.environ,
                                        CHANGES_RESULT=changes_str,
                                        FULL_SUITE="")
                self.assertEqual(subprocess.run(
                    ["bash", "-e", "-c", step_dict["run"]],
                    env=environment_dict, capture_output=True,
                    check=False).returncode, exit_i)


@unittest.skipUnless(YAML_AVAILABLE_B, "PyYAML is not installed")
class RequirementChecksTest(unittest.TestCase):
    """The review section, Fail* section and PEP 8 checks run on every
    pull request; the requirements quality test runs only on a pull
    request into develop that changes the requirements (LLPR-00045,
    LLPR-00044, COR-00002)."""

    CHECK_LIST = [
        ("requirement_review.yml", "requirement-validation-section",
         "Check the requirements review section"),
        ("requirement_review.yml", "fail-star-section",
         "Check the Fail* section"),
        ("tests.yml", "tests", "Check PEP 8")]

    @covers("LLPR-00045")
    def test_checks_have_no_skip_condition(self) -> None:
        """Each check step has no condition.

        Inputs: none.
        Outputs: none.
        """
        for file_name_str, job_str, check_name_str in self.CHECK_LIST:
            with self.subTest(job_str=job_str, check=check_name_str):
                check_dict = find_step(read_workflow(file_name_str)["jobs"]
                                       [job_str]["steps"], check_name_str)
                self.assertTrue(check_dict)
                self.assertNotIn("if", check_dict)

    @covers("LLPR-00045")
    def test_quality_test_runs_only_into_develop_on_a_change(self) -> None:
        """The requirements quality job always runs, so the required check
        reports, and its test step runs only on a pull request into
        develop that changes the requirement files or
        tests/check_requirements.py.

        Inputs: none.
        Outputs: none.
        """
        job_dict = read_workflow("tests.yml")["jobs"]["requirements-quality"]
        self.assertNotIn("if", job_dict)
        scope_str = find_step(
            job_dict["steps"],
            "Find whether the branch changes the requirements")["run"]
        self.assertIn('[ "$BASE_BRANCH" != "develop" ]', scope_str)
        self.assertIn("docs/requirements", scope_str)
        self.assertIn("tests/check_requirements.py", scope_str)
        self.assertEqual(find_step(job_dict["steps"],
                                   "Test the quality of the requirements")
                         ["if"], "steps.scope.outputs.run == 'true'")


if __name__ == "__main__":
    unittest.main()
