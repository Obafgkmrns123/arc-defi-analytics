#!/usr/bin/env python3
"""Build a daily chain panel (7 Aero chains) from DefiLlama free endpoints.
Complete UTC days only (today's partial bucket dropped).
Columns: date, chain, weekday, tvl_usd, dex_volume_usd, fees_usd, stablecoin_usd,
plus log levels and 1d log changes for volume/fees/tvl.
"""
import csv, datetime, json, math, os, urllib.parse, urllib.request

CHAINS = ["Ethereum", "Base", "Optimism", "Arbitrum", "Arc", "Ink", "Robinhood"]
UA = {"User-Agent": "arc-defi-analytics-panel/0.1"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain_panel.csv")
TODAY = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))

def dstr(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")

rows = []
for chain in CHAINS:
    q = urllib.parse.quote(chain)
    tvl = {dstr(x["date"]): x["tvl"] for x in get(f"https://api.llama.fi/v2/historicalChainTvl/{q}")}
    dex = {dstr(ts): v for ts, v in get(f"https://api.llama.fi/overview/dexs/{q}?excludeTotalDataChartBreakdown=true")["totalDataChart"]}
    fees = {dstr(ts): v for ts, v in get(f"https://api.llama.fi/overview/fees/{q}?excludeTotalDataChartBreakdown=true")["totalDataChart"]}
    try:
        stables = {dstr(x["date"]): x["totalCirculatingUSD"].get("peggedUSD") for x in get(f"https://stablecoins.llama.fi/stablecoincharts/{q}")}
    except Exception:
        stables = {}
    dates = sorted(d for d in set(tvl) | set(dex) | set(fees) if d < TODAY)
    prev = {}
    for d in dates:
        r = {
            "date": d, "chain": chain,
            "weekday": datetime.date.fromisoformat(d).strftime("%a"),
            "tvl_usd": tvl.get(d), "dex_volume_usd": dex.get(d),
            "fees_usd": fees.get(d), "stablecoin_usd": stables.get(d),
        }
        for k, col in [("tvl_usd", "dlog_tvl"), ("dex_volume_usd", "dlog_volume"), ("fees_usd", "dlog_fees")]:
            v, p = r[k], prev.get(k)
            r[col] = (math.log(v / p) if v and p and v > 0 and p > 0 else None)
            if v:
                prev[k] = v
        rows.append(r)
    print(chain, "rows", len(dates), "range", dates[0] if dates else None, dates[-1] if dates else None)

fields = ["date", "chain", "weekday", "tvl_usd", "dex_volume_usd", "fees_usd",
          "stablecoin_usd", "dlog_tvl", "dlog_volume", "dlog_fees"]
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print("wrote", OUT, len(rows), "rows")
