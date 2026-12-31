"""The plots of the analyses, drawn as MATLAB draws them (HLFR-00127).

They are pictures for the files of the execution, not part of the user
interface, so nothing here imports Qt (COR-00010).
"""

import io
import math
import threading
import types

import numpy as np

from model.criteria import (
    ACCEPTABLE_STR, DAMPING_STR, MARGIN_TUPLE, OVERSHOOT_STR, RESULT_TUPLE,
    SATISFACTORY_STR, UNACCEPTABLE_STR, UNDERSHOOT_STR, diamond_sizes,
    result_ranges)

# HLFR-00232, LLFR-00622: the first color of the curves of MATLAB.
CURVE_COLOR_STR = "#1171BE"
# HLFR-00194, LLFR-00637: a yellow that is seen on white.
RESULT_COLOR_DICT = {SATISFACTORY_STR: "#2E9E3F", ACCEPTABLE_STR: "#E0A800",
                     UNACCEPTABLE_STR: "#D62728"}
# HLFR-00235, HLFR-00236: light, so that the curves are seen over them.
REGION_COLOR_DICT = {SATISFACTORY_STR: "#E3F4E1", ACCEPTABLE_STR: "#FFF6CF",
                     UNACCEPTABLE_STR: "#FBE0DE"}
# LLFR-00798: those of the tables of the introduction.
VALUE_COLOR_DICT = {SATISFACTORY_STR: "#D5EDCB", ACCEPTABLE_STR: "#FFF2B8",
                    UNACCEPTABLE_STR: "#FFCFC9"}
# In points: the height of the line of criteria above a plot, its largest
# width and the space at each side of a value in its color.
CRITERIA_HEIGHT_PT_F = 8.0
CRITERIA_WIDTH_PT_F = 620.0
CRITERION_MARGIN_PT_F = 4.0
# LLFR-00885: how much higher the line is above a specification.
SPECIFICATION_HEIGHT_PT_F = 15.0
UNSTABLE_STR = "unstable"
# HLFR-00233, HLFR-00237: the line and the inside of the two diamonds.
OUTER_COLOR_TUPLE = ("#F28C00", "#FFE9C7")
INNER_COLOR_TUPLE = ("#D62728", "#FBE0DE")
# The regions are behind the lines of the charts.
REGION_ORDER_F = 0.5
RANGE_COLOR_STR = "#9A9A9A"
GRID_COLOR_STR = "#D9D9D9"
CHART_COLOR_STR = "#C8C8C8"
CHART_TEXT_COLOR_STR = "#8C8C8C"
INPUT_COLOR_STR = "#A0A0A0"
CRITICAL_COLOR_STR = "#FF3B30"
DIAMOND_COLOR_STR = "#C00000"
# The style of matplotlib is one for the whole app.
STYLE_LOCK = threading.Lock()
STYLE_DICT = {
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 10, "axes.linewidth": 0.7, "axes.titlesize": 11,
    "axes.titleweight": "bold", "axes.unicode_minus": False,
    "lines.linewidth": 1.0, "xtick.direction": "in",
    "ytick.direction": "in", "xtick.top": True, "ytick.right": True}
# LLFR-00744: the width and the height, in inches.
FIGURE_SIZE_TUPLE = (9.625, 6.25)
RESOLUTION_I = 150
# LLFR-00376: the gains that the Nichols plot shows, in dB.
NICHOLS_GAIN_DB = 40.0
# HLFR-00234: the phases that it shows, in degrees.
NICHOLS_PHASE_TUPLE = (-360.0, 0.0)
CRITICAL_PHASE_DEG = -180.0
# LLFR-00743: the highest amplitude that a step input plot shows only
# because of its regions.
REGION_AMPLITUDE_F = 1.5
CLOSED_GAIN_TUPLE = (6, 3, 1, 0.5, 0.25, 0, -1, -3, -6, -12, -20, -40)
CLOSED_PHASE_TUPLE = (1, 5, 10, 20, 30, 60, 90, 120, 150, 180)


