"""Tests of the look that both documents share (HLFR-00256)."""

import dataclasses
import io
import os
import tempfile
import unittest
from unittest import mock

import docx
import matplotlib

from tests.support import covers

from model import document_files, document_fonts
from model.documents import DocumentContent, DocumentPlot, DocumentSection
from tests.model.test_criteria import DAMPING, GAIN, OVERSHOOT
from tests.model.test_plot_regions import plot_bytes


def sample_content(row_i: int = 2) -> DocumentContent:
    """Create the content of a document.

    Inputs:
        row_i: how many rows its first table has.
    Outputs: the content, with one case of one plot.
    """
    skipped = dataclasses.replace(DAMPING, is_skipped_b=True)
    return DocumentContent(
        "Linear analysis: a & b",
        tuple((f"name {number_i}", "text") for number_i in range(row_i)),
        (DocumentSection("case", (("Index", "/x/Index_i.mat"),), (
            DocumentPlot("BL, Bode", plot_bytes(
                lambda figure: figure.subplots())),), ("plm_a",)),),
        (("Color of a KPI", "only in the summary table"),),
        (GAIN, skipped, OVERSHOOT))


def word_tables(content: DocumentContent) -> list:
    """Read the tables of the Word document.

    Inputs:
        content: what the document has.
    Outputs: for each table, the texts and the colors of its rows.
    """
    document = docx.Document(io.BytesIO(document_files.word_bytes(content)))
    return [[
        (["".join(cell.xpath(".//w:t/text()")) for cell in row._tr.tc_lst],
         row._tr.xpath("./w:tc/w:tcPr/w:shd/@w:fill"))
        for row in table.rows] for table in document.tables]


