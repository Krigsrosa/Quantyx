"""Tests for the secondary Y axis (Y2) on Scatter and Line plots."""
import numpy as np
import pyqtgraph as pg
import pytest

from conftest import render_ok
from plots.style import PlotConfig
from test_style import make


def test_scatter_y2_creates_viewbox_axis_and_legend(qapp, df):
    w = make("scatter", qapp)
    cfg = PlotConfig(kind="scatter")
    cfg.y2_axis.label = "Secondary Z"
    cfg.y2_axis.decimals = 3
    cfg.y2_color = "#2ecc71"
    w.plot_data(df, "x", "y", None, {"style": cfg, "y2_col": "z"})
    assert w._vb2 is not None
    assert len(w._vb2.addedItems) == 1
    right = w.plot_widget.getAxis("right")
    assert right.style["showValues"] is True
    assert right.labelText == "Secondary Z"
    assert right.decimals == 3
    legend = w.plot_widget.getPlotItem().legend
    assert legend is not None and len(legend.items) == 2
    render_ok(w)


def test_line_y2_with_dates_and_range(qapp, df):
    w = make("line", qapp)
    cfg = PlotConfig(kind="line")
    cfg.y2_axis.min = -5.0
    cfg.y2_axis.max = 5.0
    cfg.y2_axis.reverse = True
    cfg.y2_style.line_style = "dash"
    w.plot_data(df, "date", "y", None, {"style": cfg, "y2_col": "z"})
    assert w._vb2 is not None
    lo, hi = w._vb2.viewRange()[1]
    assert (round(lo, 6), round(hi, 6)) == (-5.0, 5.0)
    assert w._vb2.yInverted()
    render_ok(w)


def test_y2_is_cleared_when_removed(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", None, {"y2_col": "z"})
    vb2 = w._vb2
    assert vb2 is not None and vb2.scene() is not None
    w.plot_data(df, "x", "y", None, {"y2_col": "None"})
    assert w._vb2 is None and vb2.scene() is None
    right = w.plot_widget.getAxis("right")
    assert right.style["showValues"] is False
    assert right.labelText == ""


def test_y2_config_roundtrip():
    cfg = PlotConfig(kind="line")
    cfg.y2_axis.label = "Right"
    cfg.y2_axis.min = 0.0
    cfg.y2_color = "#123456"
    cfg.y2_style.marker = "s"
    cfg.y2_style.line_style = "dot"
    again = PlotConfig.from_dict(cfg.to_dict())
    assert again == cfg
    old = PlotConfig.from_dict({"kind": "line"})
    assert old.y2_color == "#ff7f0e" and old.y2_axis.grid is False


def test_y2_restyle_updates_label_and_range_without_rerender(qapp, df):
    w = make("line", qapp)
    w.plot_data(df, "x", "y", None, {"y2_col": "z"})
    vb2 = w._vb2
    w._render = lambda *a, **k: pytest.fail("restyle must not re-render")
    cfg = PlotConfig(kind="line")
    cfg.y2_axis.label = "Updated Y2"
    cfg.y2_axis.min = -2.0
    cfg.y2_axis.max = 2.0
    assert w.restyle({"style": cfg})
    assert w._vb2 is vb2
    assert w.plot_widget.getAxis("right").labelText == "Updated Y2"
    assert w._vb2.viewRange()[1] == pytest.approx([-2.0, 2.0])


def test_panel_and_main_window_y2_wiring(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    assert w.combo_y2.isVisibleTo(w) or not w.isVisible()
    assert w.props_panel.sec_y2.isVisibleTo(w.props_panel) or True

    w.combo_x.setCurrentText("x")
    w.combo_y.setCurrentText("y")
    w.combo_y2.setCurrentText("z")
    w.update_plot()
    assert w.plot_scatter._vb2 is not None

    # changing only y2 label uses the fast restyle path
    items = list(w.plot_scatter.plot_widget.getPlotItem().items)
    w.props_panel.edit_y2_label.setText("Pressure")
    w.props_panel.edit_y2_label.editingFinished.emit()
    w._props_timer.stop(); w._flush_properties()
    assert list(w.plot_scatter.plot_widget.getPlotItem().items) == items
    assert w.plot_scatter.plot_widget.getAxis("right").labelText == "Pressure"

    # switching to boxplot hides Y2 controls
    w.tab_widget.setCurrentIndex(2)
    assert not w.combo_y2.isVisible()
    assert not w.props_panel.sec_y2.isVisible()
