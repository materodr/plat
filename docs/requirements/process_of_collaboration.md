# Process of Collaboration Requirements

Prefix: `PCR`. Format rules: see [README.md](README.md).
These requirements were copied from `materodr/pitangas_plot` on 2026-12-19; the dates and issue numbers in their notes are those of that repository.
The steps from a feature or fix issue to its merge into `develop`, and the release steps, are drawn in [feature_fix_flow.md](../process/feature_fix_flow.md), with the PCRs that state each step.

### PCR-00001 Repository host
The project must be kept in a GitHub repository.

### PCR-00002 Branch types
The repository must use the following branch types:
1. a permanent `main` branch;
2. a permanent `develop` branch;
3. feature branches, created as needed;
4. fix branches, created as needed;
5. test matrix branches, which an agent creates after each release (PCR-00061, PCR-00085).

Note: A test matrix branch is named `test-matrix/<release pull request number>-main` or `test-matrix/<release pull request number>-develop`. It isn't a feature or a fix, so it has no issue (PCR-00004, PCR-00005, PCR-00014).

### PCR-00138 DELETED
DELETED

### PCR-00003 Branch names
The name of each branch must clearly refer to one of the allowed branch types.

### PCR-00004 Issue for every change
A GitHub issue must be created to track the development of every fix and new feature.

### PCR-00046 Issue templates
Every issue must be created from one of the two templates: [Fix](../../.github/ISSUE_TEMPLATE/fix.yml) or [Feature](../../.github/ISSUE_TEMPLATE/feature.yml).

### PCR-00005 Branch linked to an issue
Feature and fix branches must always be created pointing to an issue.

### PCR-00039 Issue in the branch name
The issue that a feature or fix branch points to (PCR-00005) must be explicit in the branch name.

### PCR-00113 Branch from develop
Each feature or fix branch must be created from the latest commit of `develop`.

### PCR-00006 Fix issue contents
A fix issue must contain:
1. a description of the bug;
2. the severity of the bug;
3. a step-by-step description of how to reproduce the bug;
4. the solution;
5. how the solution was tested;
6. the evidence that the solution actually solves the bug.

### PCR-00007 Bug severity levels
The severity of a bug must be classified as low, medium or high.

### PCR-00008 Feature issue contents
A feature issue must contain:
1. a description of the feature;
2. why the app needs it;
3. the urgency of the implementation;
4. how the implementation was done;
5. which tests were used to check that the implementation fulfils the feature;
6. the evidence that it does.

### PCR-00009 Feature urgency levels
The urgency of a feature must be classified as low, medium or high.

### PCR-00010 Work priority of features
Priority of work must be given to feature issues with higher urgency.

### PCR-00040 Work priority of fixes
Priority of work must be given to fix issues with higher severity.

### PCR-00011 Fixes before features
Between a feature of high urgency and a fix of high severity, the fix of high severity must have priority.

### PCR-00012 Issue before work
A feature or fix must only start to be tackled when the issue that tracks it has already been created.

### PCR-00013 Correlated bugs found during work
If a new bug is found while creating a feature or fixing a bug, and the bug is correlated with the ongoing work, it must be fixed under the same issue.

### PCR-00041 Uncorrelated bugs found during work
If a new bug is found while creating a feature or fixing a bug, and the bug is not correlated with the ongoing work, a new issue must be opened.

### PCR-00074 Edge cases in owner questions
When an agent asks the owner to decide a rule, it must list, in the same question, the neighbouring cases that the decision also settles.

Note: For example, a question about what a click over one kind of object does also names clicks over name labels and double-clicks on that object.

### PCR-00075 Questions before the handover
An implementer agent must send its open questions about the app's behaviour to the owner before it hands its branch over to the reviewer (PCR-00102).

Note: Every push to a pull request that changes a file of PCR-00078 runs the whole test suite again, so an answer given after the PR is open costs one more full CI run.

### PCR-00076 Questions gathered for one push
When questions about the app's behaviour come up while a pull request is open, the agent must send them to the owner together, so that his answers go into one push.

### PCR-00077 Direct link for the owner
When the owner needs to approve or act on something, the agent must give him its direct link.

### PCR-00014 Pull request preconditions
A pull request must only be merged if its issue has all the information required by PCR-00006 (fixes) or PCR-00008 (features), except as in PCR-00084 and PCR-00087.

### PCR-00015 Human approval for main
Pull requests into `main` must be approved by humans.

### PCR-00016 Agent merges
An AI agent must only merge a pull request into a branch other than `main` after an agent different from the one that did the implementation has reviewed and tested it independently, except as in PCR-00087.

Note: The review happens before the pull request is opened and before CI runs (PCR-00088 to PCR-00112).

