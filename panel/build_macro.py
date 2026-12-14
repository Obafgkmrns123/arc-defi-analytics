#!/usr/bin/env python3
"""Build a daily macro covariate block aligned to UTC dates.

Keyless sources (verified 2026-12-13; FRED fredgraph.csv was unreachable
from this VM -- connection timeout, zero bytes -- so FRED series are
substituted as noted; re-check FRED before assuming these proxies are
still necessary):
- tga_mn: Treasury Fiscal Data API, Daily Treasury Statement, TGA closing
  balance, $mn. Published next business day -> lag 1d in any regression
  on same-day crypto activity (look-ahead otherwise).
- rrp_usd: NY Fed markets API, ON RRP total amount accepted, $. Operation
  runs early afternoon ET, result published same day.
- vix: CBOE official VIX history CSV, daily close (same underlying as
  FRED VIXCLS).
- dxy: ICE US Dollar Index (DX-Y.NYB) via Yahoo Finance chart API.
  SUBSTITUTE for Fed broad dollar DTWEXBGS: narrower (6 currencies,
  ~58% EUR) -- label as ICE DXY, not broad dollar.
- hyg_usd: iShares HYG ETF close via Yahoo. PROXY for ICE HY OAS
  (BAMLH0A0HYM2): price return mixes spread and duration; HYG down
  roughly = spreads wider. Not an OAS level.
- eth_usd / btc_usd: DefiLlama coins chart API daily closes (UTC).
- DROPPED: WRESBAL reserve balances (weekly) -- FRED unreachable and no
  keyless substitute found; TGA + RRP carry the liquidity-flow signal.

Alignment: rows are UTC calendar dates. US-market closes (VIX/DXY/HYG)
are ~21:00 UTC same date; crypto volume is the full UTC day, so
same-date macro changes include ~3h of crypto trading after the US
close and miss the prior evening -- an approximation, stated in notes.
Business-day series are stored as published (no forward-fill); merge /
change construction is the test script's job. Rows after yesterday UTC
are dropped (complete days only).
"""
import csv
import datetime
import json
import os
import time
import urllib.parse
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (arc-defi-analytics research)"}
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "macro_daily.csv")
START = "2021-01-01"
YESTERDAY = (datetime.datetime.now(datetime.timezone.utc).date()
             - datetime.timedelta(days=1)).isoformat()


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=90) as r:
                return r.read().decode()
        except Exception as e:
            if i == tries - 1:
                raise
            print(f"  retry {i+1} after {e}")
            time.sleep(5 * (i + 1))


def tga():
    out, page = {}, 1
    while True:
        q = urllib.parse.urlencode({
            "fields": "record_date,account_type,open_today_bal",
            "filter": (f"record_date:gte:{START},"
                       "account_type:eq:Treasury General Account (TGA) "
                       "Closing Balance"),
            "page[size]": 1000, "page[number]": page,
            "sort": "record_date"})
        data = json.loads(fetch(
            "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
            f"/v1/accounting/dts/operating_cash_balance?{q}"))
        for row in data["data"]:
            # API quirk: the balance sits in open_today_bal even on the
            # Closing Balance row; close_today_bal is null (verified
            # 2026-12-13, TGA 2026-12-10 = 805,541 $mn).
            v = row["open_today_bal"]
            if v not in (None, "null"):
                out[row["record_date"]] = float(v)
        if page >= data["meta"]["total-pages"]:
            break
        page += 1
    print(f"TGA: {len(out)} obs, {min(out)}..{max(out)}")
    return out


def rrp():
    """NY Fed ON RRP accepted amount, chunked by year (API range limits)."""
    out = {}
    for year in range(2021, 2027):
        url = ("https://markets.newyorkfed.org/api/rp/reverserepo/"
               f"propositions/search.json?startDate={year}-01-01"
               f"&endDate={year}-12-31")
        ops = json.loads(fetch(url))["repo"]["operations"]
        for o in ops:
            if o["operationType"] == "Reverse Repo":
                out[o["operationDate"]] = float(o["totalAmtAccepted"])
    print(f"RRP: {len(out)} obs, {min(out)}..{max(out)}")
    return out


def vix():
    out = {}
    text = fetch("https://cdn.cboe.com/api/global/us_indices/daily_prices/"
                 "VIX_History.csv")
    for line in text.strip().splitlines()[1:]:
        parts = line.split(",")
        if len(parts) < 5:
            continue
        d = datetime.datetime.strptime(parts[0], "%m/%d/%Y").strftime("%Y-%m-%d")
        if d >= START:
            out[d] = float(parts[4])
    print(f"VIX: {len(out)} obs, {min(out)}..{max(out)}")
    return out


def yahoo(symbol):
    p1 = int(datetime.datetime(2021, 1, 1,
                               tzinfo=datetime.timezone.utc).timestamp())
    p2 = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(symbol)}?period1={p1}&period2={p2}"
           "&interval=1d")
    result = json.loads(fetch(url))["chart"]["result"][0]
    out = {}
    for ts, close in zip(result["timestamp"],
                         result["indicators"]["quote"][0]["close"]):
        if close is None:
            continue
        d = datetime.datetime.fromtimestamp(
            ts, datetime.timezone.utc).strftime("%Y-%m-%d")
        out[d] = float(close)
    print(f"Yahoo {symbol}: {len(out)} obs, {min(out)}..{max(out)}")
    return out


def llama_price(coin):
    # chunked by year: single multi-year span returns HTTP 400
    out = {}
    for year in range(2021, 2027):
        start_ts = int(datetime.datetime(year, 1, 1,
                                         tzinfo=datetime.timezone.utc).timestamp())
        url = (f"https://coins.llama.fi/chart/coingecko:{coin}"
               f"?start={start_ts}&span=366&period=1d")
        prices = json.loads(fetch(url))["coins"][f"coingecko:{coin}"]["prices"]
        for p in prices:
            d = datetime.datetime.fromtimestamp(
                p["timestamp"], datetime.timezone.utc).strftime("%Y-%m-%d")
            if d.startswith(str(year)):
                out[d] = float(p["price"])
    print(f"DefiLlama {coin}: {len(out)} obs, {min(out)}..{max(out)}")
    return out


def main():
    series = {
        "tga_mn": tga(),
        "rrp_usd": rrp(),
        "vix": vix(),
        "dxy": yahoo("DX-Y.NYB"),
        "hyg_usd": yahoo("HYG"),
        "eth_usd": llama_price("ethereum"),
        "btc_usd": llama_price("bitcoin"),
    }
    dates = sorted({d for s in series.values() for d in s
                    if START <= d <= YESTERDAY})
    rows = []
    for d in dates:
        row = {"date": d}
        for name, s in series.items():
            row[name] = s.get(d, "")
        rows.append(row)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["date"] + list(series))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {OUT}: {len(rows)} rows, {rows[0]['date']}..{rows[-1]['date']}")


if __name__ == "__main__":
    main()
