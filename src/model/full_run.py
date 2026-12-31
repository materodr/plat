"""The full run: the execution and then the documentation (HLFR-00220).

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import os
from fractions import Fraction

from model.documentation import DocumentationState
from model.execution import ExecutionState

# LLFR-00704: the name of a session that has no file.
SESSION_NAME_STR = "Session"
# LLFR-00712: 100% means that the files are written.
HIGHEST_PERCENTAGE_I = 99


@dataclasses.dataclass(frozen=True)
class FullRunState:
    """What the top panel and the window of the full run show.

    Inputs:
        execution: the ExecutionState.
        documentation: the DocumentationState.
        is_active_b: True from the click on play until the end, also
            after a pause.
        is_documenting_b: True in the step of the documentation.
        can_start_b: False while something is missing (LLFR-00697).
    """

    execution: ExecutionState
    documentation: DocumentationState
    is_active_b: bool = False
    is_documenting_b: bool = False
    can_start_b: bool = False

    def is_running_b(self) -> bool:
        """Tell whether the full run works now (LLFR-00710).

        Inputs: none.
        Outputs: False after a pause, outside a full run and during the
            question about the old files (LLFR-00867).
        """
        return self.is_active_b and (
            self.is_documenting_b or not (self.execution.is_paused_b
                                          or self.execution.is_asking_b))

    def can_pause_b(self) -> bool:
        """Tell whether the pause button is available (LLFR-00707).

        Inputs: none.
        Outputs: True while the execution runs.
        """
        return self.execution.is_running_b

    def can_cancel_b(self) -> bool:
        """Tell whether the cancel button is available (LLFR-00708).

        Inputs: none.
        Outputs: True while there is something to cancel.
        """
        return (self.execution.is_running_b or self.execution.is_paused_b
                or self.is_documenting_b)

    def stage_numbers(self) -> tuple:
        """Count the linear models of each bar (LLFR-00711).

        Inputs: none.
        Outputs: a tuple (done, total) for the SISO matrices, for the
            analyses and for the documentation.
        """
        created_i, analysed_i, total_i = self.execution.model_numbers()
        documentation_tuple = (0, total_i)
        if self.is_documenting_b:
            created_i = analysed_i = total_i
            if self.documentation.total_model_i:
                documentation_tuple = (self.documentation.done_model_i,
                                       self.documentation.total_model_i)
        return ((created_i, total_i), (analysed_i, total_i),
                documentation_tuple)

    def percentage(self) -> int:
        """Tell how much of the full run is done (HLFR-00228).

        Inputs: none.
        Outputs: the mean of the three bars, from 0 to 99 (LLFR-00712).
        """
        number_tuple = self.stage_numbers()
        mean = sum(Fraction(done_i, total_i) for done_i, total_i
                   in number_tuple if total_i) / len(number_tuple)
        return min(int(100 * mean), HIGHEST_PERCENTAGE_I)


def create_folder(parent_path_str: str, session_path_str: str,
                  date_str: str) -> str:
    """Create the folder of the results of a session (HLFR-00223).

    Inputs:
        parent_path_str: the folder that will hold it.
        session_path_str: the path of the session file, or "".
        date_str: the date, as date_text gives it (LLFR-00704).
    Outputs: the path of the new folder. Raises OSError when it can't be
        created (LLFR-00706).
    """
    name_str = (os.path.splitext(os.path.basename(session_path_str))[0]
                or SESSION_NAME_STR)
    number_str, number_i = "", 2
    while True:
        path_str = os.path.join(parent_path_str,
                                name_str + number_str + date_str)
        try:
            os.mkdir(path_str)
            return path_str
        except FileExistsError:
            # LLFR-00705: for example, a second one in the same minute.
            number_str = f"_{number_i}"
            number_i += 1
