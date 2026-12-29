"""Loading of the slow libraries while the user looks at the window.

The libraries of the files, of the plots and of the documents take more
time to load than all the rest of the app. The app only loads them when
something needs them (LLFR-00734), and this module does it in advance,
so that nothing waits for them (LLFR-00735).
"""

import threading


def load_libraries() -> None:
    """Load what the app didn't load at its start (LLFR-00735).

    Inputs: none.
    Outputs: none. A library with a problem is left for the function that
        needs it, which tells the user.
    """
    # PyInstaller also finds here the parts of SciPy that the app uses.
    # First what the last session may need.
    try:
        import scipy.io
        import scipy.linalg
        import scipy.optimize  # noqa: F401
        import matplotlib.backends.backend_agg
        import matplotlib.figure  # noqa: F401
        import openpyxl  # noqa: F401
        import model.document_files  # noqa: F401
    except Exception:  # each library has its own kinds
        pass


def start_loading() -> threading.Thread:
    """Load the libraries away from the window (LLFR-00735).

    Inputs: none.
    Outputs: the thread, which doesn't keep the app from closing.
    """
    thread = threading.Thread(target=load_libraries, daemon=True,
                              name="plat libraries")
    thread.start()
    return thread
