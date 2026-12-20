# Low-Level Process Requirements

Prefix: `LLPR`. Format rules: see [README.md](README.md).
These are the specific rules of the process of collaboration: they say how the process works. They are grouped by their parent in [high_level_process_requirements.md](high_level_process_requirements.md). They were copied from `materodr/pitangas_plot` on 2026-12-19 as PCR requirements; the dates and issue numbers in their notes are those of that repository.

## HLPR-00001 Branches

### LLPR-00001 Repository host
The project must be kept in a GitHub repository.

*Parent: HLPR-00001*

### LLPR-00002 Branch types and names
The repository must use only these branches: the permanent `main` and `develop`, and `feature/<issue number>-<name>` or `fix/<issue number>-<name>` branches, each for its issue.

*Parent: HLPR-00001*

### LLPR-00003 Branch kept up to date with develop
Each feature or fix branch must start from the latest `develop` and take in every new commit of `develop` during the work, so that it contains the latest `develop` when its pull request opens.

*Parent: HLPR-00001*

### LLPR-00004 Worktrees
Worktrees must be used to give each agent a separate environment.

*Parent: HLPR-00001*

## HLPR-00002 Tracked work

### LLPR-00005 Issue before work
Before work on a fix or feature starts, a GitHub issue created from the Fix or Feature template must track it.

*Parent: HLPR-00002*

### LLPR-00006 Issue contents
An issue must contain, for a fix: the bug, its severity, the steps to reproduce it, the solution, how it was tested and the evidence; for a feature: its description, why the app needs it, its urgency, how it was done, the tests used and the evidence.

*Parent: HLPR-00002*

### LLPR-00007 Bugs found during work
A bug found during the work must be fixed under the same issue when it is correlated with that work, and under a new issue otherwise.

*Parent: HLPR-00002*

### LLPR-00008 Pull request preconditions
A pull request must only be merged if its issue has all the information required by LLPR-00006.

*Parent: HLPR-00002*

### LLPR-00009 Issue closed by the pull request
The description of a pull request into `develop` must name its issue in a line `Closes #<issue number>`.

*Parent: HLPR-00002*

## HLPR-00003 Order of work

### LLPR-00010 Severity and urgency levels
The severity of a fix and the urgency of a feature must each be classified as low, medium or high.

*Parent: HLPR-00003*

### LLPR-00011 Work priority
Work must be prioritised by the severity of fixes and the urgency of features, with a high-severity fix before a high-urgency feature.

*Parent: HLPR-00003*

## HLPR-00004 The owner decides

### LLPR-00012 Approval of requirement texts
Each HLFR, HLPR, LLPR or COR text that is created or changed must have the owner's explicit approval before it is written.

Note: The approval is the owner's explicit approval of the text, given before the text is written. The requirement validation section of the pull request states it (LLPR-00016).

Note: The owner decided this on 2026-11-05, with the reviewer merging into `develop` the pull requests that change requirements (LLPR-00030).

*Parent: HLPR-00004*

### LLPR-00013 Edge cases in owner questions
When an agent asks the owner to decide a rule, it must list, in the same question, the neighbouring cases that the decision also settles.

Note: For example, a question about what a click over one kind of object does also names clicks over name labels and double-clicks on that object.

*Parent: HLPR-00004*

### LLPR-00014 Questions gathered for one push
When questions about the app's behaviour come up while a pull request is open, the agent must send them to the owner together, so that his answers go into one push.

*Parent: HLPR-00004*

### LLPR-00015 Questions and answers recorded
The implementer must record each batch of its questions, with their neighbouring cases (LLPR-00013), the owner's answers and the date, in the "Questions and answers" section of the issue of the change.

Note: The Feature and Fix issue templates have this section. The reviewer reads it there (LLPR-00026). The owner chose this place on 2026-11-05.

*Parent: HLPR-00004*

### LLPR-00016 Approval stated in the pull request
The requirement validation section of a pull request into `develop` (LLPR-00047) must state the owner's approval of each HLFR, HLPR, LLPR or COR requirement that its branch creates or changes (LLPR-00012).

Note: A pull request into `develop` whose branch adds or changes any requirement has that section (LLPR-00047). An LLFR needs no approval line (LLPR-00052). Into `develop`, `tests/check_requirement_review.py` checks that the section mentions an approval when an HLFR, HLPR, LLPR or COR requirement changed; it can't check the approval itself.

*Parent: HLPR-00004*

## HLPR-00005 Implementation work

### LLPR-00017 Implementer loop
The implementer must repeat its loop of questions, requirement revision, code and tests, sending the questions of each round to the owner in one batch, until it has no more questions and is satisfied with the implementation.

