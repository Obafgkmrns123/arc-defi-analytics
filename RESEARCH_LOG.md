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

### 2026-12-14 — Isogram Arc block added; Arc physical loadings
Rationale: the growthepie entry left Arc untestable in physical units.
Isogram (github.com/only1angelnath/isogram; Arc Mainnet Microgrants
project, third-party, unaudited, not Circle) ingests Arc RPC into
daily rollups served free (isogramapi.onrender.com): tx count, USDC
gas paid, active senders, blocks, etc. Builder panel/build_isogram.py
archives all fetched rows locally (merge-only) because the API caps
history at 90 days; CSV local/regenerable from archive. Coverage
2026-09-28..2026-12-13 complete days (Sep 27 partial/backfill
excluded; active addresses from Oct 1). Validation: Dec 13 active
addresses 4,937 exactly matches explorer.arc.io (via Registrai);
Dec 7 active 6,483 / tx 355,526 vs DefiLlama snapshot 6,483 /
355,524; Dec 3 tx 560,730 / gas 5,715 USDC vs Echova complete-day
560.73K / 5.72K; blocks/day ~171k (0.505s) vs explorer ~0.5s.
Usable-but-verify; tx count != throughput (no gas-units series), USDC
gas paid is a monetization/physical hybrid.

Loadings (panel/test_arc_physical_loadings.py; same design, LOO
factor over 7-chain universe, weekday dummies, NW HAC; window
2026-09-29..2026-12-12, n=75, active addresses n=72): tx-count R2
Robinhood 0.79, Base 0.76, Ethereum 0.63, Arbitrum 0.59, Arc 0.46
(beta 0.95, SE 0.16), Ink 0.15, Optimism 0.14. Gas-fees R2 Arc 0.67
(beta 0.58, SE 0.04), mid-pack (others 0.58-0.75). Active addresses
uncoupled everywhere (Arc R2 0.17, beta -0.06 n.s.; max 0.31).
Block bootstrap (7/14d, 2000 reps): Arc tx beta 95% CI
[0.61,1.22]/[0.67,1.21], Arc R2 CI [0.24,0.65]/[0.26,0.63],
Arc-Base beta diff -0.13, CI includes 0 (P(diff>=0) ~0.08).

Current best statement of the claim: Arc is idiosyncratic in USD
DEX-volume terms like-for-like (R2 0.26 vs 0.71-0.88 same-universe),
but in physical tx/gas terms it is mid-pack -- more coupled than Ink
and Optimism, less than Base/Robinhood, and not significantly below
Base in tx beta. "Uniquely uncoupled chain" is not supported; the
idiosyncrasy is measure- and window-specific (launch-into-selloff,
DEX-volume composition), not a chain-wide trait. Caveats: shorter
window (from Sep 29, post launch-spike), tx mix/spam differs across
chains, Isogram unaudited. Rolling coupling R2 remains the maturation
metric to watch; rerun builder before the 90-day cap bites in January.

### 2026-12-14 — Isogram provenance correction
Isogram is a solo pseudonymous project (GitHub only1angelnath, repo
created 2026-09-22). Built for the Arc Mainnet Microgrants program
(20 x 500 USDC, decisions by 2026-10-21) but not among the twenty
winners listed by a participant; no Circle funding or vetting should
be assumed. Data validation stands on cross-checks, not provenance.

### 2026-12-15 — TVL-quality decomposition; DEX TVL explanatory test
Hypothesis (user): much of small/newer-chain TVL is cash parked in
low-risk venues inflating headline numbers. Method: DefiLlama
category decomposition (snapshot, 7 chains), layering multiple =
protocol-sum / chain TVL, curator+allocator and CEX shares, lending
utilization (borrowed/supplied), end-use TVL (Lending+Dexs+
Derivatives), top-protocol history Sep-Dec 2026.
Findings (Dec 15 snapshot): layering Ink x2.67 (curator/allocator
62% of protocol sum, DEX 3%), Arc x2.19 (CEX 35% — Binance wallets
$428M, indexed from Oct 22; DEX 2%; stablecoin supply 3.4x chain
TVL), Robinhood x1.78 (curator 35%, DEX 10%), Base x1.74 (DEX 9%,
128 protocols >$1M vs Ink 8 / Arc 16). Ethereum x5.95 is mostly
CEX-category exclusion from chain TVL, not comparable. Utilization
contradicts pure parking on Ink: Tydro 79% borrowed/supplied
($521M/$662M), Robinhood Morpho 62%, Base Morpho 56%/Aave 72%;
Arc is the parked case: Morpho 25%, Aave V4 40%. History: Robinhood
layering stable ~1.5-1.7, DEX share fell 16%->9% Sep-Dec; Arc
layering rose 1.28 (Oct 1) -> 2.15 (Dec 10) on Binance CEX indexing,
curator share fell; Ink history distorted by curator backfill.
Verdict: parked/layered characterization holds for Arc (CEX +
idle stablecoins + low utilization) and for Ink's *structure*
(single-venue, curator pass-through) but not Ink utilization;
Robinhood intermediate. Tydro TVL as INK pre-TGE indicator is
largely Kraken-vault pass-through supply, though borrow demand is
real (79%). Arc Health Index Capital leg overstates ecosystem
capital: recommend (not implemented) ex-CEX / end-use variant or
utilization-weighted TVL. Loadings: TVL-based specs inherit
indexing events (Binance Oct 22) as spurious jumps.
DEX TVL addendum: DEX TVL + share-of-end-use series built;
turnover (vol/DEX TVL, median Sep15-Dec12) Base 1.32x/day,
Robinhood ~1.7 recent, Arc 0.84, Arbitrum 0.78, OP 0.74,
Ethereum 0.37, Ink 0.07 (window median; 0.52 last 7d — Nado ramp).
Explanatory test (lagged dlog DEX TVL / DEX share level beyond
common factor + dlog chain TVL + weekday, HAC, n~88): incremental
R2 <=0.02 for volume everywhere except Ink +0.017 (coef negative);
fees scattered significant coefs with mixed signs, dR2 <=0.065
(Arbitrum). 28 cells, sign inconsistency = no reliable incremental
explanatory power at daily frequency in this window. DEX share is
a composition descriptor, not (yet) a model variable. Caveat:
incentive-inflated LP TVL; DEX TVL coverage cap 25 protocols/chain.

