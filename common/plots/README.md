# Plotting code

The code that draws the generated figures of the paper. Simulation output goes in, the
PDFs referenced by `access.tex` come out. Archived here because it was written outside
the simulation repositories and would otherwise be lost.

There are two generators, one per tool, sharing one style policy but not one code path.

| Panels | Generator | Was run on |
|---|---|---|
| MATLAB | `matlab/mk*.py` on `matlab/joanna_plots.py` | the MATLAB server, `~/mlo` and `~/mlo-pawel/scratch/_common` |
| ns-3 | `ns-3/mkfigs_v46.py` | a local checkout, reading `v46csv/` |

`matlab/mk1005.py` can also draw the ns-3 panels of Figures 21-23 through the same
`joanna_plots` functions, but those are not the ones in the paper: the published
`4_3_*.pdf` files come from `mkfigs_v46.py`.

## Style policy

Reviewer 1's first concern and Reviewer 3's first concern both reported unreadable figure
text. The cause was shared: every generator drew on a canvas 6 to 16 inches wide while the
two-column layout prints at 3.15 inches, so LaTeX shrank each figure by a different factor
and identical point sizes reached the page at 2 to 6 pt.

The fix applied to both generators was the same. Draw each figure at the width it is
printed at, keep its aspect ratio, and state font sizes in absolute points:

```
figure width   3.15 in   (3.44 in for the two VR panels)
font.size      8
axes.labelsize 9
legend.fontsize 7.5
lines.linewidth 1.0   (1.3 in mkfigs_v46)
lines.markersize 4.0
```

No `bbox_inches="tight"` on save, since it re-crops the canvas and undoes the width
control. Axis and legend wording was also aligned so each MATLAB panel matches the ns-3
panel beside it.

## `matlab/`

`joanna_plots.py` holds the plot functions, `plot_style.py` the shared rcParams, and
`thesis_style.py` is the shim the drivers import to install it. `_robust.py` and
`__init__.py` are helpers that come with the module.

Each `mk*.py` is a driver for one scenario: it sets the y-axis limits, reads aggregated
CSVs, and calls the plot functions. Outputs by driver:

| Driver | Writes |
|---|---|
| `mk1005.py` | `10050957_network`, `10050957_agg_dev`, `10050957_avperdev` (Figs. 21-23) |
| `mk118.py` | `4_1_3` |
| `mk118b.py` | `10118829_I_fig4` |
| `mk293.py` | `10293865_4a`, `10293865_5` |
| `mk421.py` | `10475771`, `4_2_1` |
| `mk706.py` | `1076765` |
| `mk9838.py` | `9838765` |
| `mk9855457.py` | `9855457` |
| `mkfigs.py` | `10475771`, `1076765`, `9855457` |
| `mkvr.py`, `mkvr2.py` | `4_17_a`, `4_17_b` |

The drivers read from `~/mlo/csv_out` and write to `~/mlo/fig_out`, both hardcoded, as are
the `sys.path` entries pointing at `~/mlo-pawel/scratch/_common`. Adjust those before
running, as with the simulation drivers elsewhere in this repository.

Input is aggregated, one row per parameter point, not the raw per-run data in the `data/`
folders. Figures 21-23 take two files per tool:

```
<TAG>_10050957_sum_resim.csv
  channelBandwidth,numSTA,isSTR,caseA,legacyPerc,thr_mean,thr_std

<TAG>_10050957_av_resim.csv
  channelBandwidth,numSTA,isSTR,caseA,legacyPerc,thrMLO_mean,thrMLO_std,thrLeg_mean,thrLeg_std
```

with `<TAG>` either `MLO` or `NS3`. `isSTR` is 1 for STR and 0 for EMLSR, `legacyPerc` runs
from 10 to 90, and the `_std` columns are the half-width of the 95% confidence interval,
as in `matlab-figure.csv` elsewhere in this repository. `thrMLO_mean` and `thrLeg_mean` are
per-device averages; `plot_agg_per_device` multiplies them by the device counts it derives
from `numSTA` and `legacyPerc`, so the aggregated curves are not read from file.

These aggregated files correspond to `matlab-figure-network.csv` and
`matlab-figure-per-device.csv` in the figure folders, which carry the same columns.

## `ns-3/`

`mkfigs_v46.py` regenerates every ns-3 figure from the ns-3.46.1 campaign. It reads one
CSV per scenario from a `v46csv/` directory, one row per run, with the columns the ns-3
drivers emit, and aggregates over `RngRun` itself. Both paths are hardcoded at the top of
the file.
