# Low-Level Process Requirements

Prefix: `LLPR`. Format rules: see [README.md](README.md).
These are the specific rules of the process of collaboration: they say how the process works. They are grouped by their parent in [high_level_process_requirements.md](high_level_process_requirements.md). They were copied from `materodr/pitangas_plot` on 2026-12-19 as PCR requirements; the dates and issue numbers in their notes are those of that repository. [renumbering_2026-12-19.md](renumbering_2026-12-19.md) maps each old PCR ID to its new ID.

## HLPR-00001 Tracked work

### LLPR-00001 Issue for every change
A GitHub issue must be created to track the development of every fix and new feature.

*Parent: HLPR-00001*

### LLPR-00002 Issue templates
Every issue must be created from one of the two templates: [Fix](../../.github/ISSUE_TEMPLATE/fix.yml) or [Feature](../../.github/ISSUE_TEMPLATE/feature.yml).

*Parent: HLPR-00001*

### LLPR-00003 Fix issue contents
A fix issue must contain:
1. a description of the bug;
2. the severity of the bug;
3. a step-by-step description of how to reproduce the bug;
4. the solution;
5. how the solution was tested;
6. the evidence that the solution actually solves the bug.

*Parent: HLPR-00001*

### LLPR-00004 Feature issue contents
A feature issue must contain:
1. a description of the feature;
2. why the app needs it;
3. the urgency of the implementation;
4. how the implementation was done;
5. which tests were used to check that the implementation fulfils the feature;
6. the evidence that it does.

*Parent: HLPR-00001*

### LLPR-00005 Issue before work
A feature or fix must only start to be tackled when the issue that tracks it has already been created.

*Parent: HLPR-00001*

### LLPR-00006 Correlated bugs found during work
If a new bug is found while creating a feature or fixing a bug, and the bug is correlated with the ongoing work, it must be fixed under the same issue.

*Parent: HLPR-00001*

### LLPR-00007 Uncorrelated bugs found during work
If a new bug is found while creating a feature or fixing a bug, and the bug is not correlated with the ongoing work, a new issue must be opened.

*Parent: HLPR-00001*

### LLPR-00008 Pull request preconditions
A pull request must only be merged if its issue has all the information required by LLPR-00003 (fixes) or LLPR-00004 (features).

*Parent: HLPR-00001*

### LLPR-00009 Issue closed by the pull request
The description of a pull request into `develop` must name its issue in a line `Closes #<issue number>`.

*Parent: HLPR-00001*

## HLPR-00002 Order of work

### LLPR-00010 Bug severity levels
The severity of a bug must be classified as low, medium or high.

*Parent: HLPR-00002*

### LLPR-00011 Feature urgency levels
The urgency of a feature must be classified as low, medium or high.

*Parent: HLPR-00002*

### LLPR-00012 Work priority of features
Priority of work must be given to feature issues with higher urgency.

*Parent: HLPR-00002*

### LLPR-00013 Work priority of fixes
Priority of work must be given to fix issues with higher severity.

*Parent: HLPR-00002*

### LLPR-00014 Fixes before features
Between a feature of high urgency and a fix of high severity, the fix of high severity must have priority.

*Parent: HLPR-00002*

## HLPR-00003 Branches

### LLPR-00015 Repository host
The project must be kept in a GitHub repository.

*Parent: HLPR-00003*

### LLPR-00016 Branch types
The repository must use the following branch types:
1. a permanent `main` branch;
2. a permanent `develop` branch;
3. feature branches, created as needed;
4. fix branches, created as needed.

*Parent: HLPR-00003*

### LLPR-00017 Branch names
The name of each branch must clearly refer to one of the allowed branch types.

*Parent: HLPR-00003*

### LLPR-00018 Branch linked to an issue
Feature and fix branches must always be created pointing to an issue.

*Parent: HLPR-00003*

### LLPR-00019 Issue in the branch name
The issue that a feature or fix branch points to (LLPR-00018) must be explicit in the branch name.

*Parent: HLPR-00003*

### LLPR-00020 Branch from develop
Each feature or fix branch must be created from the latest commit of `develop`.

