"""Tests for the style engine: PlotConfig, ConfigStore, StyleApplier, StyledAxisItem and restyle()."""
import numpy as np
import pyqtgraph as pg
import pytest

from conftest import render_ok
from plots.style import PlotConfig, ConfigStore, app_default


def cfg_for(kind, **edits):
    cfg = PlotConfig(kind=kind)
    for path, value in edits.items():
        obj = cfg
        parts = path.split("__")
        for p in parts[:-1]:
            obj = getattr(obj, p)
        setattr(obj, parts[-1], value)
    return cfg


def make(kind, qapp):
    from plots.fast_plots import ScatterPlotWidget
    from plots.stat_plots import HistogramWidget, BoxPlotWidget, BarPlotWidget, LinePlotWidget
    return {"scatter": ScatterPlotWidget, "hist": HistogramWidget, "box": BoxPlotWidget,
            "bar": BarPlotWidget, "line": LinePlotWidget}[kind]()


def draw(w, kind, df, props):
    if kind == "scatter":
        w.plot_data(df, "x", "y", None, props)
    elif kind == "hist":
        w.plot_data(df, "x", None, props)
    elif kind == "box":
        w.plot_data(df, "grp", "y", None, props)
    elif kind == "bar":
        w.plot_data(df, "grp", "y", None, props)
    else:
        w.plot_data(df, "x", "y", None, props)


KINDS = ["scatter", "hist", "box", "bar", "line"]


# ------------------------------------------------------------------ config model
def test_config_roundtrip_and_tolerant_loader():
    cfg = cfg_for("box", title__text="T", x_axis__min=1.5, y_axis__scale="log", figure__margins=[1, 2, 3, 4])
    again = PlotConfig.from_dict(cfg.to_dict())
    assert again == cfg
    # unknown keys ignored, missing keys keep defaults, tuple margins accepted
    loaded = PlotConfig.from_dict({"kind": "bar", "bogus": 1, "x_axis": {"min": 2, "nope": 3},
                                   "figure": {"margins": (1, 2, 3, 4)}})
    assert loaded.kind == "bar" and loaded.x_axis.min == 2 and loaded.x_axis.decimals == 2
    assert loaded.figure.margins == [1, 2, 3, 4]


def test_from_legacy_mapping():
    cfg = PlotConfig.from_legacy({"custom_title": "A", "custom_xlabel": "B", "custom_ylabel": "C",
                                  "decimals_x": 1, "decimals_y": 3, "show_grid_x": False}, "line")
    assert (cfg.title.text, cfg.x_axis.label, cfg.y_axis.label) == ("A", "B", "C")
    assert (cfg.x_axis.decimals, cfg.y_axis.decimals) == (1, 3)
    assert cfg.x_axis.grid is False and cfg.y_axis.grid is True
    assert PlotConfig.from_legacy({}, "bar").x_axis.grid is False       # bar plot: no vertical grid by default
    style = cfg_for("line", title__text="X")
    assert PlotConfig.from_legacy({"style": style, "custom_title": "ignored"}).title.text == "X"


def test_config_store_defaults_and_json():
    store = ConfigStore()
    c = store.get("box")
    assert c.x_axis.decimals == 0 and c.y_axis.decimals == 0           # panel default
    c.title.text = "mine"
    store.set("box", c)
    assert store.get("box").title.text == "mine"
    assert store.get("scatter").title.text == ""                        # independent per kind
    restored = ConfigStore.from_json(store.to_json())
    assert restored.get("box").title.text == "mine"
    assert store.get("box") is not store.get("box")                     # copies, not shared references


# ------------------------------------------------------------------ applier on every plot type
@pytest.mark.parametrize("kind", KINDS)
def test_title_labels_subtitle_footnote(qapp, df, kind):
    w = make(kind, qapp)
    cfg = cfg_for(kind, title__text="My <title>", subtitle__text="sub line", footnote__text="Source: X",
                  x_axis__label="XL", y_axis__label="YL")
    draw(w, kind, df, {"style": cfg})
    pi = w.plot_widget.getPlotItem()
    assert "My &lt;title&gt;" in pi.titleLabel.text and "sub line" in pi.titleLabel.text
    assert w.plot_widget.getAxis("bottom").labelText == "XL"
    assert w.plot_widget.getAxis("left").labelText == "YL"
    assert "Source: X" in w._style_state["footnote_label"].text
    render_ok(w)


