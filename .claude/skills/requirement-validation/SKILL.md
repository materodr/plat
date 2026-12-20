---
name: "requirement-validation"
description: "Check, validate and correct the plat requirements so each states one obligation about one thing. Required before every PR into develop whose branch adds or changes requirements (LLPR-00092)."
---

# Requirement validation (plat)

This skill checks, validates by independent review, and corrects the requirements in `docs/requirements/` of materodr/plat, without changing their meaning.

**When to run it**
- **Before every pull request into `develop` whose branch adds or changes requirements** (LLPR-00092). The scope is the requirements that the branch adds or changes, and the PR must show the result (LLPR-00093).
- Whenever the owner asks for a requirements quality check, or the `requirements-quality` CI job fails.

**Owner's ground rules (never break them)**
1. Corrections change requirement text, references, test tags and comments only. No code in `src/` changes, and nothing the app does changes.
2. **The meaning must not change.** The corrected set must say exactly what the old set said:
   - no obligation added, dropped, weakened or strengthened;
   - the same triggers, conditions, values, texts and exceptions.
   Keep an ambiguity rather than guess.
3. The tests must pass.
4. Any new or changed HLFR, HLPR, LLPR or COR text needs the owner's **explicit** approval, given in the conversation with the coordinator **before the text is written** (LLPR-00029, LLPR-00030, LLPR-00031). The PR's requirement validation section states that approval (LLPR-00032). LLFRs are the agents' work (LLPR-00100).
5. A requirement-fix PR follows the flow of `docs/process/feature_fix_flow.md` like any fix (HLPR-00006): the independent reviewer merges it into `develop` once CI passes (LLPR-00051), and the owner is told with the link (LLPR-00052). Agents never merge into `main` (LLPR-00086).

---

## Step 1. Scope
- **Owner-requested full check:** all active requirements.
- **Before a PR into develop:**
  ```bash
  git fetch origin develop
  git diff origin/develop...HEAD -- docs/requirements/
  ```
  Collect every ID that the branch adds, plus every ID whose heading or body changed (LLPR-00092). A release into `main` needs no run of its own: each requirement is validated here, on its way into `develop`.

## Step 2. Automatic check
Run `python tests/check_requirements.py`. It checks:
- IDs: valid, unique, no gaps (LLPR-00097, LLPR-00098).
- References: every ID named exists, and no active requirement names a deleted one.
- Parent links: each active LLFR names existing HLFRs (LLPR-00101).
- HLFR children: each active HLFR has a child LLFR (LLPR-00102).
- One must: "must" exactly once in the statement (LLPR-00103). Note and Parent lines are excluded, and a quoted mention such as "must not" is ignored.
- Positive statement: requirements with an ID above `LAST_ID_BEFORE_POSITIVE_RULE_DICT` must not use "must not" (LLPR-00105).

Record the result line, for example "Result: pass, 0 problems in N active requirements".

## Step 3. Judgement pass (the script can't do this)
Read every requirement in scope; don't rely on the script alone. Flag the following.

**a. More than one thing, even with one "must".**

Split when obligations can each be met or failed on their own:
- joined by "and", "or", commas or "also": "show the box and keep the file open", "let the user choose a color and draw the item in it";
- one condition with two outcomes: "do X when P, and Y when Q", "zoom in forward, out backward";
- an obligation plus an exception that can stand alone as a second rule.

Keep as ONE thing:
- a list that defines a single thing: file content, menu order, a table of texts, icon parts, the allowed values of one setting, the list of undoable actions;
- one action with a compound object always checked together: "show the x and y values";
- qualifiers of the same obligation: where, when, colour, format;
- simple HLFR-level pairs that are one feature: "zoom in and out", "show and hide the grid".

When in doubt, don't split: over-splitting hurts readability.

**b. Obligations hidden in a `Note:` line.** Look for "must", "has to", "shall", "needs to" and "is required". A note is guidance, so an obligation there is ambiguous. **Never decide alone.** For each one, show the owner the full requirement and ask whether to:
- make the note a separate requirement;
- keep it as a note, reworded without "must";
- rewrite the requirement.

**c. "must not".** LLPR-00105 requires positive form for requirements created after it was added. For older requirements that change, the reviewer checks it. Existing "must not" requirements stay unless the owner says otherwise.

**d. Not clear or ambiguous (LLPR-00104).** Flag a requirement that two careful readers could understand differently, for example:
- a word with no measure, such as "quickly", "easy to read" or "small", where a test needs a limit;
- a pronoun or a "that" whose target isn't certain;
- a trigger, condition or exception that leaves a case undecided;
- a term used with two meanings, or two terms for one thing.

**Never decide alone what it means.** Show the owner the full requirement and ask. The ground rule of keeping an ambiguity applies to corrections that split a requirement; it doesn't excuse leaving one unreported here.

**e. Other defects worth reporting:**
- a requirement that reads stronger than intended, for example "must find a signal even when…", which implies a search is never empty;
- an obligation placed on the user instead of the app ("the user must…");
- stale wording such as "today" or "currently";
- a wrong or missing reference or parent.

