# Arc Health Index — Arc Studio build package

A daily composite index (0–100) of the Arc network's growth and health, computed from
public DefiLlama data (plus an optional Etherscan module for transactions/users).
Prepared 2026-11-15. Reference numbers below are real, computed from live data the same day.

## How to use this in Arc Studio

1. Sign in to **studio.arc.io** with the **same email as your Arc House account** — that is
   how the "Build with Arc Studio" contribution (200 points, possible Builder badge) gets matched to your profile.
2. Start a new project and paste the **Studio prompt** (section 2) as your first message.
3. When Studio shows its plan/code, paste the **reference module** (section 4) and tell it:
   *"Use this arc-index.ts module verbatim for all data fetching and index math; build the UI around it."*
   This stops the AI from improvising its own formulas.
4. Preview, iterate on looks if you like, then export the code to your own repo if you want a copy.
5. QA check: with correct math, the app should show a composite of **≈ 55 for Sun Nov 15, 2026**
   (the last complete day when this package was prepared). See the worked example in section 5.

No smart contract, wallet, or mainnet deployment is needed — the app is a read-only dashboard.
The index is computed in the browser at page load from daily series, so "daily" needs no server or cron.

---

## 1. Methodology

**Inputs (daily UTC series, complete days only — the current partial UTC day is always dropped):**

| Metric | Source | Kind |
|---|---|---|
| TVL (Arc chain total) | DefiLlama `GET /v2/historicalChainTvl/Arc` | stock |
| USDC supply on Arc | DefiLlama stablecoins `GET /stablecoincharts/Arc?stablecoin=2` | stock |
| DEX volume on Arc | DefiLlama `GET /overview/dexs/Arc` → `totalDataChart` | flow |
| Protocol fees on Arc (all apps) | DefiLlama `GET /overview/fees/Arc` → `totalDataChart` | flow |
| Daily transactions (optional) | Etherscan API v2, chainid 5042, `module=stats&action=dailytx` (free API key) | flow |
| New addresses/day (optional) | Etherscan API v2, chainid 5042, `action=dailynewaddress` (free API key) | flow |

DefiLlama's API is CORS-open (`Access-Control-Allow-Origin: *`, verified 2026-11-15), so all
DefiLlama fetches can run client-side in the browser. Etherscan needs a free API key; if no key
is configured, the Users sub-score is omitted and the remaining weights renormalize (see below).

**Scoring.** Each metric becomes a momentum ratio `r` against its own recent baseline, then a
bounded score: `score = 100 · r² / (1 + r²)`, with `r` clamped to [0.2, 5].
(r = 1 → 50 = "at baseline"; r = 2 → 80; r = 0.5 → 20.)

- **Flow metrics** (DEX volume, fees, transactions, new addresses): `r = (mean of last 7 complete
  days) / (mean of the prior 30 complete days)`. The 7-day window strips out the weekly cycle
  (DEX volume falls ~28% into Saturday market-wide; a raw daily index would whipsaw every weekend).
- **Stock metrics** (TVL, USDC supply): `r = (level on last complete day) / (level 30 days earlier)`.
- **Spike control:** before averaging, each flow day is capped at 3× the median of its baseline
  window (winsorized). One-off events — e.g. a protocol migrating its liquidity onto Arc, which
  produced Arc's Oct 22–23 2026 TVL/volume spike — cannot dominate the score.

**Sub-scores and composite:**

- Capital = mean(TVL score, USDC supply score) — weight 30%
- Activity = mean(DEX volume score, transactions score if available) — weight 25%
- Monetization = fees score — weight 25%
- Users = new addresses score — weight 20%

Composite = weighted mean of the available sub-scores, weights renormalized to sum to 1 over
whichever sub-scores are present. History: the same computation is repeated for every eligible
past day (needs ≥ 37 days of flow history, ≥ 31 days of stock history; Arc mainnet launched
2026-09-16, so full history is computable from late October 2026 onward — earlier days can be
shown as "insufficient history" or scored on the windows available).

**Honesty rules baked into the app:**
- Label every figure with its metric, its period, and whether a % is a growth rate or a share.
- Show "data as of <last complete UTC day>". DefiLlama sometimes revises the most recent complete
  day slightly as indexing finishes; the app re-fetches on every load, so it self-corrects.
- Daily *active* addresses has no clean free data feed for Arc (Blockscout's API is key/credit
  gated); the Users sub-score uses new addresses/day as the proxy and says so.

---

## 2. The Arc Studio prompt (paste as your first message)

```
Build a single-page web dashboard called "Arc Health Index" — a daily 0–100 index of the
growth and health of the Arc blockchain (Circle's L1, chain id 5042). This is a read-only
analytics app: no wallet connection, no smart contracts, no transactions. All data comes from
public APIs fetched in the browser at page load.

DATA (all daily UTC series; always drop the current partial UTC day and score only complete days):
- TVL: https://api.llama.fi/v2/historicalChainTvl/Arc  (array of {date, tvl})
- DEX volume: https://api.llama.fi/overview/dexs/Arc?excludeTotalDataChartBreakdown=true  (field totalDataChart: [timestamp, value] pairs)
- Protocol fees: https://api.llama.fi/overview/fees/Arc?excludeTotalDataChartBreakdown=true  (field totalDataChart)
- USDC supply on Arc: https://stablecoins.llama.fi/stablecoincharts/Arc?stablecoin=2  (field totalCirculatingUSD.peggedUSD per day)
These DefiLlama endpoints are CORS-open. Also create a separate data module file named
arc-index.ts — I will paste a reference implementation into it; use its math verbatim.

INDEX MATH (implement exactly):
- score(r) = 100 * r^2 / (1 + r^2), with r clamped to [0.2, 5]. r = 1 scores 50.
- Flow metrics (DEX volume, fees): r = (mean of last 7 complete days) / (mean of prior 30 complete
  days), after capping each day at 3x the median of the baseline window.
- Stock metrics (TVL, USDC supply): r = (last complete day's level) / (level 30 days earlier).
- Sub-scores: Capital = mean(TVL, USDC); Activity = DEX volume; Monetization = fees;
  composite = 0.30*Capital + 0.25*Activity + 0.25*Monetization, renormalized over available
  sub-scores (a Users sub-score at 0.20 weight slots in later via an optional Etherscan module —
  structure the code so it can be added without rewriting).
- Also compute the composite for every past day with enough history (>= 37 days) for the chart.

UI:
- Header: "Arc Health Index", the composite score as a large number (one decimal), the date it
  is for ("as of <last complete UTC day>"), and the change vs the previous day.
- Sub-score cards: Capital, Activity, Monetization — each with its score and a small bar.
- A line chart of the composite (and sub-scores, toggleable) from the first computable day to today.
- A metrics table with one row per metric: label, current value (for flows: 7-day average per
  day; for stocks: latest level), baseline value, ratio, and score. Format dollars compactly
  ($595.3M, $125.5K). Label every figure with what it is and its period — no bare percentages.
- A "How this index works" section summarizing the methodology above, including the notes that
  flow metrics are 7-day smoothed to remove weekend seasonality, that extreme days are capped
  at 3x baseline median so one-off migrations don't dominate, and that DefiLlama may slightly
  revise the most recent complete day.
- Clean, financial-dashboard styling, dark or light is fine, mobile-friendly. Loading and
  error states for the API fetches. Footer: "Data: DefiLlama. Not affiliated with Circle."
```

**Optional follow-up prompt (adds transactions + users, needs a free Etherscan API key):**

