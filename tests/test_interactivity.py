"""Tests for Phase 5: interactivity (crosshair, hover, double-click-to-format, table pick) and Undo/Redo."""
import numpy as np
import pytest

from plots.style import PlotConfig, StyleHistory
from test_style import make


# ------------------------------------------------------------------ StyleHistory (Undo / Redo)
def test_style_history_undo_redo_and_branching():
    h = StyleHistory(max_depth=5)
    c0 = PlotConfig(kind="scatter")
    c1 = PlotConfig(kind="scatter"); c1.title.text = "One"
    c2 = PlotConfig(kind="scatter"); c2.title.text = "Two"
    c3 = PlotConfig(kind="scatter"); c3.title.text = "Branch"

    h.record("scatter", c0)
    assert not h.can_undo("scatter") and not h.can_redo("scatter")

    h.record("scatter", c1)
    h.record("scatter", c1)           # duplicate ignored
    h.record("scatter", c2)
    assert h.can_undo("scatter")

    u1 = h.undo("scatter")
    assert u1.title.text == "One" and h.can_redo("scatter")
    u0 = h.undo("scatter")
    assert u0.title.text == "" and not h.can_undo("scatter")

    r1 = h.redo("scatter")
    assert r1.title.text == "One"

    # recording a new edit clears the redo stack
    h.record("scatter", c3)
    assert not h.can_redo("scatter")
    assert h.undo("scatter").title.text == "One"


# ------------------------------------------------------------------ PlotInteractivity
def test_crosshair_toggle_and_overlay_reset(qapp, df):
    w = make("scatter", qapp)
    w.plot_data(df, "x", "y", None, {})
    inter = w.ensure_interactivity()
    assert not inter.crosshair_enabled and inter._vline is None

    w.set_crosshair(True)
    assert inter.crosshair_enabled and inter._vline is not None

    # re-rendering clears the plot, so overlays must be rebuilt cleanly
    w.plot_data(df, "x", "y", None, {})
    assert inter._vline is not None and inter._vline.scene() is not None

    w.set_crosshair(False)
    assert inter._vline is None


def test_hover_nearest_point_and_click_emits_row(qapp, df):
    w = make("scatter", qapp)
    w.resize(600, 400); w.show()
    w.plot_data(df, "x", "y", "grp", {})
    inter = w.ensure_interactivity()
    assert inter._hover_points is not None

    # query exact coordinates of row 5
    x5, y5 = float(df["x"].iloc[5]), float(df["y"].iloc[5])
    nearest = inter._nearest_point(x5, y5)
    assert nearest is not None and nearest[3] == 5 and nearest[2] == str(df["grp"].iloc[5])


def test_double_click_hit_testing(qapp, df):
    w = make("scatter", qapp)
    w.resize(700, 500); w.show()
    w.plot_data(df, "x", "y", "grp", {})
    for _ in range(3):
        qapp.processEvents()
    inter = w.ensure_interactivity()
    pi = w.plot_widget.getPlotItem()

    vb_rect = pi.vb.sceneBoundingRect()
    from PyQt6.QtCore import QPointF
    assert inter.hit_test_section(pi.titleLabel.sceneBoundingRect().center()) == "text"
    assert inter.hit_test_section(QPointF(vb_rect.center().x(), vb_rect.bottom() + 15)) == "x_axis"
    assert inter.hit_test_section(QPointF(vb_rect.left() - 15, vb_rect.center().y())) == "y_axis"
    assert inter.hit_test_section(vb_rect.center()) == "options"


# ------------------------------------------------------------------ MainWindow integration
def test_main_window_undo_redo_crosshair_focus_and_table_pick(qapp, main_window):
    w = main_window
    w.tab_widget.setCurrentIndex(0)
    w.combo_x.setCurrentText("x")
    w.combo_y.setCurrentText("y")
    w.update_plot()

    # Crosshair toggle
    w.action_crosshair.setChecked(True)
    assert w.plot_scatter.ensure_interactivity().crosshair_enabled
    w.action_crosshair.setChecked(False)
    assert not w.plot_scatter.ensure_interactivity().crosshair_enabled

    # Focus section (double-click-to-format target)
    w.show()
    w.on_plot_element_activated("x_axis")
    assert w.props_panel.sec_x.is_expanded()

    # Point click highlights row in DataTableView
    w.on_plot_point_clicked(12)
    selected_rows = {idx.row() for idx in w.data_table.selectionModel().selectedRows()}
    assert 12 in selected_rows

    # Undo / Redo style
    w.props_panel.edit_title.setText("First Title")
    w.props_panel.edit_title.editingFinished.emit()
    w._props_timer.stop(); w._flush_properties()
    assert w.props_panel.edit_title.text() == "First Title"

    w.props_panel.edit_title.setText("Second Title")
    w.props_panel.edit_title.editingFinished.emit()
    w._props_timer.stop(); w._flush_properties()
    assert w.props_panel.edit_title.text() == "Second Title"

    w.undo_style()
    assert w.props_panel.edit_title.text() == "First Title"
    w.redo_style()
    assert w.props_panel.edit_title.text() == "Second Title"
