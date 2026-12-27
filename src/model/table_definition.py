"""Reading and writing of the summary table definition files.

This module is pure Python and has no user interface code (COR-00009).
"""

from model.files import FileProblem, write_file
from model.mat_cells import cell_rows, mat_file_bytes, read_mat_file

DEFINITION_PREFIX_STR = "SummaryTableDefinition_"
# LLFR-00494: the name of the cell matrix and its first cell.
DEFINITION_NAME_STR = "summary_table_definition"
FIRST_CELL_STR = "variable"


def write_definition(path_str: str, variable_list: list) -> None:
    """Write a summary table definition file (LLFR-00494).

    Inputs:
        path_str: the path of the file.
        variable_list: the variables, in the order of the columns.
    Outputs: none. Raises OSError when the file can't be written.
    """
    write_file(path_str, mat_file_bytes({
        DEFINITION_NAME_STR: [[FIRST_CELL_STR], *(
            [name_str] for name_str in variable_list)]}))


def read_definition(path_str: str) -> list:
    """Read a summary table definition file (LLFR-00494).

    Inputs:
        path_str: the path of the file.
    Outputs: its variables. Raises OSError when the file can't be read
        and FileProblem when it isn't a definition (LLFR-00495).
    """
    row_list = cell_rows(read_mat_file(
        path_str, [DEFINITION_NAME_STR]).get(DEFINITION_NAME_STR))
    if len(row_list) < 2 or row_list[0] != [FIRST_CELL_STR]:
        raise FileProblem("It isn't a summary table definition: it has no "
                          f"cell matrix named {DEFINITION_NAME_STR} with "
                          "variables.")
    variable_list = [row[0] for row in row_list[1:]]
    if (not all(isinstance(name, str) and name for name in variable_list)
            or len(set(variable_list)) != len(variable_list)):
        raise FileProblem("Its variables are missing or repeated.")
    return variable_list
