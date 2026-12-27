"""Figure 1: rows missing after each of the nine OPC versions, per strategy."""

import json
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, MonthLocator

HERE = Path(__file__).resolve().parent
COLOURS = {
    "ignore": "#D55E00",
    "upsert": "#0072B2",
    "sync": "#009E73",
    "snapshot": "#CC79A7",
}
INK, GREY, GRID = "#222222", "#555555", "#DDDDDD"

analysis = json.loads((HERE.parent / "results/analysis.json").read_text("utf-8"))
runs = analysis["opc"]["runs"]["all_versions"]

plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": INK})
fig, ax = plt.subplots(figsize=(8.5, 4.8))
fig.subplots_adjust(left=0.08, right=0.77, top=0.82, bottom=0.17)

for strategy, colour in COLOURS.items():
    loads = runs[strategy]
    ax.plot(
        [date.fromisoformat(load["version_date"]) for load in loads],
        [load["missing"] for load in loads],
        color=colour,
        linewidth=1.5,
        linestyle=(0, (4, 4)) if strategy == "snapshot" else "-",
        marker="o",
        markersize=4 if strategy == "snapshot" else 7.5,
        markeredgecolor="white",
        markeredgewidth=0 if strategy == "snapshot" else 1.2,
        clip_on=False,
        zorder=3,
    )

last = {strategy: loads[-1]["missing"] for strategy, loads in runs.items()}
start, end = (date.fromisoformat(runs["sync"][i]["version_date"]) for i in (0, -1))
for value, label in (
    (last["ignore"], f"ignore: {last['ignore']:,}"),
    (last["upsert"], f"upsert: {last['upsert']:,}"),
    (last["sync"], f"sync (solid) and\nsnapshot (dashed): {last['snapshot']}"),
):
    ax.annotate(label, (end, value), (10, 0), textcoords="offset points", va="center")

ax.set_xlim(start, end)
ax.set_ylim(0, 3200)
ax.xaxis.set_major_locator(MonthLocator((1, 7)))
ax.xaxis.set_major_formatter(DateFormatter("%b %Y"))
ax.yaxis.set_major_formatter("{x:,.0f}")
ax.grid(axis="y", color=GRID, linewidth=0.7)
ax.set_axisbelow(True)
ax.spines[["top", "right", "left"]].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.tick_params(length=0, pad=8, labelcolor=GREY)

fig.text(
    0.02, 0.94, "Under ignore, the gap with the source grows at every version",
    fontsize=14, fontweight="bold",
)  # fmt: skip
fig.text(0.02, 0.88, "OPC permits: rows missing from the database after each load")
fig.text(
    0.02, 0.03, "Source: results/analysis.json (opc, all_versions)",
    fontsize=9, color=GREY,
)  # fmt: skip
fig.savefig(HERE / "fig1-opc-missing.png", dpi=200, facecolor="white")