def plot_bytes(draw) -> bytes:
    """Draw a plot as a PNG file (LLFR-00374).

    Inputs:
        draw: a function that receives the empty matplotlib Figure.
    Outputs: the content of the file.
    """
    # LLFR-00734: not needed to open the app.
    import matplotlib
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure
    buffer = io.BytesIO()
    with STYLE_LOCK, matplotlib.rc_context(STYLE_DICT):
        figure = Figure(figsize=FIGURE_SIZE_TUPLE, dpi=RESOLUTION_I,
                        facecolor="white", layout="constrained")
        FigureCanvasAgg(figure)
        draw(figure)
        figure.savefig(buffer, format="png")
    return buffer.getvalue()


def draw_with_header(figure, draw, criterion_dict: dict,
                     specification_str: str) -> None:
    """Draw a plot and what is above it (HLFR-00254, HLFR-00268).

    Inputs:
        figure: the empty matplotlib Figure.
        draw: a function that receives the figure and draws the plot.
        criterion_dict: the Criterion of each KPI, none of them skipped.
        specification_str: what the user specified for a custom analysis,
            or "" (LLFR-00884).
    Outputs: none.
    """
    draw(figure)
    axes = figure.axes[0]
    height_f = CRITERIA_HEIGHT_PT_F
    if specification_str:
        # LLFR-00885: between the line of the criteria and the plot.
        axes.annotate(specification_str, (0.5, 1.0), (0.0, height_f),
                      xycoords="axes fraction", textcoords="offset points",
                      ha="center", va="baseline", fontsize=8,
                      annotation_clip=False)
        height_f += SPECIFICATION_HEIGHT_PT_F
    write_criteria(axes, criterion_dict, height_f)


def curve_style(place_i: int, result_list: list, order_f: float) -> dict:
    """Choose the color of a curve and what it covers (HLFR-00195).

    Inputs:
        place_i: its place among the curves.
        result_list: the result of each curve, or an empty list.
        order_f: the drawing order of the curves without a result.
    Outputs: the options of matplotlib. Without a result, the curve is
        blue (HLFR-00232).
    """
    result_str = result_list[place_i] if result_list else ""
    if not result_str:
        return {"color": CURVE_COLOR_STR, "zorder": order_f}
    # LLFR-00621: the worst curves are drawn over the others.
    return {"color": RESULT_COLOR_DICT[result_str],
            "zorder": order_f + 0.1 * (1 + RESULT_TUPLE.index(result_str))}


def write_criteria(axes, criterion_dict: dict,
                   height_f: float = CRITERIA_HEIGHT_PT_F) -> None:
    """Write the criteria in one line above a plot (LLFR-00797, LLFR-00798).

    Inputs:
        axes: the axes below the line.
        criterion_dict: the Criterion of each KPI, none of them skipped.
        height_f: how far above the axes the line is, in points.
    Outputs: none. Nothing is written without criteria (LLFR-00799).
    """
    if not criterion_dict:
        return
    from matplotlib.patches import Rectangle
    from matplotlib.transforms import Affine2D, ScaledTranslation
    figure = axes.figure
    # The positions are in points, from the middle of the top of the axes.
    transform = (Affine2D().scale(1 / 72) + figure.dpi_scale_trans
                 + ScaledTranslation(0.5, 1.0, axes.transAxes))
    # Each part of the line, its result or "", and the space after it.
    line_list = []
    for criterion in criterion_dict.values():
        range_dict = {result_str: text_str for result_str, text_str
                      in result_ranges(criterion).items() if text_str}
        # LLFR-00814: the regions of a map are those of any damping.
        kpi_str = ("damping" if criterion.kpi_str == DAMPING_STR
                   else criterion.kpi_str)
        line_list += [(kpi_str, "", 4.0), *(
            (text_str, result_str, 2.0)
            for result_str, text_str in range_dict.items()), (",", "", 6.0)]
    if any(kpi_str in criterion_dict for kpi_str in MARGIN_TUPLE):
        # LLFR-00886, LLFR-00887: good margins don't make it green.
        line_list.append((UNSTABLE_STR, UNACCEPTABLE_STR, 0.0))
    else:
        # The last comma separates nothing.
        line_list.pop()
    part_list = [
        (axes.text(0.0, height_f, text_str, ha="center",
                   va="baseline", fontsize=8, parse_math=False,
                   transform=transform), result_str, space_f)
        for text_str, result_str, space_f in line_list]
    width_list = [
        text.get_window_extent().width * 72 / figure.dpi
        + (2 * CRITERION_MARGIN_PT_F if result_str else 0.0)
        for text, result_str, _ in part_list]
    line_f = sum(width_list) + sum(space_f for *_, space_f in part_list[:-1])
    # LLFR-00812: the letters and the spaces get smaller together.
    scale_f = min(1.0, CRITERIA_WIDTH_PT_F / line_f)
    left_f = -line_f * scale_f / 2
    for (text, result_str, space_f), width_f in zip(part_list, width_list):
        text.set_fontsize(text.get_fontsize() * scale_f)
        width_f *= scale_f
        text.set_x(left_f + width_f / 2)
        if result_str:
            axes.add_patch(Rectangle(
                (left_f, height_f - 3.5 * scale_f), width_f,
                13.0 * scale_f, transform=transform, clip_on=False,
                linewidth=0, facecolor=VALUE_COLOR_DICT[result_str]))
        left_f += width_f + space_f * scale_f


