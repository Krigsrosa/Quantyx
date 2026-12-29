"""Tests for industrial power-of-10 column rounding (Half-Away-From-Zero), DataManager, DataTableView, and MainWindow."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from PyQt6.QtCore import Qt

from analysis.rounding import round_series_power10, format_power10_badge, power10_step_label, ROUNDING_POWERS


def test_half_away_from_zero_power10_industrial_examples():
    # User example 1: 80, 81, 83 -> 80; 85 -> 90 (classic half-away-from-zero, NOT banker's rounding!)
    s = pd.Series([80.0, 81.0, 83.0, 84.9, 85.0, 86.0, 95.0, -85.0, np.nan], name="Temp")
    r1 = round_series_power10(s, 1)
    assert list(r1[:-1]) == [80.0, 80.0, 80.0, 80.0, 90.0, 90.0, 100.0, -90.0]
    assert pd.isna(r1.iloc[-1])

    # User example 2: 1.32, 1.34 -> 1.3; 1.35 -> 1.4 (10^-1)
    s2 = pd.Series([1.32, 1.34, 1.35, 1.36, -1.35], name="Ratio")
    rm1 = round_series_power10(s2, -1)
    assert np.allclose(rm1.to_numpy(), [1.3, 1.3, 1.4, 1.4, -1.4])

    # 10^2, 10^3, 10^0, 10^-2, 10^-3
    assert list(round_series_power10(pd.Series([140, 150, 250]), 2)) == [100.0, 200.0, 300.0]
    assert list(round_series_power10(pd.Series([1499, 1500, 2500]), 3)) == [1000.0, 2000.0, 3000.0]
    assert list(round_series_power10(pd.Series([1.4, 1.5, 2.5]), 0)) == [1.0, 2.0, 3.0]
    assert np.allclose(round_series_power10(pd.Series([1.324, 1.325]), -2).to_numpy(), [1.32, 1.33])
    assert np.allclose(round_series_power10(pd.Series([1.3244, 1.3245]), -3).to_numpy(), [1.324, 1.325])


def test_rounding_badges_and_non_numeric_rejected():
    assert format_power10_badge(1) == "10¹"
    assert format_power10_badge(-2) == "10⁻²"
    assert power10_step_label(3) == "1000"
    assert power10_step_label(-3) == "0.001"
    with pytest.raises(ValueError):
        round_series_power10(pd.Series(["a", "b"], name="Cat"), 1)


def test_datamanager_reversible_rounding_and_re_rounding():
    from data.data_manager import DataManager
    dm = DataManager()
    dm.df = pd.DataFrame({"val": [81.24, 85.0, 94.66], "cat": ["A", "B", "C"]})
    dm.filtered_df = dm.df.copy()

    # Round to 10^1
    dm.round_column("val", 1)
    assert list(dm.df["val"]) == [80.0, 90.0, 90.0]
    assert list(dm.filtered_df["val"]) == [80.0, 90.0, 90.0]
    assert dm.column_rounding == {"val": 1}

    # Switch rounding to 10^-1 -> MUST compute from ORIGINAL values (81.24 -> 81.2, NOT 80.0!)
    dm.round_column("val", -1)
    assert np.allclose(dm.df["val"].to_numpy(), [81.2, 85.0, 94.7])
    assert dm.column_rounding == {"val": -1}

    # Restore original
    assert dm.restore_column_original("val") is True
    assert np.allclose(dm.df["val"].to_numpy(), [81.24, 85.0, 94.66])
    assert dm.column_rounding == {}


def test_datatable_menu_and_mainwindow_integration(qapp, main_window):
    w = main_window
    tbl = w.data_table
    orig_x = w.data_manager.df["x"].copy()

    # Numeric column menu exists; non-numeric column returns None
    x_idx = list(w.data_manager.df.columns).index("x")
    grp_idx = list(w.data_manager.df.columns).index("grp")
    menu_x = tbl.build_column_menu(x_idx)
    assert menu_x is not None
    assert tbl.build_column_menu(grp_idx) is None

    # Apply in-place rounding to 10^1
    w.on_round_column_requested("x", 1, False)
    assert w.data_manager.column_rounding["x"] == 1
    assert "[10¹]" in tbl.table_model.headerData(x_idx, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole)
    assert np.all(w.data_manager.df["x"] % 10 == 0)

    # Apply as new column (10^-1)
    w.on_round_column_requested("x", -1, True)
    assert "x_10e_1" in w.data_manager.df.columns
    assert w.combo_x.findText("x_10e_1") >= 0

    # Restore original x
    w.on_restore_column_requested("x")
    assert "x" not in w.data_manager.column_rounding
    assert np.allclose(w.data_manager.df["x"].to_numpy(), orig_x.to_numpy())
    assert tbl.table_model.headerData(x_idx, Qt.Orientation.Horizontal, Qt.ItemDataRole.DisplayRole) == "x"
