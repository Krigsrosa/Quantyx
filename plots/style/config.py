"""Serializable plot configuration model.

A ``PlotConfig`` describes *how* a plot looks (not which data it shows). It is plain dataclasses,
so it can be copied, compared, stored in a project file and turned into/from JSON.
"""
from __future__ import annotations

import copy
import typing
from dataclasses import dataclass, field, fields, is_dataclass, asdict
from typing import Optional

SCHEMA_VERSION = 1

SCALES = ("linear", "log")
TICK_FORMATS = ("fixed", "sci", "percent", "thousands", "date", "auto")
GRID_STYLES = ("solid", "dash", "dot", "dashdot")
COLOR_MODES = ("auto", "categorical", "continuous")
CONTINUOUS_MIN_UNIQUE = 12   # "auto": numeric columns with more distinct values than this are continuous
ANNOTATION_KINDS = ("hline", "vline", "hband", "vband", "text")
MARKERS = ("o", "s", "t", "d", "+", "x", "star", "p", "h", "none")
LEGEND_POSITIONS = ("top-right", "top-left", "bottom-right", "bottom-left")


@dataclass
class FontStyle:
    family: Optional[str] = None      # None = inherit (figure font / system default)
    size: Optional[float] = None      # points; None = default size
    bold: bool = False
    italic: bool = False
    color: Optional[str] = None       # "#rrggbb"; None = follow the theme


@dataclass
class TextConfig:
    text: str = ""                    # empty = automatic text (or hidden for subtitle/footnote)
    font: FontStyle = field(default_factory=FontStyle)


@dataclass
class AxisConfig:
    label: str = ""                   # empty = automatic label
    label_font: FontStyle = field(default_factory=FontStyle)
    tick_font: FontStyle = field(default_factory=FontStyle)
    min: Optional[float] = None       # None = automatic
    max: Optional[float] = None
    scale: str = "linear"             # linear | log
    reverse: bool = False
    tick_format: str = "fixed"        # fixed | sci | percent | thousands | date | auto
    decimals: int = 2
    date_format: str = "%Y-%m-%d"
    tick_rotation: int = 0            # degrees, -90..90
    major_step: Optional[float] = None
    minor_ticks: bool = True          # minor ticks and minor grid lines
    grid: bool = True
    grid_alpha: float = 0.3           # 0..1
    grid_color: Optional[str] = None  # None = follow the theme
    grid_style: str = "solid"
    grid_width: float = 1.0


@dataclass
class LegendConfig:
    show: bool = True
    position: str = "top-left"       # one of LEGEND_POSITIONS
    font_size: Optional[float] = None  # points; None = default (9)
    columns: int = 1
    frame: bool = True


@dataclass
class SeriesStyle:
    visible: bool = True
    label: str = ""                  # legend/tick name; empty = the category value
    marker: Optional[str] = None     # None = inherit from Plot Options; or one of MARKERS
    marker_size: Optional[float] = None  # None = default (Point Size in the panel)
    line_style: str = "solid"        # one of GRID_STYLES (line plot)
    line_width: Optional[float] = None   # None = default (2)
    alpha: Optional[float] = None     # 0..1; None = plot default


@dataclass
class ColorConfig:
    mode: str = "auto"               # one of COLOR_MODES
    colormap: str = "viridis"        # matplotlib colormap used by the continuous mode
    reverse: bool = False
    vmin: Optional[float] = None      # None = data minimum
    vmax: Optional[float] = None
    label: str = ""                  # colorbar label; empty = the column name


@dataclass
class Annotation:
    kind: str = "hline"              # hline | vline | hband | vband | text
    value: float = 0.0               # position (or x for text, or min for band)
    value2: Optional[float] = None   # y for text, or max for band
    label: str = ""
    color: str = "#d62728"
    line_style: str = "dash"
    line_width: float = 1.5
    alpha: float = 0.2               # band fill opacity (0..1)


