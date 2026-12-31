"""The generation of the documents and of the summary tables.

This module has no user interface code (COR-00009).
"""

import dataclasses
import os

from model.analysis_manager import (
    AnalysisManager, column_title, read_siso_matrix)
from model.changed_criteria import add_changes, changed_analyses
from model.criteria import DIAMOND_KPI_STR
from model.custom_analysis import read_criteria
from model.documents import (
    DocumentContent, DocumentImage, DocumentPlot, DocumentSection)
from model.envelope_filter_file import read_envelope_filter
from model.failed_models import failed_models
from model.files import FileProblem, reason_of
from model.mat_cells import cell_rows
from model.matrix_versions import CONTROL_TUPLE, KIND_TUPLE
from model.numbers import number_text
from model.result_cases import (
    ResultCase, case_name, count_kpi_models, dict_of, find_kpi_files,
    find_missing_kpis, folder_prefixes, read_case, read_plot,
    read_png)
from model.result_files import MONTH_TUPLE, date_of
from model.session import (
    PDF_FORMAT_STR, WORD_FORMAT_STR, DocumentationChoice)
from model.siso_matrix import (
    CONFIGURATION_ROW_STR, FILE_ROW_TUPLE, MANAGER_ROW_STR,
    VERSION_PART_TUPLE, base_name, read_information)
from model.summary_table import MissingVariables, case_table, workbook_bytes
from model.table_definition import read_definition
from model.version import read_version
from model.working_copy import path_in_working_copy

DOCUMENT_PREFIX_STR = "Documentation_"
# LLFR-00509: the extension of each format.
DOCUMENT_TYPE_DICT = {PDF_FORMAT_STR: ".pdf", WORD_FORMAT_STR: ".docx"}
TABLE_PREFIX_STR = "SummaryTable_"
NOTHING_STR = "none"
NOT_VERSIONED_STR = "Not versioned"


@dataclasses.dataclass(frozen=True)
class DocumentationState:
    """What the user sees and can do in the generation (LLFR-00469).

    Inputs:
        can_start_b: False while something is missing (LLFR-00470).
        is_running_b: whether it runs.
        done_i, total_i: the cases already documented and all of them.
        case_str: the name of the running case, or "".
        created_tuple: the paths of the files of the last generation.
        done_model_i, total_model_i: the linear models of the cases of
            done_i and of total_i (LLFR-00711).
        is_part_b: True in a full run, which has a progress window of its
            own (LLFR-00710).
        is_asking_b: True while the user is warned about the criteria
            (LLFR-00880).
    """

    can_start_b: bool
    is_running_b: bool = False
    done_i: int = 0
    total_i: int = 0
    case_str: str = ""
    created_tuple: tuple = ()
    done_model_i: int = 0
    total_model_i: int = 0
    is_part_b: bool = False
    is_asking_b: bool = False


