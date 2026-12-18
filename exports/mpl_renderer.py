"""Publication-quality Matplotlib renderer driven by the same PlotConfig + DataFrame used interactively.

Uses Matplotlib's OO API (Figure + FigureCanvasAgg) without pyplot so it is thread/GUI-safe and
produces crisp PNG (any DPI), vector SVG and vector PDF outputs.
"""
from __future__ import annotations

import io
import math

import numpy as np
import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, MultipleLocator

from plots.plot_utils import TAB10_COLORS, box_stats, _parse_limit
from plots.stats_overlays import fit_trendline, confidence_ellipse, capability_stats, capability_summary_text
from plots.style.config import PlotConfig, AxisConfig
from plots.style.series import get_series, series_label, ordered, is_continuous_color, colormap_name

_MPL_LS = {"solid": "-", "dash": "--", "dot": ":", "dashdot": "-."}
_MPL_MARKER = {"o": "o", "s": "s", "t": "^", "d": "D", "+": "+", "x": "x", "star": "*", "p": "p", "h": "h", "none": None}
_MPL_LEGEND_LOC = {
    "top-right": "upper right",
    "top-left": "upper left",
    "bottom-right": "lower right",
    "bottom-left": "lower left",
}


def _hex_tab10(idx: int) -> str:
    r, g, b = TAB10_COLORS[idx % len(TAB10_COLORS)]
    return f"#{r:02x}{g:02x}{b:02x}"


def _cat_hex(cat, props: dict, idx: int) -> str:
    return (props.get("cat_colors") or {}).get(str(cat)) or _hex_tab10(idx)


def _is_dark_bg(bg: str) -> bool:
    c = (bg or "#ffffff").lstrip("#")
    if len(c) != 6:
        return False
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return (0.299 * r + 0.587 * g + 0.114 * b) < 128


def _format_axis(ax, cfg: AxisConfig, which: str, auto_label: str, fg: str, fam: str | None, is_categorical=False):
    label = cfg.label or auto_label
    lf = cfg.label_font
    lkw = {"color": lf.color or fg}
    if lf.size:
        lkw["fontsize"] = lf.size
    if lf.bold:
        lkw["fontweight"] = "bold"
    if lf.italic:
        lkw["fontstyle"] = "italic"
    if lf.family or fam:
        lkw["fontfamily"] = lf.family or fam
    if which == "x":
        ax.set_xlabel(label, **lkw)
    else:
        ax.set_ylabel(label, **lkw)

    tf = cfg.tick_font
    tkw = {"colors": tf.color or fg}
    if tf.size:
        tkw["labelsize"] = tf.size
    ax.tick_params(axis=which, **tkw)
    if which == "x" and cfg.tick_rotation:
        for lbl in ax.get_xticklabels():
            lbl.set_rotation(cfg.tick_rotation)
            lbl.set_ha("right" if cfg.tick_rotation > 0 else "left")

    if cfg.scale == "log":
        if which == "x":
            ax.set_xscale("log")
        else:
            ax.set_yscale("log")

    if not is_categorical and cfg.scale != "log":
        d = cfg.decimals
        fmt = cfg.tick_format
        if fmt == "sci":
            fn = lambda v, _p, d=d: f"{v:.{d}e}"
        elif fmt == "percent":
            fn = lambda v, _p, d=d: f"{v * 100:.{d}f}%"
        elif fmt == "thousands":
            fn = lambda v, _p, d=d: f"{v:,.{d}f}"
        elif fmt == "fixed":
            fn = lambda v, _p, d=d: f"{v:.{d}f}"
        else:
            fn = None
        if fn is not None:
            axis_obj = ax.xaxis if which == "x" else ax.yaxis
            axis_obj.set_major_formatter(FuncFormatter(fn))
        if cfg.major_step and cfg.major_step > 0:
            axis_obj = ax.xaxis if which == "x" else ax.yaxis
            axis_obj.set_major_locator(MultipleLocator(cfg.major_step))

    if cfg.min is not None or cfg.max is not None:
        if which == "x":
            lo, hi = ax.get_xlim()
            ax.set_xlim(cfg.min if cfg.min is not None else lo, cfg.max if cfg.max is not None else hi)
        else:
            lo, hi = ax.get_ylim()
            ax.set_ylim(cfg.min if cfg.min is not None else lo, cfg.max if cfg.max is not None else hi)
    if cfg.reverse:
        if which == "x":
            ax.invert_xaxis()
        else:
            ax.invert_yaxis()

    if cfg.grid:
        ax.grid(True, which="major", axis=which,
                color=cfg.grid_color or fg, alpha=cfg.grid_alpha,
                linestyle=_MPL_LS.get(cfg.grid_style, "-"), linewidth=cfg.grid_width)
        if cfg.minor_ticks:
            ax.minorticks_on()
            ax.grid(True, which="minor", axis=which, color=cfg.grid_color or fg,
                    alpha=cfg.grid_alpha * 0.45, linestyle=":", linewidth=0.6)
    else:
        ax.grid(False, axis=which)