Note: The owner described this loop on 2026-11-05. The tests of each round are those of LLPR-00021.

*Parent: HLPR-00005*

### LLPR-00018 Requirement check in the loop
In each round of the loop of LLPR-00017 that changes a requirement, the implementer must run `tests/check_requirements.py` until it shows 0 problems.

*Parent: HLPR-00005*

### LLPR-00019 Test that reproduces the bug
For a fix, the implementer must add a test that reproduces the bug, which fails on the code before the fix and passes on the fixed code.

*Parent: HLPR-00005*

### LLPR-00020 Handover to the reviewer
The implementer must hand the branch to the reviewer of LLPR-00026 only when it has no more questions, is satisfied with the implementation (LLPR-00017) and the branch contains the latest commit of `develop`.

Note: The implementer merges `develop` into the branch right before the handover when it is behind (LLPR-00003).

*Parent: HLPR-00005*

### LLPR-00021 Local tests before the handover
Before each handover, the implementer must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request (LLPR-00033). For example, `python -m unittest tests.test_x tests.test_y`, or `python tests/build_test_matrix.py` for the whole suite. Where PyQt6 can't be installed, the tests that need it are skipped locally, and CI runs them. The owner refined this on 2026-11-05, and tied it to the handover on 2026-11-09 (LLPR-00023).

*Parent: HLPR-00005*

### LLPR-00022 Flow document kept up to date
When a step of [feature_fix_flow.md](../process/feature_fix_flow.md) changes, the same branch must update that document, its image `feature_fix_flow.png`, the image's source `feature_fix_flow.svg` and the script `make_feature_fix_flow.py` so that they show the same steps as the process requirements.

Note: The script writes the SVG, and the PNG is a render of the SVG at twice its size.

*Parent: HLPR-00005*

## HLPR-00006 Independent review

### LLPR-00023 Push and pull request after the green light
The reviewer must push the branch and open the pull request only after its green light, which it gives only with no findings left and the branch up to date with `develop`.

Note: Until then, the implementer and the reviewer work on the same local branch, each in its own worktree on the same machine, through their loops (LLPR-00017, LLPR-00029); the handover (LLPR-00020) is local. Work lost before the push is accepted. When the work goes back to the implementer after CI or after `develop` moved (LLPR-00029), the next push again waits for a new green light. The owner decided this on 2026-11-09 in #352.

Note: CI then runs the whole suite once on the pull request.

*Parent: HLPR-00006*

### LLPR-00024 Green light recorded
The reviewer of LLPR-00026 must record its green light in the description of the pull request, as a line `Green light: <commit SHA>` with the full SHA of the head commit that it approved.

Note: When a new green light is given after a rejection, the reviewer adds a new line below the earlier ones (LLPR-00025).

*Parent: HLPR-00006*

### LLPR-00025 Green light check
The `green-light` CI check must fail a pull request into `develop` whose head commit isn't the SHA of the last `Green light:` line of its description.

Note: `tests/check_pr_ready.py --green-light` makes the check. It runs again on every push and every edit of the description.

*Parent: HLPR-00006*

### LLPR-00026 Independent review before the pull request
Before a pull request into `develop` is opened, an agent other than its implementer must review the branch's code, requirements and tests. The review includes the issue's questions and answers, the judgement pass of the `requirement-validation` skill on changed requirements and, for a fix, a check that the bug test fails before the fix and passes after it.

Note: The owner agreed this flow on 2026-11-05 and refined it the same day. The owner merges a release (LLPR-00058).

Note: The judgement pass checks that each requirement talks about only one thing and is clear and unambiguous (LLPR-00053).

*Parent: HLPR-00006*

### LLPR-00027 Reviewer's files and tests
The reviewer must change only files under `tests/`, with tests that focus on the problem that the branch tackles.

Note: The reviewer adds tests of its own when it deems them useful, besides the implementer's.

Note: The code under `src/` stays the implementer's work.

*Parent: HLPR-00006*

### LLPR-00028 Local tests before the green light
Before its green light, the reviewer must run locally the tests that it deems necessary for the change.

Note: This isn't necessarily the whole suite: CI runs every test once on the pull request.

*Parent: HLPR-00006*

### LLPR-00029 Work sent back to the implementer
The work must go back to the implementer's loop when the reviewer has findings, when CI fails, when a commit lands after the green light, or when `develop` moves before the merge; the reviewer then checks only the changes.

Note: The `green-light` check fails such a pull request (LLPR-00025), and the commit cancels the CI run of the earlier commit (LLPR-00054).

