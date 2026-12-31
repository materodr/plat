<img src="src/view/images/app_icon.png" alt="Icon of plat" width="96">

# plat

plat is a desktop application for the linear analysis of control systems. It takes linear models and the Simulink model of a control law, runs the same analyses on hundreds of flight conditions, and writes the results to PDF, Word and Excel.

## What it does

1. **Filter the linear models.** Index a folder of linear models (`.mat`), and choose the flight conditions with an envelope filter for each aircraft configuration.
2. **Choose the analyses.** Bode, Nichols, step input, ramp input, poles map and pole-zero map, for each input and output that the analysis model manager offers. Bode and the maps can be limited to a frequency range.
3. **Set the criteria.** Give the satisfactory and unacceptable values of the gain and phase margins, damping, overshoot, undershoot and rise time. The plots and tables show the results in green, yellow and red.
4. **Run the cases.** MATLAB and Simulink create the linear systems in the background, and plat computes the margins and the other results.
5. **Create the documentation.** PDF and Word documents with all the plots, and an Excel summary table of all the linear models.

## Download

Download the zip of your system from the [latest release](https://github.com/materodr/plat_release/releases/latest) and unzip it:

| System | Open |
|---|---|
| macOS (Apple Silicon) | `plat_v<version>.app` |
| Windows (64-bit) | `plat.exe` |
| Linux (64-bit) | `plat` |

On Windows and Linux, keep the `_internal` folder next to the executable. The system may warn that it doesn't know the developer; on macOS, allow the app in System Settings > Privacy & Security.

Running the analyses also needs MATLAB with Simulink; the example uses Control System Toolbox and Simulink Control Design too. Choose your MATLAB with the MATLAB button of the top panel.

### Try it

The folder `files_for_test` of the zip has an example based on the GTM, a NASA model of a transport aircraft:

| Folder | Content | Where to use it |
|---|---|---|
| `plant_linear_models` | Linear models of the aircraft | Index window and filtering panel |
| `envelope_figs` | Figures of the flight envelopes | "Envelope images" tab of the envelope filter |
| `analysis_model` | Control laws in Simulink with their analysis model managers | Analysis panel: choose a file that ends with `_manager.m` |

## Run from the source

With Python 3.12 or later:

```bash
pip install -r requirements.txt
python src/main.py
```

## How the project is run

- `CLAUDE.md` loads this README and the requirements into every agent session.
- `docs/process_images/feature_fix_flow.png` draws how features and fixes go from an issue to `develop` and from `develop` to `main`.
- `docs/requirements/` holds the requirements: the process (HLPR and LLPR), the code and organization (COR), and the functional requirements of the app (HLFR and LLFR).
- `src/` holds the code (`model`, `view` and `controller`), `tests/` the tests and `models/` the models of the example.
- `.claude/skills/` holds the skills: `rebuild` builds the app into `bin/`, `release` publishes it for the three systems, and `requirement-validation` reviews the requirements.

## Tests

Run the whole suite and build the test matrix with `python tests/build_test_matrix.py`, or run some tests with `python -m unittest tests.test_x`. The requirement checks run with `python tests/check_requirements.py`.

## Report a bug or suggest a feature

Use the [issues](https://github.com/materodr/plat/issues/new/choose) of this repository.

## Terms of use

© 2026 Mateus Rodrigues. plat is free to use and to share. You may copy and redistribute it, unchanged and with this notice, at no charge. You may not sell it, alone or as part of any product, package or paid service.
