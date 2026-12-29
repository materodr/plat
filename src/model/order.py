"""The change of the order of a list that the user drags.

This module has no user interface code (COR-00009).
"""


def place_items(item_list: list, moved_set: set, row_i: int) -> list:
    """Move items of a list to another place (LLFR-00513, LLFR-00527).

    Inputs:
        item_list: the items, each once.
        moved_set: those that move.
        row_i: the position before which they go, or the number of items.
    Outputs: a new list. Those that move keep their own order.
    """
    before_list, after_list = [
        [item for item in part_list if item not in moved_set]
        for part_list in (item_list[:row_i], item_list[row_i:])]
    return (before_list + [item for item in item_list if item in moved_set]
            + after_list)


def place_positions(item_list: list, position_list: list,
                    row_i: int) -> list:
    """Move the items of some positions to another place (LLFR-00649).

    Inputs:
        item_list: the items, of which some can be equal.
        position_list: the positions of those that move.
        row_i: see place_items.
    Outputs: a new list. Those that move keep their own order.
    """
    return [item_list[position_i] for position_i in place_items(
        list(range(len(item_list))), set(position_list), row_i)]
