import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np
import pandas as pd
import pytest


@pytest.fixture(scope="session")
def qapp():
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    yield app


@pytest.fixture
def df():
    rng = np.random.default_rng(0)
    n = 300
    return pd.DataFrame({
        "x": rng.normal(10, 2, n),
        "y": rng.normal(50, 5, n),
        "z": rng.normal(0, 1, n),
        "grp": rng.choice(["A", "B", "C"], n),
        "grp2": rng.choice(["P", "Q"], n),
        "date": pd.date_range("2024-01-01", periods=n, freq="D"),
    })


@pytest.fixture
def main_window(qapp, df, monkeypatch):
    from ui.main_window import MainWindow
    monkeypatch.setattr(MainWindow, "check_updates_async", lambda self: None)
    w = MainWindow()
    w.data_manager.load_dataframe(df)
    qapp.processEvents()
    return w


def render_ok(widget):
    """Renders a widget offscreen and checks the resulting image is not empty."""
    widget.resize(800, 600)
    widget.show()
    pix = widget.grab()
    assert not pix.isNull()
    assert pix.width() > 0 and pix.height() > 0
    return pix
