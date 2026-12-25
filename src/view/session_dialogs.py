"""The questions about session files.

SessionDialogs has the functions that
controller.session_controller.SessionController asks of its view.
"""

from view.file_dialogs import FileDialogs

SESSION_FILTER_STR = "plat session (*.plat)"
DEFAULT_FILE_NAME_STR = "session.plat"


class SessionDialogs(FileDialogs):
    """Ask the user about sessions, over the main window."""

    def ask_unsaved_changes(self) -> str:
        """Ask what to do with the unsaved changes (LLFR-00011).

        Inputs: none.
        Outputs: "save", "discard" or "cancel".
        """
        return self.ask_unsaved("session")

    def ask_session_to_save(self, path_str: str) -> str:
        """Ask for the file in which the session is saved (LLFR-00007).

        Inputs:
            path_str: the file proposed, or "" for a new one.
        Outputs: the path chosen, or "" when the user cancels.
        """
        return self.ask_save_path("Save session", SESSION_FILTER_STR,
                                  path_str or DEFAULT_FILE_NAME_STR)

    def ask_session_to_open(self) -> str:
        """Ask for the session file to open (LLFR-00008).

        Inputs: none.
        Outputs: the path chosen, or "" when the user cancels.
        """
        return self.ask_open_path("Open session", SESSION_FILTER_STR)
