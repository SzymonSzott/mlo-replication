import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")

def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

DIRS = {1: "Downlink", 2: "Uplink"}
MODES = {1: "MLO", 2: "SLO"}
NAMES = {("MLO", 1): "VR_Downlink", ("MLO", 2): "VR_Uplink",
         ("NS3", 1): "4_17_a",      ("NS3", 2): "4_17_b"}

for tag in ("MLO", "NS3"):
    df = pd.read_csv(os.path.join(CSV, f"{tag}_VR_resim.csv"))
    for di, dname in DIRS.items():
        sub = df[df.dirIdx == di]
        bounds = {}
        for mi, mname in MODES.items():
            pts = sub[sub.modeIdx == mi].sort_values("bw")
            if len(pts):
                bounds[mname] = list(zip(pts.mcsMin.astype(int), pts.bw.astype(int)))
        jp.plot_vr(dname, NAMES[(tag, di)], save, boundaries=bounds)