### PCR-00017 Issue list for develop to main
A pull request from `develop` to `main` must list all the issues that track the code changes since the last merge into `main`.

Note: "The last merge into `main`" means the merge of the last release pull request, not the merge of a matrix pull request (PCR-00061).

### PCR-00018 Evidence for develop to main
A pull request from `develop` to `main` must show evidence that the code fulfils all the functional requirements.

Note: The evidence is the test matrix that CI builds on the release pull request, which is complete in the `test-matrix` artifact of its last `tests` run (the comment that CI posts on the pull request may be cut), with no `Fail*` (PCR-00058, PCR-00061, PCR-00069).

### PCR-00050 Requirements review before develop to main
Before a pull request from `develop` to `main` is opened, the requirements review of the `requirement-validation` skill must be run on every requirement created or changed since the last merge into `main`.

Note: "The last merge into `main`" means the merge of the last release pull request, not the merge of a matrix pull request (PCR-00061). A release keeps this review and its independent check before the release pull request is opened, and the owner merges it (PCR-00015).

### PCR-00051 Requirements review result for develop to main
A pull request from `develop` to `main` must show the result of the requirements review of PCR-00050.

### PCR-00130 DELETED
DELETED

### PCR-00133 Version raised before a release
A pull request from `develop` to `main` must be merged only when the number in `src/version_counter` of its head is greater than the number in `src/version_counter` of `main`.

Note: The numbers are compared as decimal numbers, so `1.10` is greater than `1.09` and equal to `1.1`. A number that is equal or lower, or a file that can't be read or fails the rule of PCR-00132, on either side, fails the `tests` check of the release pull request, which `tests/check_pr_ready.py` makes. The matrix pull request of PCR-00061 doesn't come from `develop`, so this rule doesn't apply to it. The owner decided this on 2026-11-07 in #289.

### PCR-00135 Version raised by each merge into develop
The branch of each pull request into `develop` must hold in `src/version_counter` the number of the latest commit of `develop` plus 0.001, except as in PCR-00136.

Note: The numbers are compared as decimal numbers, as in PCR-00133. The implementer sets the number right before the handover to the reviewer (PCR-00102), and again after each merge of `develop` into the branch, because the merge then conflicts on the file. A release carries the number that `develop` holds. `tests/check_pr_ready.py` checks it against the commit of `develop` that the pull request was opened against. The owner decided this on 2026-11-08 in #301; it replaces the question of PCR-00130.

### PCR-00136 Matrix pull requests keep the version
The pull requests of PCR-00061 and PCR-00085 must leave `src/version_counter` unchanged.

### PCR-00137 Version test when the tests are skipped
A pull request into `develop` whose branch changes `src/version_counter` and skips the tests (PCR-00079) must run the version file test of PCR-00132.

Note: Every pull request into `develop` raises the version (PCR-00135), so `src/version_counter` doesn't count as code for PCR-00078, and a branch that changes only requirements or documents besides it still skips the suite. The requirement checks and PEP 8 still run for it (PCR-00080); only a branch that changes nothing but the version file skips them too (PCR-00131, PCR-00134). The owner decided this on 2026-11-08 in #301.

### PCR-00052 Requirements review before a pull request into develop
Before a pull request into `develop` is opened, the requirements review of the `requirement-validation` skill must be run on every requirement that its branch adds or modifies

Note: A branch that adds or changes no requirement has nothing to review, so its pull request has no result to show (PCR-00053). The owner extended this from added to changed requirements on 2026-11-05.

### PCR-00053 Requirements review result for a pull request into develop
A pull request into `develop` whose branch adds or changes a requirement must show the result of the requirements review of PCR-00052.

Note: `tests/check_requirement_review.py` and its hook check that the section is there, under the heading "Requirement validation (PCR-00052)".

### PCR-00019 Test matrix
A table named test matrix must be permanently kept in the `tests` folder.

Note: The file is `tests/test_matrix.md`. It is updated once per release, in `main` and in `develop`, by the matrix pull requests of PCR-00061 and PCR-00085. Between releases, the matrix that CI posts on each pull request is the record of that change.

### PCR-00020 Test matrix column 1
The first column of the test matrix must contain the current set of high-level functional requirements (HLFR).

### PCR-00021 Test matrix column 2
The second column must show, for each HLFR, its child low-level functional requirements (LLFR).

### PCR-00022 Test matrix column 3
The third column must contain the tests linked to each HLFR and the last run status of each test, as passed or failed, except as in PCR-00063.

### PCR-00063 Fail* for an environment limit
The third column of the test matrix must show `Fail*`, followed by a justification that names the missing capability, for each test that could not run because the environment that ran the tests lacked that capability.

