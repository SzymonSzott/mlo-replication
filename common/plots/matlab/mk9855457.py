import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import joanna_plots as jp

OUT = os.path.expanduser("~/mlo/fig_out")
os.makedirs(OUT, exist_ok=True)

def save(fig, name):
    for ext in ("pdf", "png"):
        p = os.path.join(OUT, f"{name}.{ext}")
        fig.savefig(p, format=ext, dpi=150)
        print("[OK]", p)

df = pd.read_csv(os.path.expanduser("~/mlo/MLO_9855457_resim.csv"))
jp.plot_9855457(df, "9855457", save)
