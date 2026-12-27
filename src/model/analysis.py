"""The SISO systems, their analyses and the elements of the analysis set.

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import os

BROKEN_LOOP_STR = "broken loop"
COMMAND_STR = "command"
# LLFR-00211: the names of the analyses, in the order of their list.
ANALYSIS_NAME_TUPLE = ("Step input", "Ramp input", "Bode", "Nichols",
                       "Poles map", "Pole-zero map")
# LLFR-00382: old files may still have this one.
REMOVED_ANALYSIS_STR = "Handling qualities"
# HLFR-00080, HLFR-00081: the analyses of each type of SISO system.
TYPE_ANALYSIS_DICT = {
    BROKEN_LOOP_STR: ANALYSIS_NAME_TUPLE[2:],
    COMMAND_STR: ANALYSIS_NAME_TUPLE[:2] + ANALYSIS_NAME_TUPLE[4:]}


@dataclasses.dataclass(frozen=True)
class SisoModel:
    """A SISO system that an analysis model manager offers (LLFR-00205).

    Inputs:
        name_str: its name.
        type_str: BROKEN_LOOP_STR or COMMAND_STR.
    """

    name_str: str
    type_str: str


@dataclasses.dataclass(frozen=True)
class AnalysisElement:
    """An element of the analysis set (LLFR-00217).

    Inputs:
        manager_path_str: the path of the manager file.
        siso_name_str: the name of the SISO system.
        analysis_name_str: a name of ANALYSIS_NAME_TUPLE.
    """

    manager_path_str: str
    siso_name_str: str
    analysis_name_str: str


@dataclasses.dataclass(frozen=True)
class AnalysisState:
    """What the analysis panel shows.

    Inputs:
        manager_path_str: the chosen manager, or "" (LLFR-00203).
        siso_model_tuple: its SisoModel objects (LLFR-00206).
        loading_path_str: the manager that is being read for the list, or
            "" (LLFR-00207).
        needs_matlab_b: True when the manager waits for a MATLAB
            (LLFR-00247).
        analysis_set_tuple: the elements of the analysis set.
        unavailable_set: the elements that can't be used (LLFR-00220,
            LLFR-00234).
    """

    manager_path_str: str = ""
    siso_model_tuple: tuple = ()
    loading_path_str: str = ""
    needs_matlab_b: bool = False
    analysis_set_tuple: tuple = ()
    unavailable_set: frozenset = frozenset()


def shared_analyses(siso_model_list: list) -> tuple:
    """Find the analyses that all the SISO systems have.

    Inputs:
        siso_model_list: the selected SisoModel objects.
    Outputs: the names of the analyses, in their order (LLFR-00211);
        empty without a SISO system (LLFR-00210).
    """
    if not siso_model_list:
        return ()
    return tuple(name_str for name_str in ANALYSIS_NAME_TUPLE
                 if all(name_str in TYPE_ANALYSIS_DICT[siso_model.type_str]
                        for siso_model in siso_model_list))


def available_elements(element_tuple: tuple, manager_path_str: str,
                       siso_model_tuple: tuple) -> tuple:
    """Leave out the analyses that a type doesn't have (LLFR-00387).

    Inputs:
        element_tuple: AnalysisElement objects.
        manager_path_str: the path of the manager that was read.
        siso_model_tuple: its SisoModel objects.
    Outputs: the other elements, in their order. Those of other managers
        and of unknown SISO systems stay.
    """
    type_dict = {siso_model.name_str: siso_model.type_str
                 for siso_model in siso_model_tuple}
    return tuple(
        element for element in element_tuple
        if element.manager_path_str != manager_path_str
        or element.siso_name_str not in type_dict
        or element.analysis_name_str in TYPE_ANALYSIS_DICT[
            type_dict[element.siso_name_str]])


def add_elements(analysis_set_tuple: tuple, manager_path_str: str,
                 siso_name_list: list, analysis_name_list: list) -> tuple:
    """Add analyses to an analysis set (LLFR-00214).

    Inputs:
        analysis_set_tuple: the elements that the set has.
        manager_path_str: the path of the manager of the SISO systems.
        siso_name_list: the names of the selected SISO systems.
        analysis_name_list: the names of the selected analyses.
    Outputs: the new set, with the new elements at its end
        (LLFR-00216) and each one only once (LLFR-00215).
    """
    new_list = [AnalysisElement(manager_path_str, siso_str, analysis_str)
                for siso_str in siso_name_list
                for analysis_str in analysis_name_list]
    return tuple(dict.fromkeys([*analysis_set_tuple, *new_list]))


def element_text(element: AnalysisElement) -> tuple:
    """Describe an element of the analysis set (LLFR-00218).

    Inputs:
        element: the element.
    Outputs: the name of its manager without ".m", and the rest of the
        text, which starts with a comma.
    """
    file_name_str = os.path.basename(element.manager_path_str)
    return (os.path.splitext(file_name_str)[0],
            f", {element.siso_name_str}, {element.analysis_name_str}")
