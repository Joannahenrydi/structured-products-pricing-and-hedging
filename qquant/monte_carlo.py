"""Monte Carlo pricing and normal-approximation confidence intervals."""

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist

import numpy as np

from .gbm import terminal_spot
from .vanilla import black_scholes


@dataclass(frozen=True)
class Estimate:
    price: float
    standard_error: float
    ci_low: float
    ci_high: float
    observations: int


def price(option, paths, *, rng, steps=1, scheme="exact", method="plain"):
    """Count payoff evaluations in paths, including any independent pilot."""
    if method not in ("plain", "antithetic", "control"):
        raise ValueError("Unknown Monte Carlo method")
    if paths < 4 or steps < 1:
        raise ValueError("Require at least four paths and one step")
    if method == "antithetic" and paths % 2:
        raise ValueError("Antithetic sampling requires an even path count")
    # Validate scheme even when the payoff is deterministic.
    if scheme not in ("exact", "euler"):
        raise ValueError("Expected exact or euler")
    n = paths // 2 if method == "antithetic" else paths
    pilot = min(max(2, paths // 10), paths - 2) if method == "control" else 0
    n -= pilot
    if option.maturity == 0 or (option.volatility == 0 and scheme == "exact"):
        value = black_scholes(option)
        return Estimate(value, 0.0, value, value, n)

    discount = np.exp(-option.rate * option.maturity)

    def sample(normals):
        stock = terminal_spot(option, normals, scheme)
        payoff = discount * np.maximum(option.sign * (stock - option.strike), 0)
        return payoff, discount * stock

    normals = rng.standard_normal((n, steps))
    payoff, control = sample(normals)
    if method == "antithetic":
        opposite, _ = sample(-normals)
        payoff = (payoff + opposite) / 2
    elif method == "control":
        pilot_payoff, pilot_control = sample(rng.standard_normal((pilot, steps)))
        centered = pilot_control - pilot_control.mean()
        denominator = centered @ centered
        beta = (centered @ (pilot_payoff - pilot_payoff.mean()) / denominator
                if denominator > 0 else 0.0)
        if scheme == "exact":
            expected = option.spot * np.exp(-option.dividend * option.maturity)
        else:
            drift_step = (option.rate - option.dividend) * option.maturity / steps
            expected = discount * option.spot * (1 + drift_step)**steps
        payoff = payoff - beta * (control - expected)

    mean = float(payoff.mean())
    se = float(payoff.std(ddof=1)) / sqrt(n)
    half_width = NormalDist().inv_cdf(0.975) * se
    return Estimate(mean, se, mean - half_width, mean + half_width, n)
