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
        choice: an element of the filter batch, with only one ticked
            configuration, or with none when it has no envelope filter.
        analysis_tuple: the AnalysisElement objects of the analysis batch.
    """

    # LLFR-00267, LLFR-00278: other analyses make another case.
    choice: FilterChoice
    analysis_tuple: tuple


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
    """

    # LLFR-00271, LLFR-00286: it waits, without check marks.
    state_str: str = WAITING_STR
    has_matrix_b: bool = False
    has_plots_b: bool = False
    is_reused_b: bool = False
    matrix_path_tuple: tuple = ()
    problem_str: str = ""


@dataclasses.dataclass(frozen=True)
class ExecutionState:
    """What the execute panel shows besides the session.

    Inputs:
        progress_dict: the CaseProgress of each Case, in the
            order of their list.
        can_add_b: True when the batches form a case (LLFR-00279).
        can_start_b: True when the execution can start (LLFR-00297).
        is_running_b: True while it runs (LLFR-00293).
        is_stopped_b: True after a stop (LLFR-00294).
        model_count_dict: the number of linear models of each Case, or
            None when it can't be known (LLFR-00333, LLFR-00334).
    """

    # LLFR-00299: what the user can do depends on these.
    progress_dict: dict = dataclasses.field(default_factory=dict)
    can_add_b: bool = False
    can_start_b: bool = False
    is_running_b: bool = False
    is_stopped_b: bool = False
    model_count_dict: dict = dataclasses.field(default_factory=dict)

    def model_numbers(self) -> tuple:
        """Count the linear models of all the cases (LLFR-00337).

        Inputs: none.
        Outputs: a tuple (number processed, total). The models of a case
            count once for each manager that gets them.
        """
        processed_i = total_i = 0
        for case, progress in self.progress_dict.items():
            manager_set = {element.manager_path_str
                           for element in case.analysis_tuple}
            number_i = ((self.model_count_dict.get(case) or 0)
                        * len(manager_set))
            total_i += number_i
            if progress.state_str not in (WAITING_STR, RUNNING_STR):
                processed_i += number_i
        return processed_i, total_i


def combine(filter_batch_tuple: tuple, analysis_batch_tuple: tuple) -> tuple:
    """Combine the filter batch with the analysis batch.

    Inputs:
        filter_batch_tuple: the FilterChoice of each element.
        analysis_batch_tuple: the AnalysisElement of each element.
    Outputs: the Case objects, each once (LLFR-00267), in the order
        of the filter batch and of its configurations (LLFR-00266). There
        is none while a batch is empty (LLFR-00268).
    """
    if not analysis_batch_tuple:
        return ()
    choice_list = []
    for choice in filter_batch_tuple:
        if choice.envelope_filter_path_str:
            # LLFR-00263: one for each ticked configuration.
            choice_list += [
                dataclasses.replace(choice, ticked_name_tuple=(name_str,))
                for name_str in choice.ticked_name_tuple]
        else:
            # LLFR-00264: all the models of the element together.
            choice_list.append(choice)
    return tuple(Case(choice, analysis_batch_tuple)
                 for choice in dict.fromkeys(choice_list))


def missing_for_execution(session: Session, has_matlab_b: bool) -> list:
    """List what the execution still needs to start (LLFR-00296).

    Inputs:
        session: the current session.
        has_matlab_b: True while a MATLAB is chosen.
    Outputs: a sentence for each missing thing; empty when it can start.
    """
    return [text_str for is_ready_b, text_str in (
        (has_matlab_b, "Choose a MATLAB with the button of the top panel."),
        (bool(session.output_folder_path_str), "Choose the output folder."),
        (bool(session.case_tuple),
         "Add at least one case to the execution batch."))
        if not is_ready_b]
