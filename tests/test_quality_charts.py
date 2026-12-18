"""Tests for Phase 7: Minitab-style Control Chart (I-MR) and Normal Probability Plot."""
import numpy as np
import pandas as pd
import pyqtgraph as pg
import pytest

from conftest import render_ok
from plots.stats_overlays import imr_stats, normal_probability_stats
from plots.quality_plots import ControlChartWidget, ProbabilityPlotWidget
from plots.style import PlotConfig


def test_imr_stats_detects_out_of_control_points():
    rng = np.random.default_rng(0)
    vals = rng.normal(50.0, 1.0, 40)
    vals[15] = 65.0          # clear out-of-control spike
    res = imr_stats(vals)
    assert res is not None
    assert res["i_lcl"] < res["x_bar"] < res["i_ucl"]
    assert res["mr_lcl"] == 0.0 and res["mr_ucl"] > res["mr_bar"]
    assert 15 in res["i_ooc"]
    assert len(res["mr_ooc"]) >= 1
    assert imr_stats([1.0, 2.0]) is None


def test_normal_probability_stats_normal_vs_skewed():
    rng = np.random.default_rng(1)
    norm_data = rng.normal(100.0, 5.0, 150)
    res_n = normal_probability_stats(norm_data)
    assert res_n is not None and res_n["p_value"] > 0.05 and res_n["ad"] < 1.0
    assert np.all(res_n["x_hi"] > res_n["x_lo"])

    skew_data = rng.exponential(scale=10.0, size=150)
    res_s = normal_probability_stats(skew_data)
    assert res_s is not None and res_s["p_value"] < 0.05 and res_s["ad"] > res_n["ad"]


def test_control_chart_widget_renders_and_restyles(qapp, df):
    d = df.copy()
    d.loc[10, "y"] = 120.0   # out-of-control point
    w = ControlChartWidget()
    w.plot_data(d, "y", {})
    i_lines = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.InfiniteLine)]
    mr_lines = [i for i in w.mr_plot_widget.getPlotItem().items if isinstance(i, pg.InfiniteLine)]
    assert len(i_lines) == 3 and len(mr_lines) == 3
    render_ok(w)

    cfg = PlotConfig(kind="imr"); cfg.title.text = "Custom I-MR"
    assert w.restyle({"style": cfg})
    assert "Custom I-MR" in w.plot_widget.getPlotItem().titleLabel.text


def test_probability_plot_widget_renders_with_ad_box(qapp, df):
    w = ProbabilityPlotWidget()
    w.plot_data(df, "y", {})
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert any("AD:" in t.toPlainText() and "P-Value:" in t.toPlainText() for t in texts)
    assert w.plot_widget.getAxis("left")._tickLevels is not None
    render_ok(w)


def test_main_window_quality_tabs(qapp, main_window):
    w = main_window
    assert w.tab_widget.count() == 12
    w.tab_widget.setCurrentIndex(7)    # Control Chart (I-MR)
    w.combo_y.setCurrentText("y")
    w.update_plot()
    assert w.get_current_plot_widget() is w.plot_imr

    w.tab_widget.setCurrentIndex(8)    # Probability Plot
    w.update_plot()
    assert w.get_current_plot_widget() is w.plot_probplot
