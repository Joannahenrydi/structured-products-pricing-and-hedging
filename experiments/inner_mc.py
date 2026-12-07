"""Sensitivity to inner valuation draws with realized paths held fixed."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json

import numpy as np

from experiments.notes import summarize
from experiments.validation import FREQUENCIES, HEDGE_SEEDS, ROOT, estimate, inputs, write_json
from qquant.gbm import spot_paths
from qquant.hedging import hedge
from qquant.note_pricing import greek_samples

BANK_SEEDS = (20261212, 20261214, 20261215)
INNER_COUNTS = (128, 512, 1024)
OUTER_PER_SEED = 24


def realized_subset(config, market, note):
    """Use the first 24 paths of each seed in the 1,024-path study."""
    return np.concatenate([
        spot_paths(market.spot, config["physical_price_drift"], config["physical_volatility"],
                   1 / note.days_per_year,
                   np.random.default_rng(seed).standard_normal((OUTER_PER_SEED, note.maturity)))
        for seed in HEDGE_SEEDS
    ])


def run_setting(setting):
    seed, count = setting
    config, market, notes = inputs()
    days = notes[0].maturity
    normals = np.random.default_rng(seed).standard_normal((count, days))
    outer = realized_subset(config, market, notes[0])
    premiums = json.loads((ROOT / "results/notes.json").read_text())["results"]
    output = {}
    for note in notes:
        greek_results = {}
        for label, day, spot in (("inception", 0, market.spot),
                                 ("pre_KO_at_barrier", 20, note.knock_out),
                                 ("near_KI_above_barrier", 20, note.knock_in + .1)):
            samples, _ = greek_samples(note, replace(market, spot=spot), normals[:, day:], day=day)
            greek_results[label] = {metric: estimate(values) for metric, values in samples.items()}

        policies = {}
        premium = premiums[note.kind]["price"]["price"]
        for label, frequency in FREQUENCIES.items():
            ledgers, schedules = [], []
            for path in outer:
                schedule = []
                result = hedge(note, market, path, normals, premium, rebalance=frequency,
                               cost_bps=config["cost_bps"],
                               on_rebalance=lambda day, shares: schedule.append((day, shares)))
                ledgers.append(result)
                schedules.append(schedule)
            policies[label] = (ledgers, schedules)
        output[note.kind] = (greek_results, policies)
    return output


def tail(values):
    return float(np.quantile(values, .05))


def compare(ledgers, schedules, reference):
    ref_ledgers, ref_schedules = reference
    pnl = np.array([row["pnl"] for row in ledgers])
    ref_pnl = np.array([row["pnl"] for row in ref_ledgers])
    share_differences = []
    for schedule, reference_schedule in zip(schedules, ref_schedules, strict=True):
        for (day, shares), (ref_day, ref_shares) in zip(schedule, reference_schedule, strict=True):
            if day != ref_day:
                raise ValueError("Hedge schedules must align on realized observation days")
            share_differences.append(shares - ref_shares)
    return {
        "paired_pnl_rmse": float(np.sqrt(np.mean((pnl - ref_pnl)**2))),
        "paired_pnl_difference_mean": float(np.mean(pnl - ref_pnl)),
        "pathwise_pnl_difference_05_quantile": tail(pnl - ref_pnl),
        "pnl_05_quantile_difference": tail(pnl) - tail(ref_pnl),
        "position_comparisons": len(share_differences),
        "position_rmse_shares": (float(np.sqrt(np.mean(np.square(share_differences))))
                                 if share_differences else None),
        "position_max_abs_difference_shares": (float(np.max(np.abs(share_differences)))
                                               if share_differences else None),
    }


def main(jobs):
    settings = [(seed, count) for seed in BANK_SEEDS for count in INNER_COUNTS]
    reference_setting = (BANK_SEEDS[0], INNER_COUNTS[-1])
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        output = dict(zip(settings, pool.map(run_setting, settings), strict=True))
    results = []
    for (seed, count), products in output.items():
        for kind, (greeks, policies) in products.items():
            _, ref_policies = output[reference_setting][kind]
            unhedged_pnl = [row["pnl"] for row in policies["unhedged"][0]]
            policies_summary = {}
            for label, (ledgers, schedules) in policies.items():
                pnl = [row["pnl"] for row in ledgers]
                policies_summary[label] = {
                    **summarize(ledgers),
                    "pnl_05_quantile_minus_unhedged": tail(pnl) - tail(unhedged_pnl),
                    "pathwise_pnl_difference_vs_unhedged_05_quantile":
                        tail(np.subtract(pnl, unhedged_pnl)),
                    "versus_reference": compare(ledgers, schedules, ref_policies[label]),
                }
            results.append(dict(product=kind, inner_seed=seed, inner_paths=count,
                                greeks=greeks, policies=policies_summary))
    write_json("inner_mc_robustness", {
        "data": "synthetic_fixed_outer_paths",
        "outer_seeds": HEDGE_SEEDS,
        "outer_paths_per_seed": OUTER_PER_SEED,
        "outer_paths_total": OUTER_PER_SEED * len(HEDGE_SEEDS),
        "inner_seeds": BANK_SEEDS,
        "inner_path_counts": INNER_COUNTS,
        "reference": {"seed": reference_setting[0], "paths": reference_setting[1]},
        "results": results,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=4)
    main(parser.parse_args().jobs)
