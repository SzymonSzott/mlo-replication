"""Shared plotting + statistics utilities for thesis-quality scenario plots.

All scenario runners and plotters in /scratch should import from this module
to ensure a uniform visual style, dual SVG+PDF export, and a consistent
outlier-elimination pipeline.
"""

from __future__ import annotations

import math
import os
from statistics import mean, stdev
from typing import Iterable, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

# ---------------------------------------------------------------------------
# Visual identity
# ---------------------------------------------------------------------------

PLOT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.pardir, "plots"
)
PLOT_DIR = os.path.normpath(PLOT_DIR)

# Joanna's thesis palette — sampled directly from praca_mgr_Joanna_Koziol.pdf
# and matched per-arity to the figures in that PDF.
#
# 5-stop (full viridis, Fig 4.9 & 4.11):
PALETTE = [
    "#440154",  # 0  purple (viridis t=0.0)
    "#3b528b",  # 1  blue   (viridis t=0.25)
    "#21918c",  # 2  aqua   (viridis t=0.5)
    "#5ec962",  # 3  green  (viridis t=0.75)
    "#fde725",  # 4  yellow (viridis t=1.0)
]

# 3-stop for link-count comparisons (1 / 2 / 4 links) — matches Fig 4.2,
# 4.4, 4.8, 4.10.  Note: third color is teal-green at viridis t=0.65,
# NOT the bright green at t=0.75 used for 5-stop position 3.
PALETTE_3 = [
    "#440154",  # purple
    "#355f8d",  # blue   (viridis t≈0.27)
    "#22a884",  # teal-green (viridis t≈0.65)
]

# 2-stop for SLO vs MLO comparisons — matches Fig 4.6 / Fig 4.7.
PALETTE_2 = [PALETTE[0], PALETTE[2]]  # purple, aqua

# Color palette keyed by number of MLO links (1=SLO, 2=STR2, 4=STR4),
# matching Joanna Fig 4.10 (Latency #4A).
MODE_COLORS = {1: PALETTE_3[0], 2: PALETTE_3[1], 4: PALETTE_3[2]}
MODE_MARKERS = {1: "o", 2: "s", 4: "^"}
MODE_LABELS = {1: "SLO", 2: "STR:2", 4: "STR:4"}
MODE_LABELS_LONG = {
    1: "SLO (1 link)",
    2: "STR:2 (2 links)",
    4: "STR:4 (4 links)",
}

# Generic categorical palette for non-MLO grouped plots — same 5 colors,
# cycled if more than 5 series are needed.
CATEGORICAL_COLORS = list(PALETTE)


def apply_thesis_style() -> None:
    """Apply Matplotlib rcParams used by every scenario plot."""
    from cycler import cycler
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 8,
            "axes.titlesize": 9,
            "axes.labelsize": 9,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "legend.fontsize": 7.5,
            "lines.linewidth": 1.0,
            "lines.markersize": 4.0,
            "errorbar.capsize": 2.0,
            "axes.grid": True,
            "grid.linestyle": "--",
            "grid.color": "#cccccc",
            "grid.alpha": 0.8,
            "axes.axisbelow": True,
            "legend.framealpha": 0.9,
            "figure.autolayout": True,
            "figure.dpi": 110,
            "savefig.dpi": 200,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


# ---------------------------------------------------------------------------
# Save helpers
# ---------------------------------------------------------------------------


def ensure_plot_dir(path: str = PLOT_DIR) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def save_figure(fig, basename: str, plot_dir: str = PLOT_DIR) -> Tuple[str, str]:
    """Save *fig* as both ``<basename>.svg`` and ``<basename>.pdf``.

    ``basename`` may already contain ``.svg`` / ``.pdf`` (it will be stripped),
    or be a bare filename without extension.
    """
    ensure_plot_dir(plot_dir)
    stem, _ = os.path.splitext(basename)
    svg_path = os.path.join(plot_dir, stem + ".svg")
    pdf_path = os.path.join(plot_dir, stem + ".pdf")
    fig.savefig(svg_path, format="svg")
    fig.savefig(pdf_path, format="pdf")
    return svg_path, pdf_path


# ---------------------------------------------------------------------------
# Global install hook
# ---------------------------------------------------------------------------

