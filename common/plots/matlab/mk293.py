import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import matplotlib.axes as _mpl_axes
_ORIG_FILL_BETWEEN = _mpl_axes.Axes.fill_between
import thesis_style  # noqa: F401
_mpl_axes.Axes.fill_between = _ORIG_FILL_BETWEEN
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

jp.plot_10293865(pd.read_csv(os.path.join(CSV, "MLO_10293865_resim.csv")), "10293865", save)
jp.plot_10293865_4a(pd.read_csv(os.path.join(CSV, "MLO_10293865_4a_resim.csv")), "10293865_4a", save)
jp.plot_10293865_5(pd.read_csv(os.path.join(CSV, "MLO_10293865_5_resim.csv")), "10293865_5", save)
