"""Run synthetic sampling and time-grid studies and write aggregate CSV."""

import argparse
import csv
from pathlib import Path
import json

import numpy as np

from qquant.gbm import terminal_spot
from qquant.monte_carlo import price
from qquant.vanilla import EuropeanOption, black_scholes


def run(config):
    rng = np.random.default_rng(config["seed"])
    repetitions = config["replications"]
    steps_list = config["time_steps"]
    fine_steps = max(steps_list)
    for kind in ("call", "put"):
        option = EuropeanOption(**config["option"], kind=kind)
        benchmark = black_scholes(option)
        for paths in config["path_counts"]:
            for method in ("plain", "antithetic", "control"):
                estimates = [price(option, paths, rng=rng, method=method)
                             for _ in range(repetitions)]
                errors = np.array([item.price - benchmark for item in estimates])
                yield dict(study="sampling", kind=kind, method=method, paths=paths,
                           steps=1, benchmark=benchmark, mean_error=errors.mean(),
                           rmse=np.sqrt(np.mean(errors**2)),
                           mean_se=np.mean([item.standard_error for item in estimates]),
                           coverage=np.mean([item.ci_low <= benchmark <= item.ci_high
                                             for item in estimates]),
                           paired_grid_bias="", paired_grid_se="")

        paths = config["grid_paths"]
        discount = np.exp(-option.rate * option.maturity)
        differences = {steps: [] for steps in steps_list}
        errors = {steps: [] for steps in steps_list}
        for _ in range(repetitions):
            fine = rng.standard_normal((paths, fine_steps))
            exact = terminal_spot(option, fine)
            exact_payoff = discount * np.maximum(option.sign * (exact - option.strike), 0)
            for steps in steps_list:
                block = fine_steps // steps
                coarse = fine.reshape(paths, steps, block).sum(axis=2) / np.sqrt(block)
                euler = terminal_spot(option, coarse, "euler")
                euler_payoff = discount * np.maximum(option.sign * (euler - option.strike), 0)
                differences[steps].append((euler_payoff - exact_payoff).mean())
                errors[steps].append(euler_payoff.mean() - benchmark)
        for steps in steps_list:
            yield dict(study="time_grid", kind=kind, method="euler", paths=paths,
                       steps=steps, benchmark=benchmark, mean_error=np.mean(errors[steps]),
                       rmse=np.sqrt(np.mean(np.square(errors[steps]))),
                       mean_se="", coverage="", paired_grid_bias=np.mean(differences[steps]),
                       paired_grid_se=np.std(differences[steps], ddof=1) / np.sqrt(repetitions))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("results/phase1.csv"))
    args = parser.parse_args()
    config = json.loads(Path(__file__).with_suffix(".json").read_text())
    rows = list(run(config))
    with args.output.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
