# Chain panel — first build (2026-12-13)

Builder: `build_panel.py` (DefiLlama free endpoints, complete UTC days only).
Output: `chain_panel.csv`, 10,410 rows, 7 chains (Ethereum, Base, Optimism,
Arbitrum, Arc, Ink, Robinhood). Columns: date, chain, weekday, TVL (USD),
DEX volume (USD/day), fees (USD/day), stablecoin supply (USD), and 1-day
log changes for TVL/volume/fees.

Diagnostics below use data through 2026-12-12; the Dec 13 UTC bucket was
only ~3.5h past close at build time and is treated as provisional.

## Meaningful sample (first day DEX volume > $1M)

| Chain | From | n days | AC1 log volume (levels) | sd of daily log change | AC1 of log change |
|---|---|---|---|---|---|
| Ethereum | 2019-02-23 | 2,850 | 0.989 | 0.39 | -0.19 |
| Base | 2023-08-01 | 1,230 | 0.969 | 0.34 | -0.15 |
| Optimism | 2021-11-12 | 1,857 | 0.889 | — | — |
| Arbitrum | 2021-09-01 | 1,929 | 0.907 | — | — |
| Ink | 2025-03-04 | 649 | 0.676 | 0.57 | -0.21 |
| Robinhood | 2026-07-01 | 165 | 0.945 | 0.29 | -0.08 |
| Arc | 2026-07-29 | 137 | 0.911 | 0.47 | -0.11 |

Levels are near-unit-root everywhere (trend/regime-inflated), so level
regressions are spurious-regression territory even on Ethereum. Daily log
*changes* are the usable series: weak negative AC1, strong AC7 on mature
chains (Base 0.43, Robinhood 0.53 — the weekday cycle), but Arc AC7 is
-0.07: its weekly cycle has not stabilized / is swamped by launch trend.

## Common factor vs Arc idiosyncrasy

Correlation of daily log volume changes, 2026-09-15 to 2026-12-12 (89 obs,
Arc's >$10M-volume era): mature-chain pairs run 0.75–0.91 (Base–Arbitrum
0.90, Base–Ethereum 0.85). Arc vs the others: 0.26 (Ink) to 0.50 (Base,
Ethereum). A common market/weekday factor clearly exists to pool on, but
Arc's loading on it is roughly half the mature chains' — consistent with
launch-regime idiosyncrasy and/or thinner, noisier volume. Partial pooling
should shrink Arc's slopes, not impose the panel's.

## Weekday seasonality (median volume index, last 364d, 100 = median day)

Saturday trough everywhere mature: Ethereum 57, Base 58, Optimism 60,
Arbitrum 49, Ink 43; Sunday 59–71; weekdays ~100–119. Arc's weekday
medians are not reported: over any window containing its ramp, trend
confounds the weekday split.

## Caveats

- DefiLlama backfills pre-launch TVL (e.g. Base rows from 2022, Arc from
  2026-03-02); the >$1M-volume start rule is a first-pass sample screen,
  not a launch date.
- TVL and stablecoin supply are USD-denominated stocks (repricing ≠ flows).
- Fees are DefiLlama app+chain fees for the chain, not DEX-only.
- No ETH/BTC returns, gas, or incentive variables yet — next columns to add
  before any regression beyond seasonality.

## growthepie block (added 2026-12-14)

`build_growthepie.py` -> `growthepie_daily.csv` (local, regenerable):
throughput (Mgas/s), daily active addresses, txcount, chain revenue,
app revenue, rent paid to L1, onchain profit, median tx cost,
stablecoin supply, total value secured for Ethereum, Base, Ink,
Robinhood, Optimism, Arbitrum (Arc not covered by growthepie).
Complete UTC days through 2026-12-13; near-zero interior gaps (Base
6-9 missing days in Jun-Jul 2023 launch window; Robinhood app_revenue
13 gaps). Quirks: throughput is EVM-equivalent gas only; daa uniques
are period-native (weekly/monthly != sum of daily); Ethereum
throughput is saturated (~2.52 Mgas/s, sd(dlog) 0.003 in the common
window) and carries no activity signal; OP daa has incentive-scale
spikes (402k on 2026-11-09 vs ~10-38k typical). Throughput loadings
robustness: see RESEARCH_LOG.md 2026-12-14 entry and
test_throughput_loadings.py.

