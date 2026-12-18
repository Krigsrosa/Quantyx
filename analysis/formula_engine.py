"""Safe, vectorized AST-based formula engine for Calculated Columns (Excel/Minitab style)."""
from __future__ import annotations

import ast
import operator
import re
from typing import Any

import numpy as np
import pandas as pd


class FormulaError(ValueError):
    """Raised when a calculated column formula is invalid or unsafe."""


# ------------------------------------------------------------------ Function Catalog (for UI & docs)
FUNCTION_CATALOG: list[tuple[str, str, str, str]] = [
    # (category, name, template, description)
    ("Math", "abs", "abs([col])", "Absolute value"),
    ("Math", "sqrt", "sqrt([col])", "Square root"),
    ("Math", "log", "log([col])", "Natural logarithm (ln)"),
    ("Math", "log10", "log10([col])", "Base-10 logarithm"),
    ("Math", "exp", "exp([col])", "Exponential (e^x)"),
    ("Math", "round", "round([col], 2)", "Round to N decimals"),
    ("Math", "clip", "clip([col], 0, 100)", "Clamp values to [low, high]"),
    ("Math", "floor", "floor([col])", "Round down to integer"),
    ("Math", "ceil", "ceil([col])", "Round up to integer"),
    ("Math", "sin", "sin([col])", "Sine (radians)"),
    ("Math", "cos", "cos([col])", "Cosine (radians)"),
    ("Math", "tan", "tan([col])", "Tangent (radians)"),

    ("Conditional", "if", 'if([col] > 0, "High", "Low")', "Conditional value (Excel IF)"),
    ("Conditional", "where", 'where([col] > 0, [col], 0)', "Alias for if(cond, true_val, false_val)"),
    ("Conditional", "isna", "isna([col])", "True where value is missing (NaN)"),
    ("Conditional", "fillna", "fillna([col], 0)", "Replace missing values with default"),

    ("Statistics", "mean", "mean([col])", "Column mean (broadcast)"),
    ("Statistics", "std", "std([col])", "Column standard deviation"),
    ("Statistics", "median", "median([col])", "Column median"),
    ("Statistics", "min", "min([col])", "Column minimum (or element-wise min(a, b))"),
    ("Statistics", "max", "max([col])", "Column maximum (or element-wise max(a, b))"),
    ("Statistics", "sum", "sum([col])", "Column sum"),
    ("Statistics", "zscore", "zscore([col])", "Standardized score: (x - mean) / std"),
    ("Statistics", "rank", "rank([col])", "Rank values (1..N)"),
    ("Statistics", "pct_rank", "pct_rank([col])", "Percentile rank (0..1)"),

    ("Window", "diff", "diff([col], 1)", "Difference with previous row"),
    ("Window", "shift", "shift([col], 1)", "Shift values by N rows"),
    ("Window", "rolling_mean", "rolling_mean([col], 5)", "Moving average of window W"),
    ("Window", "rolling_std", "rolling_std([col], 5)", "Moving std dev of window W"),
    ("Window", "cumsum", "cumsum([col])", "Cumulative sum"),

    ("Text", "lower", "lower([col])", "Convert text to lowercase"),
    ("Text", "upper", "upper([col])", "Convert text to uppercase"),
    ("Text", "len", "len([col])", "String character length"),
    ("Text", "contains", 'contains([col], "text")', "True if text contains substring"),
    ("Text", "replace", 'replace([col], "old", "new")', "Replace substring"),
    ("Text", "concat", 'concat([col1], "-", [col2])', "Concatenate columns/strings"),

    ("Date/Time", "year", "year([date_col])", "Extract year"),
    ("Date/Time", "month", "month([date_col])", "Extract month (1-12)"),
    ("Date/Time", "day", "day([date_col])", "Extract day of month"),
    ("Date/Time", "dayofweek", "dayofweek([date_col])", "Day of week (0=Mon..6=Sun)"),
    ("Date/Time", "hour", "hour([date_col])", "Extract hour (0-23)"),

    ("Binning", "cut", "cut([col], 4)", "Split numeric column into N equal-width bins"),
    ("Binning", "qcut", "qcut([col], 4)", "Split numeric column into Q quantile bins"),
]


