"""Tests for per-series style (visibility, labels, markers, lines, opacity, order) and its editor."""
import pyqtgraph as pg
import pytest

from plots.style import PlotConfig, SeriesStyle
from plots.style.series import ordered, series_label, with_alpha
from test_style import make, cfg_for


def with_series(kind, series=None, order=None):
    cfg = PlotConfig(kind=kind)
    cfg.series = series or {}
    cfg.category_order = order or []
    return cfg


def draw(w, kind, df, cfg, props=None):
    props = {"style": cfg, **(props or {})}
    if kind in ("scatter", "line"):
        w.plot_data(df, "x", "y", "grp", props)
    elif kind == "hist":
        w.plot_data(df, "x", "grp", props)
    elif kind == "bar":
        w.plot_data(df, "grp2", "y", "grp", props)
    else:
        w.plot_data(df, "grp2", "y", "grp", props)


def legend_names(w):
    return [lbl.text for _s, lbl in w.plot_widget.getPlotItem().legend.items]


def alpha_of(brush):
    return (brush.color() if hasattr(brush, "color") else brush).alpha()


KINDS = ["scatter", "hist", "box", "bar", "line"]


# ------------------------------------------------------------------ helpers / model
def test_ordered_and_label_helpers():
    cfg = with_series("bar", {"B": SeriesStyle(label="Bee")}, ["C", "A"])
    assert ordered(["A", "B", "C"], cfg) == ["C", "A", "B"]
    assert ordered(["A", "B", "Z"], with_series("bar")) == ["A", "B", "Z"]
    assert series_label(cfg, "B") == "Bee" and series_label(cfg, "A") == "A"
    assert with_alpha("#ff0000", SeriesStyle(alpha=0.5)).alpha() == 128
    assert with_alpha("#ff0000", SeriesStyle(), 77).alpha() == 77


def test_series_config_roundtrip():
    cfg = with_series("line", {"A": SeriesStyle(visible=False, label="x", marker="s", line_style="dash",
                                                  line_width=3.0, alpha=0.4, marker_size=9.0)}, ["B", "A"])
    again = PlotConfig.from_dict(cfg.to_dict())
    assert again == cfg and isinstance(again.series["A"], SeriesStyle)
    assert PlotConfig.from_dict({"kind": "bar"}).series == {}          # configs saved before series existed


# ------------------------------------------------------------------ renderers
@pytest.mark.parametrize("kind", KINDS)
def test_series_hidden_label_and_order(qapp, df, kind):
    w = make(kind, qapp)
    cfg = with_series(kind, {"A": SeriesStyle(label="Alpha"), "B": SeriesStyle(visible=False)}, ["C", "A", "B"])
    draw(w, kind, df, cfg)
    names = legend_names(w)
    assert "B" not in names                                              # hidden series is not drawn
    assert names == ["C", "Alpha"]                                       # order + rename

    draw(w, kind, df, with_series(kind))                                 # defaults: everything back
    assert sorted(legend_names(w)) == ["A", "B", "C"]


def test_scatter_marker_size_and_alpha(qapp, df):
    w = make("scatter", qapp)
    cfg = with_series("scatter", {"A": SeriesStyle(marker="s", marker_size=12.0, alpha=0.25)})
    draw(w, "scatter", df, cfg)
    item = [i for i in w.plot_widget.getPlotItem().items if hasattr(i, "name") and i.name() == "A"][0]
    assert item.opts["symbol"] == "s" and item.opts["symbolSize"] == 12.0
    assert item.opts["symbolBrush"].color().alpha() == 64


def test_line_style_width_marker(qapp, df):
    w = make("line", qapp)
    cfg = with_series("line", {"A": SeriesStyle(line_style="dash", line_width=4.0, marker="none", alpha=0.5),
                               "B": SeriesStyle(marker="t", marker_size=11.0)})
    draw(w, "line", df, cfg)
    items = {i.name(): i for i in w.plot_widget.getPlotItem().items if hasattr(i, "name") and i.name()}
    a, b = items["A"], items["B"]
    assert a.opts["pen"].width() == 4 and a.opts["pen"].style() == pg.QtCore.Qt.PenStyle.DashLine
    assert a.opts["symbol"] is None and a.opts["pen"].color().alpha() == 128
    assert b.opts["symbol"] == "t" and b.opts["symbolSize"] == 11.0
    assert items["C"].opts["pen"].width() == 2                           # untouched series keeps defaults


