"""Tests for Pie / Donut Chart and Radar / Spider Chart (data prep, Qt rendering, Matplotlib export, MainWindow)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from plots.other_plots import prepare_pie_data, prepare_radar_data, PiePlotWidget, RadarPlotWidget
from exports.mpl_renderer import build_figure, figure_to_png_bytes


@pytest.fixture
def multi_df():
    rng = np.random.default_rng(123)
    return pd.DataFrame({
        "Plant": rng.choice(["A", "B", "C", "D", "E", "F"], 120),
        "Shift": rng.choice(["Day", "Night"], 120),
        "YS": rng.normal(420, 30, 120),
        "TS": rng.normal(580, 35, 120),
        "Elong": rng.normal(24, 3, 120),
        "Hardness": rng.normal(180, 15, 120),
        "Impact": rng.normal(65, 8, 120),
    })


def test_prepare_pie_data_count_sum_and_top_n(multi_df):
    labels, vals, total = prepare_pie_data(multi_df, "Plant", "None", {"agg": "count", "top_n": 3})
    assert len(labels) == 4  # top 3 + Other
    assert labels[-1] == "Other"
    assert np.isclose(total, 120.0)

    labels2, vals2, total2 = prepare_pie_data(multi_df, "Plant", "YS", {"agg": "mean", "top_n": 0})
    assert len(labels2) == 6
    assert total2 > 0


def test_prepare_radar_data_grouped_and_single(multi_df):
    cols = ["YS", "TS", "Elong", "Hardness", "Impact"]
    axes, series = prepare_radar_data(multi_df, cols, "Shift", {"agg": "mean", "norm": "minmax"})
    assert axes == cols
    assert len(series) == 2
    for _name, norm_v, raw_v in series:
        assert len(norm_v) == 5 and len(raw_v) == 5
        assert np.all((norm_v >= 0.0) & (norm_v <= 1.0))

    # Fallback when fewer than 3 columns passed
    axes2, series2 = prepare_radar_data(multi_df, ["YS"], "None", {"agg": "median", "norm": "max"})
    assert len(axes2) >= 3 and len(series2) == 1


def test_pie_and_radar_widgets_render(qapp, multi_df):
    pie = PiePlotWidget()
    pie.plot_data(multi_df, "Plant", "YS", {"options": {"hole_ratio": 0.45, "explode_top": True, "label_mode": "name_percent"}})
    assert len(pie.last_categories) == 6

    radar = RadarPlotWidget()
    radar.plot_data(multi_df, ["YS", "TS", "Elong", "Hardness"], "Shift",
                    {"options": {"fill_alpha": 0.3, "show_markers": True, "show_values": True}})
    assert set(radar.last_categories) == {"Day", "Night"}


def test_mpl_publication_export_pie_and_radar(multi_df):
    fig_pie = build_figure(multi_df, "pie", "Plant", "YS", props={"options": {"hole_ratio": 0.4, "explode_top": True}})
    png_pie = figure_to_png_bytes(fig_pie, dpi=150)
    assert png_pie[:8] == b"\x89PNG\r\n\x1a\n" and len(png_pie) > 4000

    fig_rad = build_figure(multi_df, "radar", "YS", "TS", color_col="Shift",
                           selected_vars=["YS", "TS", "Elong", "Hardness", "Impact"])
    png_rad = figure_to_png_bytes(fig_rad, dpi=150)
    assert png_rad[:8] == b"\x89PNG\r\n\x1a\n" and len(png_rad) > 4000


def test_mainwindow_pie_and_radar_tabs_and_export(qapp, main_window):
    w = main_window
    # Pie tab (index 9)
    w.tab_widget.setCurrentIndex(9)
    w.update_plot()
    assert len(w.plot_pie.last_categories) > 0
    assert w._build_publication_figure(dpi=100) is not None

    # Radar tab (index 10)
    w.tab_widget.setCurrentIndex(10)
    w.combo_color.setCurrentText("grp")
    w.update_plot()
    assert len(w.plot_radar.last_categories) == 3
    assert w._build_publication_figure(dpi=100) is not None