def _draw_limits_and_annotations(ax, props: dict, config: PlotConfig, limit_orientation="horizontal"):
    for key, ckey in (("limit_upper", "color_upper"), ("limit_lower", "color_lower")):
        val = _parse_limit(props.get(key, ""))
        if val is None:
            continue
        col = props.get(ckey, "#FF0000")
        if limit_orientation == "horizontal":
            ax.axhline(val, color=col, linestyle="--", linewidth=1.6, zorder=4)
        else:
            ax.axvline(val, color=col, linestyle="--", linewidth=1.6, zorder=4)

    for ann in (config.annotations or []):
        ls = _MPL_LS.get(ann.line_style, "--")
        col = ann.color or "#d62728"
        if ann.kind == "hline":
            ax.axhline(ann.value, color=col, linestyle=ls, linewidth=ann.line_width or 1.5, zorder=5)
            if ann.label:
                ax.annotate(ann.label, xy=(0.98, ann.value), xycoords=("axes fraction", "data"),
                            ha="right", va="bottom", color=col, fontsize=9)
        elif ann.kind == "vline":
            ax.axvline(ann.value, color=col, linestyle=ls, linewidth=ann.line_width or 1.5, zorder=5)
            if ann.label:
                ax.annotate(ann.label, xy=(ann.value, 0.96), xycoords=("data", "axes fraction"),
                            ha="right", va="top", color=col, fontsize=9)
        elif ann.kind == "hband" and ann.value2 is not None:
            lo, hi = sorted((ann.value, ann.value2))
            ax.axhspan(lo, hi, color=col, alpha=ann.alpha, zorder=1)
        elif ann.kind == "vband" and ann.value2 is not None:
            lo, hi = sorted((ann.value, ann.value2))
            ax.axvspan(lo, hi, color=col, alpha=ann.alpha, zorder=1)
        elif ann.kind == "text" and ann.label and ann.value2 is not None:
            ax.text(ann.value, ann.value2, ann.label, color=col, fontsize=9,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=col, alpha=0.85), zorder=6)


def _apply_legend(ax, config: PlotConfig, fg: str, extra_handles=None, extra_labels=None):
    handles, labels = ax.get_legend_handles_labels()
    if extra_handles:
        handles = list(handles) + list(extra_handles)
        labels = list(labels) + list(extra_labels)
    if not handles or not config.legend.show:
        return
    lg = config.legend
    leg = ax.legend(handles, labels, loc=_MPL_LEGEND_LOC.get(lg.position, "upper left"),
                    ncol=max(1, int(lg.columns)), frameon=lg.frame,
                    fontsize=lg.font_size or 9)
    for txt in leg.get_texts():
        txt.set_color(fg)


