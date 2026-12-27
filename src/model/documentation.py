"""The generation of the documents and of the summary tables.

This module has no user interface code (COR-00009).
"""

import dataclasses
import os

from model.analysis_manager import AnalysisManager, read_siso_matrix
from model.documents import (
    DocumentContent, DocumentPlot, DocumentSection, pdf_bytes, word_bytes)
from model.envelope_filter_file import read_envelope_filter
from model.files import FileProblem, reason_of
from model.mat_cells import cell_rows
from model.numbers import number_text
from model.result_cases import (
    ResultCase, case_name, dict_of, find_kpi_files, folder_prefixes,
    read_case)
from model.result_files import MONTH_TUPLE, date_of
from model.session import (
    PDF_FORMAT_STR, DocumentationChoice, ExecutionOptions)
from model.siso_matrix import (
    CONFIGURATION_ROW_STR, FOLDER_ROW_STR, base_name)
from model.summary_table import MissingVariables, case_table, workbook_bytes
from model.table_definition import read_definition
from model.version import read_version

DOCUMENT_PREFIX_STR = "Documentation_"
TABLE_PREFIX_STR = "SummaryTable_"
NOTHING_STR = "none"


@dataclasses.dataclass(frozen=True)
class DocumentationState:
    """What the user sees and can do in the generation (LLFR-00469).

    Inputs:
        can_start_b: False while something is missing (LLFR-00470).
        is_running_b: whether it runs.
        done_i, total_i: the cases already documented and all of them.
        case_str: the name of the running case, or "".
        created_tuple: the paths of the files of the last generation.
    """

    can_start_b: bool
    is_running_b: bool = False
    done_i: int = 0
    total_i: int = 0
    case_str: str = ""
    created_tuple: tuple = ()


