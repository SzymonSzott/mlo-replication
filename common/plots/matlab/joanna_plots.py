"""Shared plot functions for figures that appear in both the ns-3.45 thesis
scenario scripts and the ieee-plot-test paper-reproduction scripts.

Design contract:
    Parsers are repo-local — ns-3.45 reads sim CSVs (thr_runs_4_3/) or
    Joanna's aggregated CSVs; ieee-plot-test reads Joanna's aggregated CSVs
    directly.  Both produce a canonical `rows: list[dict]` structure, then
    hand it to the plot functions defined here.

    A row for the "4.3 MLO + Legacy" family has the following keys (only
    the ones a given plot needs must be present):
        isSTR        : 0 for EMLSR + legacy, 1 for STR + legacy
        legacyPerc   : percentage of legacy stations (10 .. 90)
        numSTA       : total station count (typically 50)
        thr_mean/std : aggregated network throughput [Mbit/s]
        thrMLO_mean/std : average throughput per MLD [Mbit/s]
        thrLeg_mean/std : average throughput per legacy station [Mbit/s]

Colour convention (matches Joanna's Fig 4.14/4.15/4.16 exactly):
    EMLSR + legacy → aqua  (#21918c)
    STR   + legacy → purple (#440154)
"""
from __future__ import annotations

from typing import Callable, Iterable

import matplotlib.ticker as _mticker
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

# ---------------------------------------------------------------------------
# Constants (kept here so both callers see one source of truth).
# ---------------------------------------------------------------------------
EMLSR_COLOR = "#21918c"   # aqua
STR_COLOR   = "#440154"   # purple
LEGACY_PCTS = list(range(10, 100, 10))

# --- Shared axis limits between the two data sources (ns-3 sim vs MATLAB) --
# The corresponding pairs render with the SAME y-axis top so they can be
# compared side-by-side.  Values are chosen to cover the max of both data
# sources plus a small headroom.
YLIM_9855457_TOP      = 2500.0   # 4.1.4 / 9855457 throughput scenario #3
YLIM_10118829_III_TOP = 1200.0   # 4.1.3 / BSS coexistence
YLIM_10118829_I_TOP   = 2800.0   # 4.1.2 / 10118829_I MLO mode throughput
YLIM_10050957_NETWORK_TOP = 1500.0  # 4.3 / 10050957_network: covers MATLAB
                                     # (~714) and ns-3's real sim data (~1139)
YLIM_10050957_AGG_DEV_TOP = 1450.0  # 4.3 / 10050957_agg_dev: covers MATLAB
                                     # (~711) and ns-3's real sim data (~1052)
YLIM_10050957_AVG_DEV_TOP = 145.0   # 4.3 / 10050957_avperdev: covers MATLAB
                                     # (~105) and ns-3's real sim data (~134)
YLIM_10475771_TOP     = 80.0    # 4.2.1 / 10475771 packet delay. Covers
                                  # MATLAB (~156) and ns-3's e2e saturation
                                  # max (~163) without clipping either; 160
                                  # would cut ns-3's top point off.
YLIM_10706765_BOTTOM  = 350.0    # 4.1.5 / 1076765 MPDU aggregation
YLIM_10706765_TOP     = 2200.0   # covers both ns-3 (~1810) and MATLAB (~950)
YLIM_10293865_TOP     = 10.0     # 4.2.2 / 10293865 latency vs throughput
XLIM_10293865_TOP     = 3000.0   # shared throughput-axis right edge for the
                                  # 4.2.2 family (main chart + the ns-3
                                  # percentile-band charts), so the 3000 tick
                                  # renders on all of them
YLIM_10118829_I_FIG4_TOP = 6.0   # 4.2.3 / 10118829_I_fig4 latency bar chart
YLIM_10293865_5_TOP   = 20.0     # 4.2.5 / 10293865_5 five-mode latency
# 4.2.6 / 9838765 -- per-occupancy-panel y-axis top, shared by every caller
# (MATLAB redo + redo2, ns-3 4.2.6 and 4.2.6_e2e) so each panel renders with
# the SAME boundary on both sides and only the data differs. Previously each
# panel auto-scaled to its own data (ymax * 1.4), so the two simulators drew
# different boundaries. Values cover the max 95th-percentile bar of all
# datasets plus the same 1.4x headroom the legend needs, rounded up.
YLIM_9838765_TOP = {
    # sym10 is tightened rather than clipped: every bar across both simulators
    # is <= 60 ms except a single ns-3 SLO saturation spike at load 0.8
    # (216 ms, 3.6x the next largest). 250 keeps that spike fully on-axis
    # while still being far below the 350 the 1.4x headroom rule produced, so
    # the remaining bars stay readable and no data is hidden.
    1:  250.0,   # sym10      (MATLAB 45/60,    ns-3 216)
    2:  900.0,   # sym40      (MATLAB 171/213,  ns-3 619)
    3: 2000.0,   # sym70      (MATLAB 470/481,  ns-3 1402)
    4:  400.0,   # asym10_40  (MATLAB 177/154,  ns-3 263)
    5:  900.0,   # asym10_70  (MATLAB 176/182,  ns-3 623)
    6:  900.0,   # asym40_70  (MATLAB 227/201,  ns-3 638)
}
YLIM_10293865_4A_BOTTOM = 0.05   # 4.2.4 / 10293865_4a log-scale range
YLIM_10293865_4A_TOP    = 50.0
LARGE_LABEL_SIZE = 14
LARGE_TICK_SIZE  = 12
LARGE_LEGEND_SIZE = 11


def _series(rows: list[dict], is_str: int, y_col: str,
            err_col: str | None = None):
    """Return three parallel lists (xs, ys, es) for one (isSTR, y_col) series.
    Filters rows by `isSTR`, sorts by `legacyPerc`."""
    sub = [r for r in rows if int(r["isSTR"]) == is_str]
    sub.sort(key=lambda r: r["legacyPerc"])
    xs = [r["legacyPerc"] for r in sub]
    ys = [r[y_col] for r in sub]
    es = [r[err_col] for r in sub] if err_col else [0.0] * len(sub)
    return xs, ys, es


# ---------------------------------------------------------------------------
# The three 4.3 plots (Joanna's Fig 4.14, 4.15, 4.16 / ieee 10050957_*).
# Each returns the matplotlib Figure.  The caller decides how / where to
# save it via `save_fn(fig, name)`.
# ---------------------------------------------------------------------------

def _legend_strip(handles, labels, save_fn, name, *, ncol, height,
                  fontsize=7.0):
    figl = None
    for fs in (fontsize, 6.5, 6.0, 5.5, 5.0, 4.5):
        if figl is not None:
            plt.close(figl)
        figl = plt.figure(figsize=(3.15, height))
        figl.set_layout_engine("none")
        axl = figl.add_axes([0.0, 0.0, 1.0, 1.0])
        axl.axis("off")
        lg = axl.legend(handles, labels, ncol=ncol, loc="center",
                        frameon=False, fontsize=fs, columnspacing=1.0,
                        handlelength=1.4, handletextpad=0.4,
                        labelspacing=0.35, borderpad=0.0)
        figl.canvas.draw()
        bb = lg.get_window_extent().transformed(figl.transFigure.inverted())
        if bb.width <= 0.98 and bb.height <= 0.98:
            break
    save_fn(figl, name + "_legend")
    plt.close(figl)


