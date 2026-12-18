"""Categorical palettes for series colors (hex strings)."""
from __future__ import annotations

# Okabe-Ito: distinguishable under the most common forms of color blindness
OKABE_ITO = ["#0072B2", "#E69F00", "#009E73", "#D55E00", "#CC79A7", "#56B4E9", "#F0E442", "#000000"]

PALETTES = {
    "Tab10": ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#7f7f7f", "#bcbd22", "#17becf"],
    "Colorblind (Okabe-Ito)": OKABE_ITO,
    "Set2": ["#66c2a5", "#fc8d62", "#8da0cb", "#e78ac3", "#a6d854", "#ffd92f", "#e5c494", "#b3b3b3"],
    "Dark2": ["#1b9e77", "#d95f02", "#7570b3", "#e7298a", "#66a61e", "#e6ab02", "#a6761d", "#666666"],
    "Pastel": ["#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5", "#c49c94", "#f7b6d2", "#c7c7c7"],
    "Grayscale": ["#000000", "#404040", "#7f7f7f", "#a6a6a6", "#cccccc", "#e6e6e6"],
    "Minitab": ["#1f4e9c", "#e8412b", "#2e9e57", "#f2a900", "#7b3f98", "#00a3ad", "#b3541e", "#6d6e71"],
}


def _continuous(name, n):
    import matplotlib as mpl
    cmap = mpl.colormaps[name]
    out = []
    for i in range(n):
        r, g, b, _ = cmap(i / max(1, n - 1))
        out.append(f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}")
    return out


def palette_colors(name: str, n: int) -> list:
    """Returns ``n`` hex colors from a named palette (cycling qualitative ones, sampling continuous ones)."""
    if name in PALETTES:
        base = PALETTES[name]
        return [base[i % len(base)] for i in range(n)]
    try:
        return _continuous(name, n)
    except Exception:
        base = PALETTES["Tab10"]
        return [base[i % len(base)] for i in range(n)]