*Parent: HLPR-00003*

### LLPR-00021 Branch up to date before a pull request into develop
A branch must contain the latest commit of `develop` when its pull request into `develop` is opened.

*Parent: HLPR-00003*

### LLPR-00022 Branch kept up to date during the loop
During the loop of LLPR-00034, the implementer must merge `develop` into the branch each time it finds that the branch doesn't contain the latest commit of `develop`.

Note: LLPR-00021 still applies when the pull request is opened.

*Parent: HLPR-00003*

### LLPR-00023 Worktrees
Worktrees must be used to give each agent a separate environment.

*Parent: HLPR-00003*

## HLPR-00004 Stable permanent branches

### LLPR-00024 CI stopped by a new commit
When a commit is added to the branch of a pull request, CI must cancel every job of the Tests workflow run of the earlier commit.

Note: The `tests` workflow has a `concurrency` group per pull request with `cancel-in-progress: true`, which covers the `changes` job, every shard job and the `tests` job.

*Parent: HLPR-00004*

### LLPR-00025 Branch outdated before the merge
When `develop` gets a new commit after the handover (LLPR-00037) and before the merge, the work must go back to the implementer, who merges `develop` in, goes through its loop again (LLPR-00034, LLPR-00022) and hands over again (LLPR-00037).

Note: This covers the review, the CI run and the wait for the merge. A merge of `develop` after the green light fails the `green-light` check until a new green light (LLPR-00060). The ruleset of `develop` also asks for an up-to-date branch.

*Parent: HLPR-00004*

## HLPR-00005 The owner decides

### LLPR-00026 Edge cases in owner questions
When an agent asks the owner to decide a rule, it must list, in the same question, the neighbouring cases that the decision also settles.

Note: For example, a question about what a click over one kind of object does also names clicks over name labels and double-clicks on that object.

*Parent: HLPR-00005*

### LLPR-00027 Questions gathered for one push
When questions about the app's behaviour come up while a pull request is open, the agent must send them to the owner together, so that his answers go into one push.

*Parent: HLPR-00005*

### LLPR-00028 Questions and answers recorded
The implementer must record each batch of its questions, with their neighbouring cases (LLPR-00026), the owner's answers and the date, in the "Questions and answers" section of the issue of the change.

Note: The Feature and Fix issue templates have this section. The reviewer reads it there (LLPR-00043). The owner chose this place on 2026-11-05.

*Parent: HLPR-00005*

### LLPR-00029 HLFR approval
High-level functional requirements must have human approval to be created or modified.

Note: The approval is the owner's explicit approval of the text, given in the conversation with the coordinator before the text is written, as for HLPR, LLPR and COR requirements (LLPR-00030, LLPR-00031). The requirement validation section of the pull request states it (LLPR-00032).

*Parent: HLPR-00005*

### LLPR-00030 Process requirement approval
Each process requirement (HLPR or LLPR) that is created or changed must have the owner's explicit approval of its text, given in the conversation with the coordinator before the text is written.

Note: The owner decided this on 2026-11-05, with the reviewer merging into `develop` the pull requests that change requirements (LLPR-00051).

*Parent: HLPR-00005*

### LLPR-00031 COR approval
Each code and organization requirement (COR) that is created or changed must have the owner's explicit approval of its text, given in the conversation with the coordinator before the text is written.

*Parent: HLPR-00005*

### LLPR-00032 Approval stated in the pull request
The requirement validation section of a pull request into `develop` (LLPR-00093) must state the owner's approval of each HLFR, HLPR, LLPR or COR requirement that its branch creates or changes (LLPR-00029, LLPR-00030, LLPR-00031).

Note: A pull request into `develop` whose branch adds or changes any requirement has that section (LLPR-00093). An LLFR needs no approval line (LLPR-00100). Into `develop`, `tests/check_requirement_review.py` checks that the section mentions an approval when an HLFR, HLPR, LLPR or COR requirement changed; it can't check the approval itself.

*Parent: HLPR-00005*

## HLPR-00006 One flow for features and fixes

