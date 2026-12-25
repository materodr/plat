"""Controller of the index creation window.

It never imports Qt (COR-00010): the view is any object with the
functions that IndexController lists.
"""

import os

from model.files import FileProblem, path_with_prefix, reason_of
from model.model_index import (
    INDEX_PREFIX_STR, IndexCreation, write_index)
from model.plant_models import (
    find_plant_models, is_plant_model, read_seed_variables)

NOT_PLANT_REASON_STR = ("It isn't a plant linear model: its name must start "
                        "with plm and end with .mat.")


class IndexController:
    """Create an index from a seed model and the models to index.

    Inputs:
        view: an object with these functions, whose paths are "" when the
            user cancels:
            ask_seed_model(), ask_index_folder() and
            ask_index_to_save(folder_path_str) -> a path;
            ask_index_models() -> a list of paths, empty on cancel;
            ask_replacement(path_str) -> a bool;
            run_creation(creation) -> False when the user cancels, after
                calling its process_next until it is finished;
            show_file_problem(path_str, reason_str) -> none;
            show_index_choices(controller) -> none;
            show_index_result(path_str, model_count_i, warning_list) ->
                none, with an empty path when no file was written.
        file_saved: a function called with the path of each new index.

    Attributes:
        seed_path_str: the path of the seed model, or "".
        variable_list: the variables of the seed model.
        folder_path_str: the folder of the models to index, or "".
        path_list: their paths, relative to that folder.
        is_group_b: True when the user selected files, not a folder.
    """

    def __init__(self, view, file_saved) -> None:
        """Start with nothing chosen (LLFR-00022).

        Inputs:
            view, file_saved: see the class.
        Outputs: none.
        """
        self.view = view
        self.file_saved = file_saved
        self.seed_path_str = ""
        self.variable_list = []
        self.folder_path_str = ""
        self.path_list = []
        self.is_group_b = False

    def can_start(self) -> bool:
        """Tell whether the start button is shown (LLFR-00022).

        Inputs: none.
        Outputs: True when the seed and the models are chosen.
        """
        return bool(self.seed_path_str and self.path_list)

    def choose_seed(self) -> None:
        """Let the user choose the seed model (LLFR-00015).

        Inputs: none.
        Outputs: none. A file that can't be a seed changes nothing
            (LLFR-00020, LLFR-00026).
        """
        path_str = self.view.ask_seed_model()
        if not path_str:
            return
        try:
            if not is_plant_model(path_str):
                raise FileProblem(NOT_PLANT_REASON_STR)
            variable_list = read_seed_variables(path_str)
        except (OSError, FileProblem) as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.seed_path_str = path_str
        self.variable_list = variable_list
        self.view.show_index_choices(self)

    def choose_folder(self) -> None:
        """Let the user choose the folder of the models (LLFR-00016).

        Inputs: none.
        Outputs: none. A folder without models changes nothing.
        """
        folder_path_str = self.view.ask_index_folder()
        if not folder_path_str:
            return
        path_list = find_plant_models(folder_path_str)
        if path_list:
            self.use_models(folder_path_str, path_list, False)
        else:
            self.view.show_file_problem(
                folder_path_str, "The folder and its subfolders have no "
                "plant linear model, a .mat file whose name starts with "
                "plm.")

    def choose_files(self) -> None:
        """Let the user select models of one folder (LLFR-00017).

        Inputs: none.
        Outputs: none. The files that aren't plant linear models are
            refused (LLFR-00020), and the others are used.
        """
        chosen_list = self.view.ask_index_models()
        path_list = [os.path.basename(path_str) for path_str in chosen_list
                     if is_plant_model(path_str)]
        if path_list:
            self.use_models(os.path.dirname(chosen_list[0]), path_list, True)
        refused_list = [os.path.basename(path_str)
                        for path_str in chosen_list
                        if not is_plant_model(path_str)]
        if refused_list:
            self.view.show_file_problem(", ".join(refused_list),
                                        NOT_PLANT_REASON_STR)

    def use_models(self, folder_path_str: str, path_list: list,
                   is_group_b: bool) -> None:
        """Replace the models to index (LLFR-00018).

        Inputs:
            folder_path_str, path_list, is_group_b: see the class.
        Outputs: none.
        """
        self.folder_path_str = folder_path_str
        self.path_list = path_list
        self.is_group_b = is_group_b
        self.view.show_index_choices(self)

    def start(self) -> None:
        """Create the index file.

        Inputs: none.
        Outputs: none. No file is written when the user cancels
            (LLFR-00025) or when every model is skipped (LLFR-00033).
        """
        # LLFR-00023: the file is chosen before the models are read.
        path_str = ask_prefixed_path(
            self.view.ask_index_to_save(self.folder_path_str),
            INDEX_PREFIX_STR, self.view.ask_replacement)
        if not path_str:
            return
        # LLFR-00021: only the models to index are read, not the seed.
        creation = IndexCreation(self.variable_list, self.folder_path_str,
                                 self.path_list)
        if not self.view.run_creation(creation):
            return
        model_count_i = len(creation.value_dict)
        if model_count_i == 0:
            self.view.show_index_result("", 0, creation.warning_list)
            return
        try:
            write_index(path_str, creation.index())
        except OSError as error:
            self.view.show_file_problem(path_str, reason_of(error))
            return
        self.file_saved(path_str)
        self.view.show_index_result(path_str, model_count_i,
                                    creation.warning_list)


def ask_prefixed_path(chosen_path_str: str, prefix_str: str,
                      ask_replacement) -> str:
    """Add the prefix to a path and protect an existing file.

    The file dialog already confirms the replacement of the file that the
    user named, so the question is only for a name that the prefix
    changed (LLFR-00038, LLFR-00081).

    Inputs:
        chosen_path_str: the path chosen in the dialog, or "".
        prefix_str: the prefix of the file name.
        ask_replacement: a function of the path that returns a bool.
    Outputs: the path to write, or "" when the user cancels.
    """
    if not chosen_path_str:
        return ""
    path_str = path_with_prefix(chosen_path_str, prefix_str)
    # Only the names: Windows can write the same folder in two ways.
    if (os.path.basename(path_str) != os.path.basename(chosen_path_str)
            and os.path.exists(path_str)
            and not ask_replacement(path_str)):
        return ""
    return path_str