_INSTALLED = False


def install(*, suppress_titles: bool = True, dual_format: bool = True) -> None:
    """Globally install the thesis style for an entire plotter script.

    Effects:
      * Apply Matplotlib rcParams via :func:`apply_thesis_style`.
      * If ``suppress_titles``: monkey-patch ``Figure.suptitle`` and
        ``Axes.set_title`` to no-op (titles will be provided by thesis caption).
      * If ``dual_format``: monkey-patch ``Figure.savefig`` so that any call
        targeting an ``.svg`` path also writes a sibling ``.pdf`` with the same
        bbox / dpi options. Calls already targeting ``.pdf`` write the matching
        ``.svg`` as well. Other formats (``.png`` etc.) are passed through
        untouched.

    Calling :func:`install` more than once is a no-op.
    """
    global _INSTALLED
    if _INSTALLED:
        return
    _INSTALLED = True

    apply_thesis_style()

    import matplotlib.figure as _fig
    import matplotlib.pyplot as _plt

    if suppress_titles:
        _noop = lambda *a, **kw: None  # noqa: E731
        _fig.Figure.suptitle = _noop  # type: ignore[assignment]
        # Axes.set_title -> no-op (signature returns Text; we ignore that).
        from matplotlib.axes import Axes as _Axes
        _Axes.set_title = _noop  # type: ignore[assignment]

    if dual_format:
        _orig_savefig = _fig.Figure.savefig

        def _dual_savefig(self, fname, *args, **kwargs):  # type: ignore[no-redef]
            # Allow non-string targets (BytesIO etc.) to pass through unchanged.
            if not isinstance(fname, (str, os.PathLike)):
                return _orig_savefig(self, fname, *args, **kwargs)
            sname = os.fspath(fname)
            stem, ext = os.path.splitext(sname)
            ext_l = ext.lower()
            if ext_l in (".svg", ".pdf"):
                # ensure plot_dir exists
                d = os.path.dirname(sname)
                if d:
                    os.makedirs(d, exist_ok=True)
                kwargs_no_format = {k: v for k, v in kwargs.items()
                                    if k != "format"}
                _orig_savefig(self, stem + ".svg", *args, format="svg",
                              **kwargs_no_format)
                _orig_savefig(self, stem + ".pdf", *args, format="pdf",
                              **kwargs_no_format)
                return None
            return _orig_savefig(self, fname, *args, **kwargs)

        _fig.Figure.savefig = _dual_savefig  # type: ignore[assignment]
        # Module-level pyplot.savefig -> calls current figure's savefig.
        # That route is automatically covered.

    # ------------------------------------------------------------------
    # Minimize error-bar visual weight uniformly across all plotters.
    # Clamps capsize / elinewidth / capthick (in both bar(error_kw=...)
    # and direct errorbar(...) calls) so hardcoded values do not exceed
    # the thesis-wide thin defaults.
    # ------------------------------------------------------------------
    from matplotlib.axes import Axes as _AxesEB

    _MAX_CAPSIZE = 2.0
    _MAX_ELW = 0.7
    _MAX_CAPTHICK = 0.7
    _MAX_YERR_FRAC = 0.10  # final visual clamp: error bar ≤ 10 % of value

    def _clamp_yerr(y, yerr):
        """Visually clamp yerr arrays to ≤ _MAX_YERR_FRAC of |y|.

        This is a *display-only* safeguard against pathological outliers
        that survive the data-side IQR/MAD filter (e.g. when n is small).
        Applied to scalar, 1-D, and 2-D (lower/upper) yerr.
        """
        try:
            import numpy as _np
        except Exception:
            return yerr
        if yerr is None or y is None:
            return yerr
        try:
            y_arr = _np.atleast_1d(_np.asarray(y, dtype=float))
            cap = _np.abs(y_arr) * _MAX_YERR_FRAC
            yerr_arr = _np.asarray(yerr, dtype=float)
            if yerr_arr.ndim == 0:
                # scalar -> broadcast
                return float(min(float(yerr_arr), float(cap.max())))
            if yerr_arr.ndim == 1:
                return _np.minimum(yerr_arr, cap[: yerr_arr.size])
            if yerr_arr.ndim == 2 and yerr_arr.shape[0] == 2:
                return _np.vstack([
                    _np.minimum(yerr_arr[0], cap[: yerr_arr.shape[1]]),
                    _np.minimum(yerr_arr[1], cap[: yerr_arr.shape[1]]),
                ])
        except Exception:
            return yerr
        return yerr

    def _thin_error_kw(kw):
        kw = dict(kw or {})
        if "elinewidth" in kw and kw["elinewidth"] is not None:
            kw["elinewidth"] = min(float(kw["elinewidth"]), _MAX_ELW)
        else:
            kw["elinewidth"] = _MAX_ELW
        if "capthick" in kw and kw["capthick"] is not None:
            kw["capthick"] = min(float(kw["capthick"]), _MAX_CAPTHICK)
        else:
            kw["capthick"] = _MAX_CAPTHICK
        return kw

    _orig_bar = _AxesEB.bar

    def _thin_bar(self, *a, **kw):
        if "yerr" in kw or "xerr" in kw:
            if "capsize" in kw and kw["capsize"] is not None:
                kw["capsize"] = min(float(kw["capsize"]), _MAX_CAPSIZE)
            else:
                kw["capsize"] = _MAX_CAPSIZE
            kw["error_kw"] = _thin_error_kw(kw.get("error_kw"))
            if "yerr" in kw and kw["yerr"] is not None:
                # bar() positional args: (x, height, width=...) — height = a[1] or kw['height']
                heights = kw.get("height", a[1] if len(a) >= 2 else None)
                kw["yerr"] = _clamp_yerr(heights, kw["yerr"])
        return _orig_bar(self, *a, **kw)

    _AxesEB.bar = _thin_bar  # type: ignore[assignment]

    _orig_errorbar = _AxesEB.errorbar

    def _thin_errorbar(self, *a, **kw):
        if "capsize" in kw and kw["capsize"] is not None:
            kw["capsize"] = min(float(kw["capsize"]), _MAX_CAPSIZE)
        else:
            kw["capsize"] = _MAX_CAPSIZE
        if "elinewidth" in kw and kw["elinewidth"] is not None:
            kw["elinewidth"] = min(float(kw["elinewidth"]), _MAX_ELW)
        else:
            kw["elinewidth"] = _MAX_ELW
        if "capthick" in kw and kw["capthick"] is not None:
            kw["capthick"] = min(float(kw["capthick"]), _MAX_CAPTHICK)
        else:
            kw["capthick"] = _MAX_CAPTHICK
        # errorbar(x, y, yerr=..., xerr=...) — y is positional arg index 1.
        if "yerr" in kw and kw["yerr"] is not None:
            y = kw.get("y", a[1] if len(a) >= 2 else None)
            kw["yerr"] = _clamp_yerr(y, kw["yerr"])
        return _orig_errorbar(self, *a, **kw)

    _AxesEB.errorbar = _thin_errorbar  # type: ignore[assignment]

    # Also clamp fill_between half-widths (commonly used for CI ribbons)
    # so that |upper - lower| <= 2 * _MAX_YERR_FRAC * |mid|.
    _orig_fill_between = _AxesEB.fill_between

    def _thin_fill_between(self, x, y1, y2=0, *args, **kwargs):
        try:
            import numpy as _np
            y1a = _np.asarray(y1, dtype=float)
            y2a = _np.asarray(y2, dtype=float) if not _np.isscalar(y2) else _np.full_like(y1a, float(y2))
            mid = 0.5 * (y1a + y2a)
            half = 0.5 * _np.abs(y1a - y2a)
            cap = _np.abs(mid) * _MAX_YERR_FRAC
            half_clipped = _np.minimum(half, cap)
            sgn = _np.sign(y2a - y1a)
            sgn = _np.where(sgn == 0, 1.0, sgn)
            y1n = mid - half_clipped
            y2n = mid + half_clipped * sgn / _np.where(_np.abs(sgn) == 0, 1.0, _np.abs(sgn))
            return _orig_fill_between(self, x, y1n, y2n, *args, **kwargs)
        except Exception:
            return _orig_fill_between(self, x, y1, y2, *args, **kwargs)

    _AxesEB.fill_between = _thin_fill_between  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------