### LLPR-00033 Local tests before the handover
Before each handover of its branch to the reviewer (LLPR-00037), the implementer must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request (LLPR-00061). For example, `python -m unittest tests.test_x tests.test_y`, or `python tests/build_test_matrix.py` for the whole suite. Where PyQt6 can't be installed, the tests that need it are skipped locally, and CI runs them. The owner refined this on 2026-11-05, and tied it to the handover on 2026-11-09 (LLPR-00040).

*Parent: HLPR-00006*

### LLPR-00034 Implementer loop
The implementer must repeat its loop of questions, requirement revision, code and tests, sending the questions of each round to the owner in one batch, until it has no more questions and is satisfied with the implementation.

Note: The owner described this loop on 2026-11-05. The tests of each round are those of LLPR-00033.

*Parent: HLPR-00006*

### LLPR-00035 Requirement check in the loop
In each round of the loop of LLPR-00034 that changes a requirement, the implementer must run `tests/check_requirements.py` until it shows 0 problems.

*Parent: HLPR-00006*

### LLPR-00036 Test that reproduces the bug
For a fix, the implementer must add a test that reproduces the bug, which fails on the code before the fix and passes on the fixed code.

*Parent: HLPR-00006*

### LLPR-00037 Handover to the reviewer
The implementer must hand the branch to the reviewer of LLPR-00041 only when it has no more questions, is satisfied with the implementation (LLPR-00034) and the branch contains the latest commit of `develop`.

Note: The implementer merges `develop` into the branch right before the handover when it is behind (LLPR-00022).

*Parent: HLPR-00006*

### LLPR-00038 Flow document kept up to date
When a step of [feature_fix_flow.md](../process/feature_fix_flow.md) changes, the same branch must update that document, its image `feature_fix_flow.png`, the image's source `feature_fix_flow.svg` and the script `make_feature_fix_flow.py` so that they show the same steps as the process requirements.

Note: The script writes the SVG, and the PNG is a render of the SVG at twice its size.

*Parent: HLPR-00006*

## HLPR-00007 Independent review

### LLPR-00039 Agent merges
An AI agent must only merge a pull request into a branch other than `main` after an agent different from the one that did the implementation has reviewed and tested it independently.

Note: The review happens before the pull request is opened and before CI runs (LLPR-00034, LLPR-00022, LLPR-00037, LLPR-00028, LLPR-00041, LLPR-00043 to LLPR-00050, LLPR-00051, LLPR-00024, LLPR-00025, LLPR-00053, LLPR-00054, LLPR-00055, LLPR-00056, LLPR-00057, LLPR-00058, LLPR-00060).

*Parent: HLPR-00007*

### LLPR-00040 Push only after the green light
An agent must push a feature or fix branch to GitHub only after the green light of the reviewer of LLPR-00041 (LLPR-00058) on its head commit.

Note: Until then, the implementer and the reviewer work on the same local branch, each in its own worktree on the same machine, through their loops (LLPR-00034, LLPR-00048, LLPR-00049); the handover (LLPR-00037) is local. Work lost before the push is accepted. When the work goes back to the implementer after CI or after `develop` moved (LLPR-00053, LLPR-00025), the next push again waits for a new green light. The owner decided this on 2026-11-09 in #352.

*Parent: HLPR-00007*

### LLPR-00041 Independent review before the pull request
Before a pull request into `develop` is opened, an agent other than its implementer must review the branch's code, requirements and tests.

Note: This is the review of LLPR-00039, done before CI. The owner agreed this flow on 2026-11-05 and refined it the same day (LLPR-00034, LLPR-00022, LLPR-00037, LLPR-00028, LLPR-00043, LLPR-00024, LLPR-00025, LLPR-00054, LLPR-00055, LLPR-00056, LLPR-00057, LLPR-00058, LLPR-00060). The owner merges a release (LLPR-00086).

*Parent: HLPR-00007*

### LLPR-00042 Reviewer checks the bug test
For a fix, the reviewer of LLPR-00041 must check that the test of LLPR-00036 fails on the code before the fix and passes on the branch.

