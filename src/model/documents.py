"""What the documents with the plots have (HLFR-00148).

Their files are made by model.document_files. This module has no user
interface code (COR-00009).
"""

import dataclasses

INTRODUCTION_STR = "Introduction"
CASES_TITLE_STR = "Cases"
CRITERIA_TITLE_STR = "Criteria and colors"
# LLFR-00778: the titles of the columns of the tables.
DETAIL_HEADER_TUPLE = ("Information", "Value")
# LLFR-00780: the two tables of the criteria.
CRITERION_HEADER_TUPLE = ("KPI", "Satisfactory", "Acceptable",
                          "Unacceptable", "NaN", "Inf")
GREATER_TITLE_STR = "Greater is better"
LOWER_TITLE_STR = "Lower is better"
NO_CRITERIA_STR = "No KPI has criteria, so the summary tables have no colors."
# LLFR-00786: the note below the tables of the criteria.
CRITERIA_NOTE_STR = ("* No criteria: blue curves on the plots, white "
                     "background on the summary table.")
# LLFR-00800, LLFR-00809: what comes after the title of a plot and of a
# case.
FAILED_END_STR = ", linear models that did not pass"
MODELS_END_STR = ", linear models"
# LLFR-00803: the text of an empty list.
NO_MODELS_STR = "none"
SKIPPED_STR = "Skipped, so it has no color"


@dataclasses.dataclass(frozen=True)
class DocumentPlot:
    """A plot of a document (LLFR-00458).

    Inputs:
        title_str: its SISO system and its analysis.
        content_bytes: the PNG image.
        failed_dict: the FailedModel objects of the acceptable and of the
            unacceptable list, by the names of the results, or {} for a
            plot without criteria (HLFR-00251).
    """

    title_str: str
    content_bytes: bytes
    failed_dict: dict = dataclasses.field(default_factory=dict)


@dataclasses.dataclass(frozen=True)
class DocumentSection:
    """The section of a case (HLFR-00149).

    Inputs:
        title_str: the name of the case.
        detail_tuple: tuples (name, text) about the case, which the
            introduction shows (LLFR-00461).
        plot_tuple: its DocumentPlot objects.
        model_name_tuple: the names of its linear models (HLFR-00253).
    """

    title_str: str
    detail_tuple: tuple
    plot_tuple: tuple
    model_name_tuple: tuple = ()

    def count_text(self) -> str:
        """Say how many linear models it has (LLFR-00810).

        Inputs: none.
        Outputs: a text such as "10 linear models".
        """
        count_i = len(self.model_name_tuple)
        return f"{count_i} linear model{'' if count_i == 1 else 's'}"


@dataclasses.dataclass(frozen=True)
class DocumentContent:
    """All that a document has (HLFR-00151).

    Inputs:
        title_str: its title.
        detail_tuple: tuples (name, text), the origin of the results.
        section_tuple: its DocumentSection objects.
        criteria_tuple: tuples (name, text) that explain the criteria and
            the colors in the summary table file (HLFR-00200).
        criterion_tuple: the Criterion objects that they explain.
    """

    title_str: str
    detail_tuple: tuple
    section_tuple: tuple
    criteria_tuple: tuple
    criterion_tuple: tuple = ()


def document_text(content: DocumentContent) -> str:
    """Join the texts of a document (LLFR-00820).

    Inputs:
        content: what the document has.
    Outputs: all the texts that don't come from plat itself, and the signs
        of the criteria.
    """
    part_list = [content.title_str, "≥≤<>*"]
    detail_list = list(content.detail_tuple)
    for section in content.section_tuple:
        part_list += [section.title_str, *section.model_name_tuple]
        part_list += [plot.title_str for plot in section.plot_tuple]
        detail_list += section.detail_tuple
    for detail_tuple in detail_list:
        part_list += detail_tuple
    part_list += [criterion.analysis_name_str
                  for criterion in content.criterion_tuple]
    return "".join(part_list)


def introduction_rows(content: DocumentContent) -> list:
    """Write the introduction as rows of a sheet (HLFR-00199, LLFR-00633).

    Inputs:
        content: what the document has.
    Outputs: rows with a name and a text, or with only a title.
    """
    row_list = [[content.title_str], *content.detail_tuple, [],
                [CRITERIA_TITLE_STR], *content.criteria_tuple, [],
                [CASES_TITLE_STR]]
    for section in content.section_tuple:
        row_list += [[section.title_str], *section.detail_tuple, []]
    return [list(row) for row in row_list]
