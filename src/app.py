"""The windows of plat and what connects them to their controllers."""

from controller.analysis_controller import AnalysisController
from controller.custom_analysis_controller import CustomAnalysisController
from controller.documentation_controller import DocumentationController
from controller.envelope_controller import EnvelopeController
from controller.execution_controller import ExecutionController
from controller.filtering_controller import FilteringController
from controller.full_run_controller import FullRunController
from controller.index_controller import IndexController
from controller.matlab_controller import MatlabController
from controller.session_controller import SessionController
from controller.table_definition_controller import TableDefinitionController
from model.session import (
    CUSTOM_KIND_STR, DEFINITION_KIND_STR, ENVELOPE_KIND_STR)
from view import last_folders
from view.analysis_panel import AnalysisView
from view.custom_analysis_window import CustomAnalysisWindow
from view.definition_window import DefinitionWindow
from view.documentation_panel import DocumentationView
from view.envelope_window import EnvelopeWindow
from view.execute_panel import ExecuteView
from view.filtering_panel import FilteringView
from view.full_run_view import FullRunView
from view.index_window import IndexWindow
from view.information_window import InformationWindow
from view.main_window import MainWindow
from view.matlab_dialogs import MatlabDialogs
from view.session_dialogs import SessionDialogs


class App:
    """The windows of plat, connected to their controllers.

    Attributes:
        main_window: the main window, not shown yet.
        session_controller, filtering_controller, matlab_controller,
        analysis_controller, execution_controller,
        documentation_controller, full_run_controller: its controllers.
        analysis_view, execute_view, documentation_view: the panels with
            their dialogs.
        index_window, envelope_window, definition_window, custom_window:
            the creation windows, or None until the user opens them.
        information_window: the same for the information.
    """

    def __init__(self) -> None:
        """Create the main window and connect its buttons.

        Inputs: none.
        Outputs: none.
        """
        self.index_window = None
        self.envelope_window = None
        self.definition_window = None
        self.custom_window = None
        self.information_window = None
        self.main_window = MainWindow()
        self.session_controller = SessionController(
            SessionDialogs(self.main_window),
            last_folders.last_session_path())
        panel = self.main_window.filtering_panel
        self.filtering_controller = FilteringController(
            self.session_controller, FilteringView(self.main_window, panel))
        panel.connect_controller(self.filtering_controller)
        top_panel = self.main_window.top_panel
        self.matlab_controller = MatlabController(
            MatlabDialogs(self.main_window, top_panel))
        analysis_panel = self.main_window.analysis_panel
        self.analysis_view = AnalysisView(self.main_window, analysis_panel)
        self.analysis_controller = AnalysisController(
            self.session_controller, self.matlab_controller,
            self.analysis_view)
        analysis_panel.connect_controller(self.analysis_controller)
        execute_panel = self.main_window.execute_panel
        self.execute_view = ExecuteView(self.main_window, execute_panel)
        self.execution_controller = ExecutionController(
            self.session_controller, self.matlab_controller,
            self.execute_view)
        execute_panel.connect_controller(self.execution_controller)
        documentation_panel = self.main_window.documentation_panel
        self.documentation_view = DocumentationView(self.main_window,
                                                    documentation_panel)
        self.documentation_controller = DocumentationController(
            self.session_controller, self.execution_controller,
            self.documentation_view)
        documentation_panel.connect_controller(self.documentation_controller)
        self.full_run_controller = FullRunController(
            self.session_controller, self.execution_controller,
            self.documentation_controller,
            FullRunView(self.main_window, top_panel))
        # HLFR-00156, HLFR-00177, LLFR-00442: these names open what they name.
        panel.envelope_label.open_path = self.open_envelope_filter
        documentation_panel.sub_filter_label.open_path = (
            self.open_envelope_filter)
        documentation_panel.definition_label.open_path = self.open_definition
        # LLFR-00629: the same window as from the analysis panel.
        documentation_panel.criteria_label.open_path = self.open_custom_file
        analysis_panel.custom_label.open_path = self.open_custom_file
        # LLFR-00776: the listeners also run after New, Open and Save.
        self.session_controller.session_listener_list.append(
            self.show_session)
        # LLFR-00767: a session of the list of recent ones.
        top_panel.open_button.open_path = self.session_controller.open_path
        # LLFR-00004, LLFR-00005, LLFR-00239: what each button does.
        for button, action in (
                (top_panel.new_button, self.session_controller.new_session),
                (top_panel.save_button, self.session_controller.save_session),
                (top_panel.open_button, self.session_controller.open_session),
                (top_panel.index_button, self.open_index_window),
                (top_panel.envelope_filter_button, self.edit_envelope_filter),
                (top_panel.summary_table_button, self.edit_definition),
                (top_panel.custom_analysis_button, self.edit_custom_file),
                (top_panel.play_button, self.full_run_controller.start),
                (top_panel.pause_button, self.full_run_controller.pause),
                (top_panel.cancel_button, self.full_run_controller.cancel),
                (top_panel.matlab_button,
                 self.matlab_controller.choose_matlab),
                (top_panel.information_button,
                 self.open_information_window)):
            button.connect_action(action)
        # LLFR-00013, LLFR-00518: what happens before the app closes.
        self.main_window.may_close = self.may_close

    def show_session(self) -> None:
        """Show the current session in the title bar (LLFR-00776).

        Inputs: none.
        Outputs: none.
        """
        self.main_window.show_session(
            self.session_controller.session_path_str)

    def edit_envelope_filter(self) -> None:
        """Open the window with the filter in use (LLFR-00753).

        Inputs: none.
        Outputs: none.
        """
        self.edit_file(ENVELOPE_KIND_STR, self.envelope_window,
                       self.open_envelope_window, self.open_envelope_filter)

    def edit_definition(self) -> None:
        """Open the window with the definition in use (LLFR-00753).

        Inputs: none.
        Outputs: none.
        """
        self.edit_file(DEFINITION_KIND_STR, self.definition_window,
                       self.open_definition_window, self.open_definition)

    def edit_custom_file(self) -> None:
        """Open the window with the custom analyses in use (LLFR-00753).

        Inputs: none.
        Outputs: none.
        """
        self.edit_file(CUSTOM_KIND_STR, self.custom_window,
                       self.open_custom_window, self.open_custom_file)

    def edit_file(self, kind_str: str, window, open_window,
                  open_path) -> None:
        """Do what the button of a window does (HLFR-00242, LLFR-00754).

        Inputs:
            kind_str, open_window, open_path: see
                SessionController.open_file_in_use.
            window: the window, or None before its first opening.
        Outputs: none.
        """
        if window is not None and window.isVisible():
            open_window()
        else:
            self.session_controller.open_file_in_use(kind_str, open_window,
                                                     open_path)

    def open_index_window(self) -> None:
        """Open the index creation, or bring it to the front (LLFR-00014).

        Inputs: none.
        Outputs: none.
        """
        if self.index_window is None or not self.index_window.isVisible():
            self.index_window = IndexWindow(self.main_window)
            self.index_window.controller = IndexController(
                self.index_window, self.filtering_controller.file_saved)
            self.main_window.top_panel.index_button.follow_window(
                self.index_window)
        show_window(self.index_window)

    def open_envelope_window(self) -> None:
        """Open the envelope filter creation, or bring it to the front.

        Inputs: none.
        Outputs: none (LLFR-00041).
        """
        if (self.envelope_window is None
                or not self.envelope_window.isVisible()):
            self.envelope_window = EnvelopeWindow(self.main_window)
            self.envelope_window.controller = EnvelopeController(
                self.envelope_window, self.filtering_controller.file_saved)
            self.envelope_window.controller.refresh()
            self.main_window.top_panel.envelope_filter_button.follow_window(
                self.envelope_window)
        show_window(self.envelope_window)

    def open_information_window(self) -> None:
        """Open the information, or bring it to the front (HLFR-00226).

        Inputs: none.
        Outputs: none (LLFR-00718).
        """
        if self.information_window is None:
            self.information_window = InformationWindow(self.main_window)
            self.main_window.top_panel.information_button.follow_window(
                self.information_window)
        show_window(self.information_window)

    def open_envelope_filter(self, path_str: str) -> None:
        """Edit the filter whose name was clicked (LLFR-00504, LLFR-00505).

        Inputs:
            path_str: the path of its file.
        Outputs: none.
        """
        self.open_envelope_window()
        self.envelope_window.act(
            self.envelope_window.controller.open_path, path_str)

    def open_definition_window(self) -> None:
        """Open the summary table definition, or bring it to the front.

        Inputs: none.
        Outputs: none (LLFR-00484).
        """
        if (self.definition_window is None
                or not self.definition_window.isVisible()):
            self.definition_window = DefinitionWindow(self.main_window)
            self.definition_window.controller = TableDefinitionController(
                self.definition_window)
            self.definition_window.controller.refresh()
            self.main_window.top_panel.summary_table_button.follow_window(
                self.definition_window)
        show_window(self.definition_window)

    def open_definition(self, path_str: str) -> None:
        """Edit the definition whose name was clicked (LLFR-00442).

        Inputs:
            path_str: the path of its file.
        Outputs: none.
        """
        self.open_definition_window()
        self.definition_window.controller.open_path(path_str)

    def open_custom_window(self) -> None:
        """Open the custom analysis creation, or bring it to the front.

        Inputs: none.
        Outputs: none (LLFR-00564).
        """
        if self.custom_window is None or not self.custom_window.isVisible():
            self.custom_window = CustomAnalysisWindow(self.main_window)
            self.custom_window.controller = CustomAnalysisController(
                self.custom_window,
                self.analysis_controller.custom_file_saved)
            self.custom_window.controller.refresh()
            self.main_window.top_panel.custom_analysis_button.follow_window(
                self.custom_window)
        show_window(self.custom_window)

    def open_custom_file(self, path_str: str) -> None:
        """Edit the file whose name was clicked (LLFR-00576).

        Inputs:
            path_str: the path of the custom analysis file.
        Outputs: none.
        """
        self.open_custom_window()
        self.custom_window.act(self.custom_window.controller.open_path,
                               path_str)

    def may_close(self) -> bool:
        """Save the session and ask about what is still being edited.

        Inputs: none.
        Outputs: True when what is being edited (LLFR-00013, LLFR-00493,
            LLFR-00542) doesn't keep the app open. The session is saved
            without a question (LLFR-00518).
        """
        # LLFR-00300, LLFR-00482: what runs would be lost too.
        if not (self.execution_controller.may_close()
                and self.documentation_controller.may_close()):
            return False
        window_list = [window for window in (self.envelope_window,
                                             self.definition_window,
                                             self.custom_window)
                       if window is not None]
        if not all(window.may_close() for window in window_list
                   if window.isVisible()):
            return False
        if not self.session_controller.save_last_session():
            return False
        # Qt closes the other windows after the main one. The user already
        # answered about them, so they close without a question.
        for window in window_list:
            window.close_without_question()
        # No message of the full run comes over a window that closes.
        self.full_run_controller.forget()
        self.documentation_controller.cancel_generation()
        # LLFR-00200: the MATLAB of the app closes with it.
        self.execution_controller.interrupt(False)
        self.matlab_controller.close_with_app()
        self.analysis_view.background_runner.wait_for_all()
        self.execute_view.background_runner.wait_for_all()
        self.documentation_view.background_runner.wait_for_all()
        return True


def show_window(window) -> None:
    """Show a window in front of the others (LLFR-00014, LLFR-00041).

    Inputs:
        window: a creation window.
    Outputs: none.
    """
    window.showNormal() if window.isMinimized() else window.show()
    window.raise_()
    window.activateWindow()