def draw_bode(figure, response_list: list, result_list: list = (),
              criterion_dict: dict = types.MappingProxyType({})) -> None:
    """Draw the gain above the phase (LLFR-00375).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a FrequencyResponse for each linear model.
        result_list: see curve_style.
        criterion_dict: the Criterion of each KPI with criteria.
    Outputs: none.
    """
    from matplotlib.ticker import LogLocator, MultipleLocator
    gain_axes, phase_axes = figure.subplots(2, 1, sharex=True)
    for place_i, response in enumerate(response_list):
        for axes, value_array in ((gain_axes, response.gain_array),
                                  (phase_axes, response.phase_array)):
            axes.semilogx(response.frequency_array, value_array,
                          **curve_style(place_i, result_list, 2.0))
    for axes in (gain_axes, phase_axes):
        axes.xaxis.set_minor_locator(LogLocator(
            subs=tuple(range(2, 10)), numticks=100))
        axes.grid(True, which="major", color=GRID_COLOR_STR, linewidth=0.7)
        axes.grid(True, which="minor", axis="x", color=GRID_COLOR_STR,
                  linewidth=0.6, linestyle=(0, (3, 4)))
        axes.set_axisbelow(True)
    gain_axes.set_xlim(
        min(response.frequency_array[0] for response in response_list),
        max(response.frequency_array[-1] for response in response_list))
    low_deg, high_deg = phase_axes.get_ylim()
    phase_axes.yaxis.set_major_locator(MultipleLocator(
        phase_step(high_deg - low_deg)))
    gain_axes.set_ylabel("Magnitude (dB)")
    phase_axes.set_ylabel("Phase (deg)")
    phase_axes.set_xlabel("Frequency (rad/s)")


def phase_step(span_deg: float) -> float:
    """Choose the distance between the marks of a phase (LLFR-00375).

    Inputs:
        span_deg: how much the axis shows.
    Outputs: the distance in degrees.
    """
    for step_deg in (5.0, 15.0, 30.0, 45.0, 90.0, 180.0, 360.0):
        if span_deg / step_deg <= 7:
            return step_deg
    return 360.0 * math.ceil(span_deg / 360.0 / 7.0)


def draw_nichols(figure, response_list: list, diamond_tuple: tuple,
                 result_list: list = (),
                 criterion_dict: dict = types.MappingProxyType({})) -> None:
    """Draw the gain over the phase (HLFR-00234, LLFR-00376).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a FrequencyResponse for each linear model.
        diamond_tuple: the height in dB and the width in degrees of the
            safe margins diamond, from its center.
        result_list: see curve_style.
        criterion_dict: the Criterion of each KPI with criteria.
    Outputs: none.
    """
    from matplotlib.ticker import MultipleLocator
    axes = figure.subplots()
    for place_i, response in enumerate(response_list):
        axes.plot(*wrapped_curve(response.phase_array, response.gain_array),
                  **curve_style(place_i, result_list, 3.0))
    axes.set_xlim(*NICHOLS_PHASE_TUPLE)
    axes.set_ylim(-NICHOLS_GAIN_DB, NICHOLS_GAIN_DB)
    axes.xaxis.set_major_locator(MultipleLocator(45.0))
    axes.yaxis.set_major_locator(MultipleLocator(10.0))
    draw_nichols_grid(axes, CRITICAL_PHASE_DEG)
    axes.plot(CRITICAL_PHASE_DEG, 0.0, "+", color=CRITICAL_COLOR_STR,
              markersize=9, markeredgewidth=1.4, zorder=5)
    size_tuple = diamond_sizes(criterion_dict)
    if size_tuple:
        # LLFR-00737: the red diamond is over the orange one.
        draw_diamond(axes, size_tuple[0], *OUTER_COLOR_TUPLE)
        draw_diamond(axes, size_tuple[1], *INNER_COLOR_TUPLE)
    else:
        # LLFR-00377: without the criteria of both margins.
        draw_diamond(axes, diamond_tuple, DIAMOND_COLOR_STR)
    axes.set_xlabel("Open-Loop Phase (deg)")
    axes.set_ylabel("Open-Loop Gain (dB)")