class DocumentationRun:
    """One generation of the documentation of a folder (HLFR-00145).

    Inputs:
        choice: the choices of the documentation panel.
        date_str: the date of the files, as date_text gave it.

    Attributes:
        name_list: the names of the cases, known after the first step.
        done_i: how many of them are ready.
        file_dict: the content of each file to write, by its path. It is
            complete after the last step (LLFR-00474).
        left_out_list: tuples (case, reason) of those that can't be used
            (LLFR-00476).
        missing_list: tuples (case, variables) of those that lack a
            variable for the summary table (LLFR-00468).
    """

    def __init__(self, choice: DocumentationChoice, date_str: str) -> None:
        """Start without results (LLFR-00474).

        Inputs:
            choice, date_str: see the class.
        Outputs: none.
        """
        self.choice = choice
        self.date_str = date_str
        self.name_list = []
        # What comes before the name of each case (LLFR-00517).
        self.prefix_dict = {}
        self.done_i = 0
        self.file_dict = {}
        self.left_out_list = []
        self.missing_list = []
        # By the path of each manager (LLFR-00452).
        self.case_dict = {}
        self.section_dict = {}
        self.table_dict = {}
        self.no_table_set = set()

    def steps(self):
        """Prepare the files, one case at a time (LLFR-00480).

        Inputs: none.
        Outputs: a generator that gives True after each step. Raises
            OSError and FileProblem when nothing can be generated.
        """
        choice = self.choice
        folder_str = choice.results_folder_path_str
        try:
            path_list = find_kpi_files(folder_str)
        except OSError as error:
            raise FileProblem(f"The folder {folder_str} can't be read: "
                              f"{reason_of(error)}") from error
        if not path_list:
            # LLFR-00475: neither the folder nor its subfolders.
            raise FileProblem("The results folder has no partial KPI "
                              f"matrix:\n{folder_str}")
        envelope_filter, variable_list = None, []
        if choice.creates_tables_b:
            if choice.sub_filter_path_str:
                envelope_filter = read_choice(
                    lambda path_str: read_envelope_filter(path_str)[0],
                    choice.sub_filter_path_str)
            if choice.definition_path_str:
                variable_list = read_choice(read_definition,
                                            choice.definition_path_str)
        self.prefix_dict = folder_prefixes(folder_str, path_list)
        self.name_list = [self.prefix_dict[path_str] + case_name(path_str)
                          for path_str in path_list]
        yield True
        for path_str in path_list:
            try:
                self.add_case(path_str, envelope_filter, variable_list)
            except (OSError, FileProblem) as error:
                self.left_out_list.append((
                    self.name_list[self.done_i],
                    f"{os.path.basename(path_str)}: {reason_of(error)}"))
            except (TypeError, ValueError, LookupError,
                    AttributeError):
                # LLFR-00476: a cell holds what plat never writes.
                self.left_out_list.append((
                    self.name_list[self.done_i],
                    f"{os.path.basename(path_str)}: its contents or those "
                    "of its SISO matrix file are damaged."))
            self.done_i += 1
            yield True
        end_dict = self.file_ends()
        for manager_str, end_str in end_dict.items():
            self.add_document(manager_str, end_str)
            yield True
        for manager_str, end_str in end_dict.items():
            # LLFR-00467: a table that lacks a variable isn't created.
            if choice.creates_tables_b and (
                    manager_str not in self.no_table_set):
                self.file_dict[os.path.join(
                    folder_str, f"{TABLE_PREFIX_STR}{end_str}.xlsx")] = (
                        workbook_bytes(self.table_dict[manager_str]))
                yield True

    def add_case(self, path_str: str, envelope_filter,
                 variable_list: list) -> None:
        """Prepare the section and the table of a case (LLFR-00458).

        Inputs:
            path_str: the path of its partial KPI matrix file.
            envelope_filter: the sub-filter, or None.
            variable_list: the variables of the definition.
        Outputs: none. Raises OSError and FileProblem when its files
            can't be used.
        """
        case = read_case(path_str, self.prefix_dict[path_str])
        section = DocumentSection(case.name_str, case_details(case),
                                  case_plots(case))
        manager_str = case.manager_path_str
        if self.choice.creates_tables_b:
            try:
                self.table_dict.setdefault(manager_str, []).append(
                    case_table(case, envelope_filter, variable_list))
            except MissingVariables as missing:
                self.no_table_set.add(manager_str)
                self.missing_list.append((case.name_str, str(missing)))
        self.case_dict.setdefault(manager_str, []).append(case)
        self.section_dict.setdefault(manager_str, []).append(section)

    def file_ends(self) -> dict:
        """Name the files of each manager (LLFR-00453 to LLFR-00455).

        Inputs: none.
        Outputs: what comes after the prefix, without the extension, by
            the path of the manager.
        """
        end_dict = {}
        taken_set = set()
        for manager_str in self.case_dict:
            name_str = base_name(manager_str)
            own_str, number_i = name_str, 2
            # Most systems see no difference between "a" and "A".
            while (own_str.lower() in taken_set
                   or self.is_there(own_str + self.date_str)):
                own_str = f"{name_str}_{number_i}"
                number_i += 1
            taken_set.add(own_str.lower())
            end_dict[manager_str] = own_str + self.date_str
        return end_dict

    def is_there(self, end_str: str) -> bool:
        """Tell whether a file would replace another one (LLFR-00533).

        Inputs:
            end_str: what comes after the prefix, without the extension.
        Outputs: True when the document or the summary table exists.
        """
        name_list = [DOCUMENT_PREFIX_STR + end_str + self.document_type()]
        if self.choice.creates_tables_b:
            name_list.append(f"{TABLE_PREFIX_STR}{end_str}.xlsx")
        return any(os.path.lexists(os.path.join(
            self.choice.results_folder_path_str, name_str))
            for name_str in name_list)

    def document_type(self) -> str:
        """Return the extension of the documents (LLFR-00509).

        Inputs: none.
        Outputs: the extension, with its dot.
        """
        return (".pdf" if self.choice.format_str == PDF_FORMAT_STR
                else ".docx")

    def add_document(self, manager_str: str, end_str: str) -> None:
        """Prepare the document of a manager (LLFR-00460).

        Inputs:
            manager_str: the path of the manager.
            end_str: what file_ends gave for it.
        Outputs: none.
        """
        detail_list = [
            ("Version of plat", read_version()),
            ("Date", date_words(self.date_str)),
            ("Results folder", self.choice.results_folder_path_str),
            ("File of the manager", manager_str)]
        # The revision may have changed between two cases.
        value_dict = {}
        for case in self.case_dict[manager_str]:
            for name_str, value in dict_of(case.manager_tuple).items():
                value_dict.setdefault(name_str, {})[text_of(value)] = True
        detail_list += [(capitalized(name_str), "; ".join(text_dict))
                        for name_str, text_dict in value_dict.items()]
        content = DocumentContent(
            f"Linear analysis: {base_name(manager_str)}",
            tuple(detail_list), tuple(self.section_dict[manager_str]))
        type_str = self.document_type()
        path_str = os.path.join(
            self.choice.results_folder_path_str, DOCUMENT_PREFIX_STR
            + end_str + type_str)
        self.file_dict[path_str] = (pdf_bytes if type_str == ".pdf"
                                    else word_bytes)(content)


