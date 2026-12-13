"""Arc Health Index core: fetch DefiLlama series, score, composite.

Methodology (see docs/arc-studio-package.md):
- Stock metrics (TVL, USDC supply): last complete day vs 30 days earlier.
- Flow metrics (DEX volume, fees): trailing 7d mean vs prior-30d mean,
  each day capped at 3x the baseline median.
- Score(r) = 100 * r^2 / (1 + r^2), r clamped to [0.2, 5].
- Composite = (0.30*Capital + 0.25*Activity + 0.25*Monetization) / 0.80
  (Users leg is key-gated and renormalized out).
Complete UTC days only: today's partial bucket is always dropped, and
series can be truncated at an as-of date for backfill/QA.
"""
import datetime
import json
import statistics
import urllib.request

UA = {"User-Agent": "arc-health-index"}


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def _dstr(ts):
    return datetime.datetime.fromtimestamp(
        int(ts), datetime.timezone.utc).strftime("%Y-%m-%d")


def fetch_series():
    """Return {name: {date: value}} for the four component series."""
    tvl = { _dstr(x["date"]): x["tvl"] for x in
            _get("https://api.llama.fi/v2/historicalChainTvl/Arc") }
    dex = { _dstr(ts): v for ts, v in _get(
        "https://api.llama.fi/overview/dexs/Arc"
        "?excludeTotalDataChartBreakdown=true")["totalDataChart"] }
    fees = { _dstr(ts): v for ts, v in _get(
        "https://api.llama.fi/overview/fees/Arc"
        "?excludeTotalDataChartBreakdown=true")["totalDataChart"] }
    usdc = { _dstr(x["date"]): x["totalCirculatingUSD"]["peggedUSD"] for x in
             _get("https://stablecoins.llama.fi/stablecoincharts/Arc"
                  "?stablecoin=2") }
    return {"TVL": tvl, "USDC supply": usdc,
            "DEX volume": dex, "App+chain fees": fees}


def score(ratio):
    r = min(max(ratio, 0.2), 5.0)
    return 100.0 * r * r / (1.0 + r * r)


def _flow(series):
    days = sorted(series)
    cur_days, base_days = days[-7:], days[-37:-7]
    cap = 3.0 * statistics.median([series[d] for d in base_days])
    capped = [min(series[d], cap) for d in cur_days + base_days]
    cur = statistics.mean(capped[:7])
    base = statistics.mean(capped[7:])
    return cur, base


def _stock(series):
    days = sorted(series)
    return series[days[-1]], series[days[-31]]


KINDS = {"TVL": "stock", "USDC supply": "stock",
         "DEX volume": "flow", "App+chain fees": "flow"}


def compute(series_map, asof=None):
    """Composite + components as of a complete UTC day (default: latest)."""
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    cutoff = min(asof or today, today)
    if asof is None:
        # latest complete day = yesterday UTC at the latest
        cutoff = (datetime.datetime.now(datetime.timezone.utc)
                  - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    components = {}
    for name, series in series_map.items():
        s = {d: v for d, v in series.items() if d <= cutoff}
        cur, base = (_stock if KINDS[name] == "stock" else _flow)(s)
        ratio = cur / base
        components[name] = {"score": score(ratio), "current": cur,
                            "baseline": base, "ratio": ratio,
                            "last_day": max(s)}
    capital = (components["TVL"]["score"]
               + components["USDC supply"]["score"]) / 2
    activity = components["DEX volume"]["score"]
    monetization = components["App+chain fees"]["score"]
    composite = (0.30 * capital + 0.25 * activity
                 + 0.25 * monetization) / 0.80
    return {"date": min(c["last_day"] for c in components.values()),
            "composite": composite, "capital": capital,
            "activity": activity, "monetization": monetization,
            "components": components}


def build_history(series_map, start="2026-11-15", end=None):
    """Daily composite series from `start` to latest complete day."""
    today = datetime.datetime.now(datetime.timezone.utc).date()
    last = (today - datetime.timedelta(days=1)).isoformat()
    if end:
        last = min(last, end)
    out, day = [], datetime.date.fromisoformat(start)
    while day.isoformat() <= last:
        try:
            r = compute(series_map, asof=day.isoformat())
            out.append({"date": r["date"],
                        "composite": round(r["composite"], 1),
                        "capital": round(r["capital"], 1),
                        "activity": round(r["activity"], 1),
                        "monetization": round(r["monetization"], 1)})
        except (IndexError, KeyError, statistics.StatisticsError):
            pass
        day += datetime.timedelta(days=1)
    return out
