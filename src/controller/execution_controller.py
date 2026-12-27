"""Controller of the execute panel.

It never imports Qt (COR-00010): the view is any object with the
functions that ExecutionController lists.
"""

import dataclasses
import functools
import os

from controller.matlab_controller import MatlabController
from controller.session_controller import SessionController
from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR, Case,
    CaseProgress, ExecutionState, combine, missing_for_execution)
from model.files import reason_of
from model.matlab_link import MatlabProblem
from model.session import HIGH_LEVEL_STR, MEDIUM_LEVEL_STR, Session
from model.siso_matrix import (
    count_models, create_matrices, find_matches, folder_name, target_paths)


class ExecutionController:
    """Run the choices of the execute panel and list the cases.

    Inputs:
        session_controller: holds the session that the choices change.
        matlab_controller: holds the MATLAB that the execution needs.
        view: an object with these functions:
            ask_output_folder() -> a path, or "" when the user cancels;
            show_execution(session, state) -> none, with an
                ExecutionState;
            show_problem(title_str, text_str) -> none;
            confirm(title_str, question_str, button_str) -> True when the
                user goes on;
            run_in_background(task, when_done) -> none, as in
                AnalysisController.

    Attributes:
        progress_dict: the CaseProgress of each Case, in
            the order of the list.
        model_count_dict: the number of linear models of each case, or
            None when its files can't be used.
        is_running_b, is_stopped_b: True while the execution runs, and
            after a stop.
        run_i: the number of the current run. What an earlier run still
            gives is ignored.
    """

    def __init__(self, session_controller: SessionController,
                 matlab_controller: MatlabController, view) -> None:
        """Follow the changes of the session (LLFR-00279).

        Inputs:
            session_controller, matlab_controller, view: see the class.
        Outputs: none.
        """
        self.session_controller = session_controller
        self.matlab_controller = matlab_controller
        self.view = view
        self.progress_dict = {}
        self.model_count_dict = {}
        self.is_running_b = False
        self.is_stopped_b = False
        self.run_i = 0
        self.reuse_tuple = ()
        self.replaced_count_i = session_controller.replaced_count_i
        session_controller.session_listener_list.append(self.refresh)
        # LLFR-00296: a MATLAB may be the last thing that was missing.
        matlab_controller.matlab_listener_list.append(self.show)
        self.refresh()

    def session(self) -> Session:
        """Return the current session (LLFR-00272).

        Inputs: none.
        Outputs: the session.
        """
        return self.session_controller.session

    def new_cases(self) -> tuple:
        """Combine the two batches as they are now (LLFR-00278).

        Inputs: none.
        Outputs: the Case objects, also those already in the list.
        """
        session = self.session()
        return combine(session.filter_batch_tuple,
                       session.analysis_batch_tuple)

    def refresh(self) -> None:
        """Show the choices and the cases (LLFR-00270).

        Inputs: none.
        Outputs: none. A case that is still there keeps its
            progress, and a new one waits, as all do after New or Open
            (LLFR-00271).
        """
        if self.replaced_count_i != self.session_controller.replaced_count_i:
            self.replaced_count_i = self.session_controller.replaced_count_i
            self.progress_dict = {}
            self.model_count_dict = {}
            self.is_stopped_b = False
        session = self.session()
        reuse_tuple = (session.output_folder_path_str,
                       session.match_level_str, session.reuses_matrices_b)
        must_look_b = (reuse_tuple != self.reuse_tuple or any(
            case not in self.progress_dict for case in session.case_tuple))
        if reuse_tuple != self.reuse_tuple:
            # LLFR-00317: what was reused may not match any more.
            self.reuse_tuple = reuse_tuple
            self.progress_dict = {
                case: progress for case, progress
                in self.progress_dict.items() if not progress.is_reused_b}
        self.progress_dict = {
            case: self.progress_dict.get(case, CaseProgress())
            for case in session.case_tuple}
        # LLFR-00333: only the new ones are counted.
        count_dict = {**self.model_count_dict, **count_models([
            case for case in session.case_tuple
            if case not in self.model_count_dict])}
        self.model_count_dict = {case: count_dict[case]
                                 for case in session.case_tuple}
        if must_look_b and session.reuses_matrices_b:
            self.take_saved(self.waiting_list())
        self.show()

    def show(self) -> None:
        """Give the view what it shows (LLFR-00277, LLFR-00279).

        Inputs: none.
        Outputs: none.
        """
        self.view.show_execution(self.session(), ExecutionState(
            self.progress_dict, bool(self.new_cases()),
            not self.missing_list(), self.is_running_b, self.is_stopped_b,
            self.model_count_dict))

    def waiting_list(self) -> list:
        """List what the execution still has to run (LLFR-00290).

        Inputs: none.
        Outputs: the cases that wait, in their order.
        """
        return [case for case, progress
                in self.progress_dict.items()
                if progress.state_str == WAITING_STR]

    def missing_list(self) -> list:
        """List what the execution still needs (LLFR-00296).

        Inputs: none.
        Outputs: a sentence for each missing thing.
        """
        return missing_for_execution(
            self.session(), self.matlab_controller.find_matlab() is not None)

    def start_execution(self) -> None:
        """Start or continue the execution (LLFR-00290, LLFR-00295).

        Inputs: none.
        Outputs: none. The user is told why when it can't start
            (LLFR-00296).
        """
        if self.is_running_b:
            return
        missing_list = self.missing_list()
        if missing_list:
            self.show()
            self.view.show_problem("The execution can't start yet",
                                   "\n".join(missing_list))
            return
        has_waiting_b = bool(self.waiting_list())
        # LLFR-00350: what was reused may not match any more.
        self.progress_dict = {
            case: CaseProgress() if progress.is_reused_b else progress
            for case, progress in self.progress_dict.items()}
        run_list = (self.waiting_list() if has_waiting_b
                    else list(self.progress_dict))
        if self.session().reuses_matrices_b:
            run_list = self.take_saved(run_list)
            self.show()
        if not run_list:
            self.view.show_problem(
                "Nothing to create", "Every case reuses a saved SISO "
                "matrix. Untick Reuse to create them again.")
            return
        if not self.may_replace(run_list):
            return
        for case in run_list:
            self.progress_dict[case] = CaseProgress()
        # LLFR-00335: the files may have changed since the last count.
        self.model_count_dict.update(count_models(run_list))
        self.run_i += 1
        self.is_running_b = True
        self.is_stopped_b = False
        self.run_next()

    def may_replace(self, case_list: list) -> bool:
        """Ask before SISO matrix files are replaced (LLFR-00312).

        Inputs:
            case_list: the cases that will run.
        Outputs: True when there is nothing to replace or the user agrees.
        """
        output_path_str = self.session().output_folder_path_str
        count_i = len({
            path_str for case in case_list
            for path_str in target_paths(output_path_str, case)
            if os.path.exists(path_str)})
        return not count_i or self.view.confirm(
            "Replace the saved SISO matrices?",
            f"The execution creates again {count_i} SISO matrix file(s) "
            "of the output folder.", "Replace")

    def run_next(self) -> None:
        """Run the next case, one at a time (LLFR-00305).

        Inputs: none.
        Outputs: none. Without another one, the execution ends.
        """
        waiting_list = self.waiting_list()
        if not waiting_list:
            self.end_execution()
            return
        link = self.matlab_controller.current_link()
        if link is None:
            self.matlab_failed("The chosen MATLAB doesn't exist any more.")
            return
        case = waiting_list[0]
        self.set_progress(case, CaseProgress(RUNNING_STR))
        self.view.run_in_background(
            functools.partial(
                create_matrices, link,
                self.session().output_folder_path_str, case),
            functools.partial(self.case_ended, self.run_i, case))

    def case_ended(self, run_i: int, case: Case, path_tuple: tuple,
                   error: Exception) -> None:
        """Show how a case ended and go on (LLFR-00286).

        Inputs:
            run_i: the run that it belongs to.
            case: the case.
            path_tuple: the paths of its SISO matrix files, or None.
            error: why it failed, or None.
        Outputs: none.
        """
        if run_i != self.run_i:
            # LLFR-00289, LLFR-00291: the user stopped or cancelled it.
            return
        if isinstance(error, MatlabProblem):
            self.matlab_failed(str(error))
            return
        self.matlab_controller.report_start(False)
        if error is None:
            # LLFR-00287: until there are PNG files, the matrix is enough.
            self.set_progress(case, CaseProgress(
                DONE_STR, True, matrix_path_tuple=path_tuple))
        else:
            # LLFR-00298, LLFR-00329: the next one runs all the same.
            self.set_progress(case, CaseProgress(
                FAILED_STR, problem_str=reason_of(error)))
        self.run_next()

    def end_execution(self) -> None:
        """End the execution and name what failed (LLFR-00330).

        Inputs: none.
        Outputs: none.
        """
        self.is_running_b = False
        self.show()
        # Also those that failed before a stop.
        failed_list = [case for case, progress in self.progress_dict.items()
                       if progress.state_str == FAILED_STR]
        if failed_list:
            self.view.show_problem(
                f"{len(failed_list)} case(s) failed",
                "\n\n".join(
                    f"{folder_name(case.choice)}:\n"
                    f"{self.progress_dict[case].problem_str}"
                    for case in failed_list))

    def matlab_failed(self, reason_str: str) -> None:
        """Stop because MATLAB can't be started (LLFR-00331).

        Inputs:
            reason_str: why.
        Outputs: none. The play button tries again.
        """
        self.interrupt(True)
        self.matlab_controller.report_start(True)
        self.view.show_problem("MATLAB can't be started", reason_str)

    def interrupt(self, is_stopped_b: bool) -> None:
        """End the run at once (LLFR-00289).

        Inputs:
            is_stopped_b: True when it can continue later.
        Outputs: none. The case that was running waits again.
        """
        self.run_i += 1
        self.is_running_b = False
        self.is_stopped_b = is_stopped_b
        self.progress_dict = {
            case: CaseProgress()
            if progress.state_str == RUNNING_STR else progress
            for case, progress in self.progress_dict.items()}
        self.show()

    def stop_execution(self) -> None:
        """Stop the execution, to continue it later (LLFR-00290).

        Inputs: none.
        Outputs: none.
        """
        if self.is_running_b:
            self.interrupt(True)
            # LLFR-00326: nothing else ends what MATLAB is computing.
            self.matlab_controller.close()

    def cancel_execution(self) -> None:
        """Cancel the execution (LLFR-00291).

        Inputs: none.
        Outputs: none. The files stay while there are no documents
            (LLFR-00292).
        """
        was_running_b = self.is_running_b
        self.progress_dict = {case: CaseProgress()
                              for case in self.progress_dict}
        self.interrupt(False)
        if was_running_b:
            self.matlab_controller.close()

    def may_close(self) -> bool:
        """Ask before closing the app ends the execution (LLFR-00300).

        Inputs: none.
        Outputs: True when the app can close.
        """
        return not self.is_running_b or self.view.confirm(
            "Cancel the execution?",
            "The execution is still running. It is cancelled if plat "
            "closes.", "Cancel the execution and close")

    def take_saved(self, case_list: list) -> list:
        """Take the saved SISO matrices that match (LLFR-00314).

        Inputs:
            case_list: the cases to look for.
        Outputs: the cases without a match, which stay as they are.
        """
        session = self.session()
        match_dict = find_matches(session.output_folder_path_str, case_list,
                                  session.match_level_str)
        # LLFR-00335: the files may have changed since the last count.
        self.model_count_dict.update(count_models(case_list))
        self.progress_dict = {**self.progress_dict, **{
            case: CaseProgress(
                DONE_STR, True, is_reused_b=True,
                matrix_path_tuple=path_tuple)
            for case, path_tuple in match_dict.items()}}
        return [case for case in case_list if case not in match_dict]

    def set_reuse(self, is_ticked_b: bool) -> None:
        """Reuse the saved SISO matrices or not (LLFR-00315).

        Inputs:
            is_ticked_b: True when the box is ticked now.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session(), reuses_matrices_b=is_ticked_b))
        self.tell_unmatched()

    def tell_unmatched(self) -> None:
        """Name the cases that nothing can be reused for (LLFR-00316).

        Inputs: none.
        Outputs: none.
        """
        session = self.session()
        waiting_list = self.waiting_list()
        if (session.reuses_matrices_b and session.output_folder_path_str
                and waiting_list):
            self.view.show_problem(
                f"{len(waiting_list)} case(s) without a SISO matrix to "
                "reuse", "\n".join(self.unmatched_texts(waiting_list)))

    def unmatched_texts(self, case_list: list) -> list:
        """Name the cases without a matching SISO matrix (LLFR-00316).

        Inputs:
            case_list: the cases.
        Outputs: a line for each one, with the reason when only its linear
            models differ from those of a saved SISO matrix.
        """
        session = self.session()
        changed_dict = {}
        if session.match_level_str == HIGH_LEVEL_STR:
            # What only the high level refuses has other linear models.
            changed_dict = find_matches(session.output_folder_path_str,
                                        case_list, MEDIUM_LEVEL_STR)
        return [folder_name(case.choice) + (
            ": its linear models have changed"
            if case in changed_dict
            and self.model_count_dict[case] is not None else "")
            for case in case_list]

    def set_level(self, level_str: str) -> None:
        """Choose how strict the reuse is (LLFR-00322).

        Inputs:
            level_str: a level of model.session.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session(), match_level_str=level_str))
        self.tell_unmatched()

    def add_cases(self) -> None:
        """Add the cases of the batches to the list (LLFR-00266).

        Inputs: none.
        Outputs: none. Those already there keep their place (LLFR-00267).
        """
        self.change_cases(tuple(dict.fromkeys(
            self.session().case_tuple + self.new_cases())))

    def remove_cases(self, position_list: list) -> None:
        """Remove cases from the list (LLFR-00281).

        Inputs:
            position_list: their positions.
        Outputs: none. The others keep their order.
        """
        self.change_cases(tuple(
            case for position_i, case
            in enumerate(self.session().case_tuple)
            if position_i not in position_list))

    def change_cases(self, case_tuple: tuple) -> None:
        """Put another list in the session (LLFR-00275).

        Inputs:
            case_tuple: the Case objects.
        Outputs: none.
        """
        self.session_controller.change_session(dataclasses.replace(
            self.session(), case_tuple=case_tuple))

    def set_progress(self, case: Case,
                     progress: CaseProgress) -> None:
        """Show how the execution of a case goes (LLFR-00286).

        Inputs:
            case: one of progress_dict. Another one, which the
                user removed meanwhile, is ignored.
            progress: its state and its check marks.
        Outputs: none.
        """
        if case in self.progress_dict:
            self.progress_dict = {**self.progress_dict,
                                  case: progress}
            self.show()

    def choose_output_folder(self) -> None:
        """Let the user choose where the results go (LLFR-00258).

        Inputs: none.
        Outputs: none.
        """
        path_str = self.view.ask_output_folder()
        if path_str:
            self.session_controller.change_session(dataclasses.replace(
                self.session(), output_folder_path_str=path_str))

    def set_option(self, field_str: str, is_ticked_b: bool) -> None:
        """Tick or untick an option (LLFR-00262).

        Inputs:
            field_str: the name of its field in ExecutionOptions.
            is_ticked_b: True when it is ticked now.
        Outputs: none.
        """
        session = self.session()
        self.session_controller.change_session(dataclasses.replace(
            session, options=dataclasses.replace(
                session.options, **{field_str: is_ticked_b})))
