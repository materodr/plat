---
name: rebuild
description: Build the executable of plat into bin/plat.app and create the missing test files in bin/files_for_test. Use when the user asks to rebuild, build or update the app or the executable.
---

# Rebuild (plat)

Run from the root of the repository:

```bash
bash .claude/skills/rebuild/rebuild.sh
```

It creates in `bin`:

- `plat.app`: the executable, built from the current code. The old one goes to the Trash.
- `files_for_test`: the files to try the app, all of the NASA GTM. Only the missing ones are created.

| Folder in `files_for_test` | Content |
|---|---|
| `plant_linear_models` | at least 100 plant linear models (`plm*.mat`) |
| `envelope_figs` | `envelope_speed_altitude_flap0.fig`, `envelope_speed_altitude_flap15.fig`, `envelope_speed_altitude_flap30.fig`, `envelope_weight_cg.fig` |
| `analysis_model` | `vs_analysis_model.slx`, `vs_analysis_model_manager.m`, `alt_analysis_model.slx`, `alt_analysis_model_manager.m`, `version_information.m` (used by both managers) |

The linear models and the figures come from the folder `files_for_test` of this skill, and the analysis models from `models/nasa_gtm/new_files_created_to_test_plat/model_manager`.

## Messages of the script

- `APP OPEN`: ask the user to close plat, then run it again.
- `NO BUILD ENVIRONMENT`: ask the user before the downloads, then run `python3 -m venv .venv` and `.venv/bin/python -m pip install -r requirements.txt -r requirements-build.txt`.
- `MISSING SOURCE` or `TOO FEW MODELS`: tell the user what is missing.
- `BUILD FAILED`: fix the cause that the log shows.

At the end, tell the user the version, the branch and the test files that were created.
