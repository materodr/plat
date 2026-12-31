"""Tests of the documents and the summary tables (HLFR-00145 to 00164)."""

import io
import math
import os
import re
import tempfile
import unittest
import zipfile
from unittest import mock

import docx
import numpy as np
import openpyxl
import scipy.io

from tests.mat_samples import write_cells, write_sample_filter
from tests.result_samples import DATE_STR, write_results
from tests.support import covers

from model.documentation import (
    DocumentationRun, case_plots, date_words, manager_details)
from model.files import FileProblem
from model.mat_cells import cell_rows, read_mat_file
from model.result_cases import (
    case_name, find_kpi_files, read_case, split_title)
from model.session import (
    FORMAT_TUPLE, WORD_FORMAT_STR, DocumentationChoice)
from model.summary_table import excel_value, number_format, tab_names
from model.table_definition import read_definition, write_definition
from model.version import read_version

NEW_DATE_STR = "_Jan-02-2027_08h00"


def write_definition_of(folder_str: str, variable_list: list) -> str:
    """Write a summary table definition.

    Inputs:
        folder_str: its folder.
        variable_list: its variables.
    Outputs: its path.
    """
    path_str = os.path.join(folder_str, "SummaryTableDefinition_a.mat")
    write_definition(path_str, variable_list)
    return path_str


def written_outline(content_bytes: bytes) -> list:
    """Read the outline that reportlab wrote in a PDF file.

    It needs no PDF reader, so the test runs on every computer.

    Inputs:
        content_bytes: the content of the file.
    Outputs: tuples (level, title, number of the page that it opens).
    """
    object_dict = {
        int(number_bytes): text_bytes.decode("latin-1")
        for number_bytes, text_bytes in re.findall(
            rb"(\d+) 0 obj\s(.*?)endobj", content_bytes, re.DOTALL)}

    def linked(text_str: str, key_str: str) -> int:
        """Return the object that a key of another one names.

        Inputs:
            text_str: the text of that other object.
            key_str: the key.
        Outputs: the number of the object, or 0 without the key.
        """
        match = re.search(rf"/{key_str} \[? ?(\d+) 0 R", text_str)
        return int(match[1]) if match else 0

    catalog_str, = [text_str for text_str in object_dict.values()
                    if "/Type /Catalog" in text_str]
    kids_str = re.search(r"/Kids \[(.*?)\]", object_dict[
        linked(catalog_str, "Pages")], re.DOTALL)[1]
    page_list = [int(number_str) for number_str
                 in re.findall(r"(\d+) 0 R", kids_str)]
    result_list = []

    def add_titles(number_i: int, level_i: int) -> None:
        """Add a title, those below it and those after it.

        Inputs:
            number_i: the object of the title, or 0 for none.
            level_i: its level.
        Outputs: none.
        """
        while number_i:
            text_str = object_dict[number_i]
            result_list.append((
                level_i, re.search(r"/Title \((.*)\)", text_str)[1],
                page_list.index(linked(text_str, "Dest")) + 1))
            add_titles(linked(text_str, "First"), level_i + 1)
            number_i = linked(text_str, "Next")

    add_titles(linked(object_dict[linked(catalog_str, "Outlines")],
                      "First"), 0)
    return result_list


def pdf_outline(content_bytes: bytes) -> list:
    """Read what the navigation panel of a PDF lists.

    Inputs:
        content_bytes: the content of the file.
    Outputs: tuples (level, title), or None when Qt can't read PDF files
        here.
    """
    try:
        from PyQt6.QtCore import QBuffer, QByteArray, QModelIndex
        from PyQt6.QtPdf import QPdfBookmarkModel, QPdfDocument
    except ImportError:
        return None
    from tests.support import get_qt_application
    get_qt_application()
    buffer = QBuffer()
    buffer.setData(QByteArray(content_bytes))
    buffer.open(QBuffer.OpenModeFlag.ReadOnly)
    document = QPdfDocument(None)
    document.load(buffer)
    model = QPdfBookmarkModel(None)
    model.setDocument(document)
    result_list = []

    def add_rows(parent: QModelIndex, level_i: int) -> None:
        """Add the titles below another one.

        Inputs:
            parent: that title.
            level_i: their level.
        Outputs: none.
        """
        for row_i in range(model.rowCount(parent)):
            index = model.index(row_i, 0, parent)
            result_list.append((level_i, model.data(
                index, QPdfBookmarkModel.Role.Title.value)))
            add_rows(index, level_i + 1)

    add_rows(QModelIndex(), 0)
    result_list.append(document.pageCount())
    return result_list