Note: For example, PyQt6 or h5py can't be installed in the cloud workspace. `python tests/build_test_matrix.py --environment-limit` writes these cells. A test that runs and fails, locally or on GitHub, is a failed test, not a `Fail*`.

### PCR-00023 Test matrix column 4
The fourth column must contain "pass" if all tests of the HLFR passed, except as in PCR-00065 and PCR-00071.

Note: Besides "pass", the fourth column can show "fail" (PCR-00042), a `Fail*` (PCR-00065, PCR-00071), or "no tests" and "not run" as `tests/build_test_matrix.py` explains.

### PCR-00042 Test matrix column 4 on a failure
The fourth column of the test matrix must contain "fail" if at least one test of the HLFR failed.

### PCR-00065 Fail* for an HLFR not implemented yet
The fourth column of the test matrix must show `Fail*`, followed by the explanation that the implementation has not been done yet, for each HLFR listed in `tests/not_implemented.txt` (PCR-00066), except as in PCR-00042.

### PCR-00071 Fail* in the fourth column for an environment limit
The fourth column of the test matrix must show `Fail*`, followed by the missing capabilities, for an HLFR that has a test shown with the `Fail*` of PCR-00063, except as in PCR-00042 and PCR-00065.

### PCR-00024 Test coverage
Agents must write tests that robustly cover every aspect of the high-level functional requirements.

### PCR-00057 Tests of a pull request into develop
A pull request into `develop` must run every test, except as in PCR-00072, PCR-00079, PCR-00083 and PCR-00131.

### PCR-00058 Tests of a pull request into main
A pull request from `develop` to `main` must run every test.

Note: An environment `Fail*` counts as run only into `develop` (PCR-00072), so a release pull request whose run had one fails (PCR-00069).

### PCR-00072 Environment Fail* counts as run
For PCR-00057, a test shown with the `Fail*` of PCR-00063 must count as run, also when the run on GitHub could not run it either.

Note: Each shard job (PCR-00127) adds `--environment-limit` only when installing PyQt6 or h5py fails on its runner, with a justification that names the failed install, and the `tests` job carries it into the matrix. A test that runs and fails still fails the run. An environment `Fail*` is accepted into `develop` only: a pull request into `main` carries no `Fail*` (PCR-00069).

### PCR-00127 Parallel test shards
The Tests workflow must run the tests of a pull request in parallel shard jobs, each test in exactly one shard.

Note: The shards are balanced by the expected time of each test file, read from `tests/ci_test_durations.json`. The `tests` job collects the results of every shard and builds the one test matrix of the run. The owner decided this on 2026-11-06.

### PCR-00128 The `tests` check covers every shard
The `tests` check of a pull request must fail when a shard job fails or is cancelled, or when a test ran in no shard or in more than one.

Note: `tests` is the check that the rulesets require. GitHub names matrix jobs `<name> (<value>)`, so the shard jobs have other names, and `tests` runs also when a shard fails, because a skipped job counts as a success.

### PCR-00078 Every test for code and functional requirement changes
A pull request into `develop` must run every test when its branch changes a file under `src/` (other than `src/version_counter`), under `tests/`, `bin/` or `.github/workflows/`, a build script (`build_executable.py`, `rebuild_and_launch.py`, `package_release.py`), a `requirements*.txt` file, or the HLFR or LLFR file, except as in PCR-00083.

Note: The branch is compared with its base branch. The sample files of COR-00023 are under `tests/`. A renamed file counts with its old and its new path, and a deleted file counts too. A pull request from `develop` to `main` always runs every test (PCR-00058). A push runs no test (PCR-00121). In the `changes` job of the Tests workflow, `tests/ci_changed_files.py` makes the decision for every shard, and only an explicit decision to skip skips. This follows the owner's decisions of 2026-11-05; the owner added `package_release.py` on 2026-11-08 in #317.

### PCR-00121 Pushes run only the requirement checks
A push to `develop` or `main` must run only the requirement checks, with no run of the tests.

Note: The run of the pull request already tested the merged code, because its branch was up to date (PCR-00060). The macOS build of `macos_build.yml` therefore runs only on pull requests too. The owner decided this on 2026-11-05.

### PCR-00129 Screenshots on release pull requests only
CI must make and post the screenshots of the interface only on pull requests into `main`.

Note: `tests/user_tests/make_screenshots.py` makes them; run it locally to see a change of the interface before the release. The owner decided this on 2026-11-06.

### PCR-00079 Tests skipped for other changes
A pull request into `develop` whose branch changes only files outside the list of PCR-00078 must skip the run of the tests, except as in PCR-00131 and PCR-00137.

