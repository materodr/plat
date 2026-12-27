"""Controller of the execute panel.

It never imports Qt (COR-00010): the view is any object with the
functions that ExecutionController lists.
"""

import dataclasses
import datetime
import functools
import os

from controller.matlab_controller import MatlabController
from controller.session_controller import SessionController
from model.analysis_manager import run_analyses
from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR, Case, CaseProgress,
    ExecutionState, combine, missing_for_execution)
from model.files import reason_of
from model.matlab_link import MatlabProblem
from model.order import place_items
from model.result_files import (
    date_text, files_of_run, find_results, remove_empty_folders)
from model.session import (
    HIGH_LEVEL_STR, MEDIUM_LEVEL_STR, Session, with_cases)
from model.siso_matrix import (
    count_models, create_matrices, find_matches, folder_name)

# LLFR-00411: the answers of ask_old_files besides "cancel".
CLEAR_ANSWER_STR = "clear"
KEEP_ANSWER_STR = "keep"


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
            ask_old_files(clear_count_i, reused_count_i) -> "clear",
                "keep" or "cancel";
            move_to_trash(path_list) -> the paths that couldn't be moved;
            run_in_background(task, when_done) -> none, as in
                AnalysisController.

    Attributes:
        progress_dict: the CaseProgress of each Case, in
            the order of the list.
        model_count_dict: the number of linear models of each case, or
            None when its files can't be used.
        is_running_b, is_paused_b: True while the execution runs, and
            after a pause.
        folder_index_dict: the indexes that this execution created, by
            the path of their folder (LLFR-00421).
        execution_listener_list: functions without inputs, called after
            the execution or its cases change.
        busy_reason: a function without inputs that says which other task
            keeps the execution from starting, or "" (LLFR-00479).
        written_dict: the case of each file of results that it gave
            (LLFR-00429).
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
        self.is_paused_b = False
        self.run_i = 0
        self.execution_listener_list = []
        self.busy_reason = str
        self.folder_index_dict = {}
        self.written_dict = {}
        self.reuse_tuple = ()
        self.disabled_tuple = ()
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
        """Combine the two sets as they are now (LLFR-00278).

        Inputs: none.
        Outputs: the Case objects, also those already in the list.
        """
        session = self.session()
        return combine(session.filter_set_tuple,
                       session.analysis_set_tuple)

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
            self.is_paused_b = False
        session = self.session()
        reuse_tuple = (session.output_folder_path_str,
                       session.match_level_str, session.reuses_matrices_b)
        must_look_b = (reuse_tuple != self.reuse_tuple or any(
            case not in self.progress_dict or (
                case in self.disabled_tuple
                and case not in session.disabled_case_tuple)
            for case in session.case_tuple))
        self.disabled_tuple = session.disabled_case_tuple
        if reuse_tuple != self.reuse_tuple:
            # LLFR-00317: what was reused may not match any more. What a
            # pause left belongs to the output folder of that execution.
            has_moved_b = reuse_tuple[:1] != self.reuse_tuple[:1]
            self.reuse_tuple = reuse_tuple
            self.progress_dict = {
                case: progress for case, progress
                in self.progress_dict.items() if not progress.is_reused_b
                and not (has_moved_b and self.has_own_matrix(case))}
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
            not self.missing_list(), self.is_running_b, self.is_paused_b,
            self.model_count_dict, self.session().disabled_case_tuple))
        # LLFR-00470: the documentation waits for the execution.
        for listener in self.execution_listener_list:
            listener()

    def waiting_list(self) -> list:
        """List what the execution still has to run (LLFR-00290).

        Inputs: none.
        Outputs: the cases that wait, in their order.
        """
        return [case for case in self.enabled_list()
                if self.progress_dict[case].state_str == WAITING_STR]

    def has_own_matrix(self, case: Case) -> bool:
        """Tell whether a pause left a new SISO matrix (LLFR-00425).

        Inputs:
            case: the case.
        Outputs: True when it waits only for its analyses, with files
            that this execution created and that still exist.
        """
        progress = self.progress_dict[case]
        return (progress.state_str == WAITING_STR and progress.has_matrix_b
                and not progress.is_reused_b
                and all(map(os.path.isfile, progress.matrix_path_tuple)))

    def enabled_list(self) -> list:
        """List the cases that aren't disabled (LLFR-00397).

        Inputs: none.
        Outputs: the cases, in their order.
        """
        disabled_tuple = self.session().disabled_case_tuple
        return [case for case in self.progress_dict
                if case not in disabled_tuple]

    def missing_list(self) -> list:
        """List what the execution still needs (LLFR-00296).

        Inputs: none.
        Outputs: a sentence for each missing thing.
        """
        missing_list = missing_for_execution(
            self.session(), self.matlab_controller.find_matlab() is not None)
        busy_str = self.busy_reason()
        return missing_list + ([busy_str] if busy_str else [])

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
        old_progress_dict = self.progress_dict
        run_list = self.waiting_list()
        # LLFR-00413: the files are those of this same execution.
        continues_b = self.is_paused_b and bool(run_list)
        run_list = run_list or self.enabled_list()
        if self.session().reuses_matrices_b:
            # LLFR-00350: what was reused may not match any more.
            self.take_saved(run_list)
        else:
            self.progress_dict = {**self.progress_dict, **{
                case: CaseProgress() for case in run_list
                if not self.has_own_matrix(case)}}
        if not continues_b and not self.settle_old_files(
                run_list, old_progress_dict):
            self.progress_dict = old_progress_dict
            self.show()
            return
        # LLFR-00335: the files may have changed since the last count.
        self.model_count_dict.update(count_models(run_list))
        if not continues_b:
            # LLFR-00421: another execution reads the models again.
            self.folder_index_dict = {}
            self.written_dict = {}
        self.run_i += 1
        self.is_running_b = True
        self.is_paused_b = False
        self.run_next()

    def settle_old_files(self, run_list: list,
                         old_progress_dict: dict) -> bool:
        """Ask about the files of earlier executions (HLFR-00136).

        Inputs:
            run_list: the cases that will run.
            old_progress_dict: the progress before the click on play.
        Outputs: True when the execution can start (LLFR-00411).
        """
        # LLFR-00412: what the other cases show stays there.
        kept_set = set()
        for case, progress in old_progress_dict.items():
            if case not in run_list:
                kept_set |= files_of_run(progress.matrix_path_tuple,
                                         progress.date_str)
        # HLFR-00137: empty while the reuse is unticked.
        reused_set = {
            path_str for case in run_list
            for path_str in self.progress_dict[case].matrix_path_tuple}
        clear_list = [
            path_str for path_str
            in find_results(self.session().output_folder_path_str)
            if path_str not in kept_set | reused_set]
        if not clear_list:
            return True
        answer_str = self.view.ask_old_files(
            len(clear_list), len(reused_set)
            if self.session().reuses_matrices_b else None)
        if answer_str != CLEAR_ANSWER_STR:
            return answer_str == KEEP_ANSWER_STR
        failed_list = self.view.move_to_trash(clear_list)
        remove_empty_folders(clear_list)
        if failed_list:
            self.view.show_problem(
                "The execution didn't start",
                f"{len(failed_list)} file(s) can't be moved to the trash:\n"
                + "\n".join(failed_list))
        return not failed_list

    def run_next(self) -> None:
        """Run the next case, one at a time (LLFR-00305).

        Inputs: none.
        Outputs: none. Without another one, the execution ends.
        """
        waiting_list = self.waiting_list()
        if not waiting_list:
            self.end_execution()
            return
        # LLFR-00424: first all that needs MATLAB.
        case = next((case for case in waiting_list
                     if not self.progress_dict[case].has_matrix_b), None)
        if case is None:
            # LLFR-00354: only the analyses are missing.
            self.start_analyses(waiting_list[0])
            return
        # LLFR-00407: one date for all its files.
        date_str = date_text(datetime.datetime.now())
        link = self.matlab_controller.current_link()
        if link is None:
            self.matlab_failed("The chosen MATLAB doesn't exist any more.")
            return
        self.set_progress(case, CaseProgress(RUNNING_STR,
                                             date_str=date_str))
        self.view.run_in_background(
            functools.partial(
                create_matrices, link,
                self.session().output_folder_path_str, case, date_str),
            functools.partial(self.matrix_ended, self.run_i, case))

    def matrix_ended(self, run_i: int, case: Case, path_tuple: tuple,
                     error: Exception) -> None:
        """Show that a SISO matrix is created and go on (LLFR-00286).

        Inputs:
            run_i: the run that it belongs to.
            case: the case.
            path_tuple: the paths of its SISO matrix files, or None.
            error: why it failed, or None.
        Outputs: none.
        """
        if run_i != self.run_i:
            # LLFR-00289, LLFR-00291: the user paused or cancelled it.
            return
        if isinstance(error, MatlabProblem):
            self.matlab_failed(str(error))
            return
        self.matlab_controller.report_start(False)
        if case not in self.progress_dict:
            # LLFR-00387: another case took its place meanwhile.
            self.run_next()
            return
        if error is not None:
            # LLFR-00412: a manager before the one that failed has a file.
            self.set_progress(case, dataclasses.replace(
                self.progress_dict[case], matrix_path_tuple=getattr(
                    error, "created_path_tuple", ())))
            self.case_failed(case, error)
            return
        # LLFR-00424: its analyses wait for the other SISO matrices.
        self.set_progress(case, CaseProgress(
            has_matrix_b=True, matrix_path_tuple=path_tuple,
            date_str=self.progress_dict[case].date_str))
        self.run_next()

    def start_analyses(self, case: Case) -> None:
        """Run the analyses of a case (LLFR-00357).

        Inputs:
            case: a case that has its SISO matrices.
        Outputs: none.
        """
        progress = self.progress_dict[case]
        # LLFR-00407: a reused matrix has no date of this execution.
        date_str = progress.date_str or date_text(datetime.datetime.now())
        self.set_progress(case, dataclasses.replace(
            progress, state_str=RUNNING_STR, date_str=date_str))
        self.run_step(case, run_analyses(
            case, progress.matrix_path_tuple, self.session().options,
            date_str, self.folder_index_dict, self.written_dict))

    def run_step(self, case: Case, step_iterator) -> None:
        """Analyse one more SISO system (LLFR-00357).

        Inputs:
            case: the case.
            step_iterator: what run_analyses gave. Each step runs away
                from the window, so that a pause ends it soon.
        Outputs: none.
        """
        self.view.run_in_background(
            functools.partial(next, step_iterator, None),
            functools.partial(self.step_ended, self.run_i, case,
                              step_iterator))

    def step_ended(self, run_i: int, case: Case, step_iterator,
                   analysed_i: int, error: Exception) -> None:
        """Show how far the analyses are and go on (LLFR-00287).

        Inputs:
            run_i: the run that the step belongs to.
            case, step_iterator: see run_step.
            analysed_i: the number of SISO systems analysed, or None when
                all the files of the case are created.
            error: why the case failed, or None.
        Outputs: none.
        """
        if run_i != self.run_i:
            return
        if case not in self.progress_dict:
            # LLFR-00387: another case took its place meanwhile.
            self.run_next()
            return
        progress = self.progress_dict[case]
        if error is not None:
            self.case_failed(case, error)
        elif analysed_i is None:
            self.set_progress(case, dataclasses.replace(
                progress, state_str=DONE_STR))
            self.run_next()
        else:
            self.set_progress(case, dataclasses.replace(
                progress,
                # LLFR-00390: only the option creates them.
                has_plots_b=(self.session().options.saves_plots_b
                             and analysed_i == case.siso_count())))
            self.run_step(case, step_iterator)

    def case_failed(self, case: Case, error: Exception) -> None:
        """Mark a case as failed and run the next (LLFR-00298).

        Inputs:
            case: the case.
            error: why it failed (LLFR-00329).
        Outputs: none.
        """
        self.set_progress(case, dataclasses.replace(
            self.progress_dict[case], state_str=FAILED_STR,
            problem_str=reason_of(error)))
        self.run_next()

    def end_execution(self) -> None:
        """End the execution and name what failed (LLFR-00330).

        Inputs: none.
        Outputs: none.
        """
        self.is_running_b = False
        self.show()
        # Also those that failed before a pause.
        failed_list = [case for case in self.enabled_list()
                       if self.progress_dict[case].state_str == FAILED_STR]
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

    def interrupt(self, is_paused_b: bool) -> None:
        """End the run at once (LLFR-00289).

        Inputs:
            is_paused_b: True when it can continue later.
        Outputs: none. The case that was running waits again.
        """
        self.run_i += 1
        self.is_running_b = False
        self.is_paused_b = is_paused_b
        self.progress_dict = {
            case: progress.waiting_again(is_paused_b)
            if progress.state_str == RUNNING_STR else progress
            for case, progress in self.progress_dict.items()}
        self.show()

    def pause_execution(self) -> None:
        """Pause the execution, to continue it later (LLFR-00290).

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
        Outputs: none. The files stay (LLFR-00292).
        """
        was_running_b = self.is_running_b
        self.progress_dict = {
            case: progress.waiting_again()
            for case, progress in self.progress_dict.items()}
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

    def take_saved(self, case_list: list) -> None:
        """Take the saved SISO matrices that match (LLFR-00314).

        Inputs:
            case_list: the cases to look for.
        Outputs: none. All of them wait, those with a match with the check
            mark of the SISO matrix (LLFR-00354). What a paused execution
            created stays.
        """
        session = self.session()
        case_list = [case for case in case_list
                     if not self.has_own_matrix(case)]
        match_dict = find_matches(session.output_folder_path_str, case_list,
                                  session.match_level_str)
        # LLFR-00335: the files may have changed since the last count.
        self.model_count_dict.update(count_models(case_list))
        self.progress_dict = {**self.progress_dict, **{
            case: CaseProgress(
                has_matrix_b=case in match_dict,
                is_reused_b=case in match_dict,
                matrix_path_tuple=match_dict.get(case, ()))
            for case in case_list}}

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
        waiting_list = [case for case in self.waiting_list()
                        if not self.progress_dict[case].has_matrix_b]
        if (session.reuses_matrices_b and session.output_folder_path_str
                and waiting_list):
            self.view.show_problem(
                f"{len(waiting_list)} case(s) without a SISO matrix to "
                "reuse", "\n".join(self.unmatched_texts(waiting_list)))

    def unmatched_texts(self, case_list: list) -> list:
        """Name the cases without a matching SISO matrix (LLFR-00316).

        Inputs:
            case_list: the cases.
        Outputs: a line for each one, with the reason when it is known:
            its linear models differ from those of a saved SISO matrix
            (LLFR-00349), or the matrix has no numbers (LLFR-00385).
        """
        session = self.session()
        find = functools.partial(
            find_matches, session.output_folder_path_str, case_list,
            needs_numbers_b=False)
        old_dict = find(session.match_level_str)
        changed_dict = {}
        if session.match_level_str == HIGH_LEVEL_STR:
            # What only the high level refuses has other linear models.
            changed_dict = find(MEDIUM_LEVEL_STR)
        line_list = []
        for case in case_list:
            reason_str = ""
            if case in old_dict:
                reason_str = (": its SISO matrix was saved by an earlier "
                              "version of plat")
            elif (case in changed_dict
                  and self.model_count_dict[case] is not None):
                reason_str = ": its linear models have changed"
            line_list.append(folder_name(case.choice) + reason_str)
        return line_list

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
        """Add the cases of the sets to the list (LLFR-00266).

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

    def place_cases(self, position_list: list, row_i: int) -> None:
        """Move cases to another place of the list (LLFR-00527).

        Inputs:
            position_list: their positions.
            row_i: the position before which they go, or the number of
                cases.
        Outputs: none. Nothing moves during the execution (LLFR-00530).
        """
        case_list = list(self.session().case_tuple)
        if not self.is_running_b:
            self.change_cases(tuple(place_items(
                case_list, {case_list[position_i]
                            for position_i in position_list}, row_i)))

    def remove_analysis(self, case_i: int, analysis_i: int) -> None:
        """Remove one analysis from one case (LLFR-00401).

        Inputs:
            case_i: the position of the case.
            analysis_i: the position of the analysis in the case.
        Outputs: none. It makes another case, which waits (LLFR-00403);
            without any analysis, the case leaves the list (LLFR-00404).
        """
        session = self.session()
        case_list = [(case, case in session.disabled_case_tuple)
                     for case in session.case_tuple]
        case, is_disabled_b = case_list[case_i]
        kept_tuple = tuple(
            element for position_i, element in enumerate(case.analysis_tuple)
            if position_i != analysis_i)
        case_list[case_i:case_i + 1] = [
            (dataclasses.replace(case, analysis_tuple=kept_tuple),
             is_disabled_b)] if kept_tuple else []
        self.session_controller.change_session(
            with_cases(session, case_list))

    def change_cases(self, case_tuple: tuple) -> None:
        """Put another list in the session (LLFR-00275).

        Inputs:
            case_tuple: the Case objects.
        Outputs: none.
        """
        session = self.session()
        self.session_controller.change_session(with_cases(session, [
            (case, case in session.disabled_case_tuple)
            for case in case_tuple]))

    def disable_cases(self, position_list: list,
                      is_disabled_b: bool) -> None:
        """Disable or enable cases (LLFR-00394, LLFR-00395).

        Inputs:
            position_list: their positions.
            is_disabled_b: True to disable them.
        Outputs: none. Their progress stays for later (LLFR-00396).
        """
        session = self.session()
        self.session_controller.change_session(with_cases(session, [
            (case, is_disabled_b if position_i in position_list
             else case in session.disabled_case_tuple)
            for position_i, case in enumerate(session.case_tuple)]))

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
