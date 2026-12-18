"""Applies a PlotConfig to a pyqtgraph PlotWidget (title, labels, fonts, axes, grid, background)."""
from __future__ import annotations

import html
import math

import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from plots.style.axes import StyledAxisItem
from plots.style.config import PlotConfig, AxisConfig, FontStyle

_PEN_STYLES = {
    "solid": Qt.PenStyle.SolidLine,
    "dash": Qt.PenStyle.DashLine,
    "dot": Qt.PenStyle.DotLine,
    "dashdot": Qt.PenStyle.DashDotLine,
}

DEFAULT_TITLE_PT = 11
FOOTNOTE_ROW = 4          # free row below the bottom axis in PlotItem.layout


def _theme_fg():
    return pg.mkColor(pg.getConfigOption("foreground"))


def _contrast_fg(bg_spec):
    """Returns white on dark backgrounds and black on light backgrounds so plot text is always readable."""
    if not bg_spec:
        return _theme_fg()
    c = pg.mkColor(bg_spec)
    return pg.mkColor("#ffffff") if c.lightness() < 128 else pg.mkColor("#000000")


def _html(text: str) -> str:
    return html.escape(text or "").replace("\n", "<br>")


def make_qfont(font: FontStyle, family_fallback=None):
    """Returns a QFont for a FontStyle, or None when nothing was customized."""
    family = font.family or family_fallback
    if not (family or font.size or font.bold or font.italic):
        return None
    qf = QFont()
    if family:
        qf.setFamily(family)
    if font.size:
        qf.setPointSizeF(float(font.size))
    qf.setBold(bool(font.bold))
    qf.setItalic(bool(font.italic))
    return qf


