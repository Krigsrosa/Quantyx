"""Statistical overlays: trendlines with 95% CI, confidence ellipses and Minitab-style process capability."""
from __future__ import annotations

import numpy as np
from scipy import stats

TRENDLINE_TYPES = ("none", "linear", "poly2", "poly3", "exp", "log", "power", "moving_avg")


def fit_trendline(x, y, kind: str = "linear", n_points: int = 120):
    """Fits a trendline to (x, y).

    Returns a dict ``{x, y, lo, hi, eq, r2}`` or ``None`` if fitting is not possible.
    ``lo`` and ``hi`` are the 95% confidence band of the fitted mean (for linear/polynomial models).
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    if len(x) < 3 or kind == "none":
        return None

    x_min, x_max = float(np.min(x)), float(np.max(x))
    if x_max <= x_min:
        return None
    xs = np.linspace(x_min, x_max, n_points)

    if kind in ("linear", "poly2", "poly3"):
        deg = {"linear": 1, "poly2": 2, "poly3": 3}[kind]
        if len(x) <= deg + 1:
            return None
        coeffs = np.polyfit(x, y, deg)
        y_hat_data = np.polyval(coeffs, x)
        ys = np.polyval(coeffs, xs)
        r2 = _r2(y, y_hat_data)
        lo, hi = _poly_ci95(x, y, y_hat_data, xs, ys, deg)
        eq = _poly_eq(coeffs)
        return {"x": xs, "y": ys, "lo": lo, "hi": hi, "eq": eq, "r2": r2}

    if kind == "exp":
        pos = y > 0
        if np.sum(pos) < 3:
            return None
        xp, yp = x[pos], y[pos]
        slope, intercept = np.polyfit(xp, np.log(yp), 1)
        a = float(np.exp(intercept))
        ys = a * np.exp(slope * xs)
        r2 = _r2(yp, a * np.exp(slope * xp))
        return {"x": xs, "y": ys, "lo": None, "hi": None,
                "eq": f"y = {a:.3g}·e^({slope:.3g}x)", "r2": r2}

    if kind == "log":
        pos = x > 0
        if np.sum(pos) < 3:
            return None
        xp, yp = x[pos], y[pos]
        xs = np.linspace(float(np.min(xp)), float(np.max(xp)), n_points)
        slope, intercept = np.polyfit(np.log(xp), yp, 1)
        ys = slope * np.log(xs) + intercept
        r2 = _r2(yp, slope * np.log(xp) + intercept)
        sign = "+" if intercept >= 0 else "-"
        return {"x": xs, "y": ys, "lo": None, "hi": None,
                "eq": f"y = {slope:.3g}·ln(x) {sign} {abs(intercept):.3g}", "r2": r2}

    if kind == "power":
        pos = (x > 0) & (y > 0)
        if np.sum(pos) < 3:
            return None
        xp, yp = x[pos], y[pos]
        xs = np.linspace(float(np.min(xp)), float(np.max(xp)), n_points)
        b, log_a = np.polyfit(np.log(xp), np.log(yp), 1)
        a = float(np.exp(log_a))
        ys = a * np.power(xs, b)
        r2 = _r2(yp, a * np.power(xp, b))
        return {"x": xs, "y": ys, "lo": None, "hi": None,
                "eq": f"y = {a:.3g}·x^({b:.3g})", "r2": r2}

    if kind == "moving_avg":
        order = np.argsort(x)
        xo, yo = x[order], y[order]
        win = max(3, min(25, len(xo) // 10))
        kernel = np.ones(win) / win
        ys = np.convolve(yo, kernel, mode="valid")
        xs_ma = np.convolve(xo, kernel, mode="valid")
        return {"x": xs_ma, "y": ys, "lo": None, "hi": None, "eq": f"MA({win})", "r2": None}

    return None


def _r2(y_true, y_pred) -> float:
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def _poly_ci95(x, y, y_hat, xs, ys, deg):
    n = len(x)
    p = deg + 1
    if n <= p:
        return None, None
    # Center/scale X for numerical stability
    xm, xsd = float(np.mean(x)), float(np.std(x)) or 1.0
    xn = (x - xm) / xsd
    xsn = (xs - xm) / xsd
    X = np.vander(xn, N=p, increasing=True)
    Xs = np.vander(xsn, N=p, increasing=True)
    s2 = float(np.sum((y - y_hat) ** 2)) / (n - p)
    try:
        cov = np.linalg.pinv(X.T @ X) * s2
        se = np.sqrt(np.maximum(0.0, np.sum((Xs @ cov) * Xs, axis=1)))
        t_val = float(stats.t.ppf(0.975, df=n - p))
        return ys - t_val * se, ys + t_val * se
    except Exception:
        return None, None


def _poly_eq(coeffs) -> str:
    deg = len(coeffs) - 1
    parts = []
    for i, c in enumerate(coeffs):
        power = deg - i
        if i == 0:
            prefix = f"{c:.3g}"
        else:
            prefix = f" + {abs(c):.3g}" if c >= 0 else f" - {abs(c):.3g}"
        if power == 0:
            parts.append(prefix)
        elif power == 1:
            parts.append(f"{prefix}x")
        else:
            parts.append(f"{prefix}x^{power}")
    return "y = " + "".join(parts)


def confidence_ellipse(x, y, confidence: float = 0.95, n_points: int = 100):
    """Returns ``(ex, ey)`` coordinates of the 2-D normal confidence ellipse, or ``None``."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = np.isfinite(x) & np.isfinite(y)
    x, y = x[mask], y[mask]
    if len(x) < 3:
        return None
    cov = np.cov(x, y)
    if not np.all(np.isfinite(cov)):
        return None
    vals, vecs = np.linalg.eigh(cov)
    if np.any(vals <= 0):
        return None
    chi2_val = float(stats.chi2.ppf(confidence, df=2))
    radii = np.sqrt(vals * chi2_val)
    theta = np.linspace(0.0, 2.0 * np.pi, n_points)
    circle = np.vstack((radii[0] * np.cos(theta), radii[1] * np.sin(theta)))
    pts = vecs @ circle
    return pts[0] + float(np.mean(x)), pts[1] + float(np.mean(y))