Note: For example, a branch that changes only the COR or PCR requirements, `docs/requirements/README.md`, `CLAUDE.md` or the skills in `.claude/skills/`, or only the files of `tutorials/` and `.claude/skills/tutorial-videos/` (PCR-00140). The shard jobs (PCR-00127) are then skipped, and the `tests` job still reports success, so that the required check doesn't block the merge. It still checks PEP 8, except as in PCR-00140, and runs the checks of `tests/check_pr_ready.py` that need no test run.

### PCR-00131 Version-only change runs only the version test
A pull request into `develop` whose branch changes only `src/version_counter` must run only the version file test of PCR-00132, as the only test of its CI run.

Note: The shard jobs (PCR-00127) are then skipped, as in PCR-00079, and the `tests` job runs the version file test and posts its result on the pull request in place of the test matrix. The other checks are skipped as in PCR-00134. A branch that changes `src/version_counter` and a file of the list of PCR-00078 runs every test (PCR-00078); one that changes it and only other files runs the version file test (PCR-00137). The release pull request into `main` runs every test (PCR-00058). The owner decided this on 2026-11-07 in #289.

### PCR-00132 Version file test
The version file test must check that `src/version_counter` can be read as UTF-8 text and that its content, without the spaces and line breaks at its ends, is one or more digits, optionally followed by a dot and one or more digits.

Note: This is the version number of the app (COR-00026). For example, `1.0`, `1.01` and `2` pass, and `nan`, `inf`, `-1.0`, `1e3`, `1_0` and `2.3.1` fail. The test is `tests.test_version_file.VersionFileHealthTest`, which runs with the standard library only.

### PCR-00134 Version-only change skips the other checks
A pull request into `develop` whose branch changes only `src/version_counter` must skip the requirements quality test (PCR-00037), the `requirement-validation-section` and `fail-star-section` checks and the PEP 8 check.

Note: The branch holds no requirement and no Python file to check. The `green-light` check (PCR-00112) and the checks of `tests/check_pr_ready.py` that need no test run (the branch is up to date, PCR-00060, and leaves the matrix as `develop` has it, PCR-00081) still run. The owner decided this on 2026-11-07 in #289.

### PCR-00140 Tutorial-only change skips the other checks
A pull request into develop whose branch changes only files under `tutorials/` or `.claude/skills/tutorial-videos/`, besides `src/version_counter`, must skip the requirements quality test (PCR-00037), the `requirement-validation-section` and `fail-star-section` checks and the PEP 8 check.

Note: Such a branch holds no requirement and no code of the app. It runs the version file test (PCR-00137), and the `green-light` check (PCR-00112) and the checks of `tests/check_pr_ready.py` that need no test run still run, as in PCR-00134. The owner decided this on 2026-11-08 in #325.

### PCR-00080 Requirement checks on every pull request
Every pull request into `develop` or `main` must run the requirements quality test (PCR-00037) and the `requirement-validation-section` and `fail-star-section` checks, also when it skips the tests (PCR-00079, PCR-00083), except as in PCR-00134 and PCR-00140.

### PCR-00081 Test matrix left as develop has it
The branch of a pull request into `develop`, other than a test matrix branch (PCR-00085), must leave `tests/test_matrix.md` as `develop` has it.

Note: Only the matrix pull requests of a release change the file (PCR-00061, PCR-00085), and they put the same matrix in `main` and in `develop`, so the next release pull request merges it without conflicts. Run locally, `tests/build_test_matrix.py` writes `test_matrix_local.md`, which git ignores. `tests/check_pr_ready.py` fails a branch that changes the matrix and names the file to put back, and fails a test matrix branch that changes any other file.

### PCR-00082 Local tests before the handover
Before each handover of its branch to the reviewer (PCR-00102), the implementer must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request (PCR-00057). For example, `python -m unittest tests.test_x tests.test_y`, or `python tests/build_test_matrix.py` for the whole suite. Where PyQt6 or h5py can't be installed, the tests that need them are skipped locally, and CI runs them. The owner refined this on 2026-11-05, and tied it to the handover on 2026-11-09 in #352 (PCR-00141).

### PCR-00139 DELETED
DELETED

### PCR-00059 Affected requirements without tests
The test check of a pull request must fail when a high-level functional requirement that its branch affects has no test, except as in PCR-00068.

Note: A branch affects an HLFR when it changes the text of the HLFR or of a child LLFR, or a function in `src` that names a child LLFR. For a pull request into `main`, these are the changes since the last merge into `main`.

### PCR-00060 Branch up to date before a pull request into develop
A branch must contain the latest commit of `develop` when its pull request into `develop` is opened.

