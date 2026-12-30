"""The mathematics of a SISO linear system: responses, poles and margins.

This module is pure Python and has no user interface code (COR-00009). It
only knows continuous systems without delays (LLFR-00352).
"""

import dataclasses
import functools
import math

import numpy as np
import scipy

# LLFR-00373: the number of samples of every response.
SAMPLE_COUNT_I = 2001
# A pole or a zero below this, in rad/s, is one at zero with rounding.
ZERO_LIMIT_RADS = 1e-6
# A zero this many times above the fastest pole is one at infinity.
INFINITE_ZERO_RATIO_F = 1e3
# How many frequencies are added around each pole and zero.
LOCAL_COUNT_I = 15
# How much of the biggest mode is still seen in a time response.
SMALL_SHARE_F = 0.002
UNSTABLE_GROWTH_F = 100.0
# How near its final value a response ends, as a share of its size.
SETTLED_SHARE_F = 0.01
# LLFR-00368: the time between two points of the KPIs is this share of
# 1 / |pole| of the fastest mode that is still seen, for so many points.
KPI_STEP_SHARE_F = 0.05
KPI_SEEN_SHARE_F = 1e-4
KPI_FINE_COUNT_I = 20000
KPI_BLOCK_COUNT_I = 50


@dataclasses.dataclass(frozen=True)
class FrequencyResponse:
    """The frequency response of a system.

    Inputs:
        frequency_array: the frequencies in rad/s, in growing order.
        gain_array: the gains in dB.
        phase_array: the phases in degrees, without jumps of 360.
        system: the LinearSystem that it comes from.
        minimum_rads: the smallest frequency considered, or 0 for none.
    """

    # LLFR-00372: the three vectors of the analysis data.
    frequency_array: np.ndarray
    gain_array: np.ndarray
    phase_array: np.ndarray
    system: object
    minimum_rads: float = 0.0


@dataclasses.dataclass(frozen=True)
class TimeResponse:
    """The time response of a system.

    Inputs:
        time_array: the times in seconds, in growing order.
        value_array: the output.
        input_array: the input.
        system: the LinearSystem that it comes from.
    """

    # LLFR-00372: the two vectors of the analysis data.
    time_array: np.ndarray
    value_array: np.ndarray
    input_array: np.ndarray
    system: object


@dataclasses.dataclass(frozen=True)
class PolesAndZeros:
    """The poles and the zeros of a system, in rad/s.

    Inputs:
        pole_array, zero_array: complex numbers.
    """

    # LLFR-00379: what the maps show.
    pole_array: np.ndarray
    zero_array: np.ndarray