### 2026-12-15 — Candidate variables (user list) + pre-stated design: funding & equity/token proxies
User candidate list (growth rates where appropriate): Circle and
other tokenization/stablecoin equity prices (CRCL, Securitize),
CEX equity prices (COIN, HOOD), CEX/DEX token prices (BNB, UNI,
AERO), CEX/DEX fees and revenues, global liquidity (JGB yields,
Japanese carry-trade proxy), US/JP/EU policy rates, crypto majors'
funding rates, equity indexes, real rates, inflation-expectation
indexes / TIPS breakevens. Muse comments: funding rates strongest
(leverage/sentiment state variable, daily, external to any chain;
endogenous to risk appetite, read as state not cause). Equity
proxies cheap (Yahoo) with a sponsor-placebo design (Arc~CRCL,
Base~COIN, Robinhood~HOOD vs other chains as placebos). UNI/AERO
token prices endogenous (fees -> token value); lead-lag check only.
Global-liquidity block: near-collinear at daily freq in one regime;
belongs at weekly freq and/or as a single extracted factor; policy
rates as meeting surprises, not levels. CEX fees quarterly/disclosed
(weekly-monthly at best); venue-migration relative shares the
interesting version. BNB EXCLUDED pending user decision: Nov 3
Binance exclusion covered reporting; whether it extends to model
covariates (cf. prediction-market data distinction) is unanswered.
Gas-token idea (user): Arc gas = USDC, also major TVL/collateral/LP
leg, near depeg-proof and immune to native-token volatility, vs
ETH-gas reflexivity; Base reportedly moving to USDC gas. Candidate
designs: (1) denomination variance decomposition (physical vs price
component of fee/volume variance; Arc price component ~0 by
construction), (2) ETH-vol interaction with stable-gas indicator
(note Arc tail-coupling cuts against simple version), (3)
pre-register Base USDC-gas switch as within-chain event study with
Ethereum/Arbitrum controls, (4) cross-section stable-gas dummy
weakest (one treated chain). Also composition reframing: stable
gas may select payments/agent users over speculative trading.

Pre-stated design, funding + equity/token proxies (wired first at
user choice Dec 15; results in following entry):
- Funding: daily BTC/ETH perp funding, keyless venues, no Binance
  source. Hypothesis: lagged funding level/change predicts dlog DEX
  volume/fees incrementally beyond LOO common factor + weekday
  dummies (positive sign: leveraged longs -> spot flow); also
  contemporaneous (state variable). Window Sep 15-Dec 12 2026,
  HAC, all 7 chains, full grid incl nulls.
- Equities CRCL/COIN/HOOD/SECZ (SECZ verified trading NYSE):
  sponsor-placebo; hypothesis sponsor chain loads beyond common
  factor more than placebo chains. Weekend alignment explicit:
  trading-days-only primary, forward-fill sensitivity.
- Tokens UNI/AERO: lead-lag both directions, endogenous check.