*Parent: HLPR-00007*

### LLPR-00043 Questions and answers in the review
The reviewer of LLPR-00041 must read, as part of its review, the "Questions and answers" section of the issue of the change (LLPR-00028).

*Parent: HLPR-00007*

### LLPR-00044 Judgement pass in the review
When the branch adds or changes requirements, the reviewer of LLPR-00041 must run on them the judgement pass of the `requirement-validation` skill.

Note: The judgement pass checks that each requirement talks about only one thing (LLPR-00103) and is clear and unambiguous (LLPR-00104).

*Parent: HLPR-00007*

### LLPR-00045 Tests written by the reviewer
Each test that the reviewer of LLPR-00041 adds to the branch must focus on the problem that the branch tackles.

Note: The reviewer adds tests of its own when it deems them useful, besides the implementer's.

*Parent: HLPR-00007*

### LLPR-00046 Reviewer's files
The reviewer of LLPR-00041 must change only files under `tests/`.

Note: The code under `src/` stays the implementer's work.

*Parent: HLPR-00007*

### LLPR-00047 Reviewer's local tests
Before it gives its green light, the reviewer of LLPR-00041 must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request.

*Parent: HLPR-00007*

### LLPR-00048 Findings to the implementer
The reviewer of LLPR-00041 must send its findings to the implementer, whose loop of LLPR-00034 then goes on.

*Parent: HLPR-00007*

### LLPR-00049 Review of the fixes
After the implementer has fixed the findings, the reviewer of LLPR-00041 must check only the changes made since its last review.

*Parent: HLPR-00007*

### LLPR-00050 Pull request after the green light
The reviewer of LLPR-00041 must open the pull request into `develop` only after its green light.

Note: CI then runs the whole suite once on the pull request.

*Parent: HLPR-00007*

### LLPR-00051 Merge by the reviewer
When the CI checks of the pull request pass, with no `Fail*` other than those declared in its Fail* section (LLPR-00085), the reviewer of LLPR-00041 must merge it into `develop` with no further review.

Note: A declared `Fail*` is accepted into `develop` only (LLPR-00084).

*Parent: HLPR-00007*

### LLPR-00052 Owner told of the merge
After it merges a pull request into `develop`, the reviewer of LLPR-00041 must tell the owner, with the link of the pull request.

*Parent: HLPR-00007*

### LLPR-00053 CI failure goes back to the implementer
When the CI checks of the pull request fail, the branch must go back to the implementer for a fix, which the reviewer checks as in LLPR-00049 before CI runs again.

*Parent: HLPR-00007*

### LLPR-00054 Branch frozen after the handover
After the handover (LLPR-00037), the branch must be changed only by the reviewer of LLPR-00041, with its own tests under `tests/` (LLPR-00046), until the reviewer or CI sends the work back to the implementer.

Note: The implementer works on the branch again only in its loop (LLPR-00034), after a rejection.

*Parent: HLPR-00007*

### LLPR-00055 Branch frozen after the green light
After the green light of the reviewer of LLPR-00041, the branch must stay unchanged, by everyone, the reviewer included, until it is merged or sent back to the implementer.

*Parent: HLPR-00007*

### LLPR-00056 Commit after the green light
When a commit is added to the branch after the green light, for example after CI has started, the work must go back to the implementer's loop (LLPR-00034).

Note: The `green-light` check fails such a pull request (LLPR-00060), and the commit cancels the CI run of the earlier commit (LLPR-00024).

*Parent: HLPR-00007*

### LLPR-00057 Green light only on an up-to-date branch
The reviewer of LLPR-00041 must give its green light only when it has no findings left and the branch contains the latest commit of `develop`.

*Parent: HLPR-00007*

## HLPR-00008 Green light

### LLPR-00058 Green light recorded
The reviewer of LLPR-00041 must record its green light in the description of the pull request, as a line `Green light: <commit SHA>` with the full SHA of the head commit that it approved.

Note: When a new green light is given after a rejection, the reviewer adds a new line below the earlier ones (LLPR-00059).

*Parent: HLPR-00008*

