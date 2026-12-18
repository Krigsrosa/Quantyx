"""Application internationalization (i18n) manager supporting English, Portuguese (BR), and Spanish."""
from __future__ import annotations

import json
import os
import sys

from PyQt6.QtCore import QObject, pyqtSignal

SUPPORTED_LANGUAGES = (
    ("en", "English"),
    ("pt_BR", "Português (BR)"),
    ("es", "Español"),
)
LANGUAGE_CODES = tuple(code for code, _ in SUPPORTED_LANGUAGES)
DEFAULT_LANGUAGE = "en"


def _i18n_dir() -> str:
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "resources", "i18n")


class _LanguageSignals(QObject):
    language_changed = pyqtSignal(str)


class LanguageManager:
    """Singleton managing active language, JSON catalogs, persistence, and live UI notifications."""

    _code: str = DEFAULT_LANGUAGE
    _catalogs: dict[str, dict[str, str]] = {}
    _signals: _LanguageSignals | None = None

    @classmethod
    def signals(cls) -> _LanguageSignals:
        if cls._signals is None:
            cls._signals = _LanguageSignals()
        return cls._signals

    @classmethod
    def _load_catalog(cls, code: str) -> dict[str, str]:
        if code in cls._catalogs:
            return cls._catalogs[code]
        path = os.path.join(_i18n_dir(), f"{code}.json")
        data: dict[str, str] = {}
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
        cls._catalogs[code] = data
        return data

    @classmethod
    def reload_catalogs(cls):
        cls._catalogs.clear()
        cls._load_catalog(DEFAULT_LANGUAGE)
        if cls._code != DEFAULT_LANGUAGE:
            cls._load_catalog(cls._code)

    @classmethod
    def current_language(cls) -> str:
        return cls._code

    @classmethod
    def set_language(cls, code: str, save: bool = True):
        if code not in LANGUAGE_CODES:
            code = DEFAULT_LANGUAGE
        cls._code = code
        cls._load_catalog(DEFAULT_LANGUAGE)
        cls._load_catalog(code)
        if save:
            from utils.config import load_settings, save_settings
            settings = load_settings()
            settings["language"] = code
            save_settings(settings)
        cls.signals().language_changed.emit(code)

    @classmethod
    def load_saved_language(cls) -> str:
        from utils.config import load_settings
        code = load_settings().get("language", DEFAULT_LANGUAGE)
        if code not in LANGUAGE_CODES:
            code = DEFAULT_LANGUAGE
        cls.set_language(code, save=False)
        return code

    @classmethod
    def translate(cls, key: str, default: str | None = None, **kwargs) -> str:
        cat = cls._load_catalog(cls._code)
        text = cat.get(key)
        if text is None:
            text = cls._load_catalog(DEFAULT_LANGUAGE).get(key)
        if text is None:
            text = default if default is not None else key
        if kwargs:
            try:
                return text.format(**kwargs)
            except Exception:
                return text
        return text


def tr(key: str, default: str | None = None, **kwargs) -> str:
    """Translates ``key`` in the active language with optional ``{var}`` interpolation."""
    return LanguageManager.translate(key, default=default, **kwargs)


def combo_value(combo) -> str:
    """Returns canonical userData if present, otherwise currentText()."""
    data = combo.currentData()
    return str(data) if data is not None else combo.currentText()


def set_combo_by_value(combo, value: str):
    """Selects an item in ``combo`` matching ``value`` by userData first, then by text."""
    idx = combo.findData(value)
    if idx < 0:
        idx = combo.findText(str(value))
    if idx >= 0:
        combo.setCurrentIndex(idx)


def populate_translated_combo(combo, entries: list[tuple[str, str]]):
    """Populates a QComboBox with ``(internal_value, tr_key)`` pairs while keeping current selection."""
    curr = combo_value(combo) if combo.count() > 0 else None
    combo.blockSignals(True)
    combo.clear()
    for val, key in entries:
        combo.addItem(tr(key, default=val), val)
    if curr is not None:
        set_combo_by_value(combo, curr)
    combo.blockSignals(False)