### 2026-12-15 — Funding + equity/token proxies: results
Data: OKX BTC/ETH USDT-swap funding (8h prints, daily mean
annualized %; Hyperliquid rate-limited/incomplete at build, Bybit
403; no Binance source; OKX history caps ~Sep 15 2026, exactly the
window; BTC funding mean +4.5% ann, ETH +2.5%, both went negative
in selloff). Equities Yahoo CRCL/COIN/HOOD/SECZ (SECZ Securitize
Corp trades NYSE; full window). Tokens UNI/AERO DefiLlama coins.
Specs as pre-stated above; window Sep 15-Dec 12, HAC, LOO factor +
weekday baseline; funding 112 cells, equity 56 + ff sensitivity.
Funding: lagged level/change essentially null incrementally
(dR2 <= 0.012 volume; largest t: ETH-funding lagged level Ethereum/
Optimism t~1.7, lagged change Base/OP t~2.2-2.5, dR2 <= 0.009).
Contemporaneous ETH funding level positive where expected
(Ethereum vol t=2.6, Arbitrum t=3.1, Ethereum fees t=2.9) but
dR2 <= 0.03 — a co-moving state variable, not incremental signal
beyond the common factor, which already absorbs it. Arc
contemporaneous BTC funding change negative (t=-2.8, dR2=0.044):
wrong sign vs hypothesis, one cell of 112, treat as noise/
idiosyncrasy. Verdict: funding ON NOTICE — keep series wired
(cheap, mechanism sound, contemporaneous state value), does not
earn a place in daily specs this window; retest weekly / funding
x OI if OI history found / longer sample.
Equities sponsor-placebo: FAILS as sponsor design. Arc~CRCL
contemporaneous beta -3.5 (t=-1.6, dR2=0.128 — largest dR2 in grid,
wrong sign); Base~COIN null (t=0.2); Robinhood~HOOD +0.89 (t=2.4)
but Robinhood loads as much on COIN (t=2.7) and CRCL (t=1.9), and
Optimism (no sponsor) loads on all four (t=1.9-3.4). Pattern =
common crypto-equity beta, not sponsor channel. Lagged equity
returns null or sign-flipped (OP). Forward-fill sensitivity same
conclusions. Verdict: DROP as daily explanatory variables; keep
prices in panel for event/descriptive use. Caveat: contemporaneous
US close partly after UTC day (look-ahead); lagged is cleaner and
is null.
Tokens: lagged AERO return predicts Base volume (beta 0.58,
t=3.6, dR2=0.010, n=81; AERO series gaps) — endogenous momentum/
common-shock artifact, not causal; lagged UNI mostly null (OP
t=2.1). Reverse (volume -> next-day token return) weak/negative.
Verdict: descriptive only, as pre-stated.
Overall: none of the three blocks earns a place in daily specs in
this one-regime window beyond the common factor. Series remain
wired (build_proxies.py) for weekly/event use. BNB still excluded
pending decision.

