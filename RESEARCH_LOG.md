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

## Related work (surveyed 2026-12-14)

Measurement infrastructure:
- growthepie — Ethereum L2 fundamentals (activity, value locked,
  economics incl. rent paid to L1 and onchain profit, convenience),
  30+ chains, free API, CC BY. Category structure close to our
  Capital/Activity/Monetization/Users split. Chains pay for depth of
  coverage; inclusion not neutral.
  https://www.growthepie.com/answers/fastest-growing-ethereum-l2
- L2BEAT / ETHBEAT — rollup risk and maturity: Stages framework,
  risk rosette, Total Value Secured (vs DefiLlama TVL). Open source;
  every assessment a file in github.com/l2beat/l2beat.
  https://production.previews.l2beat.com/l2beat-is-now-ethbeat
- Artemis — standardized chain/protocol fundamentals with published
  definitions across 112 chains (DAU vs CHAIN_DAU, FEES vs CHAIN_FEES).
  https://www.artemis.ai/docs/artemis-api/metrics/chains
- Pharos — 0-100 composite Chain Health Score (stablecoin-focused:
  quality, chain environment via L2BEAT, concentration HHI, peg
  stability), versioned methodology. Closest composite-index analogue.
  https://pharos.watch/docs/chain-health/

Academic / practitioner, adjacent:
- Brigida, "Does Ecosystem Activity Validate TVL?" (Oct 2026) —
  weekly sorts on TVL/mcap x activity ratios; nothing survives
  multiple-testing correction. Caution for health-index -> return
  claims. DefiLlama + Artemis, block bootstrap.
  https://arxiv.org/html/2610.36274v1
- Eziz, "Layer-2 Adoption and Ethereum Mainnet Congestion" —
  regime-aware error-correction model, 1,245-day panel across
  London/Merge/Dencun. Closest design cousin (panel, regimes,
  explicit estimand). https://arxiv.org/html/2512.14724
- "What Drives Liquidity on Decentralized Exchanges?" (Uniswap,
  Sep 2024) — determinants of market depth; gas, volatility, fee
  revenue, competitor share. https://arxiv.org/html/2410.19107v2
- Greenfield Capital, DeFi Fundamentals Report (Nov 2025) — random
  forest, 77 protocols, Artemis panel 2021-2025. Practitioner ML;
  useful variable list.
  https://greenfieldcapital.com/wp-content/uploads/2025/11/202511_Greenfield_DeFi_Fundamentals_Report.pdf

Gap noted 2026-12-14: no located work doing cross-chain panel
econometrics of activity determinants with macro covariates,
common-factor loadings, and idiosyncrasy/regime testing for young
chains. Literature splits into dashboards (measurement without
estimation), return prediction, and pool-level microstructure.

### 2026-12-14 — growthepie block added; throughput robustness
Rationale: USD DEX volume conflates activity with token prices (all
chains share the ETH-price factor); growthepie throughput (Mgas/s,
EVM-equivalent gas) is a physical activity measure, and its revenue
decomposition (chain revenue vs app revenue vs rent paid to L1 vs
onchain profit) separates who captures the fee. Builder:
panel/build_growthepie.py (keyless API, CC BY, cached raw JSON,
complete UTC days; CSV local/regenerable). Coverage: Ethereum (from
2020), Base (2023-06), Ink (2024-12), Robinhood (2026-06; rent/TVS
from 2026-04/05), Optimism (2021-11), Arbitrum (2021-05/08); all
through 2026-12-13, near-zero interior gaps. Arc is NOT in the
growthepie catalogue (not an Ethereum L2) — this block cannot test
Arc directly.

Robustness (panel/test_throughput_loadings.py; same design as spec A:
LOO factor, weekday dummies, NW HAC; window 2026-09-15..2026-12-12,
n=89; LOO over the six covered chains, USD spec re-estimated on the
same universe): throughput R2 Base 0.69 (beta 0.76), Arbitrum 0.57
(1.49), Robinhood 0.65 (0.89), Ink 0.28 (0.64), Optimism 0.07 (0.11,
n.s.), Ethereum ~0 (throughput saturated at ~2.52 Mgas/s, sd(dlog)
0.003 — uninformative). USD-volume R2 on same universe: 0.71-0.88.
DAA loadings weak everywhere (R2 <= 0.34; OP daa spikes to 402k in
Nov vs ~10-38k typical — incentive/sybil noise).

Verdict: mature-chain coupling is partly denomination/common-price
factor — physical coupling is materially weaker, and Optimism/Ink
look idiosyncratic in throughput terms — but Base/Arbitrum/Robinhood
remain substantially coupled (R2 ~0.6-0.7) without the dollar. The
Arc USD-volume R2 (0.26) is no longer clearly an outlier against
physical-measure benchmarks (Ink throughput 0.28, OP 0.07); whether
Arc itself would couple more or less in physical terms is untestable
until an Arc throughput/DAA source exists (own RPC indexing is the
candidate). Do not quote cross-measure R2 comparisons without this
caveat.
