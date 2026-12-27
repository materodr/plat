"""Reading and writing of cell matrices in MAT files, with SciPy."""

import io

import numpy as np
import scipy.io

from model.files import FileProblem

# The kinds of numpy types that hold a real number or a logical value.
NUMBER_KIND_STR = "biuf"


def read_mat_file(path_str: str, name_list: list = None) -> dict:
    """Read variables of a MAT file.

    Inputs:
        path_str: the path of the file.
        name_list: the names of the variables to read, or None for all.
    Outputs: a dict from each name found to its SciPy value. Raises
        OSError when the file can't be opened and FileProblem when it
        isn't a MAT file that SciPy reads.
    """
    # LLFR-00032, LLFR-00097, LLFR-00116: any damage gives FileProblem.
    try:
        with open(path_str, "rb") as mat_file:
            content_dict = scipy.io.loadmat(mat_file,
                                            variable_names=name_list)
    except OSError:
        raise
    except NotImplementedError as error:
        raise FileProblem("It is a MAT file of version 7.3, which plat "
                          "can't read. Save it in MATLAB with the option "
                          "-v7.") from error
    except Exception as error:
        raise FileProblem("It isn't a MAT file, or it is "
                          "damaged.") from error
    return {name_str: value for name_str, value in content_dict.items()
            if not name_str.startswith("__")}


def cell_rows(value) -> list:
    """Turn a cell matrix into plain Python values.

    Inputs:
        value: what read_mat_file gave for a variable, or None.
    Outputs: a list with one list for each row, whose elements are a str,
        a float, or None for anything else. An empty list when the value
        isn't a cell matrix or has no cells.
    """
    # LLFR-00026, LLFR-00027: only a cell matrix has the type object.
    if (not isinstance(value, np.ndarray) or value.dtype != object
            or value.ndim != 2 or not value.size):
        return []
    return [[plain_value(cell) for cell in row] for row in value]


def plain_value(cell):
    """Turn one cell into a text or a number (LLFR-00027, LLFR-00031).

    Inputs:
        cell: the SciPy value of the cell.
    Outputs: a str for a line of text, a float for one real number, which
        can be NaN or infinite, or None for anything else.
    """
    cell_array = np.asarray(cell)
    if cell_array.dtype.kind == "U":
        if cell_array.size == 0:
            return ""
        return str(cell_array.item()) if cell_array.size == 1 else None
    if cell_array.dtype.kind in NUMBER_KIND_STR and cell_array.size == 1:
        return float(cell_array.item())
    return None


def mat_file_bytes(matrix_dict: dict) -> bytes:
    """Build the content of a MAT file that holds cell matrices.

    Inputs:
        matrix_dict: from the name of each cell matrix to its rows, each
            a list of texts, floats, arrays and lists of rows, which are
            cell matrices inside a cell (LLFR-00362).
    Outputs: the content of the file.
    """
    # LLFR-00035, LLFR-00090: each matrix is a cell matrix of MATLAB.
    return saved_bytes({name_str: cell_matrix(row_list)
                        for name_str, row_list in matrix_dict.items()})


def cell_matrix(row_list: list) -> np.ndarray:
    """Turn rows into a cell matrix (LLFR-00362).

    Inputs:
        row_list: see mat_file_bytes.
    Outputs: an array of objects, which SciPy writes as a cell matrix.
    """
    cell_array = np.empty((len(row_list), len(row_list[0])), dtype=object)
    for row_i, value_list in enumerate(row_list):
        for column_i, value in enumerate(value_list):
            cell_array[row_i, column_i] = (
                cell_matrix(value) if isinstance(value, list) else value)
    return cell_array


def saved_bytes(content_dict: dict) -> bytes:
    """Build the content of a MAT file (LLFR-00371).

    Inputs:
        content_dict: from the name of each variable to its array.
    Outputs: the content of the file.
    """
    buffer = io.BytesIO()
    scipy.io.savemat(buffer, content_dict, do_compression=True)
    return buffer.getvalue()
