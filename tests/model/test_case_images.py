"""Tests of the envelope images in the documents (HLFR-00263, 00264)."""

import io
import os
import tempfile
import unittest

import docx
import openpyxl

from tests.model.test_envelope_images import sample_bytes
from tests.model.test_documentation import written_outline
from tests.result_samples import DATE_STR, write_results
from tests.support import covers

from controller.documentation_controller import missing_result_texts
from model import document_files
from model.document_files import pdf_bytes, word_bytes
from model.documentation import DocumentationRun
from model.envelope_filter import EnvelopeFilter, PASS_LIMITS_TUPLE
from model.envelope_filter_file import write_envelope_filter
from model.envelope_image import EnvelopeImage
from model.files import FileProblem
from model.mat_cells import cell_rows, read_mat_file
from model.session import FORMAT_TUPLE, DocumentationChoice


class CaseImagesTest(unittest.TestCase):
    """Follow the images from the filter to the documents."""

    def setUp(self) -> None:
        """Make a filter with one configuration.

        Inputs: none.
        Outputs: none.
        """
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root_str = os.path.join(folder.name, "results")
        self.filter_str = os.path.join(folder.name, "EnvFilter_e.mat")
        self.envelope_filter = EnvelopeFilter()
        self.envelope_filter.set_configuration_variables(["flap"])
        self.envelope_filter.breakpoint_dict["flap"] = [0.0]
        self.envelope_filter.envelope_list = ["Alt"]
        self.envelope_filter.form_configurations()
        self.envelope_filter.limit_dict[(0.0,)] = {"Alt": PASS_LIMITS_TUPLE}

    def run_case(self, *variables_tuple, **field_dict) -> str:
        """Run a case whose filter has images.

        Inputs:
            variables_tuple: the two variables of each image.
            field_dict: other inputs of write_results.
        Outputs: the folder of its results.
        """
        for place_i, variable_tuple in enumerate(variables_tuple):
            self.envelope_filter.set_image((0.0,), place_i, EnvelopeImage(
                "env.fig", sample_bytes("env_eas_alt"), variable_tuple))
        write_envelope_filter(self.filter_str, self.envelope_filter)
        return os.path.dirname(write_results(
            self.root_str, filter_tuple=(self.filter_str, "flap0"),
            **field_dict))

    def generate(self) -> DocumentationRun:
        """Generate both documents.

        Inputs: none.
        Outputs: the run, which wrote no file.
        """
        run = DocumentationRun(DocumentationChoice(
            self.root_str, format_tuple=FORMAT_TUPLE,
            creates_tables_b=False), "_Jan-02-2027_08h00")
        for _ in run.steps():
            pass
        return run

    @covers("LLFR-00842", "LLFR-00843", "LLFR-00846")
    def test_the_files_of_the_images(self) -> None:
        """Each image is a PNG file that the results name.

        Inputs: none.
        Outputs: none.
        """
        folder_str = self.run_case(("Alt", "Alt"), ("flap", "Alt"))
        name_list = [f"Envelope_image_{number_i}{DATE_STR}.png"
                     for number_i in (1, 2)]
        self.assertEqual(sorted(
            name_str for name_str in os.listdir(folder_str)
            if name_str.startswith("Envelope")), name_list)
        kpi_str, = (name_str for name_str in os.listdir(folder_str)
                    if name_str.startswith("PartialKPIMatrix_"))
        row_list = cell_rows(read_mat_file(os.path.join(
            folder_str, kpi_str))["envelope_image_files"])
        self.assertEqual(row_list[0], ["PNG file", "text"])
        self.assertEqual([row[0] for row in row_list[1:]], name_list)
        section, = self.generate().section_dict["/x/a.m"]
        self.assertEqual(len(section.image_tuple), 2)
        self.assertIn("of 2 linear models shown",
                      section.image_tuple[0].text_str)
        with open(os.path.join(folder_str, name_list[1]), "rb") as png_file:
            self.assertEqual(section.image_tuple[1].content_bytes,
                             png_file.read())

    @covers("LLFR-00843")
    def test_without_the_option_of_the_png_files(self) -> None:
        """No image is drawn, so an incomplete one is no problem.

        Inputs: none.
        Outputs: none.
        """
        folder_str = self.run_case(("Alt", ""), saves_plots_b=False)
        self.assertFalse([name_str for name_str in os.listdir(folder_str)
                          if name_str.endswith(".png")])

    @covers("LLFR-00841")
    def test_an_image_that_cannot_be_drawn(self) -> None:
        """The case fails with the name of the image and the reason.

        Inputs: none.
        Outputs: none.
        """
        for variable_tuple, reason_str in (
                (("Alt", ""), "env.fig needs a variable for each axis"),
                (("mach", "Alt"), "index doesn't have: mach")):
            with self.subTest(reason_str), self.assertRaisesRegex(
                    FileProblem, reason_str):
                self.run_case(variable_tuple)

    @covers("LLFR-00844")
    def test_a_missing_image(self) -> None:
        """It stops the documents, as a missing plot does.

        Inputs: none.
        Outputs: none.
        """
        folder_str = self.run_case(("Alt", "Alt"))
        self.assertEqual(len(self.generate().file_dict), 2)
        os.unlink(os.path.join(folder_str,
                               f"Envelope_image_1{DATE_STR}.png"))
        run = self.generate()
        self.assertEqual(run.file_dict, {})
        self.assertEqual(run.no_plot_list, [("a_EnvFilter_e_flap0", 1, 4)])

    @covers("HLFR-00263", "HLFR-00231", "LLFR-00845", "LLFR-00846",
            "LLFR-00847", "LLFR-00856", "LLFR-00457", "LLFR-00459")
    def test_the_pages_of_the_documents(self) -> None:
        """Each image has a page and the size of a plot.

        Inputs: none.
        Outputs: none.
        """
        page_list = []
        for variables_tuple in ((), (("Alt", "Alt"),),
                                (("Alt", "Alt"), ("flap", "Alt"))):
            self.run_case(*variables_tuple)
            content = self.generate().content("/x/a.m")
            content_bytes = pdf_bytes(content)
            page_list.append(content_bytes.count(b"/Type /Page\n"))
            document = docx.Document(io.BytesIO(word_bytes(content)))
            title_list = [paragraph for paragraph in document.paragraphs
                          if paragraph.style.name == "Heading 2"]
            section, = content.section_tuple
            text_list = [
                f"Envelope image {number_i}: "
                + image.text_str.replace("\n", "; ")
                for number_i, image in enumerate(section.image_tuple, 1)]
            self.assertEqual(
                [title.text for title in title_list],
                [*text_list, "BL, Bode", "BL, Nichols", "cmd, Step input"])
            self.assertEqual(
                [bool(title.paragraph_format.page_break_before)
                 for title in title_list], [False] + [True] * (
                     len(title_list) - 1))
            self.assertEqual(
                [title_tuple[1] for title_tuple
                 in written_outline(content_bytes) if title_tuple[0] == 1],
                [title.text for title in title_list])
            for plot in section.page_plots():
                width_f, height_f = document_files.plot_size(
                    plot.content_bytes, 100.0)
                self.assertAlmostEqual(width_f, 90.0, delta=0.2)
                self.assertAlmostEqual(width_f / height_f, 1.54, delta=0.01)
        self.assertEqual([page_i - page_list[0] for page_i in page_list],
                         [0, 1, 2])

    @covers("HLFR-00265", "LLFR-00858", "LLFR-00859", "LLFR-00860",
            "LLFR-00861", "LLFR-00862", "LLFR-00865")
    def test_the_tab_of_the_images(self) -> None:
        """The name of the case is above its images, side by side.

        Inputs: none.
        Outputs: none.
        """
        def read_tab(format_tuple: tuple) -> tuple:
            """Generate the summary table and open its second tab.

            Inputs:
                format_tuple: the formats of the documents.
            Outputs: a tuple (the run, the sheet of openpyxl).
            """
            run = DocumentationRun(DocumentationChoice(
                self.root_str, format_tuple=format_tuple),
                "_Jan-02-2027_08h00")
            for _ in run.steps():
                pass
            table_bytes, = (
                content_bytes for path_str, content_bytes
                in run.file_dict.items() if path_str.endswith(".xlsx"))
            workbook = openpyxl.load_workbook(io.BytesIO(table_bytes))
            self.assertEqual(workbook.sheetnames[1], "envelope_images")
            return run, workbook["envelope_images"]

        self.run_case()
        _, sheet = read_tab(())
        self.assertEqual(sheet["A1"].value, "No case has envelope images.")
        folder_str = self.run_case(("Alt", "Alt"), ("flap", "Alt"))
        for format_tuple in ((), FORMAT_TUPLE):
            _, sheet = read_tab(format_tuple)
            self.assertEqual(sheet["A1"].value, "EnvFilter_e_flap0")
            self.assertTrue(sheet["A1"].font.bold)
            self.assertEqual(
                [(picture.anchor._from.row, picture.anchor._from.col)
                 for picture in sheet._images], [(1, 0), (1, 1)])
            for picture in sheet._images:
                extent = picture.anchor.ext
                self.assertAlmostEqual(extent.width / 9525, 640, delta=2)
                self.assertAlmostEqual(extent.height / 9525, 416, delta=2)
            for cell in (sheet["A3"], sheet["B3"]):
                self.assertIn("of 2 linear models shown", cell.value)
        os.unlink(os.path.join(folder_str,
                               f"Envelope_image_1{DATE_STR}.png"))
        run, sheet = read_tab(())
        self.assertIn("is missing", sheet["A2"].value)
        self.assertEqual(len(sheet._images), 1)
        text_str, = missing_result_texts(run)
        self.assertIn("lack envelope images", text_str)
        self.assertIn("a_EnvFilter_e_flap0: 1 of 2 missing", text_str)
        self.assertIn("weren't created",
                      missing_result_texts(read_tab(FORMAT_TUPLE)[0])[0])


if __name__ == "__main__":
    unittest.main()
