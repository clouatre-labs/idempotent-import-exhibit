"""Figure 2: what each database holds after the last pair of OPC versions."""

import json
from pathlib import Path

import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
SEGMENTS = {
    "correct": ("#0072B2", "white", "also in the source"),
    "stale": ("#E69F00", "#222222", "stale"),
    "delisted": ("#CC79A7", "#222222", "delisted"),
}
INK, GREY, GRID = "#222222", "#555555", "#DDDDDD"

analysis = json.loads((HERE.parent / "results/analysis.json").read_text("utf-8"))
opc = analysis["opc"]
source = opc["versions"][-1]["rows"]

plt.rcParams.update({"font.size": 11, "text.color": INK, "axes.labelcolor": INK})
fig, ax = plt.subplots(figsize=(8.5, 4.2))
fig.subplots_adjust(left=0.12, right=0.89, top=0.66, bottom=0.16)

for strategy in ("ignore", "upsert", "sync", "snapshot"):
    load = opc["runs"]["last_pair"][strategy][-1]
    counts = {**load, "correct": load["rows"] - load["stale"] - load["delisted"]}
    left = 0
    for name, (colour, ink, _) in SEGMENTS.items():
        if counts[name]:
            bar = ax.barh(
                strategy, counts[name], 0.42, left,
                color=colour, edgecolor="white", linewidth=1.4,
            )  # fmt: skip
            ax.bar_label(
                bar, [f"{counts[name]:,}"], label_type="center", color=ink, fontsize=10
            )
        left += counts[name]
    ax.annotate(
        f"{left:,}", (left, strategy), (10, 0), textcoords="offset points", va="center"
    )

ax.axvline(source, color=GREY, linewidth=1.1, linestyle=(0, (6, 4)))
ax.annotate(
    f"source: {source:,} rows", (source, 1), (0, 5), ha="center",
    xycoords=("data", "axes fraction"), textcoords="offset points",
)  # fmt: skip

ax.invert_yaxis()
ax.set_xlim(0, 10500)
ax.xaxis.set_major_formatter("{x:,.0f}")
ax.grid(axis="x", color=GRID, linewidth=0.7)
ax.set_axisbelow(True)
ax.spines[:].set_visible(False)
ax.tick_params(length=0)
ax.tick_params(axis="x", labelcolor=GREY)
fig.legend(
    [plt.Rectangle((0, 0), 1, 1, color=colour) for colour, _, _ in SEGMENTS.values()],
    [label for _, _, label in SEGMENTS.values()],
    loc="upper left", bbox_to_anchor=(0.01, 0.84), ncols=3, frameon=False,
    handlelength=1, handleheight=1,
)  # fmt: skip

fig.text(
    0.02, 0.93, "ignore and upsert: nearly the right row count, not the right rows",
    fontsize=14, fontweight="bold",
)  # fmt: skip
fig.text(
    0.02, 0.86, "OPC permits: rows in the database after the last pair of versions"
)
fig.text(
    0.02, 0.03, "Source: results/analysis.json (opc, last_pair)",
    fontsize=9, color=GREY,
)  # fmt: skip
fig.savefig(HERE / "fig2-opc-composition.png", dpi=200, facecolor="white")