@dataclass
class FigureConfig:
    background: Optional[str] = None  # None = follow the theme
    font_family: Optional[str] = None
    margins: Optional[list] = None    # [left, top, right, bottom] in px; None = default


@dataclass
class PlotConfig:
    kind: str = "generic"
    figure: FigureConfig = field(default_factory=FigureConfig)
    title: TextConfig = field(default_factory=TextConfig)
    subtitle: TextConfig = field(default_factory=TextConfig)
    footnote: TextConfig = field(default_factory=TextConfig)
    x_axis: AxisConfig = field(default_factory=AxisConfig)
    y_axis: AxisConfig = field(default_factory=AxisConfig)
    y2_axis: AxisConfig = field(default_factory=lambda: AxisConfig(grid=False))   # secondary Y (Scatter/Line)
    y2_color: str = "#ff7f0e"
    y2_style: SeriesStyle = field(default_factory=lambda: SeriesStyle(marker="t"))
    legend: LegendConfig = field(default_factory=LegendConfig)
    color: ColorConfig = field(default_factory=ColorConfig)
    series: dict = field(default_factory=dict)            # str(category) -> SeriesStyle
    category_order: list = field(default_factory=list)    # str(category) in display order
    annotations: list = field(default_factory=list)       # list[Annotation]
    options: dict = field(default_factory=dict)           # plot-specific options (scatter/box/bar/hist/line)
    schema_version: int = SCHEMA_VERSION

    # ------------------------------------------------------------------ serialization
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Optional[dict]) -> "PlotConfig":
        """Tolerant loader: unknown keys are ignored and missing keys keep their defaults."""
        return _from_dict(cls, data or {})

    def copy(self) -> "PlotConfig":
        return copy.deepcopy(self)

    # ------------------------------------------------------------------ legacy bridge
    @classmethod
    def from_legacy(cls, props: Optional[dict], kind: str = "generic") -> "PlotConfig":
        """Builds a config from the flat dict used by the original Properties panel.

        If ``props`` already carries a ``style`` PlotConfig it is used as is.
        """
        props = props or {}
        style = props.get("style")
        if isinstance(style, PlotConfig):
            return style.copy()
        cfg = default_config(kind)
        cfg.title.text = props.get("custom_title", "") or ""
        cfg.x_axis.label = props.get("custom_xlabel", "") or ""
        cfg.y_axis.label = props.get("custom_ylabel", "") or ""
        default_dec = 0 if kind == "scatter" else 2
        cfg.x_axis.decimals = int(props.get("decimals_x", default_dec))
        cfg.y_axis.decimals = int(props.get("decimals_y", default_dec))
        cfg.x_axis.grid = bool(props.get("show_grid_x", kind != "bar"))
        cfg.y_axis.grid = bool(props.get("show_grid_y", True))
        return cfg


def default_config(kind: str = "generic") -> PlotConfig:
    """Default configuration of a plot type. Reproduces the look the application always had."""
    return PlotConfig(kind=kind)


def _from_dict(cls, data: dict):
    hints = typing.get_type_hints(cls)
    kwargs = {}
    for f in fields(cls):
        if f.name not in data:
            continue
        value = data[f.name]
        ftype = hints[f.name]
        if is_dataclass(ftype) and isinstance(value, dict):
            value = _from_dict(ftype, value)
        elif f.name == "series" and isinstance(value, dict):
            value = {str(k): (_from_dict(SeriesStyle, v) if isinstance(v, dict) else v) for k, v in value.items()}
        elif f.name == "annotations" and isinstance(value, list):
            value = [(_from_dict(Annotation, v) if isinstance(v, dict) else v) for v in value]
        elif f.name == "options" and isinstance(value, dict):
            value = dict(value)
        elif isinstance(value, tuple):
            value = list(value)
        kwargs[f.name] = value
    return cls(**kwargs)
