"""One class for each analysis of a SISO system (HLFR-00121).

Every class has a method that gets its response, extract_kpis and plot.
The first one has the same name in all the analyses that need the same
kind of response. This module has no user interface code (COR-00009).
"""

import math
import types

import numpy as np

from model import analysis_plots
from model.analysis import AnalysisDefinition
from model.criteria import (
    DIAMOND_KPI_STR, DIAMOND_RESULT_DICT, NO_DIAMOND_STR, diamond_sizes)
from model.linear_system import (
    ZERO_LIMIT_RADS, FrequencyResponse, LinearSystem, PolesAndZeros,
    TimeResponse, enters_diamond, in_range, least_damped_pole,
    lowest_gain_margin, lowest_phase_margin)

# LLFR-00367, LLFR-00617: a smaller difference is only numerical noise.
STEP_NOISE_F = 1e-6
# HLFR-00126: the corners of the safe margins diamond.
DIAMOND_GAIN_DB = 6.0
DIAMOND_PHASE_DEG = 45.0
FREQUENCY_KIND_STR = "frequency"
STEP_KIND_STR = "step"
RAMP_KIND_STR = "ramp"
MAP_KIND_STR = "poles and zeros"
# How many digits the position of a pole has.
POSITION_DIGITS_I = 4


def diamond_crossing(response: FrequencyResponse, size_tuple: tuple) -> str:
    """Say which diamond a curve crosses (HLFR-00238, LLFR-00746).

    Inputs:
        response: the frequency response of a broken loop.
        size_tuple: what diamond_sizes gave.
    Outputs: a text of DIAMOND_RESULT_DICT or, without criteria, one about
        the safe margins diamond (LLFR-00747).
    """
    if not size_tuple:
        size_tuple = ((DIAMOND_GAIN_DB, DIAMOND_PHASE_DEG),)
        text_list = [f"{DIAMOND_GAIN_DB:g} dB, {DIAMOND_PHASE_DEG:g} deg "
                     "diamond"]
    else:
        text_list = list(DIAMOND_RESULT_DICT)[1:]
    # The worst one counts, and it is the last one.
    return next((text_str for text_str, corner_tuple in reversed(
        list(zip(text_list, size_tuple)))
        if enters_diamond(response, *corner_tuple)), NO_DIAMOND_STR)