class DocumentationTest(unittest.TestCase):
    """Generate the documentation of small results."""

    def setUp(self) -> None:
        """Make a folder for the results.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = folder.name

    def generate(self, **field_dict) -> DocumentationRun:
        """Generate the documentation of the folder.

        Inputs:
            field_dict: fields of DocumentationChoice; the summary tables
                are unticked by default.
        Outputs: the run, which wrote no file.
        """
        run = DocumentationRun(DocumentationChoice(
            self.root_str, **{"creates_tables_b": False, **field_dict}),
            NEW_DATE_STR)
        for _ in run.steps():
            pass
        return run

    def names(self, run: DocumentationRun) -> list:
        """List the files of a run.

        Inputs:
            run: the DocumentationRun.
        Outputs: their names, sorted; all of them in the results folder.
        """
        for path_str in run.file_dict:
            self.assertEqual(os.path.dirname(path_str), self.root_str)
        return sorted(map(os.path.basename, run.file_dict))

    def table(self, run: DocumentationRun, manager_str: str = "a"):
        """Open a summary table of a run.

        Inputs:
            run: the DocumentationRun.
            manager_str: the name of the manager.
        Outputs: the workbook of openpyxl.
        """
        return openpyxl.load_workbook(io.BytesIO(run.file_dict[os.path.join(
            self.root_str, f"SummaryTable_{manager_str}{NEW_DATE_STR}"
            ".xlsx")]))

    @covers("LLFR-00452", "LLFR-00453", "LLFR-00454", "LLFR-00455",
            "LLFR-00456", "LLFR-00509")
    def test_the_files_of_each_manager(self) -> None:
        """One document and one table each, with a number for equal names.

        Inputs: none.
        Outputs: none.
        """
        for manager_str, index_str in (
                ("/x/a.m", "Index_1.mat"), ("/x/a.m", "Index_2.mat"),
                ("/x/b.m", "Index_3.mat"), ("/y/a.m", "Index_4.mat")):
            write_results(self.root_str, manager_str, index_str,
                          [("BL", "Bode")])
        run = self.generate(creates_tables_b=True)
        end_list = [f"a_2{NEW_DATE_STR}", f"a{NEW_DATE_STR}",
                    f"b{NEW_DATE_STR}"]
        self.assertEqual(self.names(run), sorted(
            [f"Documentation_{end_str}.pdf" for end_str in end_list]
            + [f"SummaryTable_{end_str}.xlsx" for end_str in end_list]))
        self.assertEqual(self.table(run).sheetnames, [
            "Introduction", "envelope_images", "Index_1", "Index_2"])
        self.assertEqual(self.names(self.generate(
            format_tuple=(WORD_FORMAT_STR,))), sorted(
                f"Documentation_{end_str}.docx" for end_str in end_list))

    @covers("HLFR-00141", "HLFR-00148", "LLFR-00509", "LLFR-00533",
            "LLFR-00817")
    def test_the_formats(self) -> None:
        """Both have the same name, and without any there is no document.

        Inputs: none.
        Outputs: none.
        """
        kpi_str = write_results(self.root_str, "/x/a.m")
        table_str = f"SummaryTable_a{NEW_DATE_STR}.xlsx"
        self.assertEqual(self.names(self.generate(
            format_tuple=FORMAT_TUPLE, creates_tables_b=True)), [
                f"Documentation_a{NEW_DATE_STR}.docx",
                f"Documentation_a{NEW_DATE_STR}.pdf", table_str])
        # The tables don't need the PNG files.
        for folder_str, _, name_list in os.walk(self.root_str):
            for name_str in name_list:
                if name_str.endswith(".png"):
                    os.remove(os.path.join(folder_str, name_str))
        run = self.generate(format_tuple=(), creates_tables_b=True)
        self.assertEqual(self.names(run), [table_str])
        self.assertEqual(run.no_plot_list, [])
        run = self.generate(format_tuple=FORMAT_TUPLE)
        self.assertEqual(self.names(run), [])
        self.assertEqual(len(run.no_plot_list), 1)
        # A number for both, when only one of them exists.
        run = self.generate(format_tuple=(), creates_tables_b=True)
        with open(os.path.join(self.root_str, table_str), "wb"):
            pass
        run = self.generate(format_tuple=(), creates_tables_b=True)
        self.assertEqual(self.names(run),
                         [f"SummaryTable_a_2{NEW_DATE_STR}.xlsx"])
        self.assertIsNotNone(kpi_str)

    @covers("LLFR-00457", "LLFR-00458", "LLFR-00459")
    def test_the_pdf_document(self) -> None:
        """A page for each plot, which the navigation panel lists.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)
        content_bytes, = self.generate().file_dict.values()
        self.assertTrue(content_bytes.startswith(b"%PDF"))
        # Each plot has its own page, and the first one opens its case.
        outline_list = written_outline(content_bytes)
        self.assertEqual(outline_list, [
            (0, "Introduction", 1), (0, "Index_i", 2), (1, "BL, Bode", 2),
            (1, "BL, Nichols", 3), (1, "cmd, Step input", 4),
            (0, "Index_i, linear models", 5)])
        # The reader shows the navigation panel when it opens the file.
        self.assertIn(b"/PageMode /UseOutlines", content_bytes)
        qt_list = pdf_outline(content_bytes)
        if qt_list is not None:
            # A real PDF reader sees the same, where Qt has one.
            self.assertEqual(qt_list, [
                *(title_tuple[:2] for title_tuple in outline_list), 5])

    @covers("LLFR-00458", "LLFR-00459", "LLFR-00460", "LLFR-00461")
    def test_the_word_document(self) -> None:
        """Its headings, its plots and its introduction.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)
        content_bytes, = self.generate(
            format_tuple=(WORD_FORMAT_STR,)).file_dict.values()
        document = docx.Document(io.BytesIO(content_bytes))
        self.assertEqual(
            [(paragraph.style.name, paragraph.text)
             for paragraph in document.paragraphs
             if paragraph.style.name.startswith("Heading")], [
                ("Heading 1", "Introduction"), ("Heading 1", "Index_i"),
                ("Heading 2", "BL, Bode"), ("Heading 2", "BL, Nichols"),
                ("Heading 2", "cmd, Step input"),
                ("Heading 1", "Index_i, linear models")])
        self.assertEqual(len(document.inline_shapes), 3)
        with zipfile.ZipFile(io.BytesIO(content_bytes)) as archive:
            self.assertEqual(len([
                name_str for name_str in archive.namelist()
                if name_str.endswith(".png")]), 3)
        origin_dict, case_dict = [
            {row.cells[0].text: row.cells[1].text for row in table.rows[1:]}
            for table in document.tables]
        self.assertEqual(origin_dict, {
            "Version of plat": read_version(),
            "Date": "Jan-02-2027 08:00",
            "Analysis model manager": "/x/a.m", "Analysis model": "sample.slx",
            "Analysis model version": "12"})
        self.assertEqual(case_dict, {
            "Model folder": "/models",
            "Index": os.path.join(self.root_str, "Index_i.mat"),
            "Index version": "Not versioned", "Envelope filter": "none",
            "Configuration": "none",
            "Linear models": "2", "Date": "Dec-27-2026 13:05"})

    @covers("LLFR-00783", "LLFR-00784", "LLFR-00785", "LLFR-00788",
            "LLFR-00789")
    def test_the_files_of_the_manager_and_of_its_model(self) -> None:
        """Each file has its path in one line and its version in another.

        Inputs: none.
        Outputs: none.
        """
        folder_str = os.path.join(self.root_str, "nasa", "models")
        os.makedirs(folder_str)
        manager_str = os.path.join(folder_str, "a.m")
        model_str = os.path.join(folder_str, "b.slx")

        def information(control_str: str, link_str: str, revision) -> dict:
            """Write the information of two files of the same version.

            Inputs:
                control_str, link_str, revision: the version.
            Outputs: the information, as the managers give it.
            """
            return {name_str: value for kind_str, file_str in (
                        ("analysis model manager", "a.m"),
                        ("analysis model", "b.slx"))
                    for name_str, value in (
                        (kind_str, file_str),
                        (f"{kind_str} version control", control_str),
                        (f"{kind_str} link", link_str),
                        (f"{kind_str} revision", revision))}

        def check(information_list: list, *text_tuple) -> None:
            """Compare the four lines.

            Inputs:
                information_list: the information of each case.
                text_tuple: the text of each line.
            Outputs: none.
            """
            self.assertEqual(
                manager_details(manager_str, information_list),
                list(zip(("Analysis model manager",
                          "Analysis model manager version",
                          "Analysis model", "Analysis model version"),
                         text_tuple)))

        git_dict = information("Git", "https://x/nasa.git", "12ab (modified)")
        git_str = "https://x/nasa.git - 12ab (modified)"
        # Neither the working copy nor the model is on this computer.
        check([git_dict], manager_str, git_str, "b.slx", git_str)
        with open(model_str, "w", encoding="utf-8"):
            pass
        end_list = [os.path.join("nasa", "models", name_str)
                    for name_str in ("a.m", "b.slx")]
        # An old SVN has its folder at each level.
        for parent_str in (folder_str, os.path.dirname(folder_str)):
            os.mkdir(os.path.join(parent_str, ".svn"))
        check([information("SVN", "svn://x", 7.0)],
              end_list[0], "svn://x - 7", end_list[1], "svn://x - 7")
        for parent_str in (folder_str, os.path.dirname(folder_str)):
            os.rmdir(os.path.join(parent_str, ".svn"))
        # In a worktree of Git, it is a file.
        with open(os.path.join(self.root_str, "nasa", ".git"), "w",
                  encoding="utf-8"):
            pass
        check([git_dict, git_dict], end_list[0], git_str, end_list[1],
              git_str)
        check([information("Git", "", "12ab")],
              end_list[0], "12ab", end_list[1], "12ab")
        # A file that Git doesn't have, also inside a working copy.
        check([information("none", "", "")], manager_str, "Not versioned",
              model_str, "Not versioned")
        # The revision changed between two cases.
        check([git_dict, information("Git", "https://x/nasa.git", "34cd")],
              end_list[0], git_str + "; https://x/nasa.git - 34cd",
              end_list[1], git_str + "; https://x/nasa.git - 34cd")
        # A manager without information, and one with more of it.
        self.assertEqual(manager_details(manager_str, [{}]),
                         [("Analysis model manager", end_list[0])])
        self.assertEqual(
            manager_details(manager_str, [{"author": ""}])[1:],
            [("Author", "none")])
        for value, text_str in (("", "none"), (3.0, "3")):
            self.assertEqual(
                manager_details(manager_str, [{"analysis model": value}])[1:],
                [("Analysis model", text_str)])

    @covers("LLFR-00777", "LLFR-00778", "LLFR-00779")
    def test_the_look_of_the_tables_in_word(self) -> None:
        """The tables of the introduction look like a blue one of Excel.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)
        run = self.generate(format_tuple=(WORD_FORMAT_STR,))
        content_bytes, = [
            content_bytes for file_str, content_bytes
            in run.file_dict.items() if file_str.endswith(".docx")]
        table_list = docx.Document(io.BytesIO(content_bytes)).tables
        self.assertEqual(
            [tuple(cell.text for cell in table.rows[0].cells)
             for table in table_list],
            [("Information", "Value")] * 2)
        for table in table_list:
            color_list = [
                [cell._tc.xpath("./w:tcPr/w:shd/@w:fill")
                 for cell in row.cells] for row in table.rows]
            self.assertEqual(color_list, [
                [["5B9BD5" if row_i == 0
                  else "DDEBF7" if row_i % 2 else "FFFFFF"]] * 2
                for row_i in range(len(table.rows))])
            for cell in table.rows[0].cells:
                font = cell.paragraphs[0].runs[0].font
                self.assertTrue(font.bold)
                self.assertEqual(str(font.color.rgb), "FFFFFF")
            self.assertFalse(table.rows[1].cells[0].paragraphs[0]
                             .runs[0].font.bold)
            self.assertEqual(
                [line.tag.split("}")[1] for line in table._tbl.xpath(
                    "./w:tblPr/w:tblBorders/*[@w:color='9BC2E6']")],
                ["top", "left", "bottom", "right", "insideH", "insideV"])
            # Only the first row is repeated on the next pages.
            self.assertEqual(
                [len(row._tr.xpath("./w:trPr/w:tblHeader"))
                 for row in table.rows],
                [1] + [0] * (len(table.rows) - 1))

    @covers("LLFR-00463", "LLFR-00464", "LLFR-00465", "LLFR-00466")
    def test_the_columns_of_a_table(self) -> None:
        """The name, the variables of the definition and each KPI once.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str, analysis_list=[
            ("BL", "Bode"), ("BL", "Nichols"), ("BL", "Poles map"),
            ("BL", "Pole-zero map"), ("cmd", "Step input")])
        definition_str = os.path.join(self.root_str, "definition.mat")
        write_definition(definition_str, ["Alt", "flap"])
        run = self.generate(creates_tables_b=True,
                            definition_path_str=definition_str)
        title_tuple, *row_list = self.table(run)["Index_i"].values
        self.assertEqual(title_tuple[:5], (
            "linear model", "Alt", "flap", "BL, gain margin (dB)",
            "BL, gain margin frequency (rad/s)"))
        self.assertEqual(len(title_tuple), 3 + 5 + 3 + 4)
        self.assertEqual(len(set(title_tuple)), len(title_tuple))
        self.assertTrue(title_tuple[-1].startswith("cmd, "))
        self.assertEqual([row_tuple[:5] for row_tuple in row_list], [
            ("plm_a", 100, 0, "Inf", "NaN"),
            ("plm_b", 200, 10, "Inf", "NaN")])
        self.assertEqual([excel_value(value) for value in (
            -math.inf, None, 2.5, "=a")], ["-Inf", "NaN", 2.5, "=a"])

    @covers("LLFR-00863", "LLFR-00864")
    def test_the_lines_of_the_tabs(self) -> None:
        """No tab has grid lines, and the cells of a case have borders.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str)
        workbook = self.table(self.generate(creates_tables_b=True))
        self.assertEqual(len(workbook.sheetnames), 3)
        for sheet in workbook:
            self.assertFalse(sheet.sheet_view.showGridLines)
        for row in workbook["Index_i"].rows:
            for cell in row:
                self.assertIsNotNone(cell.value)
                for side_str in ("left", "right", "top", "bottom"):
                    side = getattr(cell.border, side_str)
                    self.assertEqual((side.style, side.color.rgb[2:]),
                                     ("thin", "000000"))

    @covers("LLFR-00440", "LLFR-00467", "LLFR-00468")
    def test_the_sub_filter_and_the_missing_variables(self) -> None:
        """It leaves models out; without a variable there is no table.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str, analysis_list=[("BL", "Bode")])
        filter_str = os.path.join(self.root_str, "EnvFilter_s.mat")
        write_sample_filter(filter_str, [0.0, 10.0], (150.0, 1000.0))
        run = self.generate(creates_tables_b=True,
                            sub_filter_path_str=filter_str)
        self.assertEqual([row_tuple[0] for row_tuple in
                          self.table(run)["Index_i"].values],
                         ["linear model", "plm_b"])
        self.assertEqual(run.missing_list, [])
        definition_str = os.path.join(self.root_str, "definition.mat")
        write_definition(definition_str, ["Alt", "mach", "eas"])
        run = self.generate(creates_tables_b=True,
                            definition_path_str=definition_str)
        self.assertEqual(run.missing_list, [("a_Index_i", "mach, eas")])
        self.assertEqual(self.names(run),
                         [f"Documentation_a{NEW_DATE_STR}.pdf"])

    @covers("LLFR-00448", "LLFR-00449", "LLFR-00475")
    def test_the_results_of_a_folder(self) -> None:
        """The folder and its subfolders, with the newest of each case.

        Inputs: none.
        Outputs: none.
        """
        with self.assertRaises(FileProblem):
            self.generate()
        for date_str in (NEW_DATE_STR, DATE_STR):
            matrix_str = write_results(self.root_str, date_str=date_str)
        folder_str = os.path.dirname(matrix_str)
        path_list = find_kpi_files(self.root_str)
        self.assertEqual(path_list, [os.path.join(
            folder_str, f"PartialKPIMatrix_a_Index_i{NEW_DATE_STR}.mat")])
        # The subfolder of a case can be chosen too.
        self.assertEqual(find_kpi_files(folder_str), path_list)
        self.assertEqual(self.generate().name_list, ["a_Index_i"])

    @covers("LLFR-00448", "LLFR-00517")
    def test_the_results_of_deep_subfolders(self) -> None:
        """Cases of the same name keep the path of their subfolder.

        Inputs: none.
        Outputs: none.
        """
        for part_tuple in ((), ("run_1",), ("run_2", "again")):
            folder_str = os.path.join(self.root_str, *part_tuple)
            os.makedirs(folder_str, exist_ok=True)
            write_results(folder_str)
        write_results(os.path.join(self.root_str, "run_2", "again"),
                      index_name_str="Index_other.mat")
        name_list = ["a_Index_i", "run_1/a_Index_i", "run_2/again/a_Index_i",
                     "a_Index_other"]
        run = self.generate()
        self.assertEqual(run.name_list, name_list)
        section_list, = run.section_dict.values()
        # HLFR-00241: only the messages have the manager.
        self.assertEqual([section.title_str for section in section_list],
                         [name_str.replace("a_Index", "Index")
                          for name_str in name_list])
        self.assertEqual(run.left_out_list, [])

    @covers("LLFR-00451")
    def test_results_that_do_not_name_their_matrix(self) -> None:
        """The newest matrix that isn't newer than the KPIs is used.

        Inputs: none.
        Outputs: none.
        """
        for date_str in ("_Dec-20-2026_10h00", DATE_STR, NEW_DATE_STR):
            matrix_str = write_results(self.root_str, date_str=date_str,
                                       manager_row_list=[])
        folder_str = os.path.dirname(matrix_str)
        kpi_str = os.path.join(folder_str,
                               f"PartialKPIMatrix_a_Index_i{DATE_STR}.mat")
        content_dict = read_mat_file(kpi_str, ["partial_kpi_matrix",
                                               "subindex"])
        write_cells(kpi_str, {
            "partial_kpi_matrix": [["model", "BL_Bode"],
                                   ["plm_a.mat", "no KPIs"]],
            "subindex": cell_rows(content_dict["subindex"])[:2]})
        case = read_case(kpi_str)
        self.assertEqual(case.matrix_path_str, os.path.join(
            folder_str, f"Siso_Matrix_a_Index_i{DATE_STR}.mat"))
        self.assertEqual(case.manager_path_str, "/x/a.m")
        self.assertEqual(case.manager_tuple,
                         (("analysis model manager", "a.m"),))
        for name_str in os.listdir(folder_str):
            if name_str.startswith("Siso") and NEW_DATE_STR not in name_str:
                os.unlink(os.path.join(folder_str, name_str))
        with self.assertRaises(FileProblem):
            read_case(kpi_str)

    @covers("LLFR-00476")
    def test_a_case_that_cannot_be_used(self) -> None:
        """The others go on, and it is named with its reason.

        Inputs: none.
        Outputs: none.
        """
        for index_str in ("Index_1.mat", "Index_2.mat"):
            matrix_str = write_results(self.root_str,
                                       index_name_str=index_str,
                                       analysis_list=[("BL", "Bode")])
        os.unlink(matrix_str)
        folder_str = os.path.join(self.root_str, "bad")
        os.makedirs(folder_str)
        with open(os.path.join(folder_str, "PartialKPIMatrix_bad.mat"),
                  "w", encoding="utf-8") as bad_file:
            bad_file.write("text")
        run = self.generate(creates_tables_b=True)
        self.assertEqual([name_str for name_str, _ in run.left_out_list],
                         ["a_Index_2", "bad"])
        self.assertIn("wasn't found", run.left_out_list[0][1])
        self.assertEqual(self.table(run).sheetnames, [
            "Introduction", "envelope_images", "Index_1"])

    @covers("LLFR-00476", "LLFR-00477")
    def test_a_case_with_damaged_contents(self) -> None:
        """A cell that plat never writes leaves out only its case.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str, index_name_str="Index_1.mat",
                      analysis_list=[("BL", "Bode")])
        matrix_str = write_results(self.root_str,
                                   index_name_str="Index_2.mat",
                                   analysis_list=[("BL", "Bode")])
        kpi_str = matrix_str.replace("Siso_Matrix_", "PartialKPIMatrix_")
        for damaged_str, matrix_name_str, row_i, column_i, bad_value in (
                (kpi_str, "information", -1, 1, 3.0),
                (kpi_str, "manager_information", 0, 0, 3.0),
                (kpi_str, "subindex", 1, 1, "text"),
                (kpi_str, "partial_kpi_matrix", 0, 1, 3.0)):
            with self.subTest(matrix_name_str):
                with open(damaged_str, "rb") as good_file:
                    good_bytes = good_file.read()
                name_list = [name_str for name_str, _, _
                             in scipy.io.whosmat(damaged_str)]
                content_dict = {
                    name_str: [["" if value is None else value
                                for value in row]
                               for row in cell_rows(cell_array)]
                    for name_str, cell_array
                    in read_mat_file(damaged_str, name_list).items()}
                content_dict[matrix_name_str][row_i][column_i] = bad_value
                write_cells(damaged_str, content_dict)
                run = self.generate(
                    creates_tables_b=True, definition_path_str=(
                        write_definition_of(self.root_str, ["flap"])),
                    sub_filter_path_str=write_sample_filter(
                        os.path.join(self.root_str, "EnvFilter_s.mat"),
                        [0.0, 10.0]))
                self.assertEqual(
                    [name_str for name_str, _ in run.left_out_list],
                    ["a_Index_2"])
                self.assertEqual(self.table(run).sheetnames,
                                 ["Introduction", "envelope_images",
                                  "Index_1"])
                with open(damaged_str, "wb") as damaged_file:
                    damaged_file.write(good_bytes)

    def write_three(self) -> str:
        """Write two cases of one manager and one of another.

        Inputs: none.
        Outputs: the path of the SISO matrix of the first case.
        """
        first_str = write_results(self.root_str, index_name_str="Index_1.mat")
        write_results(self.root_str, index_name_str="Index_2.mat")
        write_results(self.root_str, "/x/b.m")
        return first_str

    @covers("LLFR-00458", "LLFR-00686", "LLFR-00689")
    def test_the_plots_are_the_png_files(self) -> None:
        """Nothing is drawn or analysed, and no other file changes.

        Inputs: none.
        Outputs: none.
        """
        folder_str = os.path.dirname(write_results(self.root_str))
        plot_str = os.path.join(folder_str, f"BL_Bode{DATE_STR}.png")
        with open(plot_str, "rb") as plot_file:
            content_bytes = plot_file.read()

        def files() -> dict:
            """Tell which files there are, and when they were written.

            Inputs: none.
            Outputs: the time of each file, by its path.
            """
            return {path_str: os.stat(path_str).st_mtime_ns
                    for path_str in (
                        os.path.join(place_str, name_str)
                        for place_str, _, name_list
                        in os.walk(self.root_str) for name_str in name_list)}

        old_dict = files()
        with mock.patch("model.analysis_manager.plot_bytes") as plot_mock, (
                mock.patch("model.analysis_manager.create_analysis")
                ) as analysis_mock:
            run = self.generate(creates_tables_b=True)
            plot_mock.assert_not_called()
            analysis_mock.assert_not_called()
        self.assertEqual(files(), old_dict)
        self.assertEqual(len(run.file_dict), 2)
        section, = run.section_dict["/x/a.m"]
        self.assertEqual([plot.title_str for plot in section.plot_tuple],
                         ["BL, Bode", "BL, Nichols", "cmd, Step input"])
        self.assertEqual(section.plot_tuple[0].content_bytes, content_bytes)

    @covers("LLFR-00687", "LLFR-00688", "LLFR-00692")
    def test_missing_png_files(self) -> None:
        """They stop the document of their manager, and not its table.

        Inputs: none.
        Outputs: none.
        """
        folder_str = os.path.dirname(self.write_three())
        name_list = [name_str + NEW_DATE_STR for name_str in (
            "Documentation_b", "SummaryTable_a", "SummaryTable_b")]
        plot_str = os.path.join(folder_str, f"BL_Bode{DATE_STR}.png")
        with open(plot_str, "rb") as plot_file:
            content_bytes = plot_file.read()
        for change, missing_i in (
                (lambda: open(plot_str, "wb").close(), 1),
                (lambda: os.truncate(plot_str, len(content_bytes) // 2), 1),
                (lambda: os.unlink(plot_str), 1),
                # A newer execution without the PNG files.
                (lambda: write_results(
                    self.root_str, index_name_str="Index_1.mat",
                    date_str=NEW_DATE_STR, saves_plots_b=False), 3)):
            with open(plot_str, "wb") as plot_file:
                plot_file.write(content_bytes)
            change()
            run = self.generate(creates_tables_b=True)
            self.assertEqual([os.path.splitext(name_str)[0]
                              for name_str in self.names(run)], name_list)
            self.assertEqual(run.no_plot_list, [("a_Index_1", missing_i, 3)])
            self.assertEqual(run.no_kpi_list, [])

    @covers("LLFR-00690", "LLFR-00691", "LLFR-00692")
    def test_missing_partial_kpi_matrices(self) -> None:
        """They stop both files of their manager.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = self.write_three()
        os.unlink(matrix_str.replace("Siso_Matrix_", "PartialKPIMatrix_"))
        run = self.generate(creates_tables_b=True)
        self.assertEqual(self.names(run), [
            f"Documentation_b{NEW_DATE_STR}.pdf",
            f"SummaryTable_b{NEW_DATE_STR}.xlsx"])
        self.assertEqual(run.no_kpi_list, ["a_Index_1"])
        # Without any, it still says which ones.
        for place_str, _, name_list in os.walk(self.root_str):
            for name_str in name_list:
                if name_str.startswith("PartialKPIMatrix_"):
                    os.unlink(os.path.join(place_str, name_str))
        run = self.generate()
        self.assertEqual(run.file_dict, {})
        self.assertEqual(run.no_kpi_list,
                         ["a_Index_1", "a_Index_2", "b_Index_i"])

    @covers("LLFR-00690")
    def test_a_newer_matrix_without_its_kpis(self) -> None:
        """Older results don't stand for a cancelled execution.

        Inputs: none.
        Outputs: none.
        """
        self.write_three()
        write_results(self.root_str, index_name_str="Index_1.mat",
                      date_str=NEW_DATE_STR)
        folder_str = os.path.join(self.root_str, "a_Index_1")
        # An older matrix without KPIs says nothing.
        os.unlink(os.path.join(
            folder_str, f"PartialKPIMatrix_a_Index_1{DATE_STR}.mat"))
        self.assertEqual(self.generate().no_kpi_list, [])
        os.rename(
            os.path.join(folder_str,
                         f"PartialKPIMatrix_a_Index_1{NEW_DATE_STR}.mat"),
            os.path.join(folder_str,
                         f"PartialKPIMatrix_a_Index_1{DATE_STR}.mat"))
        run = self.generate()
        self.assertEqual(run.no_kpi_list, ["a_Index_1"])
        self.assertEqual(self.names(run),
                         [f"Documentation_b{NEW_DATE_STR}.pdf"])

    @covers("LLFR-00477", "LLFR-00692")
    def test_a_damaged_matrix_without_its_kpis(self) -> None:
        """Without its manager, only the case is left out.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = self.write_three()
        os.unlink(matrix_str.replace("Siso_Matrix_", "PartialKPIMatrix_"))
        os.truncate(matrix_str, 300)
        run = self.generate()
        self.assertEqual(run.no_kpi_list, [])
        self.assertEqual([name_str for name_str, _ in run.left_out_list],
                         ["a_Index_1"])
        self.assertEqual(len(run.file_dict), 2)

    @covers("LLFR-00686")
    def test_the_png_files_of_an_earlier_version(self) -> None:
        """Without their list, the names and the date find them.

        Inputs: none.
        Outputs: none.
        """
        matrix_str = write_results(self.root_str)
        kpi_str = matrix_str.replace("Siso_Matrix_", "PartialKPIMatrix_")
        name_list = [name_str for name_str, _, _
                     in scipy.io.whosmat(kpi_str) if name_str != "png_files"]
        write_cells(kpi_str, {
            name_str: [["" if value is None else value for value in row]
                       for row in cell_rows(cell_array)]
            for name_str, cell_array
            in read_mat_file(kpi_str, name_list).items()})
        case = read_case(kpi_str)
        self.assertIsNone(case.plot_dict)
        self.assertTrue(all(plot.content_bytes for plot in case_plots(case)))
        folder_str = os.path.dirname(kpi_str)
        # As a case of several managers names them.
        os.rename(os.path.join(folder_str, f"BL_Bode{DATE_STR}.png"),
                  os.path.join(folder_str, f"BL_Bode_a{DATE_STR}.png"))
        self.assertTrue(all(plot.content_bytes for plot in case_plots(case)))
        os.rename(os.path.join(folder_str, f"BL_Bode_a{DATE_STR}.png"),
                  os.path.join(folder_str, f"BL_Bode{NEW_DATE_STR}.png"))
        self.assertEqual(sum(
            not plot.content_bytes for plot in case_plots(case)), 1)

    @covers("LLFR-00533", "LLFR-00453", "LLFR-00454")
    def test_files_that_exist_stay(self) -> None:
        """A number tells the new ones apart, also for Windows paths.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str, "C:\\models\\mgr.m",
                      analysis_list=[("BL", "Bode")])
        run = self.generate(creates_tables_b=True)
        self.assertEqual(
            sorted(map(os.path.basename, run.file_dict)),
            [f"Documentation_mgr{NEW_DATE_STR}.pdf",
             f"SummaryTable_mgr{NEW_DATE_STR}.xlsx"])
        with open(os.path.join(
                self.root_str, f"SummaryTable_mgr{NEW_DATE_STR}.xlsx"), "w",
                encoding="utf-8"):
            pass
        self.assertEqual(
            sorted(map(os.path.basename,
                       self.generate(creates_tables_b=True).file_dict)),
            [f"Documentation_mgr_2{NEW_DATE_STR}.pdf",
             f"SummaryTable_mgr_2{NEW_DATE_STR}.xlsx"])
        # Without a summary table, no file has that name.
        path_str, = self.generate().file_dict
        self.assertEqual(os.path.basename(path_str),
                         f"Documentation_mgr{NEW_DATE_STR}.pdf")

    @covers("HLFR-00152", "LLFR-00466")
    def test_the_numbers_as_excel_shows_them(self) -> None:
        """No trailing point, and no small number that looks like zero.

        Inputs: none.
        Outputs: none.
        """
        for value, format_str in (
                (2000.0, "General"), (0.0, "General"), (1, "General"),
                (0.0002, "General"), (-0.0002, "General"),
                (8.23456, "0.000"), (-7.9999, "0.000"), (0.25, "0.000"),
                (math.inf, "General"), (math.nan, "General"),
                (None, "General")):
            self.assertEqual(number_format(value), format_str, value)

    @covers("LLFR-00440", "LLFR-00495")
    def test_choices_that_became_invalid(self) -> None:
        """The reason has the name of the file.

        Inputs: none.
        Outputs: none.
        """
        write_results(self.root_str, analysis_list=[("BL", "Bode")])
        for field_str in ("sub_filter_path_str", "definition_path_str"):
            with self.assertRaisesRegex(FileProblem, "lost.mat"):
                self.generate(creates_tables_b=True,
                              **{field_str: "/x/lost.mat"})

    @covers("LLFR-00458", "LLFR-00461", "LLFR-00462")
    def test_the_names(self) -> None:
        """Those of the cases, of the tabs and of the columns.

        Inputs: none.
        Outputs: none.
        """
        self.assertEqual(case_name(
            f"/r/PartialKPIMatrix_a+b_EnvFilter_f_flap10_a{DATE_STR}.mat",
            "/x/a.m"), "a+b_EnvFilter_f_flap10")
        self.assertEqual(split_title("BL_Bode_Pole_zero_map"),
                         ("BL_Bode", "Pole-zero map"))
        with self.assertRaises(FileProblem):
            split_title("BL_other")
        self.assertEqual(date_words("PartialKPIMatrix_x.mat"), "none")
        long_str = "EnvFilter_new_with_a_long_name_FlapsLIB_pos15"
        tab_list = tab_names([long_str, "other_" + long_str, "a:b", "A:B"])
        self.assertEqual(tab_list[0], long_str[-31:])
        self.assertTrue(all(len(tab_str) <= 31 for tab_str in tab_list))
        self.assertTrue(tab_list[1].endswith("FlapsLIB_pos15_2"))
        self.assertEqual(tab_list[2:], ["a_b", "A_B_2"])

    @covers("LLFR-00494", "LLFR-00495")
    def test_the_definition_file(self) -> None:
        """The variables come back in order; other files are refused.

        Inputs: none.
        Outputs: none.
        """
        path_str = os.path.join(self.root_str, "d.mat")
        write_definition(path_str, ["eas", "Alt"])
        self.assertEqual(read_definition(path_str), ["eas", "Alt"])
        self.assertEqual(cell_rows(read_mat_file(path_str)[
            "summary_table_definition"]), [["variable"], ["eas"], ["Alt"]])
        for matrix_dict in (
                {"other": [["variable"], ["eas"]]},
                {"summary_table_definition": [["variable"]]},
                {"summary_table_definition": [["name"], ["eas"]]},
                {"summary_table_definition": [["variable"], [3.0]]},
                {"summary_table_definition": [["variable"], ["a"], ["a"]]}):
            write_cells(path_str, matrix_dict)
            with self.subTest(matrix_dict=matrix_dict), \
                    self.assertRaises(FileProblem):
                read_definition(path_str)


if __name__ == "__main__":
    unittest.main()
