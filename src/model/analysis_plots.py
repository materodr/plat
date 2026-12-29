"""The plots of the analyses, drawn as MATLAB draws them (HLFR-00127).

They are pictures for the files of the execution, not part of the user
interface, so nothing here imports Qt (COR-00010).
"""

import io
import math
import threading

import numpy as np

from model.criteria import (
    ACCEPTABLE_STR, RESULT_TUPLE, SATISFACTORY_STR, UNACCEPTABLE_STR)

# The colors of the curves of MATLAB, in their order.
CURVE_COLOR_TUPLE = ("#1171BE", "#DD5400", "#EDB120", "#8516D1", "#3BAA32",
                     "#2FBEEF", "#D1048B")
# HLFR-00194, LLFR-00637: a yellow that is seen on white.
RESULT_COLOR_DICT = {SATISFACTORY_STR: "#2E9E3F", ACCEPTABLE_STR: "#E0A800",
                     UNACCEPTABLE_STR: "#D62728"}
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
FIGURE_SIZE_TUPLE = (8.0, 6.0)
RESOLUTION_I = 150
# LLFR-00376: the gains that the Nichols plot shows, in dB.
NICHOLS_GAIN_DB = 40.0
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


def curve_style(place_i: int, result_list: list, order_f: float) -> dict:
    """Choose the color of a curve and what it covers (HLFR-00195).

    Inputs:
        place_i: its place among the curves.
        result_list: the result of each curve, or an empty list.
        order_f: the drawing order of the curves without a result.
    Outputs: the options of matplotlib. Without a result, the color is
        that of MATLAB (LLFR-00622).
    """
    result_str = result_list[place_i] if result_list else ""
    if not result_str:
        return {"color": CURVE_COLOR_TUPLE[place_i % len(CURVE_COLOR_TUPLE)],
                "zorder": order_f}
    # LLFR-00621: the worst curves are drawn over the others.
    return {"color": RESULT_COLOR_DICT[result_str],
            "zorder": order_f + 0.1 * (1 + RESULT_TUPLE.index(result_str))}


def write_titles(figure, title_str: str, name_str: str) -> None:
    """Write the title and the SISO system above a plot (LLFR-00375).

    Inputs:
        figure: the matplotlib Figure.
        title_str: the title.
        name_str: the name of the SISO system.
    Outputs: none.
    """
    axes = figure.axes[0]
    axes.set_title(title_str, pad=20, parse_math=False)
    axes.annotate(name_str, (0.5, 1.0), (0, 5), xycoords="axes fraction",
                  textcoords="offset points", ha="center", va="bottom",
                  fontsize=9, parse_math=False)


def draw_bode(figure, response_list: list, name_str: str,
              title_str: str = "Bode Diagram",
              result_list: list = ()) -> None:
    """Draw the gain above the phase (LLFR-00375).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a FrequencyResponse for each linear model.
        name_str: the name of the SISO system.
        title_str: the title (LLFR-00550).
        result_list: see curve_style.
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
    write_titles(figure, title_str, name_str)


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


def draw_nichols(figure, response_list: list, name_str: str,
                 diamond_tuple: tuple, result_list: list = ()) -> None:
    """Draw the gain over the phase (LLFR-00376).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a FrequencyResponse for each linear model.
        name_str: the name of the SISO system.
        diamond_tuple: the height in dB and the width in degrees of the
            safe margins diamond, from its center.
        result_list: see curve_style.
    Outputs: none.
    """
    from matplotlib.ticker import MultipleLocator
    axes = figure.subplots()
    shown_list = [np.array([-180.0])]
    for place_i, response in enumerate(response_list):
        axes.plot(response.phase_array, response.gain_array,
                  **curve_style(place_i, result_list, 3.0))
        shown_list.append(response.phase_array[
            np.abs(response.gain_array) <= NICHOLS_GAIN_DB])
    shown_array = np.concatenate(shown_list)
    # The sides go 45 deg beyond the critical point at least.
    low_deg = 90.0 * math.floor((shown_array.min() - 45.0) / 90.0)
    high_deg = 90.0 * math.ceil((shown_array.max() + 45.0) / 90.0)
    axes.set_xlim(low_deg, high_deg)
    axes.set_ylim(-NICHOLS_GAIN_DB, NICHOLS_GAIN_DB)
    axes.xaxis.set_major_locator(MultipleLocator(
        max(45.0, phase_step(high_deg - low_deg))))
    axes.yaxis.set_major_locator(MultipleLocator(10.0))
    first_i = math.floor((low_deg + 180.0) / 360.0)
    last_i = math.ceil((high_deg + 180.0) / 360.0)
    for turn_i in range(first_i, last_i + 1):
        center_deg = -180.0 + 360.0 * turn_i
        draw_nichols_grid(axes, center_deg)
        axes.plot(center_deg, 0.0, "+", color=CRITICAL_COLOR_STR,
                  markersize=9, markeredgewidth=1.4, zorder=5)
        # LLFR-00377: its corners are on the axes of the point.
        gain_db, phase_deg = diamond_tuple
        axes.plot(center_deg + phase_deg * np.array([-1, 0, 1, 0, -1]),
                  gain_db * np.array([0, 1, 0, -1, 0]),
                  color=DIAMOND_COLOR_STR, linewidth=1.3, zorder=4)
    axes.set_xlabel("Open-Loop Phase (deg)")
    axes.set_ylabel("Open-Loop Gain (dB)")
    write_titles(figure, "Nichols Chart", name_str)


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


def draw_time(figure, response_list: list, name_str: str,
              is_ramp_b: bool, result_list: list = ()) -> None:
    """Draw time responses (LLFR-00381).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a TimeResponse for each linear model.
        name_str: the name of the SISO system.
        is_ramp_b: True for a ramp, whose input is shown.
        result_list: see curve_style.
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
    axes.grid(True, color=GRID_COLOR_STR, linewidth=0.7)
    axes.set_axisbelow(True)
    axes.set_xlabel("Time (seconds)")
    axes.set_ylabel("Amplitude")
    write_titles(figure, "Ramp Response" if is_ramp_b else "Step Response",
                 name_str)


def draw_map(figure, response_list: list, name_str: str,
             has_zeros_b: bool, title_str: str,
             maximum_rads: float = math.inf,
             result_list: list = ()) -> None:
    """Draw the poles and the zeros (LLFR-00379).

    Inputs:
        figure: the empty matplotlib Figure.
        response_list: a PolesAndZeros for each linear model.
        name_str: the name of the SISO system.
        has_zeros_b: True to show the zeros too.
        title_str: the title (LLFR-00550).
        maximum_rads: the largest frequency considered.
        result_list: see curve_style.
    Outputs: none.
    """
    from matplotlib.ticker import AutoMinorLocator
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
    draw_map_grid(axes)
    for draw_line in (axes.axhline, axes.axvline):
        draw_line(0.0, color="#404040", linewidth=0.7,
                  linestyle=(0, (6, 3, 1, 3)), zorder=2)
    axes.set_xlabel("Real Axis (seconds$^{-1}$)")
    axes.set_ylabel("Imaginary Axis (seconds$^{-1}$)")
    write_titles(figure, title_str, name_str)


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
