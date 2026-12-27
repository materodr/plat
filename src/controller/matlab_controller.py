"""Controller of the MATLAB that the user links to the app.

It never imports Qt (COR-00010): the view is any object with the
functions that MatlabController lists.
"""

from model.files import FileProblem, reason_of
from model.matlab_link import MatlabLink
from model.matlab_program import MatlabProgram, find_program


class MatlabController:
    """Keep the MATLAB of the app, started when it is first needed.

    Inputs:
        view: an object with these functions:
            last_matlab() -> the path kept from before, or "";
            keep_matlab(path_str) -> none;
            ask_matlab() -> the path chosen, or "";
            show_matlab(program, is_linked_b) -> none, with None when
                none is chosen;
            show_file_problem(path_str, reason_str) -> none.
        create_link: makes a MatlabLink from a MatlabProgram.

    Attributes:
        matlab_listener_list: functions without inputs, called after the
            user chooses a MATLAB.
        has_failed_b: True when the chosen MATLAB couldn't be started the
            last time.
        is_app_closing_b: True once the app closes for good.
    """

    def __init__(self, view, create_link=MatlabLink) -> None:
        """Take the MATLAB of the last time (HLFR-00091, LLFR-00248).

        Inputs:
            view, create_link: see the class.
        Outputs: none.
        """
        self.view = view
        self.create_link = create_link
        self.matlab_listener_list = []
        self.has_failed_b = False
        self.link = None
        self.is_app_closing_b = False
        self.show()

    def show(self) -> None:
        """Show the MATLAB and whether it is linked (LLFR-00303).

        Inputs: none.
        Outputs: none.
        """
        program = self.find_matlab()
        self.view.show_matlab(
            program, program is not None and not self.has_failed_b)

    def report_start(self, has_failed_b: bool) -> None:
        """Take what happened when the MATLAB was used (LLFR-00303).

        Inputs:
            has_failed_b: True when it couldn't be started.
        Outputs: none.
        """
        self.has_failed_b = has_failed_b
        self.show()

    def find_matlab(self) -> MatlabProgram:
        """Return the chosen MATLAB, if it still exists (LLFR-00248).

        Inputs: none.
        Outputs: the MATLAB, or None when none can be used.
        """
        path_str = self.view.last_matlab()
        try:
            return find_program(path_str) if path_str else None
        except FileProblem:
            return None

    def current_link(self) -> MatlabLink:
        """Return the link with the chosen MATLAB (LLFR-00200).

        Inputs: none.
        Outputs: the same link until another MATLAB is chosen, or None
            without a MATLAB (LLFR-00248) or once the app closes.
        """
        if self.is_app_closing_b:
            return None
        program = self.find_matlab()
        if program is None or (self.link is not None
                               and self.link.program != program):
            self.close()
            # LLFR-00248: the MATLAB may have been uninstalled.
            self.show()
        if program is not None and self.link is None:
            self.link = self.create_link(program)
        return self.link

    def choose_matlab(self) -> None:
        """Let the user choose the file of MATLAB (LLFR-00241).

        Inputs: none.
        Outputs: none. A file that isn't MATLAB changes nothing
            (LLFR-00242).
        """
        path_str = self.view.ask_matlab()
        if not path_str:
            return
        try:
            program = find_program(path_str)
        except FileProblem as problem:
            self.view.show_file_problem(path_str, reason_of(problem))
            return
        # LLFR-00244: the MATLAB that ran before closes.
        self.close()
        self.view.keep_matlab(path_str)
        self.report_start(False)
        # LLFR-00245: the managers are read with the new one.
        for listener in self.matlab_listener_list:
            listener()

    def close_with_app(self) -> None:
        """Close MATLAB so that no other one starts (LLFR-00200).

        Inputs: none.
        Outputs: none. A reading that ends while the app closes would
            otherwise start another MATLAB for the next manager.
        """
        self.is_app_closing_b = True
        self.close()

    def close(self) -> None:
        """Close the MATLAB that the app started (LLFR-00200, LLFR-00244).

        Inputs: none.
        Outputs: none.
        """
        if self.link is not None:
            self.link.close()
            self.link = None
