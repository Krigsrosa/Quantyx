"""Tests for legend configuration and category palettes."""
import pyqtgraph as pg
import pytest

from plots.style import PlotConfig, palette_colors, PALETTES
from test_style import make, cfg_for


def hue_draw(w, kind, df, props):
    if kind == "scatter":
        w.plot_data(df, "x", "y", "grp", props)
    elif kind == "line":
        w.plot_data(df, "x", "y", "grp", props)
    elif kind == "bar":
        w.plot_data(df, "grp", "y", "grp2", props)
    elif kind == "hist":
        w.plot_data(df, "x", "grp", props)
    else:
        w.plot_data(df, "grp", "y", "grp2", props)


KINDS = ["scatter", "hist", "box", "bar", "line"]


@pytest.mark.parametrize("kind", KINDS)
def test_legend_hidden_and_shown(qapp, df, kind):
    w = make(kind, qapp)
    hue_draw(w, kind, df, {"style": cfg_for(kind)})
    legend = w.plot_widget.getPlotItem().legend
    assert legend is not None and legend.isVisible() is not False and len(legend.items) > 0
    w.restyle({"style": cfg_for(kind, legend__show=False)})
    assert legend.isVisible() is False
    w.restyle({"style": cfg_for(kind, legend__show=True)})
    assert legend.isVisible() is True


@pytest.mark.parametrize("pos", ["top-right", "top-left", "bottom-right", "bottom-left"])
def test_legend_position(qapp, df, pos):
    w = make("scatter", qapp)
    hue_draw(w, "scatter", df, {"style": cfg_for("scatter", legend__position=pos)})
    legend = w.plot_widget.getPlotItem().legend
    right, bottom = pos.endswith("right"), pos.startswith("bottom")
    expected = (1 if right else 0, 1 if bottom else 0)
    assert tuple(legend._GraphicsWidgetAnchor__itemAnchor) == expected
    assert tuple(legend._GraphicsWidgetAnchor__parentAnchor) == expected


def test_legend_font_columns_frame(qapp, df):
    w = make("scatter", qapp)
    hue_draw(w, "scatter", df, {"style": cfg_for("scatter", legend__font_size=14.0, legend__columns=2,
                                                 legend__frame=False)})
    legend = w.plot_widget.getPlotItem().legend
    assert legend.labelTextSize() == "14pt"
    assert legend.columnCount == 2
    assert legend.pen().style() == pg.mkPen(None).style()


def test_legend_defaults_do_not_break_plots_without_legend(qapp, df):
    w = make("box", qapp)
    w.plot_data(df, "grp", "y", None, {})            # no legend item exists
    w.restyle({"style": cfg_for("box", legend__show=False)})


def test_legend_config_roundtrip():
    cfg = cfg_for("bar", legend__position="bottom-right", legend__columns=3, legend__font_size=11.0)
    assert PlotConfig.from_dict(cfg.to_dict()) == cfg
    old = PlotConfig.from_dict({"kind": "bar"})      # config saved before legends existed
    assert old.legend.show and old.legend.position == "top-left"


# ------------------------------------------------------------------ palettes
def test_palette_colors_cycle_and_continuous():
    c = palette_colors("Colorblind (Okabe-Ito)", 10)
    assert len(c) == 10 and c[0] == c[8] and len(set(c[:8])) == 8
    v = palette_colors("viridis", 4)
    assert len(set(v)) == 4 and all(x.startswith("#") and len(x) == 7 for x in v)
    assert palette_colors("does-not-exist", 3) == PALETTES["Tab10"][:3]
    assert palette_colors("Tab10", 0) == []


def test_panel_palette_and_color_persistence(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    panel.update_categorical_colors(["A", "B", "C"])
    assert panel.cat_color_pickers["A"].color == PALETTES["Tab10"][0]
    # a manual color survives a refresh with the same categories...
    panel.cat_color_pickers["B"].color = "#123456"
    panel.update_categorical_colors(["A", "B", "C", "D"])
    assert panel.cat_color_pickers["B"].color == "#123456"
    assert panel.cat_color_pickers["D"].color == PALETTES["Tab10"][3]
    # ...but changing the palette resets everything
    panel.combo_cat_palette.setCurrentText("Colorblind (Okabe-Ito)")
    assert panel.cat_color_pickers["B"].color == PALETTES["Colorblind (Okabe-Ito)"][1]
    assert panel.get_current_properties()["cat_colors"]["A"] == PALETTES["Colorblind (Okabe-Ito)"][0]


def test_panel_legend_roundtrip(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    cfg = PlotConfig(kind="line")
    cfg.legend.show = False; cfg.legend.position = "bottom-left"; cfg.legend.columns = 2
    cfg.legend.font_size = 12.0; cfg.legend.frame = False
    panel.load_config(cfg)
    assert panel.build_config("line").legend == cfg.legend


def test_hue_plots_use_palette_colors(qapp, df):
    w = make("scatter", qapp)
    colors = {"A": "#ff0000", "B": "#00ff00", "C": "#0000ff"}
    w.plot_data(df, "x", "y", "grp", {"cat_colors": colors})
    brushes = {i.name(): i.opts["symbolBrush"].color().name() for i in w.plot_widget.getPlotItem().items
               if hasattr(i, "name") and i.name()}
    assert brushes == colors