### PCR-00061 Matrix pull request into main after a release
After each release pull request is merged into `main`, an agent must open a pull request into `main`, from a test matrix branch (PCR-00002), that changes only `tests/test_matrix.md`, to the test matrix that CI built on the release pull request, except as in PCR-00086.

Note: The matrix is the `test-matrix` artifact of the last `tests` run of the release pull request, which is complete; its comment on the pull request may be cut. Its description holds the section `## Requirement validation (PCR-00050)` with the text "Not applicable: this PR changes only tests/test_matrix.md." (PCR-00125). On every pull request, the `tests` job builds the matrix from the code of the pull request, with PyQt6 and h5py installed, and posts it on the pull request; CI itself commits no matrix. An agent opens the matrix pull requests with its own account, because GitHub runs no workflow on a pull request opened with the workflow token. This follows the owner's decisions of 2026-11-05.

### PCR-00085 Matrix pull request into develop after a release
After each release pull request is merged into `main`, an agent must open a pull request into `develop`, from a test matrix branch (PCR-00002), that changes only `tests/test_matrix.md`, to the same matrix as the pull request of PCR-00061, except as in PCR-00086.

### PCR-00086 Failed release run
When the last CI run of a merged release pull request has failed, the agent must open an issue that names the failed tests, in place of the pull requests of PCR-00061 and PCR-00085.

Note: A failed run shouldn't be offered as the matrix of `main` (PCR-00025).

### PCR-00125 Requirement validation section of the matrix pull request into main
The description of the pull request of PCR-00061 must hold the section `## Requirement validation (PCR-00050)` with the text "Not applicable: this PR changes only tests/test_matrix.md."

Note: `tests/check_requirement_review.py` and its hook accept this form only for a `test-matrix/` branch into `main`. The owner decided this on 2026-11-05.

### PCR-00083 Matrix-only changes skip the tests
A pull request into `develop` that changes only `tests/test_matrix.md`, and the pull request of PCR-00061, must skip the run of the tests.

Note: A pull request into `main` from `develop` runs every test even when it changes only the matrix (PCR-00058). Like PCR-00079, the shard jobs are then skipped and the `tests` job still reports success.

### PCR-00084 Merge of the matrix pull request into main
The owner must approve, as code owner, and merge the pull request of PCR-00061.

Note: The ruleset of `main` asks for a code-owner review. The matrix pull request has no issue, as a test matrix branch (PCR-00002), and it is the one pull request into `main` that doesn't come from `develop`.

### PCR-00087 Merge of the matrix pull request into develop
An agent must merge the pull request of PCR-00085 once its CI checks pass, with no independent review.

Note: The pull request changes only the matrix file, which `tests/check_pr_ready.py` checks (PCR-00081), and it has no issue (PCR-00002).

### PCR-00062 Tests passed before a merge
A pull request into `develop` or `main` must be merged only when every test of its CI run (PCR-00057, PCR-00058) has passed, except a test of `tests/known_macos_failures.txt` that fails on macOS, and except as in PCR-00064, PCR-00079 and PCR-00083.

Note: Such a test shows as "known macOS failure" in the matrix and doesn't make column 4 show "fail".

### PCR-00064 Environment Fail* counts as passed
For PCR-00062, a test shown with the `Fail*` of PCR-00063 must count as passed in a pull request into `develop`.

Note: This follows the owner's decision of 2026-11-03 that a justified `Fail*` is enough, limited on 2026-11-05 to `develop`: a pull request into `main` carries no `Fail*` (PCR-00069). PCR-00072 applies the same decision to the runs of PCR-00057, including the run on GitHub.

### PCR-00066 List of HLFRs not implemented yet
An HLFR whose implementation has not been done yet must be declared in `tests/not_implemented.txt`, on a line that holds its ID followed by the explanation.

Note: Lines that start with `#` are comments, as in `tests/known_macos_failures.txt`.

### PCR-00067 Implemented HLFR leaves the list
An HLFR must be removed from `tests/not_implemented.txt` when its implementation is done.

### PCR-00068 Not-implemented HLFR in a pull request into develop
In a pull request into `develop`, the test check of PCR-00059 must pass an affected HLFR that has no test when the HLFR is listed in `tests/not_implemented.txt` (PCR-00066).

### PCR-00069 No Fail* into main
A pull request from `develop` to `main` must be merged only when the test matrix that CI builds on it shows no `Fail*` of either kind (PCR-00063, PCR-00065).

Note: Every functional requirement then has its implementation and every test has run (PCR-00018, PCR-00058). This follows the owner's decision of 2026-11-05. `tests/check_pr_ready.py` checks the matrix of the run, `tests/not_implemented.txt` and the Fail* section of the description.

