# High-Level Process Requirements

Prefix: `HLPR`. Prefixes and files: see [README.md](README.md).
These are the broad rules of the process of collaboration: they say what the process guarantees. The specific rules, which say how, are in [low_level_process_requirements.md](low_level_process_requirements.md), each with a `Parent:` line that names its rule here. The two files replaced `process_of_collaboration.md` on 2026-12-20 (issue #20). The rules follow the order of the process, from the branch to the release.

### HLPR-00001 Branches
Every change must reach `develop` through a branch of its own.

### HLPR-00002 Tracked work
Every feature and fix must be tracked, from its start to its merge, by one GitHub issue that records what was done and how it was tested.

### HLPR-00003 Order of work
Work must be done in the order of the severity of fixes and the urgency of features.

### HLPR-00004 The owner decides
The owner must decide every question about the app's behaviour and every process or code rule before an agent acts on it.

### HLPR-00005 Implementation work
Every feature and every fix must go from its issue to its merge into `develop` through the same steps of implementation, independent review, CI and merge.

Note: A fix differs only in its Fix template and sections (LLPR-00006), its `fix/` branch (LLPR-00002) and its test that reproduces the bug (LLPR-00018), which the reviewer checks.

### HLPR-00006 Independent review
Every change into `develop` must be reviewed and tested, before it is merged, by an agent other than its implementer, whose green light names the exact commit that it approved, except that a change of LLPR-00058 is reviewed without tests.

### HLPR-00007 Tests pass before a merge
Every change must pass the tests of its CI run before it is merged, apart from the exceptions declared on its pull request.

### HLPR-00008 Tests for every functional requirement
Every functional requirement must be covered by tests.

### HLPR-00009 Visible results
The results of every CI run that runs the tests must be shown on its pull request as a test matrix.

### HLPR-00010 Declared exceptions
Every `Fail*` exception must be declared and justified on its pull request.

### HLPR-00011 Requirement quality
Every requirement that is added or changed must pass the requirements review before it is merged.

### HLPR-00012 Stable permanent branches
The `develop` and `main` branches must be kept free of crashes.

### HLPR-00013 Version raised
Every release must carry a higher version number than the release before it.

### HLPR-00014 Owner approves pull requests into main
Every pull request into `main` must be approved by the owner before it is merged.

### HLPR-00015 Evidence on a pull request into main
Every pull request into `main` must show the evidence that its code fulfils every functional requirement.

### HLPR-00016 English
All the text of the project must be written in English.
