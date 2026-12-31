"""The envelope images of a case, with its linear models (HLFR-00264).

This module has no user interface code (COR-00009).
"""

from model.analysis_plots import FIGURE_SIZE_TUPLE
from model.envelope_image import preview_image
from model.files import FileProblem
from model.filtering import read_filter
from model.session import FilterChoice

# LLFR-00856: the shape of the plots of the analyses.
SHAPE_F = FIGURE_SIZE_TUPLE[1] / FIGURE_SIZE_TUPLE[0]


def case_images(choice: FilterChoice, index, model_name_list: list) -> list:
    """Draw the envelope images of a case (LLFR-00841, LLFR-00856).

    Inputs:
        choice: the choices of the case.
        index: its ModelIndex.
        model_name_list: the file names of the linear models that pass.
    Outputs: an ImagePreview for each image of its configuration, in their
        order. Raises OSError and FileProblem when one can't be drawn.
    """
    if not choice.envelope_filter_path_str:
        return []
    envelope_filter, name_dict = read_filter(
        choice.envelope_filter_path_str, index)
    image_list = [
        image for configuration_tuple, name_str in name_dict.items()
        if name_str in choice.ticked_name_tuple
        for image in envelope_filter.images_of(configuration_tuple)
        if image is not None]
    model_list = [index.value_dict[name_str] for name_str in model_name_list
                  if name_str in index.value_dict]
    preview_list = []
    for image in image_list:
        start_str = f"The envelope image {image.name_str}"
        if not all(image.variable_tuple):
            raise FileProblem(f"{start_str} needs a variable for each axis.")
        missing_list = [name_str for name_str in image.variable_tuple
                        if name_str not in index.variable_list]
        if missing_list:
            raise FileProblem(f"{start_str} needs variables that the index "
                              f"doesn't have: {', '.join(missing_list)}.")
        try:
            preview_list.append(preview_image(image, index, model_list,
                                              SHAPE_F))
        except FileProblem as error:
            raise FileProblem(f"{start_str}: {error}") from error
    return preview_list