Note: This covers the review, the CI run and the wait for the merge. A merge of `develop` after the green light fails the `green-light` check until a new green light (LLPR-00025). The ruleset of `develop` also asks for an up-to-date branch.

*Parent: HLPR-00006*

### LLPR-00030 Merge by the reviewer
When the CI checks of the pull request pass, with no `Fail*` other than those declared in its Fail* section (LLPR-00046), the reviewer of LLPR-00026 must merge it into `develop` with no further review.

Note: A declared `Fail*` is accepted into `develop` only (LLPR-00045).

*Parent: HLPR-00006*

### LLPR-00031 Owner told of the merge
After it merges a pull request into `develop`, the reviewer of LLPR-00026 must tell the owner, with the link of the pull request.

*Parent: HLPR-00006*

### LLPR-00032 Branch frozen after the handover
After the handover, the branch must change only through the reviewer's tests under `tests/`, and not at all after the green light, until the work goes back or is merged.

Note: The implementer works on the branch again only in its loop (LLPR-00017), after a rejection.

*Parent: HLPR-00006*

## HLPR-00007 Tests pass before a merge

### LLPR-00033 Tests run by a pull request
A pull request must run every test, except a pull request into `develop` whose branch changes no file under `src/` (other than `src/version_counter`), `tests/`, `bin/` or `.github/workflows/`, no build script (`build_executable.py`, `rebuild_and_launch.py`, `package_release.py`), no `requirements*.txt` file and no HLFR or LLFR file, which skips them.

Note: An environment `Fail*` counts as run only into `develop` (LLPR-00042), so a release pull request whose run had one fails (LLPR-00045).

Note: The branch is compared with its base branch. A renamed file counts with its old and its new path, and a deleted file counts too. In the `changes` job of the Tests workflow, `tests/ci_changed_files.py` makes the decision for every shard, and only an explicit decision to skip skips. This follows the owner's decisions of 2026-11-05; the owner added `package_release.py` on 2026-11-08 in #317.

Note: For example, a branch that changes only the COR, HLPR or LLPR requirements, `docs/requirements/README.md`, `CLAUDE.md` or the skills in `.claude/skills/`. The `tests` job then runs no test and still reports success, so that the required check doesn't block the merge. It still checks PEP 8 and runs the checks of `tests/check_pr_ready.py` that need no test run.

*Parent: HLPR-00007*

### LLPR-00034 Parallel test shards
The Tests workflow must run each test in exactly one of its parallel shard jobs, and its `tests` check fails when a shard job fails or is cancelled or a test ran in no shard or in more than one.

Note: The shards are balanced by the expected time of each test file, read from `tests/ci_test_durations.json`. The `tests` job collects the results of every shard and builds the one test matrix of the run. The owner decided this on 2026-11-06.

Note: `tests` is the check that the rulesets require. GitHub names matrix jobs `<name> (<value>)`, so the shard jobs have other names, and `tests` runs also when a shard fails, because a skipped job counts as a success.

*Parent: HLPR-00007*

### LLPR-00035 Tests passed before a merge
A pull request into `develop` or `main` must be merged only when every test of its CI run (LLPR-00033) has passed, except as in LLPR-00042 and LLPR-00033.

*Parent: HLPR-00007*

## HLPR-00008 Tests for every functional requirement

### LLPR-00036 Test coverage
Agents must write tests that robustly cover every aspect of the high-level functional requirements.

*Parent: HLPR-00008*

### LLPR-00037 Affected requirements without tests
The test check of a pull request must fail when a high-level functional requirement that its branch affects has no test, except as in LLPR-00044.

Note: A branch affects an HLFR when it changes the text of the HLFR or of a child LLFR, or a function in `src` that names a child LLFR. For a pull request into `main`, these are the changes since the last merge into `main`.

*Parent: HLPR-00008*

## HLPR-00009 Visible results

### LLPR-00038 Test matrix of a release
The test matrix of each release must be kept complete in the comments that CI posts on its release pull request.

Note: The `tests` job posts the matrix of each run on the pull request and updates it on every new run, so after the merge it holds the matrix of the last run, on which the release was merged. GitHub keeps comments with no time limit. A matrix longer than one comment is split across several comments, so none of it is cut. Between releases, the matrix posted on each pull request is the record of that change. The owner decided this on 2026-12-19.

*Parent: HLPR-00009*

### LLPR-00039 Test matrix columns
The test matrix must have four columns: the HLFRs; their LLFRs; their tests with the last run status of each; and the result of the HLFR, "pass" when all its tests passed and "fail" when one failed.

