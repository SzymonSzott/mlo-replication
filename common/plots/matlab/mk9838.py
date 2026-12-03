import sys, os, shutil
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
jp.YLIM_9838765_TOP = {i: 2000.0 for i in range(1, 7)}

def save(fig, name):
    ax = fig.axes[0]
    ax.set_yscale("log")
    ax.set_ylim(0.1, 2000)
    ax.grid(True)
    ax.grid(axis="x", visible=False)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

jp.plot_9838765(pd.read_csv(os.path.join(CSV, "MLO_9838765_resim.csv")), "9838765", save)
jp.plot_9838765(pd.read_csv(os.path.join(CSV, "NS3_9838765_resim.csv")), "NS3TMP", save)

ren = {"[0.1, 0.1]": "sym10", "[0.4, 0.4]": "sym40", "[0.7, 0.7]": "sym70",
       "[0.1, 0.4]": "asym10_40", "[0.1, 0.7]": "asym10_70", "[0.4, 0.7]": "asym40_70"}
for lbl, suf in ren.items():
    for ext in ("pdf", "png"):
        shutil.move(os.path.join(OUT, f"NS3TMP_{lbl}.{ext}"),
                    os.path.join(OUT, f"4_2_6_e2e_{suf}.{ext}"))
print("renamed ns-3 outputs")