# ------------------------------------------------------------------ per-kind panel renderers
def _render_scatter(fig, ax, df, x_col, y_col, color_col, y2_col, props, config, fg):
    if x_col not in df.columns or y_col not in df.columns:
        return {"x": "", "y": "", "title": ""}, False, False
    opts = config.options or {}
    cols = [x_col, y_col]
    for c in (color_col, opts.get("size_col"), opts.get("label_col")):
        if c and c != "None" and c in df.columns and c not in cols:
            cols.append(c)
    valid = df[cols].dropna()
    if valid.empty:
        return {"x": x_col, "y": y_col, "title": f"{y_col} vs {x_col}"}, False, False

    x = valid[x_col].to_numpy(dtype=float)
    y = valid[y_col].to_numpy(dtype=float)
    for arr_name, j_key, seed in (("x", "jitter_x", 42), ("y", "jitter_y", 43)):
        j = float(opts.get(j_key, 0.0))
        if j > 0:
            arr = x if arr_name == "x" else y
            span = float(np.nanstd(arr)) or float(np.nanmax(arr) - np.nanmin(arr)) or 1.0
            arr = arr + np.random.default_rng(seed).uniform(-j * span, j * span, size=len(arr))
            if arr_name == "x": x = arr
            else: y = arr

    base_sz = float(props.get("point_size", 5)) ** 1.6 * 2.5
    size_col = opts.get("size_col")
    if size_col and size_col != "None" and size_col in valid.columns:
        sv = valid[size_col].to_numpy(dtype=float)
        lo, hi = float(np.nanmin(sv)), float(np.nanmax(sv))
        smin, smax = float(opts.get("size_min", 4)) ** 1.6 * 2.0, float(opts.get("size_max", 24)) ** 1.6 * 2.0
        sizes = np.full(len(sv), (smin + smax) / 2.0) if hi <= lo else smin + np.clip((sv - lo) / (hi - lo), 0, 1) * (smax - smin)
    else:
        sizes = base_sz

    alpha = float(opts.get("alpha", 0.85))
    marker = _MPL_MARKER.get(opts.get("marker", "o"), "o") or "o"
    edge = fg if opts.get("edge", False) else "none"

    continuous = bool(color_col and color_col != "None" and color_col in valid.columns
                      and is_continuous_color(valid[color_col], config))
    if continuous:
        cc = config.color
        cv = valid[color_col].to_numpy(dtype=float)
        sc = ax.scatter(x, y, c=cv, cmap=colormap_name(config), s=sizes, alpha=alpha,
                        marker=marker, edgecolors=edge, linewidths=0.6,
                        vmin=cc.vmin, vmax=cc.vmax)
        cbar = fig.colorbar(sc, ax=ax, pad=0.02)
        cbar.set_label(cc.label or color_col, color=fg)
        cbar.ax.tick_params(colors=fg)
    elif color_col and color_col != "None" and color_col in valid.columns:
        cats = valid[color_col].unique()
        didx = {c: i for i, c in enumerate(cats)}
        for cat in ordered(cats, config):
            st = get_series(config, cat)
            if not st.visible:
                continue
            mask = (valid[color_col] == cat).to_numpy()
            c_hex = _cat_hex(cat, props, didx[cat])
            s_cat = sizes[mask] if isinstance(sizes, np.ndarray) else ((st.marker_size or props.get("point_size", 5)) ** 1.6 * 2.5)
            ax.scatter(x[mask], y[mask], color=c_hex, s=s_cat, alpha=st.alpha if st.alpha is not None else alpha,
                       marker=_MPL_MARKER.get(st.marker, marker) or "o",
                       edgecolors=edge, linewidths=0.6, label=series_label(config, cat))
    else:
        has_y2 = bool(y2_col and y2_col != "None" and y2_col in df.columns)
        ax.scatter(x, y, color=props.get("color_base", "#1f77b4"), s=sizes, alpha=alpha,
                   marker=marker, edgecolors=edge, linewidths=0.6, label=y_col if has_y2 else None)

    # Trendlines & ellipses
    trend_kind = opts.get("trendline", "none")
    if trend_kind == "none" and props.get("linear_regression", False):
        trend_kind = "linear"
    title_suffix = ""
    if trend_kind != "none":
        res = fit_trendline(valid[x_col].to_numpy(dtype=float), valid[y_col].to_numpy(dtype=float), trend_kind)
        if res is not None:
            ax.plot(res["x"], res["y"], color="#d62728", linestyle="--", linewidth=2.0, zorder=4)
            if opts.get("trend_ci", False) and res["lo"] is not None:
                ax.fill_between(res["x"], res["lo"], res["hi"], color="#d62728", alpha=0.18, zorder=3)
            r2s = f"  (R² = {res['r2']:.3g})" if res["r2"] is not None else ""
            title_suffix = f"\nReg: {res['eq']}{r2s}"
    if opts.get("conf_ellipse", False):
        ell = confidence_ellipse(valid[x_col].to_numpy(dtype=float), valid[y_col].to_numpy(dtype=float), 0.95)
        if ell is not None:
            ax.plot(ell[0], ell[1], color=props.get("color_base", "#1f77b4"), linestyle=":", linewidth=1.6)

    # Y2
    h2, l2 = [], []
    if y2_col and y2_col != "None" and y2_col in df.columns:
        sub2 = df[[x_col, y2_col]].dropna()
        if not sub2.empty:
            ax2 = ax.twinx()
            st2 = config.y2_style
            sc2 = ax2.scatter(sub2[x_col].to_numpy(dtype=float), sub2[y2_col].to_numpy(dtype=float),
                              color=config.y2_color, marker=_MPL_MARKER.get(st2.marker, "^") or "^",
                              s=base_sz, label=st2.label or f"{y2_col} (Y2)")
            _format_axis(ax2, config.y2_axis, "y", y2_col, fg, config.figure.font_family)
            h2, l2 = ax2.get_legend_handles_labels()

    _draw_limits_and_annotations(ax, props, config, "horizontal")
    _apply_legend(ax, config, fg, h2, l2)
    return {"x": x_col, "y": y_col, "title": f"{y_col} vs {x_col}{title_suffix}"}, False, False


