import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import matplotlib.axes as _mpl_axes
_ORIG_FILL_BETWEEN = _mpl_axes.Axes.fill_between
import thesis_style  # noqa: F401
_mpl_axes.Axes.fill_between = _ORIG_FILL_BETWEEN
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
BWS = jp.VR_BW_TABLE
MCS_MAX = jp.VR_MCS_MAX

def plot_vr_step(df, name):
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    for mi, mode in ((2, "SLO"), (1, "MLO")):
        s = df[df.modeIdx == mi].sort_values("mcs")
        x = s.mcs.to_numpy(dtype=float)
        y = s.minBw.to_numpy(dtype=float)
        ok = ~np.isnan(y)
        if not ok.any():
            continue
        c = jp.VR_MODE_COLORS[mode]
        ax.fill_between(x[ok], y[ok], max(BWS) * 1.15, color=c, alpha=0.18,
                        linewidth=0.0, zorder=2)
        ax.plot(x[ok], y[ok], color=c, linewidth=1.2, marker="o",
                markersize=3.9, label=mode, zorder=3)
    ax.set_xlim(MCS_MAX + 0.5, -0.5)
    ax.set_xticks(range(MCS_MAX + 1))
    ax.set_xlabel("MCS")
    ax.set_yscale("log")
    ax.set_yticks(BWS)
    ax.set_yticklabels([f"{b} MHz" for b in BWS])
    ax.set_ylim(min(BWS) * 0.85, max(BWS) * 1.15)
    ax.set_ylabel("Channel bandwidth")
    ax.grid(True, which="both", linestyle="--", alpha=0.35)
    handles = [Line2D([0], [0], color=jp.VR_MODE_COLORS[m], linewidth=1.2,
                      marker="o", markersize=3.9, label=m) for m in ("SLO", "MLO")]
    ax.legend(handles=handles, loc="lower right", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

NAMES = {("MLO", 1): "VR_Downlink", ("MLO", 2): "VR_Uplink",
         ("NS3", 1): "4_17_a",      ("NS3", 2): "4_17_b"}
for tag in ("MLO", "NS3"):
    df = pd.read_csv(os.path.join(CSV, f"{tag}_VRstep_resim.csv"))
    for di in (1, 2):
        plot_vr_step(df[df.dirIdx == di], NAMES[(tag, di)])
