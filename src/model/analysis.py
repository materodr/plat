"""The SISO systems, their analyses and the elements of the analysis set.

This module is pure Python and has no user interface code (COR-00009).
"""

import dataclasses
import math
import os
import re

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
# HLFR-00170: those from which the user can make custom analyses.
CUSTOMIZABLE_TUPLE = ("Bode", "Poles map", "Pole-zero map")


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
        analysis_name_str: a name of ANALYSIS_NAME_TUPLE or that of a
            custom analysis.
        custom_path_str: the path of the file of the custom analysis, or
            "" (LLFR-00544).
    """

    manager_path_str: str
    siso_name_str: str
    analysis_name_str: str
    custom_path_str: str = ""


@dataclasses.dataclass(frozen=True)
class AnalysisDefinition:
    """What an analysis does: which one it is and its frequencies.

    Inputs:
        name_str: its name.
        original_name_str: a name of ANALYSIS_NAME_TUPLE, which is also
            name_str unless it is a custom analysis.
        minimum_rads, maximum_rads: the frequencies that it considers
            (HLFR-00171); 0 and infinite mean no limit (LLFR-00535).
    """

    name_str: str
    original_name_str: str
    minimum_rads: float = 0.0
    maximum_rads: float = math.inf

    def is_custom(self) -> bool:
        """Tell a custom analysis from an original one (LLFR-00537).

        Inputs: none.
        Outputs: True for a custom one.
        """
        return self.name_str != self.original_name_str


def original_name(name_str: str) -> str:
    """Find the original analysis of a name (LLFR-00537).

    Inputs:
        name_str: the name of an analysis, such as "Bode mid".
    Outputs: a name of ANALYSIS_NAME_TUPLE, such as "Bode", or "" when
        no analysis can have that name.
    """
    if name_str in ANALYSIS_NAME_TUPLE:
        return name_str
    return next((original_str for original_str in CUSTOMIZABLE_TUPLE
                 if name_str.startswith(original_str + " ")), "")


def name_key(name_str: str) -> str:
    """Write a name as the names of files see it (LLFR-00539).

    Inputs:
        name_str: the name of an analysis.
    Outputs: a text that is the same for the names that would give the
        same file.
    """
    return re.sub(r'[ \-\\/:*?"<>|]', "_", name_str).lower()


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
            LLFR-00234, LLFR-00549).
        custom_path_str: the chosen custom analysis file, or ""
            (HLFR-00176).
        custom_tuple: the AnalysisDefinition objects of that file.
    """

    manager_path_str: str = ""
    siso_model_tuple: tuple = ()
    loading_path_str: str = ""
    needs_matlab_b: bool = False
    analysis_set_tuple: tuple = ()
    unavailable_set: frozenset = frozenset()
    custom_path_str: str = ""
    custom_tuple: tuple = ()


def shared_analyses(siso_model_list: list,
                    custom_tuple: tuple = ()) -> tuple:
    """Find the analyses that all the SISO systems have.

    Inputs:
        siso_model_list: the selected SisoModel objects.
        custom_tuple: the AnalysisDefinition objects of the custom
            analyses.
    Outputs: the names of the analyses, in their order (LLFR-00211), and
        then those of the custom ones (LLFR-00545); empty without a SISO
        system (LLFR-00210).
    """
    if not siso_model_list:
        return ()
    name_list = [*ANALYSIS_NAME_TUPLE, *(
        definition.name_str for definition in custom_tuple)]
    return tuple(name_str for name_str in name_list
                 if all(original_name(name_str)
                        in TYPE_ANALYSIS_DICT[siso_model.type_str]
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
        or original_name(element.analysis_name_str) in TYPE_ANALYSIS_DICT[
            type_dict[element.siso_name_str]])


def add_elements(analysis_set_tuple: tuple, manager_path_str: str,
                 siso_name_list: list, analysis_name_list: list,
                 custom_path_str: str = "") -> tuple:
    """Add analyses to an analysis set (LLFR-00214).

    Inputs:
        analysis_set_tuple: the elements that the set has.
        manager_path_str: the path of the manager of the SISO systems.
        siso_name_list: the names of the selected SISO systems.
        analysis_name_list: the names of the selected analyses.
        custom_path_str: the file of the custom ones (LLFR-00544).
    Outputs: the new set, with the new elements at its end
        (LLFR-00216) and each one only once (LLFR-00215).
    """
    new_list = [AnalysisElement(
        manager_path_str, siso_str, analysis_str,
        "" if analysis_str in ANALYSIS_NAME_TUPLE else custom_path_str)
        for siso_str in siso_name_list
        for analysis_str in analysis_name_list]
    return unique_elements([*analysis_set_tuple, *new_list])


def unique_elements(element_list: list) -> tuple:
    """Keep each analysis of a SISO system once (LLFR-00215).

    Inputs:
        element_list: AnalysisElement objects.
    Outputs: the elements, each at its first place. Of two custom
        analyses of the same name, the last one stays (LLFR-00546).
    """
    element_dict = {}
    for element in element_list:
        element_dict[(element.manager_path_str, element.siso_name_str,
                      name_key(element.analysis_name_str))] = element
    return tuple(element_dict.values())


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