### PCR-00070 Fail* list at the top of the pull request
Every pull request into `develop` or `main` must start its description with a section headed `## Fail* (PCR-00070)` that holds one entry for each missing capability of PCR-00063 in the matrix that CI builds on it, with the number of tests it affects, and one entry for each HLFR of PCR-00065, each entry with its justification, or the single entry `none` when there is no `Fail*`.

Note: The reviewer then sees every exception first. CI builds the matrix with PyQt6 and h5py, so a normal pull request has the section with `- none`. `tests/build_test_matrix.py` prints the section, ready to paste. The `fail-star-section` CI job checks it against `tests/not_implemented.txt`, and the `tests` job against the matrix of its run, which alone knows an environment `Fail*`. This follows the owner's decision of 2026-11-05.

### PCR-00120 One flow for features and fixes
Every feature and every fix must go from its issue to its merge into `develop` through the steps of [feature_fix_flow.md](../process/feature_fix_flow.md).

Note: A fix differs only where the document says so: its issue comes from the Fix template (PCR-00006, PCR-00007), it needs an owner approval only when it changes an HLFR, PCR or COR requirement (PCR-00029, PCR-00123, PCR-00124), its branch is `fix/<n>-…` (PCR-00039), it adds a test that reproduces the bug (PCR-00116), which the reviewer checks (PCR-00117), and its issue gets the Fix sections (PCR-00006). The owner approved this flow on 2026-11-05.

### PCR-00099 First question batch
Before it writes code or tests for a change, the implementer must send the owner, in one batch, every question about the change that it has at that moment.

Note: Each question names the neighbouring cases it also settles (PCR-00074).

### PCR-00100 Implementer loop
The implementer must repeat its loop of questions, requirement revision, code and tests, sending the questions of each round to the owner in one batch, until it has no more questions and is satisfied with the implementation.

Note: The owner described this loop on 2026-11-05. The tests of each round are those of PCR-00082.

### PCR-00115 Requirement check in the loop
In each round of the loop of PCR-00100 that changes a requirement, the implementer must run `tests/check_requirements.py` until it shows 0 problems.

### PCR-00116 Test that reproduces the bug
For a fix, the implementer must add a test that reproduces the bug, which fails on the code before the fix and passes on the fixed code.

### PCR-00101 Branch kept up to date during the loop
During the loop of PCR-00100, the implementer must merge `develop` into the branch each time it finds that the branch doesn't contain the latest commit of `develop`.

Note: PCR-00060 still applies when the pull request is opened.

### PCR-00102 Handover to the reviewer
The implementer must hand the branch to the reviewer of PCR-00088 only when it has no more questions, is satisfied with the implementation (PCR-00100) and the branch contains the latest commit of `develop`.

Note: The implementer merges `develop` into the branch right before the handover when it is behind (PCR-00101).

### PCR-00141 Push only after the green light
An agent must push a feature or fix branch to GitHub only after the green light of the reviewer of PCR-00088 (PCR-00111) on its head commit.

Note: Until then, the implementer and the reviewer work on the same local branch, each in its own worktree on the same machine, through their loops (PCR-00100, PCR-00093, PCR-00094); the handover (PCR-00102) is local. Work lost before the push is accepted. When the work goes back to the implementer after CI or after `develop` moved (PCR-00097, PCR-00110), the next push again waits for a new green light. The owner decided this on 2026-11-09 in #352.

### PCR-00103 Questions and answers recorded
The implementer must record each batch of its questions, with their neighbouring cases (PCR-00074), the owner's answers and the date, in the "Questions and answers" section of the issue of the change.

Note: The Feature and Fix issue templates have this section. The reviewer reads it there (PCR-00104). The owner chose this place on 2026-11-05.

### PCR-00088 Independent review before the pull request
Before a pull request into `develop` is opened, an agent other than its implementer must review the branch's code, requirements and tests, except as in PCR-00087.

Note: This is the review of PCR-00016, done before CI. The owner agreed this flow on 2026-11-05 and refined it the same day (PCR-00098 to PCR-00112). A release keeps PCR-00050, and the owner merges it (PCR-00015).

### PCR-00117 Reviewer checks the bug test
For a fix, the reviewer of PCR-00088 must check that the test of PCR-00116 fails on the code before the fix and passes on the branch.

### PCR-00104 Questions and answers in the review
The reviewer of PCR-00088 must read, as part of its review, the "Questions and answers" section of the issue of the change (PCR-00103).

### PCR-00089 Judgement pass in the review
When the branch adds or changes requirements, the reviewer of PCR-00088 must run on them the judgement pass of the `requirement-validation` skill.

### PCR-00090 Tests written by the reviewer
Each test that the reviewer of PCR-00088 adds to the branch must focus on the problem that the branch tackles.

