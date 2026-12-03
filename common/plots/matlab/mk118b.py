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

jp.plot_10118829_I(pd.read_csv(os.path.join(CSV, "MLO_10118829_I_resim.csv")),
                   "10118829_I", save)
jp.plot_latency_bars(pd.read_csv(os.path.join(CSV, "MLO_10118829_I_fig4_resim.csv")),
                     "10118829_I_fig4", save)