Note: Besides "pass", the fourth column can show "fail", a `Fail*` (LLPR-00041, LLPR-00040), or "no tests" and "not run" as `tests/build_test_matrix.py` explains.

*Parent: HLPR-00009*

## HLPR-00010 Declared exceptions

### LLPR-00040 Fail* for an environment limit
A test that couldn't run because the environment lacked a capability must show `Fail*` with the missing capability in column 3 of the test matrix, and its HLFR likewise in column 4, unless one of the HLFR's tests failed or the HLFR is listed in `tests/not_implemented.txt`.

Note: For example, PyQt6 can't be installed in the cloud workspace. `python tests/build_test_matrix.py --environment-limit` writes these cells. A test that runs and fails, locally or on GitHub, is a failed test, not a `Fail*`.

*Parent: HLPR-00010*

### LLPR-00041 Fail* for an HLFR not implemented yet
The fourth column of the test matrix must show `Fail*`, followed by the explanation that the implementation has not been done yet, for each HLFR listed in `tests/not_implemented.txt` (LLPR-00043), except as in LLPR-00039.

*Parent: HLPR-00010*

### LLPR-00042 Environment Fail* counts as run and passed
In a pull request into `develop`, a test with the `Fail*` of LLPR-00040 must count as run and as passed, also when the run on GitHub could not run it either.

Note: Each shard job (LLPR-00034) adds `--environment-limit` only when installing PyQt6 fails on its runner, with a justification that names the failed install, and the `tests` job carries it into the matrix. A test that runs and fails still fails the run. An environment `Fail*` is accepted into `develop` only: a pull request into `main` carries no `Fail*` (LLPR-00045).

Note: This follows the owner's decision of 2026-11-03 that a justified `Fail*` is enough, limited on 2026-11-05 to `develop`: a pull request into `main` carries no `Fail*` (LLPR-00045).

*Parent: HLPR-00010*

### LLPR-00043 List of HLFRs not implemented yet
`tests/not_implemented.txt` must list, each on a line with its ID followed by its explanation, exactly the HLFRs whose implementation isn't done yet.

Note: Lines that start with `#` are comments.

*Parent: HLPR-00010*

### LLPR-00044 Not-implemented HLFR in a pull request into develop
In a pull request into `develop`, the test check of LLPR-00037 must pass an affected HLFR that has no test when the HLFR is listed in `tests/not_implemented.txt` (LLPR-00043).

*Parent: HLPR-00010*

### LLPR-00045 No Fail* into main
A pull request from `develop` to `main` must be merged only when the test matrix that CI builds on it shows no `Fail*` of either kind (LLPR-00040, LLPR-00041).

Note: Every functional requirement then has its implementation and every test has run (LLPR-00060, LLPR-00033). This follows the owner's decision of 2026-11-05. `tests/check_pr_ready.py` checks the matrix of the run, `tests/not_implemented.txt` and the Fail* section of the description.

*Parent: HLPR-00010*

### LLPR-00046 Fail* list at the top of the pull request
Every pull request into `develop` or `main` must start its description with a section headed `## Fail* (LLPR-00046)` that holds one entry for each missing capability of LLPR-00040 in the matrix that CI builds on it, with the number of tests it affects, and one entry for each HLFR of LLPR-00041, each entry with its justification, or the single entry `none` when there is no `Fail*`.

Note: The reviewer then sees every exception first. CI builds the matrix with PyQt6, so a normal pull request has the section with `- none`. `tests/build_test_matrix.py` prints the section, ready to paste. The `fail-star-section` CI job checks it against `tests/not_implemented.txt`, and the `tests` job against the matrix of its run, which alone knows an environment `Fail*`. This follows the owner's decision of 2026-11-05.

*Parent: HLPR-00010*

## HLPR-00011 Requirement quality

### LLPR-00047 Requirements review for a pull request into develop
A pull request into `develop` whose branch adds or changes requirements must show the result of the requirements review of the `requirement-validation` skill on each of them, run before the pull request is opened.

Note: A branch that adds or changes no requirement has nothing to review, so its pull request has no result to show. The owner extended this from added to changed requirements on 2026-11-05.

Note: `tests/check_requirement_review.py` and its hook check that the section is there, under the heading "Requirement validation (LLPR-00047)".

*Parent: HLPR-00011*

### LLPR-00048 Requirement checks on every pull request
Every pull request into `develop` or `main` must run the requirements quality test (`tests/check_requirements.py`), which posts its result on the pull request, and the `requirement-validation-section` and `fail-star-section` checks, also when it skips the tests.

