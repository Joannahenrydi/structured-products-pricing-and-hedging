"""Reproduce synthetic Snowball and FCN prices, Greeks and hedge performance."""

from dataclasses import asdict
import json
from pathlib import Path

import numpy as np

from qquant.gbm import spot_paths
from qquant.hedging import hedge
from qquant.note_pricing import Market, greeks, price
from qquant.notes import Note


def summarize(ledgers):
    pnl = np.array([row["pnl"] for row in ledgers])
    keys = ("premium", "stock_moves", "financing", "dividends", "trading_costs", "note_payments")
    return {
        "mean_pnl": float(pnl.mean()),
        "pnl_std": float(pnl.std(ddof=1)),
        "pnl_05_quantile": float(np.quantile(pnl, .05)),
        "mean_attribution": {key: float(np.mean([row[key] for row in ledgers])) for key in keys},
        "maximum_ledger_gap": max(abs(row["pnl"] - sum(row[key] for key in keys))
                                  for row in ledgers),
    }


def run(config):
    market = Market(**config["market"])
    terms = dict(config["terms"])
    terms["observations"] = tuple(terms["observations"])
    seed = np.random.SeedSequence(config["seed"])
    valuation_rng, hedge_rng, realized_rng = map(np.random.default_rng, seed.spawn(3))
    days = terms["maturity"]
    valuation_normals = valuation_rng.standard_normal((config["pricing_paths"], days))
    hedge_normals = hedge_rng.standard_normal((config["hedge_pricing_paths"], days))
    realized = spot_paths(market.spot, config["physical_price_drift"],
                          config["physical_volatility"], 1 / 252,
                          realized_rng.standard_normal((config["realized_paths"], days)))
    results = {}
    for kind in ("snowball", "fcn"):
        note = Note(kind=kind, **terms)
        estimate = price(note, market, valuation_normals)
        results[kind] = {
            "price": asdict(estimate),
            "greeks": greeks(note, market, valuation_normals),
            "half_spot_bump_greeks": greeks(note, market, valuation_normals, spot_bump=.005),
            "hedges": {
                label: summarize([hedge(note, market, path, hedge_normals, estimate.price,
                                        rebalance=frequency, cost_bps=config["cost_bps"])
                                  for path in realized])
                for label, frequency in (("unhedged", None), ("daily", 1), ("every_5_days", 5))
            },
        }
    return {"data": "synthetic", "config": config, "results": results}


if __name__ == "__main__":
    settings = json.loads(Path(__file__).with_suffix(".json").read_text())
    print(json.dumps(run(settings), indent=2))
