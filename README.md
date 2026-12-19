# Q-Quant Research | Structured Products Pricing and Hedging

## [VIX, realized variance and delta hedging](results/volatility/README.md)

VIX exceeded subsequent realized volatility in 91 of 108 monthly windows, yet the mean variance gap was statistically uncertain. A separate modeled call study reconciles gamma, theta, vega and hedge costs on the same index paths.

## Executive Summary

The engine prices configurable single-name Snowballs and FCNs under risk-neutral GBM, estimates Greeks and simulates issuer-side Delta hedging. Phase 1 retains the European Monte Carlo benchmark against Black–Scholes.

## Key Findings

- At **16,384 payoff evaluations**, control variates reduced synthetic European call pricing RMSE by **61.84%**, from **0.19569** to **0.07467**, against Black–Scholes.
- On the 16,384-path synthetic note benchmark, the Snowball and FCN priced at **1,005.91** and **1,008.23** per 1,000 notional.
- Across 1,024 paired synthetic realized paths and four seeds, daily Delta hedging reduced P&L standard deviation from **73.37 to 26.24** for the Snowball and **63.02 to 22.51** for the FCN. The experiment includes 5 bps one-way costs and a volatility mismatch.

## Greeks and hedge robustness

The [validation study](docs/validation-study.md) reports bump- and path-count convergence diagnostics with Monte Carlo confidence intervals, separates event-day cashflows from changes in mark, and reports paired hedge comparisons and bootstrap tail intervals.

## Research Figure

![RMSE against Black–Scholes across 32 replications per setting. At 16,384 payoff evaluations, the call control variate reduced RMSE by 61.84%. The path budget includes its independent pilot.](figures/research.svg)

RMSE against Black–Scholes across 32 replications per setting. At 16,384 payoff evaluations, the call control variate reduced RMSE by 61.84%. The path budget includes its independent pilot.

Regenerate from the repository root with `python -m pip install matplotlib==3.11.2` and `python plot_research.py`.

## Research Question

How do daily knock-in, scheduled call and coupon terms affect value and sensitivities? How much does Delta hedging change issuer P&L under a different realized volatility and explicit costs?

## Mathematical Framework

Under risk-neutral GBM, price equals the expected sum of discounted path-dependent cashflows. The [contract and model specification](docs/note-conventions.md) defines barriers, coupon schedules, redemption, Greeks and hedge accounting.

## Data & Assumptions

Experiments use synthetic inputs, flat rates, continuous dividend yield and constant volatility. The note experiment uses 63 observation days with KO and FCN coupons on days 21, 42 and 63. Its seed and terms are in [the versioned configuration](experiments/notes.json).

## Model Architecture

`qquant.notes` handles contract events, `qquant.note_pricing` handles conditional valuation and Greeks, and `qquant.hedging` maintains the self-financing hedge ledger. The vanilla pricing and GBM benchmark modules remain available.

## Experimental Design

**Initial Benchmark (64 paths).** Price each note on 16,384 risk-neutral paths and reuse normal draws across Greek bumps. Evaluate unhedged, daily and five-day policies on 64 common realized paths with 512 inner valuation paths per hedge decision.

**Extended Validation (1,024 paths).** Compare the same policies on 1,024 paired realized paths from four seeds with a fixed independent 512-path inner valuation bank. Estimate uncertainty with paired resampling of realized paths.

**Inner Monte Carlo Robustness (96 fixed outer paths).** Use a fixed stratified subset of the extended study. Cross three inner seeds with nested sample sizes of 128, 512 and 1,024, keeping outer paths and initial premiums fixed.

## Results

### Initial Benchmark (64 paths)

| Synthetic result per 1,000 notional | Snowball | FCN |
| --- | ---: | ---: |
| Price (95% MC interval) | 1,005.91 (1,004.99–1,006.83) | 1,008.23 (1,007.44–1,009.03) |
| Delta (shares) | 2.0197 | 1.5981 |
| Gamma (shares per spot unit) | −0.5349 | −0.4755 |
| Vega (cash per volatility point) | −2.7442 | −2.3621 |
| Rho (cash per 100 bp) | −1.4119 | −1.5050 |
| Total-return roll (cash for one unchanged-spot day) | 0.4489 | 0.4027 |
| Unhedged P&L standard deviation | 78.63 | 68.22 |
| Daily hedge P&L standard deviation | 26.54 | 22.63 |
| Five-day hedge P&L standard deviation | 31.02 | 25.92 |

The [full synthetic results](results/notes.json) include mean P&L, empirical 5% P&L quantiles, bump comparisons and ledger attribution.

### Extended Validation (1,024 paths)

| Policy | Snowball P&L SD | Snowball P&L 5th percentile | FCN P&L SD | FCN P&L 5th percentile |
| --- | ---: | ---: | ---: | ---: |
| Unhedged | 73.37 | −21.52 | 63.02 | −19.26 |
| Daily | 26.24 | −11.67 | 22.51 | −10.41 |
| Every five days | 37.54 | −21.27 | 32.11 | −19.15 |

