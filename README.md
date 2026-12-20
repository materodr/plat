# plat

plat is a Python application for linear analysis. It is meant to:

- filter the signals of MATLAB (`.mat`) files;
- create linear models from Simulink models, through the MATLAB Engine for Python;
- compute gain and phase margins;
- plot the results;
- write them to a report in PDF, Word and HTML.

It will have a desktop interface (PyQt6) and a command line over the same core. The features are added one by one, each from a GitHub issue, so most of this list is still to come.

## Requirements

- Python 3.12 or later, with the packages of `requirements.txt`: `pip install -r requirements.txt`
- MATLAB with Simulink and the MATLAB Engine for Python, for the linear models

## How the project is run

- `CLAUDE.md` loads this README and the requirements into every agent session.
- `docs/process_images/feature_fix_flow.png` draws how features and fixes go from an issue to `develop` and from `develop` to `main`.
- `docs/requirements/` holds the requirements: the process (HLPR and LLPR), the code and organization (COR), and the functional requirements of the app (HLFR and LLFR).

## Tests

Run the whole suite and build the test matrix with `python tests/build_test_matrix.py`, or run some tests with `python -m unittest tests.test_x`. The requirement checks run with `python tests/check_requirements.py`.
