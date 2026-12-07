from dataclasses import replace
import math
import unittest

import numpy as np

from qquant.hedging import hedge
from qquant.note_pricing import Market, greek_samples, greeks, price, roll_samples
from qquant.notes import Note


class StructuredNoteTests(unittest.TestCase):
    snowball = Note("snowball", 1000, 100, 80, 110, .12, 4, (2, 4), 12)
    fcn = replace(snowball, kind="fcn")

    def test_boundary_events_and_coupon_conventions(self):
        spots = [[80, 110, 90, 90], [90, 90, 90, 90],
                 [80, 90, 95, 70], [80, 90, 95, 100], [90, 90, 95, 110]]
        np.testing.assert_allclose(self.snowball.cashflows(spots),
                                   [[0, 1020, 0, 0], [0, 0, 0, 1040],
                                    [0, 0, 0, 700], [0, 0, 0, 1000], [0, 0, 0, 1040]])
        np.testing.assert_allclose(self.fcn.cashflows(spots),
                                   [[0, 1020, 0, 0], [0, 20, 0, 1020],
                                    [0, 20, 0, 720], [0, 20, 0, 1020], [0, 20, 0, 1020]])

    def test_conditional_knock_in_state(self):
        spots = [[90, 90]]
        self.assertEqual(self.snowball.cashflows(spots, day=2, knocked_in=True).sum(), 900)
        self.assertEqual(self.snowball.cashflows(spots, day=2, knocked_in=False).sum(), 1040)

    def test_discounted_coupon_only_benchmark(self):
        market = Market(100, .03, .03, 0)
        normals = np.zeros((3, 4))
        expected = 20 * math.exp(-.03 * 2 / 12) + 1020 * math.exp(-.03 * 4 / 12)
        estimate = price(self.fcn, market, normals)
        self.assertAlmostEqual(estimate.price, expected)
        self.assertAlmostEqual(estimate.standard_error, 0)

    def test_one_day_theta_includes_coupon_and_redemption(self):
        market = Market(100, .03, .03, .001)
        normals = np.zeros((3, 1))
        estimate = price(self.fcn, market, normals, day=3)
        result = greeks(self.fcn, market, normals, day=3, vol_bump=.0005)
        self.assertAlmostEqual(result["theta_one_day"], 1020 - estimate.price)

    def test_roll_decomposes_coupon_and_event_jump(self):
        market = Market(100, .03, .01, .25)
        normals = np.random.default_rng(2).standard_normal((256, 3))
        roll = roll_samples(self.fcn, market, normals, day=1)
        np.testing.assert_allclose(roll["cashflow"], 20)
        np.testing.assert_allclose(roll["event_day_jump"], 20)
        np.testing.assert_allclose(roll["total_return_roll"],
                                   roll["ex_cashflow_theta"] + roll["cashflow"])
        np.testing.assert_allclose(roll["total_return_roll"],
                                   roll["frozen_state_theta"] + roll["event_day_jump"])

    def test_ko_roll_terminates_but_frozen_state_continues(self):
        market = Market(110, .03, .01, .25)
        normals = np.zeros((3, 3))
        roll = roll_samples(self.snowball, market, normals, day=1)
        np.testing.assert_allclose(roll["cashflow"], 1020)
        np.testing.assert_allclose(roll["total_return_roll"] - roll["ex_cashflow_theta"], 1020)
        self.assertIsNotNone(roll["event_day_jump"])
        maturity = roll_samples(self.snowball, market, normals[:, :1], day=3)
        self.assertIsNone(maturity["event_day_jump"])
        self.assertIsNone(maturity["frozen_state_theta"])

    def test_repeated_paths_have_zero_greek_sampling_variance(self):
        market = Market(100, .03, .01, .25)
        samples, _ = greek_samples(self.fcn, market, np.zeros((4, 4)))
        for values in samples.values():
            self.assertEqual(values.std(ddof=1), 0)

    def test_self_financing_hedge_ledger_and_termination(self):
        market = Market(100, .03, .01, .2)
        normals = np.random.default_rng(2).standard_normal((500, 4))
        for frequency in (None, 1, 5):
            result = hedge(self.fcn, market, [95, 110, 55, 50], normals,
                           1000, rebalance=frequency, cost_bps=5)
            self.assertEqual(result.pop("exit_day"), 2)
            pnl = result.pop("pnl")
            self.assertAlmostEqual(pnl, sum(result.values()))
            self.assertEqual(result["note_payments"], -1020)
            if frequency is None:
                self.assertAlmostEqual(pnl, 1000 * math.exp(.03 * 2 / 12) - 1020)
            else:
                self.assertLess(result["trading_costs"], 0)

    def test_rebalance_callback_records_live_targets_without_changing_pnl(self):
        market = Market(100, .03, .01, .2)
        normals = np.random.default_rng(4).standard_normal((128, 4))
        spots = [95, 110, 55, 50]
        baseline = hedge(self.fcn, market, spots, normals, 1000, rebalance=1)
        recorded = []
        result = hedge(self.fcn, market, spots, normals, 1000, rebalance=1,
                       on_rebalance=lambda day, shares: recorded.append((day, shares)))
        self.assertEqual(result, baseline)
        self.assertEqual([day for day, _ in recorded], [0, 1])

    def test_invalid_schedule(self):
        with self.assertRaises(ValueError):
            replace(self.snowball, observations=(2, 2, 4))

    def test_uncalled_knocked_in_note_agrees_with_vanilla_put(self):
        from qquant.vanilla import EuropeanOption, black_scholes
        note = replace(self.fcn, annual_coupon=0, knock_out=1e6)
        market = Market(100, .03, .01, .25)
        normals = np.random.default_rng(3).standard_normal((120_000, 4))
        put = EuropeanOption(100, 100, 4 / 12, .03, .01, .25, "put")
        benchmark = 1000 * math.exp(-.03 * 4 / 12) - 10 * black_scholes(put)
        estimate = price(note, market, normals, knocked_in=True)
        self.assertLess(abs(estimate.price - benchmark), 4 * estimate.standard_error)