class Analysis:
    """What all the analyses share.

    Inputs:
        custom_name_str: the name of the custom analysis, or "" for the
            original one.
        minimum_rads, maximum_rads: the frequencies in rad/s that it
            considers (HLFR-00178, HLFR-00179). Only the analyses that
            the user can customize use them.

    Attributes:
        name_str: the name of the analysis, as the analysis panel shows it.
        kind_str: the kind of its response. Analyses with the same kind
            get the same response, so that it is computed once.
    """

    name_str = ""
    kind_str = ""

    def __init__(self, custom_name_str: str = "", minimum_rads: float = 0.0,
                 maximum_rads: float = math.inf) -> None:
        """Keep the frequencies (LLFR-00551, LLFR-00552).

        Inputs:
            custom_name_str, minimum_rads, maximum_rads: see the class.
        Outputs: none.
        """
        self.custom_name_str = custom_name_str
        self.minimum_rads = minimum_rads
        self.maximum_rads = maximum_rads

    def response_key(self) -> tuple:
        """Tell which analyses have the same response (LLFR-00551).

        Inputs: none.
        Outputs: the kind of the response and its frequencies.
        """
        return self.kind_str, self.minimum_rads, self.maximum_rads

    def title(self, original_str: str) -> str:
        """Choose the title of the plot (LLFR-00550).

        Inputs:
            original_str: the title of the original analysis.
        Outputs: that title or, for a custom analysis, its name.
        """
        return self.custom_name_str or original_str

    def get_response(self, system: LinearSystem):
        """Get the response, of whatever kind it is (LLFR-00355).

        Inputs:
            system: the SISO system.
        Outputs: what the method of LLFR-00356 of the class gives.
        """
        raise NotImplementedError

    def extract_kpis(self, response,
                     criterion_dict: dict = types.MappingProxyType({})
                     ) -> tuple:
        """Give no KPIs, unless the class has its own (LLFR-00363).

        Inputs:
            response: what get_response gave.
            criterion_dict: the Criterion of each KPI with criteria, whose
                margins are those of the diamonds (HLFR-00238).
        Outputs: tuples (name with its unit, value).
        """
        return ()

    def plot(self, figure, response_list: list, siso_name_str: str,
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
        """Make the plot of all the linear models (LLFR-00355).

        Inputs:
            figure: an empty matplotlib Figure.
            response_list: the response of each linear model.
            siso_name_str: the name of the SISO system.
            result_list: the result of each linear model, or an empty
                list for an analysis without criteria (HLFR-00195).
            criterion_dict: the Criterion of each KPI with criteria, by
                its name, for the regions that the plot shows
                (HLFR-00233, HLFR-00235, HLFR-00236).
        Outputs: none.
        """
        raise NotImplementedError

    def vectors(self, response) -> dict:
        """Give the vectors of the analysis data (LLFR-00372).

        Inputs:
            response: what get_response gave.
        Outputs: a dict from the name of each vector to its samples.
        """
        return {}


class FrequencyAnalysis(Analysis):
    """An analysis of the frequency response."""

    kind_str = FREQUENCY_KIND_STR

    def get_frequency_response(self, system: LinearSystem
                               ) -> FrequencyResponse:
        """Get the frequency response (LLFR-00356).

        Inputs:
            system: the SISO system.
        Outputs: the response.
        """
        return system.frequency_response(self.minimum_rads,
                                         self.maximum_rads)

    get_response = get_frequency_response

    def extract_kpis(self, response: FrequencyResponse,
                     criterion_dict: dict = types.MappingProxyType({})
                     ) -> tuple:
        """Extract the lowest margins of a broken loop (LLFR-00364).

        Inputs:
            response, criterion_dict: see Analysis.
        Outputs: tuples (name with its unit, value).
        """
        gain_db, gain_rads = lowest_gain_margin(response)
        phase_deg, phase_rads = lowest_phase_margin(response)
        return (("gain margin (dB)", gain_db),
                ("gain margin frequency (rad/s)", gain_rads),
                ("phase margin (deg)", phase_deg),
                ("phase margin frequency (rad/s)", phase_rads),
                (DIAMOND_KPI_STR, diamond_crossing(
                    response, diamond_sizes(criterion_dict))))

    def vectors(self, response: FrequencyResponse) -> dict:
        """Give the three vectors of the response (LLFR-00372).

        Inputs:
            response: see Analysis.
        Outputs: the frequency in rad/s, the gain in dB and the phase in
            degrees.
        """
        return {"frequency": response.frequency_array,
                "gain": response.gain_array, "phase": response.phase_array}


class BodeAnalysis(FrequencyAnalysis):
    """The Bode analysis."""

    name_str = "Bode"

    def plot(self, figure, response_list: list, siso_name_str: str,
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
        """Make the Bode plot (LLFR-00375).

        Inputs:
            figure, response_list, siso_name_str, result_list,
                criterion_dict: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_bode(figure, response_list, siso_name_str,
                                 self.title("Bode Diagram"), result_list)


class NicholsAnalysis(FrequencyAnalysis):
    """The Nichols analysis."""

    name_str = "Nichols"

    def plot(self, figure, response_list: list, siso_name_str: str,
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
        """Make the Nichols plot (LLFR-00376, LLFR-00377).

        Inputs:
            figure, response_list, siso_name_str, result_list,
                criterion_dict: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_nichols(
            figure, response_list, siso_name_str,
            (DIAMOND_GAIN_DB, DIAMOND_PHASE_DEG), result_list,
            criterion_dict)


class TimeAnalysis(Analysis):
    """An analysis of a time response.

    Attributes:
        is_ramp_b: True when the input is a ramp, and False for a step.
    """

    kind_str = STEP_KIND_STR
    is_ramp_b = False

    def get_time_response(self, system: LinearSystem) -> TimeResponse:
        """Get the time response (LLFR-00356).

        Inputs:
            system: the SISO system.
        Outputs: the response.
        """
        return system.time_response(self.is_ramp_b)

    get_response = get_time_response

    def plot(self, figure, response_list: list, siso_name_str: str,
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
        """Make the plot over the time (LLFR-00381).

        Inputs:
            figure, response_list, siso_name_str, result_list,
                criterion_dict: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_time(figure, response_list, siso_name_str,
                                 self.is_ramp_b, result_list, criterion_dict)

    def vectors(self, response: TimeResponse) -> dict:
        """Give the two vectors of the response (LLFR-00372).

        Inputs:
            response: see Analysis.
        Outputs: the time in seconds and the value.
        """
        return {"time": response.time_array, "value": response.value_array}


class StepAnalysis(TimeAnalysis):
    """The step input analysis."""

    name_str = "Step input"

    def extract_kpis(self, response: TimeResponse,
                     criterion_dict: dict = types.MappingProxyType({})
                     ) -> tuple:
        """Extract the KPIs of the step (LLFR-00367, LLFR-00368,
        LLFR-00370, LLFR-00617).

        Inputs:
            response, criterion_dict: see Analysis.
        Outputs: tuples (name with its unit, value).
        """
        overshoot_f = undershoot_f = math.nan
        rise_time_s = math.nan
        final_f = response.system.final_value()
        # LLFR-00373: the samples of the data can be too far apart.
        time_array, value_array = response.time_array, response.value_array
        if math.isfinite(final_f):
            time_array, value_array = response.system.fine_step_response(
                float(time_array[-1]))
            # The input is 1, so at most one of the two isn't zero.
            excess_f = max(float(value_array.max()), final_f) - 1.0
            if abs(excess_f) < STEP_NOISE_F:
                excess_f = 0.0
            overshoot_f = 100.0 * max(excess_f, 0.0)
            undershoot_f = 100.0 * max(-excess_f, 0.0)
        size_f = np.abs(value_array).max()
        # A final value of zero has no 10% and 90%.
        if math.isfinite(final_f) and abs(final_f) > 1e-6 * size_f:
            share_array = value_array / final_f
            rise_time_s = (first_time(time_array, share_array, 0.9)
                           - first_time(time_array, share_array, 0.1))
        return (("overshoot (%)", overshoot_f),
                ("undershoot (%)", undershoot_f),
                ("rise time (s)", rise_time_s))


class RampAnalysis(TimeAnalysis):
    """The ramp input analysis, without KPIs (LLFR-00363)."""

    name_str = "Ramp input"
    kind_str = RAMP_KIND_STR
    is_ramp_b = True


class PolesMapAnalysis(Analysis):
    """The map of the poles (HLFR-00180).

    Attributes:
        has_zeros_b: True when the map shows the zeros too.
    """

    name_str = "Poles map"
    kind_str = MAP_KIND_STR
    has_zeros_b = False

    def get_poles_and_zeros(self, system: LinearSystem) -> PolesAndZeros:
        """Get the positions of the poles and zeros (LLFR-00356).

        Inputs:
            system: the SISO system.
        Outputs: the positions.
        """
        return PolesAndZeros(*(
            in_range(root_array, self.minimum_rads, self.maximum_rads)
            for root_array in (system.pole_array, system.zero_array)))

    get_response = get_poles_and_zeros

    def extract_kpis(self, response: PolesAndZeros,
                     criterion_dict: dict = types.MappingProxyType({})
                     ) -> tuple:
        """Extract the KPIs of the least damped pole (LLFR-00553).

        Inputs:
            response, criterion_dict: see Analysis.
        Outputs: tuples (name with its unit, value). They are NaN when
            the range has no pole (LLFR-00556).
        """
        pole = least_damped_pole(response.pole_array)
        position = damping_f = size_rads = double_s = math.nan
        if pole is not None:
            position = position_text(pole)
            size_rads = abs(pole)
            damping_f = -pole.real / size_rads + 0.0
            if pole.real > ZERO_LIMIT_RADS:
                # LLFR-00369: a stable pole has none.
                double_s = math.log(2.0) / pole.real
        return (("pole position", position),
                ("lowest damping", damping_f),
                ("lowest damping frequency (rad/s)", size_rads),
                ("lowest damping time to double (s)", double_s))

    def plot(self, figure, response_list: list, siso_name_str: str,
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
        """Make the map (LLFR-00379).

        Inputs:
            figure, response_list, siso_name_str, result_list,
                criterion_dict: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_map(
            figure, response_list, siso_name_str, self.has_zeros_b,
            self.title("Pole-Zero Map" if self.has_zeros_b else "Pole Map"),
            (self.minimum_rads, self.maximum_rads), result_list,
            criterion_dict)


class PoleZeroMapAnalysis(PolesMapAnalysis):
    """The map of the poles and zeros (HLFR-00180)."""

    name_str = "Pole-zero map"
    has_zeros_b = True


# LLFR-00355: the class of each name of the analysis panel.
ANALYSIS_CLASS_DICT = {
    analysis_class.name_str: analysis_class for analysis_class in (
        StepAnalysis, RampAnalysis, BodeAnalysis, NicholsAnalysis,
        PolesMapAnalysis, PoleZeroMapAnalysis)}


def create_analysis(definition: AnalysisDefinition) -> Analysis:
    """Create an analysis, original or custom (LLFR-00547).

    Inputs:
        definition: what it does.
    Outputs: an object of the class of its original analysis.
    """
    return ANALYSIS_CLASS_DICT[definition.original_name_str](
        definition.name_str if definition.is_custom() else "",
        definition.minimum_rads, definition.maximum_rads)


def position_text(pole: complex) -> str:
    """Write the position of a pole (LLFR-00555).

    Inputs:
        pole: the pole, in rad/s.
    Outputs: a text such as "-3 + 5j", or "-3" for a real pole.
    """
    # A part that is only rounding would look like a number.
    limit_f = 1e-9 * abs(pole)
    real_f, imaginary_f = (
        part_f if abs(part_f) > limit_f else 0.0
        for part_f in (pole.real, abs(pole.imag)))
    real_str = f"{real_f:.{POSITION_DIGITS_I}g}"
    if not imaginary_f:
        return real_str
    return f"{real_str} + {imaginary_f:.{POSITION_DIGITS_I}g}j"


def first_time(time_array, share_array, level_f: float) -> float:
    """Find when a response first reaches a level (LLFR-00368).

    Inputs:
        time_array: the times in seconds.
        share_array: the response, in shares of its final value.
        level_f: the share to reach.
    Outputs: the time in seconds between the samples, or NaN.
    """
    reached_array = np.nonzero(share_array >= level_f)[0]
    if not reached_array.size:
        return math.nan
    place_i = int(reached_array[0])
    if not place_i:
        return float(time_array[0])
    return float(np.interp(level_f, share_array[place_i - 1:place_i + 1],
                           time_array[place_i - 1:place_i + 1]))