class LinearSystem:
    """A continuous SISO system x' = A x + B u, y = C x + D u.

    Inputs:
        a_array, b_array, c_array, d_array: its matrices (LLFR-00351).
            Raises ValueError when their sizes don't fit or a number isn't
            finite.
    """

    def __init__(self, a_array, b_array, c_array, d_array) -> None:
        """Check the matrices and balance the states (LLFR-00352).

        Inputs:
            a_array, b_array, c_array, d_array: see the class.
        Outputs: none.
        """
        d_array = np.asarray(d_array, dtype=float).reshape(-1)
        a_array = np.asarray(a_array, dtype=float)
        state_count_i = a_array.shape[0] if a_array.size else 0
        if not state_count_i:
            a_array = np.zeros((0, 0))
        b_array = np.asarray(b_array, dtype=float).reshape(-1)
        c_array = np.asarray(c_array, dtype=float).reshape(-1)
        if (d_array.size != 1 or b_array.size != state_count_i
                or c_array.size != state_count_i
                or a_array.size != state_count_i ** 2
                or not all(np.isfinite(array).all() for array in (
                    a_array, b_array, c_array, d_array))):
            raise ValueError("its matrices A, B, C and D aren't valid")
        if state_count_i:
            # States of very different sizes would lose digits.
            a_array, (scale_array, _) = scipy.linalg.matrix_balance(
                a_array, permute=False, separate=True)
            b_array = b_array / scale_array
            c_array = c_array * scale_array
        self.a_array, self.b_array = a_array, b_array
        self.c_array, self.d_f = c_array, float(d_array[0])

    @functools.cached_property
    def pole_array(self) -> np.ndarray:
        """Find the poles (LLFR-00379).

        Inputs: none.
        Outputs: the eigenvalues of A, in rad/s.
        """
        if not self.b_array.size:
            return np.zeros(0, dtype=complex)
        return np.linalg.eigvals(self.a_array).astype(complex)

    @functools.cached_property
    def zero_array(self) -> np.ndarray:
        """Find the zeros (LLFR-00379).

        Inputs: none.
        Outputs: the finite ones, in rad/s.
        """
        count_i = self.b_array.size
        if not count_i:
            return np.zeros(0, dtype=complex)
        # The size of B and C doesn't move the zeros.
        b_array = self.b_array / (np.linalg.norm(self.b_array) or 1.0)
        c_scale_f = np.linalg.norm(self.c_array) or 1.0
        d_f = self.d_f / c_scale_f / (np.linalg.norm(self.b_array) or 1.0)
        system_array = np.block([
            [self.a_array, b_array[:, None]],
            [self.c_array[None, :] / c_scale_f, np.array([[d_f]])]])
        mass_array = np.eye(count_i + 1)
        mass_array[-1, -1] = 0.0
        alpha_array, beta_array = scipy.linalg.eigvals(
            system_array, mass_array, homogeneous_eigvals=True)
        limit_f = INFINITE_ZERO_RATIO_F * max(
            1.0, np.abs(self.pole_array).max())
        finite_array = np.less(np.abs(alpha_array),
                               limit_f * np.abs(beta_array))
        return alpha_array[finite_array] / beta_array[finite_array]

    def evaluate(self, frequency_array) -> np.ndarray:
        """Evaluate the transfer function (LLFR-00375).

        Inputs:
            frequency_array: frequencies in rad/s, or one of them.
        Outputs: the complex gain at each one.
        """
        s_array = 1j * np.atleast_1d(np.asarray(frequency_array, float))
        if not self.b_array.size:
            return np.full(s_array.shape, self.d_f, dtype=complex)
        pencil_array = (s_array[:, None, None] * np.eye(self.b_array.size)
                        - self.a_array)
        input_array = np.broadcast_to(
            self.b_array[:, None].astype(complex),
            (s_array.size, self.b_array.size, 1))
        try:
            state_array = np.linalg.solve(pencil_array, input_array)
        except np.linalg.LinAlgError:
            # A frequency is exactly that of a pole without damping.
            return self.evaluate(np.imag(s_array) * (1.0 + 1e-9) + 1e-12)
        return state_array[:, :, 0] @ self.c_array + self.d_f

    def frequencies(self, minimum_rads: float = 0.0,
                    maximum_rads: float = math.inf) -> np.ndarray:
        """Choose the frequencies of a response (LLFR-00373).

        Inputs:
            minimum_rads, maximum_rads: the limits of the frequencies
                (LLFR-00551); 0 and infinite mean no limit.
        Outputs: SAMPLE_COUNT_I growing frequencies in rad/s. Without a
            limit they go one decade beyond the dynamics, and they have
            more points around it.
        """
        root_array = np.concatenate([self.pole_array, self.zero_array])
        size_array = np.abs(root_array)
        root_array = root_array[size_array > ZERO_LIMIT_RADS]
        size_array = np.abs(root_array)
        low_f, high_f = -1.0, 1.0
        if size_array.size:
            low_f = math.floor(math.log10(size_array.min())) - 1.0
            high_f = math.ceil(math.log10(size_array.max())) + 1.0
        low_f = self.extended_limit(low_f, -1)
        high_f = self.extended_limit(high_f, 1)
        if minimum_rads > 0:
            low_f = math.log10(minimum_rads)
            high_f = max(high_f, low_f + 1.0)
        if maximum_rads < math.inf:
            high_f = math.log10(maximum_rads)
            if not minimum_rads > 0:
                low_f = min(low_f, high_f - 1.0)
        local_list = [np.zeros(0)]
        for root, size_f in zip(root_array, size_array):
            # A mode with little damping has a narrow peak.
            damping_f = max(abs(root.real) / size_f, 1e-6)
            if root.imag > 0 and damping_f < 0.5:
                offset_array = damping_f * np.linspace(
                    -4.0, 4.0, LOCAL_COUNT_I)
                local_list.append(np.log10(size_f) + np.log10(
                    np.clip(1.0 + offset_array, 0.05, None)))
        local_array = np.unique(np.concatenate(local_list))
        local_array = local_array[(local_array > low_f)
                                  & (local_array < high_f)]
        local_array = local_array[:SAMPLE_COUNT_I // 2]
        point_array = np.unique(np.concatenate([local_array, np.linspace(
            low_f, high_f, SAMPLE_COUNT_I - local_array.size)]))
        while point_array.size < SAMPLE_COUNT_I:
            # Two equal points became one: the widest gap gets another.
            place_i = int(np.argmax(np.diff(point_array)))
            point_array = np.insert(point_array, place_i + 1, (
                point_array[place_i] + point_array[place_i + 1]) / 2)
        # The power gives back the limits with rounding.
        return np.clip(10.0 ** point_array, minimum_rads, maximum_rads)

    def extended_limit(self, limit_f: float, step_i: int) -> float:
        """Go on while the curve still walks to 0 dB (LLFR-00364).

        Inputs:
            limit_f: the power of ten of a limit of the frequencies.
            step_i: 1 for the high limit and -1 for the low one.
        Outputs: the power of ten of the new limit.
        """
        for _ in range(8):
            inner_f, outer_f = np.log10(np.maximum(np.abs(self.evaluate(
                [10.0 ** (limit_f - step_i), 10.0 ** limit_f])), 1e-300))
            if inner_f * outer_f <= 0 or abs(outer_f) > 0.95 * abs(inner_f):
                break
            limit_f += step_i
        return limit_f

    def frequency_response(self, minimum_rads: float = 0.0,
                           maximum_rads: float = math.inf
                           ) -> FrequencyResponse:
        """Compute the frequency response (LLFR-00375, LLFR-00551).

        Inputs:
            minimum_rads, maximum_rads: see frequencies.
        Outputs: the response. Its phase is that of the usual charts: near
            -180 deg where the gain crosses 0 dB or, without a crossing,
            at the lowest frequency. With limits, it is the same as
            without them.
        """
        frequency_array = self.frequencies(minimum_rads, maximum_rads)
        value_array = self.evaluate(frequency_array)
        gain_array = 20.0 * np.log10(np.maximum(np.abs(value_array), 1e-300))
        phase_array = np.degrees(np.unwrap(np.angle(value_array)))
        if minimum_rads > 0 or maximum_rads < math.inf:
            whole = self.frequency_response()
            whole_deg = np.interp(math.log(frequency_array[0]),
                                  np.log(whole.frequency_array),
                                  whole.phase_array)
            return FrequencyResponse(
                frequency_array, gain_array, phase_array + 360.0 * round(
                    (whole_deg - phase_array[0]) / 360.0), self,
                minimum_rads)
        crossing_array = np.nonzero(np.diff(np.sign(gain_array)))[0]
        place_i = int(crossing_array[0]) if crossing_array.size else 0
        turn_f = math.ceil((phase_array[place_i] - 60.0) / 360.0)
        return FrequencyResponse(frequency_array, gain_array,
                                 phase_array - 360.0 * turn_f, self)

    def final_value(self) -> float:
        """Find where the step response settles (LLFR-00367).

        Inputs: none.
        Outputs: the value, or NaN when a mode that is seen in the output
            doesn't decay.
        """
        if not self.b_array.size:
            return self.d_f
        pole_array, share_array = self.modes()
        seen_array = np.greater(share_array,
                                SMALL_SHARE_F * share_array.max())
        if (pole_array.real > ZERO_LIMIT_RADS).any() or (
                seen_array & (pole_array.real > -ZERO_LIMIT_RADS)).any():
            return math.nan
        state_array = np.linalg.lstsq(self.a_array, self.b_array,
                                      rcond=None)[0]
        return self.d_f - float(self.c_array @ state_array)

    def modes(self) -> tuple:
        """Find how much of each mode the output shows (LLFR-00373).

        Inputs: none.
        Outputs: a tuple (poles, size of each one in the step response).
        """
        pole_array, vector_array = np.linalg.eig(self.a_array)
        input_array = np.linalg.lstsq(
            vector_array, self.b_array.astype(complex), rcond=None)[0]
        share_array = np.abs((self.c_array @ vector_array) * input_array)
        return pole_array, share_array / np.maximum(
            np.abs(pole_array), ZERO_LIMIT_RADS)

    def duration(self) -> float:
        """Choose how long a time response is (LLFR-00373).

        Inputs: none.
        Outputs: the time in seconds in which the modes that are seen
            settle or, for an unstable system, grow a lot.
        """
        if not self.b_array.size:
            return 1.0
        pole_array, share_array = self.modes()
        growth_f = float(pole_array.real.max())
        if growth_f > ZERO_LIMIT_RADS:
            return math.log(UNSTABLE_GROWTH_F) / growth_f
        decaying_array = np.less(pole_array.real, -ZERO_LIMIT_RADS)
        if not decaying_array.any():
            size_array = np.abs(pole_array)
            size_array = size_array[size_array > ZERO_LIMIT_RADS]
            return (10.0 * math.pi / size_array.min() if size_array.size
                    else 10.0)
        decay_array = -pole_array.real[decaying_array]
        share_array = share_array[decaying_array]
        limit_f = SMALL_SHARE_F * (share_array.max() or 1.0)
        settle_array = np.log(np.maximum(
            share_array / limit_f, 1.0)) / decay_array
        return self.settled_duration(
            float(max(settle_array.max(), 1.0 / decay_array.max())))

    def settled_duration(self, duration_s: float) -> float:
        """Lengthen a time response that hasn't settled (LLFR-00368).

        Equal poles settle later than each one of them alone.

        Inputs:
            duration_s: the time in seconds that the modes need alone.
        Outputs: that time or, when the step response is still far from
            its final value, a longer one.
        """
        final_f = self.final_value()
        if not math.isfinite(final_f):
            return duration_s
        for _ in range(20):
            # The second half shows whether it stays there.
            step_array = self.step_values(duration_s / 8.0, np.append(
                np.zeros(self.b_array.size), 1.0), 16)[1]
            limit_f = SETTLED_SHARE_F * max(abs(final_f),
                                            np.abs(step_array).max())
            if (np.abs(step_array[7:] - final_f) <= limit_f).all():
                break
            duration_s *= 1.5
        return duration_s

    def step_values(self, step_s: float, state_array,
                    count_i: int) -> tuple:
        """Go on with a step response (LLFR-00368).

        Inputs:
            step_s: the time in seconds between two points.
            state_array: the states, and then the input, which is 1.
            count_i: the number of points.
        Outputs: a tuple (states and input at the end, output at each
            point), exact at the points.
        """
        size_i = self.b_array.size
        full_array = np.zeros((size_i + 1, size_i + 1))
        full_array[:size_i, :size_i] = self.a_array
        full_array[:size_i, size_i] = self.b_array
        step_array = scipy.linalg.expm(full_array * step_s)
        output_array = np.append(self.c_array, self.d_f)
        value_array = np.zeros(count_i)
        for point_i in range(count_i):
            state_array = step_array @ state_array
            value_array[point_i] = output_array @ state_array
        return state_array, value_array

    def fine_step_response(self, duration_s: float) -> tuple:
        """Compute the step response for its KPIs (LLFR-00367, LLFR-00368).

        Its points are near each other while a fast mode is seen, so that
        a slow mode, which makes the response long, doesn't hide it.

        Inputs:
            duration_s: how long it is, in seconds.
        Outputs: a tuple (times in seconds, values).
        """
        state_array = np.append(np.zeros(self.b_array.size), 1.0)
        time_list, value_list = [np.zeros(1)], [np.array([self.d_f])]
        if not self.b_array.size:
            return np.array([0.0, duration_s]), np.full(2, self.d_f)
        pole_array, share_array = self.modes()
        # Equal poles have no share of their own: they count as seen.
        distance_array = np.abs(pole_array[:, None] - pole_array)
        np.fill_diagonal(distance_array, np.inf)
        equal_array = np.less(distance_array.min(axis=1),
                              1e-3 * np.abs(pole_array))
        share_array = np.where(equal_array, 100.0 * max(
            share_array.max(), abs(self.final_value())), share_array)
        limit_f = KPI_SEEN_SHARE_F * max(abs(self.final_value()), 1e-300)
        time_s, point_i = 0.0, 0
        while time_s < duration_s * (1.0 - 1e-9):
            # Without the clip, a decayed mode would only give zeros.
            seen_array = np.greater(share_array * np.exp(np.clip(
                pole_array.real * time_s, -700.0, 0.0)), limit_f)
            step_s = duration_s / SAMPLE_COUNT_I
            if point_i < KPI_FINE_COUNT_I and seen_array.any():
                step_s = min(step_s, KPI_STEP_SHARE_F / max(
                    np.abs(pole_array[seen_array]).max(), ZERO_LIMIT_RADS))
            count_i = min(KPI_BLOCK_COUNT_I,
                          math.ceil((duration_s - time_s) / step_s))
            state_array, value_array = self.step_values(
                step_s, state_array, count_i)
            time_list.append(time_s + step_s * np.arange(1, count_i + 1))
            value_list.append(value_array)
            time_s += step_s * count_i
            point_i += count_i
        return np.concatenate(time_list), np.concatenate(value_list)

    def is_unstable(self) -> bool:
        """Tell whether a pole makes the response grow (LLFR-00370).

        Inputs: none.
        Outputs: True when one has a positive real part.
        """
        return bool((self.pole_array.real > ZERO_LIMIT_RADS).any())

    def is_closed_loop_unstable(self) -> bool:
        """Tell whether closing the loop makes it unstable (LLFR-00619).

        Inputs: none.
        Outputs: True when a pole of the closed loop, with a negative
            feedback of 1, has a positive real part, or when that loop
            has no solution.
        """
        gain_f = 1.0 + self.d_f
        if not gain_f:
            return True
        closed_array = self.a_array - np.outer(
            self.b_array, self.c_array) / gain_f
        return bool((np.linalg.eigvals(closed_array).real
                     > ZERO_LIMIT_RADS).any())

    def time_response(self, is_ramp_b: bool,
                      duration_s: float = 0.0) -> TimeResponse:
        """Compute the response to a unit step or ramp (LLFR-00355).

        Inputs:
            is_ramp_b: True for the ramp.
            duration_s: how long it is, or 0 to choose it here.
        Outputs: the response, exact at its samples.
        """
        time_array = np.linspace(0.0, duration_s or self.duration(),
                                 SAMPLE_COUNT_I)
        count_i = self.b_array.size
        # The input and its slope are two more states.
        full_array = np.zeros((count_i + 2, count_i + 2))
        full_array[:count_i, :count_i] = self.a_array
        full_array[:count_i, count_i] = self.b_array
        full_array[count_i, count_i + 1] = 1.0
        step_array = scipy.linalg.expm(full_array * time_array[1])
        state_array = np.zeros((SAMPLE_COUNT_I, count_i + 2))
        state_array[0, count_i + (1 if is_ramp_b else 0)] = 1.0
        for sample_i in range(1, SAMPLE_COUNT_I):
            state_array[sample_i] = step_array @ state_array[sample_i - 1]
        input_array = state_array[:, count_i]
        return TimeResponse(
            time_array, state_array[:, :count_i] @ self.c_array
            + self.d_f * input_array, input_array, self)


def in_range(root_array: np.ndarray, minimum_rads: float,
             maximum_rads: float) -> np.ndarray:
    """Keep the poles or zeros of a frequency range (LLFR-00552).

    Inputs:
        root_array: complex numbers, in rad/s.
        minimum_rads, maximum_rads: the limits, which are included.
    Outputs: those whose distance from the origin is in the range.
    """
    size_array = np.abs(root_array)
    # Rounding doesn't take out a pole that is at a limit.
    return root_array[(size_array >= minimum_rads * (1.0 - 1e-9))
                      & (size_array <= maximum_rads * (1.0 + 1e-9))]


def least_damped_pole(pole_array: np.ndarray):
    """Find the pole with the lowest damping (LLFR-00553).

    Inputs:
        pole_array: the poles, in rad/s.
    Outputs: the pole, that of a pair with the positive imaginary part,
        or None without one. Those at the origin have no damping. Of
        those with the same damping, it is the slowest one or, when they
        are unstable, the fastest one.
    """
    pole_array = pole_array[np.abs(pole_array) > ZERO_LIMIT_RADS]
    if not pole_array.size:
        return None
    size_array = np.abs(pole_array)
    damping_array = -pole_array.real / size_array
    lowest_f = damping_array.min()
    equal_array = np.less(damping_array, lowest_f + 1e-9)
    pole_array, size_array = pole_array[equal_array], size_array[equal_array]
    place_i = int(np.argmax(size_array) if lowest_f < -1e-9
                  else np.argmin(size_array))
    pole = complex(pole_array[place_i])
    return complex(pole.real, abs(pole.imag))


def crossings(value_function, frequency_array, value_array) -> list:
    """Find where a function of the frequency is zero (LLFR-00364).

    Inputs:
        value_function: gives the value at one frequency in rad/s.
        frequency_array, value_array: its samples.
    Outputs: the frequencies in rad/s, refined between the samples.
    """
    frequency_list = []
    sign_array = np.sign(value_array)
    for place_i in np.nonzero(np.diff(sign_array))[0]:
        if not sign_array[place_i + 1]:
            # The curve is exactly at zero in a sample.
            frequency_list.append(float(frequency_array[place_i + 1]))
            continue
        if not sign_array[place_i]:
            if float(frequency_array[place_i]) not in frequency_list:
                frequency_list.append(float(frequency_array[place_i]))
            continue
        low_f, high_f = np.log(frequency_array[place_i:place_i + 2])
        if value_function(math.exp(low_f)) * value_function(
                math.exp(high_f)) >= 0:
            frequency_list.append(math.exp((low_f + high_f) / 2))
            continue
        frequency_list.append(math.exp(scipy.optimize.brentq(
            lambda place_f: value_function(math.exp(place_f)),
            low_f, high_f, xtol=1e-12)))
    return frequency_list


def lowest_gain_margin(response: FrequencyResponse) -> tuple:
    """Find the lowest gain margin (LLFR-00364, LLFR-00365).

    Inputs:
        response: the frequency response of a broken loop.
    Outputs: a tuple (margin in dB, its frequency in rad/s).
    """
    system = response.system
    value_array = system.evaluate(response.frequency_array)
    margin_list = []
    for frequency_rads in crossings(
            lambda place_rads: system.evaluate(place_rads)[0].imag,
            response.frequency_array, value_array.imag):
        value = system.evaluate(frequency_rads)[0]
        if value.real < 0:
            margin_list.append((-20.0 * math.log10(abs(value)),
                                frequency_rads))
    if response.minimum_rads > 0:
        # HLFR-00179: 0 rad/s is outside the range.
        return min(margin_list, key=lambda margin_tuple: abs(
            margin_tuple[0]), default=(math.inf, math.nan))
    # The curve also crosses the axis at 0 rad/s, unless it has a pole or
    # a zero there, which makes the gain change with the frequency.
    low_rads = float(response.frequency_array[0])
    near, nearer = system.evaluate([1e-2 * low_rads, 1e-3 * low_rads])
    if (nearer.real < 0
            and abs(abs(near) - abs(nearer)) < 1e-3 * abs(nearer)):
        margin_list.append((-20.0 * math.log10(abs(nearer)), 0.0))
    return min(margin_list, key=lambda margin_tuple: abs(margin_tuple[0]),
               default=(math.inf, math.nan))


def lowest_phase_margin(response: FrequencyResponse) -> tuple:
    """Find the lowest phase margin (LLFR-00364, LLFR-00365).

    Inputs:
        response: the frequency response of a broken loop.
    Outputs: a tuple (margin in degrees, its frequency in rad/s).
    """
    system = response.system
    margin_list = []
    for frequency_rads in crossings(
            lambda place_rads: math.log(
                max(abs(system.evaluate(place_rads)[0]), 1e-300)),
            response.frequency_array, response.gain_array):
        value = system.evaluate(frequency_rads)[0]
        margin_list.append((float(phase_distance(math.degrees(
            np.angle(value)))), frequency_rads))
    return min(margin_list, key=lambda margin_tuple: abs(margin_tuple[0]),
               default=(math.inf, math.nan))


def phase_distance(phase):
    """Measure how far a phase is from the critical one (LLFR-00366).

    Inputs:
        phase: a phase in degrees, or an array of them.
    Outputs: the distance to the nearest -180 + 360 k, from -180 to 180.
    """
    return phase - 360.0 * np.round((phase + 180.0) / 360.0) + 180.0


def enters_diamond(response: FrequencyResponse, gain_db: float,
                   phase_deg: float) -> bool:
    """Tell whether the curve enters a diamond (LLFR-00366).

    Inputs:
        response: the frequency response of a broken loop.
        gain_db, phase_deg: the distances from the critical point to the
            corners of the diamond.
    Outputs: True when a point is strictly inside.
    """
    if gain_db <= 0 or phase_deg <= 0:
        # A margin of zero leaves no inside.
        return False
    distance_array = (
        np.abs(response.gain_array) / gain_db
        + np.abs(phase_distance(response.phase_array)) / phase_deg)
    place_i = int(np.argmin(distance_array))
    if distance_array[place_i] < 1.0:
        return True

    def distance(place_f: float) -> float:
        """Measure a point between two samples (LLFR-00366).

        Inputs:
            place_f: the logarithm of its frequency.
        Outputs: less than 1 inside the diamond.
        """
        value = response.system.evaluate(math.exp(place_f))[0]
        return (abs(20.0 * math.log10(max(abs(value), 1e-300))) / gain_db
                + abs(phase_distance(math.degrees(np.angle(value))))
                / phase_deg)

    limit_tuple = tuple(np.log(response.frequency_array[
        [max(place_i - 1, 0),
         min(place_i + 1, response.frequency_array.size - 1)]]))
    return bool(scipy.optimize.minimize_scalar(
        distance, bounds=limit_tuple, method="bounded").fun < 1.0 - 1e-9)
