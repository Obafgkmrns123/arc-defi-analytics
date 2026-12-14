#!/usr/bin/env python3
"""Build a daily growthepie block for the panel's covered chains.

Source: growthepie public API (keyless, CC BY; <=10 calls/min guidance,
hence the 6.1s spacing on uncached calls and the raw-JSON cache under
panel/.cache/growthepie/, gitignored). Master catalogue verified
2026-12-14: chains ethereum, base, ink, robinhood, optimism, arbitrum
all PROD with the metrics below; Arc is NOT in the catalogue (not an
Ethereum L2), so this block cannot speak to Arc directly.

Metrics (API key -> column): throughput -> throughput_mgas_s (gas/sec
in millions, EVM-equivalent gas only -- a physical activity measure,
not USD-denominated); daa -> daa (daily active addresses; period-native
uniques, so weekly/monthly uniques are not sums of daily); txcount;
fees -> chain_revenue_usd (gas fees paid to sequencer/validators);
app_revenue -> app_revenue_usd (fees apps charge users, ex-gas,
DefiLlama-sourced upstream); rent_paid -> rent_paid_usd (L2 data/
proof posting cost paid to Ethereum; n/a Ethereum); profit ->
profit_usd (chain revenue - rent; n/a Ethereum); txcosts ->
txcost_median_usd; stables_mcap -> stablecoin_usd; tvl -> tvs_usd
(total value secured, n/a Ethereum). The revenue decomposition
(chain vs app vs rent vs profit) is the point: who captures the fee.

Rows are UTC calendar dates, complete days only (rows after yesterday
UTC dropped; growthepie's daily series already ends at the last
complete day in practice, but do not rely on it). Output
growthepie_daily.csv is regenerable and not committed, like
chain_panel.csv / macro_daily.csv.
"""
import csv
import datetime
import json
import os
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (arc-defi-analytics research)"}
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache", "growthepie")
OUT = os.path.join(HERE, "growthepie_daily.csv")
BASE = "https://api.growthepie.com/v1/metrics/chains"
YESTERDAY = (datetime.datetime.now(datetime.timezone.utc).date()
             - datetime.timedelta(days=1)).isoformat()

# API chain key -> panel chain name (matches chain_panel.csv)
CHAINS = {"ethereum": "Ethereum", "base": "Base", "ink": "Ink",
          "robinhood": "Robinhood", "optimism": "Optimism",
          "arbitrum": "Arbitrum"}
# API metric key -> CSV column; per master.json supported_metrics
# 2026-12-14 (ethereum lacks tvl/rent_paid/profit).
METRICS = {"throughput": "throughput_mgas_s", "daa": "daa",
           "txcount": "txcount", "fees": "chain_revenue_usd",
           "app_revenue": "app_revenue_usd",
           "rent_paid": "rent_paid_usd", "profit": "profit_usd",
           "txcosts": "txcost_median_usd",
           "stables_mcap": "stablecoin_usd", "tvl": "tvs_usd"}
UNSUPPORTED = {"ethereum": {"tvl", "rent_paid", "profit"}}


def fetch(chain, metric):
    """Cached fetch; 6.1s spacing on cache misses (<=10 calls/min)."""
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{chain}_{metric}.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    url = f"{BASE}/{chain}/{metric}.json"
    for i in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            break
        except Exception as e:
            if i == 2:
                raise
            print(f"retry {chain}/{metric}: {e}")
            time.sleep(10)
    with open(path, "w") as f:
        json.dump(data, f)
    time.sleep(6.1)
    return data


def daily_series(payload):
    """Return {iso_date: value} from details.timeseries.daily.

    Column resolved from the types array: prefer 'usd' when present
    (tvl carries usd+eth), else 'value'.
    """
    daily = payload["details"]["timeseries"]["daily"]
    types = daily["types"]
    idx = types.index("usd") if "usd" in types else types.index("value")
    out = {}
    for row in daily["data"]:
        date = datetime.datetime.fromtimestamp(
            row[0] / 1000, datetime.timezone.utc).date().isoformat()
        if date <= YESTERDAY and row[idx] is not None:
            out[date] = row[idx]
    return out, types


def main():
    rows = {}  # (date, chain) -> dict
    coverage = []
    for chain_key, chain in CHAINS.items():
        for metric, col in METRICS.items():
            if metric in UNSUPPORTED.get(chain_key, set()):
                continue
            series, types = daily_series(fetch(chain_key, metric))
            dates = sorted(series)
            # interior missingness within the covered span
            span = (datetime.date.fromisoformat(dates[-1])
                    - datetime.date.fromisoformat(dates[0])).days + 1
            coverage.append((chain, metric, types, dates[0], dates[-1],
                             len(dates), span - len(dates)))
            for date, val in series.items():
                rows.setdefault((date, chain), {})[col] = val
    cols = ["date", "chain"] + list(METRICS.values())
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for (date, chain) in sorted(rows):
            w.writerow({"date": date, "chain": chain, **rows[(date, chain)]})
    print(f"wrote {OUT}: {len(rows)} chain-days, through {YESTERDAY}")
    print(f"{'chain':10s} {'metric':12s} {'types':18s} {'start':10s} "
          f"{'end':10s} {'n':>6s} {'gaps':>5s}")
    for chain, metric, types, start, end, n, gaps in coverage:
        print(f"{chain:10s} {metric:12s} {','.join(types):18s} {start} "
              f"{end} {n:6d} {gaps:5d}")


if __name__ == "__main__":
    main()
