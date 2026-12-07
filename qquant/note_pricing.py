"""Conditional risk-neutral valuation and common-random-number Greeks."""

from dataclasses import dataclass, replace
import math

import numpy as np

from .gbm import spot_paths
from .monte_carlo import Estimate


@dataclass(frozen=True)
class Market:
    spot: float
    rate: float
    dividend: float
    volatility: float

    def __post_init__(self):
        if (not all(map(math.isfinite, (self.spot, self.rate, self.dividend, self.volatility)))
                or self.spot <= 0 or self.volatility < 0):
            raise ValueError("Require finite inputs, positive spot and nonnegative volatility")


def path_values(note, market, normals, *, day=0, knocked_in=False):
    """Discount future payments conditional on the state after today's observation."""
    dt = 1 / note.days_per_year
    spots = spot_paths(market.spot, market.rate - market.dividend,
                       market.volatility, dt, normals)
    flows = note.cashflows(spots, day=day, knocked_in=knocked_in)
    discounts = np.exp(-market.rate * dt * np.arange(1, flows.shape[1] + 1))
    return (flows * discounts).sum(axis=1)


def price(note, market, normals, *, day=0, knocked_in=False):
    values = path_values(note, market, normals, day=day, knocked_in=knocked_in)
    if values.size < 2:
        raise ValueError("Require at least two independent paths")
    mean = float(values.mean())
    se = float(values.std(ddof=1) / math.sqrt(values.size))
    return Estimate(mean, se, mean - 1.95996398454 * se, mean + 1.95996398454 * se, values.size)


def delta(note, market, normals, *, day=0, knocked_in=False, spot_bump=.01):
    h = market.spot * spot_bump
    if not 0 < spot_bump < 1:
        raise ValueError("Spot bump must be a fraction between zero and one")
    up = path_values(note, replace(market, spot=market.spot + h), normals,
                     day=day, knocked_in=knocked_in)
    down = path_values(note, replace(market, spot=market.spot - h), normals,
                       day=day, knocked_in=knocked_in)
    return float((up - down).mean() / (2 * h))


def greeks(note, market, normals, *, day=0, knocked_in=False, spot_bump=.01,
           vol_bump=.01, rate_bump=.001):
    """Theta measures one observation day of carry at unchanged spot, in cash units."""
    if not 0 < spot_bump < 1 or not 0 < vol_bump <= market.volatility or rate_bump <= 0:
        raise ValueError("Require positive central bumps and nonnegative bumped volatility")

    def value(**changes):
        return path_values(note, replace(market, **changes), normals,
                           day=day, knocked_in=knocked_in)

    h = market.spot * spot_bump
    base = value()
    up, down = value(spot=market.spot + h), value(spot=market.spot - h)
    ki, terminal, flow = note.event(day + 1, market.spot, knocked_in)
    rolled = float(flow)
    if not terminal:
        rolled += path_values(note, market, normals[:, 1:],
                              day=day + 1, knocked_in=ki)
    return {
        "delta": float(((up - down) / (2 * h)).mean()),
        "gamma": float(((up - 2 * base + down) / h**2).mean()),
        "vega_per_vol_point": float((value(volatility=market.volatility + vol_bump)
                                    - value(volatility=market.volatility - vol_bump)).mean()
                                    / (2 * vol_bump) * .01),
        "rho_per_100bp": float((value(rate=market.rate + rate_bump)
                                - value(rate=market.rate - rate_bump)).mean()
                                / (2 * rate_bump) * .01),
        "theta_one_day": float(np.mean(rolled - base)),
    }