def wrapped_curve(phase_array, gain_array) -> tuple:
    """Bring a curve into the phases of the Nichols plot (HLFR-00234).

    Inputs:
        phase_array: the phases in degrees, without jumps of 360.
        gain_array: the gains in dB.
    Outputs: the phases and the gains to draw. Where the curve leaves one
        side, it has a gap and goes on at the other side (LLFR-00738).
    """
    turn_array = np.ceil(phase_array / 360.0)
    place_array = np.flatnonzero(np.diff(turn_array)) + 1
    before_array = turn_array[place_array - 1]
    after_array = turn_array[place_array]
    # The phase of the side, and the gain that the curve has there.
    side_array = 360.0 * np.minimum(before_array, after_array)
    start_array = phase_array[place_array - 1]
    share_array = (side_array - start_array) / (
        phase_array[place_array] - start_array)
    side_gain_array = gain_array[place_array - 1] + share_array * (
        gain_array[place_array] - gain_array[place_array - 1])
    gap_array = np.full(place_array.size, np.nan)
    triple_array = np.repeat(place_array, 3)
    return (np.insert(phase_array - 360.0 * turn_array, triple_array,
                      np.column_stack([
                          side_array - 360.0 * before_array, gap_array,
                          side_array - 360.0 * after_array]).ravel()),
            np.insert(gain_array, triple_array, np.column_stack([
                side_gain_array, gap_array, side_gain_array]).ravel()))


def draw_diamond(axes, size_tuple: tuple, line_color_str: str,
                 inside_color_str: str = "") -> None:
    """Draw a diamond around the critical point (LLFR-00737).

    Inputs:
        axes: the matplotlib Axes.
        size_tuple: its height in dB and its width in degrees, from its
            center.
        line_color_str: the color of its sides.
        inside_color_str: the color of its inside, or "" for none.
    Outputs: none.
    """
    gain_db, phase_deg = size_tuple
    # LLFR-00377: its corners are on the axes of the point.
    phase_array = CRITICAL_PHASE_DEG + phase_deg * np.array(
        [-1, 0, 1, 0, -1])
    corner_array = gain_db * np.array([0, 1, 0, -1, 0])
    if inside_color_str:
        axes.fill(phase_array, corner_array, color=inside_color_str,
                  linewidth=0, zorder=REGION_ORDER_F)
    axes.plot(phase_array, corner_array, color=line_color_str,
              linewidth=1.5, zorder=4)


def draw_nichols_grid(axes, center_deg: float) -> None:
    """Draw the closed loop lines around a critical point (LLFR-00378).

    Inputs:
        axes: the matplotlib Axes, with its limits.
        center_deg: the phase of the critical point.
    Outputs: none.
    """
    # Denser near the critical point, where the lines turn fast.
    angle_array = np.pi * np.linspace(-1.0, 1.0, 1601) ** 5
    angle_array = np.unique(np.concatenate(
        [angle_array, np.linspace(-np.pi, np.pi, 721)]))[1:-1]
    for level_f in CLOSED_GAIN_TUPLE:
        closed_array = 10.0 ** (level_f / 20.0) * np.exp(1j * angle_array)
        draw_closed_line(axes, closed_array, center_deg)
        if level_f <= 0:
            place_deg = axes.get_xlim()[1]
            value = 10.0 ** (level_f / 20.0)
            # At the right side the open loop has this gain.
            phase_rad = math.radians(place_deg - center_deg - 180.0)
            gain_f = open_gain(value, phase_rad)
            if (abs(place_deg - center_deg) <= 180.0 and gain_f
                    and abs(20 * math.log10(gain_f)) < NICHOLS_GAIN_DB - 1):
                axes.annotate(
                    f"{level_f} dB", (place_deg, 20 * math.log10(gain_f)),
                    (-3, 1), textcoords="offset points", ha="right",
                    va="bottom", fontsize=7, color=CHART_TEXT_COLOR_STR)
    # Denser near 1, where the open loop has the highest gains.
    size_array = 10.0 ** (4.0 * np.linspace(-1.0, 1.0, 1201) ** 5)
    for phase_i in CLOSED_PHASE_TUPLE:
        for sign_i in (-1, 1):
            draw_closed_line(axes, size_array * np.exp(
                1j * math.radians(sign_i * phase_i)), center_deg)


