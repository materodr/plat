"""What the documents with the plots have (HLFR-00148).

Their files are made by model.document_files. This module has no user
interface code (COR-00009).
"""

import dataclasses

INTRODUCTION_STR = "Introduction"
CASES_TITLE_STR = "Cases"
CRITERIA_TITLE_STR = "Criteria and colors"


@dataclasses.dataclass(frozen=True)
class DocumentPlot:
    """A plot of a document (LLFR-00458).

    Inputs:
        title_str: its SISO system and its analysis.
        content_bytes: the PNG image.
    """

    title_str: str
    content_bytes: bytes


@dataclasses.dataclass(frozen=True)
class DocumentSection:
    """The section of a case (HLFR-00149).

    Inputs:
        title_str: the name of the case.
        detail_tuple: tuples (name, text) about the case, which the
            introduction shows (LLFR-00461).
        plot_tuple: its DocumentPlot objects.
    """

    title_str: str
    detail_tuple: tuple
    plot_tuple: tuple


@dataclasses.dataclass(frozen=True)
class DocumentContent:
    """All that a document has (HLFR-00151).

    Inputs:
        title_str: its title.
        detail_tuple: tuples (name, text), the origin of the results.
        section_tuple: its DocumentSection objects.
        criteria_tuple: tuples (name, text) that explain the criteria and
            the colors (HLFR-00200).
    """

    title_str: str
    detail_tuple: tuple
    section_tuple: tuple
    criteria_tuple: tuple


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
