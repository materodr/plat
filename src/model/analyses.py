"""One class for each analysis of a SISO system (HLFR-00121).

Every class has a method that gets its response, extract_kpis and plot.
The first one has the same name in all the analyses that need the same
kind of response. This module has no user interface code (COR-00009).
"""

import math

import numpy as np

from model import analysis_plots
from model.linear_system import (
    ZERO_LIMIT_RADS, FrequencyResponse, LinearSystem, PolesAndZeros,
    TimeResponse, enters_diamond, lowest_gain_margin, lowest_phase_margin)

# HLFR-00126: the corners of the safe margins diamond.
DIAMOND_GAIN_DB = 6.0
DIAMOND_PHASE_DEG = 45.0
FREQUENCY_KIND_STR = "frequency"
STEP_KIND_STR = "step"
RAMP_KIND_STR = "ramp"
MAP_KIND_STR = "poles and zeros"


class Analysis:
    """What all the analyses share.

    Attributes:
        name_str: the name of the analysis, as the analysis panel shows it.
        kind_str: the kind of its response. Analyses with the same kind
            get the same response, so that it is computed once.
    """

    name_str = ""
    kind_str = ""

    def get_response(self, system: LinearSystem):
        """Get the response, of whatever kind it is (LLFR-00355).

        Inputs:
            system: the SISO system.
        Outputs: what the method of LLFR-00356 of the class gives.
        """
        raise NotImplementedError

    def extract_kpis(self, response) -> tuple:
        """Give no KPIs, unless the class has its own (LLFR-00363).

        Inputs:
            response: what get_response gave.
        Outputs: tuples (name with its unit, value).
        """
        return ()

    def plot(self, figure, response_list: list, siso_name_str: str
             ) -> None:
        """Make the plot of all the linear models (LLFR-00355).

        Inputs:
            figure: an empty matplotlib Figure.
            response_list: the response of each linear model.
            siso_name_str: the name of the SISO system.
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
        return system.frequency_response()

    get_response = get_frequency_response

    def extract_kpis(self, response: FrequencyResponse) -> tuple:
        """Extract the lowest margins of a broken loop (LLFR-00364).

        Inputs:
            response: see Analysis.
        Outputs: tuples (name with its unit, value).
        """
        gain_db, gain_rads = lowest_gain_margin(response)
        phase_deg, phase_rads = lowest_phase_margin(response)
        return (("gain margin (dB)", gain_db),
                ("gain margin frequency (rad/s)", gain_rads),
                ("phase margin (deg)", phase_deg),
                ("phase margin frequency (rad/s)", phase_rads),
                ("inside the diamond", float(enters_diamond(
                    response, DIAMOND_GAIN_DB, DIAMOND_PHASE_DEG))))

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

    def plot(self, figure, response_list: list, siso_name_str: str
             ) -> None:
        """Make the Bode plot (LLFR-00375).

        Inputs:
            figure, response_list, siso_name_str: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_bode(figure, response_list, siso_name_str)


class NicholsAnalysis(FrequencyAnalysis):
    """The Nichols analysis."""

    name_str = "Nichols"

    def plot(self, figure, response_list: list, siso_name_str: str
             ) -> None:
        """Make the Nichols plot (LLFR-00376, LLFR-00377).

        Inputs:
            figure, response_list, siso_name_str: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_nichols(
            figure, response_list, siso_name_str,
            (DIAMOND_GAIN_DB, DIAMOND_PHASE_DEG))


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

    def plot(self, figure, response_list: list, siso_name_str: str
             ) -> None:
        """Make the plot over the time (LLFR-00381).

        Inputs:
            figure, response_list, siso_name_str: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_time(figure, response_list, siso_name_str,
                                 self.is_ramp_b)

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

    def extract_kpis(self, response: TimeResponse) -> tuple:
        """Extract the KPIs of the step (LLFR-00367 to LLFR-00370).

        Inputs:
            response: see Analysis.
        Outputs: tuples (name with its unit, value).
        """
        overshoot_f = rise_time_s = time_to_double_s = math.nan
        final_f = response.system.final_value()
        # LLFR-00373: the samples of the data can be too far apart.
        time_array, value_array = response.time_array, response.value_array
        if math.isfinite(final_f):
            time_array, value_array = response.system.fine_step_response(
                float(time_array[-1]))
        size_f = np.abs(value_array).max()
        # A final value of zero has no percentages.
        if math.isfinite(final_f) and abs(final_f) > 1e-6 * size_f:
            share_array = value_array / final_f
            overshoot_f = 100.0 * max(float(share_array.max()) - 1.0, 0.0)
            rise_time_s = (first_time(time_array, share_array, 0.9)
                           - first_time(time_array, share_array, 0.1))
        growth_f = float(response.system.pole_array.real.max(initial=0.0))
        if growth_f > ZERO_LIMIT_RADS:
            time_to_double_s = math.log(2.0) / growth_f
        return (("overshoot (%)", overshoot_f),
                ("time to double (s)", time_to_double_s),
                ("rise time (s)", rise_time_s))


class RampAnalysis(TimeAnalysis):
    """The ramp input analysis, without KPIs (LLFR-00363)."""

    name_str = "Ramp input"
    kind_str = RAMP_KIND_STR
    is_ramp_b = True


class PolesMapAnalysis(Analysis):
    """The map of the poles, without KPIs (LLFR-00363).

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
        return PolesAndZeros(system.pole_array, system.zero_array)

    get_response = get_poles_and_zeros

    def plot(self, figure, response_list: list, siso_name_str: str
             ) -> None:
        """Make the map (LLFR-00379).

        Inputs:
            figure, response_list, siso_name_str: see Analysis.
        Outputs: none.
        """
        analysis_plots.draw_map(figure, response_list, siso_name_str,
                                self.has_zeros_b)


class PoleZeroMapAnalysis(PolesMapAnalysis):
    """The map of the poles and zeros, without KPIs (LLFR-00363)."""

    name_str = "Pole-zero map"
    has_zeros_b = True


# LLFR-00355: the class of each name of the analysis panel.
ANALYSIS_CLASS_DICT = {
    analysis_class.name_str: analysis_class for analysis_class in (
        StepAnalysis, RampAnalysis, BodeAnalysis, NicholsAnalysis,
        PolesMapAnalysis, PoleZeroMapAnalysis)}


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
