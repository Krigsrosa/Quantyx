"""Tests for the Welcome / Home Page: startup view, hub routing, Option A pending-hub load, theming, and i18n."""
from __future__ import annotations

import pandas as pd
import pytest

from utils.i18n import LanguageManager
from utils.theme_manager import ThemeManager


def test_mainwindow_starts_on_home_page_with_hidden_docks(qapp, monkeypatch):
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "check_updates_async", lambda self: None)
    w = MainWindow()
    try:
        assert w.central_stack.currentWidget() is w.home_page
        assert w.toolbar.isHidden()
        assert w.var_dock.isHidden()
        assert w.props_dock.isHidden()
        assert len(w.home_page.cards) == 6
    finally:
        w.close()


def test_home_page_hub_navigation_and_return_home(qapp, main_window):
    w = main_window
    # main_window fixture loads df -> automatically routes from Home into Plots Hub
    assert w.central_stack.currentIndex() == 0

    # Return to Home Page
    w.show_home_page()
    assert w.central_stack.currentWidget() is w.home_page
    assert w.toolbar.isHidden()

    # Click Pivot hub card -> enters dedicated Pivot Hub with Filters dock visible
    w.on_home_hub_selected("pivot")
    assert w.central_stack.currentWidget() is w.pivot_table_widget
    assert not w.toolbar.isHidden()
    assert not w.filter_dock.isHidden()
    assert w.props_dock.isHidden()

    # Click Optimization hub card -> enters Optimization Hub
    w.show_home_page()
    w.on_home_hub_selected("optimization")
    assert w.central_stack.currentIndex() == 3

    # Click ML hub card (with data loaded) -> enters ML Hub
    w.show_home_page()
    w.on_home_hub_selected("ml")
    assert w.central_stack.currentIndex() == 2

    # Click Preprocessing hub card (with data loaded) -> enters Preprocessing Hub
    w.show_home_page()
    w.on_home_hub_selected("preprocessing")
    assert w.central_stack.currentIndex() == 1


def test_home_page_pending_hub_opens_file_dialog_when_no_data(qapp, monkeypatch):
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "check_updates_async", lambda self: None)
    w = MainWindow()
    called = []
    monkeypatch.setattr(w, "open_file_dialog", lambda: called.append("open"))
    try:
        w.on_home_hub_selected("ml")
        assert called == ["open"]
        assert w._pending_hub == "ml"

        # Simulate data finishing load -> automatically routes into ML Hub
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})
        w.data_manager.df = df
        w.data_manager.filtered_df = df.copy()
        w.on_data_loaded(df)
        assert w.central_stack.currentIndex() == 2
        assert w._pending_hub is None
    finally:
        w.close()


def test_home_page_i18n_and_theme_toggle(qapp, monkeypatch):
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "check_updates_async", lambda self: None)
    was_dark = ThemeManager.is_dark()
    w = MainWindow()
    try:
        LanguageManager.set_language("pt_BR", save=False)
        qapp.processEvents()
        assert w.home_page.lbl_welcome.text() == "Bem-vindo ao Quantyx"
        assert "Gráficos" in w.home_page.cards["plots"].lbl_title.text()

        LanguageManager.set_language("es", save=False)
        qapp.processEvents()
        assert w.home_page.lbl_welcome.text() == "Bienvenido a Quantyx"

        w.toggle_theme()
        w.toggle_theme()
    finally:
        LanguageManager.set_language("en", save=False)
        ThemeManager.set_theme(was_dark)
        w.close()
