"""The criteria that changed after the execution (HLFR-00267).

This module is pure Python and has no user interface code (COR-00009).
"""

from model.criteria import analysis_criteria
from model.custom_analysis import element_definitions, read_criteria
from model.files import FileProblem
from model.session import Session
from model.siso_matrix import case_text

WARNING_TITLE_STR = "The criteria are different from those of the plots"
ONLY_TABLES_STR = "Create only the summary tables"
OTHER_FILES_STR = "Create the other files"


def changed_analyses(used_tuple: tuple, chosen_tuple: tuple,
                     definition_list: list) -> list:
    """Find the analyses whose criteria are different (LLFR-00871).

    Inputs:
        used_tuple: the Criterion objects of the plots.
        chosen_tuple: those of the documentation.
        definition_list: the AnalysisDefinition objects of a case.
    Outputs: the names of the analyses, each once.
    """
    return list(dict.fromkeys(
        definition.name_str for definition in definition_list
        if analysis_criteria(used_tuple, definition)
        != analysis_criteria(chosen_tuple, definition)))


def add_changes(changed_dict: dict, name_str: str, name_list: list) -> None:
    """Keep the analyses of a case (LLFR-00873).

    Inputs:
        changed_dict: the names of the analyses, by the name of the case,
            to which they are added. Several cases can have one name.
        name_str: the name of the case.
        name_list: the names of its analyses with different criteria.
    Outputs: none.
    """
    if name_list:
        changed_dict[name_str] = list(dict.fromkeys(
            changed_dict.get(name_str, []) + name_list))


def session_changes(session: Session, case_list: list) -> tuple:
    """Compare the criteria of the two panels (LLFR-00881).

    Inputs:
        session: the choices of the user.
        case_list: the Case objects that the full run has.
    Outputs: a tuple (the names of the analyses with different criteria,
        by the name of the case, and True when another manager still gets
        its documents, LLFR-00876). Raises OSError and FileProblem when a
        file with criteria can't be used.
    """
    used_str = session.custom_path_str
    chosen_str = session.documentation.criteria_path_str
    # LLFR-00878: only the documents have the plots.
    if used_str == chosen_str or not session.documentation.format_tuple:
        return {}, True
    used_tuple = read_criteria(used_str)
    chosen_tuple = read_criteria(chosen_str)
    changed_dict = {}
    manager_set = set()
    changed_manager_set = set()
    for case in case_list:
        try:
            definition_dict = element_definitions(case.analysis_tuple)
        except FileProblem:
            # The execution says why this case fails.
            continue
        name_list = changed_analyses(used_tuple, chosen_tuple,
                                     list(definition_dict.values()))
        add_changes(changed_dict, case_text(case), name_list)
        # LLFR-00684: an older case can have several managers.
        for element, definition in definition_dict.items():
            manager_set.add(element.manager_path_str)
            if definition.name_str in name_list:
                changed_manager_set.add(element.manager_path_str)
    return changed_dict, bool(manager_set - changed_manager_set)


def case_lines(changed_dict: dict) -> str:
    """Name the cases with their analyses (LLFR-00873).

    Inputs:
        changed_dict: the names of the analyses, by the name of the case.
    Outputs: a text with one line for each case.
    """
    return "\n".join(f"{name_str}: {', '.join(analysis_list)}"
                     for name_str, analysis_list in changed_dict.items())


def results_text(changed_dict: dict) -> str:
    """Write the warning about results (LLFR-00873, LLFR-00883).

    Inputs:
        changed_dict: the names of the analyses, by the name of the case.
    Outputs: why the documents can't be created, and what to do.
    """
    return ("The plots of these cases were created with other criteria "
            "than those of the documentation panel. The PDF and Word "
            "documents of their managers can't be created with these "
            f"plots:\n{case_lines(changed_dict)}\n\nTo get the documents, "
            "choose the same custom analysis and criteria file in the "
            "analysis panel and in the documentation panel, and run these "
            "cases again.")


def panels_text(changed_dict: dict) -> str:
    """Write the warning at the start of a full run (LLFR-00881).

    Inputs:
        changed_dict: the names of the analyses, by the name of the case.
    Outputs: why the documents won't be created, and what to do.
    """
    return ("The analysis panel and the documentation panel have different "
            "criteria for these cases. The PDF and Word documents of their "
            "managers can't be created then:\n"
            f"{case_lines(changed_dict)}\n\nTo get the documents, choose "
            "the same custom analysis and criteria file in both panels.")
