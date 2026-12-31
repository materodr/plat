"""Share the width of a table between its columns (LLFR-00855)."""


def share(amount_i: int, limit_list: list) -> list:
    """Split a width by the columns, in proportion to their limits.

    Inputs:
        amount_i: the width, at most the sum of the limits.
        limit_list: the most that each column takes (LLFR-00855).
    Outputs: the part of each column. Their sum is the width.
    """
    part_list = []
    left_i, limit_i = amount_i, sum(limit_list)
    for own_i in limit_list:
        part_i = round(left_i * own_i / limit_i) if limit_i else 0
        part_list.append(part_i)
        left_i -= part_i
        limit_i -= own_i
    return part_list


def change_widths(width_list: list, change_i: int, least_list: list,
                  needed_list: list, place_list: list) -> int:
    """Make some columns wider or narrower together (LLFR-00855).

    Columns that become narrower first lose what their texts don't need,
    and those that become wider first get what their texts need.

    Inputs:
        width_list: the widths of all the columns, which it changes.
        change_i: the width to add, or to take when it is negative.
        least_list: the smallest width of each column.
        needed_list: the width that the texts of each column need.
        place_list: the places of the columns that change.
    Outputs: what is left, because the columns can't be narrower.
    """
    if change_i < 0:
        for floor_list in (needed_list, least_list):
            limit_list = [
                max(width_list[place_i] - max(floor_list[place_i],
                                              least_list[place_i]), 0)
                for place_i in place_list]
            taken_i = min(-change_i, sum(limit_list))
            for place_i, part_i in zip(place_list,
                                       share(taken_i, limit_list)):
                width_list[place_i] -= part_i
            change_i += taken_i
        return change_i
    limit_list = [max(needed_list[place_i] - width_list[place_i], 0)
                  for place_i in place_list]
    given_i = min(change_i, sum(limit_list))
    for part_list in (share(given_i, limit_list), share(
            change_i - given_i, [1] * len(place_list))):
        for place_i, part_i in zip(place_list, part_list):
            width_list[place_i] += part_i
    return 0


def drag_widths(width_list: list, column_i: int, width_i: int,
                least_list: list, needed_list: list) -> list:
    """Find the widths after the user drags a border (LLFR-00855).

    Inputs:
        width_list: the widths before the drag.
        column_i: the column at the left of the border.
        width_i: the width that the drag gives it.
        least_list, needed_list: see change_widths.
    Outputs: the new widths, with the same sum. The columns at the right
        change first, so that the border follows the mouse.
    """
    new_list = list(width_list)
    width_i = max(width_i, least_list[column_i])
    change_i = width_list[column_i] - width_i
    right_list = list(range(column_i + 1, len(width_list)))
    left_list = list(range(column_i))
    for place_list in (right_list, left_list):
        if place_list and change_i:
            change_i = change_widths(new_list, change_i, least_list,
                                     needed_list, place_list)
    # The columns can't give more than they have.
    new_list[column_i] = width_i + change_i
    return new_list
