"""Tests for Phase 3: plot-specific options (Scatter, Box, Bar, Hist, Line) and Facets (Panel by)."""
import numpy as np
import pyqtgraph as pg
import pytest

from conftest import render_ok
from plots.style import PlotConfig
from test_style import make


def cfg_opts(kind, **opts):
    cfg = PlotConfig(kind=kind)
    cfg.options = opts
    return cfg


# ------------------------------------------------------------------ Scatter
def test_scatter_bubble_jitter_labels_and_edge(qapp, df):
    w = make("scatter", qapp)
    sub = df.head(40).copy()
    sub["sz"] = np.linspace(10, 100, len(sub))
    cfg = cfg_opts("scatter", size_col="sz", size_min=5, size_max=20, jitter_x=0.1, jitter_y=0.05,
                   marker="s", alpha=0.6, edge=True, label_col="grp")
    w.plot_data(sub, "x", "y", None, {"style": cfg})
    plots = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.PlotDataItem)]
    assert len(plots) == 1
    sizes = plots[0].opts["symbolSize"]
    assert isinstance(sizes, np.ndarray) and sizes.min() == pytest.approx(5.0) and sizes.max() == pytest.approx(20.0)
    assert plots[0].opts["symbol"] == "s"
    # jitter moved points away from exact x
    assert not np.allclose(plots[0].xData, sub["x"].to_numpy())
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert len(texts) == len(sub)
    render_ok(w)


def test_scatter_bubble_with_hue_and_continuous(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "grp", {"style": cfg_opts("scatter", size_col="z", size_min=4, size_max=16)})
    w.plot_data(df, "x", "y", "z", {"style": cfg_opts("scatter", size_col="z", size_min=4, size_max=16)})
    assert w._colorbar is not None
    render_ok(w)


# ------------------------------------------------------------------ Boxplot
def test_boxplot_whisker_modes():
    from plots.plot_utils import box_stats
    data = np.array([1.0, 2, 3, 4, 5, 6, 7, 8, 9, 100.0])
    s_mm = box_stats(data, whisker_mode="min-max")
    assert s_mm["min_val"] == 1.0 and s_mm["max_val"] == 100.0 and len(s_mm["outliers"]) == 0
    s_p = box_stats(data, whisker_mode="p10-p90")
    assert s_p["max_val"] < 100.0 and len(s_p["outliers"]) >= 1


def test_boxplot_advanced_options_and_horizontal(qapp, df):
    w = make("box", qapp)
    cfg = cfg_opts("box", whisker_mode="p5-p95", box_width=0.6, mean_marker=True, connect_means=True,
                   show_points=True, show_outliers=False, show_n=True, sort_by="median_desc")
    w.plot_data(df, "grp", "y", None, {"style": cfg})
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert any(t.toPlainText().startswith("n=") for t in texts)
    render_ok(w)

    # horizontal mode puts category ticks on the left axis and limit lines vertically
    cfg_h = cfg_opts("box", horizontal=True, mean_marker=True, connect_means=True, show_n=True)
    w.plot_data(df, "grp", "y", None, {"style": cfg_h, "limit_upper": "60"})
    assert w.plot_widget.getAxis("left")._tickLevels is not None
    lines = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.InfiniteLine)]
    assert len(lines) == 1 and lines[0].angle == 90
    render_ok(w)


# ------------------------------------------------------------------ Bar Plot
@pytest.mark.parametrize("agg", ["mean", "median", "sum", "count", "min", "max", "std"])
def test_bar_aggregations(qapp, df, agg):
    w = make("bar", qapp)
    w.plot_data(df, "grp", "y", None, {"style": cfg_opts("bar", agg=agg)})
    bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
    assert len(bars) == 1


@pytest.mark.parametrize("err", ["sd", "sem", "ci95", "minmax"])
def test_bar_error_bars_and_labels(qapp, df, err):
    w = make("bar", qapp)
    w.plot_data(df, "grp", "y", None, {"style": cfg_opts("bar", error_bars=err, show_values=True, sort_by="value_desc")})
    curves = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.PlotCurveItem)]
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert len(curves) == 1 and len(texts) == 3
    render_ok(w)


@pytest.mark.parametrize("mode", ["stacked", "stacked_100", "grouped"])
def test_bar_hue_modes_and_horizontal(qapp, df, mode):
    w = make("bar", qapp)
    w.plot_data(df, "grp", "y", "grp2", {"style": cfg_opts("bar", bar_mode=mode, horizontal=(mode == "stacked_100"),
                                                           error_bars="sd" if mode == "grouped" else "none",
                                                           show_values=True)})
    bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
    assert len(bars) == 2
    render_ok(w)