Correction (same day, pre-push): build_proxies.py as first built had
a write-once cache — re-running would have returned the Dec 15
snapshot forever, so the funding series did NOT archive like
Isogram despite being described that way in chat. Fixed before
push: OKX prints merge into an append-only archive
(panel/.cache/proxies/okx_<inst>_archive.json, seeded from the
first build's page caches; 274 prints/swap, Sep 15–Dec 15 2026),
other sources fetch fresh with cache as fallback only. Re-run
verified: funding/UNI/AERO identical on overlap; only Dec 15
partial-day equity prints moved. Builder must still run at least
quarterly or prints aging out of OKX's ~3-month window are lost.

### 2026-12-15 — BNB covariate decision
User clarified: BNB price as a model covariate is fine. The Nov 3 Binance
exclusion covers news/reporting/tracking surfaces, not price data used as a
regression covariate (same distinction as Kalshi/Polymarket data, Dec 13).
BNB to be added to proxies on next builder run; no Binance news coverage resumes.

### 2026-12-16 — Candidate: tokenized-equity volume share (Base composition control)
Coinbase launched 11 BlackRock iShares ETF-backed tokens on Base Dec 16, 2026
(non-US only), and states tokenized stocks on Base now exceed $1B/week DEX
volume (>$11B cumulative since Aug 2026, 200+ names). Against DefiLlama Base
DEX volume $5.979B for the last 7 days (Dec 16), equity-token trading is
roughly one-sixth (>16.7%, windows not exactly aligned) of Base DEX volume,
and rising (cumulative average ~$0.7B/week). Hypothesis: composition shift
attenuates Base's loading on the crypto common factor and imports
equity-hours/weekend seasonality into Base's volume series — a channel the
Dec 15 sponsor-equity price-proxy test could not capture, since this is
actual equity volume inside the dependent variable. Data question before
wiring: Coinbase figure is self-reported and routed partly through
aggregators (0x, KyberSwap) as well as Aerodrome; need venue split and a
daily series (tokenized-equity volume / total Base DEX volume) to make it a
variable rather than a flag. Candidate only; not built. Sits alongside the
gas-token denomination decomposition.

### 2026-12-16 — Candidate: gold (user addition)
Gold added to candidate list at user request. Channels: real-rates/dollar-hedge
proxy overlapping the global-liquidity factor (DXY, breakevens), plus a distinct
onchain channel — tokenized gold (PAXG/XAUT) as collateral, IAU token now trading
on Base (Dec 16, 2026). Treatment: weekly-frequency factor block with the other
liquidity variables, not daily specs. Oil discussed and not added (channel too
thin beyond inflation/risk proxies already listed). Candidate only; not built.

### 2026-12-16 — Candidate: KBW Bank Index (BKX) (user addition) + quick correlation check
User suggestion: BKX may convey overall credit conditions, and recently
seems to move with crypto and maybe SaaS in response to AI's economic
dominance / AI-related fears. Context: BKX ~22-25% below Aug 2026 peak
(our pull: -24.6% Aug 14 -> Dec 15, vs SPX -11.5%, BKX/SPX -14.9%);
reported drivers Fed hikes/slower loan growth, AI cyber-risk costs,
AI-buildout credit exposure, AI agents eroding deposit stickiness
(non-interest-bearing deposit franchise).
Mechanisms / proposed forms: (1) credit-conditions proxy — BKX residual
after SPX + 10y yield change, weekly (raw BKX is mostly market/rates
beta); KRE (regionals) as purer deposit-franchise exposure. (2)
AI-disruption beta — banks + SaaS are incumbents whose moat is interface
friction/switching costs, which agents attack; crypto/DeFi opposite
sign long-run (agents/stablecoins = DeFi distribution), positive
short-run via risk-off. Sign flip across horizons is the testable bit.
Quick check (panel/check_bkx_correlations.py; Yahoo ^BKX/KRE/BTC-USD/
ETH-USD/IGV/WCLD/^GSPC/HYG/^TNX, equity trading days, crypto Fri->Mon
spans weekend; descriptive, many pairs, no inference claimed):
- Raw daily log-return corr BKX-BTC/ETH: panel window Sep 15-Dec 12
  2026 +0.36/+0.35 (n=63); 2024-Jan->2026-Dec 15 +0.33/+0.34 (n=742);
  2026 YTD +0.31/+0.25 (n=240). BKX-IGV daily +0.52 panel, +0.44 long,
  +0.24 YTD; BKX-WCLD similar to IGV long (+0.44), lower YTD (+0.19).
  BKX-SPX +0.70 long / +0.76 panel; BKX-HYG +0.60/+0.56.
- Weekly (Fri-Fri) raw BKX-BTC/ETH: +0.18/+0.17 long (n=154), ~0.00/
  -0.09 in 2026 YTD (n=50), +0.17/+0.16 panel (n=13, noise). BKX-IGV
  weekly +0.37 long, +0.09 YTD.
- BKX residual after SPX (adding dTNX changes little): daily corr vs
  BTC/ETH/IGV ~0 long (+0.07/+0.04/-0.08), slightly negative panel
  (-0.05/-0.13/-0.10); weekly residual 2026 YTD -0.26/-0.33/-0.36
  (n=50) vs ~0 long. I.e. raw co-movement is common market beta; the
  bank-specific component does NOT move with crypto daily, and in 2026
  weekly it moved against crypto and SaaS.
- Levels Aug 14 peak -> Dec 15: BKX -24.6%, KRE -22.3%, BTC -29.8%,
  ETH -26.6%, SPX -11.5%, HYG -2.6%, IGV -7.2% (IGV/SPX +4.8%). Banks
  and crypto fell together in levels; SaaS did not — IGV outperformed
  SPX over the drawdown, so a joint bank+SaaS AI-disruption level story
  is not in these prints (WCLD/IGV are broad software, not pure SaaS).
Verdict: candidate only, not wired. If pursued: weekly BKX residual /
BKX-SPX relative in the weekly factor block (with gold/global
liquidity), KRE alongside; daily raw BKX would just re-import market
beta the common factor already absorbs (cf. Dec 15 equity-proxy
failure). The 2026 weekly negative residual correlation is the one
cell worth a pre-stated retest on a longer/post-2026 sample, not a
finding. Results JSON gitignored (generated data local).

### 2026-12-17 — Addendum: tokenized-equity composition control extends to Ink (xPO)

Payward launched xPO Dec 17, 2026: tokenized private-company share
offerings, initially on Ink, Solana, Ethereum, and X Layer, with the
first three issuances via Kraken/xStocks Alliance partners in
January 2027 targeting >$1B aggregate capital raised. Not available
in the US or to US persons. Source: Payward press release, Dec 17.

Panel implication: the Dec 16 tokenized-equity candidate was framed
as a Base composition control because Base already has observed
equity-token DEX volume (~one-sixth of Base DEX volume). xPO makes
Ink a prospective second case, with a dated regime break (Jan 2027
issuances) rather than a gradual share drift. The denominator is
small: DefiLlama Ink DEX volume was $222.5M over the last 7 days
(checked Dec 17, ~$31.8M/day average; Uniswap V4 ~$209.3M of it).

Sensitivity, illustrative only (not a forecast): the >$1B target is
primary capital raised across chains and partners, not Ink DEX
volume, and primary issuance through Kraken may never print in
DefiLlama DEX volume. But if secondary trading on Ink reached even
1% / 5% / 10% of that $1B in a week ($10M / $50M / $100M), that
would equal ~4.5% / ~22.5% / ~44.9% of Ink's current 7-day DEX
volume — enough to move Ink's measured volume, its common-factor
loading, and its weekday seasonality without any change in crypto
DeFi activity.

Data questions before wiring, now chain-specific:
- Primary vs secondary: does xPO issuance settle onchain in a way
  DefiLlama counts as DEX volume, or only secondary trades?
- Venue split on Ink (which DEX/aggregator, if any) and the Ink
  share of issuance vs Solana/Ethereum/X Layer.
- Daily series needed per chain: tokenized-equity volume / total
  chain DEX volume, Base observed, Ink from Jan 2027.

Candidate extension only; not built. Pre-state the Jan 2027 break
before the data arrives so the Ink test is not ex-post.

### 2026-12-18 — BNB covariate wired + placebo test of the AERO cell
BNB added to build_proxies.py / test_proxies.py per the Dec 15 user
decision (BNB price as covariate fine; Binance news exclusion
unchanged; price from DefiLlama coins, no Binance source). Rebuild
verified: BNB covers 89/89 days of the Sep 15-Dec 12 window and no
existing window cell changed. Design stated before running: BNB has
no sponsor chain in the panel, so it is a pure placebo for the
Dec 15 token result (lagged AERO return -> Base volume, beta 0.58,
t=3.6, dR2=0.010, n=81). Same specs, all seven chains, LOO factor +
weekday baseline, HAC.
Results: lagged BNB return -> Base volume beta 0.91 (t=3.0,
dR2=0.006, n=89; BNB daily-return sd 3.2% vs AERO 5.8%, so betas
are not directly comparable, dR2 is). Jointly, both survive
(AERO beta 0.48, t=3.3; BNB beta 0.79, t=2.9; joint dR2=0.014,
n=81). All other chains null for lagged BNB (|t|<=1.5). Split-half
Base/BNB beta stable (1.07 / 1.04) though t is weaker in the first
half; dropping the 5 largest |lagged BNB return| days leaves beta
1.05, t=1.7. Verdict: the lagged-token-return result is a Base
property (momentum / high-beta chain), not Aero-specific evidence;
the Dec 15 descriptive-only verdict stands, now with the placebo
run. Reverse direction: Ethereum volume -> next-day BNB return
beta -0.048 (t=-4.2, dR2=0.064), same sign both halves, same
direction as UNI/AERO leads (t=-2.1 each) — consistent with
volume-spike mean reversion common across tokens; one cell in a
large grid, descriptive only.

### 2026-12-22 — Event marker pre-stated: Variational Omni migration, Arbitrum -> Arc

Variational announced Dec 22, 2026 that Omni, its retail perps
platform (live on Arbitrum since early 2025; RFQ model with a single
in-house liquidity provider as counterparty, zero trading fees with
spread/funding applying, 600+ crypto and TradFi markets, >50% of
volume in TradFi, >$550B cumulative volume, >$1B dual-sided open
interest, 140k+ lifetime accounts as of Dec 19), will move to Arc
as its flagship retail trading venue. Circle is committing $300M
($100M cash Series B investment in Variational Research plus up to
$200M to a joint venture for an institutional platform, details
2027; subject to closing conditions). New accounts begin settling
on Arc "in the coming weeks"; existing users migrate positions and
assets later. Expected scale: >$200M of USDC deposits/liquidity to
Arc. Sources: Variational blog and joint Business Wire release,
Dec 22; Circle 8-K terms via CoinDesk. Not available to US persons.

Panel implication, stated before any migration prints arrive: this
is a venue relocation, like Extended's Starknet -> Arc migration on
2026-10-22 (carried ~$114-120M; Arc TVL stepped to a ~$635.9M ATH).
Any resulting step-up in Arc TVL, DEX/perps volume, stablecoin
supply, or Health Index components is one-time migration inflow,
not organic activity growth, and must not be read as common-factor
loading or seasonality.

Pre-stated treatment: event dummy / exclusion flag for Arc series
from settlement start through migration completion; exclude or
dummy the migration window in loading/seasonality estimation and
state the flag in any quotable result spanning it. Settlement
start, completion date, and actual deposits arrived vs the >$200M
expected to be recorded here when known; the flag is dropped once
migration is complete and deposits have stabilized. No results
claimed — marker only. Incumbent Arc perps venue Extended (~$78M
TVL on Arc, $3.2B perp volume/30d as of Dec 22, DefiLlama) is the
series to watch for competitive displacement vs halo effects; no
exclusivity or Extended exit has been announced.

Addendum, same day: the pre-stated treatment extends to the
Arbitrum leg. Omni is ~$67.8B of perp volume/30d on Arbitrum,
~93% of Arbitrum's ~$73.3B/30d perps total (DefiLlama, Dec 22),
~21x Arc's entire ~$3.2B/30d perps total. The migration therefore
breaks both legs in opposite directions: Arc perps/TVL/stablecoins
step up while Arbitrum perps volume (and any USDC departing with
it) steps down. Symmetric treatment: event dummy / exclusion flag
for Arbitrum perps volume, TVL, and stablecoin supply over the same
settlement-start-through-completion window; an Arbitrum step-down
in that window is venue relocation, not organic decline. Without
the Arbitrum flag, the two legs manufacture a spurious negative
Arc-Arbitrum co-movement in any perps-inclusive activity measure
and contaminate the common-factor comparison. Same end condition;
actual Arbitrum departure to be recorded alongside Arc arrivals.
No results claimed — marker only.

### 2026-12-31 — External review (work Copilot agent, Prompt 1) + surviving checks

Source and scope: adversarial critique of the headline claim produced
by an external model (Microsoft Copilot agent at the user's workplace)
from README.md + the Prompt 1 text only; it did not review this log
or the code, and its equations arrived as images that did not survive
email extraction (argument readable without them). Prompts 2-5
(process audit, next analyses, Health Index, code review) still
pending. Ranked concerns: (1) mature-chain common factor may not be
Arc's economic counterfactual — R2 gap can be pure idiosyncratic
variance at identical loading; (2) USD volume mixes activity, asset
prices, trading composition (stablecoin- vs ETH-denominated pairs);
(3) leave-own-out factors differ by chain, so loadings not strictly
comparable; benchmark-composition sensitivity; (4) n=89, one
launch-into-selloff regime, no regime-level generalization; (5)
inference fragility — clustering (if by chain, 7 clusters too few),
block bootstrap within one regime, HAC bandwidth, and whether the
factor is reconstructed inside bootstrap replications; (6) multiple
comparisons — Arc-Base comparison is exploratory unless spec was
pre-fixed. Single most informative check proposed: composition-
adjusted (pair-class / constant-price) volume factor analysis.

Disposition. Accepted for testing now (specs pre-stated below, before
results): three-estimand reporting (loading, R2, residual variance);
fixed reference-universe factor excluding both Arc and Base;
leave-one-benchmark-chain-out sensitivity; HAC lag sensitivity
3/7/14 on the loading difference; bootstrap code inspection;
turnover (volume/DEX TVL) diagnostic. Accepted in principle,
deferred pending data: composition decomposition — needs pair-level
volume by asset class, DefiLlama chain aggregates cannot identify
it; falsification rule preregistered now: if the composition-
adjusted Base-Arc R2 gap remains >=75% of the original gap, the
composition-only explanation is weakened; if it falls below 25% of
the original, composition receives substantial support; intermediate
is inconclusive; descriptive decomposition, not causal (composition
is endogenous). Deferred: age-matched counterfactual (Base/Ink/
Robinhood early periods) — calendar-time confounding plus historical
pair/liquidity data needs; complementary evidence at best, revisit
if composition data is sourced. Declined: Markov-switching /
time-varying-parameter models at n=89 (reviewer agrees; model
uncertainty exceeds information). Also accepted as framing:
confirmatory vs exploratory separation — the Arc-Base USD-volume
comparison is exploratory (spec evolved Dec 13-14); future windows
(2027 data) are the confirmatory sample if specs are frozen now.

Pre-stated specs for today's checks (panel/copilot_review_checks.py,
local): window Sep 15-Dec 12, 2026 (n=89), y = daily dlog USD DEX
volume, weekday dummies (Mon base). (a) Baseline leave-own-out mean
factor, per chain: beta, R2, residual variance/SD. (b) Fixed factor
= equal-weighted standardized dlog volume of {Ethereum, Arbitrum,
Optimism, Ink, Robinhood} (window moments), Arc and Base; raw-mean
variant as sensitivity. (c) Arc factor dropping one benchmark chain
at a time. (d) Separate-regression Arc-Base beta difference, joint
stacked-score Newey-West covariance, lags 3/7/14 (0 and NW94 lag 4
shown for reference). (f) Turnover distribution by chain from
dex_tvl_daily.csv, same window.

Results. (a) Three estimands (beta / R2 / resid SD; y SD in parens):
Ethereum 1.096 / 0.852 / 0.175 (0.436); Base 0.795 / 0.868 / 0.121
(0.320); Arbitrum 1.366 / 0.878 / 0.181 (0.498); Optimism 0.813 /
0.805 / 0.160 (0.348); Ink 1.255 / 0.655 / 0.391 (0.639); Arc 0.636 /
0.259 / 0.384 (0.429); Robinhood 0.386 / 0.817 / 0.134 (0.300).
Reviewer's mechanism is the story: Arc's residual variance (0.148)
is ~10x Base's (0.015) and essentially Ink's (0.153), while its
loading is only ~20% below Base's; Robinhood's loading (0.386) is
far below Arc's yet R2 is 0.82 because its residual SD is small.
The R2 contrast is predominantly an idiosyncratic-variance contrast,
not a coupling contrast. (b) Fixed reference factor: Arc beta 0.282,
R2 0.264; Base beta 0.347, R2 0.872 (standardized units; raw-mean
variant Arc 0.588/0.246, Base 0.753/0.860, diff -0.165 vs LOO diff
-0.159). R2 gap essentially unchanged (0.61); factor-construction
comparability is not driving the result. (c) Leave-one-benchmark-out
Arc beta range 0.562 (drop Robinhood) to 0.800 (drop Ink), R2
0.235-0.317; dropping Ink — the other high-residual-variance chain —
raises Arc's loading most, i.e. part of Arc's apparent decoupling is
benchmark contamination by a fellow noisy young chain; no single
benchmark chain overturns the R2 gap. (d) HAC: separate-regression
diff -0.159, SE 0.128 (lag 0), 0.145 (3), 0.149 (4), 0.164 (7),
0.198 (14); t -1.24 to -0.80 — NOT significant at any lag. The
"significantly below Base" claim rests on the pooled interaction
spec (diff -0.297, day-clustered SE 0.08, 89 date clusters — not
chain clusters, answering concern 5A) which constrains weekday
effects common across Arc/Base, and on the block bootstrap of the
separate diff (95% CIs exclude 0 at 7/14-day blocks). HAC and
bootstrap disagree on the separate diff; with residual SD 0.38 the
loading difference is simply not precisely estimated in 89 days.
Headline inference wording must say which spec carries significance.
(e) Bootstrap code inspection: bootstrap_loadings.py recomputes the
leave-own-out factor inside every replication (betas() builds loo
from the resampled wide frame) — factor-construction uncertainty is
included; no correction needed. (f) Turnover (median vol/DEX TVL):
Robinhood 2.52, Base 1.32, Arc 0.84 (n=87, p90 1.77, max 4.87),
Arbitrum 0.78, Optimism 0.74, Ethereum 0.37, Ink 0.07. Arc turnover
is unremarkable vs mature chains; no wash-volume smoking gun at
chain level (pair/pool concentration still untested).

Verdict: headline survives only in weaker form. Defensible: in
Sep 15-Dec 12, 2026, Arc's daily USD DEX-volume changes had far
lower common-factor explanatory fit than Base's (R2 0.26 vs 0.87,
robust to factor construction), driven mainly by ~10x residual
variance; the loading difference (-0.16 separate, -0.30 pooled) is
spec-dependent in significance (bootstrap/pooled-clustered yes,
separate HAC no). Measure-specific (tx/gas mid-pack, Dec 14);
composition, denomination, and maturity remain unresolved
explanations, with the composition test preregistered above.
README wording change proposed to user, not yet edited. Next:
source pair-level volume composition (Arc/Base at minimum); freeze
spec for 2027 confirmatory window; Prompts 2-5 replies when they
arrive.

