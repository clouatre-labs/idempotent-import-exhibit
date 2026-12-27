"""Figure 3: rows stale and delisted after each of the 24 KEV versions."""

import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, MonthLocator

HERE = Path(__file__).resolve().parent
# Dashes let every line show where several share the same value.
STYLES = {
    "ignore": ("#D55E00", "-"),
    "upsert": ("#0072B2", (0, (3, 6))),
    "sync": ("#009E73", "-"),
    "snapshot": ("#CC79A7", (4.5, (3, 6))),
}
INK, GREY, GRID = "#222222", "#555555", "#DDDDDD"

analysis = json.loads((HERE.parent / "results/analysis.json").read_text("utf-8"))
runs = analysis["kev"]["runs"]["all_versions"]

plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": INK})
fig, (stale, delisted) = plt.subplots(
    2, sharex=True, figsize=(8.5, 5.6), height_ratios=[3, 1]
)
fig.subplots_adjust(left=0.08, right=0.74, top=0.75, bottom=0.13, hspace=0.35)

for ax, count in ((stale, "stale"), (delisted, "delisted")):
    labels = {}
    for strategy, (colour, linestyle) in STYLES.items():
        loads = runs[strategy]
        dates = [date.fromisoformat(load["version_date"]) for load in loads]
        ax.plot(
            dates, [load[count] for load in loads],
            color=colour, linestyle=linestyle, linewidth=1.5,
            label=strategy, clip_on=False, zorder=3 if linestyle == "-" else 4,
        )  # fmt: skip
        labels.setdefault(loads[-1][count], []).append(strategy)
    for value, names in labels.items():
        ax.plot(
            dates[-1], value, "o", color=STYLES[names[0]][0], markersize=7.5,
            markeredgecolor="white", markeredgewidth=1.2, clip_on=False, zorder=5,
        )  # fmt: skip
        ax.annotate(
            f"{', '.join(names)}: {value}", (dates[-1], value), (10, 0),
            textcoords="offset points", va="center",
        )  # fmt: skip
    ax.set_title(f"Rows {count}", loc="left", fontsize=11, x=-0.08, pad=12)
    ax.grid(axis="y", color=GRID, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, pad=8, labelcolor=GREY)

stale.set_ylim(0, 250)
stale.set_xlim(dates[0], dates[-1])
stale.xaxis.set_major_locator(MonthLocator((1, 7)))
stale.xaxis.set_major_formatter(DateFormatter("%b %Y"))
delisted.set_ylim(0, 1.2)
delisted.set_yticks([0, 1], ["0", "1 row"])

fig.legend(
    handles=stale.lines[:4],
    loc="upper left", bbox_to_anchor=(0.01, 0.875), ncols=4, frameon=False,
    handlelength=3,
)  # fmt: skip
fig.text(
    0.02, 0.945, "On KEV, only ignore leaves stale rows: 227 after 24 versions",
    fontsize=14, fontweight="bold",
)  # fmt: skip
fig.text(0.02, 0.89, "ignore and upsert also keep one entry that is no longer listed")
fig.text(
    0.02, 0.025, "Source: results/analysis.json (kev, all_versions)",
    fontsize=9, color=GREY,
)  # fmt: skip
fig.savefig(HERE / "fig3-kev-drift.png", dpi=200, facecolor="white")
