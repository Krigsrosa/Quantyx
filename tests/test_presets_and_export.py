"""Tests for Phase 6: local style presets, Matplotlib publication exporter (PNG/SVG/PDF/bytes) and dialog."""
import os
import pytest

from plots.style import (PlotConfig, Annotation, BUILTIN_PRESETS,
                         list_all_presets, load_preset, save_user_preset, delete_user_preset)
from exports.mpl_renderer import build_figure, export_figure, figure_to_png_bytes


# ------------------------------------------------------------------ Presets
@pytest.mark.parametrize("name", BUILTIN_PRESETS)
def test_builtin_presets_load(name):
    cfg = load_preset(name, "scatter")
    assert isinstance(cfg, PlotConfig) and cfg.kind == "scatter"


def test_user_preset_save_list_load_delete(tmp_path):
    sdir = str(tmp_path)
    cfg = PlotConfig(kind="box")
    cfg.figure.background = "#f5f5dc"
    cfg.y_axis.grid_style = "dash"

    save_user_preset("My Corporate Style", cfg, styles_dir=sdir)
    assert "My Corporate Style" in list_all_presets(styles_dir=sdir)

    loaded = load_preset("My Corporate Style", "line", styles_dir=sdir)
    assert loaded.figure.background == "#f5f5dc" and loaded.y_axis.grid_style == "dash"
    assert loaded.kind == "line"

    assert delete_user_preset("My Corporate Style", styles_dir=sdir) is True
    assert "My Corporate Style" not in list_all_presets(styles_dir=sdir)
    assert delete_user_preset("Minitab", styles_dir=sdir) is False      # built-ins cannot be deleted


def test_panel_apply_preset_preserves_titles_and_options(qapp):
    from widgets.properties_panel import PropertiesPanel
    panel = PropertiesPanel()
    panel.edit_title.setText("Keep Me")
    panel.options_editor.sc_edge.setChecked(True)
    panel.combo_preset.setCurrentText("Minitab")
    panel.apply_selected_preset()
    cfg = panel.build_config("scatter")
    assert cfg.title.text == "Keep Me"
    assert cfg.options.get("edge") is True
    assert cfg.y_axis.grid_style == "dash"


# ------------------------------------------------------------------ Matplotlib publication exporter
@pytest.mark.parametrize("kind", ["scatter", "box", "bar", "hist", "line"])
def test_mpl_renderer_all_kinds_and_formats(df, tmp_path, kind):
    cfg = load_preset("Minitab", kind)
    cfg.title.text = f"Pub {kind}"
    cfg.subtitle.text = "Subtitle"
    cfg.footnote.text = "Source: Quantyx"
    cfg.annotations = [Annotation(kind="hline", value=50.0, label="Ref")]

    if kind == "scatter":
        cfg.options = {"trendline": "poly2", "trend_ci": True, "conf_ellipse": True}
    elif kind == "box":
        cfg.options = {"show_points": True, "mean_marker": True, "connect_means": True}
    elif kind == "bar":
        cfg.options = {"bar_mode": "stacked"}
    elif kind == "hist":
        cfg.options = {"fit": "normal", "show_capability": True, "target": "10", "shade_spec": True}
    elif kind == "line":
        cfg.options = {"line_mode": "area", "rolling": 5}

    x = "grp" if kind in ("box", "bar") else ("date" if kind == "line" else "x")
    color = "grp2" if kind in ("box", "bar") else ("z" if kind == "scatter" else None)
    y2 = "z" if kind == "line" else None
    props = {"style": cfg, "limit_lower": "6", "limit_upper": "14"}

    fig = build_figure(df, kind, x, "y", color_col=color, y2_col=y2, props=props, dpi=150)

    png_path = str(tmp_path / f"{kind}.png")
    export_figure(fig, png_path, dpi=150)
    assert os.path.isfile(png_path) and os.path.getsize(png_path) > 5000

    if kind == "scatter":
        svg_path = str(tmp_path / "scatter.svg")
        pdf_path = str(tmp_path / "scatter.pdf")
        export_figure(fig, svg_path, dpi=150, transparent=True)
        export_figure(fig, pdf_path, dpi=150)
        assert os.path.getsize(svg_path) > 2000 and os.path.getsize(pdf_path) > 2000


def test_mpl_renderer_facets_and_png_bytes(df):
    cfg = load_preset("Tableau", "scatter")
    fig = build_figure(df, "scatter", "x", "y", color_col="grp2", panel_col="grp", props={"style": cfg}, dpi=120)
    data = figure_to_png_bytes(fig, dpi=120)
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 5000


def test_export_dialog_units_conversion(qapp):
    from ui.export_dialog import ExportPlotDialog
    dlg = ExportPlotDialog()
    s_cm = dlg.get_settings()
    assert s_cm["ext"] == "png" and s_cm["dpi"] == 300
    assert s_cm["width_in"] == pytest.approx(20.0 / 2.54, rel=1e-2)
    dlg.combo_units.setCurrentText("inches")
    dlg.combo_format.setCurrentIndex(1)
    s_in = dlg.get_settings()
    assert s_in["ext"] == "svg" and s_in["width_in"] == pytest.approx(20.0 / 2.54, rel=0.05)


def test_main_window_publication_figure_and_clipboard(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x"); w.combo_y.setCurrentText("y")
    fig = w._build_publication_figure(width_in=6, height_in=4, dpi=100)
    assert fig is not None
    w.copy_plot_to_clipboard()
    assert not qapp.clipboard().image().isNull()
