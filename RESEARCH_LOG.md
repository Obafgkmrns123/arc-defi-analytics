# Research log

Dated record of research-design decisions: variables added/dropped,
specification changes, and why. Purpose: reconstruct what we believed
when, audit the path from hypothesis to result, and avoid quietly
re-litigating settled choices.

## Standing rules (agreed 2026-12-14)

- A variable earns its place by: stated mechanism before looking at the
  data; incremental explanatory power out-of-sample or in a held-out
  window; stability across subperiods and chains; data quality
  (release lags, revisions, proxy vs actual).
- Pre-state hypothesis and spec before running. Report the full grid,
  not just significant cells. Anything discovered by searching is a
  hypothesis for the next sample, not a finding in this one.
- Robustness before belief: HAC/clustered errors and block bootstrap
  where a claim rests on a t-statistic in a short sample.
- Complete UTC days only; provisional DefiLlama prints never treated
  as confirmed. Label every figure (metric, scope, period, share vs
  growth rate, denominator).

## Entries

### 2026-12-13 — Panel built
Daily panel for the seven Aero chains (Ethereum, Base, Optimism,
Arbitrum, Arc, Ink, Robinhood) from DefiLlama: TVL, DEX volume, fees,
stablecoin supply; complete UTC days. Builder + notes in `panel/`.
Generated CSVs not committed (regenerable). Diagnostics: Arc 137 days
since first >$1M DEX volume vs Base 1,230, Ethereum 2,850; log-volume
levels near-unit-root everywhere, so changes are the usable series.

### 2026-12-13 — Macro block added; loadings test
Hypothesis (pre-stated): does Arc load on macro/common factors like
Base, or is it in an idiosyncratic regime? Macro block: TGA (Treasury
Fiscal Data, lagged for publication delay), ON RRP (NY Fed), VIX
(CBOE), ICE DXY and HYG via Yahoo (proxies for broad dollar / HY OAS;
FRED unreachable, bank reserves dropped — no keyless source), ETH/BTC
returns (DefiLlama). Prediction-market expectation series
(Kalshi/Polymarket) approved as covariates in principle, deferred to
a later step.

Result (common window 2026-09-15–2026-12-12, n=89, daily Δlog DEX
volume, weekday dummies, Newey–West SEs): Arc common-factor β 0.64
(0.15), R² 0.26, vs Base β 0.80 (0.04), R² 0.87, Ethereum β 1.10,
R² 0.85. Macro variables: nothing detectable for Arc; scattered
significance elsewhere consistent with multiple testing. ETH-return
β most negative for Arc (−2.43): tail-coupled, idiosyncratic in
normal variance. One launch-into-selloff regime; verdict is
regime-conditional. Macro block on notice but retained: absence of
evidence in 89 crash-regime days is not evidence of absence; weekly
horizons not yet well tested.

### 2026-12-14 — Block-bootstrap robustness
2,000 moving-block resamples (7/14-day blocks, chains resampled
together). Separate-regression Arc−Base β difference −0.159 (pooled
interaction −0.297 constrains weekday effects common across chains;
separate is the conservative estimand). 95% CIs [−0.50,−0.09] and
[−0.53,−0.04]: sign and significance survive resampling. Bootstrap
SEs slightly smaller than HAC; HAC retained as the conservative
default.

### Open items
- Prediction-market expectation-revision covariates (Kalshi/Polymarket
  Fed probabilities; changes, not levels).
- Rolling 90-day coupling R² for Arc as maturation metric; re-estimate
  loadings as post-launch, non-crash history accumulates.
- Partial-pooling model with Arc as shrunk unit (panel structure).
- Weekly-horizon liquidity (TGA) specification with adequate sample.