### 2026-12-31 — External reviews (Prompts 2 and 5), P0/P1 code corrections, corrected bootstrap, frozen primary spec

Prompt 2 (research-process audit; README + this log reviewed).
Verdict: transparency strong, scientific judgment strong,
specification discipline moderate, confirmatory credibility limited —
"documenting specification searches does not eliminate the
statistical consequences of searching." Five specification-search
instances identified (physical-activity follow-up Dec 13-14; pooled
vs separate weekday constraints, diff -0.297 vs -0.159; covariate
families added after weak macro results, 112/56-cell grids; BNB
placebo selected after the AERO result; TVL-quality index revision
after inspecting data), each characterized as constructive but
still post-result, hence exploratory. Nulls are reported with near
equal prominence in this log, less so in the README, which still
centers the USD-volume finding; three parallel findings (USD /
physical / covariates) plus a results matrix recommended. Single
highest-value pre-commitment: freeze a primary spec and evaluate
prospectively (adopted below). Governance recommendations (spec
IDs, specification ledger, Benjamini-Hochberg / Holm controls,
DATA/CODE/MODEL/HYPOTHESIS/VALIDATION entry labels, predetermined
placebo sets): accepted in principle, deferred as bookkeeping
behind the frozen spec and corrected inference; spec ID adopted
for the frozen primary below.

