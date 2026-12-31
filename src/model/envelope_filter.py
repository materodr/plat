"""The envelope filter: the limits of each aircraft configuration.

A configuration is a tuple with one breakpoint of each configuration
variable, in the order of these variables.
"""

import copy
import itertools
import math

from model.numbers import number_text

INFINITE_F = math.inf
EMPTY_LIMITS_TUPLE = (None, None)
PASS_LIMITS_TUPLE = (-INFINITE_F, INFINITE_F)
BLOCK_LIMITS_TUPLE = (INFINITE_F, -INFINITE_F)
# HLFR-00258: the most images of a configuration.
IMAGE_COUNT_I = 2
EMPTY_IMAGES_TUPLE = (None,) * IMAGE_COUNT_I


class EnvelopeFilter:
    """An envelope filter, complete or still being made.

    Attributes:
        breakpoint_dict: from each configuration variable, in the order
            of their list, to its breakpoints in increasing order.
        envelope_list: the flight envelope variables, in order.
        limit_dict: from each configuration to a dict from each flight
            envelope variable to its two limits: the "greater than or
            equal to" value and the "less than or equal to" value, each
            None while it is empty.
        image_dict: from each configuration with images to its two
            places, each an EnvelopeImage or None (HLFR-00258).
    """

    def __init__(self) -> None:
        """Make an empty filter (LLFR-00042).

        Inputs: none.
        Outputs: none.
        """
        self.breakpoint_dict = {}
        self.envelope_list = []
        self.limit_dict = {}
        self.image_dict = {}

    def __eq__(self, other) -> bool:
        """Compare two filters (LLFR-00013).

        Inputs:
            other: another envelope filter.
        Outputs: True when both have the same variables, in the same
            order, the same breakpoints, limits and images.
        """
        return (isinstance(other, EnvelopeFilter)
                and list(self.breakpoint_dict.items())
                == list(other.breakpoint_dict.items())
                and self.envelope_list == other.envelope_list
                and self.limit_dict == other.limit_dict
                and self.image_dict == other.image_dict)

    def copy(self) -> "EnvelopeFilter":
        """Return a copy that can change on its own (LLFR-00013).

        Inputs: none.
        Outputs: the copy.
        """
        return copy.deepcopy(self)

    def variables(self) -> list:
        """List all the variables of the filter (LLFR-00048).

        Inputs: none.
        Outputs: the configuration variables and then those of the
            flight envelope.
        """
        return [*self.breakpoint_dict, *self.envelope_list]

    def configurations(self) -> list:
        """List the configurations in the order of the menu.

        Inputs: none.
        Outputs: all the combinations of the breakpoints (LLFR-00063). An
            empty list while a variable has no breakpoint (LLFR-00057) or
            there is no configuration variable.
        """
        if not self.breakpoint_dict:
            return []
        return list(itertools.product(*self.breakpoint_dict.values()))

    def form_configurations(self) -> None:
        """Bring the limits in line with the breakpoints.

        Inputs: none.
        Outputs: none. A configuration that already existed keeps its
            limits (LLFR-00055, LLFR-00061) and a new one has empty ones.
        """
        self.limit_dict = {
            configuration_tuple: self.limit_dict.get(
                configuration_tuple,
                dict.fromkeys(self.envelope_list, EMPTY_LIMITS_TUPLE))
            for configuration_tuple in self.configurations()}
        # LLFR-00827: the images go only with their configuration.
        self.image_dict = {
            configuration_tuple: image_tuple
            for configuration_tuple, image_tuple in self.image_dict.items()
            if configuration_tuple in self.limit_dict}

    def images_of(self, configuration_tuple: tuple) -> tuple:
        """Return the images of a configuration (LLFR-00834).

        Inputs:
            configuration_tuple: the configuration.
        Outputs: its two places, each an EnvelopeImage or None.
        """
        return self.image_dict.get(configuration_tuple, EMPTY_IMAGES_TUPLE)

    def set_image(self, configuration_tuple: tuple, place_i: int,
                  image) -> None:
        """Change one image of a configuration (LLFR-00824).

        Inputs:
            configuration_tuple: the configuration.
            place_i: the place of the image, from 0.
            image: the EnvelopeImage, or None to remove it (LLFR-00825).
        Outputs: none.
        """
        image_list = list(self.images_of(configuration_tuple))
        image_list[place_i] = image
        if any(image_list):
            self.image_dict[configuration_tuple] = tuple(image_list)
        else:
            self.image_dict.pop(configuration_tuple, None)

    def has_limits(self) -> bool:
        """Tell whether the user already set a limit (LLFR-00071).

        Inputs: none.
        Outputs: True when at least one limit is filled.
        """
        return any(limits_tuple != EMPTY_LIMITS_TUPLE
                   for row_dict in self.limit_dict.values()
                   for limits_tuple in row_dict.values())

    def set_configuration_variables(self, name_list: list) -> None:
        """Change the configuration variables (LLFR-00071).

        Inputs:
            name_list: the new list. A variable that stays keeps its
                breakpoints.
        Outputs: none. All the limits become empty, and the images go
            with their configurations (LLFR-00827).
        """
        self.breakpoint_dict = {
            name_str: self.breakpoint_dict.get(name_str, [])
            for name_str in name_list}
        self.limit_dict = {}
        self.image_dict = {}
        self.form_configurations()

    def set_breakpoints(self, name_str: str, value_list: list) -> None:
        """Change the breakpoints of a configuration variable.

        Inputs:
            name_str: the configuration variable.
            value_list: the values, already rounded. Each is held once
                (LLFR-00054).
        Outputs: none.
        """
        self.breakpoint_dict[name_str] = sorted(set(value_list))
        self.form_configurations()

    def set_envelope_variables(self, name_list: list) -> None:
        """Change the flight envelope variables.

        Inputs:
            name_list: the new list.
        Outputs: none. A new variable has an empty row in each
            configuration (LLFR-00064), and only the rows of the removed
            ones are deleted (LLFR-00065).
        """
        self.envelope_list = list(name_list)
        self.limit_dict = {
            configuration_tuple: {
                name_str: row_dict.get(name_str, EMPTY_LIMITS_TUPLE)
                for name_str in name_list}
            for configuration_tuple, row_dict in self.limit_dict.items()}

    def fill(self, configuration_tuple: tuple, limits_tuple: tuple) -> None:
        """Give the same limits to every row of a configuration.

        Inputs:
            configuration_tuple: the configuration.
            limits_tuple: PASS_LIMITS_TUPLE (LLFR-00073) or
                BLOCK_LIMITS_TUPLE (LLFR-00074).
        Outputs: none.
        """
        self.limit_dict[configuration_tuple] = dict.fromkeys(
            self.envelope_list, limits_tuple)

    def copy_limits(self, source_tuple: tuple, target_tuple: tuple) -> None:
        """Copy the limits of a configuration to another (LLFR-00077).

        Inputs:
            source_tuple: the configuration to copy.
            target_tuple: the configuration that receives its limits.
        Outputs: none.
        """
        self.limit_dict[target_tuple] = dict(self.limit_dict[source_tuple])

    def rows_where(self, is_wrong) -> list:
        """List the rows whose limits have a problem.

        Inputs:
            is_wrong: a function of the two limits that returns a bool:
                has_empty_limit (LLFR-00082) or has_wrong_order
                (LLFR-00083).
        Outputs: a tuple (configuration, list of variables) for each
            configuration with such rows.
        """
        found_list = []
        for configuration_tuple, row_dict in self.limit_dict.items():
            name_list = [name_str
                         for name_str, limits_tuple in row_dict.items()
                         if is_wrong(*limits_tuple)]
            if name_list:
                found_list.append((configuration_tuple, name_list))
        return found_list

    def text_of(self, configuration_tuple: tuple) -> str:
        """Write a configuration for the user (LLFR-00066).

        Inputs:
            configuration_tuple: the configuration.
        Outputs: a text such as "flap 10, slat 20".
        """
        return ", ".join(
            f"{name_str} {number_text(value_f)}" for name_str, value_f
            in zip(self.breakpoint_dict, configuration_tuple))

    def passes(self, configuration_tuple: tuple, value_list: list) -> bool:
        """Tell whether a model is within the limits (LLFR-00120).

        Inputs:
            configuration_tuple: the configuration of the model, with
                rounded values.
            value_list: its rounded values of the flight envelope
                variables, in the order of envelope_list.
        Outputs: True when each value is within its limits or equal to
            one. False when the filter doesn't have the configuration
            (LLFR-00119).
        """
        row_dict = self.limit_dict.get(configuration_tuple)
        if row_dict is None:
            return False
        return all(lower_f <= value_f <= upper_f
                   for value_f, (lower_f, upper_f)
                   in zip(value_list, row_dict.values()))

    def rejection_reasons(self, configuration_tuple: tuple,
                          value_list: list) -> list:
        """Say why a model doesn't pass (LLFR-00161, LLFR-00162).

        Inputs:
            configuration_tuple, value_list: see passes.
        Outputs: one sentence for each value outside its limits, or the
            single reason that rejects the whole configuration. An empty
            list when the model passes.
        """
        configuration_str = self.text_of(configuration_tuple)
        row_dict = self.limit_dict.get(configuration_tuple)
        if row_dict is None:
            return [f"The envelope filter doesn't have its configuration: "
                    f"{configuration_str}."]
        if set(row_dict.values()) == {BLOCK_LIMITS_TUPLE}:
            return ["The envelope filter blocks all the models of its "
                    f"configuration: {configuration_str}."]
        reason_list = []
        for value_f, (name_str, limits_tuple) in zip(value_list,
                                                     row_dict.items()):
            lower_f, upper_f = limits_tuple
            if limits_tuple == BLOCK_LIMITS_TUPLE:
                limit_str = "and the filter blocks every value"
            elif value_f < lower_f:
                limit_str = f"below the minimum of {number_text(lower_f)}"
            elif value_f > upper_f:
                limit_str = f"above the maximum of {number_text(upper_f)}"
            else:
                continue
            reason_list.append(
                f"{name_str} is {number_text(value_f)}, {limit_str}.")
        return reason_list


def has_empty_limit(lower_f, upper_f) -> bool:
    """Tell whether a limit is missing (LLFR-00082).

    Inputs:
        lower_f, upper_f: the two limits of a row, each None when empty.
    Outputs: True when at least one is empty.
    """
    return lower_f is None or upper_f is None


def has_wrong_order(lower_f, upper_f) -> bool:
    """Tell whether two limits are in the wrong order (LLFR-00083).

    Inputs:
        lower_f, upper_f: the two limits of a row, both filled.
    Outputs: True when the first isn't lower than the second, except for
        Inf and -Inf, which block every model.
    """
    return (lower_f >= upper_f
            and (lower_f, upper_f) != BLOCK_LIMITS_TUPLE)