### LLPR-00059 Last green light counts
The `green-light` check of LLPR-00060 must use the last line `Green light: <commit SHA>` of the description.

*Parent: HLPR-00008*

### LLPR-00060 Green light check
The `green-light` CI check must fail a pull request into `develop` whose head commit isn't the commit of the last green-light line of its description (LLPR-00058).

Note: `tests/check_pr_ready.py --green-light` makes the check. It runs again on every push and every edit of the description.

*Parent: HLPR-00008*

## HLPR-00009 Tests pass before a merge

### LLPR-00061 Tests of a pull request into develop
A pull request into `develop` must run every test, except as in LLPR-00079 and LLPR-00066.

*Parent: HLPR-00009*

### LLPR-00062 Tests of a pull request into main
A pull request from `develop` to `main` must run every test.

Note: An environment `Fail*` counts as run only into `develop` (LLPR-00079), so a release pull request whose run had one fails (LLPR-00084).

*Parent: HLPR-00009*

### LLPR-00063 Parallel test shards
The Tests workflow must run the tests of a pull request in parallel shard jobs, each test in exactly one shard.

Note: The shards are balanced by the expected time of each test file, read from `tests/ci_test_durations.json`. The `tests` job collects the results of every shard and builds the one test matrix of the run. The owner decided this on 2026-11-06.

*Parent: HLPR-00009*

### LLPR-00064 The `tests` check covers every shard
The `tests` check of a pull request must fail when a shard job fails or is cancelled, or when a test ran in no shard or in more than one.

Note: `tests` is the check that the rulesets require. GitHub names matrix jobs `<name> (<value>)`, so the shard jobs have other names, and `tests` runs also when a shard fails, because a skipped job counts as a success.

*Parent: HLPR-00009*

### LLPR-00065 Every test for code and functional requirement changes
A pull request into `develop` must run every test when its branch changes a file under `src/` (other than `src/version_counter`), under `tests/`, `bin/` or `.github/workflows/`, a build script (`build_executable.py`, `rebuild_and_launch.py`, `package_release.py`), a `requirements*.txt` file, or the HLFR or LLFR file.

Note: The branch is compared with its base branch. A renamed file counts with its old and its new path, and a deleted file counts too. A pull request from `develop` to `main` always runs every test (LLPR-00062). In the `changes` job of the Tests workflow, `tests/ci_changed_files.py` makes the decision for every shard, and only an explicit decision to skip skips. This follows the owner's decisions of 2026-11-05; the owner added `package_release.py` on 2026-11-08 in #317.

*Parent: HLPR-00009*

### LLPR-00066 Tests skipped for other changes
A pull request into `develop` whose branch changes only files outside the list of LLPR-00065 must skip the run of the tests.

Note: For example, a branch that changes only the COR, HLPR or LLPR requirements, `docs/requirements/README.md`, `CLAUDE.md` or the skills in `.claude/skills/`. The `tests` job then runs no test and still reports success, so that the required check doesn't block the merge. It still checks PEP 8 and runs the checks of `tests/check_pr_ready.py` that need no test run.

*Parent: HLPR-00009*

### LLPR-00067 Tests passed before a merge
A pull request into `develop` or `main` must be merged only when every test of its CI run (LLPR-00061, LLPR-00062) has passed, except as in LLPR-00080 and LLPR-00066.

*Parent: HLPR-00009*

## HLPR-00010 Tests for every functional requirement

### LLPR-00068 Test coverage
Agents must write tests that robustly cover every aspect of the high-level functional requirements.

*Parent: HLPR-00010*

### LLPR-00069 Affected requirements without tests
The test check of a pull request must fail when a high-level functional requirement that its branch affects has no test, except as in LLPR-00083.

Note: A branch affects an HLFR when it changes the text of the HLFR or of a child LLFR, or a function in `src` that names a child LLFR. For a pull request into `main`, these are the changes since the last merge into `main`.

*Parent: HLPR-00010*

## HLPR-00011 Visible results

### LLPR-00070 Test matrix of a release
The test matrix of each release must be kept complete in the comments that CI posts on its release pull request.

