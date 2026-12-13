# Arc Health Index + DeFi activity analytics

Seed repository for two related projects:

1. **Arc Health Index** — a daily 0–100 composite of Arc chain growth/health
   from DefiLlama data: TVL and USDC supply (stock metrics, 30d ratio),
   DEX volume and protocol fees (flow metrics, 7d-smoothed). Complete UTC
   days only; provisional prints are never treated as confirmed.
2. **Cross-chain DeFi activity model** (planned) — predicting DEX volume/fee
   fluctuations across Arc, Base, and Ink, benchmarked against an
   own-history weekday-seasonality baseline.

## Layout

- `arc_index/compute_index.py` — compute the index for the latest complete day
- `arc_index/compute_asof.py` — compute the index as of any complete UTC day
  (backfill / QA against confirmed checkpoints)
- `docs/arc-studio-package.md` — methodology, scoring, confirmed checkpoints

## Data sources

- DefiLlama public API (key-free): chain TVL, stablecoin supply, DEX volume,
  protocol fees.
- Optional: Etherscan API v2 (chainid 5042) for transactions / new addresses;
  needs a free API key, supplied via environment variable — never committed.

## Caveats

- DefiLlama's last daily bucket is partial while dated today; scripts drop it.
- Figures printed within ~1h after UTC midnight can be provisional and revise;
  QA only against confirmed checkpoints in the methodology doc.