# ------------------------------------------------------------------ Vectorized helpers
def _to_series(val: Any, index: pd.Index) -> pd.Series:
    if isinstance(val, pd.Series):
        return val.reindex(index)
    if isinstance(val, np.ndarray) and val.ndim == 1 and len(val) == len(index):
        return pd.Series(val, index=index)
    return pd.Series([val] * len(index), index=index)


def _fn_where(cond, a, b, *, _idx: pd.Index):
    c = _to_series(cond, _idx).fillna(False).astype(bool)
    a_s = _to_series(a, _idx)
    b_s = _to_series(b, _idx)
    return pd.Series(np.where(c.to_numpy(), a_s.to_numpy(), b_s.to_numpy()), index=_idx)


def _fn_min(*args, _idx: pd.Index):
    if len(args) == 1:
        s = _to_series(args[0], _idx)
        return float(s.min()) if pd.api.types.is_numeric_dtype(s) else s.min()
    if len(args) >= 2:
        df_tmp = pd.concat([_to_series(a, _idx) for a in args], axis=1)
        return df_tmp.min(axis=1)
    raise FormulaError("min() requires at least 1 argument.")


def _fn_max(*args, _idx: pd.Index):
    if len(args) == 1:
        s = _to_series(args[0], _idx)
        return float(s.max()) if pd.api.types.is_numeric_dtype(s) else s.max()
    if len(args) >= 2:
        df_tmp = pd.concat([_to_series(a, _idx) for a in args], axis=1)
        return df_tmp.max(axis=1)
    raise FormulaError("max() requires at least 1 argument.")


def _fn_zscore(x, *, _idx: pd.Index):
    s = pd.to_numeric(_to_series(x, _idx), errors="coerce")
    std = s.std()
    if pd.isna(std) or std == 0:
        return pd.Series(np.nan, index=_idx)
    return (s - s.mean()) / std


def _fn_concat(*args, _idx: pd.Index):
    if not args:
        return pd.Series("", index=_idx)
    res = _to_series(args[0], _idx).fillna("").astype(str)
    for a in args[1:]:
        res = res + _to_series(a, _idx).fillna("").astype(str)
    return res


def _fn_dt(x, attr: str, *, _idx: pd.Index):
    dt = pd.to_datetime(_to_series(x, _idx), errors="coerce")
    return getattr(dt.dt, attr)


