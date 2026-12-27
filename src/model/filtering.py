"""The filters of the filtering panel and the models that pass them."""

import dataclasses

from model.envelope_filter import EnvelopeFilter
from model.envelope_filter_file import read_envelope_filter
from model.files import FileProblem, reason_of
from model.model_index import ModelIndex, read_index
from model.numbers import rounded
from model.plant_models import (
    file_name_of, find_plant_models, first_path_of_names)
from model.session import FilterChoice


@dataclasses.dataclass(frozen=True)
class FilterData:
    """What the files of the choices of the filtering panel hold.

    Inputs:
        path_list: the relative paths of the models of the folder, or
            None when no folder is chosen.
        index: the index, or None.
        envelope_filter: the envelope filter, or None.
        name_dict: from each configuration of the filter to its name,
            which is also how a session names its tick.
    """

    path_list: list = None
    index: ModelIndex = None
    envelope_filter: EnvelopeFilter = None
    name_dict: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(frozen=True)
class FilterResult:
    """The models behind each number of the filtering panel.

    Each list holds tuples (file name, relative path), with an empty path
    for a model that isn't in the folder (LLFR-00102). A list is None
    while its number can't be known.
    """

    # LLFR-00126, LLFR-00127, LLFR-00160: in the order of the panel.
    folder_list: list = None
    both_list: list = None
    missing_from_folder_list: list = None
    missing_from_index_list: list = None
    envelope_list: list = None
    rejected_list: list = None
    configuration_list: list = None


def read_filter(path_str: str, index: ModelIndex) -> tuple:
    """Read an envelope filter, with or without an index (LLFR-00115).

    Inputs:
        path_str: the path of the envelope filter file.
        index: the chosen index, or None.
    Outputs: the tuple of read_envelope_filter. Raises OSError or
        FileProblem when it can't be used, also when the index lacks one
        of its variables (LLFR-00117).
    """
    envelope_filter, name_dict = read_envelope_filter(path_str)
    missing_list = [name_str for name_str in envelope_filter.variables()
                    if index is not None
                    and name_str not in index.variable_list]
    if missing_list:
        raise FileProblem("The chosen index doesn't have these variables of "
                          f"the envelope filter: {', '.join(missing_list)}.")
    return envelope_filter, name_dict


def load_choice(choice: FilterChoice) -> tuple:
    """Read the folder and the files of some choices (LLFR-00008).

    Inputs:
        choice: the choices of a session.
    Outputs: a tuple (choices, FilterData, list of problems). A file that
        can't be used leaves the choices, and its problem is a tuple
        (path, reason) (LLFR-00097, LLFR-00116).
    """
    problem_list = []
    path_list, index = None, None
    envelope_filter, name_dict = None, {}
    if choice.folder_path_str:
        path_list = find_plant_models(choice.folder_path_str)
    if choice.index_path_str:
        try:
            index = read_index(choice.index_path_str)
        except (OSError, FileProblem) as error:
            problem_list.append((choice.index_path_str, reason_of(error)))
    # LLFR-00115: the filter can be chosen before the index.
    if choice.envelope_filter_path_str:
        try:
            envelope_filter, name_dict = read_filter(
                choice.envelope_filter_path_str, index)
        except (OSError, FileProblem) as error:
            problem_list.append((choice.envelope_filter_path_str,
                                 reason_of(error)))
    usable_choice = FilterChoice(
        choice.folder_path_str,
        choice.index_path_str if index is not None else "",
        choice.envelope_filter_path_str if envelope_filter else "",
        tuple(name_str for name_str in name_dict.values()
              if name_str in choice.ticked_name_tuple))
    return (usable_choice,
            FilterData(path_list, index, envelope_filter, name_dict),
            problem_list)


