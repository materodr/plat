"""Files and rows of custom analyses for the tests."""

from tests.support import SOURCE_FOLDER_STR  # noqa: F401, puts src on path

from model.custom_analysis import CustomContent, write_custom_file


def write_custom_analyses(path_str: str, definition_list: list) -> None:
    """Write a file that only has custom analyses.

    Inputs:
        path_str: the path of the file.
        definition_list: the AnalysisDefinition objects.
    Outputs: none.
    """
    write_custom_file(path_str, CustomContent(tuple(definition_list)))


def put_definitions(controller, definition_list: list) -> None:
    """Replace the rows of the window with unsaved ones.

    Inputs:
        controller: the CustomAnalysisController.
        definition_list: the AnalysisDefinition objects.
    Outputs: none.
    """
    controller.remove_analyses(list(range(len(
        controller.definition_list))))
    controller.add_definitions(definition_list)
    controller.refresh()