@pytest.mark.parametrize("kind", KINDS)
def test_auto_title_when_empty(qapp, df, kind):
    w = make(kind, qapp)
    draw(w, kind, df, {})
    assert w.plot_widget.getPlotItem().titleLabel.text != ""            # automatic title is shown


@pytest.mark.parametrize("kind", KINDS)
def test_axis_range_reverse_and_grid(qapp, df, kind):
    w = make(kind, qapp)
    cfg = cfg_for(kind, y_axis__min=-5.0, y_axis__max=500.0, y_axis__reverse=True,
                  x_axis__grid=False, y_axis__grid_alpha=0.6)
    draw(w, kind, df, {"style": cfg})
    vb = w.plot_widget.getPlotItem().vb
    lo, hi = vb.viewRange()[1]
    assert (round(lo, 6), round(hi, 6)) == (-5.0, 500.0)
    assert vb.yInverted()
    assert w.plot_widget.getAxis("bottom").grid is False
    assert w.plot_widget.getAxis("left").grid == int(0.6 * 255)


def test_one_sided_range_keeps_auto_for_the_other_side(qapp, df):
    w = make("scatter", qapp)
    draw(w, "scatter", df, {"style": cfg_for("scatter", x_axis__min=0.0)})
    lo, hi = w.plot_widget.getPlotItem().vb.viewRange()[0]
    assert lo == 0.0 and hi > df["x"].max() * 0.99


@pytest.mark.parametrize("kind", KINDS)
def test_background_font_and_margins(qapp, df, kind):
    from plots.style import FontStyle
    w = make(kind, qapp)
    cfg = cfg_for(kind, figure__background="#223344", figure__margins=[10, 11, 12, 13],
                  title__text="T", title__font=FontStyle(size=18, bold=True))
    draw(w, kind, df, {"style": cfg})
    assert w.plot_widget.backgroundBrush().color().name() == "#223344"
    m = w.plot_widget.getPlotItem().layout.getContentsMargins()
    assert [int(v) for v in m] == [10, 11, 12, 13]
    opts = w.plot_widget.getPlotItem().titleLabel.opts
    assert opts["size"] == "18pt" and opts["bold"] is True


# ------------------------------------------------------------------ axis item
def test_tick_formats(qapp):
    from plots.style.axes import StyledAxisItem
    from plots.style import AxisConfig
    ax = StyledAxisItem("left")
    cases = {"fixed": ["1234.50"], "sci": ["1.23e+03"], "percent": ["123450.00%"], "thousands": ["1,234.50"]}
    for fmt, expected in cases.items():
        cfg = AxisConfig(tick_format=fmt, decimals=2)
        if fmt == "sci":
            cfg.decimals = 2
        ax.apply_config(cfg)
        got = ax.tickStrings([1234.5], 1, 1)
        assert got == (["1.23e+03"] if fmt == "sci" else expected), (fmt, got)
    ax.apply_config(AxisConfig(tick_format="date", date_format="%d/%m/%Y"))
    assert ax.tickStrings([0.0], 1, 1)[0].count("/") == 2


def test_minor_ticks_and_major_step(qapp):
    from plots.style.axes import StyledAxisItem
    from plots.style import AxisConfig
    ax = StyledAxisItem("bottom")
    ax.setRange(0, 10)
    ax.apply_config(AxisConfig(minor_ticks=True))
    assert len(ax.tickValues(0, 10, 500)) > 1
    ax.apply_config(AxisConfig(minor_ticks=False))
    assert len(ax.tickValues(0, 10, 500)) == 1
    ax.apply_config(AxisConfig(major_step=2.0, minor_ticks=False))
    spacing, values = ax.tickValues(0, 10, 500)[0]
    assert spacing == 2.0 and list(values) == [0, 2, 4, 6, 8, 10]
    ax.apply_config(AxisConfig())                                          # reset to automatic
    assert ax._tickSpacing is None


