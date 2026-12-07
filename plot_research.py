"""Generate the README research figure from the repository's source results."""

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from pathlib import Path

ROOT = Path(__file__).resolve().parent
plt.rcParams.update({
    "font.size": 11,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.titleweight": "bold",
    "axes.labelcolor": "#24364a",
    "text.color": "#152538",
    "grid.alpha": 0.2,
    "svg.hashsalt": "research-figure",
})

import csv
from matplotlib.ticker import ScalarFormatter

with (ROOT / "results/phase1.csv").open(newline="") as stream:
    rows = [row for row in csv.DictReader(stream) if row["study"] == "sampling"]
styles = {"plain": ("Plain", "#4b6075", "o"),
          "antithetic": ("Antithetic", "#bf644b", "s"),
          "control": ("Control variate", "#16697a", "D")}
fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.4), sharey=True, layout="constrained")
fig.suptitle("Monte Carlo convergence | Synthetic European options", fontweight="bold")
for axis, kind in zip(axes, ("call", "put")):
    for method, (label, color, marker) in styles.items():
        subset = [row for row in rows if row["kind"] == kind and row["method"] == method]
        paths = [int(row["paths"]) for row in subset]
        axis.loglog(paths, [float(row["rmse"]) for row in subset],
                    color=color, marker=marker, label=label, base=2)
    axis.set_xticks(paths)
    axis.xaxis.set_major_formatter(ScalarFormatter())
    axis.yaxis.set_major_formatter(ScalarFormatter())
    axis.set_title(kind.capitalize())
    axis.set_xlabel("Payoff evaluations per replicate")
    axis.grid(axis="y")
axes[0].set_ylabel("RMSE vs. Black–Scholes")
axes[1].legend(frameon=False)

output = ROOT / "figures/research.svg"
output.parent.mkdir(exist_ok=True)
fig.savefig(output, facecolor="white", metadata={"Date": None})
plt.close(fig)
svg = output.read_text(encoding="utf-8")
output.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf-8")
