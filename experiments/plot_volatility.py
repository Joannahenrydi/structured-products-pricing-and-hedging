"""Plot aggregate diagnostics from the monthly study."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from experiments.volatility import OUT


def main():
    z = pd.read_csv(OUT / "episodes.csv", parse_dates=["start"])
    x = z[z.step == 1]
    navy, teal, rust = "#14324A", "#08796F", "#BC492B"
    fig, (a, b) = plt.subplots(
        1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.6, 1]}
    )
    fig.subplots_adjust(left=0.075, right=0.97, top=0.72, bottom=0.21, wspace=0.23)
    fig.text(
        0.045,
        0.89,
        "The volatility gap was positive in 91 of 108 windows",
        color=navy,
        size=20,
        weight="bold",
    )
    fig.text(
        0.045,
        0.81,
        "S&P 500  /  Monthly starts, 2017–2025  /  The largest reversal came in March 2020",
        color=navy,
        size=12,
    )
    a.bar(
        x.start, x.gap_pp, width=23, color=[teal if y > 0 else rust for y in x.gap_pp]
    )
    a.axhline(0, color=navy, lw=0.7)
    a.text(pd.Timestamp("2020-06-01"), -58, "March 2020   −61.95 pp", color=rust)
    a.set_title(
        "VIX minus forward realized volatility (pp)",
        loc="left",
        weight="bold",
        color=navy,
    )
    for step, label, color in [(1, "Daily", teal), (5, "Every fifth session", navy)]:
        y = z[z.step == step]
        b.plot(
            [0, 1, 5, 10],
            y[["gross", "net_1", "net_5", "net_10"]].mean(),
            marker="o",
            label=label,
            color=color,
        )
    b.set_xticks([0, 1, 5, 10])
    b.set_xlabel("One-way hedge cost (bp)")
    b.set_title(
        "Modeled long-call P&L (bp of spot)", loc="left", color=navy, weight="bold"
    )
    b.legend(frameon=False)
    for ax in [a, b]:
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=navy)
        ax.grid(axis="y", color="#E0E7ED")
        ax.set_axisbelow(True)
    fig.text(
        0.045,
        0.055,
        "Observed index closes on the left. Hypothetical ATM calls marked with VIX as a flat volatility proxy on the right. No option fills observed.",
        color=navy,
        size=10,
    )
    fig.savefig(OUT / "volatility.png", dpi=165)


if __name__ == "__main__":
    main()