Note: `tests/check_requirements.py` tests it and runs on every pull request.

*Parent: HLPR-00011*

### LLPR-00049 Deleted requirements
A deleted requirement must keep its ID, which is never reused, with its title and text replaced by `DELETED`.

*Parent: HLPR-00011*

### LLPR-00050 Number of a new requirement
Each new requirement must get the number that is 1 more than the highest number among the IDs of its file, including the IDs of deleted requirements (LLPR-00049).

Note: The IDs aren't always in number order in the files, because a requirement is placed next to the ones it relates to, so the highest number isn't always that of the last requirement. When several requirements are added at once, each one gets the next number in turn. `tests/check_requirements.py` checks that the IDs of each prefix have no gaps.

*Parent: HLPR-00011*

### LLPR-00051 Functional requirement structure
Functional requirements must be split into HLFRs and LLFRs, each LLFR linked to at least one HLFR and each HLFR to at least one LLFR.

Note: `tests/check_requirements.py` tests it.

*Parent: HLPR-00011*

### LLPR-00052 LLFR ownership
Low-level functional requirements must be created and edited by agents during development.

*Parent: HLPR-00011*

### LLPR-00053 Requirement statements
Each requirement must state one clear obligation about one thing, and a requirement created after this rule was added in positive form, without "must not".

Note: The word `must` therefore appears only once in the statement. A `Note:` line is not part of the statement, and deleted requirements are excluded.

Note: A script can't tell this, so the requirements review of the `requirement-validation` skill and the reviewer of LLPR-00026 check it.

*Parent: HLPR-00011*

## HLPR-00012 Stable permanent branches

### LLPR-00054 CI stopped by a new commit
When a commit is added to the branch of a pull request, CI must cancel every job of the Tests workflow run of the earlier commit.

Note: The `tests` workflow has a `concurrency` group per pull request with `cancel-in-progress: true`, which covers the `changes` job, every shard job and the `tests` job.

*Parent: HLPR-00012*

## HLPR-00013 Version raised

### LLPR-00055 Version raised before a release
A pull request from `develop` to `main` must be merged only when the number in `src/version_counter` of its head is greater than the number in `src/version_counter` of `main`.

Note: The numbers are compared as decimal numbers, so `1.10` is greater than `1.09` and equal to `1.1`. A number that is equal or lower, or a file that can't be read or fails the rule of LLPR-00057, on either side, fails the `tests` check of the release pull request, which `tests/check_pr_ready.py` makes. The owner decided this on 2026-11-07 in #289.

*Parent: HLPR-00013*

### LLPR-00056 Version raised by each merge into develop
The branch of each pull request into `develop` must hold in `src/version_counter` the number of the latest commit of `develop` plus 0.001.

Note: The numbers are compared as decimal numbers, as in LLPR-00055. The implementer sets the number right before the handover to the reviewer (LLPR-00020), and again after each merge of `develop` into the branch, because the merge then conflicts on the file. A release carries the number that `develop` holds. `tests/check_pr_ready.py` checks it against the commit of `develop` that the pull request was opened against. The owner decided this on 2026-11-08 in #301.

*Parent: HLPR-00013*

### LLPR-00057 Version file test
The version file test must check that `src/version_counter` can be read as UTF-8 text and that its content, without the spaces and line breaks at its ends, is one or more digits, optionally followed by a dot and one or more digits.

Note: This is the version number of the app (COR-00022). For example, `1.0`, `1.01` and `2` pass, and `nan`, `inf`, `-1.0`, `1e3`, `1_0` and `2.3.1` fail. The test is `tests.test_version_file.VersionFileHealthTest`, which runs with the standard library only.

*Parent: HLPR-00013*

## HLPR-00014 Owner approves pull requests into main

### LLPR-00058 Human approval for main
Pull requests into `main` must be approved by humans.

*Parent: HLPR-00014*

## HLPR-00015 Evidence on a pull request into main

### LLPR-00059 Issue list for develop to main
A pull request from `develop` to `main` must list all the issues that track the code changes since the last merge into `main`.

*Parent: HLPR-00015*

### LLPR-00060 Evidence for develop to main
A pull request from `develop` to `main` must show evidence that the code fulfils all the functional requirements.

Note: The evidence is the test matrix that CI builds on the release pull request and posts on it (LLPR-00038), with no `Fail*` (LLPR-00033, LLPR-00045).

*Parent: HLPR-00015*

## HLPR-00016 English

### LLPR-00061 Language of the project texts
Every requirement, GitHub issue, pull request and Markdown file of the project must be written in English.

*Parent: HLPR-00016*