class DocumentLookTest(unittest.TestCase):
    """The PDF follows the Word document."""

    @covers("HLFR-00256", "LLFR-00777", "LLFR-00778", "LLFR-00780",
            "LLFR-00781", "LLFR-00782", "LLFR-00786")
    def test_the_same_tables_and_texts(self) -> None:
        """Texts and colors are equal, and the note is in both.

        Inputs: none.
        Outputs: none.
        """
        content = sample_content()
        part_list = document_files.PdfStory(content).part_list
        table_list = []
        for part in part_list:
            if not isinstance(part, document_files.Table):
                continue
            color_dict = {
                command[1]: command[3][1:]
                for command in part._bkgrndcmds}
            table_list.append([
                ([cell.text for cell in row if cell != ""],
                 [color_dict[column_i, row_i]
                  for column_i, cell in enumerate(row) if cell != ""])
                for row_i, row in enumerate(part._cellvalues)])
        for row_list in table_list:
            for text_list, _ in row_list:
                # reportlab keeps the escaped texts.
                text_list[:] = [text_str.replace("&lt;", "<")
                                .replace("&gt;", ">").replace("&amp;", "&")
                                for text_str in text_list]
        self.assertEqual(table_list, word_tables(content))
        text_list = [part.text for part in part_list
                     if isinstance(part, document_files.Paragraph)]
        document = docx.Document(io.BytesIO(
            document_files.word_bytes(content)))
        self.assertEqual(
            [text_str.replace("&amp;", "&") for text_str in text_list],
            [paragraph.text for paragraph in document.paragraphs
             if paragraph.text])
        self.assertTrue(any(text_str.startswith("* No criteria")
                            for text_str in text_list))

    @covers("HLFR-00256", "LLFR-00458")
    def test_the_same_letters(self) -> None:
        """The titles have the sizes and the colors of those of Word.

        Inputs: none.
        Outputs: none.
        """
        content = sample_content()
        document = docx.Document(io.BytesIO(
            document_files.word_bytes(content)))
        style_dict = {
            part.text: part.style
            for part in document_files.PdfStory(content).part_list
            if isinstance(part, document_files.Paragraph)}
        for text_str, name_str in (
                ("Linear analysis: a &amp; b", "Title"),
                ("Introduction", "Heading 1"),
                ("BL, Bode", "Heading 2")):
            font = document.styles[name_str].font
            style = style_dict[text_str]
            self.assertEqual(style.fontSize, font.size.pt)
            self.assertEqual(style.textColor.hexval()[2:].upper()
                             if hasattr(style.textColor, "hexval")
                             else style.textColor[1:], str(font.color.rgb))

    @covers("LLFR-00779", "LLFR-00787", "LLFR-00818")
    def test_the_pages(self) -> None:
        """A long table repeats its header, and each page has a footer.

        Inputs: none.
        Outputs: none.
        """
        content = sample_content(80)
        table = next(part for part
                     in document_files.PdfStory(content).part_list
                     if isinstance(part, document_files.Table))
        width_f = document_files.line_width()
        table.wrap(width_f, 500)
        for part in table.split(width_f, 200):
            self.assertEqual(part._cellvalues[0][0][0].text, "Information")
        # There is room only for the header.
        self.assertEqual(table.split(width_f, 25), [])
        canvas_str = "reportlab.pdfgen.canvas.Canvas."
        with mock.patch(canvas_str + "drawString") as left_mock, mock.patch(
                canvas_str + "drawRightString") as right_mock:
            page_i = document_files.pdf_bytes(content).count(
                b"/Type /Page\n")
        self.assertEqual({call.args[2] for call in left_mock.call_args_list},
                         {content.title_str})
        self.assertEqual([call.args[2] for call in right_mock.call_args_list],
                         [str(number_i + 1) for number_i in range(page_i)])
        document = docx.Document(io.BytesIO(
            document_files.word_bytes(content)))
        paragraph, = document.sections[0].footer.paragraphs
        self.assertEqual(paragraph.text, content.title_str + "\t")
        self.assertEqual(
            paragraph._p.xpath("./w:fldSimple/@w:instr"), ["PAGE"])
        self.assertEqual(
            paragraph._p.xpath("./w:fldSimple/w:r/w:t/text()"), ["1"])

    @covers("LLFR-00818")
    def test_the_footer_in_an_executable(self) -> None:
        """The folder of python-docx with its own footer isn't there.

        Inputs: none.
        Outputs: none.
        """
        with mock.patch("docx.parts.hdrftr.open", create=True,
                        side_effect=FileNotFoundError):
            content_bytes = document_files.word_bytes(sample_content())
        document = docx.Document(io.BytesIO(content_bytes))
        self.assertIn("Linear analysis",
                      document.sections[0].footer.paragraphs[0].text)

    @covers("LLFR-00819", "LLFR-00820")
    def test_the_fonts(self) -> None:
        """Those of Word are used when they are there and have each letter.

        Inputs: none.
        Outputs: none.
        """
        self.addCleanup(document_fonts.register_fonts)
        self.addCleanup(document_fonts.register_fonts.cache_clear)
        with tempfile.TemporaryDirectory() as folder_str, mock.patch.object(
                document_fonts, "FONT_FOLDER_TUPLE",
                (folder_str, folder_str + "/none")):
            document_fonts.register_fonts.cache_clear()
            self.assertEqual(document_fonts.document_fonts("a"),
                             document_fonts.OWN_FONTS)
            document_files.pdf_bytes(sample_content())
            # Another font takes the place of those of Word.
            source_str = os.path.join(matplotlib.get_data_path(), "fonts",
                                      "ttf", "STIXGeneral.ttf")
            with open(source_str, "rb") as font_file:
                font_bytes = font_file.read()
            for name_str in ("Cambria.ttc", "Cambriab.ttf", "Calibri.ttf",
                             "calibrib.ttf"):
                self.assertEqual(document_fonts.document_fonts("a"),
                                 document_fonts.OWN_FONTS)
                with open(os.path.join(folder_str, name_str),
                          "wb") as font_file:
                    font_file.write(font_bytes)
                document_fonts.register_fonts.cache_clear()
            self.assertEqual(document_fonts.document_fonts("a ≥\n"),
                             document_fonts.WORD_FONTS)
            self.assertEqual(document_fonts.document_fonts("a \u4e2d"),
                             document_fonts.OWN_FONTS)
            # A damaged file is as good as none.
            with open(os.path.join(folder_str, "Calibri.ttf"),
                      "wb") as font_file:
                font_file.write(b"damaged")
            document_fonts.register_fonts.cache_clear()
            self.assertEqual(document_fonts.document_fonts("a"),
                             document_fonts.OWN_FONTS)


if __name__ == "__main__":
    unittest.main()