def capability_stats(values, lsl=None, usl=None, target=None) -> dict | None:
    """Computes Minitab-style process capability indices (Cp, Cpk, Pp, Ppk, Cpm, PPM out of spec)."""
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 2 or (lsl is None and usl is None):
        return None

    mean = float(np.mean(arr))
    std_overall = float(np.std(arr, ddof=1))
    # Within-subgroup std estimated via average moving range (d2 = 1.128 for n=2)
    mr = np.abs(np.diff(arr))
    std_within = float(np.mean(mr) / 1.128) if len(mr) > 0 else std_overall
    if std_within <= 0:
        std_within = std_overall

    def _indices(sd):
        if sd <= 0:
            return None, None, None, None
        cp = (usl - lsl) / (6.0 * sd) if (lsl is not None and usl is not None) else None
        cpl = (mean - lsl) / (3.0 * sd) if lsl is not None else None
        cpu = (usl - mean) / (3.0 * sd) if usl is not None else None
        candidates = [v for v in (cpl, cpu) if v is not None]
        cpk = min(candidates) if candidates else None
        return cp, cpk, cpl, cpu

    cp, cpk, cpl, cpu = _indices(std_within)
    pp, ppk, ppl, ppu = _indices(std_overall)

    cpm = None
    if target is not None and lsl is not None and usl is not None:
        tau = float(np.sqrt(std_overall ** 2 + (mean - target) ** 2))
        if tau > 0:
            cpm = (usl - lsl) / (6.0 * tau)

    out_mask = np.zeros(len(arr), dtype=bool)
    if lsl is not None:
        out_mask |= arr < lsl
    if usl is not None:
        out_mask |= arr > usl
    pct_in = float(100.0 * (1.0 - np.mean(out_mask)))
    ppm_obs = float(np.mean(out_mask) * 1e6)

    # Expected PPM under normality (overall std)
    ppm_exp = 0.0
    if std_overall > 0:
        if lsl is not None:
            ppm_exp += float(stats.norm.cdf(lsl, mean, std_overall)) * 1e6
        if usl is not None:
            ppm_exp += float(1.0 - stats.norm.cdf(usl, mean, std_overall)) * 1e6

    return {
        "n": len(arr), "mean": mean, "std_overall": std_overall, "std_within": std_within,
        "lsl": lsl, "usl": usl, "target": target,
        "cp": cp, "cpk": cpk, "cpl": cpl, "cpu": cpu,
        "pp": pp, "ppk": ppk, "cpm": cpm,
        "pct_in_spec": pct_in, "ppm_obs": ppm_obs, "ppm_exp": ppm_exp,
    }


def capability_summary_text(cap: dict) -> str:
    """Compact multi-line summary suitable for a plot overlay box."""
    from utils.i18n import tr
    lines = [tr("plot.cap_title")]
    for label, key in (("Cp", "cp"), ("Cpk", "cpk"), ("Pp", "pp"), ("Ppk", "ppk"), ("Cpm", "cpm")):
        v = cap.get(key)
        if v is not None:
            lines.append(f"{label}: {v:.2f}")
    lines.append(f"{tr('plot.cap_in_spec')}: {cap['pct_in_spec']:.2f}%")
    lines.append(f"PPM (exp): {cap['ppm_exp']:.0f}")
    return "\n".join(lines)


