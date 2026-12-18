"""Excel-style Pivot Table computation engine with aggregations, percentiles, % normalization, and flat export."""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


class PivotError(ValueError):
    """Raised when a pivot table cannot be computed with the given configuration."""


AGG_FUNCTIONS = (
    "mean",
    "sum",
    "count",
    "nunique",
    "median",
    "std",
    "var",
    "min",
    "max",
    "p10",
    "p25",
    "p75",
    "p90",
)

NORMALIZE_MODES = ("none", "all", "index", "columns")


@dataclass
class PivotConfig:
    rows: list[str] = field(default_factory=list)
    columns: list[str] = field(default_factory=list)
    values: list[str] = field(default_factory=list)
    aggfunc: str = "mean"
    normalize: str = "none"  # "none" | "all" | "index" | "columns"
    margins: bool = True
    fill_zero: bool = False
    decimals: int = 2


@dataclass
class PivotResult:
    display_df: pd.DataFrame
    flat_df: pd.DataFrame
    is_percent: bool = False


def _resolve_agg(name: str):
    if name == "p10":
        return lambda s: float(np.nanpercentile(pd.to_numeric(s, errors="coerce").dropna(), 10)) if len(s.dropna()) else np.nan
    if name == "p25":
        return lambda s: float(np.nanpercentile(pd.to_numeric(s, errors="coerce").dropna(), 25)) if len(s.dropna()) else np.nan
    if name == "p75":
        return lambda s: float(np.nanpercentile(pd.to_numeric(s, errors="coerce").dropna(), 75)) if len(s.dropna()) else np.nan
    if name == "p90":
        return lambda s: float(np.nanpercentile(pd.to_numeric(s, errors="coerce").dropna(), 90)) if len(s.dropna()) else np.nan
    return name


def _flatten_columns(cols) -> list[str]:
    if not isinstance(cols, pd.MultiIndex):
        return [str(c) for c in cols]
    out = []
    for tup in cols:
        parts = [str(p) for p in tup if str(p) != ""]
        out.append(" | ".join(parts) if parts else "Value")
    return out


def compute_pivot(df: pd.DataFrame, cfg: PivotConfig, total_label: str = "Total") -> PivotResult:
    """Computes a Pivot Table returning both a display DataFrame (with optional margins) and a clean flat DataFrame."""
    if df is None or df.empty:
        raise PivotError("Dataset is empty.")

    rows = [c for c in cfg.rows if c in df.columns]
    cols = [c for c in cfg.columns if c in df.columns and c not in rows]
    vals = [c for c in cfg.values if c in df.columns]

    if not rows and not cols:
        raise PivotError("Select at least one Row or Column field.")

    work = df.copy()
    synthetic_count_col = None
    if not vals:
        if cfg.aggfunc not in ("count", "nunique"):
            raise PivotError("Select at least one Value field (or use Count aggregation).")
        synthetic_count_col = "__count__"
        work[synthetic_count_col] = 1
        vals = [synthetic_count_col]

    # For numeric-only aggregations, coerce selected value columns if needed
    numeric_aggs = {"mean", "sum", "median", "std", "var", "p10", "p25", "p75", "p90"}
    if cfg.aggfunc in numeric_aggs:
        for v in vals:
            if not pd.api.types.is_numeric_dtype(work[v]):
                coerced = pd.to_numeric(work[v], errors="coerce")
                if coerced.notna().sum() == 0:
                    raise PivotError(f"Column '{v}' is not numeric and cannot use '{cfg.aggfunc}'.")
                work[v] = coerced

    agg = _resolve_agg(cfg.aggfunc)
    fill = 0 if cfg.fill_zero else None

    try:
        piv = pd.pivot_table(
            work,
            index=rows if rows else None,
            columns=cols if cols else None,
            values=vals[0] if len(vals) == 1 else vals,
            aggfunc=agg,
            fill_value=fill,
            observed=False,
        )
    except Exception as exc:
        raise PivotError(str(exc)) from exc

    if isinstance(piv, pd.Series):
        piv = piv.to_frame(name=vals[0])

    # Apply % normalization BEFORE adding margins
    is_percent = cfg.normalize in ("all", "index", "columns")
    if is_percent:
        num = piv.apply(pd.to_numeric, errors="coerce")
        if cfg.normalize == "all":
            denom = float(np.nansum(num.to_numpy(dtype=float)))
            piv = (num / denom * 100.0) if denom != 0 else num * np.nan
        elif cfg.normalize == "index":
            row_sums = num.sum(axis=1).replace(0, np.nan)
            piv = num.div(row_sums, axis=0) * 100.0
        elif cfg.normalize == "columns":
            col_sums = num.sum(axis=0).replace(0, np.nan)
            piv = num.div(col_sums, axis=1) * 100.0

    # Build clean flat_df (for plotting & CSV/Excel raw export) before adding margins
    flat_piv = piv.copy()
    flat_piv.columns = _flatten_columns(flat_piv.columns)
    if synthetic_count_col:
        flat_piv.columns = [c.replace(synthetic_count_col, "Count") for c in flat_piv.columns]
    flat_df = flat_piv.reset_index()
    # Rename unnamed index column if cols-only pivot
    if "index" in flat_df.columns and not rows:
        flat_df = flat_df.rename(columns={"index": "Metric"})

    # Build display_df with optional Margins (Totals)
    disp = piv.copy()
    disp.columns = _flatten_columns(disp.columns)
    if synthetic_count_col:
        disp.columns = [c.replace(synthetic_count_col, "Count") for c in disp.columns]

    if cfg.margins and not disp.empty:
        num_disp = disp.apply(pd.to_numeric, errors="coerce")
        # Column totals (bottom row)
        if cfg.aggfunc in ("sum", "count") or is_percent:
            col_tot = num_disp.sum(axis=0)
        elif cfg.aggfunc == "min":
            col_tot = num_disp.min(axis=0)
        elif cfg.aggfunc == "max":
            col_tot = num_disp.max(axis=0)
        else:
            col_tot = num_disp.mean(axis=0)

        # Row totals (rightmost column) when multiple columns exist
        if disp.shape[1] > 1:
            if cfg.aggfunc in ("sum", "count") or is_percent:
                disp[total_label] = num_disp.sum(axis=1)
                col_tot[total_label] = float(num_disp.sum().sum()) if cfg.normalize != "index" else float(disp[total_label].mean())
            elif cfg.aggfunc == "min":
                disp[total_label] = num_disp.min(axis=1)
                col_tot[total_label] = float(num_disp.min().min())
            elif cfg.aggfunc == "max":
                disp[total_label] = num_disp.max(axis=1)
                col_tot[total_label] = float(num_disp.max().max())
            else:
                disp[total_label] = num_disp.mean(axis=1)
                col_tot[total_label] = float(num_disp.mean().mean())

        # Append bottom Total row
        if isinstance(disp.index, pd.MultiIndex):
            tot_key = (total_label,) + ("",) * (disp.index.nlevels - 1)
        else:
            tot_key = total_label
        disp.loc[tot_key] = col_tot

    display_df = disp.reset_index()
    if "index" in display_df.columns and not rows:
        display_df = display_df.rename(columns={"index": "Metric"})

    return PivotResult(display_df=display_df, flat_df=flat_df, is_percent=is_percent)
