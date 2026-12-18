#!/usr/bin/env python3
"""Build funding-rate + equity/token proxy daily series.

Funding: OKX public funding-rate-history (keyless; BTC/ETH USDT
swaps, 8h prints), daily mean annualized %. Hyperliquid attempted
as second venue and averaged in if it responds (rate-limited at
build time Dec 15 2026); Binance deliberately not used (user
exclusion). No OI history keyless -> no funding x OI.
Equities: Yahoo chart API daily closes CRCL/COIN/HOOD/SECZ
(SECZ = Securitize Corp, NYSE, trading). Trading days only in CSV;
alignment handled in test.
Tokens: DefiLlama coins API UNI/AERO/BNB daily prices (price only;
supply definitions irrelevant here). BNB added Dec 18 2026 per the
user's Dec 15 decision: BNB price as a model covariate is fine; the
Nov 3 Binance exclusion covers news/reporting, not price data. No
Binance source is used for any series.
Output: proxies_daily.csv (gitignored), cache panel/.cache/proxies/.
OKX history caps at ~3 months, so funding prints are merge-archived
in panel/.cache/proxies/okx_<inst>_archive.json (fundingTime -> rate,
append-only): re-running extends the series and never drops prints
that have aged out of the API window. Run at least quarterly.
Other sources are fetched fresh each run, cache as fallback only.
"""
import json
import os
import time
import urllib.request

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache", "proxies")
os.makedirs(CACHE, exist_ok=True)
START = "2026-08-01"  # buffer before Sep 15 window for lags/changes


def get(url, post=None, cache=None):
    """Fetch fresh; cache is a fallback for a failed fetch, never a
    substitute for one (a write-once cache would freeze the series
    at its first build)."""
    req = urllib.request.Request(
        url, data=post,
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"})
    try:
        d = json.load(urllib.request.urlopen(req, timeout=30))
    except Exception:
        if cache and os.path.exists(os.path.join(CACHE, cache)):
            print(f"fetch failed, using cache {cache}")
            return json.load(open(os.path.join(CACHE, cache)))
        raise
    if cache:
        json.dump(d, open(os.path.join(CACHE, cache), "w"))
    return d


def okx_funding(inst):
    """Paginate 8h funding prints back to START, merge into the
    append-only archive, and return daily mean annualized funding %.
    The archive is seeded from any pre-archive page caches so prints
    already aged out of the API window are not lost."""
    archive_path = os.path.join(CACHE, f"okx_{inst}_archive.json")
    archive = {}
    if os.path.exists(archive_path):
        archive = json.load(open(archive_path))
    for page in range(12):  # seed from legacy page caches, if any
        legacy = os.path.join(CACHE, f"okx_{inst}_{page}.json")
        if os.path.exists(legacy):
            for r in json.load(open(legacy)).get("data", []):
                archive.setdefault(str(r["fundingTime"]),
                                   float(r["realizedRate"] or r["fundingRate"]))
    after = None
    start_ms = int(pd.Timestamp(START, tz="UTC").timestamp() * 1000)
    for page in range(12):
        url = (f"https://www.okx.com/api/v5/public/funding-rate-history"
               f"?instId={inst}&limit=100")
        if after:
            url += f"&after={after}"
        d = get(url)  # fresh every run; archive is the persistence
        batch = d.get("data", [])
        if not batch:
            break
        for r in batch:
            archive[str(r["fundingTime"])] = float(
                r["realizedRate"] or r["fundingRate"])
        after = batch[-1]["fundingTime"]
        if int(after) < start_ms:
            break
        time.sleep(0.3)
    json.dump(archive, open(archive_path, "w"), sort_keys=True)
    s = pd.Series({pd.Timestamp(int(t), unit="ms", tz="UTC"): rate
                   for t, rate in archive.items()})
    s = s.sort_index()
    daily = s.groupby(s.index.floor("D")).mean() * 3 * 365 * 100
    daily.index = daily.index.tz_localize(None)
    return daily


def hl_funding(coin):
    try:
        body = json.dumps({
            "type": "fundingHistory", "coin": coin,
            "startTime": int(pd.Timestamp(START, tz="UTC").timestamp() * 1000),
        }).encode()
        d = get("https://api.hyperliquid.xyz/info", post=body,
                cache=f"hl_{coin}.json")
        # HL funding is hourly rate; annualized % = rate*24*365*100
        s = pd.Series({pd.Timestamp(r["time"], unit="ms", tz="UTC"):
                       float(r["fundingRate"]) for r in d}).sort_index()
        daily = s.groupby(s.index.floor("D")).mean() * 24 * 365 * 100
        daily.index = daily.index.tz_localize(None)
        return daily
    except Exception as e:
        print(f"Hyperliquid {coin} unavailable ({e}); OKX only")
        return None


def yahoo(ticker):
    p1 = int(pd.Timestamp(START, tz="UTC").timestamp())
    p2 = int(time.time())
    d = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
            f"?period1={p1}&period2={p2}&interval=1d",
            cache=f"yahoo_{ticker}.json")
    r = d["chart"]["result"][0]
    idx = pd.to_datetime(r["timestamp"], unit="s", utc=True).floor("D")
    s = pd.Series(r["indicators"]["quote"][0]["close"], index=idx)
    s.index = s.index.tz_localize(None)
    return s[~s.index.duplicated()].dropna()


def llama_coin(cid):
    start = int(pd.Timestamp(START, tz="UTC").timestamp())
    span = (pd.Timestamp.now(tz="UTC") - pd.Timestamp(START, tz="UTC")).days
    d = get(f"https://coins.llama.fi/chart/{cid}?start={start}"
            f"&span={span}&period=1d", cache=f"llama_{cid.split(':')[1]}.json")
    prices = d["coins"][cid]["prices"]
    idx = pd.to_datetime([p["timestamp"] for p in prices], unit="s", utc=True)
    s = pd.Series([p["price"] for p in prices], index=idx.floor("D"))
    s.index = s.index.tz_localize(None)
    return s[~s.index.duplicated()].dropna()


def main():
    out = {}
    for coin, inst in [("btc", "BTC-USDT-SWAP"), ("eth", "ETH-USDT-SWAP")]:
        okx = okx_funding(inst)
        hl = hl_funding(coin.upper())
        out[f"funding_{coin}_okx_ann_pct"] = okx
        if hl is not None and len(hl) > 30:
            out[f"funding_{coin}_hl_ann_pct"] = hl
            out[f"funding_{coin}_ann_pct"] = pd.concat([okx, hl], axis=1).mean(axis=1)
        else:
            out[f"funding_{coin}_ann_pct"] = okx
    for t in ["CRCL", "COIN", "HOOD", "SECZ"]:
        out[t.lower()] = yahoo(t)
    out["uni_usd"] = llama_coin("coingecko:uniswap")
    out["aero_usd"] = llama_coin("coingecko:aerodrome-finance")
    out["bnb_usd"] = llama_coin("coingecko:binancecoin")
    df = pd.DataFrame(out).sort_index()
    df = df[df.index >= START]
    df.index.name = "date"
    df.to_csv(os.path.join(HERE, "proxies_daily.csv"))
    print(df.notna().sum())
    print(df.index.min(), df.index.max())
    print(df.tail(3).round(3))


if __name__ == "__main__":
    main()