def filter_models(filter_data: FilterData,
                  ticked_name_tuple: tuple) -> FilterResult:
    """Find the models behind each number of the filtering panel.

    Inputs:
        filter_data: the content of the chosen files.
        ticked_name_tuple: the names of the ticked configurations.
    Outputs: the lists of models. Everything is None without a folder.
    """
    if filter_data.path_list is None:
        return FilterResult()
    # LLFR-00096: every model of the folder, also with repeated names.
    folder_list = [(file_name_of(path_str), path_str)
                   for path_str in filter_data.path_list]
    index = filter_data.index
    if index is None:
        # LLFR-00255: a filter can't be applied without the index.
        if filter_data.envelope_filter is not None:
            return FilterResult(folder_list, folder_list)
        # LLFR-00123, LLFR-00126: without both files everything passes.
        return FilterResult(folder_list, folder_list, None, None,
                            folder_list, None, folder_list)
    # LLFR-00098, LLFR-00099, LLFR-00124: each file name counts once.
    path_dict = first_path_of_names(filter_data.path_list)
    both_list = [model_tuple for model_tuple in path_dict.items()
                 if model_tuple[0] in index.value_dict]
    missing_from_folder_list = [(name_str, "")
                                for name_str in index.value_dict
                                if name_str not in path_dict]
    missing_from_index_list = [model_tuple
                               for model_tuple in path_dict.items()
                               if model_tuple[0] not in index.value_dict]
    envelope_list = configuration_list = both_list
    rejected_list = None
    if filter_data.envelope_filter is not None:
        envelope_list, rejected_list, configuration_list = apply_filter(
            both_list, filter_data, ticked_name_tuple)
    return FilterResult(folder_list, both_list, missing_from_folder_list,
                        missing_from_index_list, envelope_list,
                        rejected_list, configuration_list)


def apply_filter(model_list: list, filter_data: FilterData,
                 ticked_name_tuple: tuple) -> tuple:
    """Apply the envelope filter and the configuration filter.

    Inputs:
        model_list: the models in both the index and the folder.
        filter_data: the content of the chosen files, with a filter.
        ticked_name_tuple: the names of the ticked configurations.
    Outputs: a tuple (models that pass the envelope filter, models that
        it rejects, those that also pass the configuration filter).
    """
    envelope_filter = filter_data.envelope_filter
    column_list = filter_columns(filter_data)
    ticked_name_set = set(ticked_name_tuple)
    envelope_list, rejected_list, configuration_list = [], [], []
    for model_tuple in model_list:
        configuration_tuple, value_list = filter_values(
            filter_data, model_tuple[0], column_list)
        # LLFR-00119, LLFR-00120: the limits of that configuration.
        if envelope_filter.passes(configuration_tuple, value_list):
            envelope_list.append(model_tuple)
            if filter_data.name_dict[configuration_tuple] in ticked_name_set:
                configuration_list.append(model_tuple)
        else:
            rejected_list.append(model_tuple)
    return envelope_list, rejected_list, configuration_list


def filter_columns(filter_data: FilterData) -> list:
    """Find the variables of the filter in the index (LLFR-00118).

    Inputs:
        filter_data: the content of the chosen files, with a filter.
    Outputs: the position in the index of each variable of the filter.
    """
    return [filter_data.index.variable_list.index(name_str)
            for name_str in filter_data.envelope_filter.variables()]


def filter_values(filter_data: FilterData, name_str: str,
                  column_list: list) -> tuple:
    """Return the values that the filter compares (LLFR-00118).

    Inputs:
        filter_data: the content of the chosen files, with a filter.
        name_str: the file name of a model of the index.
        column_list: what filter_columns gives.
    Outputs: a tuple (configuration of the model, list of its values of
        the flight envelope variables), all rounded.
    """
    all_value_list = filter_data.index.value_dict[name_str]
    value_list = [rounded(all_value_list[column_i])
                  for column_i in column_list]
    length_i = len(filter_data.envelope_filter.breakpoint_dict)
    return tuple(value_list[:length_i]), value_list[length_i:]


def rejection_reasons(filter_data: FilterData, name_str: str) -> list:
    """Say why the envelope filter rejects a model (LLFR-00161).

    Inputs:
        filter_data: the content of the chosen files, with a filter.
        name_str: the file name of a model of the index.
    Outputs: the sentences of EnvelopeFilter.rejection_reasons.
    """
    return filter_data.envelope_filter.rejection_reasons(*filter_values(
        filter_data, name_str, filter_columns(filter_data)))