Note: The `tests` job posts the matrix of each run on the pull request and updates it on every new run, so after the merge it holds the matrix of the last run, on which the release was merged. GitHub keeps comments with no time limit. A matrix longer than one comment is split across several comments, so none of it is cut. Between releases, the matrix posted on each pull request is the record of that change. The owner decided this on 2026-12-19.

*Parent: HLPR-00011*

### LLPR-00071 Test matrix column 1
The first column of the test matrix must contain the current set of high-level functional requirements (HLFR).

*Parent: HLPR-00011*

### LLPR-00072 Test matrix column 2
The second column must show, for each HLFR, its child low-level functional requirements (LLFR).

*Parent: HLPR-00011*

### LLPR-00073 Test matrix column 3
The third column must contain the tests linked to each HLFR and the last run status of each test, as passed or failed, except as in LLPR-00074.

*Parent: HLPR-00011*

### LLPR-00075 Test matrix column 4
The fourth column must contain "pass" if all tests of the HLFR passed, except as in LLPR-00077 and LLPR-00078.

Note: Besides "pass", the fourth column can show "fail" (LLPR-00076), a `Fail*` (LLPR-00077, LLPR-00078), or "no tests" and "not run" as `tests/build_test_matrix.py` explains.

*Parent: HLPR-00011*

### LLPR-00076 Test matrix column 4 on a failure
The fourth column of the test matrix must contain "fail" if at least one test of the HLFR failed.

*Parent: HLPR-00011*

## HLPR-00017 Declared exceptions

### LLPR-00074 Fail* for an environment limit
The third column of the test matrix must show `Fail*`, followed by a justification that names the missing capability, for each test that could not run because the environment that ran the tests lacked that capability.

Note: For example, PyQt6 can't be installed in the cloud workspace. `python tests/build_test_matrix.py --environment-limit` writes these cells. A test that runs and fails, locally or on GitHub, is a failed test, not a `Fail*`.

*Parent: HLPR-00017*

### LLPR-00077 Fail* for an HLFR not implemented yet
The fourth column of the test matrix must show `Fail*`, followed by the explanation that the implementation has not been done yet, for each HLFR listed in `tests/not_implemented.txt` (LLPR-00081), except as in LLPR-00076.

*Parent: HLPR-00017*

### LLPR-00078 Fail* in the fourth column for an environment limit
The fourth column of the test matrix must show `Fail*`, followed by the missing capabilities, for an HLFR that has a test shown with the `Fail*` of LLPR-00074, except as in LLPR-00076 and LLPR-00077.

*Parent: HLPR-00017*

### LLPR-00079 Environment Fail* counts as run
For LLPR-00061, a test shown with the `Fail*` of LLPR-00074 must count as run, also when the run on GitHub could not run it either.

Note: Each shard job (LLPR-00063) adds `--environment-limit` only when installing PyQt6 fails on its runner, with a justification that names the failed install, and the `tests` job carries it into the matrix. A test that runs and fails still fails the run. An environment `Fail*` is accepted into `develop` only: a pull request into `main` carries no `Fail*` (LLPR-00084).

*Parent: HLPR-00017*

### LLPR-00080 Environment Fail* counts as passed
For LLPR-00067, a test shown with the `Fail*` of LLPR-00074 must count as passed in a pull request into `develop`.

Note: This follows the owner's decision of 2026-11-03 that a justified `Fail*` is enough, limited on 2026-11-05 to `develop`: a pull request into `main` carries no `Fail*` (LLPR-00084). LLPR-00079 applies the same decision to the runs of LLPR-00061, including the run on GitHub.

*Parent: HLPR-00017*

### LLPR-00081 List of HLFRs not implemented yet
An HLFR whose implementation has not been done yet must be declared in `tests/not_implemented.txt`, on a line that holds its ID followed by the explanation.

Note: Lines that start with `#` are comments.

*Parent: HLPR-00017*

### LLPR-00082 Implemented HLFR leaves the list
An HLFR must be removed from `tests/not_implemented.txt` when its implementation is done.