Note: The reviewer adds tests of its own when it deems them useful, besides the implementer's.

### PCR-00091 Reviewer's files
The reviewer of PCR-00088 must change only files under `tests/`.

Note: The code under `src/` stays the implementer's work.

### PCR-00092 Reviewer's local tests
Before it gives its green light, the reviewer of PCR-00088 must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request.

### PCR-00093 Findings to the implementer
The reviewer of PCR-00088 must send its findings to the implementer, whose loop of PCR-00100 then goes on.

### PCR-00094 Review of the fixes
After the implementer has fixed the findings, the reviewer of PCR-00088 must check only the changes made since its last review.

### PCR-00095 Pull request after the green light
The reviewer of PCR-00088 must open the pull request into `develop` only after its green light, except the pull request of PCR-00085.

Note: CI then runs the whole suite once on the pull request.

### PCR-00118 Issue closed by the pull request
The description of a pull request into `develop` must name its issue in a line `Closes #<issue number>`, except the pull request of PCR-00085.

### PCR-00096 Merge by the reviewer
When the CI checks of the pull request pass, with no `Fail*` other than those declared in its Fail* section (PCR-00070), the reviewer of PCR-00088 must merge it into `develop` with no further review.

Note: A declared `Fail*` is accepted into `develop` only (PCR-00069).

### PCR-00119 Owner told of the merge
After it merges a pull request into `develop`, the reviewer of PCR-00088 must tell the owner, with the link of the pull request.

### PCR-00097 CI failure goes back to the implementer
When the CI checks of the pull request fail, the branch must go back to the implementer for a fix, which the reviewer checks as in PCR-00094 before CI runs again.

### PCR-00098 Branch frozen after the handover
After the handover (PCR-00102), the branch must be changed only by the reviewer of PCR-00088, with its own tests under `tests/` (PCR-00091), until the reviewer or CI sends the work back to the implementer.

Note: The implementer works on the branch again only in its loop (PCR-00100), after a rejection.

### PCR-00105 Branch frozen after the green light
After the green light of the reviewer of PCR-00088, the branch must stay unchanged, by everyone, the reviewer included, until it is merged or sent back to the implementer.

### PCR-00106 Commit after the green light
When a commit is added to the branch after the green light, for example after CI has started, the work must go back to the implementer's loop (PCR-00100).

Note: The `green-light` check fails such a pull request (PCR-00112), and the commit cancels the CI run of the earlier commit (PCR-00107).

### PCR-00107 CI stopped by a new commit
When a commit is added to the branch of a pull request, CI must cancel every job of the Tests workflow run of the earlier commit.

Note: The `tests` workflow has a `concurrency` group per pull request with `cancel-in-progress: true`, which covers the `changes` job, every shard job and the `tests` job.

### PCR-00108 Green light only on an up-to-date branch
The reviewer of PCR-00088 must give its green light only when it has no findings left and the branch contains the latest commit of `develop`.

### PCR-00109 Branch outdated during the review
When `develop` gets a new commit during the review, the reviewer of PCR-00088 must send the work back to the implementer, who merges `develop` in, goes through its loop again (PCR-00100, PCR-00101) and hands over again (PCR-00102).

### PCR-00110 Branch outdated during CI or before the merge
When `develop` gets a new commit while the CI of the pull request runs or before its merge, the work must go back to the implementer, who merges `develop` in, goes through its loop again (PCR-00100, PCR-00101) and hands over again (PCR-00102), as in PCR-00109.

Note: The merge of `develop` changes the branch after the green light, so the `green-light` check fails until a new green light (PCR-00112). The ruleset of `develop` also asks for an up-to-date branch.

### PCR-00111 Green light recorded
The reviewer of PCR-00088 must record its green light in the description of the pull request, as a line `Green light: <commit SHA>` with the full SHA of the head commit that it approved.

Note: When a new green light is given after a rejection, the reviewer adds a new line below the earlier ones (PCR-00122).

### PCR-00122 Last green light counts
The `green-light` check of PCR-00112 must use the last line `Green light: <commit SHA>` of the description.

### PCR-00112 Green light check
The `green-light` CI check must fail a pull request into `develop` whose head commit isn't the commit of the last green-light line of its description (PCR-00111), except the pull request of PCR-00085.

Note: `tests/check_pr_ready.py --green-light` makes the check. It runs again on every push and every edit of the description.

### PCR-00025 Stable permanent branches
The `develop` and `main` branches must be kept free of crashes.

### PCR-00026 Worktrees
Worktrees must be used to give each agent a separate environment.

### PCR-00027 Deleted requirement ID kept
When a requirement is deleted, its ID must stay in the file.

