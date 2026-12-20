# High-Level Process Requirements

Prefix: `HLPR`. Format rules: see [README.md](README.md).
These are the broad rules of the process of collaboration: they say what the process guarantees. The specific rules, which say how, are in [low_level_process_requirements.md](low_level_process_requirements.md), each with a `Parent:` line that names its rule here. The two files replaced `process_of_collaboration.md` on 2026-12-20 (issue #20); [renumbering_2026-12-19.md](renumbering_2026-12-19.md) maps each old PCR ID to its new ID. HLPR-00017 was added after the others and sits next to HLPR-00011.
The steps from a feature or fix issue to its merge into `develop`, and the release steps, are drawn in [feature_fix_flow.md](../process/feature_fix_flow.md).

### HLPR-00001 Tracked work
Every feature and fix must be tracked, from its start to its merge, by one GitHub issue that records what was done and how it was tested.

### HLPR-00002 Order of work
Work must be done in the order of the severity of fixes and the urgency of features.

### HLPR-00003 Branches
Every change must reach `develop` through a branch of its own.

### HLPR-00004 Stable permanent branches
The `develop` and `main` branches must be kept free of crashes.

### HLPR-00005 The owner decides
The owner must decide every question about the app's behaviour and every process or code rule before an agent acts on it.

### HLPR-00006 One flow for features and fixes
Every feature and every fix must go from its issue to its merge into `develop` through the steps of [feature_fix_flow.md](../process/feature_fix_flow.md).

Note: A fix differs only where the document says so: its issue comes from the Fix template (LLPR-00003, LLPR-00010), it needs an owner approval only when it changes an HLFR, HLPR, LLPR or COR requirement (LLPR-00029, LLPR-00030, LLPR-00031), its branch is `fix/<n>-…` (LLPR-00019), it adds a test that reproduces the bug (LLPR-00036), which the reviewer checks (LLPR-00042), and its issue gets the Fix sections (LLPR-00003). The owner approved this flow on 2026-11-05.

### HLPR-00007 Independent review
Every change into `develop` must be reviewed and tested by an agent other than its implementer before it is merged.

### HLPR-00008 Green light
The reviewer's approval must be tied to the exact commit that it approved.

### HLPR-00009 Tests pass before a merge
Every change must pass the tests of its CI run before it is merged, apart from the exceptions declared on its pull request.

### HLPR-00010 Tests for every functional requirement
Every functional requirement must be covered by tests.

### HLPR-00011 Visible results
The results of every CI run that runs the tests must be shown on its pull request as a test matrix.

### HLPR-00017 Declared exceptions
Every `Fail*` exception must be declared and justified on its pull request.

### HLPR-00012 Owner approves releases
Every release into `main` must be approved by the owner.

### HLPR-00013 Version raised
Every release must carry a higher version number than the release before it.

### HLPR-00014 Evidence of a release
Every release must show the evidence that its code fulfils every functional requirement.

### HLPR-00015 Requirement quality
Every requirement that is added or changed must pass the requirements review before it is merged.

### HLPR-00016 English
All the text of the project must be written in English.
