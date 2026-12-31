"""Controller of the execute panel.

It never imports Qt (COR-00010): the view is any object with the
functions that ExecutionController lists.
"""

import dataclasses
import datetime
import functools
import os

from controller.index_controller import ask_prefixed_path
from controller.matlab_controller import MatlabController
from controller.session_controller import (
    DISCARD_ANSWER_STR, SAVE_ANSWER_STR, SessionController)
from model.analysis_manager import run_analyses
from model.execution import (
    DONE_STR, FAILED_STR, RUNNING_STR, WAITING_STR, Case, CaseProgress,
    ExecutionState, combine, missing_for_execution)
from model.execution_batch_file import (
    BATCH_PREFIX_STR, read_execution_batch, write_execution_batch)
from model.files import FileProblem, reason_of
from model.matlab_link import MatlabProblem
from model.matrix_match import MatrixMatch, find_matches, reason_text
from model.matrix_versions import changed_versions
from model.order import place_items
from model.result_files import (
    date_text, files_of_run, find_results, remove_empty_folders)
from model.session import Session, with_cases
from model.siso_matrix import count_models, create_matrices, case_text

# LLFR-00411: the answers of ask_old_files besides "cancel".
CLEAR_ANSWER_STR = "clear"
KEEP_ANSWER_STR = "keep"
# LLFR-00673: those of ask_changed_versions besides "cancel".
REUSE_ANSWER_STR = "reuse"
CREATE_ANSWER_STR = "create"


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
            ask_batch_to_save(path_str) and ask_batch_to_open() -> the
                path chosen, or "";
            ask_unsaved_batch() -> an answer of session_controller;
            ask_replacement(path_str) and
            ask_remove_all(list_name_str, count_i) -> True or False;
            show_file_problem(path_str, reason_str) -> none;
            ask_old_files(clear_count_i, reused_count_i) -> "clear",
                "keep" or "cancel";
            ask_changed_versions(text_list) -> "reuse", "create" or
                "cancel", with a text for each group of cases;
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
        match_dict: the MatrixMatch of the cases, from the last search.
        check_tuple: while the versions are read, the progress and
            is_paused_b before the click on play; None otherwise.
        accepted_dict: the paths that the user reuses in this execution
            whatever changed, by case; () to create them again
            (LLFR-00677).
        batch_path_str: the last execution batch file, or "".
        when_ended: what the full run does when the execution ends, a
            function of the title and the text about the failed cases, or
            None outside a full run (HLFR-00220).
        when_refused: a function without inputs, called when the user
            cancels a question of the start, or None. The full run sets it
            for its first click (LLFR-00676).
        old_files_answer_str: what the user answered about the old files
            since the click on play, or "" (LLFR-00866).
        told_file_set: the paths of the files that the user was told would
            be cleared.
        is_settling_b: True while the user is asked about the old files,
            before the execution runs (HLFR-00136).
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
        self.batch_path_str = ""
        self.when_ended = None
        self.when_refused = None
        self.is_settling_b = False
        self.old_files_answer_str = ""
        self.told_file_set = set()
        self.execution_listener_list = []
        self.busy_reason = str
        self.folder_index_dict = {}
        self.written_dict = {}
        self.match_dict = {}
        self.check_tuple = None
        self.accepted_dict = {}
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
            self.batch_path_str = ""
            self.forget_progress()
        session = self.session()
        reuse_tuple = (session.output_folder_path_str,
                       session.reuses_matrices_b)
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

    def forget_progress(self) -> None:
        """Make every case wait again (LLFR-00271, LLFR-00590).

        Inputs: none.
        Outputs: none.
        """
        self.progress_dict = {}
        self.model_count_dict = {}
        self.accepted_dict = {}
        self.is_paused_b = False

    def show(self) -> None:
        """Give the view what it shows (LLFR-00277, LLFR-00279).

        Inputs: none.
        Outputs: none.
        """
        self.view.show_execution(self.session(), self.state())
        # LLFR-00470: the documentation waits for the execution.
        for listener in self.execution_listener_list:
            listener()

    def state(self) -> ExecutionState:
        """Gather what the views show (LLFR-00277, LLFR-00710).

        Inputs: none.
        Outputs: the ExecutionState.
        """
        return ExecutionState(
            self.progress_dict, bool(self.new_cases()),
            not self.missing_list(), self.is_running_b, self.is_paused_b,
            self.model_count_dict, self.session().disabled_case_tuple,
            self.check_tuple is not None, self.when_ended is not None,
            self.is_settling_b)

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

    def missing_list(self, needs_folder_b: bool = True) -> list:
        """List what the execution still needs (LLFR-00296).

        Inputs:
            needs_folder_b: False for a full run, which chooses the output
                folder itself (LLFR-00695).
        Outputs: a sentence for each missing thing.
        """
        missing_list = missing_for_execution(
            self.session(), needs_folder_b,
            self.matlab_controller.find_matlab() is not None)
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
        if not continues_b:
            self.accepted_dict = {}
            self.old_files_answer_str = ""
            self.told_file_set = set()
        if self.session().reuses_matrices_b:
            # LLFR-00350: what was reused may not match any more.
            self.take_saved(run_list)
        else:
            self.progress_dict = {**self.progress_dict, **{
                case: CaseProgress() for case in run_list
                if not self.has_own_matrix(case)}}
        self.check_or_run(run_list, old_progress_dict, continues_b)

    def check_or_run(self, run_list: list, old_progress_dict: dict,
                     continues_b: bool) -> None:
        """Run the cases, after a check of what they reuse (LLFR-00672).

        Inputs:
            run_list, old_progress_dict, continues_b: see begin_run.
        Outputs: none.
        """
        # LLFR-00677: only what the user hasn't answered about.
        path_dict = {
            case: self.progress_dict[case].matrix_path_tuple
            for case in run_list if self.progress_dict[case].is_reused_b
            and self.accepted_dict.get(case)
            != self.progress_dict[case].matrix_path_tuple}
        if path_dict:
            # LLFR-00866: the check may have to wait for MATLAB.
            if not continues_b and not self.asks_first(run_list,
                                                       old_progress_dict):
                return
            self.check_versions(path_dict, run_list, old_progress_dict,
                                continues_b)
        else:
            self.begin_run(run_list, old_progress_dict, continues_b)

    def check_versions(self, path_dict: dict, run_list: list,
                       old_progress_dict: dict, continues_b: bool) -> None:
        """Look for what changed in the reused matrices (LLFR-00672).

        Inputs:
            path_dict: the paths of the SISO matrices of each case.
            run_list, old_progress_dict, continues_b: see begin_run.
        Outputs: none. It waits for MATLAB away from the window.
        """
        link = self.matlab_controller.current_link()
        self.run_i += 1
        self.check_tuple = (old_progress_dict, self.is_paused_b)
        self.is_running_b = True
        self.is_paused_b = False
        self.show()
        self.view.run_in_background(
            functools.partial(changed_versions, link, path_dict),
            functools.partial(self.versions_checked, self.run_i, path_dict,
                              continues_b))

    def versions_checked(self, run_i: int, path_dict: dict,
                         continues_b: bool, reason_dict: dict,
                         error: Exception) -> None:
        """Ask about what may have changed, and go on (LLFR-00672).

        Inputs:
            run_i: the run that the check belongs to.
            path_dict, continues_b: see check_versions.
            reason_dict: what changed_versions gave, or None.
            error: why the versions can't be read, or None.
        Outputs: none.
        """
        if run_i != self.run_i:
            # The user paused or cancelled it.
            return
        if error is not None:
            if isinstance(error, MatlabProblem):
                self.matlab_failed(str(error))
                return
            # Nothing tells that the matrices are still right.
            reason_dict = dict.fromkeys(path_dict, (reason_of(error),))
        answer_str = REUSE_ANSWER_STR
        if reason_dict:
            answer_str = self.view.ask_changed_versions(
                grouped_texts(reason_dict))
        if (run_i != self.run_i
                or answer_str not in (REUSE_ANSWER_STR, CREATE_ANSWER_STR)):
            if run_i == self.run_i:
                # LLFR-00676: as before the click on play.
                self.interrupt(True)
                self.refuse()
            return
        self.accepted_dict = {**self.accepted_dict, **path_dict}
        if answer_str == CREATE_ANSWER_STR:
            # LLFR-00675: MATLAB creates them in this execution.
            self.accepted_dict.update(dict.fromkeys(reason_dict, ()))
            self.progress_dict = self.current_progress({
                **self.progress_dict,
                **dict.fromkeys(reason_dict, CaseProgress())})
        old_progress_dict, self.is_paused_b = self.check_tuple
        self.check_tuple = None
        self.is_running_b = False
        # LLFR-00387: other cases may have taken the place of some, and
        # what those reuse isn't checked yet.
        self.check_or_run(self.waiting_list(),
                          self.current_progress(old_progress_dict),
                          continues_b)

    def current_progress(self, progress_dict: dict) -> dict:
        """Keep only the progress of the cases of the list (LLFR-00387).

        Inputs:
            progress_dict: a progress from before the list changed.
        Outputs: the progress of each case of the list, in its order. A
            case that isn't in progress_dict waits.
        """
        return {case: progress_dict.get(case, CaseProgress())
                for case in self.session().case_tuple}

    def begin_run(self, run_list: list, old_progress_dict: dict,
                  continues_b: bool) -> None:
        """Settle the old files and run the cases (LLFR-00290).

        Inputs:
            run_list: the cases that will run.
            old_progress_dict: the progress before the click on play.
            continues_b: True after a pause (LLFR-00413).
        Outputs: none.
        """
        self.is_settling_b = True
        try:
            can_run_b = continues_b or self.settle_old_files(
                run_list, old_progress_dict)
        finally:
            self.is_settling_b = False
        if not can_run_b:
            self.stay_as_before(old_progress_dict)
            return
        self.when_refused = None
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

    def asks_first(self, run_list: list, old_progress_dict: dict) -> bool:
        """Ask about the old files before the versions (LLFR-00866).

        Inputs:
            run_list, old_progress_dict: see begin_run.
        Outputs: False when the user cancels. The files stay until the
            cases run (LLFR-00868).
        """
        self.is_settling_b = True
        try:
            is_answered_b = self.ask_old_files(
                *self.old_files(run_list, old_progress_dict))
        finally:
            self.is_settling_b = False
        if not is_answered_b:
            self.stay_as_before(old_progress_dict)
        return is_answered_b

    def stay_as_before(self, old_progress_dict: dict) -> None:
        """Go back to before the click on play (LLFR-00411).

        Inputs:
            old_progress_dict: see begin_run.
        Outputs: none.
        """
        self.progress_dict = self.current_progress(old_progress_dict)
        self.show()
        self.refuse()

    def refuse(self) -> None:
        """Tell that the user cancelled the start (LLFR-00676).

        Inputs: none.
        Outputs: none.
        """
        when_refused, self.when_refused = self.when_refused, None
        if when_refused is not None:
            when_refused()

    def old_files(self, run_list: list, old_progress_dict: dict) -> tuple:
        """Find the files of earlier executions (LLFR-00408).

        Inputs:
            run_list: the cases that will run.
            old_progress_dict: the progress before the click on play.
        Outputs: the paths that can be cleared and the number of SISO
            matrices that are reused.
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
        return clear_list, len(reused_set)

    def ask_old_files(self, clear_list: list, reused_count_i: int) -> bool:
        """Ask about the old files that the user can lose (HLFR-00136).

        A second question comes only when there are more files to clear
        than the user was told (LLFR-00415).

        Inputs:
            clear_list, reused_count_i: see old_files.
        Outputs: False when the user cancels.
        """
        if (self.old_files_answer_str == KEEP_ANSWER_STR
                or set(clear_list) <= self.told_file_set):
            return True
        # LLFR-00867: the progress window of the check goes away.
        self.show()
        answer_str = self.view.ask_old_files(
            len(clear_list), reused_count_i
            if self.session().reuses_matrices_b else None)
        if answer_str not in (CLEAR_ANSWER_STR, KEEP_ANSWER_STR):
            return False
        self.old_files_answer_str = answer_str
        self.told_file_set = set(clear_list)
        return True

    def settle_old_files(self, run_list: list,
                         old_progress_dict: dict) -> bool:
        """Do what the user wants with the old files (LLFR-00868).

        Inputs:
            run_list, old_progress_dict: see old_files.
        Outputs: True when the execution can start (LLFR-00411).
        """
        # LLFR-00675: a matrix that is created again isn't reused now.
        clear_list, reused_count_i = self.old_files(run_list,
                                                    old_progress_dict)
        if not self.ask_old_files(clear_list, reused_count_i):
            return False
        if self.old_files_answer_str != CLEAR_ANSWER_STR or not clear_list:
            return True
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
                self.session().output_folder_path_str, case, date_str,
                self.folder_index_dict),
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
            date_str, self.folder_index_dict, self.written_dict,
            self.session().custom_path_str))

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
        self.accepted_dict = {}
        when_ended, self.when_ended = self.when_ended, None
        self.show()
        # Also those that failed before a pause.
        failed_list = [case for case in self.enabled_list()
                       if self.progress_dict[case].state_str == FAILED_STR]
        title_str = f"{len(failed_list)} case(s) failed"
        text_str = "\n\n".join(
            f"{case_text(case)}:\n{self.progress_dict[case].problem_str}"
            for case in failed_list)
        if when_ended is not None:
            # LLFR-00701: the full run tells it at its end.
            when_ended(title_str, text_str)
        elif failed_list:
            self.view.show_problem(title_str, text_str)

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
        if self.check_tuple is not None:
            # LLFR-00676: nothing has run since the click on play.
            old_progress_dict, was_paused_b = self.check_tuple
            self.progress_dict = self.current_progress(old_progress_dict)
            is_paused_b = is_paused_b and was_paused_b
            self.check_tuple = None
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
        self.accepted_dict = {}
        self.interrupt(False)
        self.progress_dict = {
            case: progress.waiting_again()
            for case, progress in self.progress_dict.items()}
        self.show()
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
        self.match_dict = find_matches(session.output_folder_path_str,
                                       case_list)
        # LLFR-00677: those that the user wants to create again.
        path_dict = {
            case: match.path_tuple for case, match in self.match_dict.items()
            if match.path_tuple and self.accepted_dict.get(case) != ()}
        # LLFR-00335: the files may have changed since the last count.
        self.model_count_dict.update(count_models(case_list))
        self.progress_dict = {**self.progress_dict, **{
            case: CaseProgress(
                has_matrix_b=case in path_dict,
                is_reused_b=case in path_dict,
                matrix_path_tuple=path_dict.get(case, ()))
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
                "reuse", "\n".join(
                    # LLFR-00349: with what a saved one lacks.
                    reason_text(case, self.match_dict.get(
                        case, MatrixMatch())) for case in waiting_list))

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

    def remove_all(self) -> None:
        """Empty the execution batch after a question (LLFR-00577).

        Inputs: none.
        Outputs: none. Nothing changes when the user cancels (LLFR-00579).
        """
        count_i = len(self.session().case_tuple)
        if count_i and self.view.ask_remove_all("execution batch", count_i):
            self.change_cases(())

    # The file of the execution batch

    def save_batch(self) -> bool:
        """Save the execution batch to its own file (LLFR-00586).

        Inputs: none.
        Outputs: True when it was saved.
        """
        # LLFR-00588, LLFR-00592: the name of the file.
        path_str = ask_prefixed_path(
            self.view.ask_batch_to_save(self.batch_path_str),
            BATCH_PREFIX_STR, self.view.ask_replacement)
        if not path_str:
            return False
        session = self.session()
        batch_tuple = (session.case_tuple, session.disabled_case_tuple)
        try:
            write_execution_batch(path_str, *batch_tuple)
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return False
        self.batch_path_str = path_str
        self.session_controller.saved_batch_tuple = batch_tuple
        return True

    def may_leave_batch(self) -> bool:
        """Ask before unsaved changes of the batch are lost (LLFR-00591).

        Inputs: none.
        Outputs: True when the execution batch can be replaced.
        """
        session = self.session()
        if ((session.case_tuple, session.disabled_case_tuple)
                == self.session_controller.saved_batch_tuple):
            return True
        answer_str = self.view.ask_unsaved_batch()
        if answer_str == SAVE_ANSWER_STR:
            return self.save_batch()
        return answer_str == DISCARD_ANSWER_STR

    def open_batch(self) -> None:
        """Replace the execution batch with that of a file (LLFR-00590).

        Inputs: none.
        Outputs: none. Nothing changes while the execution runs, when the
            user cancels, when the file isn't an execution batch
            (LLFR-00589) or when a missing file isn't found (LLFR-00594).
        """
        if self.is_running_b or not self.may_leave_batch():
            return
        path_str = self.view.ask_batch_to_open()
        if not path_str:
            return
        try:
            saved_session = with_cases(Session(),
                                       read_execution_batch(path_str))
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        # LLFR-00593: the user says where each missing file is now.
        session = self.session_controller.find_moved_files(saved_session)
        if session is None:
            return
        self.batch_path_str = path_str
        self.session_controller.saved_batch_tuple = (
            saved_session.case_tuple, saved_session.disabled_case_tuple)
        self.forget_progress()
        self.session_controller.change_session(dataclasses.replace(
            self.session(), case_tuple=session.case_tuple,
            disabled_case_tuple=session.disabled_case_tuple))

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


def grouped_texts(reason_dict: dict) -> list:
    """Write what may have changed in the reused matrices (LLFR-00674).

    Inputs:
        reason_dict: a tuple of reasons for each case.
    Outputs: a text for each group of cases with the same reasons.
    """
    group_dict = {}
    for case, reason_tuple in reason_dict.items():
        name_list = group_dict.setdefault(reason_tuple, [])
        if case_text(case) not in name_list:
            name_list.append(case_text(case))
    return ["\n".join([*name_list,
                       *(f"- {reason_str}" for reason_str in reason_tuple)])
            for reason_tuple, name_list in group_dict.items()]
