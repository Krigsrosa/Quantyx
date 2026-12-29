"""Tests for Pivot Table engine, PivotTableWidget, and Calculated Columns integration with MainWindow."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from analysis.pivot_engine import PivotConfig, PivotError, compute_pivot
from ui.calculated_column_dialog import CalculatedColumnDialog


@pytest.fixture
def pivot_df():
    return pd.DataFrame({
        "Plant": ["A", "A", "A", "B", "B", "B"],
        "Shift": ["Day", "Day", "Night", "Day", "Night", "Night"],
        "Temp": [100.0, 120.0, 90.0, 200.0, 180.0, 220.0],
        "Defect": [1, 0, 2, 0, 3, 1],
    })


def test_pivot_rows_cols_mean_and_margins(pivot_df):
    cfg = PivotConfig(rows=["Plant"], columns=["Shift"], values=["Temp"], aggfunc="mean", margins=True)
    res = compute_pivot(pivot_df, cfg, total_label="Total")
    assert not res.display_df.empty
    assert "Total" in res.display_df.columns
    assert str(res.display_df.iloc[-1, 0]) == "Total"
    # flat_df should NOT have the Total row/col
    assert "Total" not in res.flat_df.columns
    assert len(res.flat_df) == 2


def test_pivot_count_without_values_and_percent_normalization(pivot_df):
    cfg = PivotConfig(rows=["Plant"], columns=["Shift"], values=[], aggfunc="count", normalize="all", margins=True)
    res = compute_pivot(pivot_df, cfg)
    assert res.is_percent
    # Grand total of % of all must be ~100
    assert np.isclose(float(res.display_df.iloc[-1]["Total"]), 100.0, atol=1e-6)


def test_pivot_percentiles(pivot_df):
    cfg = PivotConfig(rows=["Plant"], columns=[], values=["Temp"], aggfunc="p90", margins=False)
    res = compute_pivot(pivot_df, cfg)
    assert len(res.flat_df) == 2
    assert res.flat_df["Temp"].notna().all()


def test_pivot_errors_on_empty_fields(pivot_df):
    with pytest.raises(PivotError):
        compute_pivot(pivot_df, PivotConfig(rows=[], columns=[], values=["Temp"]))


def test_calculated_column_dialog_and_mainwindow_integration(qapp, main_window):
    w = main_window
    orig_cols = len(w.data_manager.df.columns)

    dlg = CalculatedColumnDialog(w.data_manager, w)
    dlg.columns_changed.connect(w._refresh_columns_after_calc)
    dlg.edit_name.setText("xy_ratio")
    dlg.edit_formula.setPlainText("round([y] / ([x] + 100), 3)")
    dlg._update_preview()
    assert dlg.table_preview.rowCount() == 10

    dlg._on_apply()
    assert "xy_ratio" in w.data_manager.df.columns
    assert len(w.data_manager.df.columns) == orig_cols + 1
    assert w.combo_x.findText("xy_ratio") >= 0

    # Delete calculated column
    dlg.combo_existing.setCurrentIndex(1)
    dlg._on_delete()
    assert "xy_ratio" not in w.data_manager.df.columns
    dlg.close()


def test_pivot_widget_send_to_plots_and_restore(qapp, main_window):
    w = main_window
    orig_rows = len(w.data_manager.df)
    w.toggle_pivot_mode()
    assert w.central_stack.currentWidget() is w.pivot_table_widget
    pt = w.pivot_table_widget

    # Initially empty -> shows guided empty state (page 0)
    assert pt.right_stack.currentIndex() == 0

    # Auto-suggest builds a valid pivot immediately -> switches to table (page 1)
    pt.auto_suggest_pivot()
    assert pt._last_result is not None
    assert pt.right_stack.currentIndex() == 1

    # Clear and build specific pivot using add_field (chips with X)
    pt.clear_fields()
    assert pt.right_stack.currentIndex() == 0
    pt.list_rows.add_field("grp")
    pt.list_vals.add_field("y")
    assert pt._last_result is not None
    assert pt.table.model() is not None
    assert len(pt._last_result.flat_df) == 3

    # Remove field via chip helper
    pt.list_vals.remove_field("y")
    assert pt.list_vals.field_names() == []
    pt.list_vals.add_field("y")

    # Send pivot result to active plots
    pt._on_send_to_plots()
    qapp.processEvents()
    assert w.data_manager.is_pivot_active is True
    assert len(w.data_manager.df) == 3
    assert w.central_stack.currentIndex() == 0
    assert w.tab_widget.currentIndex() == 0
    assert not w.btn_restore_dataset.isHidden()

    # Restore original dataset
    w.on_restore_original_dataset()
    qapp.processEvents()
    assert w.data_manager.is_pivot_active is False
    assert len(w.data_manager.df) == orig_rows
    assert w.btn_restore_dataset.isHidden()
