"""Unit tests for the safe AST calculated-column formula engine."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from analysis.formula_engine import evaluate_formula, FormulaError, FUNCTION_CATALOG


@pytest.fixture
def sample_df():
    return pd.DataFrame({
        "YS": [300.0, 400.0, 500.0, 600.0],
        "Tensile Strength": [500.0, 500.0, 625.0, 750.0],
        "Grade": ["A1", "B2", "a1", "C3"],
        "Date": pd.to_datetime(["2025-01-10", "2025-03-15", "2025-06-20", "2025-12-01"]),
        "WithNaN": [10.0, np.nan, 30.0, 40.0],
    })


def test_arithmetic_and_bracket_columns(sample_df):
    s = evaluate_formula(sample_df, "([YS] / [Tensile Strength]) * 100")
    assert np.allclose(s.to_numpy(), [60.0, 80.0, 80.0, 80.0])

    s2 = evaluate_formula(sample_df, "YS + 10")
    assert list(s2) == [310.0, 410.0, 510.0, 610.0]


def test_excel_if_and_comparisons(sample_df):
    s = evaluate_formula(sample_df, 'if([YS] >= 450, "High", "Normal")')
    assert list(s) == ["Normal", "Normal", "High", "High"]

    # Chained comparison & logical and/or
    s2 = evaluate_formula(sample_df, "if(350 <= [YS] <= 550, 1, 0)")
    assert list(s2) == [0, 1, 1, 0]

    # Brackets inside string literal must NOT be treated as column names
    s3 = evaluate_formula(sample_df, 'if([YS] > 500, "[OK]", "[LOW]")')
    assert list(s3) == ["[LOW]", "[LOW]", "[LOW]", "[OK]"]


def test_math_stats_window_text_date_binning(sample_df):
    assert np.allclose(evaluate_formula(sample_df, "round(zscore([YS]), 2)").mean(), 0.0, atol=1e-2)
    assert list(evaluate_formula(sample_df, "fillna([WithNaN], 0)")) == [10.0, 0.0, 30.0, 40.0]
    assert list(evaluate_formula(sample_df, "isna([WithNaN])")) == [False, True, False, False]
    assert list(evaluate_formula(sample_df, "cumsum([YS])")) == [300.0, 700.0, 1200.0, 1800.0]
    assert list(evaluate_formula(sample_df, "upper([Grade])")) == ["A1", "B2", "A1", "C3"]
    assert list(evaluate_formula(sample_df, 'contains([Grade], "a")')) == [True, False, True, False]
    assert list(evaluate_formula(sample_df, 'concat([Grade], "-", round([YS], 0))'))[0].startswith("A1-")
    assert list(evaluate_formula(sample_df, "month([Date])")) == [1, 3, 6, 12]
    assert len(evaluate_formula(sample_df, "cut([YS], 2)")) == 4
    assert len(FUNCTION_CATALOG) >= 30


@pytest.mark.parametrize("bad_formula", [
    "__import__('os').system('echo hi')",
    "open('secret.txt')",
    "[YS].__class__",
    "(lambda x: x)(1)",
    "[NonExistent] + 1",
    "unknown_fn([YS])",
    "",
])
def test_unsafe_or_invalid_formulas_rejected(sample_df, bad_formula):
    with pytest.raises(FormulaError):
        evaluate_formula(sample_df, bad_formula)