```
Add the optional Users/Activity data module: fetch daily transaction counts and daily new
addresses for Arc from the Etherscan API v2 (https://api.etherscan.io/v2/api?chainid=5042,
module=stats, actions dailytx and dailynewaddress) using an ETHERSCAN_API_KEY from the
environment/config. Score both as flow metrics with the same formula. Transactions join the
Activity sub-score (mean with DEX volume); new addresses form a Users sub-score weighted 0.20,
with the other weights renormalized. If the key is missing or the call fails, hide the Users
sub-score gracefully and note in the methodology section that it uses new addresses per day
as the user-growth proxy.
```

---

## 3. Reference implementation — `arc-index.ts`

```ts
// arc-index.ts — Arc Health Index: daily composite of Arc network growth & health.
// Data: DefiLlama public APIs (CORS-open) + optional Etherscan API v2 (free key).
// Only COMPLETE UTC days are scored; today's partial bucket is always dropped.

export interface MetricResult {
  key: string; label: string; kind: 'stock' | 'flow';
  current: number; baseline: number; ratio: number; score: number; lastDay: string;
}
export interface IndexResult {
  date: string; composite: number;
  subscores: { capital: number | null; activity: number | null; monetization: number | null; users: number | null };
  metrics: MetricResult[]; usersAvailable: boolean;
}

type DayMap = Map<string, number>;
const LLAMA = 'https://api.llama.fi';
const dayKey = (ts: number) => new Date(ts * 1000).toISOString().slice(0, 10);
const todayUTC = () => new Date().toISOString().slice(0, 10);
const clamp = (x: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, x));
const mean = (a: number[]) => a.reduce((s, v) => s + v, 0) / a.length;
const median = (a: number[]) => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };

export const scoreFromRatio = (r: number) => { const x = clamp(r, 0.2, 5); return (100 * x * x) / (1 + x * x); };

async function getJSON(url: string) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} -> ${r.status}`);
  return r.json();
}

export interface ArcSeries { tvl: DayMap; dexVolume: DayMap; fees: DayMap; usdcSupply: DayMap; transactions?: DayMap; newAddresses?: DayMap; }

export async function fetchArcSeries(): Promise<ArcSeries> {
  const [tvlJ, dexJ, feesJ, usdcJ] = await Promise.all([
    getJSON(`${LLAMA}/v2/historicalChainTvl/Arc`),
    getJSON(`${LLAMA}/overview/dexs/Arc?excludeTotalDataChartBreakdown=true`),
    getJSON(`${LLAMA}/overview/fees/Arc?excludeTotalDataChartBreakdown=true`),
    getJSON('https://stablecoins.llama.fi/stablecoincharts/Arc?stablecoin=2'),
  ]);
  const toMap = (pairs: [number, number][]): DayMap => new Map(pairs.map(([t, v]) => [dayKey(t), v]));
  return {
    tvl: toMap(tvlJ.map((x: any) => [x.date, x.tvl])),
    dexVolume: toMap(dexJ.totalDataChart),
    fees: toMap(feesJ.totalDataChart),
    usdcSupply: toMap(usdcJ.map((x: any) => [Number(x.date), x.totalCirculatingUSD.peggedUSD])),
  };
}

// Optional: Etherscan API v2, chainid 5042. Needs a free API key from etherscan.io.
export async function fetchEtherscanDaily(action: 'dailytx' | 'dailynewaddress', apiKey: string): Promise<DayMap> {
  const url = `https://api.etherscan.io/v2/api?chainid=5042&module=stats&action=${action}` +
    `&startdate=2025-09-16&enddate=${todayUTC()}&sort=asc&apikey=${apiKey}`;
  const j = await getJSON(url);
  const m: DayMap = new Map();
  for (const row of (j.result ?? [])) {
    const v = Number(row.transactionCount ?? row.newAddressCount ?? row.count);
    if (row.UTCDate && Number.isFinite(v)) m.set(row.UTCDate, v);
  }
  return m;
}

function completeDays(series: DayMap, endDay?: string): [string, number][] {
  const t = todayUTC();
  return [...series.entries()]
    .filter(([d]) => d < t && (!endDay || d <= endDay))
    .sort((a, b) => (a[0] < b[0] ? -1 : 1));
}

function flowMetric(key: string, label: string, series: DayMap, endDay?: string): MetricResult | null {
  const pts = completeDays(series, endDay);
  if (pts.length < 14) return null;
  const cur = pts.slice(-7), base = pts.slice(-37, -7);
  if (base.length < 7) return null;
  const cap = 3 * median(base.map(p => p[1]));
  const c = mean(cur.map(p => Math.min(p[1], cap)));
  const b = mean(base.map(p => Math.min(p[1], cap)));
  return { key, label, kind: 'flow', current: c, baseline: b, ratio: c / b, score: scoreFromRatio(c / b), lastDay: cur[cur.length - 1][0] };
}

function stockMetric(key: string, label: string, series: DayMap, endDay?: string): MetricResult | null {
  const pts = completeDays(series, endDay);
  if (pts.length < 31) return null;
  const now = pts[pts.length - 1], then = pts[pts.length - 31];
  return { key, label, kind: 'stock', current: now[1], baseline: then[1], ratio: now[1] / then[1], score: scoreFromRatio(now[1] / then[1]), lastDay: now[0] };
}

const WEIGHTS = { capital: 0.30, activity: 0.25, monetization: 0.25, users: 0.20 };

export function computeIndex(s: ArcSeries, endDay?: string): IndexResult | null {
  const metrics = [
    stockMetric('tvl', 'TVL', s.tvl, endDay),
    stockMetric('usdc', 'USDC supply on Arc', s.usdcSupply, endDay),
    flowMetric('dex', 'DEX volume (7d avg per day)', s.dexVolume, endDay),
    flowMetric('fees', 'Protocol fees on Arc (7d avg per day)', s.fees, endDay),
    s.transactions ? flowMetric('tx', 'Transactions (7d avg per day)', s.transactions, endDay) : null,
    s.newAddresses ? flowMetric('users', 'New addresses (7d avg per day)', s.newAddresses, endDay) : null,
  ].filter((m): m is MetricResult => m !== null);
  if (!metrics.length) return null;
  const by: Record<string, number> = Object.fromEntries(metrics.map(m => [m.key, m.score]));
  const avg = (...xs: (number | undefined)[]) => { const v = xs.filter((x): x is number => x != null); return v.length ? mean(v) : null; };
  const subscores = {
    capital: avg(by.tvl, by.usdc),
    activity: avg(by.dex, by.tx),
    monetization: avg(by.fees),
    users: avg(by.users),
  };
  let wsum = 0, total = 0;
  (Object.keys(WEIGHTS) as (keyof typeof WEIGHTS)[]).forEach(k => {
    const sc = subscores[k];
    if (sc != null) { total += WEIGHTS[k] * sc; wsum += WEIGHTS[k]; }
  });
  return { date: metrics[0].lastDay, composite: total / wsum, subscores, metrics, usersAvailable: by.users != null };
}

