# What does a positive VIX gap tell a hedger?

**VIX exceeded subsequent realized volatility in 91 of 108 monthly windows.** The mean gap was 3.41 volatility points. A few large reversals changed the picture in variance units. The average squared-volatility gap was 0.0050 and its 95% block interval included zero. The observed frequency alone gives little guidance about the profitability of selling options.

![Observed volatility gaps and hypothetical long-call hedge costs](volatility.png)

## Observed index study

Use the first exchange session of each month from January 2017 through December 2025. Compare the [Cboe VIX close](https://www.cboe.com/tradable-products/vix/) divided by 100 with the square root of annualized realized variance from [S&P 500 price index closes](https://fred.stlouisfed.org/series/SP500). Sum squared log changes through the last trading close on or before day 30 and multiply by 365 divided by elapsed calendar days. Actual windows span 27–30 days, averaging 29.54. The calendar check requires every XNYS session.

| Statistic | Mean | Median | 95% interval for mean |
|---|---:|---:|---:|
| VIX minus realized volatility, percentage points | 3.41 | 4.39 | 1.47 to 5.01 |
| Squared VIX minus realized variance, decimal units | 0.0050 | 0.0110 | −0.0123 to 0.0165 |

The window starting March 2, 2020 recorded a **−61.95 point** gap. Squaring magnifies the impact of such outcomes. These ex-post spreads proxy variance compensation imperfectly. They include forecast errors, horizon mismatch, discrete sampling and different market closing conventions. No swap strikes, option quotes or executable prices enter the calculation.

## Hypothetical long-call hedge

For each window, buy one European call struck at initial spot and settle at intrinsic value on the final close. Use Black–Scholes with zero rates and dividends and the current VIX as a flat volatility input at every mark. An index-wide volatility measure cannot recover the contract's actual implied volatility or skew. This simplifying assumption affects premium, delta and vega. The index hedge assumes fractional trading at the close, with no basis, latency, financing or option bid–ask costs.

| Average per episode | Daily delta | Every fifth session |
|---|---:|---:|
| Gross P&L, bp of initial spot | −36.74 | −37.85 |
| Absolute hedge turnover / initial spot | 2.326 | 1.748 |
| After 1 bp per side | −39.07 | −39.60 |
| After 5 bp per side | −48.37 | −46.60 |
| After 10 bp per side | −60.00 | −55.34 |

Daily rehedging added 1.11 bp before costs. Extra turnover absorbed that advantage at approximately 1.93 bp per side. At 5 bp the paired daily-minus-fifth-session difference was −1.77 bp with a 95% interval of −9.50 to +5.89. The sample cannot reliably rank the schedules. Results are hypothetical P&L per initial index notional. No portfolio capital, margin or compounded strategy return is modeled.

## Reconcile the daily hedge

The option earned 27.52 bp and the short delta hedge lost 64.26 bp. Using previous-close Greeks, the same gross P&L decomposes into **+75.96 gamma, −106.57 theta, −0.31 vega and −5.82 residual** bp. The residual captures higher-order, cross and discrete effects. For less frequent trading the change in delta since the last hedge contributes another −1.11 bp. Opening and closing hedge trades are included. Tests independently verify Greeks by finite differences and check both P&L identities.

[Monthly diagnostics](episodes.csv) · [Average attribution](means.csv) · [Bootstrap intervals](intervals.csv)

All intervals use 10,000 circular three-month block draws with seed 1301. Hedge comparisons use matched episodes. Some windows overlap. The study is retrospective and the intervals do not address model misspecification. A tradable study needs timestamped contract bid/ask, expiry and settlement conventions, financing, dividends and synchronized hedge quotes.

## Reproduce

Run from the repository root. The FRED download is a rolling series. Retain a licensed local snapshot covering the required dates before the start rolls off. Only derived diagnostics are included here.

```bash
python -m pip install -e '.[study]'
curl -fsSL 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500' -o ../spx.csv
curl -fsSL 'https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv' -o ../vix.csv
python -m experiments.volatility ../spx.csv ../vix.csv
python -m experiments.plot_volatility
python -m unittest discover -s tests
```
