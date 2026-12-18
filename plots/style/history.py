"""Undo / Redo history for PlotConfig snapshots (per plot kind)."""
from __future__ import annotations

from plots.style.config import PlotConfig


class StyleHistory:
    """Maintains an undo/redo stack of PlotConfig snapshots per plot kind."""

    def __init__(self, max_depth: int = 50):
        self.max_depth = max_depth
        self._undo: dict[str, list[PlotConfig]] = {}
        self._redo: dict[str, list[PlotConfig]] = {}

    def record(self, kind: str, config: PlotConfig):
        stack = self._undo.setdefault(kind, [])
        if stack and stack[-1] == config:
            return
        stack.append(config.copy())
        if len(stack) > self.max_depth:
            stack.pop(0)
        self._redo[kind] = []

    def can_undo(self, kind: str) -> bool:
        return len(self._undo.get(kind, [])) > 1

    def can_redo(self, kind: str) -> bool:
        return len(self._redo.get(kind, [])) > 0

    def undo(self, kind: str) -> PlotConfig | None:
        stack = self._undo.get(kind, [])
        if len(stack) <= 1:
            return None
        current = stack.pop()
        self._redo.setdefault(kind, []).append(current)
        return stack[-1].copy()

    def redo(self, kind: str) -> PlotConfig | None:
        rstack = self._redo.get(kind, [])
        if not rstack:
            return None
        nxt = rstack.pop()
        self._undo.setdefault(kind, []).append(nxt)
        return nxt.copy()

    def clear(self, kind: str | None = None):
        if kind is None:
            self._undo.clear()
            self._redo.clear()
        else:
            self._undo.pop(kind, None)
            self._redo.pop(kind, None)
