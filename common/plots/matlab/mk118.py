import sys, os, glob
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")

def save(fig, name):
    fig.axes[0].set_xlabel("BSS B Mode")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

jp.plot_10118829_III(pd.read_csv(os.path.join(CSV, "MLO_10118829_III_resim.csv")),
                     "10118829_III_symmetric", save)

rows = []
for mode, is_str in (("EMLSR", 0), ("STR", 1)):
    a = np.array([[float(x) for x in open(f).read().strip().split(",")]
                  for f in sorted(glob.glob(os.path.expanduser(
                      f"~/mlo-pawel/thr_runs_4_1_3/{mode}_rng*_result.csv")))])
    m = a.mean(axis=0)
    hw = 1.96 * a.std(axis=0, ddof=1) / np.sqrt(len(a))
    rows.append({"channelBandwidth": 80e6, "isSTR": is_str,
                 "thrObssI_mean": m[0], "thrObssI_std": hw[0],
                 "thrMLO_mean": m[2], "thrMLO_std": hw[2],
                 "thrObssII_mean": m[1], "thrObssII_std": hw[1]})
jp.plot_10118829_III(pd.DataFrame(rows), "4_1_3", save)