def plot_agg_system_throughput(rows: list[dict], name: str,
                               save_fn: Callable[[plt.Figure, str], None]) -> None:
    """Fig 4.14 / 10050957_network — aggregated system throughput vs % legacy."""
    fig, ax = plt.subplots(figsize=(3.15, 2.43))
    for is_str, color, label in [(0, EMLSR_COLOR, "EMLSR"),
                                 (1, STR_COLOR,   "STR")]:
        xs, ys, es = _series(rows, is_str, "thr_mean", "thr_std")
        if not xs:
            continue
        ax.errorbar(xs, ys, yerr=es, label=label, color=color,
                    marker="o", linestyle="-", linewidth=1.0, capsize=2.0)
    ax.set_xlabel("Percentage of legacy devices")
    ax.set_ylabel("System throughput [Mbit/s]")
    ax.set_xticks(LEGACY_PCTS)
    ax.set_ylim(0, YLIM_10050957_NETWORK_TOP)
    ax.legend(loc="upper left")
    ax.grid(True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_agg_per_device(rows: list[dict], name: str,
                        save_fn: Callable[[plt.Figure, str], None]) -> None:
    """Fig 4.15 / 10050957_agg_dev — aggregated per-device-type throughput.

    Uses `thrMLO_mean/std` and `thrLeg_mean/std` scaled by device counts:
        MLD count    = numSTA * (1 - legacyPerc/100)
        Legacy count = numSTA * (legacyPerc/100)

    (This intentionally mirrors ieee-plot-test's plot_10050957_agg_dev,
    which derives the aggregated curves from the per-device averaged CSV.)
    """
    # Compute aggregated columns on-the-fly so callers can pass the raw
    # av-aggregated rows unchanged.
    def enriched(r: dict) -> dict:
        n_mld = r["numSTA"] * (1.0 - r["legacyPerc"] / 100.0)
        n_leg = r["numSTA"] * (r["legacyPerc"] / 100.0)
        return {
            **r,
            "aggMLO_mean": r["thrMLO_mean"] * n_mld,
            "aggMLO_std":  r["thrMLO_std"]  * n_mld,
            "aggLeg_mean": r["thrLeg_mean"] * n_leg,
            "aggLeg_std":  r["thrLeg_std"]  * n_leg,
        }

    e_rows = [enriched(r) for r in rows]
    fig, ax = plt.subplots(figsize=(3.15, 2.43))
    for is_str, color, label in [(0, EMLSR_COLOR, "EMLSR"),
                                 (1, STR_COLOR,   "STR")]:
        for y_col, err_col, sfx, ls in [
            ("aggMLO_mean", "aggMLO_std", "MLD",   "-"),
            ("aggLeg_mean", "aggLeg_std", "legacy", "--"),
        ]:
            xs, ys, es = _series(e_rows, is_str, y_col, err_col)
            if not xs:
                continue
            ax.errorbar(xs, ys, yerr=es, label=f"{label}: {sfx}",
                        color=color, marker="o", linestyle=ls,
                        linewidth=1.0, capsize=2.0)
    ax.set_xlabel("Percentage of legacy devices")
    ax.set_ylabel("Aggregated throughput [Mbit/s]")
    ax.set_xticks(LEGACY_PCTS)
    ax.set_ylim(0, YLIM_10050957_AGG_DEV_TOP)
    ax.legend(loc="upper left", ncol=2)
    ax.grid(True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_avg_per_device(rows: list[dict], name: str,
                        save_fn: Callable[[plt.Figure, str], None]) -> None:
    """Fig 4.16 / 10050957_avperdev — average throughput per device type."""
    fig, ax = plt.subplots(figsize=(3.15, 2.43))
    for is_str, color, label in [(0, EMLSR_COLOR, "EMLSR"),
                                 (1, STR_COLOR,   "STR")]:
        for y_col, err_col, sfx, ls in [
            ("thrMLO_mean", "thrMLO_std", "MLD",   "-"),
            ("thrLeg_mean", "thrLeg_std", "legacy", "--"),
        ]:
            xs, ys, es = _series(rows, is_str, y_col, err_col)
            if not xs:
                continue
            ax.errorbar(xs, ys, yerr=es, label=f"{label}: {sfx}",
                        color=color, marker="o", linestyle=ls,
                        linewidth=1.0, capsize=2.0)
    ax.set_xlabel("Percentage of legacy devices")
    ax.set_ylabel("Average throughput [Mbit/s]")
    ax.set_xticks(LEGACY_PCTS)
    ax.set_ylim(0, YLIM_10050957_AVG_DEV_TOP)
    ax.legend(loc="upper left", ncol=2)
    ax.grid(True)
    fig.tight_layout()
    save_fn(fig, name)


# ---------------------------------------------------------------------------
# 4.4 / VR — one plot per direction, hardcoded Joanna boundary data.
# ---------------------------------------------------------------------------

# Joanna's Fig 4.17a/b boundary points, in (mcs_min, bw_idx) into BW_TABLE.
VR_BW_TABLE = [20, 40, 80, 160, 320]
VR_SERIES = {
    "Downlink": {
        "SLO": [(9, 1), (5, 2), (3, 3), (1, 4)],
        "MLO": [(6, 0), (3, 1), (1, 2), (0, 3), (0, 4)],
    },
    "Uplink": {
        "SLO": [(10, 3), (5, 4)],
        "MLO": [(10, 2), (5, 3), (3, 4)],
    },
}
VR_MODE_COLORS = {"SLO": STR_COLOR, "MLO": EMLSR_COLOR}  # SLO=purple, MLO=aqua
VR_MCS_MAX = 13


def plot_vr(direction: str, name: str,
            save_fn: Callable[[plt.Figure, str], None], *,
            boundaries: dict | None = None, mcs_list=range(14), bw_list=None,
            axis_label_fontsize: float | None = None, fixed_legend=True,
            legend_frameon=True) -> None:
    """Fig 4.17a/b — VR (Downlink/Uplink) boundary plot in (MCS, BW) space.

    ``boundaries``, if given, is ``{mode: [(mcs_min, bw_mhz), ...]}`` — the
    per-mode "lowest MCS that still meets the requirement" at each
    bandwidth, already computed by the caller (this is the *only* data this
    function needs; how it was derived — hardcoded reference points or a
    live simulation sweep — is entirely up to the caller). Defaults to
    Joanna's hardcoded `VR_SERIES` reference data when omitted.

    ``mcs_list``/``axis_label_fontsize``/``fixed_legend``/``legend_frameon``
    default to the MATLAB/ieee-plot-test values; the ns-3 4.4 caller passes
    its own pre-existing values (dynamic MCS range, smaller label fontsize,
    auto-collected unframed legend) so migrating it to this shared function
    doesn't change its look.
    """
    import numpy as np

    if boundaries is None:
        boundaries = {mode: [(mcs_min, VR_BW_TABLE[bw_idx]) for mcs_min, bw_idx in pairs]
                      for mode, pairs in VR_SERIES[direction].items()}
    mcs_list = list(mcs_list)
    mcs_max = max(mcs_list)
    if bw_list is None:
        bw_list = VR_BW_TABLE

    fig, ax = plt.subplots(figsize=(3.15, 2.11))
    for mode, pairs in boundaries.items():
        if not pairs:
            continue
        color = VR_MODE_COLORS[mode]
        mins, bws = zip(*[(mcs_min, bw) for mcs_min, bw in pairs])
        bws  = np.array(bws, dtype=float)
        mins = np.array(mins, dtype=float)
        order = np.argsort(bws)
        bws, mins = bws[order], mins[order]
        log_bws   = np.log10(bws)
        log_dense = np.linspace(log_bws.min(), log_bws.max(), 200)
        mins_dense = np.interp(log_dense, log_bws, mins)
        bws_dense  = np.power(10.0, log_dense)
        ax.fill_betweenx(bws_dense, mins_dense, mcs_max, color=color,
                         alpha=0.18, linewidth=0.0, zorder=2)
        line_x = np.concatenate(([mcs_max], mins_dense))
        line_y = np.concatenate(([bws_dense[0]], bws_dense))
        ax.plot(line_x, line_y, color=color, linewidth=1.2, label=mode, zorder=3)
    ax.set_xlim(mcs_max + 0.5, -0.5)
    ax.set_xticks(mcs_list)
    ax.set_xticklabels([str(m) for m in mcs_list])
    xy_label_kw = {} if axis_label_fontsize is None else {"fontsize": axis_label_fontsize}
    ax.set_xlabel("MCS", **xy_label_kw)
    ax.set_yscale("log")
    ax.set_yticks(bw_list)
    ax.set_yticklabels([f"{bw} MHz" for bw in bw_list])
    ax.set_ylim(min(bw_list) * 0.85, max(bw_list) * 1.15)
    ax.set_ylabel("Channel bandwidth", **xy_label_kw)
    ax.grid(True, which="both")
    if fixed_legend:
        handles = [
            Line2D([0], [0], color=VR_MODE_COLORS["SLO"], linewidth=1.2,
                   marker="o", markersize=3.9, label="SLO"),
            Line2D([0], [0], color=VR_MODE_COLORS["MLO"], linewidth=1.2,
                   marker="o", markersize=3.9, label="MLO"),
        ]
        ax.legend(handles=handles, loc="lower right",
                  frameon=legend_frameon, framealpha=0.9)
    else:
        ax.legend(loc="lower right", framealpha=0.9)
    fig.tight_layout()
    save_fn(fig, name)


# ---------------------------------------------------------------------------
# Reference parsers.  Callers are expected to provide their own if their
# data source differs — these are the two default parsers that mirror the
# original two scripts.
# ---------------------------------------------------------------------------

def parse_joanna_csv(path: str) -> list[dict]:
    """Return list of dict rows from a Joanna-style aggregated CSV.
    Every column is coerced to float."""
    import csv
    with open(path) as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]


# ---------------------------------------------------------------------------
# Additional plot families extracted from ieee-plot-test/make_python_plots.py.
# Each takes a parsed pandas DataFrame (or any input listed in the docstring),
# a base filename, and a `save_fn(fig, name)` callback.
# ---------------------------------------------------------------------------

# Palette hex codes used across these plots (all viridis-based):
V_PURPLE, V_BLUE_5, V_AQUA, V_GREEN, V_YELLOW = (
    "#440154", "#3b528b", "#21918c", "#5ec962", "#fde725",
)
V_BLUE_3, V_TEAL_GREEN_3 = "#355f8d", "#22a884"   # 3-arity variants
LIGHT_5 = {                                        # p99 shade companions
    "SLO":    "#a08bb3",
    "STR2":   "#a3aac4",
    "EMLSR2": "#9ec8c5",
    "STR1P1": "#bee9c0",
    "STR5":   "#fef3a3",
}
SCEN3_COLORS = {   # 4.2.3 / 10118829_I_fig4 5-mode bar palette
    (1, "STR"):   V_PURPLE,
    (2, "EMLSR"): V_BLUE_5,
    (2, "STR"):   V_AQUA,
    (3, "EMLSR"): V_GREEN,
    (3, "STR"):   V_YELLOW,
}


def plot_10475771(df, name_prefix, save_fn, *, ylabel="End-to-end delay [ms]"):
    """Latency Scenario #1 (Fig 4.6 / 4.7): delay vs load, 6 series
    (1/2 links × 1/4/10 users), one PDF per channel-bandwidth.
    `df` must have channelBandwidth, numLinks, numSTAs, expectedLoad, mean, std.

    MATLAB's own data ("Average packet delay" in the source notebook) is
    true end-to-end delay, so that's the default; ns-3's channel-access-only
    variant (scratch/4.2.1) passes an explicit override.
    """
    link_colors = {1: V_PURPLE, 2: V_AQUA}
    sta_marker  = {1: "o", 4: "s", 10: "^"}
    combos = [(nl, ns) for nl in (1, 2) for ns in (1, 4, 10)]
    import matplotlib.ticker as _mticker
    for bw_hz, bw_mhz in ((80_000_000, 80), (160_000_000, 160)):
        sub_all = df[df["channelBandwidth"] == bw_hz]
        fig, ax = plt.subplots(figsize=(3.15, 2.41))
        for links, stas in combos:
            color = link_colors[links]
            marker = sta_marker[stas]
            sub = sub_all[(sub_all.numLinks == links) &
                          (sub_all.numSTAs == stas)].sort_values("expectedLoad")
            label = f"{links} link, {stas} user{'s' if stas > 1 else ''}"
            ax.errorbar(sub.expectedLoad, sub["mean"], yerr=sub["std"], marker=marker,
                        linestyle="-", color=color, ecolor=color, capsize=2,
                        markersize=3.9, linewidth=1.0, label=label)
        ax.set_xlabel("Normalized traffic load")
        ax.set_ylabel(ylabel)
        ax.xaxis.set_major_locator(_mticker.MultipleLocator(0.2))
        # Shared x/y-limits with ns-3 4.2.1 (see joanna_plots.YLIM_10475771_TOP).
        # Previously unset -> MATLAB auto-scaled to (0.16, 1.04) while ns-3
        # auto-scaled to (0.055, 1.045) since its load sweep starts at 0.1;
        # this covers both without cropping either side's data.
        ax.set_xlim(0.05, 1.05)
        ax.set_ylim(0, YLIM_10475771_TOP)
        ax.yaxis.set_major_locator(_mticker.MultipleLocator(20))
        ax.legend(title="Scenario", loc="upper left")
        fig.tight_layout()
        save_fn(fig, f"{name_prefix}_{bw_mhz}")


def plot_9838765(df, base_name, save_fn, *, axis_label_fontsize=None,
                  grid_alpha=None, ylabel="End-to-end delay [ms]"):
    """Scenario 4.2.6 / 9838765 per-occupancy SLO-vs-MLO-STR bars.
    Produces 6 files (one per expOccupancyListNum 1..6): base_name = "9838765[suffix]".
    Caller sets suffix (e.g. "" for default aggregation, "1024" for larger).
    Signature: `plot_9838765(df, base_name, save_fn)` where base_name is like
    "9838765" or "98387651024" — the occupancy label is appended.

    ``axis_label_fontsize`` defaults to the MATLAB/ieee-plot-test value; the
    ns-3 4.2.6 caller passes its own (smaller) pre-existing value so
    migrating it to this shared function doesn't change its look.

    ``ylabel`` defaults to MATLAB's true measured quantity (end-to-end
    delay). scratch/4.2.6 measures channel-access delay only (MacTx ->
    PhyTxBegin) and passes an explicit override; scratch/4.2.6_e2e measures
    the same end-to-end quantity as MATLAB and uses this default.
    """
    occ_labels = {1: "[0.1, 0.1]", 2: "[0.4, 0.4]", 3: "[0.7, 0.7]",
                  4: "[0.1, 0.4]", 5: "[0.1, 0.7]", 6: "[0.4, 0.7]"}
    mode_colors = {0: V_PURPLE, 1: V_AQUA}   # SLO=purple, MLO-STR=aqua
    mode_labels = {0: "SLO",    1: "MLO-STR"}
    width = 0.034
    for occ_code, occ_lbl in occ_labels.items():
        sub_occ = df[df.expOccupancyListNum == occ_code]
        fig, ax = plt.subplots(figsize=(3.15, 2.58))
        y_top = YLIM_9838765_TOP[occ_code]
        for is_mlo, offset in [(0, -width / 2), (1, width / 2)]:
            s = sub_occ[sub_occ.isMLO == is_mlo].sort_values("expectedLoad")
            c = mode_colors[is_mlo]
            bar_x = s.expectedLoad.to_numpy() + offset
            avg   = s.avg_latency_mean.to_numpy()
            p95   = s.latency_95p_mean.to_numpy()
            extra = np.maximum(0.0, p95 - avg)
            ax.bar(bar_x, avg, width=width, color=c, edgecolor="black",
                   linewidth=0.4, label=mode_labels[is_mlo], zorder=3)
            ax.bar(bar_x, extra, width=width, bottom=avg, color=c, alpha=0.30,
                   edgecolor="none", zorder=3)
            for bx, av in zip(bar_x, avg):
                ax.hlines(av, bx - width / 2, bx + width / 2, colors="black",
                          linewidth=1.0, zorder=5)
            for bx, pv in zip(bar_x, p95):
                ax.hlines(pv, bx - width / 2, bx + width / 2, colors="black",
                          linewidth=1.0, linestyles=(0, (4, 2)), zorder=5)
            # A clipped bar must not read as if it stopped at the axis top:
            # print its true value inside the ceiling. Data-driven, so this
            # fires on whichever side actually exceeds the shared limit.
            for bx, pv in zip(bar_x, p95):
                if pv > y_top:
                    ax.text(bx, y_top * 0.975, f"{pv:.0f}", ha="center",
                            va="top", fontweight="bold",
                            color="white", zorder=6,
                            bbox=dict(boxstyle="round,pad=0.15", facecolor=c,
                                      edgecolor="none", alpha=0.95))
        ax.set_xlabel("Normalized traffic load")
        ax.set_ylabel(ylabel)
        ax.set_xticks([0.2, 0.4, 0.6, 0.8])
        ax.set_ylim(0, y_top)
        avg_handle = Line2D([0], [0], color="black", linewidth=1.0, label="Avg")
        p95_handle = Line2D([0], [0], color="black", linewidth=1.0,
                            linestyle=(0, (4, 2)), label="95%-ile")
        handles, labels = ax.get_legend_handles_labels()
        ax.legend(handles + [avg_handle, p95_handle],
                  labels + ["Avg", "95%-ile"],
                  loc="upper left" if occ_code == 1 else "lower right")
        if grid_alpha is not None:
            ax.grid(True, linestyle="--", alpha=grid_alpha)
        fig.tight_layout()
        save_fn(fig, f"{base_name}_{occ_lbl}")


def plot_9855457(df, name, save_fn, *, bar_width=0.115, legend_loc=None,
                  legend_framealpha=None, xlim=None, ytick_step=None):
    """Throughput Scenario #3 (Fig 4.3 / 9855457): Legacy/EMLSR/STR bars ×
    DL/UL hatching across OBSS network load.

    ``bar_width``/``legend_loc``/``legend_framealpha``/``xlim`` default to
    the MATLAB/ieee-plot-test values; the ns-3 4.1.4 caller passes its own
    pre-existing values so migrating it to this shared function doesn't
    change its look.
    """
    import matplotlib.patches as mpatches
    colors = {
        ("Legacy", "DL"): V_PURPLE, ("Legacy", "UL"): V_PURPLE,
        ("STR", "DL"):    V_YELLOW, ("STR", "UL"):    V_YELLOW,
        ("EMLSR", "DL"):  V_AQUA,   ("EMLSR", "UL"):  V_AQUA,
    }
    hatch = {"DL": "", "UL": "//"}
    series = [
        ("Legacy", "DL", dict(isMLO=0, isUplink=0)),
        ("Legacy", "UL", dict(isMLO=0, isUplink=1)),
        ("EMLSR",  "DL", dict(isMLO=1, isSTR=0, isUplink=0)),
        ("EMLSR",  "UL", dict(isMLO=1, isSTR=0, isUplink=1)),
        ("STR",    "DL", dict(isMLO=1, isSTR=1, isUplink=0)),
        ("STR",    "UL", dict(isMLO=1, isSTR=1, isUplink=1)),
    ]
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    bar_w = bar_width
    offsets = np.linspace(-bar_w * 3 + bar_w / 2, bar_w * 3 - bar_w / 2, 6)
    for i, (mode, direction, filt) in enumerate(series):
        mask = np.logical_and.reduce([df[k] == v for k, v in filt.items()])
        sub = df[mask].sort_values("expectedOccupancy")
        x = 10 * sub.expectedOccupancy + offsets[i] + 0.325
        ax.bar(x, sub.thr_mean, yerr=sub.thr_std, width=bar_w,
               color=colors[(mode, direction)], hatch=hatch[direction],
               edgecolor="black", linewidth=0.6, ecolor="black", capsize=2,
               error_kw=dict(elinewidth=0.9),
               label=f"{mode} {direction}", zorder=3)
    occs = [round(i * 0.1, 1) for i in range(11)]
    ax.set_xticks([10 * o + 0.325 for o in occs])
    ax.set_xticklabels([f"{o:.1f}" for o in occs])
    ax.set_xlabel("OBSS network load")
    ax.set_ylabel("Throughput [Mbit/s]")
    if xlim is not None:
        ax.set_xlim(*xlim)
    # Shared y-limit across the ns-3 and MATLAB variants of this figure.
    ax.set_ylim(0, YLIM_9855457_TOP)
    if ytick_step is not None:
        from matplotlib.ticker import MultipleLocator
        ax.yaxis.set_major_locator(MultipleLocator(ytick_step))
    legend_handles = [
        mpatches.Patch(facecolor=colors[(mode, direction)], hatch=hatch[direction],
                       edgecolor="black", linewidth=0.6, label=f"{mode} {direction}")
        for mode, direction, _ in series
    ]
    legend_kw = dict(handles=legend_handles, ncol=2,
                      title="Mode / Direction", fontsize=5.5, title_fontsize=6,
                      handlelength=1.2, handletextpad=0.4,
                      columnspacing=0.8, labelspacing=0.3, borderpad=0.3)
    if legend_loc is not None:
        legend_kw["loc"] = legend_loc
    if legend_framealpha is not None:
        legend_kw["framealpha"] = legend_framealpha
    ax.legend(**legend_kw)
    ax.yaxis.set_major_locator(_mticker.MultipleLocator(500))
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_10118829_I(df, name, save_fn, *, yerr_col=None, error_capsize=3,
                     error_kw=None):
    """Throughput Scenario #1 / Fig 4.1 / plot_macrx bar chart.

    ``yerr_col``, if given, names a column of error-bar half-widths (used
    by the ns-3 4.1.2_2 caller, which has real per-config CI data);
    MATLAB/ieee-plot-test has no error data, so this defaults to plain
    bars with no error bars. ``error_capsize``/``error_kw`` are only used
    when ``yerr_col`` is set.
    """
    combos = [
        ("SLO\n1 link",     1, 1),
        ("EMLSR\n2 links",  0, 2),
        ("STR\n2 links",    1, 2),
        ("EMLSR\n3 links",  0, 3),
        ("STR\n3 links",    1, 3),
    ]
    labels = [c[0] for c in combos]
    rows_sel = [df[(df.isSTR == is_str) & (df.numLinks == num_links)].iloc[0]
                for _, is_str, num_links in combos]
    vals = np.array([r.avg_thr_mean for r in rows_sel])
    errs = np.array([r[yerr_col] for r in rows_sel]) if yerr_col is not None \
        else np.zeros_like(vals)
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    bar_kw = dict(color=V_PURPLE, edgecolor="black", linewidth=0.8, zorder=3)
    if yerr_col is not None:
        bar_kw.update(yerr=errs, capsize=error_capsize, error_kw=error_kw or {})
    bars = ax.bar(x, vals, **bar_kw)
    baseline = vals[0]
    rel = (vals - baseline) / baseline * 100.0
    # Shared y-limit with MATLAB (see joanna_plots.YLIM_10118829_I_TOP) --
    # previously each side auto-scaled to its own y_top*1.22, which
    # differed since the two simulators produce different real values
    # (MATLAB ~2441, ns-3 ~2715). Label offsets scale off the same fixed
    # constant too, so annotation spacing matches on both sides.
    for i, (b, v, e, r) in enumerate(zip(bars, vals, errs, rel)):
        top = v + e
        if i > 0:
            sign = "+" if r >= 0 else ""
            ax.text(b.get_x() + b.get_width() / 2.0, top + YLIM_10118829_I_TOP * 0.018,
                    f"({sign}{r:.0f}%)", ha="center", va="bottom",
                    color="#808080", fontsize=6)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Throughput [Mbit/s]")
    ax.set_xlabel("MLO Configuration")
    ax.set_ylim(0, YLIM_10118829_I_TOP)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_latency_bars(df, name, save_fn, *, ylabel="End-to-end delay [ms]"):
    """Latency Scenario #3 / Fig 4.12 5-mode grouped bar chart.

    ``ylabel`` defaults to MATLAB's true measured quantity — Joanna's
    thesis measured end-to-end delay, not channel-access delay. The ns-3
    4.2.3 (non-e2e) caller passes its own "Channel access delay [ms]"
    override since its data genuinely is channel-access delay (confirmed
    via the .cc source: MacTx->PhyTxBegin instrumentation) — a real
    difference from what MATLAB plots, not a style choice. The ns-3
    4.2.3_e2e caller uses this same default (FlowMonitor end-to-end delay,
    no "UDP" qualifier, matching MATLAB's exact wording).
    """
    series = [
        ("SL 1 link",     dict(isSTR=1, numLinks=1), SCEN3_COLORS[(1, "STR")],   -0.050),
        ("EMLSR 2 links", dict(isSTR=0, numLinks=2), SCEN3_COLORS[(2, "EMLSR")], -0.025),
        ("STR 2 links",   dict(isSTR=1, numLinks=2), SCEN3_COLORS[(2, "STR")],    0.000),
        ("EMLSR 3 links", dict(isSTR=0, numLinks=3), SCEN3_COLORS[(3, "EMLSR")],  0.025),
        ("STR 3 links",   dict(isSTR=1, numLinks=3), SCEN3_COLORS[(3, "STR")],    0.050),
    ]
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    w = 0.022
    for label, filt, color, offset in series:
        mask = np.logical_and.reduce([df[k] == v for k, v in filt.items()])
        sub = df[mask].sort_values("expectedLoad")
        x = (sub.expectedLoad + offset).to_numpy()
        ax.bar(x, sub.nin_latency_mean, yerr=sub.nin_latency_std, width=w, color=color,
               edgecolor="black", linewidth=0.6, ecolor="black", capsize=2,
               label=f"p99 {label}")
        for bx, av in zip(x, sub.avg_latency_mean.to_numpy()):
            ax.hlines(av, bx - w / 2, bx + w / 2, colors="black", linewidth=1.0, zorder=5)
    ax.hlines([], [], [], colors="black", linewidth=1.0, label="Average")
    ax.set_xlabel("Normalized traffic load")
    ax.set_ylabel(ylabel)
    ax.set_xticks([0.1, 0.3, 0.5, 0.7, 0.9])
    # Shared with ns-3 4.2.3 so both bar charts read on the same scale.
    ax.set_ylim(0, YLIM_10118829_I_FIG4_TOP)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    _h, _l = ax.get_legend_handles_labels()
    _legend_strip(_h, _l, save_fn, name, ncol=3, height=0.44)
    fig.tight_layout()
    save_fn(fig, name)


def plot_10118829_III(df, name, save_fn, *, axis_label_fontsize=None,
                       legend_fontsize=None, legend_title_fontsize=None,
                       ytick_labelsize=None):
    """Throughput Scenario #2 / Fig 4.2 BSS bar chart (3 BSSes × EMLSR/STR).

    The optional fontsize kwargs default to the MATLAB/ieee-plot-test values;
    the ns-3 4.1.3 caller passes its own (slightly smaller) pre-existing
    values so migrating it to this shared function doesn't change its look.
    """
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    width = 0.25
    bss = [("BSS A", "thrObssI_mean",  "thrObssI_std",  V_PURPLE,        -width),
           ("BSS B", "thrMLO_mean",    "thrMLO_std",    V_BLUE_3,         0.0),
           ("BSS C", "thrObssII_mean", "thrObssII_std", V_TEAL_GREEN_3,   width)]
    x = np.array([0, 1])
    for label, mcol, scol, color, offset in bss:
        rows = [df[df.isSTR == is_str].iloc[0] for is_str in (0, 1)]
        vals = [row[mcol] for row in rows]
        errs = [row[scol] for row in rows]
        bars = ax.bar(x + offset, vals, width, yerr=errs, capsize=3,
                      label=label, color=color, edgecolor="black", linewidth=0.8,
                      error_kw=dict(elinewidth=1, ecolor="black"),
                      zorder=3)
    ax.set_xticks(x)
    ax.set_xticklabels(["EMLSR", "STR"], fontweight="bold")
    ax.set_xlabel("BSS2 Mode")
    ax.set_ylabel("Throughput [Mbit/s]")
    # Shared y-limit with ns-3 4.1.3 plot (see joanna_plots.YLIM_10118829_III_TOP).
    ax.set_ylim(0, YLIM_10118829_III_TOP)
    ax.yaxis.set_major_locator(_mticker.MultipleLocator(200))
    if ytick_labelsize is not None:
        ax.tick_params(axis="y", labelsize=ytick_labelsize)
    ax.legend(title="BSS Configuration", fontsize=legend_fontsize,
              title_fontsize=legend_title_fontsize, ncol=3, loc="upper center")
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_10706765(df, base_name, save_fn, *, xticks=None, xlim=None,
                   legend_fontsize=9):
    """Throughput Scenario #4 / Fig 4.4: 4 sub-figures (occ1 × TXOP).
    Filename: base_name = "1076765" — the (occ1, TXOP) suffix is appended.

    ``xticks``/``xlim``/``legend_fontsize`` default to the MATLAB/
    ieee-plot-test values (4 fixed ticks incl. 0.0, auto xlim); the ns-3
    4.1.5 caller passes its own pre-existing values (3 ticks, tighter xlim)
    so migrating it to this shared function doesn't change its look.
    """
    colors  = {64: V_PURPLE, 512: V_BLUE_3, 1024: V_TEAL_GREEN_3}
    markers = {64: "o",       512: "s",     1024: "^"}
    exp_occ_to_x = {1: 0.0, 2: 0.1, 3: 0.4, 4: 0.7, 6: 0.1, 7: 0.4, 8: 0.7}
    for occ1, txop_limit in [(0.0, 0), (0.1, 0), (0.0, 3), (0.1, 3)]:
        txop_code = 2 if txop_limit == 3 else 1
        occ_range = [1, 2, 3, 4] if occ1 == 0.0 else [1, 6, 7, 8]
        sel = ((df.numLinks == 2) & (df.isFullBuffer == 1)
               & (df.txop == txop_code) & (df.expOcc.isin(occ_range)))
        # expOcc==1 (x=0.0) exists once per occ1 setting; without this the
        # panel draws both baselines on top of each other.
        if "occ1" in df.columns:
            sel &= (df.occ1 == occ1)
        sub = df[sel].copy()
        sub["x"] = sub.expOcc.map(exp_occ_to_x)
        fig, ax = plt.subplots(figsize=(3.15, 2.73))
        for aggr_val in (64, 512, 1024):
            s = sub[sub.aggr == aggr_val].sort_values("x")
            ax.errorbar(s.x, s.thr_mean, yerr=s.thr_std, marker=markers[aggr_val],
                        linestyle="--", color=colors[aggr_val], linewidth=1.0,
                        markersize=3.9, capsize=3, capthick=1.0, elinewidth=1.0,
                        label=f"{aggr_val} MPDUs", zorder=3)
        ax.set_xlabel("Channel occupancy [second link]")
        ax.set_ylabel("Throughput [Mbit/s]")
        ax.set_xticks(xticks if xticks is not None else [0, 0.1, 0.4, 0.7])
        if xlim is not None:
            ax.set_xlim(*xlim)
        # Shared y-limit covers both ns-3 sim (~1810) and MATLAB (~950).
        ax.set_ylim(YLIM_10706765_BOTTOM, YLIM_10706765_TOP)
        ax.grid(True)
        ax.set_axisbelow(True)
        ax.legend(loc="upper right")
        fig.tight_layout()
        save_fn(fig, f"{base_name}_{occ1}_TXOP_{txop_limit}")


def plot_10293865(df, name, save_fn, *, ylabel="End-to-end delay [ms]"):
    """Latency-vs-throughput fill-between bands (3 modes: SLO/STR:2/STR:4).

    ``ylabel`` defaults to MATLAB's true measured quantity — Joanna's
    thesis measured end-to-end delay, not channel-access delay. The ns-3
    4.2.2 (non-e2e) caller passes its own "Channel access delay [ms]"
    override since its data genuinely is channel-access delay (confirmed
    via the .cc source: MacTx->PhyTxBegin instrumentation) — a real
    difference from what MATLAB plots, not a style choice. The ns-3
    4.2.2_e2e caller uses this same default (FlowMonitor end-to-end delay,
    no "UDP" qualifier, matching MATLAB's exact wording).
    """
    # 3-arity per-link: SLO=purple, 2L=blue, 4L=teal-green.
    mode_colors = {1: V_PURPLE, 2: V_BLUE_3, 4: V_TEAL_GREEN_3}
    fig, ax = plt.subplots(figsize=(3.15, 2.35))
    for num_links, label in [(1, "SLO"), (2, "MLO-STR, 2 links"), (4, "MLO-STR, 4 links")]:
        color = mode_colors[num_links]
        sub = df[df.numLinks == num_links].sort_values("thr_mean")
        ax.plot(sub.thr_mean, sub.fiv_latency_mean, linestyle="--", color=color,
                label=f"p50 {label}")
        ax.plot(sub.thr_mean, sub.nin_latency_mean, linestyle="-", color=color,
                label=f"p99 {label}")
        ax.fill_between(sub.thr_mean, sub.fiv_latency_mean, sub.nin_latency_mean,
                        color=color, alpha=0.18)
    ax.set_xlabel("Throughput [Mbit/s]")
    ax.set_ylabel(ylabel)
    # Shared x/y-limits with ns-3 4.2.2/4.2.2_e2e. x was previously a flat
    # 2500 (MATLAB's own max is ~2414) but ns-3's real max throughput
    # reaches ~2869, clipping its highest-throughput curve; widened to the
    # round 3000 (rather than a tight 2900) so the default tick locator's
    # 3000 gridline actually falls inside the visible range instead of
    # being silently clipped off, on both sides.
    ax.set_xlim(0, XLIM_10293865_TOP)
    ax.set_ylim(0, YLIM_10293865_TOP)
    _h, _l = ax.get_legend_handles_labels()
    _legend_strip(_h, _l, save_fn, name, ncol=3, height=0.44)
    fig.tight_layout()
    save_fn(fig, name)


def plot_10293865_4a(df, name, save_fn, *, mid_percentile_col=None,
                      value_fmt="{v:.1f}", axis_label_fontsize: float | None = None,
                      ylabel="End-to-end delay [ms]",
                      label_include_err=False):
    """Latency Scenario #4A stacked bars (SL / STR:2 / STR:4 × 3 loads).

    ``mid_percentile_col``, if given, names a column (e.g. a p95 mean) whose
    values insert a third visible stack tier between p50 and p99 — used by
    the ns-3 4.2.4 caller, which tracks p95 as well; MATLAB/ieee-plot-test
    only has p50/p99, so this defaults to a plain two-tier stack.
    ``ylabel`` defaults to MATLAB's true measured quantity — Joanna's
    thesis measured end-to-end delay, not channel-access delay. Both ns-3
    callers (4.2.4 non-e2e, 4.2.4_e2e) already pass their own explicit
    overrides ("Channel access delay: ..." / "End-to-end delay: ...")
    matching what they actually measure, so this default only affects
    MATLAB, which previously (incorrectly) inherited the channel-access
    wording. ``value_fmt``/``axis_label_fontsize`` default to the MATLAB
    values; the ns-3 callers pass their own pre-existing values so
    migrating them to this shared function doesn't change their look.
    """
    import matplotlib.ticker as _mticker
    mode_colors = {1: V_PURPLE, 2: V_BLUE_3, 4: V_TEAL_GREEN_3}
    df = df[df.transFormat == 1]
    thr_to_x = {100: 0, 1000: 1, 2500: 2}
    series = [
        ("SL",    dict(isMLO=0),                              mode_colors[1], -1),
        ("STR:2", dict(isMLO=1, allChannelsShared=0),         mode_colors[2],  0),
        ("STR:4", dict(isMLO=1, allChannelsShared=1),         mode_colors[4],  1),
    ]
    fig, ax = plt.subplots(figsize=(3.15, 2.39))
    width = 0.22
    for label, filt, color, offset in series:
        mask = np.logical_and.reduce([df[k] == v for k, v in filt.items()])
        sub = df[mask].copy()
        sub["x"] = sub.expectedThr.map(thr_to_x)
        sub = sub.sort_values("x")
        xpos = sub.x.to_numpy() + offset * width
        p50  = np.maximum(sub.fiv_latency_mean.to_numpy(), 1e-3)
        p99  = np.maximum(sub.nin_latency_mean.to_numpy(), 1e-3)
        ax.bar(xpos, p50, width=width, color=color, edgecolor="black",
               linewidth=0.4, label=label, zorder=3)
        if mid_percentile_col is not None:
            mid = np.maximum(sub[mid_percentile_col].to_numpy(), p50)
            d_mid = np.maximum(0.0, mid - p50)
            d99 = np.maximum(0.0, p99 - mid)
            ax.bar(xpos, d_mid, width=width, bottom=p50, color=color, alpha=0.65,
                   edgecolor="black", linewidth=0.7, zorder=3)
            ax.bar(xpos, d99, width=width, bottom=p50 + d_mid, color=color,
                   alpha=0.35, edgecolor="black", linewidth=0.7, zorder=3)
        else:
            d99 = np.maximum(0.0, p99 - p50)
            ax.bar(xpos, d99, width=width, bottom=p50, color=color, alpha=0.35,
                   edgecolor="black", linewidth=0.7, zorder=3)
        for xi, p99v, err in zip(xpos, p99, sub.nin_latency_std.to_numpy()):
            ax.errorbar(xi, p99v, yerr=err, fmt="none", color="black",
                        capsize=3, linewidth=1.0, zorder=5)
    ax.set_yscale("log")
    # Shared log-scale y-range with ns-3 4.2.4 (0.05 .. 50 ms).
    ax.set_ylim(YLIM_10293865_4A_BOTTOM, YLIM_10293865_4A_TOP)
    ax.yaxis.set_major_formatter(_mticker.FuncFormatter(lambda v, _: f"{v:g} ms"))
    ax.yaxis.set_minor_formatter(_mticker.NullFormatter())
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["0.1", "1", "2.5"])
    xy_kw = {} if axis_label_fontsize is None else {"fontsize": axis_label_fontsize}
    ax.set_xlabel("Total traffic load [Gbit/s]", **xy_kw)
    ax.set_ylabel(ylabel, **xy_kw)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", frameon=True)
    fig.tight_layout()
    save_fn(fig, name)


