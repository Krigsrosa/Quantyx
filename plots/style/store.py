"""Per-plot-type storage of PlotConfig objects."""
from __future__ import annotations

import json

from plots.style.config import PlotConfig

# Properties-panel tab index -> plot kind
KIND_BY_TAB = {0: "scatter", 1: "hist", 2: "box", 3: "bar", 4: "line", 7: "imr", 8: "probplot", 9: "pie", 10: "radar"}

# Plot kinds whose axes can be switched to log scale (only PlotDataItem-based plots are transformed by pyqtgraph)
LOG_CAPABLE = {"scatter": ("x", "y"), "line": ("x", "y")}


def app_default(kind: str) -> PlotConfig:
    """Application default for a plot type (the Properties panel starts with 0 decimals)."""
    cfg = PlotConfig(kind=kind)
    cfg.x_axis.decimals = 0
    cfg.y_axis.decimals = 0
    return cfg


class ConfigStore:
    """Keeps one PlotConfig per plot kind so switching tabs does not lose the style."""

    def __init__(self):
        self._configs: dict[str, PlotConfig] = {}

    def get(self, kind: str) -> PlotConfig:
        if kind not in self._configs:
            self._configs[kind] = app_default(kind)
        return self._configs[kind].copy()

    def set(self, kind: str, config: PlotConfig):
        config = config.copy()
        config.kind = kind
        self._configs[kind] = config

    def kinds(self):
        return list(self._configs)

    # ------------------------------------------------------------------ serialization
    def to_dict(self) -> dict:
        return {k: c.to_dict() for k, c in self._configs.items()}

    @classmethod
    def from_dict(cls, data: dict | None) -> "ConfigStore":
        store = cls()
        for kind, d in (data or {}).items():
            store._configs[kind] = PlotConfig.from_dict(d)
        return store

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), indent=2)

    @classmethod
    def from_json(cls, text: str) -> "ConfigStore":
        return cls.from_dict(json.loads(text))
