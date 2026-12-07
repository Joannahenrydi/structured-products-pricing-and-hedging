from dataclasses import replace
import math
import unittest

import numpy as np

from qquant.gbm import terminal_spot
from qquant.monte_carlo import price
from qquant.vanilla import EuropeanOption, black_scholes


class PhaseOneTests(unittest.TestCase):
    option = EuropeanOption(100, 100, 1, .05, 0, .20, "call")

    def test_reference_prices(self):
        self.assertAlmostEqual(black_scholes(self.option), 10.450583572185565)
        self.assertAlmostEqual(black_scholes(replace(self.option, kind="put")), 5.573526022256971)

    def test_dividend_parity(self):
        call = replace(self.option, dividend=.03, rate=-.01)
        put = replace(call, kind="put")
        self.assertAlmostEqual(black_scholes(call) - black_scholes(put),
                               100 * (math.exp(-.03) - math.exp(.01)))

    def test_expiry_and_zero_volatility(self):
        self.assertEqual(black_scholes(replace(self.option, maturity=0, strike=90)), 10)
        option = replace(self.option, volatility=0)
        estimate = price(option, 10, rng=np.random.default_rng(0), method="control")
        self.assertAlmostEqual(estimate.price, 100 - 100 * math.exp(-.05))
        self.assertEqual(estimate.standard_error, 0)

    def test_exact_grid_invariance(self):
        fine = np.array([[.2, -.5], [-1.3, 1.0]])
        coarse = fine.sum(axis=1, keepdims=True) / np.sqrt(2)
        np.testing.assert_allclose(terminal_spot(self.option, fine),
                                   terminal_spot(self.option, coarse))

    def test_antithetic_pair_standard_error(self):
        draws = np.random.default_rng(14).standard_normal((10, 1))
        positive = terminal_spot(self.option, draws)
        negative = terminal_spot(self.option, -draws)
        pairs = (np.maximum(positive - 100, 0) + np.maximum(negative - 100, 0)) / 2
        estimate = price(self.option, 20, rng=np.random.default_rng(14), method="antithetic")
        self.assertEqual(estimate.observations, 10)
        self.assertAlmostEqual(estimate.standard_error,
                               math.exp(-.05) * pairs.std(ddof=1) / math.sqrt(10))

    def test_benchmark_and_variance_reduction(self):
        for kind in ("call", "put"):
            option = replace(self.option, kind=kind)
            estimates = {method: price(option, 100_000, rng=np.random.default_rng(42),
                                       method=method)
                         for method in ("plain", "antithetic", "control")}
            for item in estimates.values():
                self.assertLess(abs(item.price - black_scholes(option)), 5 * item.standard_error)
            for method in ("antithetic", "control"):
                self.assertLess(estimates[method].standard_error, estimates["plain"].standard_error)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            replace(self.option, volatility=-.2)
        with self.assertRaises(ValueError):
            price(self.option, 5, rng=np.random.default_rng(1), method="antithetic")