def _render_box(fig, ax, df, x_col, y_col, hue_col, props, config, fg):
    if not y_col or y_col == "None" or y_col not in df.columns:
        return {"x": "", "y": "", "title": ""}, False, False
    opts = config.options or {}
    horizontal = bool(opts.get("horizontal", False))
    whisker_mode = opts.get("whisker_mode", "1.5*IQR")
    box_w = float(opts.get("box_width", 0.5))
    x_val = x_col if x_col and x_col != "None" and x_col in df.columns else None
    hue_val = hue_col if hue_col and hue_col != "None" and hue_col in df.columns else None

    cols = [y_col] + [c for c in (x_val, hue_val) if c]
    valid = df[cols].dropna()
    if valid.empty:
        return {"x": x_val or "", "y": y_col, "title": f"Box Plot: {y_col}"}, False, False

    group_col = x_val or hue_val
    groups_data, labels, colors = [], [], []
    if group_col:
        grps = dict(list(valid.groupby(group_col)))
        keys = ordered(grps, config) if hue_val and not x_val else list(grps)
        sort_by = opts.get("sort_by", "none")
        if sort_by == "median_asc": keys = sorted(keys, key=lambda k: float(np.median(grps[k][y_col])))
        elif sort_by == "median_desc": keys = sorted(keys, key=lambda k: float(np.median(grps[k][y_col])), reverse=True)
        elif sort_by == "mean_asc": keys = sorted(keys, key=lambda k: float(np.mean(grps[k][y_col])))
        elif sort_by == "mean_desc": keys = sorted(keys, key=lambda k: float(np.mean(grps[k][y_col])), reverse=True)
        elif sort_by == "name": keys = sorted(keys, key=str)
        for i, k in enumerate(keys):
            groups_data.append(grps[k][y_col].to_numpy(dtype=float))
            labels.append(str(k))
            colors.append(_cat_hex(k, props, i) if hue_val else props.get("color_base", "#1f77b4"))
    else:
        groups_data = [valid[y_col].to_numpy(dtype=float)]
        labels = [y_col]
        colors = [props.get("color_base", "#1f77b4")]

    whis = (0, 100) if whisker_mode == "min-max" else ((5, 95) if whisker_mode == "p5-p95" else ((10, 90) if whisker_mode == "p10-p90" else 1.5))
    bp = ax.boxplot(groups_data, positions=np.arange(len(groups_data)), widths=box_w, vert=not horizontal,
                    patch_artist=True, whis=whis, showfliers=opts.get("show_outliers", True),
                    showmeans=opts.get("mean_marker", False),
                    meanprops={"marker": "D", "markerfacecolor": props.get("color_means", "#d62728"), "markeredgecolor": fg},
                    medianprops={"color": fg, "linewidth": 1.8},
                    boxprops={"edgecolor": fg}, whiskerprops={"color": fg}, capprops={"color": fg},
                    flierprops={"marker": "o", "markersize": 4, "markerfacecolor": fg, "markeredgecolor": "none"})
    for patch, col in zip(bp["boxes"], colors):
        patch.set_facecolor(col)
        patch.set_alpha(0.8)

    if opts.get("show_points", False):
        for i, arr in enumerate(groups_data):
            rng = np.random.default_rng(i + 17)
            pts = rng.choice(arr, size=min(len(arr), 1000), replace=False)
            jit = i + rng.uniform(-box_w * 0.3, box_w * 0.3, size=len(pts))
            if horizontal: ax.scatter(pts, jit, s=10, color=fg, alpha=0.35, zorder=3)
            else: ax.scatter(jit, pts, s=10, color=fg, alpha=0.35, zorder=3)

    if opts.get("connect_means", False) and len(groups_data) >= 2:
        means = [float(np.mean(a)) for a in groups_data]
        pos = np.arange(len(groups_data))
        if horizontal: ax.plot(means, pos, color=props.get("color_means", "#d62728"), linestyle="--", linewidth=1.8, zorder=5)
        else: ax.plot(pos, means, color=props.get("color_means", "#d62728"), linestyle="--", linewidth=1.8, zorder=5)

    if horizontal:
        ax.set_yticks(np.arange(len(labels))); ax.set_yticklabels(labels)
    else:
        ax.set_xticks(np.arange(len(labels))); ax.set_xticklabels(labels)

    _draw_limits_and_annotations(ax, props, config, "vertical" if horizontal else "horizontal")
    auto = {"x": y_col, "y": x_val or "", "title": f"Box Plot: {y_col}"} if horizontal else {"x": x_val or "", "y": y_col, "title": f"Box Plot: {y_col}"}
    return auto, not horizontal, horizontal