@pytest.mark.parametrize("angle", [45, 90, -45])
def test_rotated_tick_labels_render_and_settle(qapp, df, angle):
    w = make("box", qapp)
    draw(w, "box", df, {"style": cfg_for("box", x_axis__tick_rotation=angle)})
    axis = w.plot_widget.getAxis("bottom")
    assert axis.tick_rotation == angle
    w.resize(700, 500); w.show()
    for _ in range(5):                                                      # must not loop forever resizing
        qapp.processEvents()
    h1 = axis.height()
    qapp.processEvents()
    assert axis.height() == h1 and h1 > 0
    render_ok(w)


# ------------------------------------------------------------------ log scale
def test_log_scale_scatter_and_limit_lines(qapp, df):
    w = make("scatter", qapp)
    d = df.copy(); d["y"] = np.abs(d["y"]) + 1
    w.plot_data(d, "x", "y", None, {"style": cfg_for("scatter", y_axis__scale="log"), "limit_upper": "100"})
    assert w.is_log("y") and not w.is_log("x")
    line = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.InfiniteLine)][0]
    assert abs(line.value() - 2.0) < 1e-9                                   # log10(100)
    render_ok(w)
    w.plot_data(d, "x", "y", None, {})                                      # back to linear
    assert not w.is_log("y")


def test_log_scale_ignored_on_unsupported_plots(qapp, df):
    w = make("box", qapp)
    draw(w, "box", df, {"style": cfg_for("box", y_axis__scale="log")})
    assert not w.is_log("y")


def test_log_scale_disables_regression(qapp, df):
    w = make("scatter", qapp)
    d = df.copy(); d["y"] = np.abs(d["y"]) + 1
    w.plot_data(d, "x", "y", None, {"style": cfg_for("scatter", y_axis__scale="log"), "linear_regression": True})
    assert w.auto["title_suffix"] == ""


def test_regression_suffix_in_title(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", None, {"linear_regression": True})
    assert "R²" in w.plot_widget.getPlotItem().titleLabel.text


# ------------------------------------------------------------------ restyle (no data recomputation)
@pytest.mark.parametrize("kind", KINDS)
def test_restyle_does_not_rerender(qapp, df, kind):
    w = make(kind, qapp)
    draw(w, kind, df, {})
    items_before = list(w.plot_widget.getPlotItem().items)
    w._render = lambda *a, **k: pytest.fail("restyle must not re-render data")
    ok = w.restyle({"style": cfg_for(kind, title__text="New", y_axis__label="Other", x_axis__grid=False)})
    assert ok
    pi = w.plot_widget.getPlotItem()
    assert list(pi.items) == items_before
    assert "New" in pi.titleLabel.text and w.plot_widget.getAxis("left").labelText == "Other"
    assert w.plot_widget.getAxis("bottom").grid is False


def test_restyle_requires_render_or_scale_change(qapp, df):
    w = make("scatter", qapp)
    assert w.restyle({}) is False                                            # nothing rendered yet
    draw(w, "scatter", df, {})
    assert w.restyle({"style": cfg_for("scatter", y_axis__scale="log")}) is False   # needs re-render


def test_restyle_keeps_user_zoom_when_range_is_auto(qapp, df):
    w = make("scatter", qapp)
    draw(w, "scatter", df, {})
    vb = w.plot_widget.getPlotItem().vb
    vb.setRange(xRange=(8, 9), padding=0)
    w.restyle({"style": cfg_for("scatter", title__text="zoom stays")})
    assert tuple(round(v, 6) for v in vb.viewRange()[0]) == (8.0, 9.0)


def test_range_back_to_auto_after_fixed(qapp, df):
    w = make("scatter", qapp)
    draw(w, "scatter", df, {"style": cfg_for("scatter", x_axis__min=9.0, x_axis__max=10.0)})
    vb = w.plot_widget.getPlotItem().vb
    assert vb.viewRange()[0] == pytest.approx([9.0, 10.0])
    assert w.restyle({"style": cfg_for("scatter")})
    assert vb.autoRangeEnabled()[0]


def test_theme_colors_follow_config_options(qapp, df):
    old = pg.getConfigOption("foreground")
    try:
        w = make("scatter", qapp)           # (the scatter constructor resets the theme options)
        pg.setConfigOption("foreground", "w")
        draw(w, "scatter", df, {})
        assert w.plot_widget.getAxis("left").pen().color().name() == "#ffffff"
    finally:
        pg.setConfigOption("foreground", old)
