"""Plot style package: configuration model, advanced axis item and style applier."""
from plots.style.config import (PlotConfig, AxisConfig, FigureConfig, TextConfig, FontStyle, LegendConfig, SeriesStyle, ColorConfig, Annotation,
                                default_config, SCALES, TICK_FORMATS, GRID_STYLES, LEGEND_POSITIONS, MARKERS, COLOR_MODES, CONTINUOUS_MIN_UNIQUE, ANNOTATION_KINDS)
from plots.style.palettes import PALETTES, palette_colors
from plots.style.store import ConfigStore, KIND_BY_TAB, LOG_CAPABLE, app_default
from plots.style.history import StyleHistory
from plots.style.presets import (BUILTIN_PRESETS, PRESET_PALETTES, list_all_presets,
                                 load_preset, save_user_preset, delete_user_preset)

__all__ = ["PlotConfig", "AxisConfig", "FigureConfig", "TextConfig", "FontStyle", "default_config",
           "SCALES", "TICK_FORMATS", "GRID_STYLES", "LegendConfig", "SeriesStyle", "ColorConfig", "Annotation", "COLOR_MODES", "CONTINUOUS_MIN_UNIQUE", "ANNOTATION_KINDS", "LEGEND_POSITIONS", "MARKERS", "PALETTES", "palette_colors", "ConfigStore", "KIND_BY_TAB", "LOG_CAPABLE", "app_default", "StyleHistory", "BUILTIN_PRESETS", "PRESET_PALETTES", "list_all_presets",
           "load_preset", "save_user_preset", "delete_user_preset"]