*Parent: HLPR-00017*

### LLPR-00083 Not-implemented HLFR in a pull request into develop
In a pull request into `develop`, the test check of LLPR-00069 must pass an affected HLFR that has no test when the HLFR is listed in `tests/not_implemented.txt` (LLPR-00081).

*Parent: HLPR-00017*

### LLPR-00084 No Fail* into main
A pull request from `develop` to `main` must be merged only when the test matrix that CI builds on it shows no `Fail*` of either kind (LLPR-00074, LLPR-00077).

Note: Every functional requirement then has its implementation and every test has run (LLPR-00091, LLPR-00062). This follows the owner's decision of 2026-11-05. `tests/check_pr_ready.py` checks the matrix of the run, `tests/not_implemented.txt` and the Fail* section of the description.

*Parent: HLPR-00017*

### LLPR-00085 Fail* list at the top of the pull request
Every pull request into `develop` or `main` must start its description with a section headed `## Fail* (LLPR-00085)` that holds one entry for each missing capability of LLPR-00074 in the matrix that CI builds on it, with the number of tests it affects, and one entry for each HLFR of LLPR-00077, each entry with its justification, or the single entry `none` when there is no `Fail*`.

Note: The reviewer then sees every exception first. CI builds the matrix with PyQt6, so a normal pull request has the section with `- none`. `tests/build_test_matrix.py` prints the section, ready to paste. The `fail-star-section` CI job checks it against `tests/not_implemented.txt`, and the `tests` job against the matrix of its run, which alone knows an environment `Fail*`. This follows the owner's decision of 2026-11-05.

*Parent: HLPR-00017*

## HLPR-00012 Owner approves releases

### LLPR-00086 Human approval for main
Pull requests into `main` must be approved by humans.

*Parent: HLPR-00012*

## HLPR-00013 Version raised

### LLPR-00087 Version raised before a release
A pull request from `develop` to `main` must be merged only when the number in `src/version_counter` of its head is greater than the number in `src/version_counter` of `main`.

Note: The numbers are compared as decimal numbers, so `1.10` is greater than `1.09` and equal to `1.1`. A number that is equal or lower, or a file that can't be read or fails the rule of LLPR-00089, on either side, fails the `tests` check of the release pull request, which `tests/check_pr_ready.py` makes. The owner decided this on 2026-11-07 in #289.

*Parent: HLPR-00013*

### LLPR-00088 Version raised by each merge into develop
The branch of each pull request into `develop` must hold in `src/version_counter` the number of the latest commit of `develop` plus 0.001.

Note: The numbers are compared as decimal numbers, as in LLPR-00087. The implementer sets the number right before the handover to the reviewer (LLPR-00037), and again after each merge of `develop` into the branch, because the merge then conflicts on the file. A release carries the number that `develop` holds. `tests/check_pr_ready.py` checks it against the commit of `develop` that the pull request was opened against. The owner decided this on 2026-11-08 in #301.

*Parent: HLPR-00013*

### LLPR-00089 Version file test
The version file test must check that `src/version_counter` can be read as UTF-8 text and that its content, without the spaces and line breaks at its ends, is one or more digits, optionally followed by a dot and one or more digits.

Note: This is the version number of the app (COR-00022). For example, `1.0`, `1.01` and `2` pass, and `nan`, `inf`, `-1.0`, `1e3`, `1_0` and `2.3.1` fail. The test is `tests.test_version_file.VersionFileHealthTest`, which runs with the standard library only.

*Parent: HLPR-00013*

## HLPR-00014 Evidence of a release

### LLPR-00090 Issue list for develop to main
A pull request from `develop` to `main` must list all the issues that track the code changes since the last merge into `main`.

*Parent: HLPR-00014*

### LLPR-00091 Evidence for develop to main
A pull request from `develop` to `main` must show evidence that the code fulfils all the functional requirements.

Note: The evidence is the test matrix that CI builds on the release pull request and posts on it (LLPR-00070), with no `Fail*` (LLPR-00062, LLPR-00084).

*Parent: HLPR-00014*

## HLPR-00015 Requirement quality