def plot_10293865_5(df, name, save_fn, *,
                     axis_label_fontsize: float | None = None,
                     ylabel="End-to-end delay [ms]", mode_labels=None):
    """Latency Scenario #4B (5-mode stacked bars, viridis palette).

    ``ylabel`` defaults to MATLAB's true measured quantity — Joanna's
    thesis measured end-to-end delay, not channel-access delay. The ns-3
    4.2.5 (non-e2e) caller passes its own "Channel access delay [ms]"
    override since its data genuinely is channel-access delay, a real
    difference from what MATLAB plots, not a style choice. ``mode_labels``
    defaults to the MATLAB/ieee-plot-test values; the ns-3 4.2.5_e2e caller
    passes its own pre-existing values so migrating it to this shared
    function doesn't change its look.
    """
    base_colors = {
        "SLO":    V_PURPLE, "STR2":   V_BLUE_5,  "EMLSR2": V_AQUA,
        "STR1P1": V_GREEN,  "STR5":   V_YELLOW,
    }
    light_colors = LIGHT_5
    thr_to_x = {100: 0, 1000: 1, 2500: 2}
    series = [
        ("SLO",    dict(isSTR=0, allChannelsShared=1)),
        ("STR2",   dict(isSTR=1, allChannelsShared=0, isNew=0)),
        ("EMLSR2", dict(isSTR=0, allChannelsShared=0)),
        ("STR1P1", dict(isSTR=1, allChannelsShared=0, isNew=1)),
        ("STR5",   dict(isSTR=1, allChannelsShared=1)),
    ]
    if mode_labels is None:
        mode_labels = {"SLO": "SLO", "STR2": "MLO-STR:2", "EMLSR2": "MLO-EMLSR:2",
                       "STR1P1": "MLO-STR:1+1", "STR5": "MLO-STR:5"}
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    n_modes = len(series)
    bar_w = 0.15
    total_w = bar_w * n_modes
    offsets = np.linspace(-total_w / 2 + bar_w / 2, total_w / 2 - bar_w / 2, n_modes)
    for i, (mode, filt) in enumerate(series):
        mask = np.logical_and.reduce([df[k] == v for k, v in filt.items()])
        sub = df[mask].copy()
        sub["x"] = sub.expectedThr.map(thr_to_x)
        sub = sub.sort_values("x")
        pos = sub.x.to_numpy() + offsets[i]
        p50 = sub.fiv_latency_mean.to_numpy()
        p99 = sub.nin_latency_mean.to_numpy()
        upper = np.maximum(p99 - p50, 0.0)
        label = mode_labels[mode]
        ax.bar(pos, p50, width=bar_w, color=base_colors[mode], edgecolor="black",
               linewidth=0.6, label=f"p50 {label}", zorder=3)
        ax.bar(pos, upper, width=bar_w, bottom=p50, color=light_colors[mode],
               edgecolor="black", linewidth=0.6, label=f"p99 {label}", zorder=3)
        ax.errorbar(pos, p99, yerr=sub.nin_latency_std.to_numpy(), fmt="none",
                    color="black", capsize=3, capthick=1.0, elinewidth=1.0, zorder=4)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["100", "1000", "2500"])
    xy_kw = {} if axis_label_fontsize is None else {"fontsize": axis_label_fontsize}
    ax.set_xlabel("Total traffic load [Mbit/s]", **xy_kw)
    ax.set_ylabel(ylabel, **xy_kw)
    handles, labels = ax.get_legend_handles_labels()
    order = []
    for mode, _ in series:
        label = mode_labels[mode]
        for prefix in ("p50", "p99"):
            for j, lbl in enumerate(labels):
                if lbl == f"{prefix} {label}":
                    order.append(j)
                    break
    _legend_strip([handles[j] for j in order], [labels[j] for j in order],
                  save_fn, name, ncol=3, height=0.62)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    # Shared y-limit with ns-3 4.2.5 (0..20 ms covers both data ranges).
    ax.set_ylim(0, YLIM_10293865_5_TOP)
    fig.tight_layout()
    save_fn(fig, name)