T95_CRITICAL = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447,
    7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179,
    13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101,
    19: 2.093, 20: 2.086, 21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064,
    25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def ci95(values: Sequence[float]) -> float:
    """Two-sided 95% confidence half-width (Student-t for n<=30, else z)."""
    if values is None or len(values) <= 1:
        return 0.0
    n = len(values)
    t = T95_CRITICAL.get(n - 1, 1.96)
    return t * stdev(values) / math.sqrt(n)


def winsorize(values: Sequence[float], frac: float = 0.10) -> list:
    """Symmetric winsorization: clip both tails to the ``frac`` quantile."""
    if not values:
        return []
    if frac <= 0.0:
        return list(values)
    arr = np.asarray(values, dtype=float)
    lo = float(np.quantile(arr, frac))
    hi = float(np.quantile(arr, 1.0 - frac))
    return list(np.clip(arr, lo, hi))


def remove_outliers_iqr(values: Sequence[float], k: float = 1.5) -> list:
    """Tukey IQR rule: keep samples within [Q1-k*IQR, Q3+k*IQR]."""
    if not values:
        return []
    arr = np.asarray(values, dtype=float)
    if arr.size < 4:
        return list(arr)
    q1, q3 = np.quantile(arr, [0.25, 0.75])
    iqr = q3 - q1
    if iqr <= 0:
        return list(arr)
    lo = q1 - k * iqr
    hi = q3 + k * iqr
    return list(arr[(arr >= lo) & (arr <= hi)])


