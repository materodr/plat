"""Tests for plat (COR-00006).

Every launch of the app that a test makes inherits
PITANGAS_PLOT_NO_SESSION=1, so that it neither asks to reopen the user's
last session nor deletes it at its close (LLFR-01951, LLFR-01954).
"""

import os

os.environ["PITANGAS_PLOT_NO_SESSION"] = "1"