class StyleApplier:
    """Stateless helper; every method only depends on the widget, the config and the auto texts."""

    def apply(self, plot_widget: pg.PlotWidget, config: PlotConfig, auto: dict, state: dict):
        """``auto`` holds the automatic texts (title/x/y); ``state`` is a per-widget scratch dict."""
        pi = plot_widget.getPlotItem()
        bg_spec = config.figure.background or pg.getConfigOption("background")
        fg = _contrast_fg(config.figure.background) if config.figure.background else _theme_fg()
        fam = config.figure.font_family

        plot_widget.setBackground(bg_spec)
        self._margins(pi, config)

        for name in ("top", "right"):
            ax = pi.getAxis(name)
            ax.setPen(pg.mkPen(fg))
        self._axis(pi, "bottom", config.x_axis, auto.get("x", ""), fam, fg)
        self._axis(pi, "left", config.y_axis, auto.get("y", ""), fam, fg)
        vb2 = state.get("vb2")
        if vb2 is not None:
            self._axis(pi, "right", config.y2_axis, auto.get("y2", ""), fam, fg)
            self._y2_range(vb2, config)
        self._ranges(pi, config, state)
        self._legend(pi, config, fam, fg)
        self._title(pi, config, auto.get("title", ""), fam, fg, auto.get("title_suffix", ""))
        self._footnote(pi, config, fam, fg, state)

    # ------------------------------------------------------------------ figure
    @staticmethod
    def _margins(pi, config):
        m = config.figure.margins
        if m and len(m) == 4:
            pi.layout.setContentsMargins(*[float(v) for v in m])
        else:
            pi.layout.setContentsMargins(1, 1, 1, 1)

    # ------------------------------------------------------------------ axes
    def _axis(self, pi, name, cfg: AxisConfig, auto_label, fam, fg):
        axis = pi.getAxis(name)
        if isinstance(axis, StyledAxisItem):
            axis.apply_config(cfg)

        text_color = cfg.tick_font.color or fg.name()
        axis.setPen(pg.mkPen(fg))
        axis.setTextPen(pg.mkPen(text_color))
        axis.setTickFont(make_qfont(cfg.tick_font, fam))

        # grid
        if cfg.grid:
            axis.setGrid(int(cfg.grid_alpha * 255))
        else:
            axis.setGrid(False)
        if cfg.grid_color or cfg.grid_style != "solid" or cfg.grid_width != 1.0:
            axis.setTickPen(pg.mkPen(cfg.grid_color or fg, width=cfg.grid_width,
                                     style=_PEN_STYLES.get(cfg.grid_style, Qt.PenStyle.SolidLine)))
        else:
            axis.setTickPen()

        # label
        lf = cfg.label_font
        css = {"color": lf.color or text_color}
        family = lf.family or fam
        if family:
            css["font-family"] = f'"{family}"'
        if lf.size:
            css["font-size"] = f"{lf.size:g}pt"
        if lf.bold:
            css["font-weight"] = "bold"
        if lf.italic:
            css["font-style"] = "italic"
        axis.labelStyle = {}
        axis.setLabel(cfg.label or auto_label, **css)

    @staticmethod
    def _y2_range(vb2, config):
        cfg = config.y2_axis
        vb2.invertY(bool(cfg.reverse))
        if cfg.min is None and cfg.max is None:
            return
        lo, hi = vb2.viewRange()[1]
        lo = cfg.min if cfg.min is not None else lo
        hi = cfg.max if cfg.max is not None else hi
        if lo < hi:
            vb2.setYRange(lo, hi, padding=0)

    # ------------------------------------------------------------------ ranges / scale
    def _ranges(self, pi, config, state):
        vb = pi.vb
        vb.invertX(bool(config.x_axis.reverse))
        vb.invertY(bool(config.y_axis.reverse))
        last = state.setdefault("range_cfg", {})
        for ax, cfg, log in ((0, config.x_axis, pi.ctrl.logXCheck.isChecked()),
                             (1, config.y_axis, pi.ctrl.logYCheck.isChecked())):
            lo, hi = cfg.min, cfg.max
            if log:
                lo = math.log10(lo) if lo and lo > 0 else None
                hi = math.log10(hi) if hi and hi > 0 else None
            key = (lo, hi)
            if lo is None and hi is None:
                if last.get(ax, (None, None)) != (None, None):
                    vb.enableAutoRange(axis="x" if ax == 0 else "y")
                last[ax] = key
                continue
            data = None
            try:
                data = vb.childrenBounds()[ax]
            except Exception:
                pass
            if not data or data[0] is None or data[1] is None:
                data = vb.viewRange()[ax]
            span = (data[1] - data[0]) or 1.0
            pad = span * 0.02
            new_lo = lo if lo is not None else data[0] - pad
            new_hi = hi if hi is not None else data[1] + pad
            if new_lo < new_hi:
                if ax == 0:
                    vb.setRange(xRange=(new_lo, new_hi), padding=0)
                else:
                    vb.setRange(yRange=(new_lo, new_hi), padding=0)
            last[ax] = key

    @staticmethod
    def set_scale(pi, config, allowed=()):
        """Switches axes to log/linear. Must run BEFORE items are added (pyqtgraph transforms the data)."""
        want_x = config.x_axis.scale == "log" and "x" in allowed
        want_y = config.y_axis.scale == "log" and "y" in allowed
        if pi.ctrl.logXCheck.isChecked() != want_x or pi.ctrl.logYCheck.isChecked() != want_y:
            pi.setLogMode(x=want_x, y=want_y)

    # ------------------------------------------------------------------ legend
    _ANCHORS = {   # position -> (itemPos, parentPos, offset)
        "top-right": ((1, 0), (1, 0), (-10, 10)),
        "top-left": ((0, 0), (0, 0), (10, 10)),
        "bottom-right": ((1, 1), (1, 1), (-10, -10)),
        "bottom-left": ((0, 1), (0, 1), (10, -10)),
    }

    def _legend(self, pi, config, fam, fg):
        legend = getattr(pi, "legend", None)
        if legend is None:
            return
        lc = config.legend
        has_entries = len(legend.items) > 0
        legend.setVisible(bool(lc.show and has_entries))
        if not (lc.show and has_entries):
            return
        item_pos, parent_pos, offset = self._ANCHORS.get(lc.position, self._ANCHORS["top-left"])
        legend.anchor(item_pos, parent_pos, offset)
        size_str = f"{(lc.font_size or 9):g}pt"
        legend.setLabelTextSize(size_str)
        legend.setLabelTextColor(fg)
        # pyqtgraph's setLabelTextSize/Color only mutates label.opts without re-rendering existing items
        for _sample, label in legend.items:
            label.setText(label.text, size=size_str, color=fg.name())
        legend.setColumnCount(max(1, int(lc.columns)))
        if hasattr(legend, "updateSize"):
            legend.updateSize()
        if lc.frame:
            legend.setPen(pg.mkPen(fg))
            bg = pg.mkColor(config.figure.background or pg.getConfigOption("background"))
            bg.setAlpha(200)
            legend.setBrush(pg.mkBrush(bg))
        else:
            legend.setPen(pg.mkPen(None))
            legend.setBrush(pg.mkBrush(None))

    # ------------------------------------------------------------------ title / subtitle / footnote
    def _title(self, pi, config, auto_title, fam, fg, suffix=""):
        text = config.title.text or auto_title
        if suffix:
            text = f"{text}\n{suffix}" if text else suffix
        sub = config.subtitle.text
        tf = config.title.font
        if not text and not sub:
            pi.setTitle(None)
            return
        size_pt = tf.size or DEFAULT_TITLE_PT
        body = _html(text)
        if sub:
            sf = config.subtitle.font
            sub_css = f"font-size:{(sf.size or max(6, size_pt - 3)):g}pt;"
            sub_css += f"color:{sf.color or fg.name()};"
            if sf.bold:
                sub_css += "font-weight:bold;"
            if sf.italic:
                sub_css += "font-style:italic;"
            if sf.family:
                sub_css += f'font-family:"{sf.family}";'
            body += f"<br><span style='{sub_css}'>{_html(sub)}</span>"
        args = dict(color=tf.color or fg.name(), size=f"{size_pt:g}pt", bold=bool(tf.bold), italic=bool(tf.italic))
        family = tf.family or fam
        if family:
            args["family"] = f'"{family}"'
        elif "family" in pi.titleLabel.opts:
            del pi.titleLabel.opts["family"]
        pi.setTitle(body, **args)
        h = max(30, pi.titleLabel.item.boundingRect().height() + 4)
        pi.titleLabel.setMaximumHeight(h)
        pi.layout.setRowFixedHeight(0, h)

    def _footnote(self, pi, config, fam, fg, state):
        label = state.get("footnote_label")
        text = config.footnote.text
        if label is None:
            if not text:
                return
            label = pg.LabelItem("", justify="left")
            pi.layout.addItem(label, FOOTNOTE_ROW, 1)
            state["footnote_label"] = label
        if not text:
            label.setVisible(False)
            pi.layout.setRowFixedHeight(FOOTNOTE_ROW, 0)
            label.setMaximumHeight(0)
            return
        ff = config.footnote.font
        args = dict(color=ff.color or fg.name(), size=f"{(ff.size or 9):g}pt",
                    bold=bool(ff.bold), italic=bool(ff.italic), justify="left")
        family = ff.family or fam
        if family:
            args["family"] = f'"{family}"'
        elif "family" in label.opts:
            del label.opts["family"]
        label.setVisible(True)
        label.setMaximumHeight(1000)
        label.setText(_html(text), **args)
        h = label.item.boundingRect().height() + 4
        label.setMaximumHeight(h)
        pi.layout.setRowFixedHeight(FOOTNOTE_ROW, h)