export function computeHistory(s: ArcSeries): IndexResult[] {
  return completeDays(s.tvl).map(([d]) => computeIndex(s, d)).filter((x): x is IndexResult => x !== null);
}
```

---

## 4. Worked example — verified against live data, Sun Nov 15, 2026 (last complete day)

Computed with this exact methodology (Python mirror of the module above) on 2026-11-15 ~19:15 PST:

| Metric | Current | Baseline | Ratio (growth) | Score |
|---|---|---|---|---|
| TVL (level) | $595.3M | $535.6M (30d ago) | 1.112 | 55.3 |
| USDC supply on Arc (level) | $1,437.9M | $613.7M (30d ago) | 2.343 | 84.6 |
| DEX volume (7d avg/day) | $19.10M | $20.44M (prior 30d avg/day) | 0.934 | 46.6 |
| Protocol fees (7d avg/day) | $125.5K | $135.5K (prior 30d avg/day) | 0.926 | 46.2 |

Sub-scores: **Capital 69.9 · Activity 46.6 · Monetization 46.2** · Users n/a (key-gated)
**Composite: 55.2 / 100**

Second check-point — Mon Nov 16, 2026, computed the same way on 2026-11-16 ~18:40 PST (first-pass DefiLlama print, may revise slightly on backfill): TVL $604.0M (score 56.7) · USDC supply $1,451.8M (score 82.9) · DEX volume 7d avg $19.56M/day (score 48.3) · fees 7d avg $121.2K/day (score 44.2). Sub-scores: Capital 69.8 · Activity 48.3 · Monetization 44.2. **Composite: 55.1 / 100** — essentially flat vs Nov 15, so a Studio build printing ≈55 for both days is on track.

Third check-point — Tue Nov 17, 2026. First pass computed 2026-11-17 ~16:38 PST (38 minutes after the UTC day closed) gave 55.5; REVISED on re-run 2026-11-18 ~11:41 PST after DefiLlama backfill: TVL $604.9M (score 56.6, ratio 1.143 vs $529.2M 30 days ago) · USDC supply $1,529.0M (score 84.4, ratio 2.325 vs $657.6M) · DEX volume 7d avg $20.25M/day (score 51.3, ratio 1.027 vs $19.71M baseline) · fees 7d avg $119.6K/day (score 43.6, ratio 0.879 vs $136.1K). Sub-scores: Capital 70.5 · Activity 51.3 · Monetization 43.6. **Composite: 56.1 / 100** — a third straight day at ≈55–56. The read is unchanged: capital (USDC supply 2.3× in 30 days) keeps compounding while fee generation runs below its trailing baseline; Activity has now crossed back above its baseline (ratio 1.027) for the first time in the three checkpoints. (Revision drivers: fees 7d avg revised up $114.8K → $119.6K/day; TVL revised down $609.7M → $604.9M.)

Fourth check-point — Wed Nov 18, 2026, computed 2026-11-18 ~19:40 PST (first-pass DefiLlama print, ~3.7h after the UTC day closed; may revise slightly on backfill, as Nov 17 did): TVL $607.3M (score 56.9, ratio 1.150 vs $528.3M 30 days ago) · USDC supply $1,545.3M (score 84.5, ratio 2.336 vs $661.5M) · DEX volume 7d avg $21.00M/day (score 55.1, ratio 1.108 vs $18.95M baseline) · fees 7d avg $120.0K/day (score 44.2, ratio 0.890 vs $134.8K). Sub-scores: Capital 70.7 · Activity 55.1 · Monetization 44.2. **Composite: 57.6 / 100** — a fourth straight day in the mid-50s, and the highest of the four (Nov 15: 55.2, Nov 16: 55.1, Nov 17: 56.1). The move is broad but small: all four components ticked up vs Nov 17, led by Activity (DEX volume 7d avg $20.25M → $21.00M/day, ratio 1.027 → 1.108). Same read: capital keeps compounding while fees still run below their trailing baseline. (Re-run 2026-11-19 ~09:40 PST after DefiLlama backfill: confirmed 57.6 — TVL revised only $607.3M → $607.5M, other components unchanged, so no revision to the QA figure.)

Fifth check-point — Thu Nov 19, 2026, computed 2026-11-20 ~11:37 PST from DefiLlama (last complete day Nov 19, ~19.5h after the UTC day closed, so backfill should be largely settled; still a first-pass print for this day): TVL $602.5M (score 57.0, ratio 1.152 vs $522.9M 30 days ago) · USDC supply $1,597.9M (score 82.3, ratio 2.153 vs $742.3M) · DEX volume 7d avg $21.91M/day (score 59.2, ratio 1.206 vs $18.17M baseline) · fees 7d avg $118.3K/day (score 43.9, ratio 0.885 vs $133.6K). Sub-scores: Capital 69.6 · Activity 59.2 · Monetization 43.9. **Composite: 58.4 / 100** — a fifth straight day in the mid-to-high 50s, and the highest of the five (Nov 15: 55.2, Nov 16: 55.1, Nov 17: 56.1, Nov 18: 57.6). Activity is the mover (DEX volume 7d avg $21.00M → $21.91M/day, ratio 1.108 → 1.206); TVL eased slightly ($607.5M → $602.5M) while USDC supply kept compounding ($1,545.3M → $1,597.9M). Same read: capital keeps compounding while fees still run below their trailing baseline. (Re-run 2026-11-20 ~13:37 PST after DefiLlama backfill: confirmed 58.4 exactly — all four components unchanged, so no revision to the QA figure.)

Sixth check-point — Fri Nov 20, 2026, computed 2026-11-20 ~16:38 PST (first-pass DefiLlama print, only ~38 minutes after the UTC day closed — same timing as the Nov 17 first pass, which later revised 55.5 → 56.1, so treat as provisional until a backfill re-run): TVL $587.9M (score 54.9, ratio 1.103 vs $533.1M 30 days ago) · USDC supply $1,598.1M (score 81.1, ratio 2.068 vs $772.7M) · DEX volume 7d avg $23.25M/day (score 63.8, ratio 1.327 vs $17.52M baseline) · fees 7d avg $112.3K/day (score 42.0, ratio 0.851 vs $132.1K). Sub-scores: Capital 68.0 · Activity 63.8 · Monetization 42.0. **Composite: 58.5 / 100** — essentially flat vs Nov 19's 58.4, and nominally the highest of the six (Nov 15: 55.2, Nov 16: 55.1, Nov 17: 56.1, Nov 18: 57.6, Nov 19: 58.4). Activity is the mover again (DEX volume 7d avg $21.91M → $23.25M/day, ratio 1.206 → 1.327) — the selloff day's trading lifted the flow average — while TVL eased $602.5M → $587.9M (-2.4% in dollar terms, milder than Base's -10.0% and Ethereum's -5.9% the same day) and USDC supply was flat. Same read: capital strong, fees still below baseline. (Re-run after DefiLlama backfill still to do — do not QA Studio against 58.5 until confirmed. Interim re-run 18:36 PST Nov 20, twice, identical: composite **59.7** — TVL revised up to $599.7M (score 55.9), fees 7d avg up to $119.7K/day (score 45.1); USDC supply and DEX volume essentially unchanged. Confirmation re-run 19:36 PST Nov 20 reproduced **59.7 exactly** — TVL $599.7M, USDC $1,598.1M, DEX volume 7d avg $23.22M/day, fees 7d avg $119.7K/day; sub-scores Capital 68.5 · Activity 63.7 · Monetization 45.1 — the third identical print in an hour, so backfill looks settled and 59.7 is now the QA figure for Nov 20, a clear new high vs Nov 19's 58.4.)

Seventh check-point — Sat Nov 21, 2026, computed 2026-11-21 ~16:40 PST (first-pass DefiLlama print, ~40 minutes after the UTC day closed — same timing as the Nov 17 and Nov 20 first passes, both of which later revised, so treat as provisional until a backfill re-run): TVL $598.8M (score 56.1, ratio 1.129 vs $530.2M 30 days ago) · USDC supply $1,603.8M (score 83.8, ratio 2.275 vs $704.8M) · DEX volume 7d avg $23.46M/day (score 63.9, ratio 1.330 vs $17.64M baseline) · fees 7d avg $108.4K/day (score 39.6, ratio 0.810 vs $133.8K). Sub-scores: Capital 69.9 · Activity 63.9 · Monetization 39.6. **Composite: 58.6 / 100** — a small step back from Nov 20's confirmed 59.7, driven by fees: the fees 7d average fell $119.7K → $108.4K/day (score 45.1 → 39.6) while TVL was essentially flat ($599.7M → $598.8M), USDC supply kept compounding ($1,598.1M → $1,603.8M), and DEX volume ticked up ($23.22M → $23.46M/day). Same read: capital strong, fees still below baseline — and now the weakest of the three flow/stock legs. (Three identical runs in a row at 16:40 PST, so the script reproduces 58.6 exactly on current data — but do not QA Studio against 58.6 until a backfill re-run confirms it. Backfill re-run 20:40 PST Nov 21, three identical runs: composite revised to **59.1** — TVL revised down to $587.3M (score 55.1, ratio 1.108 vs $530.2M), fees 7d avg revised up to $113.4K/day (score 41.8, ratio 0.848 vs $133.8K); USDC supply $1,603.8M and DEX volume 7d avg $23.47M/day essentially unchanged. Sub-scores: Capital 69.5 · Activity 63.9 · Monetization 41.8. Still below Nov 20's confirmed 59.7, but by less — the dip is now a small step back, not the fees-driven drop the first pass showed. QA Studio against 59.1 for Nov 21.)

Eighth check-point — Sun Nov 22, 2026, computed 2026-11-22 ~16:40 PST (first-pass DefiLlama print, ~40 minutes after the UTC day closed — same timing as the Nov 17, Nov 20 and Nov 21 first passes, all of which later revised, so treat as provisional until a backfill re-run): TVL $611.2M (score 48.1, ratio 0.963 vs $634.7M 30 days ago) · USDC supply $1,550.9M (score 78.1, ratio 1.891 vs $820.3M) · DEX volume 7d avg $21.95M/day (score 59.5, ratio 1.211 vs $18.13M baseline) · fees 7d avg $102.8K/day (score 36.5, ratio 0.758 vs $135.6K). Sub-scores: Capital 63.1 · Activity 59.5 · Monetization 36.5. **Composite: 53.7 / 100** — a sharp step down from Nov 21's confirmed 59.1, but mostly a baseline rollover, not a same-day collapse: the 30-day-ago comparison day is now Oct 23, when TVL jumped $530.2M → $634.7M and USDC $704.8M → $820.3M on the Extended migration spike, so both stock ratios fall even though TVL actually rose day-over-day ($587.3M → $611.2M, +4.1%) and USDC eased only $1,603.8M → $1,550.9M (-3.3%). The genuine softening is in the flows: DEX volume 7d avg $23.47M → $21.95M/day and fees 7d avg $113.4K → $102.8K/day (score 41.8 → 36.5, the lowest Monetization print of the series). (Two identical runs at 16:40 PST, so the script reproduces 53.7 exactly on current data — but do not QA Studio against 53.7 until a backfill re-run confirms it; prior first passes revised +0.5 to +1.2. Confirmation re-run 2026-11-23 ~06:40 PST, three identical runs: composite revised to **53.9** — TVL revised down to $599.6M (score 47.2, ratio 0.945 vs $634.7M), DEX volume 7d avg revised up to $22.10M/day (score 59.8, ratio 1.219 vs $18.13M), fees 7d avg revised up to $104.9K/day (score 37.4, ratio 0.773 vs $135.6K); USDC supply unchanged at $1,550.9M (score 78.1). Sub-scores: Capital 62.7 · Activity 59.8 · Monetization 37.4. The drop from Nov 21's 59.1 stands — still the largest in the series and still mostly the Oct 23 baseline rollover — but it is +0.2 smaller than first printed, and TVL's day-over-day rise is now +2.1% ($587.3M → $599.6M), not +4.1%. QA Studio against 53.9 for Nov 22.)

Ninth check-point — Mon Nov 23, 2026, computed 2026-11-23 ~16:36 PST (first-pass DefiLlama print, ~36 minutes after the UTC day closed — same timing as the Nov 17, Nov 20, Nov 21 and Nov 22 first passes, all of which later revised, so treat as provisional until a backfill re-run): TVL $609.2M (score 48.4, ratio 0.969 vs $628.8M 30 days ago) · USDC supply $1,543.9M (score 74.0, ratio 1.686 vs $915.5M) · DEX volume 7d avg $23.26M/day (score 61.1, ratio 1.253 vs $18.55M baseline) · fees 7d avg $97.0K/day (score 33.3, ratio 0.706 vs $137.4K). Sub-scores: Capital 61.2 · Activity 61.1 · Monetization 33.3. **Composite: 52.4 / 100** — down from Nov 22's confirmed 53.9, the lowest print of the series. The driver is fees: the fees 7d average fell $104.9K → $97.0K/day (score 37.4 → 33.3, the lowest Monetization print of the series), while TVL actually rose day-over-day ($599.6M → $609.2M, +1.6%), USDC eased only $1,550.9M → $1,543.9M (-0.5%), and DEX volume ticked up ($22.10M → $23.26M/day). The depressed stock ratios persist while the 30-day baseline sits on the Oct 23–25 Extended-migration spike levels — the comparison day is now Oct 24 (TVL $628.8M, USDC $915.5M, up from Oct 23's $820.3M, which is why the USDC ratio fell 1.891 → 1.686 even though supply barely moved). (Two identical runs at 16:36 PST, so the script reproduces 52.4 exactly on current data — but do not QA Studio against 52.4 until a backfill re-run confirms it; prior first passes revised +0.2 to +1.2.) Confirmation re-run 2026-11-24 ~06:36 PST, two identical runs: composite revised to **53.2** — TVL revised up to $612.7M (score 48.7, ratio 0.974 vs $628.8M), DEX volume 7d avg revised down slightly to $23.15M/day (score 60.9, ratio 1.248 vs $18.55M), fees 7d avg revised up to $102.7K/day (score 35.9, ratio 0.748 vs $137.4K); USDC supply unchanged at $1,543.9M (score 74.0). Sub-scores: Capital 61.3 · Activity 60.9 · Monetization 35.9. Still the lowest confirmed print of the series (53.2 vs Nov 22's confirmed 53.9), but +0.8 above the provisional print; fees drove the revision, and Monetization 35.9 is the lowest confirmed print of the series (Nov 22: 37.4). TVL's day-over-day rise is now +2.2% ($599.6M → $612.7M), not +1.6%. QA Studio against 53.2 for Nov 23.

Tenth check-point — Tue Nov 24, 2026, computed 2026-11-24 ~18:37 PST (02:37 UTC Nov 25, ~2.6h after the UTC day closed — later than the usual ~40-min first pass, so backfill is further along, but treat as provisional until a confirmation re-run): TVL $609.5M (score 48.4, ratio 0.969 vs $628.9M 30 days ago) · USDC supply $1,532.4M (score 74.1, ratio 1.694 vs $904.8M) · DEX volume 7d avg $23.41M/day (score 60.8, ratio 1.246 vs $18.79M baseline) · fees 7d avg $97.6K/day (score 33.1, ratio 0.703 vs $138.9K). Sub-scores: Capital 61.3 · Activity 60.8 · Monetization 33.1. **Composite: 52.3 / 100** — down from Nov 23's confirmed 53.2, a new low for the series. The driver is fees again: the fees 7d average fell $102.7K → $97.6K/day (score 35.9 → 33.1, the lowest Monetization print of the series, below Nov 23's provisional 33.3), while TVL eased only $612.7M → $609.5M (-0.5%), USDC eased $1,543.9M → $1,532.4M (-0.7%), and DEX volume ticked up ($23.15M → $23.41M/day). The 30-day baseline is still sitting on the Oct 23–25 Extended-migration spike levels — the comparison day is now Oct 25 (TVL $628.9M, USDC $904.8M) — so the depressed stock ratios persist even though the levels barely moved. (Two identical runs at 18:37 PST, so the script reproduces 52.3 exactly on current data — but do not QA Studio against 52.3 until a backfill re-run confirms it; prior first passes revised +0.2 to +1.2.) Confirmation re-run 2026-11-25 ~06:38 PST, two identical runs: composite confirmed at **52.3** — no revision, the first provisional in the series to hold exactly; all four components unchanged (TVL $609.5M, USDC $1,532.4M, DEX volume 7d avg $23.41M/day, fees 7d avg $97.6K/day). Still the lowest print of the series, confirmed. QA Studio against 52.3 for Nov 24.

Eleventh check-point — Wed Nov 25, 2026, computed 2026-11-25 ~17:40 PST (01:40 UTC Nov 26, ~1.7h after the UTC day closed — first-pass DefiLlama print, so treat as provisional until a confirmation re-run): TVL $598.5M (score 47.6, ratio 0.953 vs $628.3M 30 days ago) · USDC supply $1,700.2M (score 76.0, ratio 1.779 vs $955.6M) · DEX volume 7d avg $24.10M/day (score 62.0, ratio 1.277 vs $18.87M baseline) · fees 7d avg $93.4K/day (score 30.8, ratio 0.667 vs $140.0K). Sub-scores: Capital 61.8 · Activity 62.0 · Monetization 30.8. **Composite: 52.2 / 100** — essentially flat vs Nov 24's confirmed 52.3 (−0.1), still near the series low. The notable move is USDC supply: $1,532.4M → $1,700.2M (+$167.8M, +11.0% day-over-day), verified in DefiLlama's stablecoin series itself, and today's partial bucket already prints $1,708.3M, so the level persists into Nov 26 rather than looking like a one-day blip. That lifts the USDC ratio 1.694 → 1.779 even as TVL eased $609.5M → $598.5M (−1.8%). Fees are the drag again: the fees 7d average fell $97.6K → $93.4K/day (score 33.1 → 30.8, the lowest Monetization print of the series), while DEX volume ticked up ($23.41M → $24.10M/day). (Two identical runs at ~17:40 PST, so the script reproduces 52.2 exactly on current data — but do not QA Studio against 52.2 until a backfill re-run confirms it; prior first passes revised +0.2 to +1.2, except Nov 24 which held exactly.) Confirmation re-run 2026-11-26 ~06:37 PST, two identical runs: composite confirmed at **52.2** — no revision, the second consecutive provisional to hold exactly; all four components unchanged (TVL $598.4M, USDC $1,700.2M, DEX volume 7d avg $24.10M/day, fees 7d avg $93.5K/day). Still essentially flat vs Nov 24's confirmed 52.3 (−0.1) and near the series low. QA Studio against 52.2 for Nov 25.

Twelfth check-point — Thu Nov 26, 2026 (Thanksgiving), computed 2026-11-26 ~17:38 PST (01:38 UTC Nov 27, ~1.6h after the UTC day closed — first-pass DefiLlama print, so treat as provisional until a confirmation re-run): TVL $590.7M (score 47.0, ratio 0.941 vs $627.8M 30 days ago) · USDC supply $1,708.3M (score 75.3, ratio 1.744 vs $979.3M) · DEX volume 7d avg $22.43M/day (score 58.1, ratio 1.178 vs $19.04M baseline) · fees 7d avg $84.9K/day (score 26.5, ratio 0.601 vs $141.2K). Sub-scores: Capital 61.1 · Activity 58.1 · Monetization 26.5. **Composite: 49.4 / 100** — the first print below 50 in the series, down 2.8 vs Nov 25's confirmed 52.2, a new low. The drop is flow-driven on a holiday: Nov 26 single-day Arc DEX volume was $10.55M (vs $22.21M Nov 25, −52%) and single-day fees $47,350 (vs $75,645, −37%), pulling both 7-day averages down — fees 7d avg $93.5K → $84.9K/day (score 30.8 → 26.5, the lowest Monetization print of the series) and DEX volume 7d avg $24.10M → $22.43M/day (score 62.0 → 58.1). TVL eased only $598.4M → $590.7M (−1.3%) and USDC supply was essentially flat $1,700.2M → $1,708.3M (+0.5%), so the Nov 25 inflow level persists and the Capital leg is roughly flat (61.8 → 61.1). (Two identical runs at ~17:38 PST, so the script reproduces 49.4 exactly on current data — but do not QA Studio against 49.4 until a backfill re-run confirms it; prior first passes revised +0.2 to +1.2, except Nov 24 and Nov 25 which held exactly. Confirmation re-run 2026-11-27 ~06:37 PST, two identical runs: composite confirmed at **49.7** — revised up +0.3 from the provisional 49.4; fees 7d avg revised up $84.9K → $87.0K/day (score 26.5 → 27.5, still the lowest Monetization print of the series), TVL $590.7M → $590.2M (score 47.0 → 46.9); USDC supply and DEX volume unchanged. Still the first print below 50 and the series low. QA Studio against 49.7 for Nov 26.)

Thirteenth check-point — Fri Nov 27, 2026, computed 2026-11-28 ~18:43 PST (02:43 UTC Nov 29, ~2.7h after the UTC day closed — first-pass DefiLlama print, so treat as provisional until a confirmation re-run): TVL $590.1M (score 47.1, ratio 0.943 vs $625.6M 30 days ago) · USDC supply $1,697.5M (score 73.9, ratio 1.682 vs $1,009.3M) · DEX volume 7d avg $20.23M/day (score 52.0, ratio 1.041 vs $19.43M baseline) · fees 7d avg $78.4K/day (score 23.1, ratio 0.548 vs $143.2K). Sub-scores: Capital 60.5 · Activity 52.0 · Monetization 23.1. **Composite: 46.1 / 100** — down 3.6 from Nov 26's confirmed 49.7, a new series low and the second consecutive print below 50. The drop is a 7-day-window rollover, not Nov 27 collapsing further: single-day Nov 27 Arc DEX volume was $11.81M and fees $72,723 — both *up* vs Thanksgiving Nov 26 ($10.55M / $62,221). The 7-day averages fell because strong Nov 20 rolled out of the window (single-day Nov 20: volume $27.12M, fees $132,297). Capital is nearly unchanged; the fall is Activity and Monetization. (Confirmation re-run 2026-11-29 ~02:43 PST: composite confirmed at **46.2** — revised up +0.1 from the provisional 46.1; TVL revised up $590.1M → $590.7M (score 47.1, ratio 0.944 vs $625.6M), other components unchanged. Re-run 2026-11-29 ~09:36 PST reproduces 46.2 exactly. QA Studio against 46.2 for Nov 27.)

Fourteenth check-point — Sat Nov 28, 2026, computed 2026-11-28 ~18:43 PST (02:43 UTC Nov 29, ~2.7h after the UTC day closed — first-pass DefiLlama print, so treat as provisional until a confirmation re-run): TVL $587.9M (score 47.2, ratio 0.946 vs $621.6M 30 days ago) · USDC supply $1,710.1M (score 71.0, ratio 1.567 vs $1,091.6M) · DEX volume 7d avg $18.66M/day (score 47.2, ratio 0.945 vs $19.75M baseline) · fees 7d avg $73,166/day (score 21.6, ratio 0.525 vs $139.3K). Sub-scores: Capital 59.1 · Activity 47.2 · Monetization 21.6. **Composite: 43.7 / 100** — a new series low and the third consecutive print below 50. Same shape as Nov 27: the drop is 7-day-window rollover, not Nov 28 collapsing. Single-day Nov 28 Arc DEX volume was $15.59M — up vs Nov 27 ($11.81M) and Nov 26 ($10.55M) — but the 7d averages fell because strong Nov 21 rolled out (single-day Nov 21: $26.65M volume, $98,221 fees) and Nov 28's fees came in below Nov 27's. USDC's score fell despite supply rising because the 30-days-ago baseline rolled from $1,009M up to $1,092M. (Confirmation re-run 2026-11-29 ~09:36 PST, three identical runs: composite confirmed at **43.8** — revised up +0.1 from the provisional 43.7; fees 7d avg revised up $73,166 → $74,070/day (score 21.6 → 22.0, still the lowest Monetization print of the series), single-day Nov 28 fees revised $61,058 → $67,388; TVL, USDC supply and DEX volume unchanged. Sub-scores: Capital 59.1 · Activity 47.2 · Monetization 22.0. QA Studio against 43.8 for Nov 28.)

Fifteenth check-point — Sun Nov 29, 2026, computed 2026-11-30 ~08:44 PST (16:44 UTC Nov 30, ~16.7h after the UTC day closed — later than the usual ~40-min first pass and in the same lag band as the confirmation re-runs, so treat as provisional until a confirmation re-run): TVL $591.9M (score 52.0, ratio 1.041 vs $568.5M 30 days ago) · USDC supply $1,722.5M (score 72.1, ratio 1.608 vs $1,071.5M) · DEX volume 7d avg $18.39M/day (score 46.2, ratio 0.927 vs $19.84M baseline) · fees 7d avg $75,930/day (score 23.4, ratio 0.553 vs $137.4K). Sub-scores: Capital 62.1 · Activity 46.2 · Monetization 23.4. **Composite: 45.0 / 100** — up 1.2 from Nov 28's confirmed 43.8, the first uptick after five straight declines and still the fourth consecutive print below 50. The move is small and mixed: fees 7d avg ticked up $74,070 → $75,930/day (score 22.0 → 23.4) and TVL rose $587.9M → $591.9M (+0.7%), while DEX volume 7d avg eased $18.66M → $18.39M/day (score 47.2 → 46.2, now below its trailing baseline for the first time in the series) and USDC supply rose $1,710.1M → $1,722.5M (+0.7%). (Confirmation re-run 2026-11-30 ~09:37 PST, two identical runs: composite confirmed at **45.0** — no revision; all four components unchanged (TVL $591.9M, USDC $1,722.5M, DEX volume 7d avg $18.39M/day, fees 7d avg $75,938/day vs $75,930 provisional — an $8 rounding-level move with no score impact). QA Studio against 45.0 for Nov 29.)

Sixteenth check-point — Mon Nov 30, 2026, computed 2026-11-30 ~18:42 PST (02:42 UTC Dec 1, ~2.7h after the UTC day closed — first-pass DefiLlama print, so treat as provisional until a confirmation re-run): TVL $595.1M (score 50.7, ratio 1.014 vs $586.8M 30 days ago) · USDC supply $1,731.3M (score 71.1, ratio 1.568 vs $1,104.4M) · DEX volume 7d avg $17.10M/day (score 41.6, ratio 0.844 vs $20.27M baseline) · fees 7d avg $66,858/day (score 19.2, ratio 0.488 vs $137.0K). Sub-scores: Capital 60.9 · Activity 41.6 · Monetization 19.2. **Composite: 41.8 / 100** — down 3.2 from Nov 29's confirmed 45.0, a new series low and the fifth consecutive print below 50. The drop is fee-driven: single-day Nov 30 Arc DEX volume was $20.41M — up vs Nov 29 ($17.70M) — but single-day fees printed $36,802, down 55% vs Nov 29 ($81,119), pulling fees 7d avg down $75,930 → $66,858/day (score 23.4 → 19.2, the lowest Monetization print of the series). DEX volume 7d avg also fell $18.39M → $17.10M/day as strong Nov 23 rolled out of the window. Capital is nearly unchanged: TVL rose $591.9M → $595.1M (+0.5%) and USDC supply rose $1,722.5M → $1,731.3M (+0.5%). Caution: the Dec 1 partial bucket currently mirrors Nov 30 almost exactly (fees $36,785 vs $36,802; DEX volume $20.42M vs $20.41M), which suggests the Nov 30 fee bucket may still be settling — treat 41.8 as provisional and do not QA Studio against it until a confirmation re-run. (Two identical runs at ~18:42 PST reproduce 41.8 exactly on current data.) (Confirmation re-run 2026-12-01 ~06:37 PST, two identical runs: composite confirmed at **43.1** — revised up +1.3 from the provisional 41.8, the largest revision in the series; fees 7d avg revised up $66,858 → $75,770/day (score 19.2 → 23.4) — single-day Nov 30 fees revised $36,802 → $99,185, confirming the settling-bucket caution; TVL, USDC supply and DEX volume 7d avg unchanged. Sub-scores: Capital 60.9 · Activity 41.6 · Monetization 23.4. Still a new series low and the fifth consecutive print below 50, but the Nov 30 fee collapse was a data artifact, not a real drop. QA Studio against 43.1 for Nov 30.)

Seventeenth check-point — Tue Dec 1, 2026, computed 2026-12-02 ~07:37 PST (15:37 UTC Dec 2, ~15.6h after the UTC day closed — in the same lag band as the confirmation re-runs, so backfill is further along than a first pass, but treat as provisional until a confirmation re-run): TVL $624.8M (score 52.9, ratio 1.060 vs $589.5M 30 days ago) · USDC supply $1,754.9M (score 72.3, ratio 1.616 vs $1,085.8M) · DEX volume 7d avg $17.21M/day (score 41.5, ratio 0.841 vs $20.46M baseline) · fees 7d avg $78,492/day (score 25.0, ratio 0.578 vs $135.8K). Sub-scores: Capital 62.6 · Activity 41.5 · Monetization 25.0. **Composite: 44.3 / 100** — up 1.2 from Nov 30's confirmed 43.1, the second uptick after the series low, still the sixth consecutive print below 50. The move is capital-driven: TVL rose $595.1M → $624.8M (+5.0% day-over-day, the largest single-day TVL rise of the series) and USDC supply rose $1,731.3M → $1,754.9M (+1.4%), lifting Capital 60.9 → 62.6. Flows are essentially flat: single-day Dec 1 Arc DEX volume was $22.22M — up vs Nov 30 ($20.41M) — but the 7d average only ticked $17.10M → $17.21M/day as strong Nov 24 rolled out of the window; single-day fees were $91,163 vs Nov 30's revised $99,185, with the fees 7d average up $75,770 → $78,492/day (score 23.4 → 25.0). (Two identical runs at ~07:37 PST reproduce 44.3 exactly on current data — but do not QA Studio against 44.3 until a confirmation re-run; prior first passes revised +0.2 to +1.3, and Nov 30's provisional revised +1.3 on fee backfill.) (Confirmation re-run 2026-12-02 ~09:40 PST, two identical runs: composite confirmed at **44.3** — no revision; all four components unchanged (TVL $624.8M, USDC $1,754.9M, DEX volume 7d avg $17.21M/day, fees 7d avg $78,492/day). QA Studio against 44.3 for Dec 1.)

Eighteenth check-point — Wed Dec 2, 2026, computed 2026-12-04 ~06:40 PST (14:40 UTC Dec 4, ~38h after the UTC day closed — well past the backfill window, so treat as confirmed; two identical runs of compute_asof.py): TVL $643.1M (score 55.2, ratio 1.111 vs $578.9M 30 days ago) · USDC supply $1,710.0M (score 71.2, ratio 1.571 vs $1,088.7M) · DEX volume 7d avg $16.82M/day (score 40.2, ratio 0.820 vs $20.51M baseline) · fees 7d avg $78,790/day (score 25.7, ratio 0.589 vs $133.8K). Sub-scores: Capital 63.2 · Activity 40.2 · Monetization 25.7. **Composite: 44.3 / 100** — flat vs Dec 1's confirmed 44.3, the seventh consecutive print below 50. The mix shifted under a flat composite: TVL rose $624.8M → $643.1M (+2.9% day-over-day) but USDC supply eased $1,754.9M → $1,710.0M (−$44.9M, −2.6%), so Capital only ticked 62.6 → 63.2; flows were essentially flat — single-day Dec 2 Arc DEX volume was $19.48M vs Dec 1's $22.22M and single-day fees $77,731 vs $91,163, with the 7d averages barely moving ($17.21M → $16.82M/day; $78,492 → $78,790/day). QA Studio against 44.3 for Dec 2.

Nineteenth check-point — Thu Dec 3, 2026, computed 2026-12-04 ~06:45 PST (14:45 UTC Dec 4, ~14.7h after the UTC day closed — in the same lag band as the confirmation re-runs, but treat as provisional until a confirmation re-run): TVL $642.7M (score 55.8, ratio 1.124 vs $571.8M 30 days ago) · USDC supply $1,711.9M (score 70.5, ratio 1.545 vs $1,107.8M) · DEX volume 7d avg $23.27M/day (score 57.0, ratio 1.151 vs $20.21M baseline) · fees 7d avg $90,564/day (score 32.5, ratio 0.693 vs $130.6K). Sub-scores: Capital 63.2 · Activity 57.0 · Monetization 32.5. **Composite: 51.6 / 100** — up 7.3 from Dec 2's confirmed 44.3, the first print above 50 since Nov 25's 52.2 and the largest single-day rise of the series. The driver is selloff-day flows, not capital: single-day Dec 3 Arc DEX volume was $55.69M vs Dec 2's $19.48M (~2.9×) and single-day fees $144,636 vs $77,731, lifting both 7d averages sharply (volume $16.82M → $23.27M/day, score 40.2 → 57.0; fees $78,790 → $90,564/day, score 25.7 → 32.5 — the highest Monetization print since Nov 24). Capital was flat: TVL $643.1M → $642.7M (−0.1%) and USDC $1,710.0M → $1,711.9M (+0.1%). (Two identical runs of compute_asof.py plus an original compute_index.py cross-check, all 51.6 — but do not QA Studio against 51.6 until a confirmation re-run; prior first passes revised +0.2 to +1.3, and Dec 3's flows were extreme enough that backfill could still move the 7d averages. Confirmation re-run due Monday's digest.) (Confirmation re-run 2026-12-04 ~12:40 PST, two identical compute_asof.py runs plus a compute_index.py cross-check — all 51.6, all four components unchanged (TVL $642.7M, USDC $1,711.9M, DEX volume 7d avg $23.27M/day, fees 7d avg $90,564/day). QA Studio against **51.6** for Dec 3.)

Twentieth check-point — Fri Dec 4, 2026, computed 2026-12-05 ~06:45 PST (14:45 UTC Dec 5, ~14.7h after the UTC day closed — in the same lag band as the confirmation re-runs, but treat as provisional until a confirmation re-run): TVL $551.1M (score 45.8, ratio 0.919 vs $599.6M 30 days ago) · USDC supply $1,811.9M (score 71.4, ratio 1.578 vs $1,148.1M) · DEX volume 7d avg $29.62M/day (score 68.9, ratio 1.488 vs $19.91M baseline) · fees 7d avg $115,308/day (score 44.8, ratio 0.901 vs $127,953). Sub-scores: Capital 58.6 · Activity 68.9 · Monetization 44.8. **Composite: 57.5 / 100** — up 5.9 from Dec 3's confirmed 51.6, the second consecutive print above 50 and the highest since Nov 20's 59.7. The driver is selloff-day flows again: single-day Dec 4 Arc DEX volume was $56.29M vs Dec 3's $55.69M, and single-day fees jumped to $245,930 vs $144,636 — the largest single-day fee print of the series — lifting the fees 7d average $90,564 → $115,308/day (score 32.5 → 44.8, the highest Monetization print of the series) and the volume 7d average $23.27M → $29.62M/day (score 57.0 → 68.9, the highest Activity print of the series). Capital is the offset: TVL fell $642.7M → $551.1M (−14.2% day-over-day, −$91.6M) while USDC supply rose $1,711.9M → $1,811.9M (+$100.0M, +5.8%), so non-stable TVL fell roughly $190M — consistent with broad asset repricing on the deep selloff day (BTC −14.4%, ETH −13.7%), but first prints have overstated TVL drops before (Nov 20 Friday prints overstated the selloff by 4–6 points; Nov 27's Base drop was a reclassification reversal), so hold the TVL leg for the restated close. (Confirmation re-run 2026-12-05 ~11:40 PST, two identical compute_asof.py runs plus a compute_index.py cross-check — all 57.5, all four components unchanged (TVL $551.1M, USDC $1,811.9M, DEX volume 7d avg $29.62M/day, fees 7d avg $115,308/day). The TVL leg held on the restated close — the −14.2% TVL drop was real, not a first-print overstatement. QA Studio against **57.5** for Dec 4.)

Twenty-first check-point — Sat Dec 5, 2026, computed 2026-12-06 ~06:40 PST (14:40 UTC Dec 6, ~14.7h after the UTC day closed — in the same lag band as the confirmation re-runs, but treat as provisional until a confirmation re-run): TVL $528.5M (score 40.2, ratio 0.821 vs $644.0M 30 days ago) · USDC supply $1,767.6M (score 68.7, ratio 1.480 vs $1,194.0M) · DEX volume 7d avg $35.63M/day (score 77.1, ratio 1.837 vs $19.40M baseline) · fees 7d avg $129,995/day (score 53.2, ratio 1.065 vs $122,024). Sub-scores: Capital 54.5 · Activity 77.1 · Monetization 53.2. **Composite: 61.1 / 100** — up 3.6 from Dec 4's confirmed 57.5, the third consecutive print above 50 and a new series high (above Nov 20's 59.7). The driver is selloff-day flows for a third straight day, on a Saturday — normally the weekly volume trough: single-day Dec 5 Arc DEX volume was $83.57M vs Dec 4's $56.29M, the largest single-day volume print of the series, lifting the volume 7d average $29.62M → $35.63M/day (score 68.9 → 77.1, a new series high) and the fees 7d average $115,308 → $129,995/day (score 44.8 → 53.2, also a new series high) even though single-day fees eased $245,930 → $170,197. Capital is the offset and a new series low (54.5, below Dec 4's 58.6): TVL fell $551.1M → $528.5M (−4.1% day-over-day, −$22.6M) and USDC supply eased $1,811.9M → $1,767.6M (−$44.3M, −2.4%), reversing Dec 4's +$100M USDC inflow. Caution: first prints have overstated TVL drops before, so hold the TVL leg for the restated close. (Two identical runs of compute_asof.py for 2026-12-05 plus a compute_index.py cross-check — all 61.1 — but do not QA Studio against 61.1 until a confirmation re-run; prior first passes revised +0.2 to +1.3, and Dec 5's flows were extreme enough that backfill could still move the 7d averages. Confirmation re-run due Monday's digest.) (Confirmation re-run 2026-12-07 ~07:40 PST, two identical compute_asof.py runs: composite confirmed at **61.1** — no revision; all four components unchanged (TVL $528.5M, USDC $1,767.6M, DEX volume 7d avg $35.63M/day, fees 7d avg $129,995/day). The TVL leg held on the restated close. QA Studio against 61.1 for Dec 5.)

Twenty-second check-point — Sun Dec 6, 2026, computed 2026-12-07 ~07:45 PST (15:45 UTC Dec 7, ~15.6h after the UTC day closed — in the same lag band as the confirmation re-runs and Dec 1's first pass, but treat as provisional until a confirmation re-run): TVL $528.1M (score 43.9, ratio 0.884 vs $597.6M 30 days ago) · USDC supply $1,801.7M (score 69.7, ratio 1.518 vs $1,186.6M) · DEX volume 7d avg $38.24M/day (score 79.8, ratio 1.988 vs $19.23M baseline) · fees 7d avg $125,486/day (score 53.4, ratio 1.070 vs $117,302). Sub-scores: Capital 56.8 · Activity 79.8 · Monetization 53.4. **Composite: 62.9 / 100** — up 1.8 from Dec 5's confirmed 61.1, the fourth consecutive print above 50 and a new series high (above Nov 20's 59.7). The 7-day averages kept rising even as single-day flows cooled: single-day Dec 6 Arc DEX volume was $38.22M vs Dec 5's $83.57M and single-day fees $49,562 vs $170,197 — a Sunday, so a pullback from the selloff peak is expected — but both single-day prints are still well above the trailing 7-day averages, and the weak Nov 29 day rolled out of the window, so volume 7d avg rose $35.63M → $38.24M/day (score 77.1 → 79.8, a new series high) while fees 7d avg eased only $129,995 → $125,486/day (score 53.2 → 53.4, essentially flat). Capital ticked up 54.5 → 56.8: TVL was essentially flat $528.5M → $528.1M (−0.1%) while USDC supply rose $1,767.6M → $1,801.7M (+$34.1M, +1.9%). (Three identical runs — two compute_asof.py for 2026-12-06 plus a compute_index.py cross-check — all 62.9. Do not QA Studio against 62.9 until a confirmation re-run; prior first passes revised +0.2 to +1.3. Confirmation re-run due at/after Monday's digest.) (Confirmation re-run 2026-12-07 ~08:50 PST, two identical compute_asof.py runs for 2026-12-06 plus a compute_index.py cross-check — all **64.5**, revised up +1.6 from the provisional 62.9, the largest revision in the series: fees 7d avg revised $125,486 → $122,687/day, but the 30-day fees baseline also revised down $117,302 → $103,460, so Monetization rose 53.4 → 58.4 despite the lower fees 7d avg; TVL, USDC supply and DEX volume 7d avg essentially unchanged (TVL $528.1M, USDC $1,801.7M; volume 7d avg $38.24M → $37.92M/day on backfill, score unchanged at 79.8). QA Studio against **64.5** for Dec 6 — a new series high and the fourth consecutive print above 50.)

Twenty-third check-point — Mon Dec 7, 2026, computed 2026-12-08 ~09:40 PST (17:40 UTC Dec 8, ~17.6h after the UTC day closed — in the same lag band as the confirmation re-runs, but treat as provisional until a confirmation re-run): TVL $561.3M (score 46.3, ratio 0.929 vs $604.4M 30 days ago) · USDC supply $1,807.5M (score 66.4, ratio 1.405 vs $1,286.3M) · DEX volume 7d avg $40.56M/day (score 81.4, ratio 2.093 vs $19.38M baseline) · fees 7d avg $116,054/day (score 55.4, ratio 1.115 vs $104,097). Sub-scores: Capital 56.3 · Activity 81.4 · Monetization 55.4. **Composite: 63.9 / 100** — down 0.6 from Dec 6's confirmed 64.5, the fifth consecutive print above 50. The 7-day flow averages kept rising even as single-day flows cooled further: single-day Dec 7 Arc DEX volume was $34.96M vs Dec 6's $38.22M and single-day fees $49,077 vs $49,562, but both remain well above their trailing baselines and the weak Nov 30 day rolled out of the window, so volume 7d avg rose $37.92M → $40.56M/day (score 79.8 → 81.4, a new series high) while fees 7d avg eased $122,687 → $116,054/day (score 58.4 → 55.4). Capital was roughly flat (56.8 → 56.3): TVL rose $528.1M → $561.3M (+6.3% day-over-day) while USDC supply was essentially flat $1,801.7M → $1,807.5M (+0.3%). (Two identical compute_asof.py runs for 2026-12-07 plus a compute_index.py cross-check — all 63.9. Do not QA Studio against 63.9 until a confirmation re-run; prior first passes revised +0.2 to +1.6. Confirmation re-run due with the Dec 14 weekly digest.) (Confirmation re-run 2026-12-09 ~06:40 PST, two identical compute_asof.py runs for 2026-12-07 — composite confirmed at **63.9**, no revision; all four components unchanged (TVL $561.3M, USDC $1,807.5M, DEX volume 7d avg $40.56M/day, fees 7d avg $116,054/day). QA Studio against **63.9** for Dec 7.)
Twenty-fourth check-point — Tue Dec 8, 2026, computed 2026-12-09 ~06:40 PST (14:40 UTC Dec 9, ~14.7h after the UTC day closed — in the same lag band as the confirmation re-runs, but treat as provisional until a confirmation re-run): TVL $570.8M (score 47.5, ratio 0.950 vs $600.6M 30 days ago) · USDC supply $1,801.4M (score 66.3, ratio 1.403 vs $1,284.0M) · DEX volume 7d avg $40.98M/day (score 81.2, ratio 2.079 vs $19.71M baseline) · fees 7d avg $110,480/day (score 54.1, ratio 1.085 vs $101,806). Sub-scores: Capital 56.9 · Activity 81.2 · Monetization 54.1. **Composite: 63.6 / 100** — down 0.3 from Dec 7's confirmed 63.9, the sixth consecutive print above 50. Single-day flows cooled further: Dec 8 Arc DEX volume was $23.62M vs Dec 7's $34.96M and single-day fees $48,300 vs $49,077, but the 7-day averages held — volume 7d avg edged up $40.56M → $40.98M/day (score 81.4 → 81.2, essentially flat) while fees 7d avg eased $116,054 → $110,480/day (score 55.4 → 54.1). Capital ticked up (56.3 → 56.9): TVL rose $561.3M → $570.8M (+1.7% day-over-day) while USDC supply eased $1,807.5M → $1,801.4M (−0.3%). (Two identical compute_asof.py runs for 2026-12-08 plus a compute_index.py cross-check — all 63.6. Do not QA Studio against 63.6 until a confirmation re-run; prior first passes revised +0.2 to +1.6, though Nov 24, Nov 25 and Dec 7 held exactly. Confirmation re-run due with the Dec 14 weekly digest.)

Read: Arc's capital base is compounding fast (USDC supply 2.3× in 30 days is the standout),
while trading activity and fee generation are running slightly below their trailing baseline —
a chain stocking up on stablecoin capital faster than its usage is growing. That is exactly the
kind of divergence a single index with visible sub-scores is good at surfacing.

---

## 5. Notes and caveats

- **Points matching:** the Arc House opportunity says to use the same email as your Arc House
  account in Arc Studio, and qualifying builds *may* also receive the Arc Studio Builder badge,
  subject to verification. Separately, Circle's own Architects Program rules state points do not
  represent or guarantee token eligibility — treat the 200 points as the whole certain payoff.
- **"Fees generated by the chain" vs "by apps":** DefiLlama's Arc fees series is the sum of
  protocol (app) fees earned on Arc — 41 protocols currently report (24h leaders on 2026-11-15:
  Aave V4 $36.1K, Extended Perps $26.7K, Uniswap V4 $21.1K, Morpho Blue $17.6K). A per-app fee
  leaderboard is an easy v2 addition from the same endpoint's per-protocol list. Arc's gas fees
  (paid in USDC) are not in a clean free DefiLlama series; the index uses app fees as the
  monetization measure and labels it as such.
- **Breadth metric (optional v2):** DefiLlama lists 79 protocols deployed on Arc — protocol count
  over time is a reasonable ecosystem-breadth input if you want a fifth component later.
- **Revisions:** DefiLlama occasionally backfills the most recent complete day (we have seen
  weekend TVL prints revise by several % hours later). The app re-fetches on load, so it always
  shows the latest figure of record; no action needed.
- A Python mirror of the computation (`compute_index.py`) sits alongside this file and reproduces
  the worked example exactly — handy for re-checking Studio's output on any later date.
