"""The MATLAB that the app starts in the background, without a window.

The app and MATLAB exchange small files in a temporary folder, which
works in the same way on every system. The functions wait for MATLAB, so
the controllers call them away from the window (LLFR-00208). This module
is pure Python and has no user interface code (COR-00009).
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

from model.analysis import TYPE_ANALYSIS_DICT, SisoModel
from model.files import FileProblem, write_file
from model.matlab_program import WINDOWS_SYSTEM_STR, MatlabProgram
from model.matlab_server_code import (
    ALIVE_FILE_STR, ALIVE_LIMIT_S, ANSWER_FILE_STR, READY_FILE_STR,
    REQUEST_FILE_STR, SERVER_CODE_STR, SERVER_NAME_STR)

START_LIMIT_S = 180.0
ANSWER_LIMIT_S = 120.0
POLL_TIME_S = 0.05
LOG_FILE_STR = "matlab.log"
LOG_LINES_I = 6


class MatlabProblem(Exception):
    """MATLAB can't be started; its text says why (LLFR-00201)."""


class MatlabLink:
    """One MATLAB, started when it is needed and then kept (LLFR-00200).

    Inputs:
        program: the MATLAB that the user chose.
    """

    def __init__(self, program: MatlabProgram) -> None:
        """Keep the program, without starting it (LLFR-00199).

        Inputs:
            program: see the class.
        Outputs: none.
        """
        self.program = program
        self.process = None
        self.folder_str = ""
        self.request_i = 0
        self.is_closed_b = False
        # The window closes the link while a task may be starting MATLAB.
        self.lock = threading.Lock()

    def read_siso_models(self, manager_path_str: str) -> tuple:
        """Read the SISO models of a manager (LLFR-00205).

        Inputs:
            manager_path_str: the path of the manager file.
        Outputs: its SisoModel objects, in their order (LLFR-00206).
            Raises MatlabProblem when MATLAB can't be started and
            FileProblem when the manager can't be used (LLFR-00195,
            LLFR-00196).
        """
        self.start()
        self.request_i += 1
        write_file(self.path_of(REQUEST_FILE_STR), json.dumps(
            {"id": self.request_i, "manager": manager_path_str}
        ).encode("ascii"))
        answer_str = self.path_of(ANSWER_FILE_STR)
        if not self.wait_for(answer_str, ANSWER_LIMIT_S):
            is_running_b = self.is_running()
            self.stop_process()
            raise FileProblem(
                "Its method get_siso_model_names didn't answer in "
                f"{ANSWER_LIMIT_S:.0f} seconds." if is_running_b
                else "MATLAB closed while it was reading the file.")
        with open(answer_str, encoding="utf-8") as answer_file:
            answer_dict = json.load(answer_file)
        os.unlink(answer_str)
        if answer_dict["problem"]:
            raise FileProblem(answer_dict["problem"])
        return checked_models(answer_dict["names"], answer_dict["types"])

    def start(self) -> None:
        """Start MATLAB, unless it runs already (LLFR-00199).

        Inputs: none.
        Outputs: none. Raises MatlabProblem when it can't be started
            (LLFR-00201); the next call tries again (LLFR-00235).
        """
        with self.lock:
            if self.is_closed_b:
                raise MatlabProblem("The app closed this MATLAB.")
            if self.is_running():
                return
            self.remove_folder()
            try:
                self.launch()
            except OSError as error:
                self.remove_folder()
                raise MatlabProblem(
                    f"{error.strerror or 'It can not be started'}."
                ) from error
        threading.Thread(target=self.show_alive, daemon=True, args=(
            self.process, self.path_of(ALIVE_FILE_STR))).start()
        if not self.wait_for(self.path_of(READY_FILE_STR), START_LIMIT_S):
            reason_str = self.last_messages()
            self.stop_process()
            raise MatlabProblem(reason_str)

    def launch(self) -> None:
        """Run the program of MATLAB in the background (LLFR-00199).

        Inputs: none.
        Outputs: none. Raises OSError when the program can't be run.
        """
        self.folder_str = tempfile.mkdtemp(prefix="plat_matlab_")
        write_file(self.path_of(f"{SERVER_NAME_STR}.m"),
                   SERVER_CODE_STR.encode("ascii"))
        write_file(self.path_of(ALIVE_FILE_STR), b"")
        folder_str = self.folder_str.replace("'", "''")
        option_dict = {"start_new_session": True}
        if sys.platform == WINDOWS_SYSTEM_STR:
            option_dict = {"creationflags": subprocess.CREATE_NO_WINDOW}
        with open(self.path_of(LOG_FILE_STR), "wb") as log_file:
            self.process = subprocess.Popen(
                [self.program.program_path_str, "-batch",
                 f"addpath('{folder_str}'); {SERVER_NAME_STR}"
                 f"('{folder_str}')"],
                stdin=subprocess.DEVNULL, stdout=log_file,
                stderr=subprocess.STDOUT, cwd=self.folder_str,
                env=clean_environment(), **option_dict)

    def is_running(self) -> bool:
        """Tell whether the MATLAB of the app runs (LLFR-00200).

        Inputs: none.
        Outputs: True while it runs.
        """
        return self.process is not None and self.process.poll() is None

    def path_of(self, name_str: str) -> str:
        """Return the path of a file of the exchange (LLFR-00199).

        Inputs:
            name_str: the name of the file.
        Outputs: its path.
        """
        return os.path.join(self.folder_str, name_str)

    def wait_for(self, path_str: str, limit_s: float) -> bool:
        """Wait until MATLAB writes a file (LLFR-00199, LLFR-00205).

        Inputs:
            path_str: the path of the file.
            limit_s: the longest time to wait.
        Outputs: True when the file is there; False when the time ends or
            MATLAB closes first.
        """
        end_s = time.monotonic() + limit_s
        while time.monotonic() < end_s:
            if os.path.exists(path_str):
                return True
            if not self.is_running():
                return False
            time.sleep(POLL_TIME_S)
        return False

    def show_alive(self, process: subprocess.Popen, path_str: str) -> None:
        """Show MATLAB that the app still runs (LLFR-00200).

        Inputs:
            process: the MATLAB.
            path_str: the file whose time MATLAB checks.
        Outputs: none. It ends with that MATLAB.
        """
        while process.poll() is None:
            try:
                os.utime(path_str)
            except OSError:
                return
            time.sleep(ALIVE_LIMIT_S / 20)

    def last_messages(self) -> str:
        """Say why MATLAB didn't start (LLFR-00201).

        Inputs: none.
        Outputs: the last lines that it wrote, or a general reason.
        """
        if self.is_running():
            return f"It didn't answer in {START_LIMIT_S:.0f} seconds."
        try:
            with open(self.path_of(LOG_FILE_STR), encoding="utf-8",
                      errors="replace") as log_file:
                line_list = [line_str.strip() for line_str in log_file
                             if line_str.strip()]
        except OSError:
            line_list = []
        return "\n".join(line_list[-LOG_LINES_I:]) or "It closed at once."

    def stop_process(self) -> None:
        """Close the MATLAB that the app started, and only that one.

        Inputs: none.
        Outputs: none (LLFR-00200, LLFR-00244).
        """
        if self.is_running():
            if sys.platform == WINDOWS_SYSTEM_STR:
                # matlab.exe starts the real program as its child.
                subprocess.run(
                    ["taskkill", "/T", "/F", "/PID", str(self.process.pid)],
                    check=False, capture_output=True,
                    creationflags=subprocess.CREATE_NO_WINDOW)
            else:
                # Its session holds only this MATLAB and its helpers.
                try:
                    os.killpg(self.process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            self.process.wait()
        self.remove_folder()

    def remove_folder(self) -> None:
        """Delete the files of the exchange (LLFR-00244).

        Inputs: none.
        Outputs: none.
        """
        if self.folder_str:
            shutil.rmtree(self.folder_str, ignore_errors=True)

    def close(self) -> None:
        """Close MATLAB for good (LLFR-00200, LLFR-00244).

        Inputs: none.
        Outputs: none. A task that waits for it ends with an exception.
        """
        with self.lock:
            self.is_closed_b = True
            self.stop_process()


def clean_environment() -> dict:
    """Return the environment in which MATLAB starts (LLFR-00199).

    The standalone executable changes where Linux looks for libraries,
    which would give MATLAB the wrong ones.

    Inputs: none.
    Outputs: the variables, as they were before the app started.
    """
    environment_dict = dict(os.environ)
    if "LD_LIBRARY_PATH_ORIG" in environment_dict:
        environment_dict["LD_LIBRARY_PATH"] = environment_dict[
            "LD_LIBRARY_PATH_ORIG"]
    elif getattr(sys, "frozen", False):
        environment_dict.pop("LD_LIBRARY_PATH", None)
    return environment_dict


def checked_models(name_list: list, type_list: list) -> tuple:
    """Check the rows that a manager returned (LLFR-00205).

    Inputs:
        name_list: the names of the SISO models.
        type_list: the type of each one.
    Outputs: the SisoModel objects. Raises FileProblem when a row isn't
        valid (LLFR-00196).
    """
    for name_str, type_str in zip(name_list, type_list):
        if not name_str.strip():
            raise FileProblem("One of its SISO models has no name.")
        if name_list.count(name_str) > 1:
            raise FileProblem(f"Its SISO model \"{name_str}\" is repeated.")
        if type_str not in TYPE_ANALYSIS_DICT:
            raise FileProblem(
                f"The type of its SISO model \"{name_str}\" is "
                f"\"{type_str}\", and must be \"broken loop\" or "
                "\"command\".")
    return tuple(SisoModel(name_str, type_str)
                 for name_str, type_str in zip(name_list, type_list))


def check_class_file(path_str: str) -> None:
    """Check a manager as far as possible without MATLAB (LLFR-00250).

    Inputs:
        path_str: the path of the manager file.
    Outputs: none. Raises FileProblem when the file has no classdef line,
        and OSError when it can't be read.
    """
    with open(path_str, encoding="utf-8", errors="replace") as manager_file:
        if not any(line_str.split()[:1] == ["classdef"]
                   for line_str in manager_file):
            raise FileProblem("It isn't a MATLAB class.")
