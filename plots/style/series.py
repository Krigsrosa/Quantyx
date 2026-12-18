"""Per-series style helpers (series = one category of the 'Color by' / hue variable)."""
from __future__ import annotations

from PyQt6.QtCore import Qt

from plots.style.config import PlotConfig, SeriesStyle, CONTINUOUS_MIN_UNIQUE

LINE_STYLES = {
    "solid": Qt.PenStyle.SolidLine,
    "dash": Qt.PenStyle.DashLine,
    "dot": Qt.PenStyle.DotLine,
    "dashdot": Qt.PenStyle.DashDotLine,
}


def get_series(config: PlotConfig, cat) -> SeriesStyle:
    return config.series.get(str(cat), SeriesStyle())


def series_label(config: PlotConfig, cat) -> str:
    return get_series(config, cat).label or str(cat)


def ordered(cats, config: PlotConfig) -> list:
    """Categories sorted by ``config.category_order`` (unknown ones keep their original order, after)."""
    cats = list(cats)
    rank = {str(c): i for i, c in enumerate(config.category_order)}
    known = sorted((c for c in cats if str(c) in rank), key=lambda c: rank[str(c)])
    return known + [c for c in cats if str(c) not in rank]


def with_alpha(color, style: SeriesStyle, default=255):
    """Returns a copy of a QColor with the series alpha (0..1) applied; ``default`` is 0..255."""
    from PyQt6.QtGui import QColor
    c = QColor(color)
    c.setAlpha(int(round(style.alpha * 255)) if style.alpha is not None else default)
    return c


def marker_symbol(style: SeriesStyle, default: str = "o"):
    mk = style.marker if style.marker else default
    return None if mk == "none" else mk


def qt_line_style(style: SeriesStyle):
    return LINE_STYLES.get(style.line_style, Qt.PenStyle.SolidLine)


def is_continuous_color(series, config: PlotConfig) -> bool:
    """True when the 'Color by' column must be drawn with a continuous colormap + colorbar."""
    import pandas as pd
    mode = config.color.mode
    if mode == "categorical" or series is None:
        return False
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        return False
    if mode == "continuous":
        return True
    return series.nunique() > CONTINUOUS_MIN_UNIQUE


def colormap_name(config: PlotConfig) -> str:
    return config.color.colormap + ("_r" if config.color.reverse else "")
