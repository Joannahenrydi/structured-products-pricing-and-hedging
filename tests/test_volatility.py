import unittest

import numpy as np

try:
    import pandas as pd
except ImportError as exc:
    raise unittest.SkipTest("Install the study extra for volatility tests") from exc

from experiments.volatility import OUT, call, hedge, interval


class VolatilityTests(unittest.TestCase):
    def test_greeks(self):
        s, k, t, v = 100, 102, 0.2, 0.23
        p, d, g, th, veg = call(s, k, t, v)
        up, down = [call(s + h, k, t, v)[0] for h in (0.01, -0.01)]
        self.assertAlmostEqual(d, (up - down) / 0.02, 6)
        self.assertAlmostEqual(g, (up + down - 2 * p) / 0.0001, 6)
        self.assertAlmostEqual(
            veg,
            (call(s, k, t, v + 0.00001)[0] - call(s, k, t, v - 0.00001)[0]) / 0.00002,
            5,
        )
        self.assertAlmostEqual(
            th,
            (call(s, k, t - 0.00001, v)[0] - call(s, k, t + 0.00001, v)[0]) / 0.00002,
            5,
        )

    def test_no_rehedge(self):
        x = pd.DataFrame(
            {"spot": [100, 105, 110], "vol": [0.2, 0.3, 0.4]},
            index=pd.date_range("2020-01-01", periods=3),
        )
        p, d, *_ = call(100, 100, 2 / 365, 0.2)
        r = hedge(x, 5)
        self.assertAlmostEqual(r["gross"], 100 * (10 - p - 10 * d))
        self.assertAlmostEqual(r["turnover"], 2.1 * d)

    def test_attribution(self):
        x = pd.read_csv(OUT / "episodes.csv")
        self.assertEqual(len(x), 216)
        np.testing.assert_allclose(
            x.gamma + x.theta + x.vega + x.lag + x.residual, x.gross, atol=1e-9
        )
        np.testing.assert_allclose(
            x.option + x.stock - 5 * x.turnover, x.net_5, atol=1e-9
        )
        self.assertTrue(x.days.between(27, 30).all())

    def test_intervals(self):
        np.testing.assert_allclose(interval(np.ones(108)), [1, 1])
