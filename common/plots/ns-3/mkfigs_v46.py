"""Regenerate every ns-3 figure of the paper from the ns-3.46.1 campaign.

Input : C:\\Repo\\replication-notes\\v46csv\\<scenario>.csv  (one row per run)
Output: C:\\Repo\\replication-notes\\figs-v46\\<figure>.pdf  (+ .png for review)
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

SRC = r"C:\Repo\replication-notes\v46csv"
OUT = r"C:\Repo\replication-notes\figs-v46"
os.makedirs(OUT, exist_ok=True)

V = ["#440154", "#31688e", "#21918c", "#35b779", "#fde725"]

plt.rcParams.update({
    "font.size": 8,
    "axes.labelsize": 9,
    "axes.titlesize": 9,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "legend.fontsize": 7.5,
    "lines.linewidth": 1.0,
    "lines.markersize": 4.0,
    "axes.grid": True,
    "grid.linestyle": "--",
    "grid.color": "#cccccc",
    "grid.alpha": 0.8,
    "axes.axisbelow": True,
    "legend.framealpha": 0.9,
    "figure.autolayout": True,
    "pdf.fonttype": 42,
})


def load(name):
    return pd.read_csv(os.path.join(SRC, name + ".csv"))


def save(fig, name):
    fig.savefig(os.path.join(OUT, name + ".pdf"), format="pdf")
    fig.savefig(os.path.join(OUT, name + ".png"), format="png", dpi=110)
    plt.close(fig)
    print("wrote", name)


def agg(df, keys, col, nmax=None):
    """Mean and standard error per group, using at most nmax runs per group."""
    if nmax is not None:
        df = df.sort_values("RngRun").groupby(keys, as_index=False).head(nmax)
    g = df.groupby(keys)[col]
    return pd.DataFrame({"mean": g.mean(),
                         "sem": g.std(ddof=1) / np.sqrt(g.count()),
                         "n": g.count()})


def plural(n):
    return "s" if n > 1 else ""


# ---------------------------------------------------------------- Figure 4
def fig_4_1_2():
    d = load("4_1_2_2")
    col = "MacRx throughput (STA received bits / simTime)"
    order = [("SLO", 1), ("EMLSR", 2), ("STR", 2), ("EMLSR", 3), ("STR", 3)]
    a = agg(d, ["mloMode", "numLinks"], col)
    vals = [a.loc[k, "mean"] for k in order]
    base = vals[0]
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    x = np.arange(len(order))
    ax.bar(x, vals, width=0.72, color=V[0], edgecolor="black", linewidth=0.8)
    for i, v in enumerate(vals):
        if i:
            ax.text(i, v + 45, "(%+.0f%%)" % ((v - base) / base * 100),
                    ha="center", color="#808080", fontsize=6)
    ax.set_xticks(x)
    ax.set_xticklabels(["%s\n%d link%s" % (m, n, plural(n)) for m, n in order])
    ax.set_xlabel("MLO Configuration")
    ax.set_ylabel("Throughput [Mbit/s]")
    ax.set_ylim(0, 2800)
    ax.grid(axis="x", visible=False)
    save(fig, "4_1_2_2_macrx")


# ---------------------------------------------------------------- Figure 6
def fig_4_1_3():
    d = load("4_1_3")
    d["BSS A"] = d["MacRx BSS0 (SLO  ch42)"]
    d["BSS C"] = d["MacRx BSS1 (SLO  ch106)"]
    d["BSS B"] = d["MacRx BSS2 (EMLSR ch42+ch106)"].fillna(
        d["MacRx BSS2 (STR ch42+ch106)"])
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    modes = ["EMLSR", "STR"]
    w = 0.22
    for j, bss in enumerate(["BSS A", "BSS B", "BSS C"]):
        a = agg(d, ["mloMode"], bss)
        m = [a.loc[k, "mean"] for k in modes]
        e = [a.loc[k, "sem"] for k in modes]
        xs = np.arange(len(modes)) + (j - 1) * w
        ax.bar(xs, m, width=w, yerr=e, capsize=3, color=V[j],
               edgecolor="black", linewidth=0.8, label=bss,
               error_kw={"elinewidth": 1})
    ax.set_xticks(np.arange(len(modes)))
    ax.set_xticklabels(modes, fontweight="bold")
    ax.set_xlabel("BSS B Mode")
    ax.set_ylabel("Throughput [Mbit/s]")
    ax.set_ylim(0, 1200)
    ax.set_yticks(np.arange(0, 1201, 200))
    ax.grid(axis="x", visible=False)
    ax.legend(title="BSS Configuration", ncol=3, loc="upper center")
    save(fig, "4_1_3")


# ---------------------------------------------------------------- Figure 7
def fig_4_1_4():
    d = load("4_1_4")
    d["val"] = np.where(d["direction"] == "DL",
                        d["MainBSS DL MacRx"], d["MainBSS UL MacRx"])
    modes = [("SLO", "Legacy", V[0]), ("EMLSR", "EMLSR", V[2]), ("STR", "STR", V[4])]
    loads = sorted(d["nObss"].unique())
    a = agg(d, ["mloMode", "direction", "nObss"], "val")
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    x = np.arange(len(loads))
    w = 0.14
    k = 0
    handles = []
    for mode, lab, c in modes:
        for dirn in ["DL", "UL"]:
            m = [a.loc[(mode, dirn, n), "mean"] for n in loads]
            e = [a.loc[(mode, dirn, n), "sem"] for n in loads]
            hatch = "//" if dirn == "UL" else None
            ax.bar(x + (k - 2.5) * w, m, width=w, yerr=e, capsize=2, color=c,
                   edgecolor="black", linewidth=0.6, hatch=hatch,
                   error_kw={"elinewidth": 0.9})
            handles.append(Patch(facecolor=c, edgecolor="black", hatch=hatch,
                                 label="%s %s" % (lab, dirn)))
            k += 1
    ax.set_xticks(x)
    ax.set_xticklabels(["%.1f" % (n / 10) for n in loads])
    ax.set_xlabel("OBSS network load")
    ax.set_ylabel("Throughput [Mbit/s]")
    ax.set_ylim(0, 2500)
    ax.set_yticks(np.arange(0, 2501, 500))
    ax.grid(axis="x", visible=False)
    ax.legend(handles=handles, title="Mode / Direction", ncol=2,
              loc="upper right", fontsize=5.5, title_fontsize=6,
              handlelength=1.2, handletextpad=0.4,
              columnspacing=0.8, labelspacing=0.3, borderpad=0.3)
    save(fig, "4_1_4")


# -------------------------------------------------------------- Figures 8-9
def fig_4_1_5():
    d = load("4_1_5")
    occ = [0, 10, 40, 70]
    a = agg(d, ["nMpdus", "txopLimitMs", "ch2OccPct", "ch1OccPct"], "MainBSS DL MacRx")
    for c1, ctag in [(0, "c00"), (10, "c10")]:
        for tx in [0, 3]:
            fig, ax = plt.subplots(figsize=(3.15, 2.73))
            for j, nm in enumerate([64, 512, 1024]):
                xs, ys = [], []
                for o in occ:
                    key = (nm, tx, o, c1)
                    if key in a.index:
                        xs.append(o / 100)
                        ys.append(a.loc[key, "mean"])
                ax.plot(xs, ys, linestyle="--", marker=["o", "s", "^"][j],
                        color=V[j], markersize=4.2,
                        label="%d MPDUs" % nm)
            ax.set_xticks([o / 100 for o in occ])
            ax.set_xlabel("Channel occupancy [second link]")
            ax.set_ylabel("Throughput [Mbit/s]")
            ax.set_ylim(350, 2200)
            ax.legend()
            save(fig, "4_1_5_%s_txop%d" % (ctag, tx))


# ------------------------------------------------------------ Figures 10-11
def fig_4_2_1():
    d = load("4_2_1")
    loads = [0.2, 0.4, 0.6, 0.8, 1.0]
    a = agg(d, ["channelWidth", "numLinks", "nStas", "normalizedLoad"], "Mean DL Latency")
    cols = {1: "#440154", 2: "#21918c"}
    marks = {1: "o", 4: "s", 10: "^"}
    for cw in [80, 160]:
        fig, ax = plt.subplots(figsize=(3.15, 2.41))
        for nl in [1, 2]:
            for ns in [1, 4, 10]:
                ys = [a.loc[(cw, nl, ns, L), "mean"] for L in loads]
                ax.plot(loads, ys, marker=marks[ns], color=cols[nl],
                        markersize=3.2, linewidth=1.0,
                        label="%d link, %d user%s" % (nl, ns, plural(ns)))
        ax.set_xlabel("Normalized traffic load")
        ax.set_ylabel("End-to-end delay [ms]")
        ax.set_xticks(loads)
        ax.set_ylim(0, 80)
        ax.set_yticks(np.arange(0, 81, 20))
        ax.legend(title="Scenario", loc="upper left")
        save(fig, "4_2_1_%d_e2e" % cw)


# --------------------------------------------------------------- Figure 12
def fig_4_2_2():
    d = load("4_2_2")
    series = [(1, "SLO", V[0]), (2, "MLO-STR, 2 links", V[1]), (4, "MLO-STR, 4 links", V[2])]
    fig, ax = plt.subplots(figsize=(3.15, 2.35))
    for nl, lab, c in series:
        g = d[d.numLinks == nl].groupby("offeredLoad")[
            ["Mean DL Throughput", "DL Latency p50", "DL Latency p99"]].mean()
        g = g.sort_values("Mean DL Throughput")
        # The sweep runs past the knee, where throughput stops growing and the
        # delay leaves the plot; keep only the part that fits on the axes.
        g = g[g["DL Latency p99"] <= 10.0]
        thr = np.r_[0.0, g["Mean DL Throughput"].values]
        p50 = np.r_[0.0, g["DL Latency p50"].values]
        p99 = np.r_[0.0, g["DL Latency p99"].values]
        ax.fill_between(thr, p50, p99, color=c, alpha=0.18)
        ax.plot(thr, p50, linestyle="--", color=c, linewidth=1.0, label="p50 %s" % lab)
        ax.plot(thr, p99, linestyle="-", color=c, linewidth=1.2, label="p99 %s" % lab)
    ax.set_xlabel("Throughput [Mbit/s]")
    ax.set_ylabel("End-to-end delay [ms]")
    ax.set_xlim(0, 3000)
    ax.set_ylim(0, 10)
    save(fig, "4_2_2_e2e_p50_p99_vs_throughput")


# --------------------------------------------------------------- Figure 13
def fig_4_2_3():
    d = load("4_2_3")
    base = load("4_1_2_2")
    bcol = "MacRx throughput (STA received bits / simTime)"
    b = base.groupby(["mloMode", "numLinks"])[bcol].mean()
    cfgs = [(1, False, "SL 1 link", ("SLO", 1), V[0]),
            (2, True, "EMLSR 2 links", ("EMLSR", 2), V[1]),
            (2, False, "STR 2 links", ("STR", 2), V[2]),
            (3, True, "EMLSR 3 links", ("EMLSR", 3), V[3]),
            (3, False, "STR 3 links", ("STR", 3), V[4])]
    rhos = [0.1, 0.3, 0.5, 0.7, 0.9]
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    w = 0.16
    for i, (nl, em, lab, bkey, c) in enumerate(cfgs):
        sub = d[(d.numLinks == nl) & (d.emlsr == em)]
        g = sub.groupby("offeredLoad")[["Mean DL Latency", "DL Latency p99"]].mean()
        sat = b.loc[bkey]
        avg, p99 = [], []
        for r in rhos:
            # the sweep is on a 100 Mbit/s grid; take the largest load that
            # stays at or below the requested fraction of the baseline
            below = [x for x in g.index if x <= r * sat]
            L = max(below) if below else min(g.index)
            avg.append(g.loc[L, "Mean DL Latency"])
            p99.append(g.loc[L, "DL Latency p99"])
        xs = np.arange(len(rhos)) + (i - 2) * w
        ax.bar(xs, p99, width=w, color=c, edgecolor="black", linewidth=0.7,
               label="p99 %s" % lab)
        ax.hlines(avg, xs - w / 2, xs + w / 2, color="black", linewidth=1.4)
    ax.set_xticks(np.arange(len(rhos)))
    ax.set_xticklabels([str(r) for r in rhos])
    ax.set_xlabel("Normalized traffic load")
    ax.set_ylabel("End-to-end delay [ms]")
    ax.set_ylim(0, 6)
    ax.grid(axis="x", visible=False)
    save(fig, "4_2_3_e2e")


# --------------------------------------------------------------- Figure 15
def fig_4_2_4():
    d = load("4_2_4")
    loads = [100, 1000, 2500]
    series = [(1, "SL", V[0]), (2, "STR:2", V[1]), (4, "STR:4", V[2])]
    a50 = agg(d, ["numLinks", "offeredLoad"], "DL Latency p50")
    a99 = agg(d, ["numLinks", "offeredLoad"], "DL Latency p99")
    fig, ax = plt.subplots(figsize=(3.15, 2.39))
    w = 0.26
    for i, (nl, lab, c) in enumerate(series):
        xs = np.arange(len(loads)) + (i - 1) * w
        p50 = [a50.loc[(nl, L), "mean"] for L in loads]
        p99 = [a99.loc[(nl, L), "mean"] for L in loads]
        e50 = [a50.loc[(nl, L), "sem"] for L in loads]
        ax.bar(xs, p99, width=w, color=c, alpha=0.35, edgecolor="black", linewidth=0.7)
        ax.bar(xs, p50, width=w, color=c, edgecolor="black", linewidth=0.7,
               yerr=e50, capsize=3, label=lab, error_kw={"elinewidth": 1})
    ax.set_yscale("log")
    ax.set_xticks(np.arange(len(loads)))
    ax.set_xticklabels(["%g" % (L / 1000) for L in loads])
    ax.set_xlabel("Total traffic load [Gbit/s]")
    ax.set_ylabel("End-to-end delay [ms]")
    ax.set_yticks([0.1, 1, 10])
    ax.set_yticklabels(["0.1 ms", "1 ms", "10 ms"])
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left")
    save(fig, "4_2_4_e2e_bars")


# --------------------------------------------------------------- Figure 17
def fig_4_2_5():
    d = load("4_2_5")
    loads = [100, 1000, 2500]
    series = [("SLO", "SLO", V[0], "#9a7fb5"),
              ("STR2", "MLO-STR:2", V[1], "#8fa9c4"),
              ("EMLSR2", "MLO-EMLSR:2", V[2], "#8ec9c5"),
              ("STR1P1", "MLO-STR:1+1", V[3], "#9ddbb8"),
              ("STR5", "MLO-STR:5", V[4], "#fef3a0")]
    a50 = agg(d, ["strMode", "offeredLoad"], "DL Latency p50")
    a99 = agg(d, ["strMode", "offeredLoad"], "DL Latency p99")
    fig, ax = plt.subplots(figsize=(3.15, 2.05))
    w = 0.16
    handles = []
    for i, (m, lab, cd, cl) in enumerate(series):
        xs = np.arange(len(loads)) + (i - 2) * w
        p50 = [a50.loc[(m, L), "mean"] for L in loads]
        p99 = [a99.loc[(m, L), "mean"] for L in loads]
        e99 = [a99.loc[(m, L), "sem"] for L in loads]
        ax.bar(xs, p99, width=w, color=cl, edgecolor="black", linewidth=0.6,
               yerr=e99, capsize=3, error_kw={"elinewidth": 1})
        ax.bar(xs, p50, width=w, color=cd, edgecolor="black", linewidth=0.6)
        handles += [Patch(facecolor=cd, edgecolor="black", label="p50 %s" % lab),
                    Patch(facecolor=cl, edgecolor="black", label="p99 %s" % lab)]
    ax.set_xticks(np.arange(len(loads)))
    ax.set_xticklabels([str(L) for L in loads])
    ax.set_xlabel("Total traffic load [Mbit/s]")
    ax.set_ylabel("End-to-end delay [ms]")
    ax.set_ylim(0, 20)
    ax.grid(axis="x", visible=False)
    save(fig, "4_2_5_e2e")


# ------------------------------------------------------------ Figures 19-20
def fig_4_2_6():
    d = load("4_2_6")
    panels = [("sym10", 1, 1), ("sym40", 4, 4), ("sym70", 7, 7),
              ("asym10_40", 1, 4), ("asym10_70", 1, 7), ("asym40_70", 4, 7)]
    fr = [0.2, 0.4, 0.6, 0.8]
    for tag, n1, n2 in panels:
        fig, ax = plt.subplots(figsize=(3.15, 2.58))
        w = 0.34
        for i, (nl, lab, c, cl) in enumerate(
                [(1, "SLO", V[0], "#b9a7c7"), (2, "MLO-STR", V[2], "#a9d6d3")]):
            sub = d[(d.numLinks == nl) &
                    (d.numObssStas1 == n1) &
                    (d.numObssStas2 == (0 if nl == 1 else n2))]
            base = 1116.3 if nl == 1 else 2230.4
            g = sub.groupby("offeredLoad")[["Mean DL Latency", "DL Latency p95"]].mean()
            keys = [int(f * base + 0.5) for f in fr]
            have = [k for k, L in enumerate(keys) if L in g.index]
            if len(have) < len(fr):
                print("  %s: only %d of %d loads for %d link(s)"
                      % (tag, len(have), len(fr), nl))
            if not have:
                continue
            avg = [g.loc[keys[k], "Mean DL Latency"] for k in have]
            p95 = [g.loc[keys[k], "DL Latency p95"] for k in have]
            xs = np.array(have, dtype=float) + (i - 0.5) * w
            ax.bar(xs, p95, width=w, color=cl, edgecolor="none", zorder=1)
            ax.bar(xs, avg, width=w, color=c, edgecolor="none", zorder=2)
            ax.hlines(p95, xs - w / 2, xs + w / 2, color="black",
                      linewidth=1.1, linestyle="--", zorder=3)
            ax.hlines(avg, xs - w / 2, xs + w / 2, color="black",
                      linewidth=1.1, zorder=3)
        ax.set_yscale("log")
        ax.set_ylim(1e-1, 2000)
        ax.set_xticks(np.arange(len(fr)))
        ax.set_xticklabels([str(f) for f in fr])
        ax.set_xlabel("Normalized traffic load")
        ax.set_ylabel("End-to-end delay [ms]")
        ax.grid(axis="x", visible=False)
        h = [Patch(facecolor=V[0], label="SLO"), Patch(facecolor=V[2], label="MLO-STR"),
             Line2D([], [], color="black", label="Avg"),
             Line2D([], [], color="black", linestyle="--", label="95%-ile")]
        ax.legend(handles=h,
                  loc="upper left" if tag == "sym10" else "lower right")
        save(fig, "4_2_6_e2e_%s" % tag)


# ------------------------------------------------------------ Figures 21-23
def fig_4_3():
    d = load("4_3")
    d["pct"] = (d["legacyFraction"] * 100).round().astype(int)
    modes = [(True, "EMLSR", V[2]), (False, "STR", V[0])]
    pcts = sorted(d["pct"].unique())

    def series(col, emlsr):
        a = agg(d[d.emlsr == emlsr], ["pct"], col, nmax=10)
        return ([a.loc[p, "mean"] for p in pcts], [a.loc[p, "sem"] for p in pcts])

    fig, ax = plt.subplots(figsize=(3.15, 2.43))
    for em, lab, c in modes:
        m, e = series("AggThr_Total", em)
        ax.errorbar(pcts, m, yerr=e, marker="o", color=c, capsize=3, label=lab)
    ax.set_xlabel("Percentage of legacy devices")
    ax.set_ylabel("System throughput [Mbit/s]")
    ax.set_xticks(pcts)
    ax.set_ylim(0, 800)
    ax.legend(loc="upper left")
    save(fig, "4_3_agg_thr")

    for name, cm, cl, ylab, ylim in [
            ("4_3_agg_type", "AggThr_MLDs", "AggThr_Legacy",
             "Aggregated throughput [Mbit/s]", (0, 800)),
            ("4_3_avg_type", "AvgThr_MLDs", "AvgThr_Legacy",
             "Average throughput [Mbit/s]", (0, 105))]:
        fig, ax = plt.subplots(figsize=(3.15, 2.43))
        for em, lab, c in modes:
            m, e = series(cm, em)
            ax.errorbar(pcts, m, yerr=e, marker="o", color=c, capsize=3,
                        label="%s: MLD" % lab)
            m, e = series(cl, em)
            ax.errorbar(pcts, m, yerr=e, marker="o", color=c, capsize=3,
                        linestyle="--", label="%s: legacy" % lab)
        ax.set_xlabel("Percentage of legacy devices")
        ax.set_ylabel(ylab)
        ax.set_xticks(pcts)
        ax.set_ylim(*ylim)
        ax.legend(ncol=2, loc="upper left")
        save(fig, name)


# --------------------------------------------------------------- Figure 25
def fig_4_4():
    d = load("4_4")
    widths = [20, 40, 80, 160, 320]
    mcss = list(range(14))
    for tag, col, limit in [("a", "VR DL p75 lat", 5.0), ("b", "VR UL p90 lat", 2.0)]:
        a = agg(d, ["mode", "channelWidth", "mcs"], col)
        fig, ax = plt.subplots(figsize=(3.15, 2.11))
        for mode, lab, c in [("SLO", "SLO", V[0]), ("MLO", "MLO", V[2])]:
            xs, ys = [], []
            for m in mcss:
                ok = [w for w in widths
                      if (mode, w, m) in a.index and a.loc[(mode, w, m), "mean"] < limit]
                if ok:
                    xs.append(m)
                    ys.append(min(ok))
            ax.plot(xs, ys, marker="o", color=c, label=lab, markersize=3.0)
            if xs:
                ax.fill_between(xs, ys, 320, color=c, alpha=0.18)
        ax.set_yscale("log", base=2)
        ax.set_yticks(widths)
        ax.set_yticklabels(["%d MHz" % w for w in widths])
        ax.set_xticks(mcss)
        ax.set_xlim(13.5, -0.5)
        ax.set_xlabel("MCS")
        ax.set_ylabel("Channel bandwidth")
        ax.legend(loc="lower right")
        save(fig, "4_17_%s" % tag)


# ---------------------------------------------------------------- Table 5
def table_4_1_1():
    d = load("4_1_1")
    col = "MacRx throughput (STA received bits / simTime)"
    a = agg(d, ["numLinks", "channelWidth", "nMpdus"], col)
    print("\n=== Table 5: ns-3 achievable throughput [Mbit/s] ===")
    print(a.round(1).to_string())


if __name__ == "__main__":
    for f in [fig_4_1_2, fig_4_1_3, fig_4_1_4, fig_4_1_5, fig_4_2_1, fig_4_2_2,
              fig_4_2_3, fig_4_2_4, fig_4_2_5, fig_4_2_6, fig_4_3, fig_4_4]:
        f()
    table_4_1_1()