def read_choice(read, path_str: str):
    """Read a file that the panel chose (LLFR-00440, LLFR-00495).

    Inputs:
        read: the function that reads it.
        path_str: its path.
    Outputs: what the function gives. Raises FileProblem with the name of
        the file.
    """
    try:
        return read(path_str)
    except (OSError, FileProblem) as error:
        raise FileProblem(f"{os.path.basename(path_str)}: "
                          f"{reason_of(error)}") from error


def case_plots(case: ResultCase) -> tuple:
    """Draw the plots of a case from its SISO matrix (LLFR-00458).

    Inputs:
        case: the results.
    Outputs: a DocumentPlot for each analysis. Raises OSError and
        FileProblem when the matrix can't be used.
    """
    analysis_dict = case.analysis_dict()
    manager = AnalysisManager(read_siso_matrix(case.matrix_path_str),
                              analysis_dict)
    plot_list = []
    for siso_str, analysis_list in analysis_dict.items():
        content_list = manager.run_system(
            siso_str, ExecutionOptions(saves_plots_b=True), False).values()
        plot_list += [
            DocumentPlot(f"{siso_str}, {analysis_str}", content_bytes)
            for analysis_str, content_bytes
            in zip(analysis_list, content_list)]
    return tuple(plot_list)


def case_details(case: ResultCase) -> tuple:
    """Say where the results of a case come from (LLFR-00461).

    Inputs:
        case: the results.
    Outputs: tuples (name, text).
    """
    information_dict = dict_of(case.information_tuple)
    return (
        *((title_str, text_of(information_dict.get(name_str)))
          for title_str, name_str in (
              ("Model folder", FOLDER_ROW_STR), ("Index", "index"),
              ("Envelope filter", "envelope filter"),
              ("Configuration", CONFIGURATION_ROW_STR))),
        ("Linear models", str(len(cell_rows(case.kpi_array)) - 1)),
        ("Date", date_words(case.kpi_path_str)))


def text_of(value) -> str:
    """Write a value of an information (LLFR-00460).

    Inputs:
        value: a text, a number or None.
    Outputs: its text, or "none" when it is empty.
    """
    if isinstance(value, float):
        return number_text(value)
    return value or NOTHING_STR


def capitalized(name_str: str) -> str:
    """Start a name with an uppercase letter (LLFR-00460).

    Inputs:
        name_str: the name.
    Outputs: the name, whose other letters stay as they are.
    """
    return name_str[:1].upper() + name_str[1:]


def date_words(path_str: str) -> str:
    """Write the date of a file for the reader (LLFR-00461).

    Inputs:
        path_str: its path, or only the date of its name.
    Outputs: a text such as "Dec-27-2026 13:05", or "none".
    """
    date_tuple = date_of(path_str)
    if not date_tuple:
        return NOTHING_STR
    year_i, month_i, day_i, hour_i, minute_i = date_tuple
    return (f"{MONTH_TUPLE[month_i - 1]}-{day_i:02d}-{year_i} "
            f"{hour_i:02d}:{minute_i:02d}")
