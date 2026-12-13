import json, math, statistics, urllib.request, datetime

UA = {'User-Agent': 'arc-index-prototype'}
def get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))

def dstr(ts): return datetime.datetime.fromtimestamp(int(ts), datetime.timezone.utc).strftime('%Y-%m-%d')
today_utc = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d')

# --- fetch daily series ---
tvl = {dstr(x['date']): x['tvl'] for x in get('https://api.llama.fi/v2/historicalChainTvl/Arc')}
dex = {dstr(ts): v for ts, v in get('https://api.llama.fi/overview/dexs/Arc?excludeTotalDataChartBreakdown=true')['totalDataChart']}
fees = {dstr(ts): v for ts, v in get('https://api.llama.fi/overview/fees/Arc?excludeTotalDataChartBreakdown=true')['totalDataChart']}
usdc = {dstr(x['date']): x['totalCirculatingUSD']['peggedUSD'] for x in get('https://stablecoins.llama.fi/stablecoincharts/Arc?stablecoin=2')}

def complete(series):
    # drop today's partial UTC bucket
    return {d: v for d, v in series.items() if d < today_utc}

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
composite = (0.30 * capital + 0.25 * activity + 0.25 * monetization) / 0.80  # Users (20%) unavailable key-free; renormalize
print(f"\nSub-scores: Capital {capital:.1f} | Activity {activity:.1f} | Monetization {monetization:.1f} | Users n/a (key-gated)")
print(f"COMPOSITE ARC HEALTH INDEX: {composite:.1f} / 100")
