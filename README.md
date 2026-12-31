# Arc Health Index + DeFi activity analytics

Two related projects on the health and determinants of activity on
"DeFi chains" — young EVM chains (Arc, Base, Ink, Robinhood) benchmarked
against mature ones (Ethereum, Arbitrum, Optimism).

1. **Arc Health Index** — a daily 0–100 composite of Arc chain
   growth/health: TVL and USDC supply (stock metrics, 30-day ratio),
   DEX volume and protocol fees (flow metrics, 7-day smoothed).
   Complete UTC days only; provisional prints are never treated as
   confirmed. Live dashboard:
   https://obafgkmrns123.github.io/arc-defi-analytics/
2. **Cross-chain DeFi activity model** — panel econometrics of what
   drives chain activity: common-factor loadings, macro-liquidity
   covariates, and whether a young chain is coupled to the market-wide
   rhythm or still in an idiosyncratic regime.

**Start with [`RESEARCH_LOG.md`](RESEARCH_LOG.md)** — dated hypotheses,
results, robustness checks, and corrections, including how the headline
claim changed under scrutiny.

## Headline result so far (with caveats)

Over Sep 15–Dec 12, 2026 (n=89), Arc's daily USD DEX-volume changes
had far lower common-factor explanatory fit than Base's (R² 0.26 vs
0.87; mature chains 0.82–0.88), driven mainly by ~10× residual
variance rather than a proportionally lower loading (β 0.64 vs 0.80).
The loading difference (−0.16) is not statistically significant under
weekday-controlled inference (HAC and corrected block bootstrap both
include zero; an earlier bootstrap CI excluding zero was withdrawn
2026-12-31 after an external code review found weekday misalignment
in resampling). In physical tx/gas terms Arc is mid-pack (tx-count
R² 0.46, gas-fee R² 0.67), and the mature-chain benchmark itself
drops materially in physical units (throughput Mgas/s: Base R² 0.69,
Ink 0.28, Optimism 0.07) — "uniquely uncoupled chain" is not
supported. Tested macro/funding/equity/token covariates add little
reliable incremental explanatory power in this daily sample.
Composition, denomination, and chain maturity remain unresolved
explanations; a frozen primary spec (CF-USD-ARCBASE-001) will be
evaluated on 2027 data. Exploratory, one launch-into-selloff regime;
all results regime-conditional. Full derivation, corrections, and
restatements in the research log.

## Layout

- `RESEARCH_LOG.md` — research-design decisions, results, related work
- `arc_index/` — Health Index computation (`compute_index.py`,
  `compute_asof.py`, `update_series.py`), checkpoint-pinned tests
- `dashboard/` — static dashboard (GitHub Pages), data in
  `data/arc_index.json`
- `panel/` — cross-chain panel builders and tests:
  - `build_panel.py` — DefiLlama daily panel, seven chains
    (TVL, DEX volume, fees, stablecoin supply)
  - `build_macro.py` — macro block (TGA, ON RRP, VIX, DXY, HY, ETH/BTC)
  - `build_growthepie.py` — growthepie physical/economics block
    (throughput, active addresses, chain/app revenue, rent, profit)
  - `build_isogram.py` — Isogram Arc physical activity
    (tx count, USDC gas, active senders), locally archived
  - `test_macro_loadings.py`, `bootstrap_loadings.py`,
    `test_throughput_loadings.py`, `test_arc_physical_loadings.py`
  - `PANEL_NOTES.md`, `MACRO_NOTES.md` — design, diagnostics, caveats
- `docs/arc-studio-package.md` — Health Index methodology and
  confirmed checkpoints

Generated CSVs/JSON and API caches are not committed (regenerable via
the builders); the Isogram archive is local state that must be backed
up, since its API caps history at 90 days.

## Data sources

- DefiLlama public API: chain TVL, stablecoin supply, DEX volume, fees.
- growthepie public API (CC BY): L2 throughput, active addresses,
  chain/app revenue, rent paid to L1, onchain profit. Arc not covered.
- Isogram public API: Arc daily tx count, USDC gas paid, active
  senders. Small third-party project, unaudited, not Circle-affiliated;
  cross-checked against explorer/DefiLlama figures (see research log).
- Macro: Treasury Fiscal Data (TGA), NY Fed (ON RRP), CBOE (VIX),
  Yahoo Finance (ICE DXY, HYG proxy).

## Standing rules

- Complete UTC days only; provisional prints never treated as confirmed.
- Pre-state hypothesis and spec; report the full grid; discoveries by
  searching are hypotheses for the next sample.
- Robustness before belief: HAC/clustered errors and block bootstrap
  where a claim rests on a t-statistic in a short sample.
- Every figure labeled: metric, scope, period, share vs growth rate,
  denominator. USD-denomination effects stated, not buried.
