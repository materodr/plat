"""The cases that the app will execute, and their progress.

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses

from model.session import FilterChoice, Session

# The states of a case (LLFR-00271, LLFR-00287).
WAITING_STR = "waiting"
DONE_STR = "done"
FAILED_STR = "failed"
RUNNING_STR = "running"


@dataclasses.dataclass(frozen=True)
class Case:
    """The models of one configuration with all the analyses.

    Inputs:
        choice: an element of the filter set, with only one ticked
            configuration, or with none when it has no envelope filter.
        analysis_tuple: the AnalysisElement objects of the analysis set.
    """

    # LLFR-00267, LLFR-00278: other analyses make another case.
    choice: FilterChoice
    analysis_tuple: tuple

    def siso_count(self) -> int:
        """Count its SISO systems (LLFR-00304).

        Inputs: none.
        Outputs: the number, each once for each manager.
        """
        return len({(element.manager_path_str, element.siso_name_str)
                    for element in self.analysis_tuple})


@dataclasses.dataclass(frozen=True)
class CaseProgress:
    """How far the execution of a case is.

    Inputs:
        state_str: one of the states above.
        has_matrix_b: True when its SISO matrix was created.
        has_plots_b: True when all its PNG files were created.
        is_reused_b: True when a saved SISO matrix was reused (LLFR-00314).
        matrix_path_tuple: the paths of its SISO matrix files.
        problem_str: why it failed, or "" (LLFR-00329).
        date_str: the end of the names of the files of its last run, or ""
            (LLFR-00407).
    """

    # LLFR-00271, LLFR-00286: it waits, without check marks.
    state_str: str = WAITING_STR
    has_matrix_b: bool = False
    has_plots_b: bool = False
    is_reused_b: bool = False
    matrix_path_tuple: tuple = ()
    problem_str: str = ""
    date_str: str = ""

    def waiting_again(self, keeps_matrix_b: bool = False) -> "CaseProgress":
        """Go back to the start (LLFR-00289, LLFR-00291).

        Inputs:
            keeps_matrix_b: True to keep also a SISO matrix that was
                created in this execution (LLFR-00425).
        Outputs: a progress that waits, which keeps a reused SISO matrix.
        """
        if self.is_reused_b:
            return CaseProgress(has_matrix_b=True, is_reused_b=True,
                                matrix_path_tuple=self.matrix_path_tuple)
        if keeps_matrix_b and self.has_matrix_b:
            return CaseProgress(has_matrix_b=True, date_str=self.date_str,
                                matrix_path_tuple=self.matrix_path_tuple)
        return CaseProgress()


@dataclasses.dataclass(frozen=True)
class ExecutionState:
    """What the execute panel shows besides the session.

    Inputs:
        progress_dict: the CaseProgress of each Case, in the
            order of their list.
        can_add_b: True when the sets form a case (LLFR-00279).
        can_start_b: True when the execution can start (LLFR-00297).
        is_running_b: True while it runs (LLFR-00293).
        is_paused_b: True after a pause (LLFR-00294).
        model_count_dict: the number of linear models of each Case, or
            None when it can't be known (LLFR-00333, LLFR-00334).
        disabled_case_tuple: the cases that the execution skips.
        is_checking_b: True while the versions are read (LLFR-00682).
        is_part_b: True in a full run, which has a progress window of its
            own (LLFR-00710).
        is_asking_b: True during the question about the old files, which
            comes without a progress window (LLFR-00867).
    """

    # LLFR-00299: what the user can do depends on these.
    progress_dict: dict = dataclasses.field(default_factory=dict)
    can_add_b: bool = False
    can_start_b: bool = False
    is_running_b: bool = False
    is_paused_b: bool = False
    model_count_dict: dict = dataclasses.field(default_factory=dict)
    disabled_case_tuple: tuple = ()
    is_checking_b: bool = False
    is_part_b: bool = False
    is_asking_b: bool = False

    def enabled_dict(self) -> dict:
        """Leave out the disabled cases (LLFR-00398).

        Inputs: none.
        Outputs: the CaseProgress of each other Case, in their order.
        """
        return {case: progress for case, progress
                in self.progress_dict.items()
                if case not in self.disabled_case_tuple}

    def model_numbers(self) -> tuple:
        """Count the linear models of the cases in each stage.

        Inputs: none.
        Outputs: a tuple (number with their SISO matrix (LLFR-00337),
            number analysed (LLFR-00338), total). The models of a case
            count once for each manager that gets them.
        """
        created_i = analysed_i = total_i = 0
        for case, progress in self.enabled_dict().items():
            manager_set = {element.manager_path_str
                           for element in case.analysis_tuple}
            number_i = ((self.model_count_dict.get(case) or 0)
                        * len(manager_set))
            total_i += number_i
            if progress.has_matrix_b or progress.state_str == FAILED_STR:
                created_i += number_i
            if progress.state_str in (DONE_STR, FAILED_STR):
                analysed_i += number_i
        return created_i, analysed_i, total_i

    def percentage(self) -> int:
        """Tell how much of the whole execution is done (LLFR-00654).

        Inputs: none.
        Outputs: from 0 to 100. Each stage is half of it (HLFR-00208).
        """
        created_i, analysed_i, total_i = self.model_numbers()
        return 50 * (created_i + analysed_i) // total_i if total_i else 0


def combine(filter_set_tuple: tuple, analysis_set_tuple: tuple) -> tuple:
    """Combine the filter set with the analysis set.

    Inputs:
        filter_set_tuple: the FilterChoice of each element.
        analysis_set_tuple: the AnalysisElement of each element.
    Outputs: the Case objects, each once (LLFR-00267), in the order
        of the filter set and of its configurations (LLFR-00266). There
        is none while a set is empty (LLFR-00268).
    """
    if not analysis_set_tuple:
        return ()
    choice_list = []
    for choice in filter_set_tuple:
        if choice.envelope_filter_path_str:
            # LLFR-00263: one for each ticked configuration.
            choice_list += [
                dataclasses.replace(choice, ticked_name_tuple=(name_str,))
                for name_str in choice.ticked_name_tuple]
        else:
            # LLFR-00264: all the models of the element together.
            choice_list.append(choice)
    return tuple(Case(choice, analysis_set_tuple)
                 for choice in dict.fromkeys(choice_list))


def missing_for_execution(session: Session, needs_folder_b: bool,
                          has_matlab_b: bool) -> list:
    """List what the execution still needs to start (LLFR-00296).

    Inputs:
        session: the current session.
        needs_folder_b: False when the output folder can be missing.
        has_matlab_b: True while a MATLAB is chosen.
    Outputs: a sentence for each missing thing; empty when it can start.
    """
    return [text_str for is_ready_b, text_str in (
        (has_matlab_b, "Choose a MATLAB with the button of the top panel."),
        (bool(session.output_folder_path_str) or not needs_folder_b,
         "Choose the output folder."),
        (bool(session.case_tuple),
         "Add at least one case to the execution batch."),
        (not session.case_tuple
         or len(session.disabled_case_tuple) < len(session.case_tuple),
         "Enable at least one case of the execution batch."))
        if not is_ready_b]