def open_gain(closed_f: float, phase_rad: float) -> float:
    """Find the open loop gain of a closed loop gain (LLFR-00378).

    Inputs:
        closed_f: the closed loop gain, at most 1.
        phase_rad: the phase of the open loop.
    Outputs: the lowest gain of the open loop, or 0.0 without one.
    """
    # |L / (1 + L)| = M gives a quadratic equation of the gain of L.
    square_f = closed_f ** 2
    root_array = np.roots([1.0 - square_f, -2.0 * square_f * math.cos(
        phase_rad), -square_f])
    good_list = [float(root.real) for root in np.atleast_1d(root_array)
                 if abs(root.imag) < 1e-9 and root.real > 0]
    return min(good_list, default=0.0)


def draw_closed_line(axes, closed_array, center_deg: float) -> None:
    """Draw closed loop values as open loop ones (LLFR-00378).

    Inputs:
        axes: the matplotlib Axes.
        closed_array: the complex values of a line of the chart.
        center_deg: the phase of the critical point.
    Outputs: none.
    """
    with np.errstate(divide="ignore", invalid="ignore"):
        open_array = closed_array / (1.0 - closed_array)
        gain_array = 20.0 * np.log10(np.abs(open_array))
    # From 0 to 360, so that the critical point is in the middle.
    phase_array = np.mod(np.degrees(np.angle(open_array)), 360.0)
    far_array = np.greater(np.abs(np.diff(
        phase_array, prepend=phase_array[0])), 90.0)
    gain_array = np.where(far_array, np.nan, gain_array)
    axes.plot(phase_array + center_deg - 180.0, gain_array,
              color=CHART_COLOR_STR, linewidth=0.5, zorder=1)


def draw_time(figure, response_list: list, is_ramp_b: bool,
              result_list: list = (),
              criterion_dict: dict = types.MappingProxyType({})) -> None:
    """Draw time responses (LLFR-00381).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a TimeResponse for each linear model.
        is_ramp_b: True for a ramp, whose input is shown.
        result_list: see curve_style.
        criterion_dict: the Criterion of each KPI with criteria.
    Outputs: none.
    """
    axes = figure.subplots()
    # An unstable system would hide the others if it went on.
    end_s = min((response.time_array[-1] for response in response_list
                 if response.system.is_unstable()), default=max(
                     response.time_array[-1] for response in response_list))
    if is_ramp_b:
        axes.plot([0.0, end_s], [0.0, end_s], color=INPUT_COLOR_STR,
                  zorder=2)
    for place_i, response in enumerate(response_list):
        if response.time_array[-1] < end_s:
            response = response.system.time_response(is_ramp_b, end_s)
        axes.plot(response.time_array, response.value_array,
                  **curve_style(place_i, result_list, 3.0))
        final_f = math.nan if is_ramp_b else response.system.final_value()
        if math.isfinite(final_f):
            axes.axhline(final_f, color="#404040", linewidth=0.6,
                         linestyle=(0, (6, 3, 1, 3)), zorder=2)
    axes.set_xlim(0.0, end_s)
    draw_step_regions(axes, criterion_dict)
    axes.grid(True, color=GRID_COLOR_STR, linewidth=0.7)
    axes.set_axisbelow(True)
    axes.set_xlabel("Time (seconds)")
    axes.set_ylabel("Amplitude")


