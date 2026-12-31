"""Controller of the full run, with the buttons of the top panel.

It never imports Qt (COR-00010): the view is any object with the
functions that FullRunController lists.
"""

import dataclasses
import datetime
import os

from controller.documentation_controller import (
    NO_FILES_STR, DocumentationController)
from controller.execution_controller import ExecutionController
from controller.session_controller import SessionController
from model.changed_criteria import (
    ONLY_TABLES_STR, OTHER_FILES_STR, WARNING_TITLE_STR, panels_text,
    session_changes)
from model.execution import DONE_STR
from model.files import FileProblem, reason_of
from model.full_run import FullRunState, create_folder
from model.result_files import date_text
from model.siso_matrix import case_text

# The answers of ask_plots besides "cancel" (LLFR-00698).
TICK_ANSWER_STR = "tick"
WITHOUT_ANSWER_STR = "without"


class FullRunController:
    """Run the execution and then the documentation (HLFR-00220).

    Inputs:
        session_controller: holds the session.
        execution_controller, documentation_controller: the two steps.
        view: an object with these functions:
            show_full_run(state) -> none, with a FullRunState;
            ask_plots() -> "tick", "without" or "cancel";
            desktop_folder() -> the path of the desktop;
            confirm(title_str, question_str, button_str) -> True when the
                user goes on;
            show_problem(title_str, text_str) and
            show_file_problem(path_str, reason_str) -> none.

    Attributes:
        is_active_b: True from the click on play until the end, also
            after a pause.
        is_documenting_b: True in the step of the documentation.
        problem_list: tuples (title, text) to show at the end.
    """

    def __init__(self, session_controller: SessionController,
                 execution_controller: ExecutionController,
                 documentation_controller: DocumentationController,
                 view) -> None:
        """Follow the two steps (LLFR-00710).

        Inputs:
            session_controller, execution_controller,
                documentation_controller, view: see the class.
        Outputs: none.
        """
        self.session_controller = session_controller
        self.execution_controller = execution_controller
        self.documentation_controller = documentation_controller
        self.view = view
        self.is_active_b = False
        self.is_documenting_b = False
        self.problem_list = []
        # The execution tells the documentation, which tells this one.
        documentation_controller.documentation_listener_list.append(
            self.follow)
        self.follow()

    def missing_list(self) -> list:
        """List what the full run still needs (LLFR-00695).

        Inputs: none.
        Outputs: a sentence for each missing thing.
        """
        missing_list = self.execution_controller.missing_list(
            needs_folder_b=False)
        if not self.documentation_controller.choice().creates_files():
            missing_list.append(NO_FILES_STR)
        return missing_list

    def follow(self) -> None:
        """Show the full run, and see that a step was cancelled.

        Inputs: none.
        Outputs: none. The panels can cancel their steps too (LLFR-00708).
        """
        execution = self.execution_controller
        documentation = self.documentation_controller
        if self.is_documenting_b:
            was_cancelled_b = (documentation.when_ended is not None
                               and documentation.run is None)
        else:
            was_cancelled_b = (execution.when_ended is not None
                               and not execution.is_settling_b
                               and not execution.is_running_b
                               and not execution.is_paused_b)
        if was_cancelled_b:
            self.leave()
            return
        self.view.show_full_run(FullRunState(
            execution.state(), documentation.state(), self.is_active_b,
            self.is_documenting_b, not self.missing_list()))

    def start(self) -> None:
        """Start or continue the full run (HLFR-00220, LLFR-00696).

        Inputs: none.
        Outputs: none. The user is told why when it can't start.
        """
        if self.execution_controller.is_running_b or self.is_documenting_b:
            return
        missing_list = self.missing_list()
        if missing_list:
            self.view.show_problem("The full run can't start yet",
                                   "\n".join(missing_list))
            return
        # LLFR-00698: a full run that was paused already has its answer.
        if self.is_active_b or (self.settle_criteria()
                                and self.settle_plots()
                                and self.settle_folders()):
            # LLFR-00676: a refused start leaves a full run that was
            # paused as it was.
            self.execution_controller.when_refused = (
                None if self.is_active_b else self.leave)
            self.is_active_b = True
            self.execution_controller.when_ended = self.execution_ended
            self.execution_controller.start_execution()

    def settle_criteria(self) -> bool:
        """Warn about different criteria in the panels (LLFR-00881).

        Inputs: none.
        Outputs: True when the full run can start (LLFR-00882).
        """
        session = self.session_controller.session
        try:
            changed_dict, has_documents_b = session_changes(
                session, self.execution_controller.enabled_list())
        except (OSError, FileProblem):
            # The cases or the documentation say what is wrong.
            return True
        if not changed_dict:
            return True
        text_str = panels_text(changed_dict)
        if not (has_documents_b or session.documentation.creates_tables_b):
            # LLFR-00877: there is no choice without a file.
            self.view.show_problem(WARNING_TITLE_STR, text_str)
            return False
        # LLFR-00876: another manager can still get its documents.
        return self.view.confirm(
            WARNING_TITLE_STR, text_str,
            OTHER_FILES_STR if has_documents_b else ONLY_TABLES_STR)

    def settle_plots(self) -> bool:
        """Ask about the PNG files of the documents (LLFR-00698).

        Inputs: none.
        Outputs: True when the full run can start.
        """
        session = self.session_controller.session
        if session.options.saves_plots_b or (
                not session.documentation.format_tuple):
            return True
        answer_str = self.view.ask_plots()
        if answer_str == TICK_ANSWER_STR:
            self.execution_controller.set_option("saves_plots_b", True)
        return answer_str in (TICK_ANSWER_STR, WITHOUT_ANSWER_STR)

    def settle_folders(self) -> bool:
        """Choose the folders that aren't chosen (HLFR-00223).

        Inputs: none.
        Outputs: True when both panels have the same folder (LLFR-00702,
            LLFR-00703).
        """
        session = self.session_controller.session
        folder_str = (session.output_folder_path_str
                      or session.documentation.results_folder_path_str)
        if not folder_str:
            desktop_str = self.view.desktop_folder()
            try:
                folder_str = create_folder(
                    desktop_str, self.session_controller.session_path_str,
                    date_text(datetime.datetime.now()))
            except OSError as error:
                self.view.show_file_problem(
                    desktop_str, "The folder of the results can't be created "
                    f"there: {reason_of(error)}")
                return False
        self.use_folder(folder_str)
        return True

    def use_folder(self, folder_str: str) -> None:
        """Choose one folder in both panels (LLFR-00703).

        Inputs:
            folder_str: its path.
        Outputs: none.
        """
        session = self.session_controller.session
        new_session = dataclasses.replace(
            session, output_folder_path_str=folder_str,
            documentation=dataclasses.replace(
                session.documentation, results_folder_path_str=folder_str))
        if new_session != session:
            self.session_controller.change_session(new_session)

    def execution_ended(self, title_str: str, text_str: str) -> None:
        """Go on with the documentation (LLFR-00700).

        Inputs:
            title_str, text_str: about the failed cases, for the end
                (LLFR-00701).
        Outputs: none.
        """
        self.problem_list += [(title_str, text_str), self.other_folders()]
        self.is_documenting_b = True
        # The user may have changed one of them meanwhile.
        self.use_folder(
            self.session_controller.session.output_folder_path_str)
        self.documentation_controller.when_ended = self.documentation_ended
        self.documentation_controller.start_generation()

    def other_folders(self) -> tuple:
        """Name the cases that aren't in the output folder (LLFR-00733).

        Inputs: none.
        Outputs: the title and the text of the message, "" without one.
        """
        folder_str = os.path.abspath(
            self.session_controller.session.output_folder_path_str)
        execution = self.execution_controller
        name_list = [
            case_text(case) for case in execution.enabled_list()
            if execution.progress_dict[case].state_str == DONE_STR and any(
                os.path.dirname(os.path.dirname(os.path.abspath(path_str)))
                != folder_str for path_str
                in execution.progress_dict[case].matrix_path_tuple)]
        if not name_list:
            return "", ""
        return ("Results in another folder", "The documentation has only "
                "the results of the output folder. Those of these cases are "
                "in another folder:\n"
                + "\n".join(name_list))

    def documentation_ended(self, title_str: str, text_str: str) -> None:
        """End the full run (LLFR-00701).

        Inputs:
            title_str, text_str: about the missing results.
        Outputs: none.
        """
        self.problem_list.append((title_str, text_str))
        self.leave()

    def leave(self) -> None:
        """End the full run and tell its problems (LLFR-00701, LLFR-00709).

        Inputs: none.
        Outputs: none. What the execution did stays.
        """
        problem_list = [problem_tuple for problem_tuple in self.problem_list
                        if problem_tuple[1]]
        self.forget()
        self.follow()
        if len(problem_list) == 1:
            self.view.show_problem(*problem_list[0])
        elif problem_list:
            self.view.show_problem(
                "The full run ended with problems", "\n\n".join(
                    f"{title_str}\n\n{text_str}"
                    for title_str, text_str in problem_list))

    def forget(self) -> None:
        """Stop following the two steps (LLFR-00709).

        Inputs: none.
        Outputs: none. The app also calls it before it closes, so that no
            message comes then.
        """
        self.is_active_b = False
        self.is_documenting_b = False
        self.problem_list = []
        self.execution_controller.when_ended = None
        self.execution_controller.when_refused = None
        self.documentation_controller.when_ended = None

    def pause(self) -> None:
        """Pause as the execute panel does (LLFR-00707).

        Inputs: none.
        Outputs: none.
        """
        self.execution_controller.pause_execution()

    def cancel(self) -> None:
        """Cancel the step that runs and the next ones (LLFR-00708).

        Inputs: none.
        Outputs: none. follow sees it and ends the full run.
        """
        if self.is_documenting_b:
            self.documentation_controller.cancel_generation()
        else:
            self.execution_controller.cancel_execution()
