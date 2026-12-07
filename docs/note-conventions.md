# Snowball and fixed coupon note conventions

This implementation specifies two single-equity, cash-settled contracts.
The observation grid is measured in business-day steps, with 252 steps per
year by default. Strike and barriers are absolute price levels. The KO and
FCN coupon schedule is configurable and includes maturity. KI is observed
each day after inception, including maturity; equality triggers a barrier.
Once triggered, the KI flag persists. Payments settle on the observation date.

| Event | Snowball | Fixed coupon note (FCN) |
| --- | --- | --- |
| KO on a scheduled observation | Par plus simple coupon accrued from inception | Par plus the scheduled period coupon |
| Maturity without KO and without KI | Par plus accrued coupon | Par plus final coupon |
| Maturity without KO after KI | Par × min(final spot / strike, 1), with zero coupon | Par × min(final spot / strike, 1) plus final coupon |
| Live scheduled observation without KO | No payment | Coupon accrued since the preceding scheduled date |

KO takes precedence at maturity. FCN coupons already paid are retained when a
later event terminates the note. The issuer pays the investor-side cashflows.
Pricing assumes a live contract immediately after any observation on the
valuation day. A mid-life caller passes the already-observed KI flag and only
the remaining spot steps. Inception is day zero with KI unset.

## Valuation and hedging

The risk-neutral GBM uses drift `r − q` and constant volatility. Each future
payment is discounted at the flat rate. The reported 95% intervals use the
sample standard error of independent path present values. The intervals
measure simulation error conditional on specified terms and model inputs.

Delta, Gamma, Vega and Rho use central differences and reuse the same normal
draws on bumped paths. Barriers, strike and observation dates stay fixed.
Delta is in shares per note, Gamma in shares per spot unit, Vega in cash per
one percentage-point volatility move, and Rho in cash per 100 bp rate move.
The original one-day Theta output is a total-return roll at unchanged spot.
The [validation study](validation-study.md) separates ex-cashflow mark change,
total return, frozen-state carry and the event-day jump.

The hedge takes the issuer's liability. It invests the initial premium,
trades stock to the investor-value Delta and funds stock purchases through
cash. The cash account earns or pays the flat funding rate. The underlying's
continuous dividend yield is approximated by beginning-of-day spot times the
daily dividend accrual times shares held. Trading fees are proportional to
absolute stock turnover, including liquidation. Each day, the simulation
accrues funding and dividends, pays the note cashflow and then rebalances or
liquidates. P&L is measured in cash when the note exits and reconciles to
premium, stock moves, funding, dividends, fees and note payments.

Out-of-model realized paths use independent physical-measure GBM scenarios
with a 4% annual spot price drift and 30% volatility. Valuation uses a 3% rate,
1% dividend yield and 25% volatility. Each policy sees the same realized paths.
The same independent inner normal bank is reused on hedge dates and across
policies. The experiment compares an unhedged funded liability, daily Delta
hedging and Delta hedging every five observation days. Every hedged policy
uses a 5 bp one-way trading fee.

## Limits

The grid does not capture intraday barrier breaches. The original experiment has 64 synthetic realized paths. The separate
validation experiment uses 1,024 paths with paired bootstrap intervals. Central
finite differences can be unstable around barriers. The base run reports a
second spot bump to illustrate this effect. Heston and calibration, multi-name
structures, continuous barrier corrections, market data validation and
Delta–Vega hedging remain separate extensions.