def draw_step_regions(axes, criterion_dict: dict) -> None:
    """Paint where a step is good or bad (HLFR-00236, LLFR-00741).

    Inputs:
        axes: the matplotlib Axes, with its curves.
        criterion_dict: the Criterion of each KPI with criteria.
    Outputs: none. A side without criteria stays white (LLFR-00742).
    """
    low_f, high_f = axes.get_ylim()
    if OVERSHOOT_STR in criterion_dict:
        # LLFR-00743: with some space above the start of the red.
        limit_f = criterion_dict[OVERSHOOT_STR].unacceptable_f / 100.0
        high_f = max(high_f, min(1.0 + 1.4 * limit_f, REGION_AMPLITUDE_F))
    axes.set_ylim(low_f, high_f)
    for kpi_str, sign_i, end_f in ((OVERSHOOT_STR, 1, high_f),
                                   (UNDERSHOOT_STR, -1, low_f)):
        if kpi_str not in criterion_dict or sign_i * (end_f - 1.0) <= 0:
            continue
        criterion = criterion_dict[kpi_str]
        # The input is 1, and the KPIs are in percent of it.
        level_list = [1.0, *(
            1.0 + sign_i * min(limit_f / 100.0, abs(end_f - 1.0))
            for limit_f in (criterion.satisfactory_f,
                            criterion.unacceptable_f)), end_f]
        for result_str, start_f, stop_f in zip(
                RESULT_TUPLE, level_list, level_list[1:]):
            if start_f != stop_f:
                axes.axhspan(start_f, stop_f, linewidth=0,
                             color=REGION_COLOR_DICT[result_str],
                             zorder=REGION_ORDER_F)


def draw_map(figure, response_list: list, has_zeros_b: bool,
             range_tuple: tuple = (0.0, math.inf),
             result_list: list = (),
             criterion_dict: dict = types.MappingProxyType({})) -> None:
    """Draw the poles and the zeros (LLFR-00379).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a PolesAndZeros for each linear model.
        has_zeros_b: True to show the zeros too.
        range_tuple: the smallest and the largest frequency considered,
            in rad/s.
        result_list: see curve_style.
        criterion_dict: the Criterion of each KPI with criteria.
    Outputs: none.
    """
    from matplotlib.ticker import AutoMinorLocator
    maximum_rads = range_tuple[1]
    axes = figure.subplots()
    point_list = [np.zeros(1, dtype=complex)]
    for place_i, response in enumerate(response_list):
        style_dict = curve_style(place_i, result_list, 4.0)
        point_list.append(response.pole_array)
        axes.plot(response.pole_array.real, response.pole_array.imag, "x",
                  markersize=6, **style_dict)
        if has_zeros_b:
            point_list.append(response.zero_array)
            axes.plot(response.zero_array.real, response.zero_array.imag,
                      "o", markersize=6, markerfacecolor="none",
                      **style_dict)
    if not any(array.size for array in point_list[1:]):
        # LLFR-00557: an empty map shows where the poles would be.
        point_list.append(np.array([-1.0 + 1.0j]))
        axes.text(0.5, 0.5, "Nothing in this frequency range",
                  transform=axes.transAxes, ha="center", va="center",
                  color=CHART_TEXT_COLOR_STR, backgroundcolor="white")
    point_array = np.concatenate(point_list)
    width_f = max(np.ptp(point_array.real), 1e-3)
    height_f = max(np.abs(point_array.imag).max(), width_f / 4)
    if maximum_rads < math.inf:
        # LLFR-00658: rad/s and 1/s are the same numbers. The space lets a
        # pole at the limit be seen whole.
        limit_f = 1.05 * maximum_rads
        axes.set_xlim(-limit_f, max(
            0.12 * maximum_rads,
            point_array.real.max() + 0.05 * maximum_rads))
        axes.set_ylim(-limit_f, limit_f)
    else:
        # LLFR-00659: the axes fit the poles and zeros.
        axes.set_xlim(point_array.real.min() - 0.12 * width_f,
                      point_array.real.max() + 0.12 * width_f)
        axes.set_ylim(-1.18 * height_f, 1.18 * height_f)
    axes.xaxis.set_minor_locator(AutoMinorLocator(1))
    if DAMPING_STR in criterion_dict:
        draw_damping_regions(axes, criterion_dict[DAMPING_STR], range_tuple)
    draw_map_grid(axes)
    for draw_line in (axes.axhline, axes.axvline):
        draw_line(0.0, color="#404040", linewidth=0.7,
                  linestyle=(0, (6, 3, 1, 3)), zorder=2)
    axes.set_xlabel("Real Axis (seconds$^{-1}$)")
    axes.set_ylabel("Imaginary Axis (seconds$^{-1}$)")


