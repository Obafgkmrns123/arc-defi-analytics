"""Compute the Arc Health Index as of a given complete UTC day.

Same methodology as compute_index.py (stock = last day vs 30 days ago;
flow = 7d mean vs prior-30d mean, capped at 3x median), but truncates
every series at END_DATE so a missed checkpoint (e.g. Dec 2) can be
computed/confirmed after the fact, and a fresh day can be re-run for
confirmation. Usage: python3 compute_asof.py 2026-12-02
"""
import json, math, statistics, sys, urllib.request, datetime

UA = {'User-Agent': 'arc-index-prototype'}
def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))

def dstr(ts): return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime('%Y-%m-%d')

end = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')

tvl = {dstr(x['date']): x['tvl'] for x in get('https://api.llama.fi/v2/historicalChainTvl/Arc')}
dex = {dstr(ts): v for ts, v in get('https://api.llama.fi/overview/dexs/Arc?excludeTotalDataChartBreakdown=true')['totalDataChart']}
fees = {dstr(ts): v for ts, v in get('https://api.llama.fi/overview/fees/Arc?excludeTotalDataChartBreakdown=true')['totalDataChart']}
usdc = {dstr(x['date']): x['totalCirculatingUSD']['peggedUSD'] for x in get('https://stablecoins.llama.fi/stablecoincharts/Arc?stablecoin=2')}

def complete(series):
    return {d: v for d, v in series.items() if d <= end}

def score(r):
    r = min(max(r, 0.2), 5.0)
    return 100.0 * r * r / (1.0 + r * r)

def flow_score(series):
    days = sorted(series)
    cur_days, base_days = days[-7:], days[-37:-7]
    med = statistics.median([series[d] for d in base_days])
    cap = 3.0 * med
    capped = [min(series[d], cap) for d in cur_days + base_days]
    cur = statistics.mean(capped[:7]); base = statistics.mean(capped[7:])
    return score(cur / base), cur, base, cur / base

def stock_score(series):
    days = sorted(series)
    now, then = series[days[-1]], series[days[-31]]
    return score(now / then), now, then, now / then

res = {}
for name, series, kind in [('TVL', tvl, 'stock'), ('USDC supply', usdc, 'stock'),
                            ('DEX volume', dex, 'flow'), ('App+chain fees', fees, 'flow')]:
    s = complete(series)
    fn = stock_score if kind == 'stock' else flow_score
    sc, cur, base, r = fn(s)
    res[name] = (sc, cur, base, r, max(s))

for name, (sc, cur, base, r, last) in res.items():
    print(f"{name:16s} score {sc:5.1f}  current {cur:>16,.0f}  baseline {base:>16,.0f}  ratio {r:.3f}  last complete day {last}")

capital = (res['TVL'][0] + res['USDC supply'][0]) / 2
activity = res['DEX volume'][0]
monetization = res['App+chain fees'][0]
composite = (0.30 * capital + 0.25 * activity + 0.25 * monetization) / 0.80
print(f"\nSub-scores: Capital {capital:.1f} | Activity {activity:.1f} | Monetization {monetization:.1f} | Users n/a (key-gated)")
print(f"COMPOSITE ARC HEALTH INDEX as of {end}: {composite:.1f} / 100")
print(f"Single-day {end}: DEX volume ${dex.get(end, 0):,.0f} | fees ${fees.get(end, 0):,.0f}")
print(f"Single-day prior: DEX volume ${dex.get(str(datetime.date.fromisoformat(end) - datetime.timedelta(days=1)), 0):,.0f} | fees ${fees.get(str(datetime.date.fromisoformat(end) - datetime.timedelta(days=1)), 0):,.0f}")