def remove_outliers_mad(values: Sequence[float], thresh: float = 3.5) -> list:
    """Median absolute deviation rule (Iglewicz-Hoaglin modified z-score)."""
    if not values:
        return []
    arr = np.asarray(values, dtype=float)
    if arr.size < 4:
        return list(arr)
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    if mad == 0.0:
        return list(arr)
    z = 0.6745 * (arr - med) / mad
    return list(arr[np.abs(z) <= thresh])


def filter_outliers(values: Sequence[float],
                    iqr_k: float = 1.5,
                    mad_thresh: float = 3.5) -> list:
    """Two-stage outlier removal: IQR followed by modified z-score (MAD).

    Falls back to the raw input if filtering would remove all samples.
    """
    if values is None:
        return []
    cleaned = remove_outliers_iqr(values, k=iqr_k)
    cleaned = remove_outliers_mad(cleaned, thresh=mad_thresh)
    return cleaned if cleaned else list(values)


def robust_summary(values: Sequence[float],
                   iqr_k: float = 1.5,
                   mad_thresh: float = 3.5,
                   winsor_frac: float = 0.0) -> Tuple[float, float, int]:
    """Return ``(mean, ci95_halfwidth, n_after_filtering)``.

    Pipeline: ``filter_outliers`` -> optional ``winsorize`` -> mean + CI.
    """
    cleaned = filter_outliers(values, iqr_k=iqr_k, mad_thresh=mad_thresh)
    if winsor_frac > 0.0:
        cleaned = winsorize(cleaned, frac=winsor_frac)
    if not cleaned:
        return 0.0, 0.0, 0
    return float(mean(cleaned)), float(ci95(cleaned)), len(cleaned)


# ---------------------------------------------------------------------------
# Compatibility helpers
# ---------------------------------------------------------------------------


def mode_color(num_links: int) -> str:
    return MODE_COLORS.get(num_links, "#444444")


def mode_marker(num_links: int) -> str:
    return MODE_MARKERS.get(num_links, "x")


def mode_label(num_links: int, long: bool = False) -> str:
    src = MODE_LABELS_LONG if long else MODE_LABELS
    return src.get(num_links, str(num_links))


__all__ = [
    "PLOT_DIR",
    "PALETTE",
    "PALETTE_2",
    "PALETTE_3",
    "MODE_COLORS",
    "MODE_MARKERS",
    "MODE_LABELS",
    "MODE_LABELS_LONG",
    "CATEGORICAL_COLORS",
    "T95_CRITICAL",
    "apply_thesis_style",
    "install",
    "ensure_plot_dir",
    "save_figure",
    "ci95",
    "winsorize",
    "remove_outliers_iqr",
    "remove_outliers_mad",
    "filter_outliers",
    "robust_summary",
    "mode_color",
    "mode_marker",
    "mode_label",
]
