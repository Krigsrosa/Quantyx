"""Tests for Phase 4: annotations, trendlines with CI, confidence ellipses and Minitab Cp/Cpk."""
import numpy as np
import pyqtgraph as pg
import pytest

from conftest import render_ok
from plots.style import PlotConfig, Annotation
from plots.stats_overlays import fit_trendline, confidence_ellipse, capability_stats
from test_style import make


# ------------------------------------------------------------------ Annotations
def test_annotation_config_roundtrip():
    cfg = PlotConfig(kind="scatter")
    cfg.annotations = [
        Annotation(kind="hline", value=50.0, label="Target", color="#2ca02c"),
        Annotation(kind="vband", value=8.0, value2=12.0, label="Spec", color="#3498db", alpha=0.25),
        Annotation(kind="text", value=10.0, value2=55.0, label="Peak", color="#000000"),
    ]
    again = PlotConfig.from_dict(cfg.to_dict())
    assert again == cfg and len(again.annotations) == 3
    assert PlotConfig.from_dict({"kind": "scatter"}).annotations == []


def test_annotations_draw_and_restyle_without_rerender(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", None, {})
    base_items = len(w.plot_widget.getPlotItem().items)

    cfg = PlotConfig(kind="scatter")
    cfg.annotations = [
        Annotation(kind="hline", value=50.0, label="Ref Y"),
        Annotation(kind="vline", value=10.0, label="Ref X"),
        Annotation(kind="hband", value=45.0, value2=55.0, label="Zone"),
        Annotation(kind="text", value=10.0, value2=52.0, label="Note"),
    ]
    w._render = lambda *a, **k: pytest.fail("annotations update should use restyle")
    assert w.restyle({"style": cfg})
    assert len(w.plot_widget.getPlotItem().items) > base_items
    assert len(w._annotations._items) >= 4
    render_ok(w)

    # clearing annotations removes them cleanly
    assert w.restyle({"style": PlotConfig(kind="scatter")})
    assert len(w._annotations._items) == 0


def test_annotations_editor_add_remove_clear(qapp):
    from widgets.annotations_editor import AnnotationsEditor
    ed = AnnotationsEditor()
    ed.combo_kind.setCurrentIndex(0)        # hline
    ed.edit_val1.setText("55.5")
    ed.edit_label.setText("USL")
    ed.add_from_inputs()
    assert len(ed.get_annotations()) == 1 and ed.get_annotations()[0].value == 55.5

    ed.combo_kind.setCurrentIndex(2)        # hband
    ed.edit_val1.setText("40")
    ed.edit_val2.setText("60")
    ed.edit_label.setText("Spec")
    ed.add_from_inputs()
    assert len(ed.get_annotations()) == 2

    ed.list_widget.setCurrentRow(0)
    ed.remove_selected()
    assert len(ed.get_annotations()) == 1
    ed.clear_all()
    assert ed.get_annotations() == []


# ------------------------------------------------------------------ Trendlines & Ellipses
@pytest.mark.parametrize("kind", ["linear", "poly2", "poly3", "exp", "log", "power", "moving_avg"])
def test_fit_trendline_all_types(kind):
    x = np.linspace(1.0, 10.0, 60)
    y = 2.0 * x + 5.0 + np.sin(x)
    res = fit_trendline(x, y, kind)
    assert res is not None and len(res["x"]) > 0 and len(res["y"]) == len(res["x"])
    if kind in ("linear", "poly2", "poly3"):
        assert res["lo"] is not None and res["hi"] is not None
        assert np.all(res["hi"] >= res["lo"])
        assert res["r2"] > 0.9


def test_confidence_ellipse_geometry():
    rng = np.random.default_rng(0)
    x = rng.normal(5, 2, 200)
    y = 0.8 * x + rng.normal(0, 1, 200)
    ell = confidence_ellipse(x, y, 0.95)
    assert ell is not None and len(ell[0]) == 100
    assert abs(np.mean(ell[0]) - np.mean(x)) < 0.2


def test_scatter_trendline_ci_per_group_and_ellipse(qapp, df):
    w = make("scatter", qapp)
    cfg = PlotConfig(kind="scatter")
    cfg.options = {"trendline": "poly2", "trend_ci": True, "conf_ellipse": True}
    w.plot_data(df, "x", "y", None, {"style": cfg})
    fills = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.FillBetweenItem)]
    assert len(fills) == 1
    assert "R²" in w.plot_widget.getPlotItem().titleLabel.text
    render_ok(w)

    # per group
    cfg2 = PlotConfig(kind="scatter")
    cfg2.options = {"trendline": "linear", "trend_per_group": True, "trend_ci": True, "conf_ellipse": True}
    w.plot_data(df, "x", "y", "grp", {"style": cfg2})
    fills2 = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.FillBetweenItem)]
    assert len(fills2) == 3
    render_ok(w)


# ------------------------------------------------------------------ Process Capability (Minitab)
def test_capability_stats_values():
    rng = np.random.default_rng(42)
    vals = rng.normal(50.0, 2.0, 500)
    cap = capability_stats(vals, lsl=44.0, usl=56.0, target=50.0)
    assert cap is not None
    # With std ~ 2 and (USL-LSL)=12, Cp and Pp should be ~ 1.0
    assert 0.85 < cap["cp"] < 1.15
    assert 0.85 < cap["pp"] < 1.15
    assert cap["cpk"] <= cap["cp"] + 1e-6
    assert cap["cpm"] is not None
    assert 98.0 < cap["pct_in_spec"] <= 100.0
    assert capability_stats(vals) is None


def test_histogram_minitab_capability_overlay_and_table(qapp, df):
    w = make("hist", qapp)
    cfg = PlotConfig(kind="hist")
    cfg.options = {"fit": "normal", "show_capability": True, "target": "10", "shade_spec": True}
    w.plot_data(df, "x", None, {"style": cfg, "limit_lower": "5", "limit_upper": "15"})
    assert "Process Capability" in w.browser.toHtml()
    assert "Cpk" in w.browser.toHtml()
    texts = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.TextItem)]
    assert any("Cpk:" in t.toPlainText() for t in texts)
    regions = [i for i in w.plot_widget.getPlotItem().items if isinstance(i, pg.LinearRegionItem)]
    assert len(regions) == 1
    render_ok(w)