### PCR-00043 Deleted requirement text
When a requirement is deleted, its title and text must be replaced by `DELETED`.

### PCR-00044 Deleted IDs not reused
The ID of a deleted requirement must never be reused.

### PCR-00045 Number of a new requirement
Each new requirement must get the number that is 1 more than the highest number among the IDs of its file, including the IDs of deleted requirements (PCR-00027).

Note: The IDs aren't always in number order in the files, because a requirement is placed next to the ones it relates to, so the highest number isn't always that of the last requirement. When several requirements are added at once, each one gets the next number in turn. `tests/check_requirements.py` checks that the IDs of each prefix have no gaps.

### PCR-00028 Functional requirement categories
Functional requirements must be divided into two categories: high-level functional requirements (HLFR) and low-level functional requirements (LLFR).

### PCR-00029 HLFR approval
High-level functional requirements must have human approval to be created or modified.

Note: The approval is the owner's explicit approval of the text, given in the conversation with the coordinator before the text is written, as for PCR and COR requirements (PCR-00123, PCR-00124). The requirement validation section of the pull request states it (PCR-00126).

### PCR-00123 PCR approval
Each process of collaboration requirement (PCR) that is created or changed must have the owner's explicit approval of its text, given in the conversation with the coordinator before the text is written.

Note: The owner decided this on 2026-11-05, with the reviewer merging into `develop` the pull requests that change requirements (PCR-00096).

### PCR-00124 COR approval
Each code and organization requirement (COR) that is created or changed must have the owner's explicit approval of its text, given in the conversation with the coordinator before the text is written.

### PCR-00126 Approval stated in the pull request
The requirement validation section of a pull request (PCR-00051, PCR-00053) must state the owner's approval of each HLFR, PCR or COR requirement that its branch creates or changes (PCR-00029, PCR-00123, PCR-00124).

Note: A pull request into `develop` whose branch adds or changes any requirement has that section (PCR-00053). An LLFR needs no approval line (PCR-00030). Into `develop`, `tests/check_requirement_review.py` checks that the section mentions an approval when an HLFR, PCR or COR requirement changed; it can't check the approval itself.

### PCR-00030 LLFR ownership
Low-level functional requirements must be created and edited by agents during development.

### PCR-00031 LLFR traceability
Every low-level functional requirement must be linked to at least one high-level functional requirement.

### PCR-00055 HLFR children
Every high-level functional requirement must have at least one low-level functional requirement linked to it.

Note: `tests/check_requirements.py` tests it.

### PCR-00032 DELETED
DELETED

### PCR-00047 DELETED
DELETED

### PCR-00073 DELETED
DELETED

### PCR-00114 Flow document kept up to date
When a step of [feature_fix_flow.md](../process/feature_fix_flow.md) changes, the same branch must update that document, its image `feature_fix_flow.png`, the image's source `feature_fix_flow.svg` and the script `make_feature_fix_flow.py` so that they show the same steps as the PCRs.

Note: The script writes the SVG, and the PNG is a render of the SVG at twice its size.

### PCR-00033 Language of the requirements
All the requirements must be written in English.

### PCR-00034 Language of issues and pull requests
All GitHub issues and pull requests must be written in English.

### PCR-00035 Language of Markdown files
All the Markdown (`.md`) files in the repository must be written in English.

### PCR-00036 One statement per requirement
Each requirement must state only one obligation, about only one thing.

Note: The word `must` therefore appears only once in the statement. A `Note:` line is not part of the statement, and deleted requirements are excluded.

### PCR-00054 Clear requirements
Each requirement must be clear and unambiguous.

Note: A script can't tell this, so the requirements review of the `requirement-validation` skill and the reviewer of PCR-00056 check it.

### PCR-00049 Positive statements in new requirements
Each requirement created after this requirement was added must state its obligation in positive form, without the words "must not".

### PCR-00037 Requirements quality test
The quality of the requirements must be tested before every merge, in the same way as the functional requirements are tested, except as in PCR-00134 and PCR-00140.

Note: `tests/check_requirements.py` tests it and runs on every pull request, except a version-only one (PCR-00134) or a tutorial-only one (PCR-00140).

### PCR-00048 Review of new and changed requirements
A reviewer must read every requirement that was created or changed in a pull request, to check the part of PCR-00036 that a script can't check (whether a requirement talks about only one thing).

### PCR-00056 Clarity review of new and changed requirements
A reviewer must read every requirement that was created or changed in a pull request, to check that it is clear and unambiguous (PCR-00054).

### PCR-00038 Requirements quality result on the pull request
The result of the requirements quality test (PCR-00037) must be added to the pull request, except as in PCR-00134 and PCR-00140.
