"""Figures 1 and 2. Run after 02_specification_curve.py (0.75) and 03_station_influence.py."""
from pathlib import Path
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = Path(__file__).resolve().parents[1]
BLUE, RED, GREY = "#3B6EA5", "#C2410C", "#7A7A7A"
SETS = [("all5", "All five stations"), ("drop1", "Without Bundaran HI (DKI1)"), ("drop2", "Without Kelapa Gading (DKI2)"),
        ("drop3", "Without Jagakarsa (DKI3)"), ("drop4", "Without Lubang Buaya (DKI4)"), ("drop5", "Without Kebon Jeruk (DKI5)")]

def fig1():
    R = pd.read_csv(ROOT/"results/specs_min75.csv")
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5), sharey=True)
    for ax, pair, title in zip(axes, ["2023-2024", "2024-2025"], ["2023 to 2024", "2024 to 2025"]):
        for i, (key, _) in enumerate(SETS):
            for kind, mk, off in [("mean", "o", -.17), ("max", "^", .17)]:
                v = np.sort(R[(R.pair == pair) & (R.stations == key) & (R.indicator == kind)].d_unh_pp.values)
                jit = np.linspace(-.1, .1, len(v))
                ax.scatter(v, i + off + jit, s=14, marker=mk, lw=.8, color=RED if key == "drop4" else BLUE,
                           facecolor="white" if kind == "max" else None, zorder=3)
        ax.axvline(0, color="black", lw=.8, zorder=1); ax.grid(axis="x", color="#E3E3E3", lw=.6); ax.set_axisbelow(True)
        ax.set_title(title); ax.margins(x=.06); ax.set_xlabel("Change in days above ISPU 100\n(percentage points)")
    axes[0].set_yticks(range(len(SETS)), [n for _, n in SETS]); axes[0].set_ylim(len(SETS)-.5, -.5)
    h = [plt.Line2D([], [], marker="o", ls="", color=GREY, ms=4), plt.Line2D([], [], marker="^", ls="", color=GREY, mfc="white", ms=4)]
    fig.tight_layout(rect=(0, .07, 1, 1))
    fig.legend(h, ["Mean of stations", "Highest station"], loc="lower center", ncols=2, frameon=False)
    return fig

def fig2():
    r = pd.read_csv(ROOT/"results/monthly_ratio_to_DKI1-3.csv", parse_dates=["month"]).set_index("month")
    r = r.reindex(pd.date_range(r.index[0], r.index[-1], freq="MS"))
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    for s, c, lw, ls in [("DKI1", GREY, 1, "-"), ("DKI2", GREY, 1, "--"), ("DKI3", GREY, 1, ":"), ("DKI4", RED, 2, "-")]:
        ax.plot(r.index, r[s], color=c, lw=lw, ls=ls, marker="o" if s == "DKI4" else None, ms=3,
                label={"DKI1": "Bundaran HI (DKI1)", "DKI2": "Kelapa Gading (DKI2)", "DKI3": "Jagakarsa (DKI3)", "DKI4": "Lubang Buaya (DKI4)"}[s])
    ax.axhline(1, color="black", lw=.8, zorder=1); ax.set_ylabel("Ratio to the mean of DKI1-DKI3\n(monthly median)"); ax.margins(.03, .06)
    fig.tight_layout(rect=(0, .1, 1, 1)); fig.legend(loc="lower center", ncols=4, frameon=False)
    return fig

if __name__ == "__main__":
    for name, f in [("figure1_station_choice", fig1), ("figure2_dki4_drift", fig2)]:
        f().savefig(ROOT/f"figures/{name}.png", dpi=300); print(name)
