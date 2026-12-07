"""Issuer-side self-financing spot hedges under supplied realized price paths."""

from dataclasses import replace
import math

import numpy as np

from .note_pricing import delta


def hedge(note, market, realized, hedge_normals, premium, *, rebalance=1, cost_bps=0, on_rebalance=None):
    """Return terminal P&L and cash-ledger attribution for a single realized path.

    Set rebalance=None for an unhedged funded liability. The caller supplies
    independent physical-measure paths and risk-neutral pricing normals.
    An optional callback receives (day, target shares) on live hedge decisions.
    """
    realized = np.asarray(realized, dtype=float)
    if realized.shape != (note.maturity,) or not np.isfinite(realized).all() or np.any(realized <= 0):
        raise ValueError("Require one finite positive realized spot per note day")
    if rebalance is not None and (not isinstance(rebalance, int) or rebalance < 1):
        raise ValueError("Rebalance must be a positive day count or None")
    if not math.isfinite(cost_bps) or cost_bps < 0 or not math.isfinite(premium):
        raise ValueError("Require finite premium and nonnegative trading costs")
    if hedge_normals.ndim != 2 or hedge_normals.shape[1] != note.maturity:
        raise ValueError("Expected pricing normals covering the entire note grid")

    ledger = dict(premium=float(premium), stock_moves=0.0, financing=0.0,
                  dividends=0.0, trading_costs=0.0, note_payments=0.0)
    dt = 1 / note.days_per_year
    rates = math.expm1(market.rate * dt), math.expm1(market.dividend * dt)
    cash, shares, previous = float(premium), 0.0, market.spot
    knocked_in = False

    def trade(target, spot):
        nonlocal cash, shares
        change = target - shares
        cost = abs(change) * spot * cost_bps / 10_000
        cash -= change * spot + cost
        ledger["trading_costs"] -= cost
        shares = target

    def rebalance_at(day, spot, current, knocked_in):
        target = delta(note, current, hedge_normals[:, day:], day=day, knocked_in=knocked_in)
        trade(target, spot)
        if on_rebalance is not None:
            on_rebalance(day, target)

    if rebalance is not None:
        rebalance_at(0, previous, market, knocked_in)

    for day, spot in enumerate(realized, 1):
        interest = cash * rates[0]
        dividend = shares * previous * rates[1]
        cash += interest + dividend
        ledger["financing"] += interest
        ledger["dividends"] += dividend
        ledger["stock_moves"] += shares * (spot - previous)
        knocked_in, finished, payment = note.event(day, spot, knocked_in)
        cash -= float(payment)
        ledger["note_payments"] -= float(payment)
        if finished:
            trade(0.0, spot)
            break
        if rebalance is not None and day % rebalance == 0:
            current = replace(market, spot=float(spot))
            rebalance_at(day, spot, current, knocked_in)
        previous = spot
    return {"pnl": float(cash), "exit_day": day,
            **{name: float(value) for name, value in ledger.items()}}