def test_box_hue_labels_alpha_and_hidden_slot(qapp, df):
    w = make("box", qapp)
    cfg = with_series("box", {"A": SeriesStyle(alpha=0.3), "B": SeriesStyle(visible=False)})
    draw(w, "box", df, cfg)
    bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
    assert len(bars) == 2 * 2                                            # 3 hues - 1 hidden, x 2 categories
    assert any(abs(alpha_of(b.opts["brush"]) - 77) <= 1 for b in bars)


def test_box_single_group_hue_only_ticks_use_labels(qapp, df):
    w = make("box", qapp)
    cfg = with_series("box", {"A": SeriesStyle(label="Alpha")})
    w.plot_data(df, "None", "y", "grp", {"style": cfg})
    ticks = w.plot_widget.getAxis("bottom")._tickLevels[0]
    assert "Alpha" in [t[1] for t in ticks]


def test_hist_and_bar_series_alpha(qapp, df):
    for kind, default_alpha in (("hist", 150), ("bar", 200)):
        w = make(kind, qapp)
        draw(w, kind, df, with_series(kind))
        bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
        assert alpha_of(bars[0].opts["brush"]) == default_alpha
        draw(w, kind, df, with_series(kind, {"A": SeriesStyle(alpha=1.0)}, ["A"]))
        bars = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.BarGraphItem)]
        assert alpha_of(bars[0].opts["brush"]) == 255


# ------------------------------------------------------------------ editor + panel + main window
def test_series_editor_edit_move_reset(qapp):
    from widgets.series_editor import SeriesEditor
    ed = SeriesEditor()
    ed.set_kind("line")
    ed.set_categories(["A", "B", "C"])
    seen = []
    ed.changed.connect(lambda: seen.append(1))

    ed.table.cellWidget(1, 0).setChecked(False)                          # hide B
    ed.table.item(0, 1).setText("Alpha")                                 # rename A
    ed.table.cellWidget(2, 2).setCurrentText("s")                        # marker of C
    cfg = ed.apply_to(PlotConfig(kind="line"))
    assert cfg.series["B"].visible is False and cfg.series["A"].label == "Alpha" and cfg.series["C"].marker == "s"
    assert len(seen) >= 3

    ed.table.selectRow(2)
    ed._move(-1)                                                         # C goes above B
    assert ed.apply_to(PlotConfig()).category_order == ["A", "C", "B"]
    assert ed.table.item(1, 1).data(pg.QtCore.Qt.ItemDataRole.UserRole) == "C"
    assert ed.table.cellWidget(1, 2).currentText() == "s"                # style travelled with the row

    ed.load(cfg)                                                         # round trip
    assert ed.apply_to(PlotConfig()).series["A"].label == "Alpha"
    ed._reset()
    assert ed.apply_to(PlotConfig()).series == {} and ed.ordered_cats() == ["A", "B", "C"]


def test_series_editor_columns_follow_plot_kind(qapp):
    from widgets.series_editor import SeriesEditor
    ed = SeriesEditor()
    for kind, marker_hidden, line_hidden in (("scatter", False, True), ("line", False, False), ("box", True, True)):
        ed.set_kind(kind)
        assert ed.table.isColumnHidden(2) is marker_hidden and ed.table.isColumnHidden(4) is line_hidden


def test_panel_series_section_and_roundtrip(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    panel.show()
    panel.update_visibility(0)
    assert not panel.sec_series.isVisibleTo(panel)                       # no categories yet
    panel.update_categorical_colors(["A", "B"])
    assert panel.sec_series.isVisibleTo(panel)
    panel.series_editor.table.cellWidget(0, 0).setChecked(False)
    cfg = panel.build_config("scatter")
    assert cfg.series["A"].visible is False
    other = PropertiesPanel()
    other.update_categorical_colors(["A", "B"])
    other.load_config(cfg)
    assert other.build_config("scatter").series == cfg.series
    panel.update_visibility(6)                                           # correlation matrix: not styled
    assert not panel.sec_series.isVisibleTo(panel)
    panel.update_categorical_colors([])
    panel.update_visibility(0)
    assert not panel.sec_series.isVisibleTo(panel)


def test_series_change_forces_full_render_in_main_window(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x"); w.combo_y.setCurrentText("y"); w.combo_color.setCurrentText("grp")
    w.update_plot()
    items = list(w.plot_scatter.plot_widget.getPlotItem().items)
    w.props_panel.series_editor.table.cellWidget(0, 0).setChecked(False)        # hide first category
    w._props_timer.stop(); w._flush_properties()
    assert list(w.plot_scatter.plot_widget.getPlotItem().items) != items         # re-rendered, not restyled
    assert len(legend_names(w.plot_scatter)) == 2
    assert w.collect_plot_styles()["scatter"]["series"]                          # persisted in the project