The [extended results](results/hedge_validation.json) include per-seed attribution and paired bootstrap intervals conditional on one inner bank.

### Inner Monte Carlo Robustness (96 fixed outer paths)

See the [inner Monte Carlo study](docs/inner-mc-robustness.md) for Greeks, matched hedge positions and P&L distributions across nine inner settings. Across all nine settings, daily hedging improved the empirical 5th percentile versus unhedged for both products. With 128 inner draws, the five-day hedge's tail improvement changed sign across seeds. Near-KO Gamma also changed sign across 1,024-path banks.

## Validation

Tests cover barrier equality, early termination, coupons, conditional KI state, deterministic discounted cashflows, a bond-minus-put analytical benchmark and hedge reconciliation. The Phase 1 analytical and convergence checks also remain in the test suite.

## Failure Analysis

Halving the spot bump from 1% to 0.5% moved Snowball Gamma from −0.5349 to −0.3507 and FCN Gamma from −0.4755 to −0.3503. Five-day hedges had worse empirical 5% P&L quantiles than the unhedged policies in this 64-path run despite lower standard deviation.

## Reproducibility

See [Reproduce](#reproduce) for the note and original vanilla experiments.

## Limitations

The structured benchmark assumes single-name GBM, discrete monitoring, flat funding, simplified cash dividends and synthetic market inputs. See the [larger hedge and Greek study](docs/validation-study.md) for sampling uncertainty and model limitations.

## Research Status

**Single-name GBM pricing, Greeks and spot hedging implemented and tested.** See [Under Development](#under-development) for the remaining roadmap.

## Detailed Research Notes

A quantitative research project for risk-neutral valuation and hedge analysis of
Snowballs and Fixed Coupon Notes (FCNs). Phase 1 establishes the European vanilla
benchmark used to validate later pricing extensions.

### Phase 1 baseline

- `qquant/vanilla.py` defines the European contract inputs and Black–Scholes call and put prices.
- `qquant/gbm.py` implements exact lognormal and Euler terminal simulation.
- `qquant/monte_carlo.py` estimates discounted payoffs and 95% confidence intervals.
- `tests/` checks analytical references, dividend parity, deterministic limits,
  coupled time grids, antithetic standard errors, and benchmark agreement.
- `experiments/phase1.json` records the synthetic assumptions and run settings.

### Reproduce

The recorded run used Python 3.13.3 and NumPy 2.5.3. Run from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
python -m experiments.phase1
python -m experiments.notes
```

### Methodology

Under the risk-neutral measure, spot has drift `r − q` and diffusion coefficient
`σS`. Exact steps multiply spot by
`exp[(r − q − σ²/2)Δt + σ√Δt Z]`. Euler steps multiply by
`1 + (r − q)Δt + σ√Δt Z`. The terminal call or put payoff is discounted at
the flat continuously compounded rate.

The antithetic estimator treats the average of the payoffs for `Z` and `−Z`
as one independent observation. The control variate uses discounted terminal
spot and fits its coefficient on an independent pilot included in the path
budget. Its mean is `S₀ exp(−qT)` under exact sampling and the expectation of
the Euler recursion under Euler sampling. Intervals use the sample standard
error and a normal approximation. They quantify simulation uncertainty under
the chosen scheme.

The sampling study uses 32 replications per setting. The time-grid study
couples each coarse Euler simulation with the exact terminal simulation via
the same Brownian increments. The paired price difference estimates Euler
discretization bias. Exact GBM gives the same terminal spot across these coupled
grids, up to rounding. Euler can produce negative spots on coarse grids.

### Verified synthetic results

The scenario uses spot and strike of 100, one year to expiry, a 4% rate, a 2%
dividend yield, and 30% volatility. Black–Scholes prices are 12.567697 for the
call and 10.626774 for the put. All results use synthetic parameters and
simulated draws. No employer or market data were used.

| RMSE at 16,384 payoff evaluations per replication | Call | Put |
| --- | ---: | ---: |
| Plain | 0.19569 | 0.10760 |
| Antithetic | 0.15599 | 0.07718 |
| Control variate | 0.07467 | 0.07194 |

In the coupled grid study, call bias was −0.08486 at one step, +0.07364 at two
steps, and +0.01209 at 32 steps. The put's corresponding biases were −0.06066,
+0.08741, and +0.01150. The sampling study observed interval coverage from 84.4%
to 100% across settings, with 32 replications per setting. The full
[results CSV](results/phase1.csv) preserves every reported setting. The test
suite passed and a second run reproduced the CSV byte for byte in the same
environment.

### Under Development

- Heston pricing and implied-volatility calibration
- Intraday barrier corrections and multi-name structures
- Delta–Vega hedging and empirical hedge validation
- Independent model validation over broader market and stress scenarios