def plot_summary_bars(save_fn):
    """Figs 4.18–4.21 — hardcoded scalar summary bar charts.
    Emits four files: thrGain, latencyReduction_contentionfree,
    latencyIncrease_contention, fairness_index_plot."""
    C_STR, C_TEAL = V_PURPLE, V_AQUA

    def _less_is_better(ax):
        ax.annotate("less is better ↓", xy=(0.01, 0.98), xycoords="axes fraction",
                    ha="left", va="top", fontstyle="italic",
                    color="#555555",
                    bbox=dict(boxstyle="round,pad=0.3", fc="white",
                             ec="#bbbbbb", lw=0.6))

    # Fig 4.18: throughput gain
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    labels = ["Throughput\nScenario 1", "Throughput\nScenario 3"]
    vals = [-0.38, 1707.99]
    xs = np.arange(len(vals))
    ax.bar(xs, vals, color=C_STR, width=0.55, edgecolor="black", linewidth=0.6)
    ymax = max(vals) if max(vals) > 0 else 1.0
    for x, v in zip(xs, vals):
        ax.text(x, v + ymax * 0.02, f"{v:.2f}%", ha="center")
    ax.axhline(0, color="black", linewidth=0.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlabel("(a) MLO-STR")
    ax.set_ylabel("Throughput gain [%]")
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    ax.set_ylim(min(0, min(vals) * 1.18), ymax * 1.28)
    fig.tight_layout()
    save_fn(fig, "thrGain")

    # Fig 4.19: latency reduction (contention-free)
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    labels = ["Latency\nScenario 1", "Latency\nScenario 2", "Latency\nScenario 3"]
    vals = [96.76, 94.58, 80.00]
    xs = np.arange(len(vals))
    ax.bar(xs, vals, color=[C_TEAL] * len(vals), width=0.55,
           edgecolor="black", linewidth=0.6)
    span = max(vals) - min(vals) or 1.0
    for x, v in zip(xs, vals):
        ax.text(x, v + span * 0.02, f"{v:+.2f}%", ha="center", va="bottom")
    ax.axhline(0, color="black", linewidth=0.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlabel("Scenarios")
    ax.set_ylabel("Latency change [%]")
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    ax.set_ylim(0, max(vals) * 1.18)
    _less_is_better(ax)
    fig.tight_layout()
    save_fn(fig, "latencyReduction_contentionfree")

    # Fig 4.20: latency change (contention)
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    labels = ["Latency Scenario 4", "Latency Scenario 5\n(MLO-EMLSR)",
              "Latency Scenario 5\n(MLO-STR1+1)", "Latency Scenario 6"]
    vals = [66.12, 66.16, -54.61, 3721.97]
    colors = [C_STR if v >= 0 else C_TEAL for v in vals]
    xs = np.arange(len(vals))
    ax.bar(xs, vals, color=colors, width=0.55, edgecolor="black", linewidth=0.6)
    span = max(vals) - min(vals) or 1.0
    for x, v in zip(xs, vals):
        offset = span * 0.02
        ax.text(x, v + (offset if v >= 0 else -offset), f"{v:+.2f}%", ha="center",
                va="bottom" if v >= 0 else "top")
    ax.axhline(0, color="black", linewidth=0.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlabel("Scenarios")
    ax.set_ylabel("Latency change [%]")
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    vmin, vmax = min(min(vals), 0.0), max(max(vals), 0.0)
    pad = max(span, abs(vmax - vmin)) * 0.18
    ax.set_ylim(vmin - pad, vmax + pad)
    _less_is_better(ax)
    fig.tight_layout()
    save_fn(fig, "latencyIncrease_contention")

    # Fig 4.21: fairness index
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    labels = ["Throughput\nScenario 3 (EMLSR)", "Throughput\nScenario 3 (STR)",
              "MLO and Legacy\nStations (EMLSR)", "MLO and Legacy\nStations (STR)"]
    vals = [0.7640, 0.4358, 0.126822, 0.133179]
    colors = [C_STR, C_STR, C_TEAL, C_TEAL]
    xs = np.arange(len(vals))
    ax.bar(xs, vals, color=colors, width=0.55, edgecolor="black", linewidth=0.6)
    for x, v in zip(xs, vals):
        ax.text(x, v + 0.015, f"{v:.4f}", ha="center")
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlabel("Scenarios")
    ax.set_ylabel("Jain's Fairness Index")
    ax.set_ylim(0, 1.0)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save_fn(fig, "fairness_index_plot")


# ---------------------------------------------------------------------------
# `numpy` is used above — import lazily so plain imports of this module
# don't pull it in unnecessarily.
# ---------------------------------------------------------------------------
import numpy as np  # noqa: E402