class DocumentationRun:
    """One generation of the documentation of a folder (HLFR-00145).

    Inputs:
        choice: the choices of the documentation panel.
        date_str: the date of the files, as date_text gave it.

    Attributes:
        name_list: the names of the cases, known after the first step.
        model_count_list: how many linear models each of them has, or 0
            when its file is damaged (LLFR-00711).
        done_i: how many of them are ready.
        file_dict: the content of each file to write, by its path. It is
            complete after the last step (LLFR-00474).
        left_out_list: tuples (case, reason) of those that can't be used
            (LLFR-00476).
        missing_list: tuples (case, variables) of those that lack a
            variable for the summary table (LLFR-00468).
        no_kpi_list: the names of the cases without a partial KPI matrix
            (LLFR-00690).
        no_plot_list: tuples (case, how many PNG files are missing, how
            many it needs) of those without all of them (HLFR-00217).
        changed_dict: the names of the analyses whose criteria changed
            after the execution, by the name of the case. It is known
            after the first step (HLFR-00267).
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
        self.model_count_list = []
        # What comes before the name of each case (LLFR-00517).
        self.prefix_dict = {}
        self.done_i = 0
        self.file_dict = {}
        self.left_out_list = []
        self.missing_list = []
        self.no_kpi_list = []
        self.no_plot_list = []
        self.changed_dict = {}
        self.manager_set = set()
        # By the path of each manager (LLFR-00452).
        self.case_dict = {}
        self.section_dict = {}
        self.table_dict = {}
        self.no_table_set = set()
        self.no_document_set = set()
        self.criterion_tuple = ()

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
        missing_dict = find_missing_kpis(folder_str, path_list)
        if not path_list and not missing_dict:
            # LLFR-00475: neither the folder nor its subfolders.
            raise FileProblem("The results folder has no partial KPI "
                              f"matrix:\n{folder_str}")
        # LLFR-00630: not those of the execution.
        self.criterion_tuple = read_criteria(choice.criteria_path_str)
        envelope_filter, variable_list = None, []
        if choice.creates_tables_b:
            if choice.sub_filter_path_str:
                envelope_filter = read_choice(
                    lambda path_str: read_envelope_filter(path_str)[0],
                    choice.sub_filter_path_str)
            if choice.definition_path_str:
                variable_list = read_choice(read_definition,
                                            choice.definition_path_str)
        self.prefix_dict = folder_prefixes(folder_str,
                                           [*path_list, *missing_dict])
        self.leave_out(missing_dict)
        self.name_list = [self.prefix_dict[path_str] + case_name(path_str)
                          for path_str in path_list]
        self.model_count_list = [count_kpi_models(path_str)
                                 for path_str in path_list]
        if choice.format_tuple:
            self.find_changes(path_list)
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
            if manager_str not in self.no_document_set:
                for format_str in choice.format_tuple:
                    self.add_document(manager_str, end_str, format_str)
                    yield True
        for manager_str, end_str in end_dict.items():
            # LLFR-00467: a table that lacks a variable isn't created.
            if choice.creates_tables_b and (
                    manager_str not in self.no_table_set):
                self.file_dict[os.path.join(
                    folder_str, f"{TABLE_PREFIX_STR}{end_str}.xlsx")] = (
                        workbook_bytes(self.table_dict[manager_str],
                                       self.content(manager_str)))
                yield True

    def find_changes(self, path_list: list) -> None:
        """Give up the documents with other criteria (LLFR-00876).

        Inputs:
            path_list: the paths of the partial KPI matrix files.
        Outputs: none. A case that can't be read is told later
            (LLFR-00476).
        """
        for path_str in path_list:
            try:
                case = read_case(path_str, self.prefix_dict[path_str])
                definition_list = sum(case.analysis_dict().values(), [])
            except (OSError, FileProblem, TypeError, ValueError,
                    LookupError, AttributeError):
                continue
            self.manager_set.add(case.manager_path_str)
            # LLFR-00879: older results don't say their criteria.
            name_list = case.tells_criteria_b and changed_analyses(
                case.criterion_tuple, self.criterion_tuple,
                definition_list)
            if name_list:
                add_changes(self.changed_dict, case.name_str, name_list)
                self.no_document_set.add(case.manager_path_str)

    def has_documents_left(self) -> bool:
        """Tell whether a manager still gets documents (LLFR-00876).

        Inputs: none.
        Outputs: False when all of them lack something.
        """
        return bool(self.manager_set - self.no_document_set)

    def has_files_left(self) -> bool:
        """Tell whether there is a file to create (LLFR-00877).

        Inputs: none.
        Outputs: False when neither a document nor a table is left.
        """
        return self.has_documents_left() or (
            self.choice.creates_tables_b
            and bool(self.manager_set - self.no_table_set))

    def leave_out(self, missing_dict: dict) -> None:
        """Give up the files of cases without KPIs (LLFR-00691).

        Inputs:
            missing_dict: what find_missing_kpis gave.
        Outputs: none. Only their managers lose their files (LLFR-00692).
        """
        for kpi_path_str, matrix_path_str in missing_dict.items():
            manager_str = str(dict_of(read_information(
                matrix_path_str)).get(MANAGER_ROW_STR, ""))
            name_str = (self.prefix_dict[kpi_path_str]
                        + case_name(kpi_path_str, manager_str))
            if not manager_str:
                # Nothing tells which files it belongs to.
                self.left_out_list.append((
                    name_str, "it has no partial KPI matrix, and its SISO "
                    "matrix file doesn't say its manager."))
                continue
            self.no_kpi_list.append(name_str)
            self.no_document_set.add(manager_str)
            self.no_table_set.add(manager_str)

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
        manager_str = case.manager_path_str
        if case.section_str in (
                other.section_str
                for other in self.case_dict.get(manager_str, [])):
            # LLFR-00751: the whole name tells them apart.
            case = dataclasses.replace(case, section_str=case.name_str)
        # LLFR-00817: only the documents need the PNG files of the plots.
        plot_tuple = case_plots(case) if self.choice.format_tuple else ()
        # HLFR-00265: the summary tables show the envelope images too.
        image_tuple = tuple(
            DocumentImage(read_png(case, [name_str]), text_str)
            for name_str, text_str in case.image_tuple)
        # LLFR-00844: the envelope images are needed too.
        picture_tuple = plot_tuple + image_tuple
        missing_i = sum(not picture.content_bytes
                        for picture in picture_tuple)
        section = DocumentSection(
            case.section_str, case_details(case), plot_tuple,
            # LLFR-00804: neither the folder nor the extension.
            tuple(base_name(str(row[0]))
                  for row in cell_rows(case.kpi_array)[1:]), image_tuple)
        if self.choice.creates_tables_b:
            try:
                self.table_dict.setdefault(manager_str, []).append(
                    case_table(case, envelope_filter, variable_list,
                               case_results(case, self.criterion_tuple)))
            except MissingVariables as missing:
                self.no_table_set.add(manager_str)
                self.missing_list.append((case.name_str, str(missing)))
        if missing_i:
            self.no_document_set.add(manager_str)
            self.no_plot_list.append((case.name_str, missing_i,
                                      len(picture_tuple)))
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
        name_list = [f"{DOCUMENT_PREFIX_STR}{end_str}"
                     f"{DOCUMENT_TYPE_DICT[format_str]}"
                     for format_str in self.choice.format_tuple]
        if self.choice.creates_tables_b:
            name_list.append(f"{TABLE_PREFIX_STR}{end_str}.xlsx")
        return any(os.path.lexists(os.path.join(
            self.choice.results_folder_path_str, name_str))
            for name_str in name_list)

    def add_document(self, manager_str: str, end_str: str,
                     format_str: str) -> None:
        """Prepare a document of a manager (LLFR-00453).

        Inputs:
            manager_str: the path of the manager.
            end_str: what file_ends gave for it.
            format_str: one of the formats that are ticked.
        Outputs: none.
        """
        # LLFR-00734: its libraries aren't needed to open the app.
        from model.document_files import pdf_bytes, word_bytes
        path_str = os.path.join(
            self.choice.results_folder_path_str, DOCUMENT_PREFIX_STR
            + end_str + DOCUMENT_TYPE_DICT[format_str])
        create = pdf_bytes if format_str == PDF_FORMAT_STR else word_bytes
        self.file_dict[path_str] = create(self.content(manager_str))

    def content(self, manager_str: str) -> DocumentContent:
        """Gather what the files of a manager show (LLFR-00460).

        Inputs:
            manager_str: the path of the manager.
        Outputs: the content of its document, whose introduction and
            envelope images are also in its summary table file
            (HLFR-00199, HLFR-00265).
        """
        detail_list = [
            ("Version of plat", read_version()),
            ("Date", date_words(self.date_str))]
        detail_list += manager_details(manager_str, [
            dict_of(case.manager_tuple)
            for case in self.case_dict[manager_str]])
        return DocumentContent(
            f"Linear analysis: {base_name(manager_str)}",
            tuple(detail_list), tuple(self.section_dict[manager_str]),
            self.criterion_tuple)


def manager_details(manager_str: str, information_list: list) -> list:
    """Write the information of a manager (LLFR-00783, LLFR-00784).

    Inputs:
        manager_str: the path of the manager.
        information_list: the information that each case has of it, as a
            dict.
    Outputs: tuples (name, text). The texts that differ between two cases,
        such as those of the revisions, are joined.
    """
    text_dict = {}
    for information_dict in information_list:
        value_dict = dict(information_dict)
        # The app always knows the path of the manager.
        value_dict[MANAGER_ROW_STR] = os.path.basename(manager_str)
        for kind_str in KIND_TUPLE:
            if kind_str not in value_dict:
                continue
            file_str = text_of(value_dict.pop(kind_str))
            version_str = pop_version(value_dict, kind_str)
            path_str = os.path.join(os.path.dirname(manager_str), file_str)
            if kind_str != MANAGER_ROW_STR and not os.path.isfile(path_str):
                # LLFR-00784: the results only have its name.
                path_str = file_str
            elif version_str != NOT_VERSIONED_STR:
                path_str = path_in_working_copy(path_str)
            text_dict.setdefault(kind_str, {})[path_str] = True
            if version_str:
                text_dict.setdefault(f"{kind_str} version",
                                     {})[version_str] = True
        for name_str, value in value_dict.items():
            text_dict.setdefault(name_str, {})[text_of(value)] = True
    return [(capitalized(name_str), "; ".join(value_text_dict))
            for name_str, value_text_dict in text_dict.items()]


def pop_version(value_dict: dict, name_str: str) -> str:
    """Take the version of a file out of an information (LLFR-00788).

    Inputs:
        value_dict: the values of the information, by their names.
        name_str: the name of the file in it.
    Outputs: what version_text writes. The rows leave the dict.
    """
    return version_text(*(value_dict.pop(f"{name_str} {part_str}", None)
                          for part_str in VERSION_PART_TUPLE))


def version_text(control_str, link_str, revision) -> str:
    """Write the version of a file in one line (LLFR-00788, LLFR-00789).

    Inputs:
        control_str: its version control, "Git", "SVN" or another text.
        link_str: the link of its repository.
        revision: the revision, as a text or a number. Each of the three is
            None when the manager doesn't give it.
    Outputs: the link and the revision, NOT_VERSIONED_STR, or "" when the
        manager gives nothing about the version.
    """
    if (control_str is not None
            and str(control_str).lower() not in CONTROL_TUPLE):
        return NOT_VERSIONED_STR
    return " - ".join(text_of(value) for value in (link_str, revision)
                      if value not in (None, ""))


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
    """Take the plots of a case from its PNG files (HLFR-00217, LLFR-00458).

    Inputs:
        case: the results.
    Outputs: a DocumentPlot for each analysis, without content when its
        PNG file is missing. Raises OSError and FileProblem when the SISO
        matrix can't be used.
    """
    # LLFR-00805: the criteria of the curves, not those of the tables.
    result_dict = case_results(case, case.criterion_tuple)
    plot_list = []
    for siso_str, definition_list in case.analysis_dict().items():
        for definition in definition_list:
            title_str = column_title(siso_str, definition.name_str)
            plot_list.append(DocumentPlot(
                f"{siso_str}, {definition.name_str}",
                read_plot(case, title_str),
                failed_models(case, definition, title_str, result_dict)))
    return tuple(plot_list)


def case_results(case: ResultCase, criterion_tuple: tuple) -> dict:
    """Classify the KPIs that a case saved (LLFR-00630, LLFR-00631).

    No analysis runs again: only the stability of the closed loops comes
    from the SISO matrix (HLFR-00201).

    Inputs:
        case: the results.
        criterion_tuple: the criteria of the summary tables.
    Outputs: the results of the KPIs, as AnalysisManager.result_dict.
        Raises OSError and FileProblem when the matrix can't be used.
    """
    if not criterion_tuple:
        return {}
    analysis_dict = case.analysis_dict()
    manager = AnalysisManager(
        # A reused matrix may have other linear models too.
        read_siso_matrix(case.matrix_path_str).with_models(
            [row[0] for row in cell_rows(case.kpi_array)[1:]]),
        analysis_dict, criterion_tuple)
    for column_i, title in enumerate(cell_rows(case.kpi_array)[0][1:], 1):
        siso_str, definition = case.split_title(title)
        title_str = column_title(siso_str, definition.name_str)
        manager.classify(
            title_str, definition, manager.systems(siso_str),
            # LLFR-00748: a diamond without criteria has no result.
            {title_str: [[
                row for row in cell_rows(cell)
                if row[0] != DIAMOND_KPI_STR or title in case.diamond_tuple]
                for cell in case.kpi_array[1:, column_i]]})
    return manager.result_dict


def case_details(case: ResultCase) -> tuple:
    """Say where the results of a case come from (LLFR-00461).

    Inputs:
        case: the results.
    Outputs: tuples (name, text), with the path and the version of each
        file (LLFR-00792, LLFR-00793).
    """
    information_dict = dict_of(case.information_tuple)
    detail_list = []
    for name_str in FILE_ROW_TUPLE:
        path_str = text_of(information_dict.get(name_str))
        version_str = pop_version(information_dict, name_str)
        if version_str not in ("", NOT_VERSIONED_STR):
            path_str = path_in_working_copy(path_str)
        detail_list.append((capitalized(name_str), path_str))
        if version_str:
            detail_list.append((f"{capitalized(name_str)} version",
                                version_str))
    return (
        *detail_list,
        ("Configuration", text_of(information_dict.get(
            CONFIGURATION_ROW_STR))),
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
