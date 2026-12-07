"""Structured-note numerical stability and paired synthetic hedge validation."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import csv
import json
import math
from pathlib import Path

import numpy as np

from experiments.notes import summarize
from qquant.gbm import spot_paths
from qquant.hedging import hedge
from qquant.note_pricing import Market, greek_samples, roll_samples
from qquant.notes import Note

ROOT = Path(__file__).resolve().parents[1]
HEDGE_SEEDS = (20261207, 20261208, 20261209, 20261210)
FREQUENCIES = {"unhedged": None, "daily": 1, "every_5_days": 5}


def inputs():
    config = json.loads(Path(__file__).with_name("notes.json").read_text())
    terms = config["terms"]
    terms["observations"] = tuple(terms["observations"])
    return config, Market(**config["market"]), [Note(kind, **terms) for kind in ("snowball", "fcn")]


def estimate(values):
    mean = float(values.mean())
    se = float(values.std(ddof=1) / math.sqrt(len(values)))
    radius = 1.95996398454 * se
    return dict(mean=mean, se=se, ci_low=mean - radius, ci_high=mean + radius)


def stability():
    _, market, notes = inputs()
    rng = np.random.default_rng(20261211)
    counts = (2048, 8192, 32768)
    scenarios = (("inception", 0, market.spot, False),
                 ("pre_KO_at_barrier", 20, 105, False),
                 ("near_KI_above_barrier", 20, 80.1, False))
    rows, rolls = [], []
    for label, day, spot, ki in scenarios:
        normals = rng.standard_normal((counts[-1], notes[0].maturity - day))
        current = replace(market, spot=spot)
        for note in notes:
            for factor in (.25, .5, 1., 2.):
                samples, _ = greek_samples(note, current, normals, day=day, knocked_in=ki,
                                           spot_bump=.01 * factor, vol_bump=.01 * factor,
                                           rate_bump=.001 * factor)
                for count in counts:
                    for metric, values in samples.items():
                        rows.append(dict(product=note.kind, scenario=label, day=day, spot=spot,
                                         paths=count, spot_bump_pct=factor, vol_bump_points=factor,
                                         rate_bump_bp=10 * factor, metric=metric,
                                         **estimate(values[:count])))
            roll = roll_samples(note, current, normals, day=day, knocked_in=ki)
            rolls.append(dict(product=note.kind, scenario=label, paths=len(normals),
                              **{key: None if values is None else estimate(values)
                                 for key, values in roll.items()}))
    with (ROOT / "results/greek_stability.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    write_json("theta_rolls", rolls)


def hedge_batch(seed):
    config, market, notes = inputs()
    days = notes[0].maturity
    rng = np.random.default_rng(seed)
    inner = np.random.default_rng(20261212).standard_normal((config["hedge_pricing_paths"], days))
    realized = spot_paths(market.spot, config["physical_price_drift"], config["physical_volatility"],
                          1 / notes[0].days_per_year, rng.standard_normal((256, days)))
    premium = json.loads((ROOT / "results/notes.json").read_text())["results"]
    return {
        note.kind: {
            label: [hedge(note, market, path, inner, premium[note.kind]["price"]["price"],
                          rebalance=frequency, cost_bps=config["cost_bps"]) for path in realized]
            for label, frequency in FREQUENCIES.items()
        }
        for note in notes
    }


def paired_comparison(ledgers, bootstrap_indices):
    policies = {name: np.array([row["pnl"] for row in rows]) for name, rows in ledgers.items()}
    comparisons = {}
    for name, reference in (("daily", "unhedged"), ("every_5_days", "unhedged"),
                            ("daily", "every_5_days")):
        a, b = policies[name], policies[reference]
        ai, bi = a[bootstrap_indices], b[bootstrap_indices]
        difference = a - b
        comparisons[f"{name}_minus_{reference}"] = {
            "mean_pnl_difference": float(difference.mean()),
            "mean_pnl_difference_ci": np.quantile((ai - bi).mean(axis=1), [.025, .975]).tolist(),
            "pnl_05_quantile_difference": float(np.quantile(a, .05) - np.quantile(b, .05)),
            "pnl_05_quantile_difference_ci": np.quantile(
                np.quantile(ai, .05, axis=1) - np.quantile(bi, .05, axis=1), [.025, .975]).tolist(),
            "pathwise_difference_05_quantile": float(np.quantile(difference, .05)),
        }
    return comparisons


def hedge_study(jobs):
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        batches = list(pool.map(hedge_batch, HEDGE_SEEDS))
    count = 256 * len(HEDGE_SEEDS)
    rng = np.random.default_rng(20261213)
    indices = rng.integers(count, size=(2000, count))
    results = {}
    for kind in batches[0]:
        ledgers = {label: [row for batch in batches for row in batch[kind][label]]
                   for label in FREQUENCIES}
        results[kind] = {
            "pooled": {label: summarize(rows) for label, rows in ledgers.items()},
            "paired": paired_comparison(ledgers, indices),
            "by_seed": {str(seed): {label: summarize(rows) for label, rows in batch[kind].items()}
                        for seed, batch in zip(HEDGE_SEEDS, batches)},
        }
    write_json("hedge_validation", dict(data="synthetic", paths=count, paths_per_seed=256,
                                        realized_seeds=HEDGE_SEEDS, inner_seed=20261212,
                                        bootstrap_seed=20261213, bootstrap_replicates=len(indices),
                                        results=results))


def write_json(name, data):
    (ROOT / "results" / f"{name}.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("greeks", "hedge"))
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.study == "greeks":
        stability()
    else:
        hedge_study(args.jobs)
