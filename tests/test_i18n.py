"""Tests for internationalization (i18n): catalog parity, placeholders, runtime switching, and Help."""
from __future__ import annotations

import json
import pathlib
import re

import pytest

from utils.i18n import LanguageManager, LANGUAGE_CODES, tr, combo_value
from ui.help_content import get_all_topics
from ui.help_dialog import HelpDialog

_I18N_DIR = pathlib.Path(__file__).resolve().parent.parent / "resources" / "i18n"
_PLACEHOLDER_RE = re.compile(r"\{([a-zA-Z0-9_]+)\}")


def _load_catalog(code: str) -> dict[str, str]:
    path = _I18N_DIR / f"{code}.json"
    assert path.exists(), f"Missing catalog file: {path}"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    return data


def test_catalog_key_parity_and_non_empty():
    en = _load_catalog("en")
    assert len(en) > 300
    for code in LANGUAGE_CODES:
        cat = _load_catalog(code)
        missing = set(en.keys()) - set(cat.keys())
        extra = set(cat.keys()) - set(en.keys())
        assert not missing, f"{code}.json missing keys: {sorted(missing)}"
        assert not extra, f"{code}.json has extra keys: {sorted(extra)}"
        for k, v in cat.items():
            assert isinstance(v, str) and v.strip() != "", f"{code}.json[{k}] is empty"


def test_catalog_placeholder_parity():
    en = _load_catalog("en")
    for code in LANGUAGE_CODES:
        if code == "en":
            continue
        cat = _load_catalog(code)
        for k, en_val in en.items():
            en_ph = set(_PLACEHOLDER_RE.findall(en_val))
            tr_ph = set(_PLACEHOLDER_RE.findall(cat[k]))
            assert en_ph == tr_ph, f"Placeholder mismatch in {code}.json[{k}]: expected {en_ph}, got {tr_ph}"


def test_language_manager_persistence(tmp_path, monkeypatch):
    settings_file = tmp_path / "settings.json"
    monkeypatch.setattr("utils.config.get_settings_file", lambda: str(settings_file))
    try:
        # First launch (no settings file) -> English default
        assert LanguageManager.load_saved_language() == "en"
        assert LanguageManager.current_language() == "en"

        LanguageManager.set_language("pt_BR", save=True)
        assert settings_file.exists()
        assert json.loads(settings_file.read_text(encoding="utf-8"))["language"] == "pt_BR"
        assert LanguageManager.load_saved_language() == "pt_BR"

        LanguageManager.set_language("es", save=True)
        assert LanguageManager.load_saved_language() == "es"
    finally:
        LanguageManager.set_language("en", save=False)


def test_main_window_live_language_switching_and_config_integrity(qapp, main_window):
    w = main_window
    try:
        # Switch to Portuguese (BR)
        LanguageManager.set_language("pt_BR", save=False)
        qapp.processEvents()
        assert w.file_menu.title() == "Arquivo"
        assert w.settings_menu.title() == "Configurações"
        assert w.tab_widget.tabText(0) == tr("tab.scatter") and w.tab_widget.tabText(0) != "Scatter Plot"
        assert w.tab_widget.tabText(1) == "Histograma"
        assert w.props_dock.windowTitle() == "Propriedades do Gráfico"
        assert w.filter_dock.windowTitle() == "Filtros"
        assert w.btn_update_plot.text() == "Atualizar Gráfico"

        # Verify PlotConfig stays 100% canonical in PT-BR
        cfg_pt = w.props_panel.build_config()
        assert cfg_pt.x_axis.scale in ("linear", "log")
        assert cfg_pt.y_axis.scale in ("linear", "log")
        assert cfg_pt.legend.position in ("auto", "top-left", "top-right", "bottom-left", "bottom-right")
        assert cfg_pt.color.mode in ("auto", "categorical", "continuous")
        assert combo_value(w.combo_panel) == "None"

        # Render histogram and scatter in PT-BR
        w.tab_widget.setCurrentIndex(1)
        w.update_plot()
        assert "Histograma" in w.plot_histogram.auto.get("title", "")

        # Switch to Spanish
        LanguageManager.set_language("es", save=False)
        qapp.processEvents()
        assert w.file_menu.title() == "Archivo"
        assert w.settings_menu.title() == "Configuración"
        assert w.tab_widget.tabText(0) == tr("tab.scatter") and w.tab_widget.tabText(0) != "Scatter Plot"
        assert w.props_dock.windowTitle() == "Propiedades del Gráfico"
        assert w.btn_update_plot.text() == "Actualizar Gráfico"
        assert combo_value(w.combo_panel) == "None"

        cfg_es = w.props_panel.build_config()
        assert cfg_es.x_axis.scale in ("linear", "log")
        assert cfg_es.legend.position in ("auto", "top-left", "top-right", "bottom-left", "bottom-right")

        # Switch back to English
        LanguageManager.set_language("en", save=False)
        qapp.processEvents()
        assert w.file_menu.title() == "File"
        assert w.tab_widget.tabText(0) == "Scatter"
        assert w.btn_update_plot.text() == "Update Plot"
    finally:
        LanguageManager.set_language("en", save=False)


def test_help_content_and_dialog_all_languages(qapp):
    en_ids = [t["id"] for t in get_all_topics("en")]
    assert len(en_ids) == 25
    for code in ("pt_BR", "es"):
        topics = get_all_topics(code)
        assert [t["id"] for t in topics] == en_ids
        assert all(t["title"] and t["content_html"] for t in topics)

    try:
        for code in ("pt_BR", "es", "en"):
            LanguageManager.set_language(code, save=False)
            dlg = HelpDialog()
            assert dlg.topic_list.count() == 25
            dlg.close()
    finally:
        LanguageManager.set_language("en", save=False)