def _build_functions(index: pd.Index) -> dict[str, Any]:
    return {
        # Math
        "abs": lambda x: np.abs(x),
        "sqrt": lambda x: np.sqrt(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "log": lambda x: np.log(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "log10": lambda x: np.log10(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "exp": lambda x: np.exp(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "round": lambda x, n=0: _to_series(x, index).round(int(n)),
        "clip": lambda x, lo=None, hi=None: _to_series(x, index).clip(lower=lo, upper=hi),
        "floor": lambda x: np.floor(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "ceil": lambda x: np.ceil(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "sin": lambda x: np.sin(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "cos": lambda x: np.cos(pd.to_numeric(_to_series(x, index), errors="coerce")),
        "tan": lambda x: np.tan(pd.to_numeric(_to_series(x, index), errors="coerce")),
        # Conditional
        "where": lambda c, a, b: _fn_where(c, a, b, _idx=index),
        "isna": lambda x: _to_series(x, index).isna(),
        "fillna": lambda x, v: _to_series(x, index).fillna(v),
        # Statistics
        "mean": lambda x: float(pd.to_numeric(_to_series(x, index), errors="coerce").mean()),
        "std": lambda x: float(pd.to_numeric(_to_series(x, index), errors="coerce").std()),
        "median": lambda x: float(pd.to_numeric(_to_series(x, index), errors="coerce").median()),
        "sum": lambda x: float(pd.to_numeric(_to_series(x, index), errors="coerce").sum()),
        "min": lambda *a: _fn_min(*a, _idx=index),
        "max": lambda *a: _fn_max(*a, _idx=index),
        "zscore": lambda x: _fn_zscore(x, _idx=index),
        "rank": lambda x: _to_series(x, index).rank(),
        "pct_rank": lambda x: _to_series(x, index).rank(pct=True),
        # Window
        "diff": lambda x, n=1: pd.to_numeric(_to_series(x, index), errors="coerce").diff(int(n)),
        "shift": lambda x, n=1: _to_series(x, index).shift(int(n)),
        "rolling_mean": lambda x, w=3: pd.to_numeric(_to_series(x, index), errors="coerce").rolling(int(w), min_periods=1).mean(),
        "rolling_std": lambda x, w=3: pd.to_numeric(_to_series(x, index), errors="coerce").rolling(int(w), min_periods=1).std(),
        "cumsum": lambda x: pd.to_numeric(_to_series(x, index), errors="coerce").cumsum(),
        # Text
        "lower": lambda x: _to_series(x, index).astype(str).str.lower(),
        "upper": lambda x: _to_series(x, index).astype(str).str.upper(),
        "len": lambda x: _to_series(x, index).astype(str).str.len(),
        "contains": lambda x, pat: _to_series(x, index).astype(str).str.contains(str(pat), case=False, na=False, regex=False),
        "replace": lambda x, old, new: _to_series(x, index).astype(str).str.replace(str(old), str(new), regex=False),
        "concat": lambda *a: _fn_concat(*a, _idx=index),
        # Date/Time
        "year": lambda x: _fn_dt(x, "year", _idx=index),
        "month": lambda x: _fn_dt(x, "month", _idx=index),
        "day": lambda x: _fn_dt(x, "day", _idx=index),
        "dayofweek": lambda x: _fn_dt(x, "dayofweek", _idx=index),
        "hour": lambda x: _fn_dt(x, "hour", _idx=index),
        # Binning
        "cut": lambda x, bins=4: pd.cut(pd.to_numeric(_to_series(x, index), errors="coerce"), bins=int(bins)).astype(str),
        "qcut": lambda x, q=4: pd.qcut(pd.to_numeric(_to_series(x, index), errors="coerce"), q=int(q), duplicates="drop").astype(str),
    }


# ------------------------------------------------------------------ Preprocessing & AST Evaluator
_TOKEN_RE = re.compile(
    r"""(?P<str>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<col>\[([^\[\]]+)\])|(?P<if>\bif\s*\()"""
)

_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
}

_UNARY_OPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Invert: operator.invert,
    ast.Not: operator.invert,
}

_CMP_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def _preprocess_formula(formula: str, columns: list[str]) -> tuple[str, dict[str, str]]:
    """Rewrites [Column Name] -> safe placeholder identifiers and if( -> where( outside strings."""
    col_set = set(columns)
    placeholder_map: dict[str, str] = {}
    rev_map: dict[str, str] = {}

    def _repl(match: re.Match) -> str:
        if match.group("str") is not None:
            return match.group("str")
        if match.group("if") is not None:
            return "where("
        col_name = match.group(3)
        if col_name not in col_set:
            raise FormulaError(f"Unknown column: [{col_name}]")
        if col_name not in rev_map:
            ident = f"__col_{len(rev_map)}__"
            rev_map[col_name] = ident
            placeholder_map[ident] = col_name
        return rev_map[col_name]

    rewritten = _TOKEN_RE.sub(_repl, formula)
    return rewritten, placeholder_map


class _SafeEvaluator:
    def __init__(self, df: pd.DataFrame, placeholder_map: dict[str, str]):
        self.df = df
        self.placeholder_map = placeholder_map
        self.funcs = _build_functions(df.index)
        self.constants = {"pi": np.pi, "e": np.e, "nan": np.nan, "True": True, "False": False}

    def eval_node(self, node: ast.AST) -> Any:
        if isinstance(node, ast.Expression):
            return self.eval_node(node.body)

        if isinstance(node, ast.Constant):
            if isinstance(node.value, (int, float, str, bool)) or node.value is None:
                return node.value
            raise FormulaError(f"Unsupported literal type: {type(node.value).__name__}")

        if isinstance(node, ast.Name):
            name = node.id
            if name in self.placeholder_map:
                return self.df[self.placeholder_map[name]]
            if name in self.df.columns:
                return self.df[name]
            if name in self.constants:
                return self.constants[name]
            raise FormulaError(f"Unknown column or variable: '{name}'")

        if isinstance(node, ast.UnaryOp):
            op_fn = _UNARY_OPS.get(type(node.op))
            if op_fn is None:
                raise FormulaError(f"Unsupported unary operator: {type(node.op).__name__}")
            val = self.eval_node(node.operand)
            if isinstance(node.op, (ast.Not, ast.Invert)) and isinstance(val, bool):
                return not val
            return op_fn(val)

        if isinstance(node, ast.BinOp):
            op_fn = _BIN_OPS.get(type(node.op))
            if op_fn is None:
                raise FormulaError(f"Unsupported operator: {type(node.op).__name__}")
            left = self.eval_node(node.left)
            right = self.eval_node(node.right)
            return op_fn(left, right)

        if isinstance(node, ast.BoolOp):
            vals = [_to_series(self.eval_node(v), self.df.index).fillna(False).astype(bool) for v in node.values]
            res = vals[0]
            for v in vals[1:]:
                res = (res & v) if isinstance(node.op, ast.And) else (res | v)
            return res

        if isinstance(node, ast.Compare):
            left = self.eval_node(node.left)
            result = None
            for op, comp in zip(node.ops, node.comparators):
                op_fn = _CMP_OPS.get(type(op))
                if op_fn is None:
                    raise FormulaError(f"Unsupported comparison operator: {type(op).__name__}")
                right = self.eval_node(comp)
                step = op_fn(left, right)
                result = step if result is None else (result & step)
                left = right
            return result

        if isinstance(node, ast.IfExp):
            cond = self.eval_node(node.test)
            a = self.eval_node(node.body)
            b = self.eval_node(node.orelse)
            return _fn_where(cond, a, b, _idx=self.df.index)

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise FormulaError("Only direct function calls are allowed.")
            fn_name = node.func.id.lower()
            fn = self.funcs.get(fn_name)
            if fn is None:
                raise FormulaError(f"Unknown function: '{node.func.id}()'")
            if node.keywords:
                raise FormulaError("Keyword arguments are not supported; use positional arguments.")
            args = [self.eval_node(a) for a in node.args]
            try:
                return fn(*args)
            except FormulaError:
                raise
            except Exception as exc:
                raise FormulaError(f"Error in {fn_name}(): {exc}") from exc

        raise FormulaError(f"Disallowed expression construct: {type(node).__name__}")


def evaluate_formula(df: pd.DataFrame, formula: str) -> pd.Series:
    """Safely evaluates a formula string against `df` and returns a pandas Series aligned to `df.index`."""
    if df is None or df.empty:
        raise FormulaError("Dataset is empty.")
    expr = (formula or "").strip()
    if not expr:
        raise FormulaError("Formula cannot be empty.")

    rewritten, placeholder_map = _preprocess_formula(expr, list(df.columns))
    try:
        tree = ast.parse(rewritten, mode="eval")
    except SyntaxError as exc:
        raise FormulaError(f"Syntax error: {exc.msg}") from exc

    evaluator = _SafeEvaluator(df, placeholder_map)
    with np.errstate(divide="ignore", invalid="ignore"):
        result = evaluator.eval_node(tree)

    return _to_series(result, df.index)