def _render_bar(fig, ax, df, x_col, y_col, hue_col, props, config, fg):
    if not x_col or x_col == "None" or x_col not in df.columns:
        return {"x": "", "y": "", "title": ""}, False, False
    opts = config.options or {}
    agg = opts.get("agg", "mean")
    bar_mode = opts.get("bar_mode", "grouped")
    horizontal = bool(opts.get("horizontal", False))
    bw = float(opts.get("bar_width", 0.6))
    y_val = y_col if y_col and y_col != "None" and y_col in df.columns else None
    hue_val = hue_col if hue_col and hue_col != "None" and hue_col in df.columns else None

    cols = [x_col] + [c for c in (y_val, hue_val) if c]
    valid = df[cols].dropna()
    if valid.empty:
        return {"x": x_col, "y": y_val or "Count", "title": "Bar Plot"}, False, False

    if hue_val:
        grp = valid.groupby([x_col, hue_val])
        counts = (grp.size() if (not y_val or agg == "count") else getattr(grp[y_val], agg)()).unstack(fill_value=0.0)
        cats = list(counts.index)
        xs = np.arange(len(cats), dtype=float)
        hues = [h for h in ordered(counts.columns, config) if get_series(config, h).visible]
        didx = {c: i for i, c in enumerate(counts.columns)}
        if bar_mode in ("stacked", "stacked_100"):
            totals = counts[hues].sum(axis=1).replace(0, np.nan) if (bar_mode == "stacked_100" and hues) else None
            base = np.zeros(len(cats), dtype=float)
            for h in hues:
                vals = counts[h].to_numpy(dtype=float)
                if totals is not None:
                    vals = np.nan_to_num(vals / totals.to_numpy(dtype=float) * 100.0, nan=0.0)
                col = _cat_hex(h, props, didx[h])
                if horizontal: ax.barh(xs, vals, left=base, height=bw, color=col, label=series_label(config, h))
                else: ax.bar(xs, vals, bottom=base, width=bw, color=col, label=series_label(config, h))
                base = base + vals
        else:
            w = min(0.85, bw + 0.2) / max(1, len(hues))
            for i, h in enumerate(hues):
                vals = counts[h].to_numpy(dtype=float)
                xp = xs + (i - len(hues) / 2.0 + 0.5) * w
                col = _cat_hex(h, props, didx[h])
                if horizontal: ax.barh(xp, vals, height=w, color=col, label=series_label(config, h))
                else: ax.bar(xp, vals, width=w, color=col, label=series_label(config, h))
    else:
        counts = valid[x_col].value_counts().astype(float) if (not y_val or agg == "count") else getattr(valid.groupby(x_col)[y_val], agg)().astype(float)
        sort_by = opts.get("sort_by", "none")
        if sort_by == "value_desc": counts = counts.sort_values(ascending=False)
        elif sort_by == "value_asc": counts = counts.sort_values(ascending=True)
        elif sort_by == "name": counts = counts.loc[sorted(counts.index, key=str)]
        cats = list(counts.index)
        xs = np.arange(len(cats), dtype=float)
        vals = counts.to_numpy(dtype=float)
        col = props.get("color_base", "#1f77b4")
        if horizontal: ax.barh(xs, vals, height=bw, color=col)
        else: ax.bar(xs, vals, width=bw, color=col)

    labels = [str(c) for c in cats]
    if horizontal:
        ax.set_yticks(np.arange(len(labels))); ax.set_yticklabels(labels)
    else:
        ax.set_xticks(np.arange(len(labels))); ax.set_xticklabels(labels)

    _draw_limits_and_annotations(ax, props, config, "vertical" if horizontal else "horizontal")
    _apply_legend(ax, config, fg)
    val_lbl = "Percent (%)" if (hue_val and bar_mode == "stacked_100") else (y_val or "Count")
    auto = {"x": val_lbl, "y": x_col, "title": "Bar Plot"} if horizontal else {"x": x_col, "y": val_lbl, "title": "Bar Plot"}
    return auto, not horizontal, horizontal


def _render_hist(fig, ax, df, x_col, hue_col, props, config, fg):
    if not x_col or x_col == "None" or x_col not in df.columns:
        return {"x": "", "y": "", "title": ""}, False, False
    opts = config.options or {}
    norm = opts.get("norm", "count")
    fit = opts.get("fit", "none")
    bin_spec = int(opts.get("bins", 20)) if opts.get("bin_method", "auto") == "fixed" else opts.get("bin_method", "auto")
    alpha = float(opts.get("bar_alpha", 0.70))
    edge = fg if opts.get("bar_edge", True) else "none"
    hue_val = hue_col if hue_col and hue_col != "None" and hue_col in df.columns else None

    cols = [x_col] + ([hue_val] if hue_val else [])
    valid = df[cols].dropna()
    if valid.empty or not pd.api.types.is_numeric_dtype(valid[x_col]):
        return {"x": x_col, "y": "Count", "title": f"Histogram of {x_col}"}, False, False

    vals_all = valid[x_col].to_numpy(dtype=float)
    edges = np.histogram_bin_edges(vals_all, bins=bin_spec)
    hist_kw = dict(bins=edges, alpha=alpha, edgecolor=edge, linewidth=0.7,
                   density=(norm == "density"), cumulative=(norm == "cumulative"))

    if hue_val:
        grps = dict(list(valid.groupby(hue_val)))
        didx = {c: i for i, c in enumerate(grps)}
        for name in ordered(grps, config):
            st = get_series(config, name)
            if not st.visible:
                continue
            v = grps[name][x_col].to_numpy(dtype=float)
            weights = np.full(len(v), 100.0 / len(v)) if norm in ("percent", "cumulative") else None
            ax.hist(v, weights=weights, color=_cat_hex(name, props, didx[name]), label=series_label(config, name), **hist_kw)
    else:
        weights = np.full(len(vals_all), 100.0 / len(vals_all)) if norm in ("percent", "cumulative") else None
        ax.hist(vals_all, weights=weights, color=props.get("color_base", "#1f77b4"), **hist_kw)
        if fit in ("normal", "kde") and len(vals_all) >= 2:
            xs = np.linspace(float(edges[0]), float(edges[-1]), 200)
            avg_w = float(np.mean(np.diff(edges)))
            from scipy import stats as sp_stats
            if fit == "normal":
                mu, sd = float(np.mean(vals_all)), float(np.std(vals_all, ddof=1))
                if sd > 0:
                    ys = sp_stats.norm.cdf(xs, mu, sd) * 100.0 if norm == "cumulative" else sp_stats.norm.pdf(xs, mu, sd) * (1.0 if norm == "density" else (avg_w * 100.0 if norm == "percent" else avg_w * len(vals_all)))
                    ax.plot(xs, ys, color=props.get("color_upper", "#d62728"), linewidth=2.0)
            elif fit == "kde":
                pdf = sp_stats.gaussian_kde(vals_all)(xs)
                ys = pdf * (1.0 if norm == "density" else (avg_w * 100.0 if norm == "percent" else avg_w * len(vals_all)))
                ax.plot(xs, ys, color=props.get("color_upper", "#d62728"), linewidth=2.0)

    # Capability overlay
    lsl = _parse_limit(props.get("limit_lower", ""))
    usl = _parse_limit(props.get("limit_upper", ""))
    target = _parse_limit(opts.get("target", ""))
    if target is not None:
        ax.axvline(target, color="#2ca02c", linestyle=":", linewidth=1.8)
    if opts.get("shade_spec", False) and lsl is not None and usl is not None and lsl < usl:
        ax.axvspan(lsl, usl, color="#2ecc71", alpha=0.14, zorder=0)
    if opts.get("show_capability", True) and (lsl is not None or usl is not None):
        cap = capability_stats(vals_all, lsl=lsl, usl=usl, target=target)
        if cap is not None:
            ax.text(0.98, 0.96, capability_summary_text(cap), transform=ax.transAxes,
                    ha="right", va="top", fontsize=8.5, color=fg,
                    bbox=dict(boxstyle="round,pad=0.35", facecolor=config.figure.background or "white", edgecolor=fg, alpha=0.9))

    _draw_limits_and_annotations(ax, props, config, "vertical")
    _apply_legend(ax, config, fg)
    y_lbls = {"count": "Count", "percent": "Percent (%)", "density": "Density", "cumulative": "Cumulative (%)"}
    return {"x": x_col, "y": y_lbls.get(norm, "Count"), "title": f"Histogram of {x_col}"}, False, False