Prompt 5 (static code review of build_panel.py,
test_macro_loadings.py, bootstrap_loadings.py; no code executed by
reviewer). Findings verified against the code and data here before
fixing. P0: bootstrap weekday misalignment — resampled blocks were
relabeled with the original calendar index, so weekday dummies came
from the destination slot, not the sampled observation. P1:
missing-date log changes mislabeled as one-day; weekly aggregation
admitted incomplete weeks; leave-own-out factor silently averaged
whichever chains were present (skipna mean); bootstrap CIs
vulnerable under nonstationarity. P2: macro publication timing,
silent sample changes across specs, pooled regression without
matched dates, OLS normal-equation inversion without rank checks,
partial-day confirmation lag. P3: stablecoin API failures silently
suppressed. Additional: no duplicate-date validation; factor
reconstruction inside bootstrap replications confirmed correct.

Fixes applied locally 2026-12-31 (no push; original results files
preserved byte-identical, corrected bootstrap written to
panel/bootstrap_results_corrected.json; regression tests in
panel/test_corrections.py, 6/6 pass):
- P0: betas() takes weekdays explicitly; resampled observations
  carry their original weekday controls. Test:
  test_bootstrap_weekday_alignment (identity resample reproduces
  point estimate; corrected differs from slot-weekday assignment).
