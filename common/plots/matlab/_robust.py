"""Robust statistics helpers shared by every plotter.

Imported by all per-scenario `ci_hw` functions and `remove_outliers`
helpers so that a single change here propagates to all plots.
"""
from __future__ import annotations
import numpy as np


def remove_outliers_robust(values, iqr_k: float = 1.5, mad_thresh: float = 3.5):
    """Two-stage outlier filter: Tukey IQR (k) followed by modified z (MAD).

    Always returns at least the original input if filtering would remove
    every sample.
    """
    if values is None:
        return []
    arr = np.asarray(list(values), dtype=float)
    if arr.size < 4:
        return list(arr)
    q1, q3 = np.percentile(arr, [25, 75])
    iqr = q3 - q1
    if iqr > 0:
        mask = (arr >= q1 - iqr_k * iqr) & (arr <= q3 + iqr_k * iqr)
        if mask.sum() >= 2:
            arr = arr[mask]
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    if mad > 0:
        z = 0.6745 * (arr - med) / mad
        mask = np.abs(z) <= mad_thresh
        if mask.sum() >= 2:
            arr = arr[mask]
    out = list(arr)
    return out if out else list(values)


def ci_hw_robust(data, confidence: float = 0.95):
    """Mean + 95% CI half-width after IQR+MAD outlier removal."""
    from scipy import stats as _st
    cleaned = remove_outliers_robust(data)
    n = len(cleaned)
    if n == 0:
        return 0.0, 0.0
    if n == 1:
        return float(cleaned[0]), 0.0
    arr = np.asarray(cleaned, dtype=float)
    m = float(arr.mean())
    h = float(_st.sem(arr) * _st.t.ppf((1 + confidence) / 2, df=max(n - 1, 1)))
    return m, h