def capability_html_table(cap: dict) -> str:
    """HTML table appended to the Histogram stats side panel."""
    from utils.i18n import tr
    rows = []
    for label, key, fmt in (
        ("LSL", "lsl", "{:.4g}"),
        ("Target", "target", "{:.4g}"),
        ("USL", "usl", "{:.4g}"),
        ("StdDev (Within)", "std_within", "{:.5g}"),
        ("StdDev (Overall)", "std_overall", "{:.5g}"),
        ("Cp", "cp", "{:.3f}"),
        ("Cpk", "cpk", "{:.3f}"),
        ("Pp", "pp", "{:.3f}"),
        ("Ppk", "ppk", "{:.3f}"),
        ("Cpm", "cpm", "{:.3f}"),
        (f"{tr('plot.cap_in_spec')} (%)", "pct_in_spec", "{:.2f}%"),
        ("PPM Observed", "ppm_obs", "{:.0f}"),
        ("PPM Expected", "ppm_exp", "{:.0f}"),
    ):
        v = cap.get(key)
        if v is not None:
            rows.append(f"<tr><td><b>{label}</b></td><td>{fmt.format(v)}</td></tr>")
    return (f"<br/><h3>{tr('plot.cap_html_title')}</h3>"
            "<table border='1' cellspacing='0' cellpadding='6' style='border-collapse: collapse; width:100%;'>"
            + "".join(rows) + "</table>")


# ------------------------------------------------------------------ Phase 7: Minitab Quality Charts
def imr_stats(values) -> dict | None:
    """Computes Individuals (I) and Moving Range (MR) control chart limits (Minitab constants)."""
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if len(arr) < 3:
        return None
    mr = np.abs(np.diff(arr))
    x_bar = float(np.mean(arr))
    mr_bar = float(np.mean(mr))
    # Minitab constants for subgroup size n=2: E2 = 2.660, D4 = 3.267, D3 = 0
    i_ucl = x_bar + 2.660 * mr_bar
    i_lcl = x_bar - 2.660 * mr_bar
    mr_ucl = 3.267 * mr_bar
    mr_lcl = 0.0

    i_ooc = np.where((arr > i_ucl) | (arr < i_lcl))[0]
    mr_ooc = np.where(mr > mr_ucl)[0]
    return {
        "values": arr, "mr": mr,
        "x_bar": x_bar, "i_ucl": i_ucl, "i_lcl": i_lcl, "i_ooc": i_ooc,
        "mr_bar": mr_bar, "mr_ucl": mr_ucl, "mr_lcl": mr_lcl, "mr_ooc": mr_ooc,
    }


def normal_probability_stats(values) -> dict | None:
    """Computes Minitab-style Normal Probability Plot data + Anderson-Darling test & p-value."""
    arr = np.asarray(values, dtype=float)
    arr = np.sort(arr[np.isfinite(arr)])
    n = len(arr)
    if n < 3:
        return None

    mean = float(np.mean(arr))
    sd = float(np.std(arr, ddof=1))
    if sd <= 0:
        return None

    # Benard's median rank approximation (Minitab default)
    ranks = np.arange(1, n + 1, dtype=float)
    probs = (ranks - 0.3) / (n + 0.4)
    z_obs = stats.norm.ppf(probs)

    # Fitted normal line across observed range
    z_line = np.linspace(float(z_obs[0]), float(z_obs[-1]), 120)
    x_line = mean + sd * z_line

    # Approximate 95% pointwise confidence band on the normal quantile (D'Agostino / Minitab)
    se_x = sd * np.sqrt((1.0 / n) + (z_line ** 2) / (2.0 * (n - 1)))
    x_lo = x_line - 1.96 * se_x
    x_hi = x_line + 1.96 * se_x

    # Anderson-Darling statistic with D'Agostino-Stephens p-value
    ad_res = stats.anderson(arr, dist="norm")
    ad_stat = float(ad_res.statistic)
    ad_star = ad_stat * (1.0 + 0.75 / n + 2.25 / (n ** 2))
    if ad_star >= 0.6:
        p_val = float(np.exp(1.2937 - 5.709 * ad_star + 0.0186 * (ad_star ** 2)))
    elif ad_star >= 0.34:
        p_val = float(np.exp(0.9177 - 4.279 * ad_star - 1.38 * (ad_star ** 2)))
    elif ad_star >= 0.2:
        p_val = float(1.0 - np.exp(-8.318 + 42.796 * ad_star - 59.938 * (ad_star ** 2)))
    else:
        p_val = float(1.0 - np.exp(-13.436 + 101.14 * ad_star - 223.73 * (ad_star ** 2)))
    p_val = max(0.0, min(1.0, p_val))

    return {
        "n": n, "mean": mean, "std": sd,
        "x_obs": arr, "z_obs": z_obs, "probs": probs * 100.0,
        "x_line": x_line, "z_line": z_line, "x_lo": x_lo, "x_hi": x_hi,
        "ad": ad_stat, "p_value": p_val,
    }
