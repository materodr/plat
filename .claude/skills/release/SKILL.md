---
name: release
description: Build plat for macOS, Windows and Linux from the latest commit of main on GitHub, pack each build with the test files of the rebuild skill, and publish the three zips as a release of materodr/plat_release.
disable-model-invocation: true
---

# Release (plat)

Builds the version that is on `main` of `materodr/plat` and publishes it on `materodr/plat_release`. No release or tag is made on `materodr/plat`. Below, `<version>` is the content of `src/version_counter` on that commit, `<system>` is `macos`, `windows` or `linux`, and `<work>` is a new, empty folder in the scratchpad.

## What each zip has

Unzipping `plat_v<version>_<system>.zip` makes one folder of the same name with:

| Item | Content |
|---|---|
| The app | `plat_v<version>.app` on macOS; `plat.exe` on Windows and `plat` on Linux, each with its `_internal` folder |
| `files_for_test/` | the test files that the [rebuild skill](../rebuild/SKILL.md) defines |

## 1. Check the commit

1. Run `git fetch origin --tags`. The commit is `git rev-parse origin/main`, and the version is `git show origin/main:src/version_counter`.
2. Run `gh repo view materodr/plat_release --json viewerPermission,isEmpty`. Stop and tell the user when the permission is `READ`, which can't publish, or when the repository is empty, because a tag needs a commit.
3. If `gh release view v<version> --repo materodr/plat_release` finds a release or `gh api repos/materodr/plat_release/git/matching-refs/tags/v<version>` finds that tag, say so and stop: a release is never replaced.
4. Make a separate copy of the commit: `git worktree add --detach <work>/plat origin/main`.

## 2. Build on GitHub

1. `gh workflow run release_build.yml --repo materodr/plat --ref main`
2. Find the run with `gh run list --repo materodr/plat --workflow release_build.yml --event workflow_dispatch --limit 1 --json databaseId,headSha`. Its `headSha` must be the commit of step 1; if not, list again after a few seconds.
3. Wait in the background with `gh run watch <run id> --repo materodr/plat --exit-status`. If it fails, show the end of `gh run view <run id> --repo materodr/plat --log-failed` and stop.

## 3. Make the zips

1. For each system, run `gh run download <run id> --repo materodr/plat --name <system> --dir <work>/builds/<system>` and unpack its `app.tar.gz` in that folder with `tar -xzf`.
2. Run, in `<work>/plat`:

   ```bash
   bash .claude/skills/rebuild/test_files.sh <work>/files_for_test
   python3 .claude/skills/release/package_release.py <version> <work>/builds <work>/files_for_test <work>/zips
   ```

3. Unzip the macOS zip with `ditto -x -k` into a new folder and run `codesign --verify --deep --strict` on its app.

Stop at any error and show it.

## 4. Publish

1. Ask the user to approve, in one question: the repository `materodr/plat_release`, the tag `v<version>`, the commit, the three zips with their sizes and the link of the run. Publish only after a clear yes.
2. Run:

   ```bash
   gh release create v<version> <work>/zips/*.zip --repo materodr/plat_release --target main --title "plat <version>" --notes "<notes>"
   ```

   The notes say in a few lines which commit of `materodr/plat` was built, what is new since the last release, which zip is for which system (macOS with Apple Silicon, Windows 64-bit, Linux 64-bit), how to open the app and that `files_for_test` has files to try it.
3. Check with `gh release view v<version> --repo materodr/plat_release --json url,assets` that it has the three zips.
4. Remove the copy with `git worktree remove <work>/plat`.

## 5. Report

Give the link of the release, the version, the commit and the size of each zip. If a step failed after the release was created, say what exists and don't delete it without asking.