def _render_line(fig, ax, df, x_col, y_col, hue_col, y2_col, props, config, fg):
    if not x_col or x_col == "None" or x_col not in df.columns or not y_col or y_col == "None" or y_col not in df.columns:
        return {"x": "", "y": "", "title": ""}, False, False
    opts = config.options or {}
    line_mode = opts.get("line_mode", "line")
    rolling = int(opts.get("rolling", 0))
    hue_val = hue_col if hue_col and hue_col != "None" and hue_col in df.columns else None
    cols = [x_col, y_col] + ([hue_val] if hue_val else [])
    valid = df[cols].dropna().sort_values(by=x_col)
    if valid.empty:
        return {"x": x_col, "y": y_col, "title": f"Line Plot: {y_col} over {x_col}"}, False, False

    def _plot_one(sub, col, ls, lw, mk, label):
        xs = sub[x_col].to_numpy()
        ys = sub[y_col].to_numpy(dtype=float)
        if line_mode == "step":
            ax.step(xs, ys, where="post", color=col, linestyle=ls, linewidth=lw, label=label)
        else:
            ax.plot(xs, ys, color=col, linestyle=ls, linewidth=lw, marker=mk, markersize=4, label=label)
            if line_mode == "area":
                ax.fill_between(xs, 0, ys, color=col, alpha=0.22)
        if rolling > 1 and len(ys) >= rolling:
            ma = pd.Series(ys).rolling(rolling, min_periods=1).mean().to_numpy()
            ax.plot(xs, ma, color=col, linestyle="--", linewidth=lw + 0.7)

    if hue_val:
        grps = dict(list(valid.groupby(hue_val)))
        didx = {c: i for i, c in enumerate(grps)}
        for name in ordered(grps, config):
            st = get_series(config, name)
            if not st.visible:
                continue
            _plot_one(grps[name], _cat_hex(name, props, didx[name]), _MPL_LS.get(st.line_style, "-"),
                      st.line_width or float(opts.get("line_width", 2.0)), _MPL_MARKER.get(st.marker, "o"),
                      series_label(config, name))
    else:
        has_y2 = bool(y2_col and y2_col != "None" and y2_col in df.columns)
        _plot_one(valid, props.get("color_base", "#1f77b4"), _MPL_LS.get(opts.get("line_style", "solid"), "-"),
                  float(opts.get("line_width", 2.0)), _MPL_MARKER.get(opts.get("marker", "o"), "o"),
                  y_col if has_y2 else None)

    h2, l2 = [], []
    if y2_col and y2_col != "None" and y2_col in df.columns:
        sub2 = df[[x_col, y2_col]].dropna().sort_values(by=x_col)
        if not sub2.empty:
            ax2 = ax.twinx()
            st2 = config.y2_style
            ax2.plot(sub2[x_col].to_numpy(), sub2[y2_col].to_numpy(dtype=float), color=config.y2_color,
                     linestyle=_MPL_LS.get(st2.line_style, "-"), linewidth=st2.line_width or 2.0,
                     marker=_MPL_MARKER.get(st2.marker, "^"), markersize=4, label=st2.label or f"{y2_col} (Y2)")
            _format_axis(ax2, config.y2_axis, "y", y2_col, fg, config.figure.font_family)
            h2, l2 = ax2.get_legend_handles_labels()

    _draw_limits_and_annotations(ax, props, config, "horizontal")
    _apply_legend(ax, config, fg, h2, l2)
    is_cat_x = not pd.api.types.is_numeric_dtype(valid[x_col]) and not pd.api.types.is_datetime64_any_dtype(valid[x_col])
    return {"x": x_col, "y": y_col, "title": f"Line Plot: {y_col} over {x_col}"}, is_cat_x, False


