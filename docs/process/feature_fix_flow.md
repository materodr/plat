# From a feature or fix issue to the merge into develop

This document shows the process that every feature and every fix follows, from its GitHub issue to its merge into `develop` (HLPR-00005), and then the release steps. Each step names the requirements of [high_level_process_requirements.md](../requirements/high_level_process_requirements.md) (HLPR) and [low_level_process_requirements.md](../requirements/low_level_process_requirements.md) (LLPR) that state it. The owner approved this flow on 2026-11-05.

![The feature and fix flow](feature_fix_flow.png)

The image is drawn from [feature_fix_flow.svg](feature_fix_flow.svg), which [make_feature_fix_flow.py](make_feature_fix_flow.py) writes. To regenerate them after a step changes (LLPR-00022):

1. edit the tables at the top of `make_feature_fix_flow.py` and run `python docs/process/make_feature_fix_flow.py`, which writes `feature_fix_flow.svg`;
2. render `feature_fix_flow.png` from the SVG at twice its size, for example with `rsvg-convert -z 2 feature_fix_flow.svg -o feature_fix_flow.png`, or with a headless Chromium screenshot of the SVG at a device scale factor of 2.

A fix follows the same steps as a feature. It differs only where a step says "Fix".

## The steps

| Step | What happens | Requirements |
|---|---|---|
| 1 | A Feature or Fix issue is created from its template. Fix: the issue holds the bug description, the severity and the steps to reproduce. | LLPR-00005, LLPR-00006, LLPR-00010 |
| 2 | The owner approves the HLFR, HLPR, LLPR and COR texts, if the change creates or changes any, explicitly in the conversation with the coordinator before they are written, with the neighbouring cases listed. Fix: only when such a requirement changes. | LLPR-00012, LLPR-00013 |
| 3 | The implementer creates the branch `feature/<n>-…` or `fix/<n>-…` from the latest `develop`, in its own worktree. | LLPR-00002, LLPR-00003, LLPR-00004 |
| 4 | **First question batch:** before any code or test, the implementer sends the owner every question it has, in one batch, and records it, with the answers and the date, in the issue's "Questions and answers" section. This is the first round of the loop. | LLPR-00017, LLPR-00013, LLPR-00015 |
| 5 | **The implementer's loop** (no pull request, no CI): | LLPR-00017 |
| 5a | Requirement revision: LLFRs are written or changed, and `tests/check_requirements.py` shows 0 problems. | LLPR-00052, LLPR-00051, LLPR-00018, LLPR-00048 |
| 5b | Code. | LLPR-00017, COR rules |
| 5c | The tests the implementer deems necessary are written and run before each handover; the implementer commits locally and never pushes. Fix: a test that reproduces the bug, which fails before the fix and passes after it. | LLPR-00036, LLPR-00021, LLPR-00023; Fix: LLPR-00019 |
| 5d | The branch is up to date with `develop`; if it isn't, the implementer brings `develop` in. | LLPR-00003 |
| 5e | New questions go to the owner in one batch, recorded in the issue, and the loop starts again at 5a. | LLPR-00017, LLPR-00014, LLPR-00015 |
| 6 | **Handover** to the reviewer only with no open question, a satisfied implementer and an up-to-date branch whose `src/version_counter` holds the number of `develop` plus 0.001. The handover is local: the implementer gives the reviewer the local branch and its head SHA, with no push, and the reviewer works on the same local branch from its own worktree. From then on the implementer changes nothing on the branch. | LLPR-00020, LLPR-00017, LLPR-00032, LLPR-00056, LLPR-00023 |
| 7 | The reviewer analyses the code, the requirements (with the judgement pass of the `requirement-validation` skill when requirements are new or changed), the tests and the issue's Q&A. Fix: it checks the bug-reproducing test. | LLPR-00026 |
| 8 | The reviewer adds its own tests, changing only files under `tests/`. | LLPR-00027, LLPR-00032 |
| 9 | The reviewer runs the tests it deems necessary. | LLPR-00028 |
| 10 | Findings: the reviewer rejects the work, which goes back to 5a; after the fixes, it checks only the changes. | LLPR-00029 |
| 11 | `develop` moved during the review: the branch is outdated, and the work goes back to the implementer. | LLPR-00029 |
| 12 | **Green light** only with no findings left and an up-to-date branch. From then on nobody changes the branch, the reviewer included. | LLPR-00023, LLPR-00032, LLPR-00024 |
| 13 | The reviewer pushes the branch, once, and opens the pull request into `develop`; this is the first push of the branch. Its description starts with the Fail* section (or `- none`), has the requirement validation when requirements are added or changed, with the owner's approval of each HLFR, HLPR, LLPR or COR text, the line `Closes #<n>` and the line `Green light: <SHA>` (the last such line counts). | LLPR-00023, LLPR-00003, LLPR-00046, LLPR-00047, LLPR-00016, LLPR-00009, LLPR-00024, LLPR-00025 |
| 14 | CI runs the whole suite once, split across parallel shard jobs that the `tests` check collects, and the requirement checks. A pull request that changes no code and no functional requirement skips the suite, and still runs the requirement and PEP 8 checks. CI runs only on pull requests: a merge into `develop` or `main` starts no run. | LLPR-00033, LLPR-00034, LLPR-00048, LLPR-00037 |
| 15 | A commit after the green light, also after CI has started: CI stops, the `green-light` check fails, and the work goes back to the implementer. | LLPR-00029, LLPR-00054, LLPR-00025 |
| 16 | `develop` moved during CI or before the merge: the branch is outdated, and the work goes back to the implementer. | LLPR-00029 |
| 17 | CI fails: the work goes back to the implementer, and the reviewer checks only the fix; the next push waits for a new green light. | LLPR-00029, LLPR-00035, LLPR-00023 |
| 18 | The issue's remaining sections are filled in. Feature: How the implementation was done, Tests used, Evidence. Fix: Solution, How the solution was tested, Evidence. | LLPR-00008, LLPR-00006 |
| 19 | The reviewer merges into `develop` when CI passed, or showed only the Fail* entries declared in the Fail* section, with no further review. | LLPR-00030, LLPR-00026, LLPR-00035, LLPR-00042 |
| 20 | The owner is told, with the link of the pull request. | LLPR-00031 |

## The release steps

| Step | What happens | Requirements |
|---|---|---|
| R1 | The release carries the version number that `develop` holds, which every merge into `develop` has raised by 0.001. It needs no requirement validation of its own: each requirement was validated on its way into `develop`. | LLPR-00056, LLPR-00047 |
| R2 | The release pull request from `develop` into `main`: it runs every test and shows zero Fail* of any kind, the list of issues and the evidence. Its `tests` check fails unless `develop` holds a greater version number than `main`. The matrix that CI posts on it, split across several comments when it is long, is the record of the release. | LLPR-00033, LLPR-00045, LLPR-00059, LLPR-00060, LLPR-00055, LLPR-00038 |
| R3 | The owner approves and merges it. | LLPR-00058 |
