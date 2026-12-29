"""Vectorized power-of-10 industrial rounding (Half-Away-From-Zero) for numeric DataFrame columns."""
from __future__ import annotations

import numpy as np
import pandas as pd

# Supported powers of 10: 10^3 (1000) down to 10^-3 (0.001)
ROUNDING_POWERS: tuple[int, ...] = (3, 2, 1, 0, -1, -2, -3)

_SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def format_power10_badge(power: int) -> str:
    """Returns compact Unicode power notation, e.g. '10¹', '10⁻¹', '10⁰'."""
    return f"10{str(int(power)).translate(_SUPERSCRIPT)}"


def power10_step_label(power: int) -> str:
    """Returns human-readable step value for a power of 10 (e.g. '1000', '10', '0.1', '0.001')."""
    if power >= 0:
        return str(10 ** power)
    return f"{10.0 ** power:.{-power}f}"


def round_series_power10(series: pd.Series, power: int) -> pd.Series:
    """
    Rounds every finite numeric value in `series` to the nearest multiple of 10**power
    using classic symmetric Half-Away-From-Zero rounding (e.g. 85 -> 90 at 10^1; 1.35 -> 1.4 at 10^-1).
    Preserves NaNs and index alignment without floating-point artifacts.
    """
    if not pd.api.types.is_numeric_dtype(series):
        raise ValueError(f"Column '{series.name}' is not numeric and cannot be rounded.")

    arr = series.to_numpy(dtype=float, copy=True)
    finite = np.isfinite(arr)
    out = np.full_like(arr, np.nan, dtype=float)

    if np.any(finite):
        vals = arr[finite]
        scale = 10.0 ** (-power)
        scaled = vals * scale
        # Half-Away-From-Zero with small epsilon to compensate binary float representation (e.g. 1.35 * 10 = 13.499999999999998)
        rounded_units = np.copysign(np.floor(np.abs(scaled) + 0.5 + 1e-12), scaled)
        res = rounded_units * (10.0 ** power)
        # Clean binary float noise (e.g. 1.3000000000000003 -> 1.3) and avoid -0.0
        if power < 0:
            res = np.round(res, -power)
        else:
            res = np.round(res, 0)
        res = np.where(res == 0.0, 0.0, res)
        out[finite] = res

    return pd.Series(out, index=series.index, name=series.name)
