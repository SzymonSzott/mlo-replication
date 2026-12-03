import sys, os, shutil
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
jp.YLIM_10475771_TOP = 80.0

def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

jp.plot_10475771(pd.read_csv(os.path.join(CSV, "MLO_10475771_resim.csv")), "10475771", save)
jp.plot_10475771(pd.read_csv(os.path.join(CSV, "NS3_10475771_resim.csv")), "4_2_1", save)
for bw in (80, 160):
    for ext in ("pdf", "png"):
        shutil.move(os.path.join(OUT, f"4_2_1_{bw}.{ext}"),
                    os.path.join(OUT, f"4_2_1_{bw}_e2e.{ext}"))
print("renamed ns-3 outputs")
