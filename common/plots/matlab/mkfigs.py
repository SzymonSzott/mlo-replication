import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
os.makedirs(OUT, exist_ok=True)

def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

def load(n):
    return pd.read_csv(os.path.join(CSV, n))

which = sys.argv[1:] or ["10475771", "10706765"]

if "10475771" in which:
    jp.plot_10475771(load("MLO_10475771_resim.csv"), "10475771", save)
if "10706765" in which:
    jp.plot_10706765(load("MLO_10706765_resim.csv"), "1076765", save)
if "9855457" in which:
    jp.plot_9855457(load("MLO_9855457_resim.csv"), "9855457", save)
