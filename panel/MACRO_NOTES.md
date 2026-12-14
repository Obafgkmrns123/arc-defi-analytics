# Macro block + factor loadings test — notes

Built 2026-12-13. Question: does Arc load on common/macro factors like
Base/Ethereum, or is it still in an idiosyncratic regime?
Scripts: `build_macro.py` (→ `macro_daily.csv`), `test_macro_loadings.py`
(→ `macro_loadings_results.json`). Stdlib + numpy/pandas; OLS and
Newey–West HAC implemented manually (no statsmodels). Not yet pushed to
GitHub (awaiting user approval).

## Macro block: sources, substitutions, lags

FRED (`fredgraph.csv`) was **unreachable from this VM** (connection
timeout, zero bytes, verified 2026-12-13) and Stooq disconnected;
DBnomics does not mirror these FRED series. Substitutions, all keyless:

| Variable | Source used | Intended | Note |
|---|---|---|---|
| `tga_mn` | Treasury Fiscal Data API, DTS TGA closing balance, $mn | same | Published next business day → lagged 1 obs in regressions. API quirk: value sits in `open_today_bal`; `close_today_bal` is null. Series starts 2022-04-18 in this endpoint. Dec 10, 2026: $805.5bn |
| `rrp_usd` | NY Fed markets API, ON RRP accepted, $ | FRED RRPONTSYD | Same concept, official source. RRP nearly drained: $0.38bn Dec 11, 2026 |
| `vix` | CBOE official VIX history, close | FRED VIXCLS | Same underlying |
| `dxy` | ICE DXY (DX-Y.NYB) via Yahoo | Fed broad dollar DTWEXBGS | **Narrower**: 6 currencies, ~58% EUR. Label ICE DXY |
| `hyg_usd` | HYG ETF close via Yahoo | ICE HY OAS BAMLH0A0HYM2 | **Proxy**: price return mixes spread + duration; HYG down ≈ spreads wider |
| `eth_usd`, `btc_usd` | DefiLlama coins chart, UTC daily | same | ETH $1,449 Dec 12, 2026 (selloff regime) |
| — | **dropped** | WRESBAL reserves (weekly) | FRED unreachable, no keyless substitute found; TGA+RRP carry the flow signal |

Alignment: UTC calendar dates; US closes ≈21:00 UTC same date vs crypto
full UTC day (approximation). Business-day series stored as published,
no forward-fill; changes computed on each series' own consecutive
observations. Complete days only. Prediction-market covariates
(Kalshi/Polymarket Fed expectations) approved in principle, **not in
this pass** — history collection is a later step.

## Design

Dep. var.: daily Δlog DEX volume (Δlog fees = robustness). Spec A:
leave-own-out mean Δlog volume of the other 6 chains + weekday dummies.
The LOO factor is endogenous by construction — β is a **loading**
(co-movement), not a causal effect. Spec A′: ETH log return instead
(more plausibly exogenous; sign interpretable). Spec B: A + ΔTGA lagged
($100bn), ΔRRP ($100bn), Δlog DXY, Δlog HYG, ΔVIX; business days only.
Newey–West SEs (Bartlett, NW94 plug-in lag). Common window
2026-09-15–2026-12-12 (89 obs; 60 business days in spec B) for all 7
chains; full sample for Base/Ethereum. Pooled Arc+Base interaction,
day-clustered SEs (89 clusters), tests β_Arc − β_Base directly.

## Results — common window, Δlog volume

| Chain | A: LOO β (SE) | R² | A′: ETH-ret β (SE) | R² | B: LOO β (SE) | R² |
|---|---|---|---|---|---|---|
| Ethereum | 1.096 (0.070) | 0.852 | −0.548 (0.979) | 0.410 | 1.120 (0.099) | 0.811 |
| Base | 0.795 (0.041) | 0.868 | −1.112 (0.710) | 0.405 | 0.746 (0.064) | 0.807 |
| Arbitrum | 1.366 (0.059) | 0.878 | −1.681 (1.058) | 0.400 | 1.472 (0.093) | 0.835 |
| Optimism | 0.813 (0.054) | 0.805 | −1.950 (0.726) | 0.418 | 0.837 (0.075) | 0.742 |
| Ink | 1.255 (0.151) | 0.655 | −1.966 (1.226) | 0.414 | 1.049 (0.241) | 0.529 |
| **Arc** | **0.636 (0.147)** | **0.259** | **−2.425 (1.026)** | 0.117 | **0.505 (0.205)** | **0.237** |
| Robinhood | 0.386 (0.052) | 0.817 | +0.265 (0.617) | 0.673 | 0.350 (0.047) | 0.781 |

n=89 (A, A′), n=60 (B). Δlog-volume sd in window: Arc 0.429, Base 0.320,
Ethereum 0.436. Corr(Arc, Base) = corr(Arc, Ethereum) ≈ 0.50.

**Pooled test:** β_Base = 0.859, β_Arc − β_Base = **−0.297 (SE 0.081,
t = −3.66)** → Arc's common-factor loading is significantly below
Base's in this window. But the sharper fact is R²: the common factor +
weekday explains 81–88% of mature-chain Δlog-volume variance vs **26%
for Arc** (24% with macro added). Robinhood is the control case: low β
(0.386) but R² 0.82 — a quiet chain tightly coupled to the factor.
Arc is the opposite: moderate β, mostly idiosyncratic variance.

