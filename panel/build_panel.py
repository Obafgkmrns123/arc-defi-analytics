#!/usr/bin/env python3
"""Build a daily chain panel (7 Aero chains) from DefiLlama free endpoints.
Complete UTC days only (today's partial bucket dropped).
Columns: date, chain, weekday, tvl_usd, dex_volume_usd, fees_usd, stablecoin_usd,
plus log levels and 1d log changes for volume/fees/tvl.

Correction 2026-12-31 (external code review, Prompt 5 P1): a 1d log
change is computed only when the previous valid observation is exactly
one calendar day earlier. Previously the most recent available value
was used regardless of gap, so a change spanning a missing day was
mislabeled as a one-day change.
"""
import csv, datetime, json, math, os, urllib.parse, urllib.request

CHAINS = ["Ethereum", "Base", "Optimism", "Arbitrum", "Arc", "Ink", "Robinhood"]
UA = {"User-Agent": "arc-defi-analytics-panel/0.1"}
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain_panel.csv")


def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


def dstr(ts):
    return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")


def dlog_series(dates, values):
    """One-day log changes aligned to `dates` (ISO strings, sorted).

    Entry i is log(values[i] / values[j]) only when the previous valid
    (positive) observation j is exactly one calendar day before
    dates[i]; otherwise None. A missing intermediate day therefore
    yields None, not a multi-day change labeled as one-day.
    """
    out = []
    prev_date, prev_value = None, None
    for d, v in zip(dates, values):
        cur = datetime.date.fromisoformat(d)
        if (v and prev_value and v > 0 and prev_value > 0
                and (cur - prev_date).days == 1):
            out.append(math.log(v / prev_value))
        else:
            out.append(None)
        if v and v > 0:
            prev_date, prev_value = cur, v
    return out


def main():
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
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
        dates = sorted(d for d in set(tvl) | set(dex) | set(fees) if d < today)
        chain_rows = []
        for d in dates:
            chain_rows.append({
                "date": d, "chain": chain,
                "weekday": datetime.date.fromisoformat(d).strftime("%a"),
                "tvl_usd": tvl.get(d), "dex_volume_usd": dex.get(d),
                "fees_usd": fees.get(d), "stablecoin_usd": stables.get(d),
            })
        for k, col in [("tvl_usd", "dlog_tvl"), ("dex_volume_usd", "dlog_volume"),
                       ("fees_usd", "dlog_fees")]:
            changes = dlog_series(dates, [r[k] for r in chain_rows])
            for r, chg in zip(chain_rows, changes):
                r[col] = chg
        rows.extend(chain_rows)
        print(chain, "rows", len(dates), "range", dates[0] if dates else None, dates[-1] if dates else None)

    fields = ["date", "chain", "weekday", "tvl_usd", "dex_volume_usd", "fees_usd",
              "stablecoin_usd", "dlog_tvl", "dlog_volume", "dlog_fees"]
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT, len(rows), "rows")


if __name__ == "__main__":
    main()
