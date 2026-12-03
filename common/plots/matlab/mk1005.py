import sys, os
sys.path.insert(0, os.path.expanduser("~/mlo-pawel/scratch/_common"))
import thesis_style  # noqa: F401
import pandas as pd
import matplotlib.pyplot as plt
import joanna_plots as jp

CSV = os.path.expanduser("~/mlo/csv_out")
OUT = os.path.expanduser("~/mlo/fig_out")
jp.YLIM_10050957_NETWORK_TOP = 800.0
jp.YLIM_10050957_AGG_DEV_TOP = 800.0
jp.YLIM_10050957_AVG_DEV_TOP = 110.0

def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, f"{name}.pdf"))
    fig.savefig(os.path.join(OUT, f"{name}.png"), dpi=150)
    plt.close(fig)
    print("[OK]", name)

def rows(n):
    return pd.read_csv(os.path.join(CSV, n)).to_dict("records")

for tag, pre in (("MLO", "10050957"), ("NS3", "4_3")):
    av = rows(f"{tag}_10050957_av_resim.csv")
    su = rows(f"{tag}_10050957_sum_resim.csv")
    if tag == "MLO":
        jp.plot_agg_system_throughput(su, "10050957_network", save)
        jp.plot_agg_per_device(av, "10050957_agg_dev", save)
        jp.plot_avg_per_device(av, "10050957_avperdev", save)
    else:
        jp.plot_agg_system_throughput(su, "4_3_agg_thr", save)
        jp.plot_agg_per_device(av, "4_3_agg_type", save)
        jp.plot_avg_per_device(av, "4_3_avg_type", save)
