"""The session: the choices of the user and the two sets.

A session is immutable: a change makes a new one, so the app can tell
whether it has unsaved changes by comparing two sessions (LLFR-00011).
This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import os

from model.analysis import unique_elements


@dataclasses.dataclass(frozen=True)
class FilterChoice:
    """The choices of the filtering panel.

    They are also what one element of the filter set holds.

    Inputs:
        folder_path_str: path of the model folder, or "" when none is
            chosen.
        index_path_str: path of the index file, or "".
        envelope_filter_path_str: path of the envelope filter file, or "".
        ticked_name_tuple: the names of the ticked configurations.
    """

    # LLFR-00007: the three paths and the ticks of the configurations.
    folder_path_str: str = ""
    index_path_str: str = ""
    envelope_filter_path_str: str = ""
    ticked_name_tuple: tuple = ()

    def is_complete(self) -> bool:
        """Tell whether the models that pass can be known (LLFR-00130).

        Inputs: none.
        Outputs: True with a folder and, for an envelope filter, also an
            index.
        """
        return bool(self.folder_path_str) and bool(
            self.index_path_str or not self.envelope_filter_path_str)


@dataclasses.dataclass(frozen=True)
class ExecutionOptions:
    """What the execution saves besides its results (LLFR-00262).

    Inputs:
        saves_plots_b: True to save each analysis plot as a PNG file.
        saves_data_b: True to save the analysis data.
    """

    # LLFR-00261: the documents need the PNG files.
    saves_plots_b: bool = True
    saves_data_b: bool = False


# LLFR-00435: the formats of the documents.
PDF_FORMAT_STR = "pdf"
WORD_FORMAT_STR = "word"
FORMAT_TUPLE = (PDF_FORMAT_STR, WORD_FORMAT_STR)


@dataclasses.dataclass(frozen=True)
class DocumentationChoice:
    """The choices of the documentation panel (LLFR-00443).

    Inputs:
        results_folder_path_str: the folder of the results, or "".
        format_tuple: the ticked formats, in the order of FORMAT_TUPLE.
            Without any, only the tables are created (LLFR-00817).
        creates_tables_b: True to create the summary tables.
        sub_filter_path_str: the envelope filter file that chooses the
            linear models of the tables, or "" for all of them.
        definition_path_str: the summary table definition file, or "".
        criteria_path_str: the custom analysis and criteria file that
            colors the results, or "" (HLFR-00196).
    """

    # LLFR-00434, LLFR-00437: PDF, with the tables, at the start.
    results_folder_path_str: str = ""
    format_tuple: tuple = (PDF_FORMAT_STR,)
    creates_tables_b: bool = True
    sub_filter_path_str: str = ""
    definition_path_str: str = ""
    criteria_path_str: str = ""

    def creates_files(self) -> bool:
        """Tell whether a generation would create files (LLFR-00470).

        Inputs: none.
        Outputs: False without a format and without the tables.
        """
        return bool(self.format_tuple) or self.creates_tables_b


@dataclasses.dataclass(frozen=True)
class Session:
    """Everything that a session file holds.

    A session made without inputs is the empty initial state of the app
    (LLFR-00006).

    Inputs:
        choice: the current choices of the filtering panel.
        filter_set_tuple: the FilterChoice of each element of the
            filter set, in the order of its list.
        manager_path_str: the path of the analysis model manager, or "".
        custom_path_str: the path of the custom analysis file, or "".
        analysis_set_tuple: the AnalysisElement of each element of the
            analysis set, in the order of its list.
        output_folder_path_str: the path of the output folder, or "".
        options: the options of the execute panel.
        reuses_matrices_b: True while saved SISO matrices are reused.
        case_tuple: the Case objects that the user added, in
            the order of their list.
        disabled_case_tuple: those of them that the execution skips, in
            the same order.
        documentation: the choices of the documentation panel.
    """

    # LLFR-00007: the current choices and the elements of the set.
    choice: FilterChoice = FilterChoice()
    filter_set_tuple: tuple = ()
    # LLFR-00230: the choices of the analysis panel.
    manager_path_str: str = ""
    analysis_set_tuple: tuple = ()
    # LLFR-00272: the choices of the execute panel.
    output_folder_path_str: str = ""
    options: ExecutionOptions = ExecutionOptions()
    case_tuple: tuple = ()
    # LLFR-00346: nothing is reused until the user asks for it.
    reuses_matrices_b: bool = False
    # LLFR-00400: the cases that the user disabled.
    disabled_case_tuple: tuple = ()
    # LLFR-00443: the choices of the documentation panel.
    documentation: DocumentationChoice = DocumentationChoice()
    # LLFR-00543: the custom analyses that the analysis panel offers.
    custom_path_str: str = ""


# What a path of a choice leads to, as the user reads it (LLFR-00009).
FOLDER_KIND_STR = "folder"
INDEX_KIND_STR = "index"
ENVELOPE_KIND_STR = "envelope filter"
MANAGER_KIND_STR = "analysis model manager"
CUSTOM_KIND_STR = "custom analysis and criteria file"
OUTPUT_KIND_STR = "output folder"
RESULTS_KIND_STR = "results folder"
DEFINITION_KIND_STR = "summary table definition"
FOLDER_KIND_TUPLE = (FOLDER_KIND_STR, OUTPUT_KIND_STR, RESULTS_KIND_STR)
# LLFR-00444: what each path of the documentation panel leads to.
DOCUMENTATION_KIND_DICT = {
    "results_folder_path_str": RESULTS_KIND_STR,
    "sub_filter_path_str": ENVELOPE_KIND_STR,
    "definition_path_str": DEFINITION_KIND_STR,
    "criteria_path_str": CUSTOM_KIND_STR}


def files_in_use(session: Session, kind_str: str) -> list:
    """List the files of a kind that the panels use (LLFR-00753).

    Inputs:
        session: the session.
        kind_str: ENVELOPE_KIND_STR, CUSTOM_KIND_STR or
            DEFINITION_KIND_STR.
    Outputs: tuples (name of the panel, path), with each file only once.
    """
    documentation = session.documentation
    path_dict = {
        ENVELOPE_KIND_STR: (
            ("Filtering", session.choice.envelope_filter_path_str),
            ("Documentation", documentation.sub_filter_path_str)),
        CUSTOM_KIND_STR: (
            ("Analysis", session.custom_path_str),
            ("Documentation", documentation.criteria_path_str)),
        DEFINITION_KIND_STR: (
            ("Documentation", documentation.definition_path_str),)}
    file_dict = {}
    for panel_str, path_str in path_dict[kind_str]:
        if path_str:
            file_dict.setdefault(os.path.realpath(path_str),
                                 (panel_str, path_str))
    return list(file_dict.values())


def with_cases(session: Session, case_list: list) -> Session:
    """Replace the cases of a session, each once (LLFR-00267).

    Inputs:
        session: the session to change.
        case_list: tuples (Case, True when it is disabled). When a case
            is there twice, it is disabled only if both are.
    Outputs: a new session with those cases (LLFR-00400).
    """
    enabled_set = {case for case, is_disabled_b in case_list
                   if not is_disabled_b}
    case_tuple = tuple(dict.fromkeys(case for case, _ in case_list))
    return dataclasses.replace(
        session, case_tuple=case_tuple, disabled_case_tuple=tuple(
            case for case in case_tuple if case not in enabled_set))


def missing_paths(session: Session) -> list:
    """List the files and folders of a session that don't exist.

    Inputs:
        session: the session to check.
    Outputs: a list of tuples (path, one of the kinds above), each once,
        in the order in which the session holds them.
    """
    # LLFR-00009, LLFR-00227: the paths of the choices and of the sets.
    path_list = []
    for choice in (session.choice, *session.filter_set_tuple,
                   *(case.choice for case in session.case_tuple)):
        path_list += [(choice.folder_path_str, FOLDER_KIND_STR),
                      (choice.index_path_str, INDEX_KIND_STR),
                      (choice.envelope_filter_path_str, ENVELOPE_KIND_STR)]
    path_list += [(path_str, MANAGER_KIND_STR)
                  for path_str in manager_paths(session)]
    path_list += [(path_str, CUSTOM_KIND_STR)
                  for path_str in custom_paths(session)]
    path_list.append((session.output_folder_path_str, OUTPUT_KIND_STR))
    path_list += [(getattr(session.documentation, field_str), kind_str)
                  for field_str, kind_str in DOCUMENTATION_KIND_DICT.items()]
    missing_list = []
    for path_str, kind_str in path_list:
        exists = (os.path.isdir if kind_str in FOLDER_KIND_TUPLE
                  else os.path.isfile)
        if (path_str and not exists(path_str)
                and (path_str, kind_str) not in missing_list):
            missing_list.append((path_str, kind_str))
    return missing_list


def manager_paths(session: Session) -> list:
    """List the analysis model managers of a session (LLFR-00219).

    Inputs:
        session: the session.
    Outputs: the path of the chosen manager and those of the analysis
        set and of the cases, each once.
    """
    path_list = [session.manager_path_str]
    path_list += [element.manager_path_str
                  for element in session.analysis_set_tuple]
    path_list += [element.manager_path_str for case in session.case_tuple
                  for element in case.analysis_tuple]
    return [path_str for path_str in dict.fromkeys(path_list) if path_str]


def with_one_manager(session: Session, panel_path_str: str) -> tuple:
    """Keep one manager in an opened analysis set (LLFR-00647).

    Inputs:
        session: the session that has the opened set.
        panel_path_str: the manager of the analysis panel, or "".
    Outputs: a tuple (the session with that manager also in the panel
        (LLFR-00646), the paths of the managers left out). An empty set
        changes nothing.
    """
    path_list = list(dict.fromkeys(
        element.manager_path_str for element in session.analysis_set_tuple))
    if not path_list:
        return session, []
    kept_str = (panel_path_str if panel_path_str in path_list
                else path_list[0])
    return dataclasses.replace(
        session, manager_path_str=kept_str,
        analysis_set_tuple=tuple(
            element for element in session.analysis_set_tuple
            if element.manager_path_str == kept_str)), [
                path_str for path_str in path_list if path_str != kept_str]


def custom_paths(session: Session) -> list:
    """List the custom analysis files of a session (LLFR-00543).

    Inputs:
        session: the session.
    Outputs: the path of the chosen file and those of the analysis set
        and of the cases, each once.
    """
    path_list = [session.custom_path_str]
    for element_tuple in (session.analysis_set_tuple, *(
            case.analysis_tuple for case in session.case_tuple)):
        path_list += [element.custom_path_str for element in element_tuple]
    return [path_str for path_str in dict.fromkeys(path_list) if path_str]


def with_new_paths(session: Session, new_path_dict: dict) -> Session:
    """Replace the paths of a session that moved.

    Inputs:
        session: the session to change.
        new_path_dict: the new path of each tuple of missing_paths.
    Outputs: a new session, in which every other path is the same.
    """
    def moved(choice: FilterChoice) -> FilterChoice:
        """Replace the paths of one choice (LLFR-00009).

        Inputs:
            choice: the choice to change.
        Outputs: the choice with its new paths.
        """
        return dataclasses.replace(
            choice,
            folder_path_str=new_path_dict.get(
                (choice.folder_path_str, FOLDER_KIND_STR),
                choice.folder_path_str),
            index_path_str=new_path_dict.get(
                (choice.index_path_str, INDEX_KIND_STR),
                choice.index_path_str),
            envelope_filter_path_str=new_path_dict.get(
                (choice.envelope_filter_path_str, ENVELOPE_KIND_STR),
                choice.envelope_filter_path_str))

    def moved_manager(path_str: str) -> str:
        """Replace the path of a manager (LLFR-00227).

        Inputs:
            path_str: the path that the file holds.
        Outputs: its new path, or the same one.
        """
        return new_path_dict.get((path_str, MANAGER_KIND_STR), path_str)

    def moved_custom(path_str: str) -> str:
        """Replace the path of a custom analysis file (LLFR-00543).

        Inputs:
            path_str: the path that the file holds.
        Outputs: its new path, or the same one.
        """
        return new_path_dict.get((path_str, CUSTOM_KIND_STR), path_str)

    def moved_analyses(analysis_tuple: tuple) -> tuple:
        """Replace the files of analyses (LLFR-00227, LLFR-00543).

        Inputs:
            analysis_tuple: AnalysisElement objects.
        Outputs: the analyses with their new paths, each once.
        """
        # LLFR-00215: two old paths may lead to the same file now.
        return unique_elements([dataclasses.replace(
            element,
            manager_path_str=moved_manager(element.manager_path_str),
            custom_path_str=moved_custom(element.custom_path_str))
            for element in analysis_tuple])

    def moved_documentation(
            documentation: DocumentationChoice) -> DocumentationChoice:
        """Replace the paths of the documentation panel (LLFR-00009).

        Inputs:
            documentation: the choices that the file holds.
        Outputs: the choices with their new paths.
        """
        path_dict = {
            field_str: getattr(documentation, field_str)
            for field_str in DOCUMENTATION_KIND_DICT}
        return dataclasses.replace(documentation, **{
            field_str: new_path_dict.get(
                (path_str, DOCUMENTATION_KIND_DICT[field_str]), path_str)
            for field_str, path_str in path_dict.items()})

    # LLFR-00009: the same new path is used wherever the old one was.
    moved_session = dataclasses.replace(
        session,
        choice=moved(session.choice),
        filter_set_tuple=tuple(moved(choice) for choice
                               in session.filter_set_tuple),
        manager_path_str=moved_manager(session.manager_path_str),
        custom_path_str=moved_custom(session.custom_path_str),
        output_folder_path_str=new_path_dict.get(
            (session.output_folder_path_str, OUTPUT_KIND_STR),
            session.output_folder_path_str),
        analysis_set_tuple=moved_analyses(session.analysis_set_tuple),
        documentation=moved_documentation(session.documentation))
    return with_cases(moved_session, [
        (dataclasses.replace(
            case, choice=moved(case.choice),
            analysis_tuple=moved_analyses(case.analysis_tuple)),
         case in session.disabled_case_tuple)
        for case in session.case_tuple])