def _render_pie(fig, ax, df, x_col, y_col, props, config, fg):
    from plots.other_plots import prepare_pie_data
    from utils.i18n import tr

    opts = config.options or {}
    labels, values, total = prepare_pie_data(df, x_col, y_col, opts)
    if not labels or total <= 0:
        ax.axis("off")
        return {"x": "", "y": "", "title": ""}, True, True

    hole = max(0.0, min(0.75, float(opts.get("hole_ratio", 0.0))))
    start_deg = float(opts.get("start_angle", 90.0))
    label_mode = opts.get("label_mode", "percent")
    explode_top = bool(opts.get("explode_top", False))

    colors = [_cat_hex(l, props, i) for i, l in enumerate(labels)]
    explode = [0.07 if (explode_top and i == 0 and len(labels) > 1) else 0.0 for i in range(len(labels))]

    def _autopct(pct):
        if label_mode == "none" or pct < 2.5:
            return ""
        if label_mode == "value":
            return f"{pct * total / 100.0:.4g}"
        return f"{pct:.1f}%"

    wedgeprops = {"edgecolor": config.figure.background or "#ffffff", "linewidth": 1.4}
    if hole > 0.01:
        wedgeprops["width"] = 1.0 - hole

    pie_labels = labels if label_mode == "name_percent" else None
    ax.pie(
        values,
        labels=pie_labels,
        colors=colors,
        explode=explode,
        startangle=start_deg,
        counterclock=False,
        autopct=_autopct if label_mode != "none" else None,
        pctdistance=(1.0 + hole) * 0.5 if hole > 0.1 else 0.68,
        wedgeprops=wedgeprops,
        textprops={"color": fg, "fontsize": 9},
    )
    if hole >= 0.25:
        ax.text(0, 0, f"{tr('pivot.total')}\n{total:.4g}", ha="center", va="center",
                fontsize=10, fontweight="bold", color=fg)
    ax.set_aspect("equal")
    if config.legend.show:
        ax.legend(labels, loc="center left", bbox_to_anchor=(1.0, 0.5), frameon=config.legend.frame)
    title = tr("plot.pie_title_val", val=y_col, cat=x_col) if (y_col and y_col != "None") else tr("plot.pie_title", cat=x_col)
    return {"x": "", "y": "", "title": title}, True, True


def _render_radar(fig, ax, df, num_cols, color_col, props, config, fg):
    from plots.other_plots import prepare_radar_data
    from utils.i18n import tr

    opts = config.options or {}
    axes_names, series_list = prepare_radar_data(df, num_cols, color_col, opts)
    if len(axes_names) < 3 or not series_list:
        return {"x": "", "y": "", "title": ""}, True, True

    n = len(axes_names)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles_closed = angles + angles[:1]
    fill_alpha = max(0.0, min(0.9, float(opts.get("fill_alpha", 0.25))))
    line_w = float(opts.get("line_width", 2.2))
    show_markers = bool(opts.get("show_markers", True))
    rings = max(2, min(8, int(opts.get("grid_rings", 5))))

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)
    ax.set_xticks(angles)
    ax.set_xticklabels(axes_names, color=fg, fontsize=9, fontweight="bold")
    ring_vals = np.linspace(1.0 / rings, 1.0, rings)
    ax.set_yticks(ring_vals)
    ax.set_yticklabels([f"{int(round(r * 100))}%" for r in ring_vals], color="gray", fontsize=7.5)
    ax.set_ylim(0, 1.05)

    for idx, (grp, norm_vals, _raw_vals) in enumerate(series_list):
        vals_closed = norm_vals.tolist() + [norm_vals[0]]
        col = _cat_hex(grp, props, idx)
        ax.plot(angles_closed, vals_closed, color=col, linewidth=line_w,
                marker="o" if show_markers else None, markersize=4.5, label=grp)
        if fill_alpha > 0:
            ax.fill(angles_closed, vals_closed, color=col, alpha=fill_alpha)

    if config.legend.show:
        ax.legend(loc="upper right", bbox_to_anchor=(1.22, 1.08), frameon=config.legend.frame)
    title = tr("plot.radar_title_grp", grp=color_col) if (color_col and color_col != "None") else tr("plot.radar_title")
    return {"x": "", "y": "", "title": title}, True, True


