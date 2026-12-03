import sys, os, shutil
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
os.makedirs(OUT, exist_ok=True)
df = pd.read_csv(os.path.join(CSV, "MLO_10706765_resim.csv"))

for occ1, codes in ((0.0, [1, 2, 3, 4]), (0.1, [1, 6, 7, 8])):
    tmp = os.path.join(OUT, "tmp706")
    os.makedirs(tmp, exist_ok=True)

    def save(fig, name, _d=tmp):
        fig.tight_layout()
        fig.savefig(os.path.join(_d, f"{name}.pdf"))
        fig.savefig(os.path.join(_d, f"{name}.png"), dpi=150)
        plt.close(fig)

    jp.plot_10706765(df[(df.occ1 == occ1) & df.expOcc.isin(codes)], "1076765", save)
    for t in (0, 3):
        for ext in ("pdf", "png"):
            n = f"1076765_{occ1}_TXOP_{t}.{ext}"
            shutil.copy(os.path.join(tmp, n), os.path.join(OUT, n))
            print("[OK]", n)
    shutil.rmtree(tmp)
