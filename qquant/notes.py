"""Single-name Snowball and FCN payoffs on a discrete observation grid."""

from dataclasses import dataclass
import math

import numpy as np


@dataclass(frozen=True)
class Note:
    kind: str
    notional: float
    strike: float
    knock_in: float
    knock_out: float
    annual_coupon: float
    maturity: int
    observations: tuple[int, ...]
    days_per_year: int = 252

    def __post_init__(self):
        if self.kind not in ("snowball", "fcn"):
            raise ValueError("Expected snowball or fcn")
        amounts = (self.notional, self.strike, self.knock_in,
                   self.knock_out, self.annual_coupon)
        if not all(map(math.isfinite, amounts)) or min(amounts[:4]) <= 0:
            raise ValueError("Require finite positive notional, strike and barriers")
        if self.annual_coupon < 0 or self.knock_in > self.strike or self.knock_out < self.strike:
            raise ValueError("Require nonnegative coupon and KI <= strike <= KO")
        if (not isinstance(self.maturity, int) or not isinstance(self.days_per_year, int)
                or min(self.maturity, self.days_per_year) <= 0 or not self.observations
                or any(not isinstance(day, int) for day in self.observations)
                or tuple(sorted(set(self.observations))) != self.observations
                or self.observations[0] < 1 or self.observations[-1] != self.maturity):
            raise ValueError("Require a strictly increasing schedule ending at maturity")

    def event(self, day, spot, knocked_in):
        """Return post-observation KI state, termination mask and investor cashflow."""
        spot = np.asarray(spot)
        knocked_in = knocked_in | (spot <= self.knock_in)
        scheduled = day in self.observations
        called = scheduled & (spot >= self.knock_out)
        matured = day == self.maturity
        terminal = called | matured
        loss = knocked_in & (spot < self.strike)
        principal = self.notional * np.where(loss & ~called, spot / self.strike, 1)
        cashflow = np.where(terminal, principal, 0.0)
        if self.kind == "snowball":
            earned = called | (matured & ~knocked_in)
            cashflow += earned * self.notional * self.annual_coupon * day / self.days_per_year
        elif scheduled:
            index = self.observations.index(day)
            previous = self.observations[index - 1] if index else 0
            cashflow += self.notional * self.annual_coupon * (day - previous) / self.days_per_year
        return knocked_in, terminal, cashflow

    def cashflows(self, future_spots, *, day=0, knocked_in=False):
        """Evaluate a matrix whose first column is the next observed spot."""
        spots = np.asarray(future_spots, dtype=float)
        if not 0 <= day < self.maturity or spots.ndim != 2 or spots.shape[1] != self.maturity - day:
            raise ValueError("Expected remaining daily spots for each path")
        if not np.isfinite(spots).all() or np.any(spots <= 0):
            raise ValueError("Spots must be finite and positive")
        active = np.ones(spots.shape[0], dtype=bool)
        flows = np.zeros_like(spots)
        for index, column in enumerate(spots.T):
            knocked_in, terminal, flow = self.event(day + index + 1, column, knocked_in)
            flows[:, index] = np.where(active, flow, 0)
            active &= ~terminal
            if not active.any():
                break
        return flows