## Isogram Arc block (added 2026-12-14)

`build_isogram.py` -> `isogram_daily.csv` (local): Arc daily tx_count,
failed tx/rate, usdc_gas_paid, avg gas/tx, contract creations, blocks,
token transfers, active addresses (distinct senders), 2026-09-28..
2026-12-13, 77 complete days, no interior gaps (active addresses from
2026-10-01; failed/blocks/creations null on Sep 28 backfill row).
Source Isogram (third-party, unaudited, not Circle; open-source RPC
ingestion). API caps history at 90 days, so the builder archives every
fetched row in `.cache/isogram/archive.json` (merge-only; complete rows
never overwritten by partials) plus timestamped raw snapshots -- rerun
at least every ~90 days or early history is lost. Sep 27 excluded
(partial/backfill); first usable dlog is Sep 29. tx_count is physical
but not throughput (no gas-units series); usdc_gas_paid is a
monetization/physical hybrid. Cross-checks: Dec 13 active 4,937 =
explorer.arc.io figure; Dec 7 active 6,483 / tx 355,526 vs DefiLlama
snapshot 6,483 / 355,524; Dec 3 tx 560,730 / gas 5,715 USDC vs Echova
560.73K / 5.72K. Arc physical loadings: RESEARCH_LOG.md 2026-12-14
Isogram entry and test_arc_physical_loadings.py.

## TVL-quality decomposition (2026-12-15)
`build_tvl_quality.py` + `test_dex_tvl.py`. Snapshot decomposition is
current-only (DefiLlama /protocols); history uses top protocols
(>$10M now, cap 15/chain) chainTvls + historicalChainTvl, so
historical layering multiples are top-protocol approximations, not
full-universe. Chain TVL is DefiLlama's deduplicated figure and
appears to exclude CEX-category TVL (CEX protocol sum exceeds chain
TVL on Ethereum/OP/Arbitrum); protocol-sum double-counts curator/
allocator pass-through into lending and rehypothecation within
lending. End-use TVL = Lending+Dexs+Derivatives category sum (still
double-counts borrowed-and-redeposited capital). Utilization =
DefiLlama *-borrowed / supplied per venue-chain; USD AI Arbitrum
prints 346% (definition mismatch, excluded from interpretation).
Ink pre-Nov history is distorted: Veda/Sentora protocol histories
backfill ~$1.7B against ~$150-200M chain TVL (x9-11), collapsing to
x2.7 by Dec as chain TVL caught up — treat Ink layering history as
indexing artifact, levels in Dec as usable. DEX TVL history from
Dexs-category protocols >$1M (cap 25/chain); LP TVL may be
incentive-inflated. Outputs gitignored: tvl_quality_*.csv/json,
dex_tvl_daily.csv, dex_tvl_test_results.json.

## Funding + equity/token proxies (2026-12-15)
`build_proxies.py` + `test_proxies.py`; outputs gitignored
(proxies_daily.csv, proxies_test_results.json), cache
panel/.cache/proxies/. Funding: OKX BTC/ETH USDT-swap 8h prints,
daily mean annualized % (rate x 3 x 365 x 100). OKX history caps
~3 months (from 2026-09-15 at build) — rerun builder regularly or
archive, same 90-day-cap discipline as Isogram. Hyperliquid
attempted as second venue (rate-limited/incomplete Dec 15);
builder averages it in if it responds. Binance not used (user
exclusion; BNB covariate decision pending). No keyless OI history
found, so no funding x OI. Equities Yahoo daily closes
CRCL/COIN/HOOD/SECZ (SECZ = Securitize Corp, NYSE, trading, full
window coverage). Tokens UNI/AERO DefiLlama coins daily prices
(price only). Equity alignment: trading-days-only primary
(contemporaneous US close partly after UTC day = look-ahead;
lagged cleaner), forward-fill sensitivity in test.