## Step 4. Correction, through a Fix issue and the flow
Corrections follow the flow of `docs/process/feature_fix_flow.md` (HLPR-00006): this step is the implementer's loop (steps 3 to 6 of the flow), and step 5 below is the review before any PR (steps 7 to 12). No PR is opened and no CI runs before the reviewer's green light (LLPR-00050).

1. **Issue and branch:**
   - Open a Fix issue with the template sections (Bug description, Severity, Steps to reproduce, Solution, How the solution was tested, Evidence), through REST (`gh api repos/materodr/plat/issues ...`). GraphQL is blocked.
   - Create the branch `fix/<issue>-<short-name>` from the latest `develop`, in its own worktree (LLPR-00020).
   - Get the owner's explicit approval of every HLFR, HLPR, LLPR or COR text before writing it (ground rule 4), and record the questions and his answers in the issue's "Questions and answers" section (LLPR-00028).
2. **Splitting:**
   - The original ID keeps the main obligation. Adjust its title if it now covers less.
   - Each other obligation gets a new requirement placed directly after the original. Its ID is the next free number of the prefix (LLPR-00095). Never reuse or renumber an ID.
   - Each new part restates its trigger or condition and stands alone, for example "When the user chooses \"FFT\" and fewer than 8 samples…".
   - **If a later sentence of the original limited an earlier one, the earlier part must now say "except as in <new ID>".** Missing this was the most common review finding.
   - Don't hide obligations in "must: (1)… (2)…" lists, in "must A and must B" chains, or in notes.
   - Write reported speech without "must": "say that the signal has to increase".
   - **LLFR parents:** copy the original's `*Parent: …*` line. Drop a parent only when it clearly doesn't fit the part, and keep at least one.
   - **New HLFRs:** each one needs at least one child LLFR whose content refines it.
   - **Notes** stay with the part they explain. Copy a note only when it explains both parts.
   - **Positive form:** new requirements use it (LLPR-00105).
3. **References:**
   - Grep every split ID in the four requirement files, `docs/requirements/README.md`, `CLAUDE.md`, `.github/workflows/`, the comments in `tests/` and `.gitignore`.
   - Update the references that mean a part that moved, or the whole old requirement; in that case, name all the parts.
   - Comments in `src/` may keep the original ID, because that ID still exists.
4. **Test tags:** for each new ID, add it to the `@covers(...)` of the existing tests that check that part.
   - Read the test body; don't blindly copy every tag of the original.
   - Never change test logic.
   - List the parts that no test checks.
5. **Run the checks:**
   - `python tests/check_requirements.py` until it shows 0 problems (LLPR-00035);
   - the local tests you deem necessary (LLPR-00033), for example `tests.test_check_requirements` and the test files whose tags changed;
   - `pycodestyle src tests`.

   PyQt6 may not install locally (the proxy blocks pypi), so CI runs the GUI tests once on the PR.
6. **Handover:** when you have no more questions, are satisfied and the branch contains the latest `develop`, hand it to the reviewer of step 5 (LLPR-00037). From then on, you change nothing on the branch (LLPR-00054).

### Large batches (dozens of requirements)
- **Regions:** split the work into regions:
  - COR, HLPR, LLPR, HLFR and the LLFR General section;
  - Top panel;
  - Signal list panel;
  - Plot panel, part 1 and part 2.

  Each region gets one writer agent with its own worktree and branch `fix/<n>-split-<region>`.
- **Writers:**
  - Each writer uses a placeholder ID range (40000+, 50000+, …) and edits only its region.
  - It writes `tags.tsv` (`ID<TAB>module.Class.method`), `xref.tsv` (references outside its region) and `untested.txt`. The HLFR writer also writes `parents.tsv`.
- **Integration:** merge the region branches into the fix branch; the regions are disjoint, so the merges are clean. One integration agent then applies xref and parents, renumbers, and applies the tags.
- **Renumber script:** maps each prefix's IDs ≥ 40000, in heading order, to max(real IDs)+1, +2, …
  ```python
  import os, re, sys
  FILES = {"COR": "code_and_organization.md",
           "HLPR": "high_level_process_requirements.md",
           "LLPR": "low_level_process_requirements.md",
           "HLFR": "high_level_functional_requirements.md",
           "LLFR": "low_level_functional_requirements.md"}
  root, extra = sys.argv[1], sys.argv[2:]
  folder = os.path.join(root, "docs", "requirements")
  mapping = {}
  for prefix, name in FILES.items():
      text = open(os.path.join(folder, name), encoding="utf-8").read()
      numbers = [int(n) for n in re.findall(rf"^### {prefix}-(\d{{5}}) ", text, re.M)]
      nxt = max(n for n in numbers if n < 40000) + 1
      for n in numbers:
          if n >= 40000:
              mapping[f"{prefix}-{n:05d}"] = f"{prefix}-{nxt:05d}"; nxt += 1
  pat = re.compile(r"\b(?:COR|HLPR|LLPR|HLFR|LLFR)-\d{5}\b")
  for path in [os.path.join(folder, n) for n in FILES.values()] + extra:
      t = open(path, encoding="utf-8").read()
      open(path, "w", encoding="utf-8").write(pat.sub(lambda m: mapping.get(m.group(0), m.group(0)), t))
  ```
