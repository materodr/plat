"""Reading of the objects of MATLAB that a MAT file holds (LLFR-00829).

SciPy gives the block of the objects as bytes and doesn't open it. The
block has a table with the names, the classes and the properties of the
objects, followed by the values of the properties.
"""

import io

import numpy as np
import scipy

from model.files import FileProblem

BLOCK_NAME_STR = "__function_workspace__"
HEADER_LENGTH_I = 128
# The first number of a value that points to objects.
REFERENCE_MARK_I = 0xDD000000
# The names start after ten numbers of 4 bytes.
NAMES_START_I = 40
REGION_COUNT_I = 8
# The kinds of the values of the properties.
NAME_KIND_I = 0
CELL_KIND_I = 1
# The first two cells aren't values of properties.
FIRST_VALUE_I = 2


class ObjectBlock:
    """The objects of one MAT file.

    Inputs:
        content_dict: what SciPy read from the file.

    Attributes:
        cell_list: the table and the values.
        name_list: the names of the classes, of the properties and of
            the choices.
        class_array, object_array: one row for each class and object.
        saved_list, normal_list: the properties of the objects, as arrays
            with rows (name, kind, value).
    """

    def __init__(self, content_dict: dict) -> None:
        """Read the table of the block (LLFR-00829).

        Inputs:
            content_dict: see the class.
        Outputs: none. Raises FileProblem without a block, and other
            exceptions when it is damaged.
        """
        if BLOCK_NAME_STR not in content_dict:
            raise FileProblem("It has no figure that plat can read.")
        self.cell_list = read_cells(content_dict[BLOCK_NAME_STR].tobytes())
        table_bytes = self.cell_list[0].tobytes()
        number_array = np.frombuffer(
            table_bytes[:len(table_bytes) // 4 * 4], "<u4")
        name_count_i = int(number_array[1])
        start_list = [int(start)
                      for start in number_array[2:2 + REGION_COUNT_I]]
        region_list = [number_array[start_i // 4:end_i // 4]
                       for start_i, end_i in zip(start_list, start_list[1:])]
        self.name_list = [
            name_bytes.decode("utf-8", "replace") for name_bytes
            in table_bytes[NAMES_START_I:start_list[0]].split(
                b"\0")[:name_count_i]]
        self.class_array = region_list[0].reshape(-1, 4)
        self.saved_list = property_blocks(region_list[1])
        self.object_array = region_list[2].reshape(-1, 6)
        self.normal_list = property_blocks(region_list[3])

    def class_name(self, object_i: int) -> str:
        """Return the class of an object, without its package (LLFR-00829).

        Inputs:
            object_i: the number of the object.
        Outputs: a name such as "Line".
        """
        class_i = self.object_array[object_i][0]
        return self.name_list[self.class_array[class_i][1] - 1]

    def properties(self, object_i: int) -> dict:
        """Return the properties of an object (LLFR-00829).

        Inputs:
            object_i: the number of the object.
        Outputs: a dict from each name to its value: a str for a choice,
            an int, or what SciPy gives. The properties that have the
            values of a new object aren't there.
        """
        saved_i, normal_i = self.object_array[object_i][3:5]
        row_array = (self.saved_list[saved_i] if saved_i
                     else self.normal_list[normal_i])
        property_dict = {}
        for name_i, kind_i, value_i in row_array:
            property_str = self.name_list[name_i - 1]
            if kind_i == CELL_KIND_I:
                property_dict[property_str] = self.cell_list[
                    value_i + FIRST_VALUE_I]
            elif kind_i == NAME_KIND_I:
                property_dict[property_str] = self.name_list[value_i - 1]
            else:
                property_dict[property_str] = np.array([value_i])
        return property_dict


def read_cells(block_bytes: bytes) -> list:
    """Read the cells of a block of objects (LLFR-00829).

    Inputs:
        block_bytes: the bytes that SciPy didn't open. They are a MAT
            file whose header has only 8 bytes.
    Outputs: the cells: the table, an empty one and the values.
    """
    header_bytes = (b" " * (HEADER_LENGTH_I - 12) + bytes(8)
                    + block_bytes[:4])
    reader = scipy.io.matlab._mio5.MatFile5Reader(
        io.BytesIO(header_bytes + block_bytes[8:]))
    reader.mat_stream.seek(0)
    reader.initialize_read()
    reader.read_file_header()
    header, _ = reader.read_var_header()
    wrapper_array = reader.read_var_array(header, True)["MCOS"][0, 0]
    wrapper = np.asarray(wrapper_array).ravel()[0]
    # The cells are in the last field, whose name depends on the version of
    # SciPy: "arr" in 1.13 and "_ObjectMetadata" in 1.18.
    return list(wrapper[wrapper.dtype.names[-1]].ravel())


def property_blocks(number_array) -> list:
    """Split the properties of the objects (LLFR-00829).

    Inputs:
        number_array: for each object, the number of its properties and 3
            numbers for each of them, filled up to 8 bytes.
    Outputs: a list of arrays with rows (name, kind, value).
    """
    block_list = []
    place_i = 0
    while place_i < len(number_array):
        end_i = place_i + 1 + 3 * int(number_array[place_i])
        block_list.append(number_array[place_i + 1:end_i].reshape(-1, 3))
        place_i = end_i + end_i % 2
    return block_list


def object_numbers(value) -> list:
    """Return the objects to which a value points (LLFR-00829).

    Inputs:
        value: the value of a property.
    Outputs: their numbers; an empty list for another value.
    """
    if (not isinstance(value, np.ndarray) or value.dtype != np.uint32
            or value.size < 3 or value.flat[0] != REFERENCE_MARK_I):
        return []
    # The mark, the number of dimensions, the dimensions, the objects and
    # the class.
    number_list = [int(number) for number in value.ravel()]
    return number_list[2 + number_list[1]:-1]
