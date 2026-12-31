"""Controller of the documentation panel.

It never imports Qt (COR-00010): the view is any object with the
functions that DocumentationController lists.
"""

import dataclasses
import datetime
import functools

from controller.execution_controller import ExecutionController
from controller.session_controller import SessionController
from model.changed_criteria import (
    ONLY_TABLES_STR, OTHER_FILES_STR, WARNING_TITLE_STR, results_text)
from model.custom_analysis import read_custom_file
from model.documentation import DocumentationRun, DocumentationState
from model.envelope_filter_file import read_envelope_filter
from model.files import FileProblem, reason_of, write_file
from model.result_files import date_text
from model.session import FORMAT_TUPLE, DocumentationChoice
from model.table_definition import read_definition

NO_FOLDER_STR = "Choose the folder of the results."
NO_FILES_STR = "Tick PDF, Word or the summary tables."
EXECUTION_RUNS_STR = "Wait for the end of the execution, or pause it."
GENERATION_RUNS_STR = "Wait for the end of the documentation, or cancel it."


class DocumentationController:
    """Keep the choices of the panel and generate the documentation.

    Inputs:
        session_controller: holds the session that the choices change.
        execution_controller: the execution, which never runs at the same
            time (LLFR-00470, LLFR-00479).
        view: an object with these functions:
            ask_results_folder(), ask_criteria(), ask_sub_filter() and
            ask_definition() -> a path, or "" when the user cancels;
            show_documentation(choice, state) -> none, with a
                DocumentationChoice and a DocumentationState;
            show_problem(title_str, text_str) and
            show_file_problem(path_str, reason_str) -> none;
            confirm(title_str, question_str, button_str) -> True when the
                user goes on;
            run_in_background(task, when_done) -> none, as in
                AnalysisController.

    Attributes:
        run: the DocumentationRun, or None when none runs.
        created_tuple: the paths of the files of the last generation.
        documentation_listener_list: functions without inputs, called
            after the view was told how the generation goes.
        when_ended: what the full run does when the generation ends, a
            function of the title and the text about what is missing, or
            None outside a full run (HLFR-00220).
        is_asking_b: True while the user is warned (LLFR-00880).
        run_i: the number of the current run. What an earlier run still
            gives is ignored.
    """

    def __init__(self, session_controller: SessionController,
                 execution_controller: ExecutionController, view) -> None:
        """Follow the session and the execution (LLFR-00444, LLFR-00470).

        Inputs:
            session_controller, execution_controller, view: see the class.
        Outputs: none.
        """
        self.session_controller = session_controller
        self.execution_controller = execution_controller
        self.view = view
        self.run = None
        self.step_iterator = None
        self.created_tuple = ()
        self.documentation_listener_list = []
        self.when_ended = None
        self.run_i = 0
        self.is_asking_b = False
        self.is_warned_b = False
        self.shown_folder_str = ""
        session_controller.session_listener_list.append(self.show)
        execution_controller.execution_listener_list.append(self.show)
        execution_controller.busy_reason = self.busy_reason
        self.show()

    def choice(self) -> DocumentationChoice:
        """Return the choices of the panel (LLFR-00443).

        Inputs: none.
        Outputs: the choices of the current session.
        """
        return self.session_controller.session.documentation

    def busy_reason(self) -> str:
        """Say why the execution has to wait (LLFR-00479).

        Inputs: none.
        Outputs: a sentence, or "" when no generation runs.
        """
        return GENERATION_RUNS_STR if self.run is not None else ""

    def missing_list(self) -> list:
        """List what the generation still needs (LLFR-00470).

        Inputs: none.
        Outputs: a sentence for each missing thing.
        """
        missing_list = []
        if not self.choice().results_folder_path_str:
            missing_list.append(NO_FOLDER_STR)
        if not self.choice().creates_files():
            missing_list.append(NO_FILES_STR)
        if self.execution_controller.is_running_b:
            missing_list.append(EXECUTION_RUNS_STR)
        return missing_list

    def show(self) -> None:
        """Give the view what it shows (LLFR-00480, LLFR-00483).

        Inputs: none.
        Outputs: none.
        """
        choice = self.choice()
        if choice.results_folder_path_str != self.shown_folder_str:
            # The files of another folder say nothing about this one.
            self.shown_folder_str = choice.results_folder_path_str
            self.created_tuple = ()
        self.view.show_documentation(choice, self.state())
        for listener in self.documentation_listener_list:
            listener()

    def state(self) -> DocumentationState:
        """Gather what the views show (LLFR-00480, LLFR-00710).

        Inputs: none.
        Outputs: the DocumentationState.
        """
        done_i, name_list, count_list = 0, [], []
        if self.run is not None:
            done_i, name_list = self.run.done_i, self.run.name_list
            count_list = self.run.model_count_list
        return DocumentationState(
            not self.missing_list(), self.run is not None, done_i,
            len(name_list),
            name_list[done_i] if done_i < len(name_list) else "",
            self.created_tuple, sum(count_list[:done_i]), sum(count_list),
            self.when_ended is not None, self.is_asking_b)

    def show_all(self) -> None:
        """Show also whether the execution can start (LLFR-00479).

        Inputs: none.
        Outputs: none. The execution then calls show.
        """
        self.execution_controller.show()

    # The choices

    def change_choice(self, **field_dict) -> None:
        """Change some choices of the panel (LLFR-00446).

        Inputs:
            field_dict: the new values of fields of DocumentationChoice.
        Outputs: none. Nothing changes during a generation (LLFR-00478).
        """
        if self.run is None:
            session = self.session_controller.session
            self.session_controller.change_session(dataclasses.replace(
                session, documentation=dataclasses.replace(
                    session.documentation, **field_dict)))

    def set_format(self, format_str: str, is_ticked_b: bool) -> None:
        """Tick or untick a format (HLFR-00141, LLFR-00435).

        Inputs:
            format_str: one of FORMAT_TUPLE.
            is_ticked_b: True when it is ticked.
        Outputs: none.
        """
        ticked_set = set(self.choice().format_tuple) - {format_str}
        if is_ticked_b:
            ticked_set.add(format_str)
        self.change_choice(format_tuple=tuple(
            name_str for name_str in FORMAT_TUPLE if name_str in ticked_set))

    def choose_results_folder(self) -> None:
        """Let the user choose the results folder (LLFR-00431).

        Inputs: none.
        Outputs: none.
        """
        path_str = self.view.ask_results_folder()
        if path_str:
            self.change_choice(results_folder_path_str=path_str)

    def choose_criteria(self) -> None:
        """Let the user choose the criteria (LLFR-00625, LLFR-00627).

        Inputs: none.
        Outputs: none.
        """
        self.choose_file(self.view.ask_criteria(), read_custom_file,
                         "criteria_path_str")

    def choose_sub_filter(self) -> None:
        """Let the user choose the sub-filter (LLFR-00438, LLFR-00440).

        Inputs: none.
        Outputs: none.
        """
        self.choose_file(self.view.ask_sub_filter(), read_envelope_filter,
                         "sub_filter_path_str")

    def choose_definition(self) -> None:
        """Let the user choose the definition (LLFR-00441, LLFR-00495).

        Inputs: none.
        Outputs: none.
        """
        self.choose_file(self.view.ask_definition(), read_definition,
                         "definition_path_str")

    def choose_file(self, path_str: str, read, field_str: str) -> None:
        """Take a file that can be used (LLFR-00440, LLFR-00627).

        Inputs:
            path_str: the path that the user chose, or "".
            read: the function that reads the file.
            field_str: the field of DocumentationChoice.
        Outputs: none. The user is told why a file is refused.
        """
        if not path_str:
            return
        try:
            read(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.change_choice(**{field_str: path_str})

    # The generation

    def start_generation(self) -> None:
        """Start the generation (HLFR-00145, LLFR-00471).

        Inputs: none.
        Outputs: none. The user is told why when it can't start.
        """
        if self.run is not None:
            return
        missing_list = self.missing_list()
        if missing_list:
            self.show()
            self.view.show_problem("The documentation can't start yet",
                                   "\n".join(missing_list))
            return
        self.run = DocumentationRun(
            self.choice(), date_text(datetime.datetime.now()))
        self.step_iterator = self.run.steps()
        self.created_tuple = ()
        self.is_warned_b = False
        self.show_all()
        self.run_step()

    def run_step(self) -> None:
        """Prepare the next case away from the window (LLFR-00480).

        Inputs: none.
        Outputs: none.
        """
        self.view.run_in_background(
            functools.partial(next, self.step_iterator, None),
            functools.partial(self.step_ended, self.run_i))

    def step_ended(self, run_i: int, has_step_b: bool,
                   error: Exception) -> None:
        """Go on or end after a step (LLFR-00480).

        Inputs:
            run_i: the run that the step belongs to.
            has_step_b: True after a step, None after the last one.
            error: why nothing can be generated, or None.
        Outputs: none.
        """
        if run_i != self.run_i:
            # LLFR-00474: the user cancelled it.
            return
        if error is not None:
            # LLFR-00135: with the file that caused the problem.
            path_str = getattr(error, "filename", None)
            self.leave_generation(
                "The documentation wasn't created",
                f"{path_str}: {reason_of(error)}" if path_str
                else reason_of(error))
        elif has_step_b is None:
            self.end_generation()
        elif self.may_go_on():
            self.show()
            self.run_step()

    def may_go_on(self) -> bool:
        """Warn once about criteria that changed (LLFR-00872, LLFR-00874).

        Inputs: none.
        Outputs: False when the generation ended here (LLFR-00875). A full
            run tells it at its end (LLFR-00883).
        """
        run = self.run
        if (self.is_warned_b or not run.changed_dict
                or self.when_ended is not None):
            return True
        self.is_warned_b = True
        text_str = results_text(run.changed_dict)
        if not run.has_files_left():
            self.leave_generation(WARNING_TITLE_STR, text_str)
            return False
        self.is_asking_b = True
        self.show()
        try:
            goes_on_b = self.view.confirm(
                WARNING_TITLE_STR, text_str,
                OTHER_FILES_STR if run.has_documents_left()
                else ONLY_TABLES_STR)
        finally:
            self.is_asking_b = False
        if self.run is not run:
            # The generation was cancelled meanwhile.
            return False
        if not goes_on_b:
            self.cancel_generation()
        return goes_on_b

    def cancel_generation(self) -> None:
        """End the generation without its files (LLFR-00474).

        Inputs: none.
        Outputs: none.
        """
        if self.run is None:
            return
        self.run_i += 1
        self.run = None
        self.step_iterator = None
        self.show_all()

    def end_generation(self) -> None:
        """Write the files and name what was left out (LLFR-00483).

        Inputs: none.
        Outputs: none.
        """
        run = self.run
        problem_list, created_list = [], []
        for path_str, content_bytes in run.file_dict.items():
            try:
                write_file(path_str, content_bytes)
                created_list.append(path_str)
            except OSError as error:
                problem_list.append(f"{path_str} wasn't written:\n"
                                    f"{reason_of(error)}")
        # LLFR-00477, LLFR-00468: each case with its reason.
        problem_list += [f"{name_str} was left out:\n{reason_str}"
                         for name_str, reason_str in run.left_out_list]
        problem_list += missing_result_texts(run)
        if run.changed_dict and self.when_ended is not None:
            # LLFR-00883: outside a full run, the user was asked before.
            problem_list.append(results_text(run.changed_dict))
        if run.missing_list:
            # The same case can come from several managers.
            problem_list.append("\n".join([
                "Summary tables weren't created, because the subindex of "
                "these cases lacks variables:"] + list(dict.fromkeys(
                    f"{name_str}: {variable_str}"
                    for name_str, variable_str in run.missing_list))))
        self.created_tuple = tuple(created_list)
        self.leave_generation(
            "Parts of the documentation are missing" if created_list
            else "The documentation wasn't created",
            "\n\n".join(problem_list))

    def leave_generation(self, title_str: str, text_str: str) -> None:
        """End the generation and tell what is missing (LLFR-00477).

        Inputs:
            title_str, text_str: the message; without a text there is
                none.
        Outputs: none. A full run tells it itself (LLFR-00701).
        """
        when_ended, self.when_ended = self.when_ended, None
        self.cancel_generation()
        if when_ended is not None:
            when_ended(title_str, text_str)
        elif text_str:
            self.view.show_problem(title_str, text_str)

    def may_close(self) -> bool:
        """Ask before closing the app ends the generation (LLFR-00482).

        Inputs: none.
        Outputs: True when the app can close.
        """
        return self.run is None or self.view.confirm(
            "Cancel the documentation?",
            "The documentation isn't ready yet. It is cancelled if plat "
            "closes.", "Cancel the documentation and close")


def missing_result_texts(run: DocumentationRun) -> list:
    """Say which results the execution has to create (HLFR-00219).

    Inputs:
        run: the generation that ended.
    Outputs: a text about the partial KPI matrices and one about the PNG
        files (LLFR-00694), each only when some are missing.
    """
    text_list = []
    if run.no_kpi_list:
        text_list.append("\n".join([
            "The files of the managers of these cases weren't created, "
            "because their last SISO matrix has no partial KPI matrix:",
            *run.no_kpi_list,
            "Run these cases again with the play button of the execute "
            "panel."]))
    if run.no_plot_list:
        text_list.append("\n".join([
            "The documents of the managers of these cases weren't created, "
            "because PNG files are missing:" if run.choice.format_tuple
            # LLFR-00861: the tab says where each image is missing.
            else "The summary tables lack envelope images of these cases, "
            "because PNG files are missing:",
            *(f"{name_str}: {missing_i} of {total_i} missing"
              for name_str, missing_i, total_i in run.no_plot_list),
            "Tick \"Save PNG files\" and run these cases again with the "
            "play button of the execute panel."]))
    return text_list