- **Tag script:** parse each test file with `ast`, find `Class.method`, and append the IDs to its `@covers(...)` call. Wrap at 79 columns, and add `@covers` if it's missing.

## Step 5. Independent validation, before the PR (never the writer)
- Start reviewer agents that didn't write the change: one per region for a big batch, one for a small change. Give them the code and the issue's Q&A, not your conclusion (LLPR-00041, LLPR-00043). A reviewer changes no requirement text and no file under `src/`. It may add focused tests of its own under `tests/` (LLPR-00045, LLPR-00046), and runs the tests it deems necessary (LLPR-00047).
- For every changed requirement, the reviewer compares the old text at the base commit with the new original plus all its new parts, and checks:
  1. **Same meaning:**
     - nothing added, dropped, weakened or strengthened;
     - no trigger, condition, value or exception lost;
     - no "except as in" whose reach changed;
     - no "may" turned into "must";
     - no description turned into a rule;
     - no reported speech turned into an obligation.
  2. **One obligation about one thing:** watch for hidden lists, and for over-splitting.
  3. **Each part stands alone:** its trigger is clear and its references are right.
  4. **Parents fit each part.**
  5. **References elsewhere** still mean the same.
  6. **Test tags:** check about 20 per region, or more than 60 across a big PR.
     - Does the tagged test check that part?
     - Was a tag put on the wrong method?
     - The `tests/` and `src/` diffs must contain only `@covers` lines and comments.
  7. **A sample of unsplit single-"must" requirements:** should any of them have been split?
- Findings are ranked:
  - **BLOCKING:** the meaning changed;
  - **SHOULD-FIX:** unclear wording, a wrong reference or parent, or a lost trigger or exception;
  - **MINOR:** style or over-splitting.

  Each finding gives the old text, the new text and an exact fix.
- Findings go back to the writer's loop (step 4), and the reviewer then checks only the changes (LLPR-00048, LLPR-00049). Bring the owner every choice that is his: notes, HLFR, HLPR, LLPR and COR wording, and parents that change matrix results.
- **Green light** only with no findings left and a branch that contains the latest `develop` (LLPR-00057). If `develop` moves during the review, the work goes back to the writer (LLPR-00025). After the green light, nobody changes the branch (LLPR-00055).
- **The reviewer opens the PR** into `develop` (LLPR-00050). Its description has the Fail* section first, the requirement validation section of step 6 with the owner's approvals, the line `Closes #<n>` (LLPR-00009) and the line `Green light: <full head SHA>` (LLPR-00058).
- **Matrix, on the CI run, before the merge:** compare the matrix that CI posts on the PR with the one CI posted on the latest PR into `develop` that ran every test. The matrix lives only in those comments (LLPR-00070).
  - No HLFR that passed may become "fail" or "no tests", unless it only passed through a parent link that no longer fits. Report that case explicitly.
  - A matrix longer than one comment is split across several comments marked "part n of m"; read them all.
  - A PR that changes only HLPR, LLPR or COR text skips the tests (LLPR-00066); then there is no new matrix to compare.
- **Merge:** when CI passes, with only declared `Fail*`, the reviewer merges into `develop` and tells the owner, with the link (LLPR-00051, LLPR-00052). If CI fails, or a commit lands after the green light, or `develop` moves, the work goes back to the writer (LLPR-00053, LLPR-00056, LLPR-00025).

## Step 6. Report
- **PR description and issue sections:**
  - the check result line;
  - counts per prefix, before and after;
  - the owner decisions applied;
  - the matrix counts (pass, fail, no tests), with the reason for each HLFR that doesn't pass;
  - the untested new parts;
  - known points.
- **For a PR into develop whose branch adds or changes requirements (LLPR-00093):** add a "Requirement validation (LLPR-00092)" section. `tests/check_requirement_review.py` looks for this heading. The section has:
  - the scope (the IDs the branch adds or changes);
  - the check result;
  - the judgement-pass findings and how each was resolved, with links to the fix issue and PR;
  - the owner's approval of each HLFR, HLPR, LLPR or COR text that was created or changed (LLPR-00032);
  - a statement that no finding is still open.

  If a finding is still open, fix it first, on the branch or through a Fix issue and a PR into `develop`.
- **`Fail*` first:** every description starts with the `## Fail* (LLPR-00085)` section, before the validation section. It lists each `Fail*`, as `tests/build_test_matrix.py` prints it, or holds the single entry `- none` (LLPR-00085). A release PR into `main` can't carry a `Fail*` of any kind (LLPR-00084).

## Practical notes
- The shared clone's remote-tracking refs can be stale, so use `git fetch origin <branch>` and FETCH_HEAD.
- GitHub is REST only (`gh api`). A draft PR can't be merged or marked ready through REST, so open PRs as non-draft.
- If the stop hook reports "unpushed commits" on a new branch, push it and set its upstream config.
- For long CI waits, poll `gh api repos/materodr/plat/commits/<sha>/check-runs` in a background loop.