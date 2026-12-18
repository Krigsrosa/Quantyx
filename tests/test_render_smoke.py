"""Smoke tests: every standard plot must render offscreen without raising."""
import numpy as np
import pandas as pd
import pyqtgraph as pg
import pytest

from conftest import render_ok


def _count(widget, cls):
    return len([i for i in widget.plot_widget.getPlotItem().items if isinstance(i, cls)])


# ---------------------------------------------------------------- Scatter
def test_scatter_basic(qapp, df):
    from plots.fast_plots import ScatterPlotWidget
    w = ScatterPlotWidget()
    w.plot_data(df, "x", "y", None, {"point_size": 6})
    render_ok(w)


def test_scatter_color_and_regression(qapp, df):
    from plots.fast_plots import ScatterPlotWidget
    w = ScatterPlotWidget()
    w.plot_data(df, "x", "y", "grp", {"linear_regression": True, "cat_colors": {"A": "#ff0000"}})
    render_ok(w)


def test_scatter_empty_data_does_not_raise(qapp, df):
    from plots.fast_plots import ScatterPlotWidget
    w = ScatterPlotWidget()
    empty = df.copy()
    empty["x"] = np.nan
    w.plot_data(empty, "x", "y", None, {})


def test_scatter_grid_flags(qapp, df):
    from plots.fast_plots import ScatterPlotWidget
    w = ScatterPlotWidget()
    w.plot_data(df, "x", "y", None, {"show_grid_x": False, "show_grid_y": True})
    ax = w.plot_widget.getAxis("bottom")
    ay = w.plot_widget.getAxis("left")
    assert not ax.grid
    assert ay.grid


# ---------------------------------------------------------------- Histogram
def test_histogram_numeric_and_hue(qapp, df):
    from plots.stat_plots import HistogramWidget
    w = HistogramWidget()
    w.plot_data(df, "x", None, {})
    w.plot_data(df, "x", "grp", {})
    render_ok(w)


def test_histogram_numeric_after_categorical_keeps_formatting(qapp, df):
    """Regression: categorical histogram used to permanently replace tickStrings."""
    from plots.stat_plots import HistogramWidget
    w = HistogramWidget()
    w.plot_data(df, "grp", None, {})
    w.plot_data(df, "x", None, {"decimals_x": 3})
    assert w.axis_x.tickStrings([1.5], 1, 1) == ["1.500"]
    assert w.plot_widget.getAxis("bottom")._tickLevels is None  # custom ticks cleared


# ---------------------------------------------------------------- Boxplot
BOX_CASES = {
    "single": dict(x="None", hue=None, xtable=False),
    "x_only": dict(x="grp", hue=None, xtable=False),
    "hue_only": dict(x="None", hue="grp", xtable=False),
    "x_and_hue": dict(x="grp", hue="grp2", xtable=False),
    "xtable": dict(x="grp", hue=None, xtable=True),
}


@pytest.mark.parametrize("case", list(BOX_CASES))
def test_boxplot_cases(qapp, df, case):
    from plots.stat_plots import BoxPlotWidget
    c = BOX_CASES[case]
    w = BoxPlotWidget()
    props = {"show_xtable": c["xtable"], "box_group_cols": ["grp", "grp2"] if c["xtable"] else [],
             "show_means": True, "show_q1": True, "show_q3": True}
    w.plot_data(df, c["x"], "y", c["hue"], props)
    render_ok(w)


def test_boxplot_annotations_present_in_all_modes(qapp, df):
    """Mean/Q1/Q3 labels must appear in every grouping mode (used to be missing in some)."""
    from plots.stat_plots import BoxPlotWidget
    props = {"show_means": True, "show_q1": True, "show_q3": True}
    for x, hue, expected in [("None", None, 3), ("grp", None, 9), ("grp", "grp2", 18)]:
        w = BoxPlotWidget()
        w.plot_data(df, x, "y", hue, props)
        assert _count(w, pg.TextItem) == expected, (x, hue)


def test_boxplot_limits(qapp, df):
    from plots.stat_plots import BoxPlotWidget
    w = BoxPlotWidget()
    w.plot_data(df, "grp", "y", None, {"limit_upper": "60", "limit_lower": "40"})
    assert _count(w, pg.InfiniteLine) == 2