# ------------------------------------------------------------------ Histogram
@pytest.mark.parametrize("norm", ["count", "percent", "density", "cumulative"])
@pytest.mark.parametrize("fit", ["none", "normal", "kde"])
def test_histogram_norm_and_fits(qapp, df, norm, fit):
    w = make("hist", qapp)
    w.plot_data(df, "x", None, {"style": cfg_opts("hist", bin_method="fixed", bins=15, norm=norm, fit=fit)})
    curves = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.PlotCurveItem)]
    assert (len(curves) == 1) == (fit != "none")


@pytest.mark.parametrize("mode", ["overlay", "stacked", "dodged"])
def test_histogram_hue_modes(qapp, df, mode):
    w = make("hist", qapp)
    w.plot_data(df, "x", "grp", {"style": cfg_opts("hist", bin_method="fixed", bins=12, hist_mode=mode, fit="normal")})
    bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
    assert len(bars) == 3
    render_ok(w)


# ------------------------------------------------------------------ Line Plot
def test_line_agg_band_step_area_rolling_extrema(qapp, df):
    w = make("line", qapp)
    # agg + spread band
    w.plot_data(df, "grp", "y", None, {"style": cfg_opts("line", agg="mean", band="sd")})
    fills = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.FillBetweenItem)]
    assert len(fills) == 1

    # step + rolling + extrema
    w.plot_data(df, "date", "y", None, {"style": cfg_opts("line", line_mode="step", rolling=5, highlight_extrema=True)})
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert len(texts) == 2

    # area mode with hue
    w.plot_data(df, "x", "y", "grp", {"style": cfg_opts("line", line_mode="area", line_style="dash", marker="none")})
    render_ok(w)


# ------------------------------------------------------------------ Options editor + Config roundtrip
def test_plot_options_editor_roundtrip_all_kinds(qapp):
    from widgets.plot_options_editor import PlotOptionsEditor
    ed = PlotOptionsEditor()
    ed.set_columns(["x", "y", "grp"], ["x", "y", "z"])
    samples = {
        "scatter": {"size_col": "z", "jitter_x": 0.1, "marker": "s", "edge": True},
        "box": {"whisker_mode": "p5-p95", "horizontal": True, "show_n": True, "sort_by": "median_asc"},
        "bar": {"agg": "sum", "error_bars": "ci95", "bar_mode": "stacked", "show_values": True},
        "hist": {"bin_method": "fixed", "bins": 30, "norm": "density", "fit": "kde"},
        "line": {"agg": "mean", "band": "minmax", "line_mode": "area", "rolling": 7, "highlight_extrema": True},
    }
    for kind, opts in samples.items():
        ed.set_kind(kind)
        ed.load_options(kind, opts)
        got = ed.get_options(kind)
        for k, v in opts.items():
            assert got[k] == v, (kind, k, got)
        cfg = cfg_opts(kind, **got)
        assert PlotConfig.from_dict(cfg.to_dict()) == cfg


# ------------------------------------------------------------------ Facets (Panel by)
def test_facet_container_render_restyle_and_clear(qapp, df):
    from plots.facet_container import FacetContainer
    from plots.fast_plots import ScatterPlotWidget
    primary = ScatterPlotWidget()
    fc = FacetContainer(primary, ScatterPlotWidget)

    fc.render(df, "grp", lambda w, d, p: w.plot_data(d, "x", "y", None, p), {})
    assert fc.is_faceted and len(fc.facet_widgets) == 3
    render_ok(fc)

    # restyle updates all facet panels without rebuilding them
    panels_before = list(fc.facet_widgets)
    cfg = PlotConfig(kind="scatter"); cfg.x_axis.grid = False
    assert fc.restyle({"style": cfg})
    assert fc.facet_widgets == panels_before
    assert all(w.plot_widget.getAxis("bottom").grid is False for w in fc.facet_widgets)

    # turning facets off returns to primary widget
    fc.render(df, "None", lambda w, d, p: w.plot_data(d, "x", "y", None, p), {})
    assert not fc.is_faceted and len(fc.facet_widgets) == 0


def test_main_window_facets_across_tabs(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x")
    w.combo_y.setCurrentText("y")
    w.combo_panel.setCurrentText("grp")
    w.update_plot()
    assert w.facet_scatter.is_faceted and len(w.facet_scatter.facet_widgets) == 3
    assert w.get_current_plot_widget() is w.facet_scatter

    w.tab_widget.setCurrentIndex(2)    # Boxplot faceted by grp2
    w.combo_x.setCurrentText("grp")
    w.combo_y.setCurrentText("y")
    w.combo_panel.setCurrentText("grp2")
    w.update_plot()
    assert w.facet_boxplot.is_faceted and len(w.facet_boxplot.facet_widgets) == 2

    w.combo_panel.setCurrentText("None")
    w.update_plot()
    assert not w.facet_boxplot.is_faceted
    assert w.get_current_plot_widget() is w.plot_boxplot
