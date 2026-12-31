"""The criteria that changed after the execution (HLFR-00267).

This module is pure Python and has no user interface code (COR-00009).
"""

from model.criteria import analysis_criteria
from model.custom_analysis import element_definitions, read_criteria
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


def session_changes(session: Session, case_list: list) -> dict:
    """Compare the criteria of the two panels (LLFR-00881).

    Inputs:
        session: the choices of the user.
        case_list: the Case objects that the full run has.
    Outputs: the names of the analyses with different criteria, by the
        name of the case. Raises OSError and FileProblem when a file can't
        be used.
    """
    used_str = session.custom_path_str
    chosen_str = session.documentation.criteria_path_str
    # LLFR-00878: only the documents have the plots.
    if used_str == chosen_str or not session.documentation.format_tuple:
        return {}
    used_tuple = read_criteria(used_str)
    chosen_tuple = read_criteria(chosen_str)
    changed_dict = {}
    for case in case_list:
        name_list = changed_analyses(
            used_tuple, chosen_tuple,
            list(element_definitions(case.analysis_tuple).values()))
        if name_list:
            changed_dict[case_text(case)] = name_list
    return changed_dict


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
            "criteria for these cases. The PDF and Word documents can't be "
            f"created then:\n{case_lines(changed_dict)}\n\nTo get the "
            "documents, choose the same custom analysis and criteria file "
            "in both panels.")
