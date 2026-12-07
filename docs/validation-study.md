# Greeks and hedge validation study

This study uses the synthetic contracts and model inputs in
[the versioned configuration](../experiments/notes.json).

## Bump-size and path-count study

The study uses 2,048, 8,192 and 32,768 nested Monte Carlo paths at inception,
at the KO barrier before the first scheduled observation and just above
the daily KI barrier. The spot bumps are 0.25%, 0.5%, 1% and 2%. Corresponding
volatility bumps are 0.25, 0.5, 1 and 2 percentage points, and rate bumps are
2.5, 5, 10 and 20 bp. Each sensitivity reuses path normals across its own
bumped valuations. The normal-approximation 95% intervals use the sample
standard error of the *paired pathwise finite differences*. They estimate
sampling uncertainty at each bump. They do not measure finite-bump bias,
the existence of a point derivative at a barrier or model uncertainty.
Overlapping nested-path results are dependent.

| Inception Snowball Gamma, 32,768 paths | Estimate | Monte Carlo SE | 95% interval |
| --- | ---: | ---: | ---: |
| 0.25% | −0.742 | 1.395 | [−3.475, 1.992] |
| 0.5% | −0.296 | 0.499 | [−1.274, 0.682] |
| 1% | −0.541 | 0.175 | [−0.885, −0.198] |
| 2% | −0.480 | 0.062 | [−0.601, −0.359] |

The smaller bumps have much larger simulation error. A larger bump can
stabilize the estimate while averaging the price over a wider spot range.
The results do not establish point-Gamma convergence. The
[complete grid](../results/greek_stability.csv) includes Delta, Gamma, Vega
and Rho for both products.

## Theta and event-day roll

At unchanged spot, let `V` be today's live valuation, `W` tomorrow's
post-event continuation value, `C` tomorrow's cashflow and `F` the
counterfactual tomorrow value with the next observation suppressed and
the observed KI flag frozen. `W` is zero after termination.

| Measure | Definition | Interpretation |
| --- | --- | --- |
| Ex-cashflow theta | W − V | Change in the ex-cashflow mark, including state changes |
| Total-return roll | W + C − V | Change including the cash paid on the observation day |
| Frozen-state theta | F − V | Uneventful one-day carry proxy at fixed spot |
| Event-day jump | W + C − F | Cash and post-event mark effect relative to the frozen-state roll |

The sum of the frozen-state theta and event-day jump is total-return roll.
Cashflows and marks are expressed in their respective observation-day cash
units, with no additional one-day discount applied to this scenario.
The frozen-state comparator and event jump are undefined at final maturity,
where suppressing final settlement leaves no future contract. The other
components remain well-defined. The legacy `theta_one_day` result is the
total-return roll.

For the Snowball at the KO barrier before the first observation, the
[roll output](../results/theta_rolls.json) shows a **−1,017.51** ex-cashflow
mark change and **1,011.67** cash settlement. Total-return roll is **−5.85**,
comprising **6.30** frozen-state carry and **−12.15** event jump (rounded).

## Paired hedge study

Four independent physical-path seeds generate 256 paths each. Every policy
within each product is evaluated on the same 1,024 realized paths, with
the benchmark premium and a fixed independent 512-path inner valuation
bank. Hedged strategies pay 5 bp one-way. P&L is cash at the note's exit.
The paired percentile bootstrap resamples matched realized paths 2,000 times
and conditions on the valuation bank and synthetic market assumptions.

| Product | Policy | Mean P&L | P&L SD | P&L 5th percentile |
| --- | --- | ---: | ---: | ---: |
| Snowball | Unhedged | 10.73 | 73.37 | −21.52 |
| Snowball | Daily | 10.99 | 26.24 | −11.67 |
| Snowball | Every five days | 12.41 | 37.54 | −21.27 |
| FCN | Unhedged | 9.02 | 63.02 | −19.26 |
| FCN | Daily | 9.50 | 22.51 | −10.41 |
| FCN | Every five days | 10.70 | 32.11 | −19.15 |

The daily-minus-unhedged change in the marginal 5th percentile was **+9.85**
for the Snowball (95% paired bootstrap interval **[8.16, 11.17]**) and **+8.86**
for the FCN (**[7.46, 9.89]**). The intervals for the mean P&L difference
included zero. The 5th percentile of *pathwise P&L differences*, a separate
metric from the difference of marginal percentiles, was negative for both
daily hedges. A tighter distribution can give up substantial upside on some
paths. The [full results](../results/hedge_validation.json) include per-seed
checks, ledger reconciliation and daily versus five-day comparisons.

## Reproduce

```sh
python -m unittest discover -s tests -v
python -m experiments.validation greeks
python -m experiments.validation hedge --jobs 4
```
