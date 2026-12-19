"""Monthly VIX diagnostics and hypothetical European call hedging."""

import argparse
from math import erf, exp, log, pi, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("results/volatility")


def call(s, k, t, vol):
    """Price, delta, gamma, theta per year and vega per unit volatility."""
    if t <= 0:
        return max(s - k, 0.0), float(s > k), 0.0, 0.0, 0.0
    z = vol * sqrt(t)
    d = (log(s / k) + z * z / 2) / z
    pdf = exp(-d * d / 2) / sqrt(2 * pi)
    delta = 0.5 * (1 + erf(d / sqrt(2)))
    return (
        s * delta - k * 0.5 * (1 + erf((d - z) / sqrt(2))),
        delta,
        pdf / (s * z),
        -s * pdf * vol / (2 * sqrt(t)),
        s * pdf * sqrt(t),
    )


def hedge(path, step):
    """Long one modeled call, short delta. Opening and closing hedge trades included."""
    s, v = path.spot.to_numpy(), path.vol.to_numpy()
    days = (path.index[-1] - path.index).days.to_numpy()
    marks = [call(p, s[0], d / 365, iv) for p, d, iv in zip(s, days, v)]
    held = marks[0][1]
    traded = held * s[0]
    stock = gamma = theta = vega = lag = delta = 0.0
    for i in range(1, len(s)):
        _, d, g, th, veg = marks[i - 1]
        move = s[i] - s[i - 1]
        stock -= held * move
        delta += d * move
        lag += (d - held) * move
        gamma += 0.5 * g * move**2
        theta += th * (days[i - 1] - days[i]) / 365
        vega += veg * (v[i] - v[i - 1])
        if i == len(s) - 1 or i % step == 0:
            new = 0.0 if i == len(s) - 1 else marks[i][1]
            traded += abs(new - held) * s[i]
            held = new
    option = marks[-1][0] - marks[0][0]
    residual = option - delta - gamma - theta - vega
    scale = 10000 / s[0]
    terms = dict(
        option=option,
        stock=stock,
        gamma=gamma,
        theta=theta,
        vega=vega,
        lag=lag,
        residual=residual,
        gross=option + stock,
    )
    result = {k: x * scale for k, x in terms.items()}
    result["turnover"] = traded / s[0]
    for fee in (1, 5, 10):
        result[f"net_{fee}"] = result["gross"] - fee * result["turnover"]
    return result


def load(spx, vix):
    s = pd.read_csv(spx, index_col=0, parse_dates=True, na_values=["."]).SP500.dropna()
    v = pd.read_csv(vix, index_col=0, parse_dates=True).CLOSE / 100
    x = pd.DataFrame({"spot": s.loc["2017":"2026-01-05"]})
    x["vol"] = v.reindex(x.index)
    if (
        x.index.has_duplicates
        or not x.index.is_monotonic_increasing
        or not np.isfinite(x).all().all()
        or (x <= 0).any().any()
    ):
        raise ValueError("Check dates, prices or unmatched VIX")
    import exchange_calendars as xc

    expected = xc.get_calendar("XNYS").sessions_in_range("2017-01-01", "2026-01-05")
    if not x.index.equals(expected):
        raise ValueError("Unexpected trading calendar")
    return x


def run(x):
    rows = []
    for month in pd.period_range("2017-01", "2025-12", freq="M"):
        day = x.loc[str(month)].index[0]
        path = x.loc[day : day + pd.Timedelta(days=30)]
        days = (path.index[-1] - day).days
        if days < 26 or len(path) < 16:
            raise ValueError("Incomplete window")
        rv2 = np.square(np.diff(np.log(path.spot))).sum() * 365 / days
        iv = path.vol.iloc[0]
        for step in (1, 5):
            rows.append(
                dict(
                    start=day,
                    end=path.index[-1],
                    days=days,
                    step=step,
                    gap_pp=100 * (iv - sqrt(rv2)),
                    variance_gap=iv**2 - rv2,
                    **hedge(path, step),
                )
            )
    return pd.DataFrame(rows)


def interval(series):
    x = np.asarray(series)
    rng = np.random.default_rng(1301)
    starts = rng.integers(len(x), size=(10000, len(x) // 3, 1))
    return np.quantile(
        x[(starts + np.arange(3)) % len(x)].mean(axis=(1, 2)), [0.025, 0.975]
    )


def main(spx, vix):
    frame = run(load(spx, vix))
    OUT.mkdir(parents=True, exist_ok=True)
    frame.to_csv(OUT / "episodes.csv", index=False)
    d = frame[frame.step == 1].set_index("start")
    w = frame[frame.step == 5].set_index("start")
    series = {
        "gap_pp": d.gap_pp,
        "variance_gap": d.variance_gap,
        "daily_net5": d.net_5,
        "weekly_net5": w.net_5,
        "paired_daily_minus_weekly": d.net_5 - w.net_5,
    }
    rows = []
    for name, x in series.items():
        lo, hi = interval(x)
        rows.append(
            dict(
                metric=name,
                mean=x.mean(),
                median=x.median(),
                low=lo,
                high=hi,
                positive=(x > 0).mean(),
            )
        )
    pd.DataFrame(rows).to_csv(OUT / "intervals.csv", index=False)
    frame.groupby("step").mean(numeric_only=True).to_csv(OUT / "means.csv")
    print(pd.DataFrame(rows).round(4).to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("spx", type=Path)
    parser.add_argument("vix", type=Path)
    main(**vars(parser.parse_args()))