- P1a: dlog is nonmissing only when the prior calendar day is
  present — in build_panel.py (prev date tracked) and recomputed
  from levels in test_macro_loadings.load() so older CSV vintages
  are not trusted. Window impact: none (623/623 cells unchanged,
  max |diff| 5e-16; Sep 15-Dec 12 has no missing days). Full
  history: 10 cells lose a dlog (Arc Jun 2026 x5, Ink 2025 x2,
  Robinhood Jun 2026 x3; zero/gap-adjacent).
- P1b: weekly volume buckets require exactly 7 daily observations
  (complete_weekly_volume); weekly log change NaN unless both
  adjacent weeks complete. Common-window weekly n unchanged at 12
  (below the 15-week guard, still no weekly estimates quoted).
- P1c: LOO factor fixed constituents, skipna=False — all other six
  chains required. Window impact: 0 factor days lost for Arc/Base
  (89/89). Full history: factor defined only in the all-chains era
  (Arc 175, Base 173 days vs 2,962 skipna days back to 2017) —
  pre-Arc "full sample" LOO specs are therefore not rerun under
  the fixed factor; they remain historical descriptive output in
  the preserved macro_loadings_results.json, not comparable specs.
- Phase 1: pooled Arc-Base regression on matched dates only
  (both chains valid same day, asserted). Window was already
  fully matched: 89 dates, n=178, estimate unchanged (diff
  -0.297, day-clustered SE 0.081, t=-3.66).
- P1 nonstationarity sensitivity added to corrected bootstrap:
  noncircular 7/14-day and circular 21-day blocks.