def draw_damping_regions(axes, criterion, range_tuple: tuple) -> None:
    """Paint where the damping is good or bad (HLFR-00235).

    Inputs:
        axes: the matplotlib Axes, with its limits.
        criterion: the Criterion of the damping.
        range_tuple: the smallest and the largest frequency, in rad/s.
    Outputs: none.
    """
    from matplotlib.patches import Wedge
    minimum_rads, maximum_rads = range_tuple
    # LLFR-00740: without a largest frequency, beyond the corners.
    radius_rads = min(maximum_rads, 1.1 * math.hypot(
        max(map(abs, axes.get_xlim())), max(map(abs, axes.get_ylim()))))
    if radius_rads <= minimum_rads:
        return
    # A pole has the damping cos(angle), from the negative real axis. It is
    # negative on the unstable side (LLFR-00739).
    angle_list = [0.0, *(
        math.degrees(math.acos(min(max(limit_f, -1.0), 1.0)))
        for limit_f in (criterion.satisfactory_f,
                        criterion.unacceptable_f)), 180.0]
    for result_str, start_deg, stop_deg in zip(
            RESULT_TUPLE, angle_list, angle_list[1:]):
        # The two halves of a region that reaches the axis are one wedge.
        if start_deg == 0.0:
            side_list = [(180.0 - stop_deg, 180.0 + stop_deg)]
        elif stop_deg == 180.0:
            side_list = [(start_deg - 180.0, 180.0 - start_deg)]
        else:
            side_list = [(180.0 - stop_deg, 180.0 - start_deg),
                         (180.0 + start_deg, 180.0 + stop_deg)]
        for side_tuple in side_list:
            if start_deg != stop_deg:
                axes.add_patch(Wedge(
                    (0.0, 0.0), radius_rads, *side_tuple,
                    width=radius_rads - minimum_rads, linewidth=0,
                    facecolor=REGION_COLOR_DICT[result_str],
                    zorder=REGION_ORDER_F))
    turn_array = np.linspace(0.0, 2.0 * math.pi, 361)
    for limit_rads in range_tuple:
        if 0.0 < limit_rads < math.inf:
            axes.plot(limit_rads * np.cos(turn_array),
                      limit_rads * np.sin(turn_array),
                      color=RANGE_COLOR_STR, linewidth=0.8, zorder=1.5)


def draw_map_grid(axes) -> None:
    """Draw the lines of damping and natural frequency (LLFR-00380).

    Inputs:
        axes: the matplotlib Axes, with its limits.
    Outputs: none. There are none when no stable side is shown.
    """
    left_f, top_f = axes.get_xlim()[0], axes.get_ylim()[1]
    if left_f >= 0:
        return
    text_dict = {"fontsize": 7, "color": CHART_TEXT_COLOR_STR,
                 "clip_on": True, "zorder": 1}
    # As in MATLAB, the lines end evenly spaced on the border.
    end_list = [(left_f, top_f * share_f) for share_f in
                (0.17, 0.34, 0.51, 0.68, 0.85)]
    end_list += [(left_f * share_f, top_f) for share_f in
                 (0.9, 0.7, 0.5, 0.33, 0.17)]
    for real_f, imaginary_f in end_list:
        damping_f = -real_f / math.hypot(real_f, imaginary_f)
        for sign_i in (-1, 1):
            axes.plot([0.0, real_f], [0.0, sign_i * imaginary_f],
                      color=CHART_COLOR_STR, linewidth=0.5, zorder=1)
            axes.text(real_f * 0.97, sign_i * imaginary_f * 0.95,
                      f"{damping_f:.3g}", ha="left", va="center",
                      **text_dict)
    angle_array = np.linspace(math.pi / 2, 3 * math.pi / 2, 181)
    for tick_f in axes.xaxis.get_major_locator().tick_values(left_f, 0.0):
        if left_f < tick_f < 0:
            axes.plot(-tick_f * np.cos(angle_array),
                      -tick_f * np.sin(angle_array),
                      color=CHART_COLOR_STR, linewidth=0.5, zorder=1)
            axes.text(tick_f, 0.02 * top_f, f"{-tick_f:g}", ha="right",
                      va="bottom", **text_dict)