def test_boxplot_uses_theme_foreground(qapp, df):
    from plots.stat_plots import BoxPlotWidget
    old = pg.getConfigOption("foreground")
    try:
        pg.setConfigOption("foreground", "w")
        w = BoxPlotWidget()
        w.plot_data(df, "grp", "y", None, {})
        bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
        assert bars and bars[0].opts["pen"].color().name() == "#ffffff"
    finally:
        pg.setConfigOption("foreground", old)


def test_boxplot_xtable_then_plain_resets_axis_size(qapp, df):
    from plots.stat_plots import BoxPlotWidget
    w = BoxPlotWidget()
    w.plot_data(df, "grp", "y", None, {"show_xtable": True, "box_group_cols": ["grp", "grp2"]})
    w.plot_data(df, "grp", "y", None, {})
    assert w.plot_widget.getAxis("left").fixedWidth is None
    assert w.plot_widget.getAxis("bottom").fixedHeight is None


def test_box_stats():
    from plots.stat_plots import box_stats
    data = np.array([1, 2, 3, 4, 5, 100.0])
    s = box_stats(data)
    assert s["med"] == 3.5
    assert s["max_val"] == 5
    assert list(s["outliers"]) == [100.0]


# ---------------------------------------------------------------- Bar / Line
def test_bar_variants(qapp, df):
    from plots.stat_plots import BarPlotWidget
    w = BarPlotWidget()
    w.plot_data(df, "grp", "None", None, {})
    w.plot_data(df, "grp", "y", "grp2", {})
    render_ok(w)
    w.plot_data(df, "grp", "y", None, {"limit_upper": "55"})
    assert _count(w, pg.InfiniteLine) == 1


def test_line_variants(qapp, df):
    from plots.stat_plots import LinePlotWidget
    w = LinePlotWidget()
    w.plot_data(df, "date", "y", None, {})
    w.plot_data(df, "x", "y", "grp", {"limit_lower": "45"})
    render_ok(w)
    assert _count(w, pg.InfiniteLine) == 1


def test_line_categorical_x(qapp, df):
    """Regression: a non-date categorical X used to raise ValueError."""
    from plots.stat_plots import LinePlotWidget
    w = LinePlotWidget()
    w.plot_data(df, "grp", "y", None, {})
    w.plot_data(df, "grp", "y", "grp2", {})
    render_ok(w)


def test_correlation_and_parallel(qapp, df):
    from plots.stat_plots import CorrelationMatrixWidget
    from plots.parallel_plots import ParallelPlotWidget
    c = CorrelationMatrixWidget()
    c.plot_data(df, ["x", "y", "z"], {})
    render_ok(c)
    p = ParallelPlotWidget()
    p.plot_data(df, ["x", "y", "z"], "grp", {})
    render_ok(p)


# ---------------------------------------------------------------- Limits on histogram / theme
def test_histogram_limits_are_vertical(qapp, df):
    from plots.stat_plots import HistogramWidget
    w = HistogramWidget()
    w.plot_data(df, "x", None, {"limit_upper": "14", "limit_lower": "6"})
    lines = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.InfiniteLine)]
    assert len(lines) == 2 and all(l.angle == 90 for l in lines)


def test_theme_apply_to_plots_does_not_raise(qapp, df):
    """Regression: ThemeManager referenced a non-existent main_window.plot_ml."""
    from types import SimpleNamespace
    from plots.fast_plots import ScatterPlotWidget
    from plots.stat_plots import HistogramWidget, BoxPlotWidget, BarPlotWidget, LinePlotWidget, CorrelationMatrixWidget
    from plots.parallel_plots import ParallelPlotWidget
    from plots.outlier_plot import OutlierPlotWidget
    from utils.theme_manager import ThemeManager

    ml = SimpleNamespace(plot_widget=pg.PlotWidget())
    mw = SimpleNamespace(
        plot_scatter=ScatterPlotWidget(), plot_histogram=HistogramWidget(),
        plot_boxplot=BoxPlotWidget(), plot_barplot=BarPlotWidget(),
        plot_lineplot=LinePlotWidget(), plot_parallel=ParallelPlotWidget(),
        plot_corr=CorrelationMatrixWidget(), outlier_plot=OutlierPlotWidget(),
        ml_widgets={"PCA": ml},
    )
    ThemeManager.apply_to_plots(mw)
