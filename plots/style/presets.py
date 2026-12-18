"""Built-in and user-saved local style presets (%APPDATA%\\Quantyx\\styles)."""
from __future__ import annotations

import json
import os
import re

from plots.style.config import PlotConfig, FontStyle
from utils.config import get_app_data_dir


def get_styles_dir(base_dir: str | None = None) -> str:
    d = os.path.join(base_dir or get_app_data_dir(), "styles")
    os.makedirs(d, exist_ok=True)
    return d


def _make_preset(name: str, kind: str = "generic") -> PlotConfig:
    cfg = PlotConfig(kind=kind)
    if name == "Minitab":
        cfg.figure.background = "#ffffff"
        cfg.figure.font_family = "Segoe UI"
        cfg.title.font = FontStyle(size=13, bold=True, color="#1f4e9c")
        cfg.x_axis.grid = False
        cfg.y_axis.grid = True
        cfg.y_axis.grid_style = "dash"
        cfg.y_axis.grid_alpha = 0.35
        cfg.y_axis.minor_ticks = False
        cfg.legend.frame = True
        cfg.legend.position = "top-right"
    elif name == "Excel":
        cfg.figure.background = "#ffffff"
        cfg.figure.font_family = "Calibri"
        cfg.title.font = FontStyle(size=14, bold=True, color="#404040")
        cfg.x_axis.grid = False
        cfg.y_axis.grid = True
        cfg.y_axis.grid_alpha = 0.25
        cfg.y_axis.minor_ticks = False
        cfg.legend.frame = False
        cfg.legend.position = "bottom-right"
    elif name == "Tableau":
        cfg.figure.background = "#ffffff"
        cfg.figure.font_family = "Segoe UI"
        cfg.title.font = FontStyle(size=13, bold=True, color="#2c3e50")
        cfg.x_axis.grid = True
        cfg.x_axis.grid_alpha = 0.18
        cfg.y_axis.grid = True
        cfg.y_axis.grid_alpha = 0.22
        cfg.x_axis.minor_ticks = False
        cfg.y_axis.minor_ticks = False
        cfg.legend.frame = False
        cfg.legend.position = "top-right"
    elif name == "Publication (Print)":
        cfg.figure.background = "#ffffff"
        cfg.figure.font_family = "Times New Roman"
        cfg.title.font = FontStyle(size=13, bold=True, color="#000000")
        cfg.x_axis.label_font = FontStyle(size=11, color="#000000")
        cfg.y_axis.label_font = FontStyle(size=11, color="#000000")
        cfg.x_axis.tick_font = FontStyle(size=10, color="#000000")
        cfg.y_axis.tick_font = FontStyle(size=10, color="#000000")
        cfg.x_axis.grid = False
        cfg.y_axis.grid = True
        cfg.y_axis.grid_style = "dot"
        cfg.y_axis.grid_alpha = 0.35
        cfg.legend.frame = True
        cfg.legend.position = "top-right"
    elif name == "Dark Presentation":
        cfg.figure.background = "#181a1f"
        cfg.figure.font_family = "Segoe UI"
        cfg.title.font = FontStyle(size=14, bold=True, color="#f0f0f0")
        cfg.x_axis.label_font = FontStyle(color="#dcdcdc")
        cfg.y_axis.label_font = FontStyle(color="#dcdcdc")
        cfg.x_axis.tick_font = FontStyle(color="#cccccc")
        cfg.y_axis.tick_font = FontStyle(color="#cccccc")
        cfg.x_axis.grid_alpha = 0.2
        cfg.y_axis.grid_alpha = 0.25
        cfg.legend.frame = False
        cfg.legend.position = "top-right"
    return cfg


BUILTIN_PRESETS = ("Default", "Minitab", "Excel", "Tableau", "Publication (Print)", "Dark Presentation")

PRESET_PALETTES = {
    "Default": "Tab10",
    "Minitab": "Minitab",
    "Excel": "Tab10",
    "Tableau": "Tab10",
    "Publication (Print)": "Grayscale",
    "Dark Presentation": "Colorblind (Okabe-Ito)",
}


def _safe_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_\- ]+", "", name.strip())
    return (clean or "custom_style") + ".json"


def list_user_presets(styles_dir: str | None = None) -> list[str]:
    d = styles_dir or get_styles_dir()
    if not os.path.isdir(d):
        return []
    names = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            names.append(os.path.splitext(f)[0])
    return names


def list_all_presets(styles_dir: str | None = None) -> list[str]:
    return list(BUILTIN_PRESETS) + [n for n in list_user_presets(styles_dir) if n not in BUILTIN_PRESETS]


def load_preset(name: str, kind: str = "generic", styles_dir: str | None = None) -> PlotConfig:
    if name in BUILTIN_PRESETS:
        return _make_preset(name, kind)
    d = styles_dir or get_styles_dir()
    path = os.path.join(d, _safe_filename(name))
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            cfg = PlotConfig.from_dict(json.load(f))
            cfg.kind = kind
            return cfg
    return PlotConfig(kind=kind)


def save_user_preset(name: str, config: PlotConfig, styles_dir: str | None = None) -> str:
    d = styles_dir or get_styles_dir()
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, _safe_filename(name))
    with open(path, "w", encoding="utf-8") as f:
        json.dump(config.to_dict(), f, indent=2)
    return path


def delete_user_preset(name: str, styles_dir: str | None = None) -> bool:
    if name in BUILTIN_PRESETS:
        return False
    d = styles_dir or get_styles_dir()
    path = os.path.join(d, _safe_filename(name))
    if os.path.isfile(path):
        os.remove(path)
        return True
    return False