**ETH-return spec nuance:** β is negative everywhere in this window
(volume rises on down days — selloff-driven trading, Dec 3–6), and
Arc's is the *most* negative (−2.43, t=−2.36). Arc is not insulated
from market stress; its volume responds to selloffs at least as much
as Base's. "Idiosyncratic" here means variance share, not immunity.

**Macro coefs (spec B):** mostly insignificant, signs inconsistent
across chains. The few |t|>2 (Base ΔRRP +1.17 t=2.67 — wrong sign for
the liquidity story and RRP is nearly drained, so the series is tiny
and noisy; Base Δlog DXY −11.4 t=−2.83; Robinhood Δlog DXY −14.8
t=−2.42) sit inside what multiple testing predicts: 35 macro coefs,
~2 false positives expected at 5%. No macro variable is significant
for Arc (all |t| ≤ 1.3). Adding macro does not close Arc's R² gap
(0.259 → 0.237 on the smaller business-day sample).

**Fees robustness (spec A):** Arc β 0.352 (0.168), R² 0.125 vs Base
1.005 (0.155), R² 0.646; Ethereum 0.544 (0.141), R² 0.716. Same
conclusion, stronger.

**Full sample:** LOO β Ethereum 0.437 (0.064), n=1,929 (2021-09–);
Base 0.426 (0.066), n=1,230 (2023-08–). Not comparable to window βs:
the LOO factor's composition changes as chains launch (early factor ≈
Ethereum/Arbitrum/Optimism only), and full-sample R² (0.54/0.39) is
well below the common window's — the Sep–Dec 2026 window is an
unusually common-factor-dominated regime (selloff), which flatters
mature-chain R² and may exaggerate Arc's relative idiosyncrasy.

**Weekly liquidity:** Δlog weekly volume on weekly ETH return, ΔTGA,
ΔRRP ($100bn). Base full sample (n=175 wks): ΔTGA β −0.055 (t=−1.90) —
right sign (TGA rebuild drains → volume down), marginal. Ethereum
(n=242): ΔTGA ≈ 0, ΔRRP −0.026 (t=−1.59). Arc common window has 12
weeks — too few to estimate; Arc full (n=27) nothing significant.
Weekly R² ≤ 0.03 for mature chains: liquidity levels explain almost
none of weekly volume variance even where the sign is right.

## Verdict

In Sep 15–Dec 12, 2026 Arc was **predominantly idiosyncratic in
variance terms**: common-factor β 0.64 vs Base 0.80 / Ethereum 1.10
(difference vs Base significant, t=−3.66), and only ~26% of its daily
Δlog-volume variance is common-factor + weekday vs 81–88% for mature
chains; macro changes add nothing detectable for Arc. Two qualifiers:
(1) Arc volume still spikes on market selloffs (ETH-return β −2.4,
most negative of the seven) — coupled in tails, idiosyncratic in
normal variance; (2) the window is one regime (launch aftermath +
selloff, ETH ≈ $1,449 by Dec 12) with 89 obs and far fewer effective
independent draws given volatility clustering — treat βs as
regime-conditional, and re-estimate as Arc history lengthens. No causal
claim: LOO β is co-movement; macro coefs are conditional correlations
with US-close/UTC-day timing slippage.

## Robustness: moving-block bootstrap (2026-12-14)

`bootstrap_loadings.py`: 2,000 circular moving-block resamples of days
(all chains resampled together, preserving cross-chain correlation and
within-block serial dependence; leave-own-out factor recomputed each
draw; seed 20261214), block lengths 7 and 14 days.

Specification note: the bootstrap estimates Arc and Base betas in
separate regressions, each with its own weekday effects, giving a point
difference of **−0.159** (Arc 0.636, Base 0.795). The pooled interaction
spec above constrains weekday effects to be common across chains and
gives −0.297; part of that larger magnitude is the constraint loading
Arc's differing weekday pattern onto the interaction. The
separate-regression difference is the more conservative estimand.

Against that conservative point estimate:

- Block = 7 days: SE(diff) 0.108, 95% percentile CI [−0.50, −0.09],
  P(diff ≥ 0) = 0.004.
- Block = 14 days: SE(diff) 0.128, 95% CI [−0.53, −0.04],
  P(diff ≥ 0) = 0.013.

Bootstrap SEs for the individual betas (Arc 0.10–0.12, Base ~0.03) are
smaller than the HAC SEs (0.15, 0.04): HAC was the conservative choice
for Arc, not flattering. Sign and significance of the Arc–Base loading
gap survive resampling at either block length; the interval is wide, as
89 days deserves. Honest magnitude: Arc's loading is roughly 0.16–0.30
below Base's depending on specification.

## Caveats

- Effective sample ≪ 89: volatility clustering + overlapping weekday
  structure; HAC helps, doesn't cure.
- LOO factor endogeneity: reflection problem; β comparisons across
  chains are still meaningful as relative loadings.
- Multiple testing across 7 chains × 5 macro vars; isolated |t|≈2–3
  results should not be quoted without that context.
- Proxies: ICE DXY ≠ broad dollar; HYG ≠ HY OAS; reserves dropped.
- DefiLlama volume is reported DEX volume (wash/incentive distortion
  possible, chain-specific — itself a source of idiosyncratic variance,
  especially on a young chain with incentive programs).
- Next steps: prediction-market expectation changes (Kalshi/Polymarket)
  as surprise covariates; partial pooling across chains; event studies
  (FOMC/CPI windows) where identification is cleaner.
