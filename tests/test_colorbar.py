"""Tests for continuous color (colormap + colorbar) on the scatter plot."""
import numpy as np
import pyqtgraph as pg
import pytest

from plots.style import PlotConfig, ColorConfig
from plots.style.series import is_continuous_color, colormap_name
from test_style import make


def cfg_color(**kw):
    cfg = PlotConfig(kind="scatter")
    for k, v in kw.items():
        setattr(cfg.color, k, v)
    return cfg


def colorbars(w):
    return [i for i in w.plot_widget.getPlotItem().layout.items if isinstance(i, pg.ColorBarItem)] \
        if hasattr(w.plot_widget.getPlotItem().layout, "items") else \
        [i for i in w.plot_widget.scene().items() if isinstance(i, pg.ColorBarItem)]


def test_is_continuous_modes(df):
    import pandas as pd
    many = df["x"]                                   # 300 distinct floats
    few = pd.Series([1, 2, 3] * 50)                  # numeric but few distinct values
    text = df["grp"]
    auto = PlotConfig()
    assert is_continuous_color(many, auto) and not is_continuous_color(few, auto) and not is_continuous_color(text, auto)
    cont = cfg_color(mode="continuous")
    assert is_continuous_color(few, cont) and not is_continuous_color(text, cont)       # text is never continuous
    assert not is_continuous_color(many, cfg_color(mode="categorical"))
    assert not is_continuous_color(pd.Series([True, False] * 20), cont)
    assert is_continuous_color(None, cont) is False
    assert colormap_name(cfg_color(colormap="plasma", reverse=True)) == "plasma_r"


def test_color_config_roundtrip():
    cfg = cfg_color(mode="continuous", colormap="coolwarm", reverse=True, vmin=1.0, vmax=9.0, label="Temp")
    assert PlotConfig.from_dict(cfg.to_dict()) == cfg
    assert PlotConfig.from_dict({"kind": "scatter"}).color == ColorConfig()               # older configs


def test_scatter_continuous_draws_colorbar_and_per_point_colors(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "z", {"style": cfg_color(vmin=-2.0, vmax=2.0, label="Z value")})
    bar = w._colorbar
    assert bar is not None and bar.values == (-2.0, 2.0)
    plots = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.PlotDataItem)]
    assert len(plots) == 1                                                                   # one series
    brushes = plots[0].opts["symbolBrush"]
    assert len(brushes) == len(df) and len({b.color().name() for b in brushes}) > 20         # many colors
    assert w.plot_widget.getPlotItem().legend is None or not w.plot_widget.getPlotItem().legend.items
    from conftest import render_ok
    render_ok(w)


def test_continuous_scale_limits_clip_and_default_range(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "z", {})
    assert w._colorbar.values == (pytest.approx(df["z"].min()), pytest.approx(df["z"].max()))
    w.plot_data(df, "x", "y", "z", {"style": cfg_color(vmin=5.0, vmax=5.0)})                 # degenerate range handled
    assert w._colorbar.values[1] > w._colorbar.values[0]


def test_colorbar_is_removed_when_leaving_continuous_mode(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "z", {})
    old_bar = w._colorbar
    assert old_bar is not None and old_bar.scene() is not None
    w.plot_data(df, "x", "y", "grp", {})                                                     # categorical
    assert w._colorbar is None and old_bar.scene() is None
    assert len(w.plot_widget.getPlotItem().legend.items) == 3
    w.plot_data(df, "x", "y", None, {})                                                      # no color
    assert w._colorbar is None
    w.plot_data(df, "x", "y", "z", {})
    w.plot_data(df, "x", "y", "z", {})                                                       # repeat: single bar
    assert w._colorbar is not None
    bars = [i for i in w.plot_widget.scene().items() if isinstance(i, pg.ColorBarItem)]
    assert len(bars) == 1


def test_continuous_with_categorical_override_and_log_scale(qapp, df):
    import numpy as np
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "z", {"style": cfg_color(mode="categorical")})
    assert w._colorbar is None                                                               # forced categorical
    d = df.copy(); d["y"] = np.abs(d["y"]) + 1
    cfg = cfg_color(mode="continuous"); cfg.y_axis.scale = "log"
    w.plot_data(d, "x", "y", "z", {"style": cfg})
    assert w._colorbar is not None and w.is_log("y")


def test_restyle_keeps_colorbar(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", "z", {})
    bar = w._colorbar
    cfg = cfg_color(); cfg.title.text = "New title"
    assert w.restyle({"style": cfg})
    assert w._colorbar is bar


def test_panel_color_section_roundtrip_and_visibility(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel(); panel.show()
    cfg = cfg_color(mode="continuous", colormap="plasma", reverse=True, vmin=-1.5, vmax=2.5, label="Temp")
    panel.load_config(cfg)
    assert panel.build_config("scatter").color == cfg.color
    panel.update_visibility(0)
    assert panel.sec_color.isVisibleTo(panel)
    panel.update_visibility(2)
    assert not panel.sec_color.isVisibleTo(panel)


def test_main_window_continuous_color_has_no_series_rows(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x"); w.combo_y.setCurrentText("y")
    w.combo_color.setCurrentText("z")                                                         # numeric, many values
    w.update_plot()
    assert w.props_panel.cat_color_pickers == {} and not w.props_panel.sec_series.isVisible()
    assert w.plot_scatter._colorbar is not None
    w.combo_color.setCurrentText("grp")
    w.update_plot()
    assert len(w.props_panel.cat_color_pickers) == 3 and w.plot_scatter._colorbar is None
    # switching the mode in the panel re-renders (not just restyles)
    w.combo_color.setCurrentText("z")
    w.update_plot()
    from utils.i18n import set_combo_by_value
    set_combo_by_value(w.props_panel.combo_color_mode, "categorical")
    w._props_timer.stop(); w._flush_properties()
    assert w.plot_scatter._colorbar is None and len(w.props_panel.cat_color_pickers) == 300
