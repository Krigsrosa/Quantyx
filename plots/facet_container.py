"""Facet (Panel by / small multiples) wrapper for any standard plot widget."""
from __future__ import annotations

import math

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QStackedWidget, QScrollArea, QGridLayout)

MAX_FACETS = 16


class FacetContainer(QWidget):
    """Wraps a primary plot widget and switches to a grid of small multiples when ``panel_col`` is set."""

    def __init__(self, primary_widget, widget_cls, parent=None):
        super().__init__(parent)
        self.primary = primary_widget
        self.widget_cls = widget_cls
        self.facet_widgets = []
        self._active_panel_col = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.primary)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._grid_host = QWidget()
        self._grid = QGridLayout(self._grid_host)
        self._grid.setContentsMargins(4, 4, 4, 4)
        self._grid.setSpacing(6)
        self._scroll.setWidget(self._grid_host)
        self.stack.addWidget(self._scroll)

        layout.addWidget(self.stack)

    @property
    def is_faceted(self) -> bool:
        return self.stack.currentIndex() == 1 and len(self.facet_widgets) > 0

    def _clear_facets(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        self.facet_widgets = []

    def render(self, df, panel_col, plot_fn, props=None, share_axes=True, max_cols=3):
        """Renders either on the primary widget or across a grid of facet widgets.

        ``plot_fn(widget, sub_df, sub_props)`` invokes the concrete ``plot_data`` signature.
        """
        props = props or {}
        use_facets = bool(panel_col and panel_col != "None" and panel_col in df.columns)
        if not use_facets:
            self._active_panel_col = None
            self._clear_facets()
            self.stack.setCurrentIndex(0)
            plot_fn(self.primary, df, props)
            return

        levels = list(df[panel_col].dropna().unique())[:MAX_FACETS]
        if len(levels) == 0:
            self._active_panel_col = None
            self._clear_facets()
            self.stack.setCurrentIndex(0)
            plot_fn(self.primary, df, props)
            return

        self._active_panel_col = panel_col
        self._clear_facets()
        self.stack.setCurrentIndex(1)

        n = len(levels)
        ncols = min(max_cols, max(1, int(math.ceil(math.sqrt(n)))))
        first_pw = None

        for idx, level in enumerate(levels):
            sub_df = df[df[panel_col] == level]
            sub_props = dict(props)
            if "style" in sub_props and sub_props["style"] is not None:
                st = sub_props["style"].copy()
                base_title = st.title.text
                st.title.text = f"{base_title} — {panel_col}={level}" if base_title else f"{panel_col} = {level}"
                sub_props["style"] = st
            else:
                sub_props["custom_title"] = f"{panel_col} = {level}"

            w = self.widget_cls()
            # Hide histogram stats browser inside small multiples to maximize plot area
            if hasattr(w, "browser"):
                w.browser.hide()
            w.setMinimumSize(280, 220)
            plot_fn(w, sub_df, sub_props)

            if share_axes and hasattr(w, "plot_widget"):
                if first_pw is None:
                    first_pw = w.plot_widget
                else:
                    w.plot_widget.setXLink(first_pw)
                    w.plot_widget.setYLink(first_pw)

            self._grid.addWidget(w, idx // ncols, idx % ncols)
            self.facet_widgets.append(w)

    def restyle(self, props=None) -> bool:
        if not self.is_faceted:
            return self.primary.restyle(props) if hasattr(self.primary, "restyle") else False
        ok = True
        for w in self.facet_widgets:
            if not hasattr(w, "restyle"):
                return False
            sub_props = dict(props or {})
            if "style" in sub_props and sub_props["style"] is not None:
                st = sub_props["style"].copy()
                # Preserve facet panel title
                st.title.text = w.config.title.text
                sub_props["style"] = st
            if not w.restyle(sub_props):
                ok = False
        return ok