Corrected results (same window, seed, and draw sequence as the
original primary runs, so only the correction changes): point
estimates unchanged — Arc beta 0.636, Base 0.795, diff -0.159.
Bootstrap diff SE 0.108 -> 0.177 (7-day) and 0.128 -> 0.203
(14-day); 95% percentile CIs [-0.50,-0.09] -> [-0.56,+0.11]
(P(diff>=0)=0.174) and [-0.53,-0.04] -> [-0.64,+0.15]
(P=0.199). Sensitivities agree: noncircular 7 [-0.49,+0.12],
noncircular 14 [-0.59,+0.18], circular 21 [-0.64,+0.17]. THE
CORRECTED BOOTSTRAP NO LONGER EXCLUDES ZERO at either block
length. Diagnosis of the original error's direction: scrambled
weekday dummies absorb almost no weekday effect, so the original
bootstrap was effectively estimating the no-weekday-controls
estimand (point diff -0.300, bootstrap mean -0.297, CI matching
the original), not the weekday-controlled separate-regression
diff -0.159 it was cited for. Combined inference picture for the
separate-regression diff -0.159: HAC lags 3/7/14 not significant
(t -1.24 to -0.80, earlier entry), corrected bootstrap not
significant, pooled common-weekday spec significant (-0.297,
t=-3.66) but estimates a different, weekday-constrained quantity.
There is currently NO inference procedure under which the
weekday-controlled separate loading difference is significant.
What survives: the R2 / residual-variance contrast (0.26 vs 0.87;
resid var ~10x) as a descriptive, measure-specific fact about
this window. The loading-difference claim is downgraded to
unresolved / not precisely estimated at n=89.

Remaining P2/P3 dispositions, deferred with reasons: macro
publication-timing alignment (release timestamps) — macro specs
are null/descriptive and not headline-bearing; do before any
predictive macro claim. Silent sample changes across specs —
report n/window per spec (already in results JSON); matched-
sample incremental-R2 comparisons required before quoting any
macro incremental power. OLS QR/SVD + rank checks and statsmodels
cross-check — design matrices here are small and full rank;
do with the frozen-spec implementation. Partial-day confirmation
lag + vintage hashing — operational; adopt before the 2027
confirmatory pull. Stablecoin failure reporting and duplicate-
date validation — data-quality; adopt in builder before next
panel rebuild. None of these can change the corrected headline
inference above; all are prerequisites for confirmatory work.

Frozen primary specification CF-USD-ARCBASE-001 (preregistered
2026-12-31, before examining 2027 evaluation data; 2026 window is
exploratory/training, 2027 window is confirmatory). Question:
does Arc exhibit lower common-factor exposure than Base in daily
USD DEX-volume changes? Dependent variable: dlog USD DEX volume,
calendar-adjacent only; zero/invalid/missing volume = missing.
Factor: equal-weighted mean of standardized dlog volume of
{Ethereum, Arbitrum, Optimism} (excludes Arc and Base),
standardization frozen from training window Sep 15-Dec 12, 2026
(mean, sd ddof=1): Ethereum (-0.007155, 0.435567), Arbitrum
(-0.014162, 0.498159), Optimism (-0.014364, 0.348411). All three
constituents required each day. Regressions separate by chain
(Arc, Base) on matched dates (both chains + factor valid),
weekday dummies Mon base. Primary estimand: beta_Arc - beta_Base;
H0 diff = 0 vs two-sided alternative, directional claim only if
estimate negative. Primary inference: paired circular moving-
block bootstrap, 7-day blocks, 5,000 reps, chains resampled
together, factor recomputed per replication, weekday controls
travel with observations; reject at 5% iff the two-sided 95%
percentile CI excludes 0. HAC lags 3/7/14 reported as sensitivity,
never substituted post hoc. Evaluation sample: first 89 included
complete days on/after 2027-01-01. Omni migration exclusion
(pre-defined, both legs): exclude dates from the first documented
Omni settlement on Arc through 14 days after documented migration
completion / deposit stabilization (Arbitrum leg same window);
excluded days do not count toward the 89; sensitivity with event
dummy reported but does not replace the primary. Decision rule:
prospective support only if diff < 0, primary CI excludes 0, and
the result is not driven by the migration window (excluded in
primary by construction); otherwise the loading claim remains
exploratory/unresolved. Secondary (prespecified, cannot replace
primary): R2 gap, residual-variance ratio, tx-count and gas-fee
loadings, composition-adjusted volume if pair data sourced
(falsification rule in Prompt 1 entry). Any deviation from this
spec in the confirmatory window must be logged as a deviation,
with the frozen-spec result reported regardless.

README wording: update proposed to user, not edited. Proposed
headline: "Over Sep 15-Dec 12, 2026 (n=89), Arc's daily USD
DEX-volume changes had far lower common-factor explanatory fit
than Base's (R2 0.26 vs 0.87), driven mainly by ~10x residual
variance rather than a proportionally lower loading (beta 0.64
vs 0.80). The loading difference (-0.16) is not statistically
significant under weekday-controlled inference (HAC and corrected
block bootstrap both include zero; an earlier bootstrap CI
excluding zero was withdrawn 2026-12-31 after an external code
review found weekday misalignment in resampling). In physical
tx/gas terms Arc is mid-pack. Composition, denomination, and
chain maturity remain unresolved explanations; a frozen primary
spec (CF-USD-ARCBASE-001) will be evaluated on 2027 data.
Exploratory, one launch-into-selloff regime."