# ------------------------------------------------------------------ public entry points
def build_figure(df: pd.DataFrame, kind: str, x_col: str, y_col: str, color_col: str | None = None,
                 y2_col: str | None = None, panel_col: str | None = None, props: dict | None = None,
                 width_in: float = 8.0, height_in: float = 5.0, dpi: int = 300,
                 transparent: bool = False, selected_vars: list[str] | None = None) -> Figure:
    """Builds a Matplotlib Figure matching the active PlotConfig and data."""
    props = props or {}
    config = PlotConfig.from_legacy(props, kind)
    bg = "none" if transparent else (config.figure.background or "#ffffff")
    fg = "#f0f0f0" if (not transparent and _is_dark_bg(bg)) else "#000000"
    fam = config.figure.font_family

    fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor=bg)
    FigureCanvasAgg(fig)

    is_polar = kind in ("pie", "radar")
    use_facets = bool(not is_polar and panel_col and panel_col != "None" and panel_col in df.columns)
    levels = list(df[panel_col].dropna().unique())[:16] if use_facets else [None]
    n = max(1, len(levels))
    ncols = min(3, max(1, int(math.ceil(math.sqrt(n))))) if use_facets else 1
    nrows = int(math.ceil(n / ncols))

    sub_kw = {"polar": True} if kind == "radar" else {}
    axes = fig.subplots(nrows, ncols, squeeze=False, sharex=use_facets, sharey=use_facets, subplot_kw=sub_kw)
    flat_axes = [axes[r][c] for r in range(nrows) for c in range(ncols)]

    auto_main = {"x": "", "y": "", "title": ""}
    for idx, level in enumerate(levels):
        ax = flat_axes[idx]
        ax.set_facecolor(bg)
        for sp in ax.spines.values():
            sp.set_color(fg)
        sub_df = df[df[panel_col] == level] if use_facets else df
        if kind == "scatter":
            auto, cat_x, cat_y = _render_scatter(fig, ax, sub_df, x_col, y_col, color_col, y2_col, props, config, fg)
        elif kind == "box":
            auto, cat_x, cat_y = _render_box(fig, ax, sub_df, x_col, y_col, color_col, props, config, fg)
        elif kind == "bar":
            auto, cat_x, cat_y = _render_bar(fig, ax, sub_df, x_col, y_col, color_col, props, config, fg)
        elif kind == "hist":
            auto, cat_x, cat_y = _render_hist(fig, ax, sub_df, x_col, color_col, props, config, fg)
        elif kind == "pie":
            auto, cat_x, cat_y = _render_pie(fig, ax, sub_df, x_col, y_col, props, config, fg)
        elif kind == "radar":
            auto, cat_x, cat_y = _render_radar(fig, ax, sub_df, selected_vars or [], color_col, props, config, fg)
        else:
            auto, cat_x, cat_y = _render_line(fig, ax, sub_df, x_col, y_col, color_col, y2_col, props, config, fg)
        auto_main = auto
        if not is_polar:
            _format_axis(ax, config.x_axis, "x", auto["x"], fg, fam, is_categorical=cat_x)
            _format_axis(ax, config.y_axis, "y", auto["y"], fg, fam, is_categorical=cat_y)
        if use_facets:
            ax.set_title(f"{panel_col} = {level}", color=fg, fontsize=10, fontweight="bold")

    for idx in range(len(levels), len(flat_axes)):
        flat_axes[idx].set_visible(False)

    # Title, subtitle, footnote
    tf = config.title.font
    main_title = config.title.text or auto_main["title"]
    if config.subtitle.text:
        main_title = f"{main_title}\n{config.subtitle.text}" if main_title else config.subtitle.text
    if main_title:
        tkw = {"color": tf.color or fg, "fontsize": tf.size or 13,
               "fontweight": "bold" if tf.bold else "normal",
               "fontstyle": "italic" if tf.italic else "normal"}
        if tf.family or fam:
            tkw["fontfamily"] = tf.family or fam
        if use_facets:
            fig.suptitle(main_title, **tkw)
        else:
            flat_axes[0].set_title(main_title, pad=10, **tkw)

    if config.footnote.text:
        ff = config.footnote.font
        fig.text(0.01, 0.01, config.footnote.text, color=ff.color or fg, fontsize=ff.size or 8.5, ha="left", va="bottom")

    fig.tight_layout(rect=(0, 0.03 if config.footnote.text else 0, 1, 0.94 if (use_facets and main_title) else 1))
    return fig


def export_figure(fig: Figure, file_path: str, dpi: int = 300, transparent: bool = False):
    fig.savefig(file_path, dpi=dpi, transparent=transparent, bbox_inches="tight")


def figure_to_png_bytes(fig: Figure, dpi: int = 300, transparent: bool = False) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, transparent=transparent, bbox_inches="tight")
    return buf.getvalue()