### LLPR-00092 Requirements review before a pull request into develop
Before a pull request into `develop` is opened, the requirements review of the `requirement-validation` skill must be run on every requirement that its branch adds or modifies

Note: A branch that adds or changes no requirement has nothing to review, so its pull request has no result to show (LLPR-00093). The owner extended this from added to changed requirements on 2026-11-05.

*Parent: HLPR-00015*

### LLPR-00093 Requirements review result for a pull request into develop
A pull request into `develop` whose branch adds or changes a requirement must show the result of the requirements review of LLPR-00092.

Note: `tests/check_requirement_review.py` and its hook check that the section is there, under the heading "Requirement validation (LLPR-00092)".

*Parent: HLPR-00015*

### LLPR-00094 Requirement checks on every pull request
Every pull request into `develop` or `main` must run the requirements quality test (LLPR-00106) and the `requirement-validation-section` and `fail-star-section` checks, also when it skips the tests (LLPR-00066).

*Parent: HLPR-00015*

### LLPR-00095 Deleted requirement ID kept
When a requirement is deleted, its ID must stay in the file.

*Parent: HLPR-00015*

### LLPR-00096 Deleted requirement text
When a requirement is deleted, its title and text must be replaced by `DELETED`.

*Parent: HLPR-00015*

### LLPR-00097 Deleted IDs not reused
The ID of a deleted requirement must never be reused.

*Parent: HLPR-00015*

### LLPR-00098 Number of a new requirement
Each new requirement must get the number that is 1 more than the highest number among the IDs of its file, including the IDs of deleted requirements (LLPR-00095).

Note: The IDs aren't always in number order in the files, because a requirement is placed next to the ones it relates to, so the highest number isn't always that of the last requirement. When several requirements are added at once, each one gets the next number in turn. `tests/check_requirements.py` checks that the IDs of each prefix have no gaps.

*Parent: HLPR-00015*

### LLPR-00099 Functional requirement categories
Functional requirements must be divided into two categories: high-level functional requirements (HLFR) and low-level functional requirements (LLFR).

*Parent: HLPR-00015*

### LLPR-00100 LLFR ownership
Low-level functional requirements must be created and edited by agents during development.

*Parent: HLPR-00015*

### LLPR-00101 LLFR traceability
Every low-level functional requirement must be linked to at least one high-level functional requirement.

*Parent: HLPR-00015*

### LLPR-00102 HLFR children
Every high-level functional requirement must have at least one low-level functional requirement linked to it.

Note: `tests/check_requirements.py` tests it.

*Parent: HLPR-00015*

### LLPR-00103 One statement per requirement
Each requirement must state only one obligation, about only one thing.

Note: The word `must` therefore appears only once in the statement. A `Note:` line is not part of the statement, and deleted requirements are excluded.

*Parent: HLPR-00015*

### LLPR-00104 Clear requirements
Each requirement must be clear and unambiguous.

Note: A script can't tell this, so the requirements review of the `requirement-validation` skill and the reviewer of LLPR-00041 (LLPR-00044) check it.

*Parent: HLPR-00015*

### LLPR-00105 Positive statements in new requirements
Each requirement created after this requirement was added must state its obligation in positive form, without the words "must not".

*Parent: HLPR-00015*

### LLPR-00106 Requirements quality test
The quality of the requirements must be tested before every merge, in the same way as the functional requirements are tested.

Note: `tests/check_requirements.py` tests it and runs on every pull request.

*Parent: HLPR-00015*

### LLPR-00107 Requirements quality result on the pull request
The result of the requirements quality test (LLPR-00106) must be added to the pull request.

*Parent: HLPR-00015*

## HLPR-00016 English

### LLPR-00108 Language of the requirements
All the requirements must be written in English.

*Parent: HLPR-00016*

### LLPR-00109 Language of issues and pull requests
All GitHub issues and pull requests must be written in English.

*Parent: HLPR-00016*

### LLPR-00110 Language of Markdown files
All the Markdown (`.md`) files in the repository must be written in English.

*Parent: HLPR-00016*
