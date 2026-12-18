"""Shared helpers for the standard plot widgets (colors, formatted axis, limit lines, box statistics)."""
import numpy as np
import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor

from plots.style.axes import StyledAxisItem

TAB10_COLORS = [
    (31, 119, 180), (255, 127, 14), (44, 160, 44), (214, 39, 40),
    (148, 103, 189), (140, 86, 75), (227, 119, 194), (127, 127, 127),
    (188, 189, 34), (23, 190, 207)
]


def get_color(index, alpha=200):
    r, g, b = TAB10_COLORS[index % len(TAB10_COLORS)]
    return pg.mkColor(r, g, b, alpha)


def get_cat_color(cat_name, props, default_idx=0, alpha=200):
    cat_colors = props.get('cat_colors', {})
    hex_color = cat_colors.get(str(cat_name))
    if hex_color:
        c = QColor(hex_color)
        return pg.mkColor(c.red(), c.green(), c.blue(), alpha)
    return get_color(default_idx, alpha)


def fg_color():
    """Current theme foreground color (follows light/dark theme changes)."""
    return pg.mkColor(pg.getConfigOption('foreground'))


def configure_plot(plot_widget):
    plot_widget.showAxis('top')
    plot_widget.showAxis('right')
    plot_widget.getAxis('top').setStyle(showValues=False)
    plot_widget.getAxis('right').setStyle(showValues=False)


# Backwards-compatible name: the advanced axis lives in plots.style.axes
FormattedAxisItem = StyledAxisItem


def _parse_limit(value):
    try:
        return float(str(value).strip().replace(',', '.'))
    except (ValueError, TypeError):
        return None


def add_limit_lines(plot_widget, props, orientation='horizontal', log=False):
    """Draws the upper/lower limit lines configured in the properties panel.

    orientation: 'horizontal' (limits on the Y axis) or 'vertical' (limits on the X axis,
    used by the histogram). ``log`` means the target axis is in log scale. Returns the created items.
    """
    angle = 0 if orientation == 'horizontal' else 90
    items = []
    for key, color_key in (('limit_upper', 'color_upper'), ('limit_lower', 'color_lower')):
        val = _parse_limit(props.get(key, ''))
        if val is None:
            continue
        if log:  # axis is in log10 space
            if val <= 0:
                continue
            val = float(np.log10(val))
        pen = pg.mkPen(props.get(color_key, '#FF0000'), width=2, style=Qt.PenStyle.DashLine)
        line = pg.InfiniteLine(pos=val, angle=angle, pen=pen)
        plot_widget.addItem(line)
        items.append(line)
    return items


def box_stats(data, whisker_iqr=1.5, whisker_mode="1.5*IQR"):
    """Box plot statistics for a 1-D array supporting Tukey 1.5*IQR, min-max and percentiles."""
    data = np.asarray(data, dtype=float)
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    if whisker_mode == "min-max":
        min_val, max_val = float(np.min(data)), float(np.max(data))
    elif whisker_mode == "p5-p95":
        min_val, max_val = [float(v) for v in np.percentile(data, [5, 95])]
    elif whisker_mode == "p10-p90":
        min_val, max_val = [float(v) for v in np.percentile(data, [10, 90])]
    else:
        iqr = q3 - q1
        min_val = float(data[data >= q1 - whisker_iqr * iqr].min())
        max_val = float(data[data <= q3 + whisker_iqr * iqr].max())
    outliers = data[(data < min_val) | (data > max_val)]
    return {'q1': float(q1), 'med': float(med), 'q3': float(q3), 'min_val': min_val, 'max_val': max_val,
            'outliers': outliers, 'mean': float(np.mean(data)), 'n': len(data)}
