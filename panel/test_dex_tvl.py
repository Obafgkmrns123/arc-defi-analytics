#!/usr/bin/env python3
"""Does DEX TVL explain activity incrementally?

Pre-stated hypothesis (2026-12-15): lagged dlog DEX TVL and/or DEX
share of end-use TVL explains dlog DEX volume / fees beyond the
leave-own-out common factor, chain TVL change, and weekday effects.
Window 2026-09-15..2026-12-12 (same as loadings), NW HAC.
Full grid reported incl. nulls; 7 chains x 2 dep vars x 2 specs.
"""
import csv
import json
import math
import os
from collections import defaultdict

import numpy as np

from test_macro_loadings import ols

HERE = os.path.dirname(os.path.abspath(__file__))
CHAINS = ["Ethereum", "Base", "Optimism", "Arbitrum", "Arc", "Ink",
          "Robinhood Chain"]
START, END = "2026-09-15", "2026-12-12"


def load():
    panel = defaultdict(dict)
    with open(os.path.join(HERE, "chain_panel.csv")) as f:
        for r in csv.DictReader(f):
            panel[{"Robinhood": "Robinhood Chain"}.get(r["chain"], r["chain"])][r["date"]] = r
    dex = defaultdict(dict)
    with open(os.path.join(HERE, "dex_tvl_daily.csv")) as f:
        for r in csv.DictReader(f):
            dex[r["chain"]][r["date"]] = r
    return panel, dex


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    panel, dex = load()
    dates = sorted(d for d in panel["Base"] if START <= d <= END)
    # common factor: LOO mean dlog volume
    results = {}
    for chain in CHAINS:
        rows = []
        prev_dex_tvl = None
        all_dates = sorted(panel[chain])
        dlog_dex = {}
        for d in all_dates:
            cur = fnum((dex[chain].get(d) or {}).get("dex_tvl_usd"))
            if cur and prev_dex_tvl:
                dlog_dex[d] = math.log(cur / prev_dex_tvl)
            if cur:
                prev_dex_tvl = cur
        for i, d in enumerate(dates):
            if i == 0:
                continue
            prev_d = dates[i - 1]
            r = panel[chain].get(d) or {}
            y_vol, y_fee = fnum(r.get("dlog_volume")), fnum(r.get("dlog_fees"))
            others = [fnum((panel[c].get(d) or {}).get("dlog_volume"))
                      for c in CHAINS if c != chain]
            others = [x for x in others if x is not None]
            factor = np.mean(others) if others else None
            lag_dex = dlog_dex.get(prev_d)
            share = fnum((dex[chain].get(prev_d) or {}).get("dex_share_of_end_use"))
            dlog_tvl = fnum(r.get("dlog_tvl"))
            wd = [1.0 if r.get("weekday") == w else 0.0
                  for w in ["Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]]
            if None in (y_vol, factor, lag_dex, share, dlog_tvl):
                continue
            rows.append((d, y_vol, y_fee, factor, lag_dex, share, dlog_tvl, wd))
        results[chain] = {}
        for dep_idx, dep in [(1, "dlog_volume"), (2, "dlog_fees")]:
            sub = [r for r in rows if r[dep_idx] is not None]
            if len(sub) < 40:
                results[chain][dep] = {"n": len(sub), "note": "too thin"}
                continue
            y = [r[dep_idx] for r in sub]
            base_X = [[1, r[3], r[6]] + r[7] for r in sub]
            base = ols(y, base_X, ["const", "factor", "dlog_chain_tvl"] + list(range(6)))
            out = {"n": len(sub), "base_r2": base["r2"]}
            for label, idx in [("lag_dlog_dex_tvl", 4), ("dex_share_lag", 5)]:
                X = [[1, r[3], r[6], r[idx]] + r[7] for r in sub]
                fit = ols(y, X, ["const", "factor", "dlog_chain_tvl", label] + list(range(6)))
                out[label] = {"coef": fit["beta"][3], "se": fit["se"][3],
                              "t": fit["beta"][3] / fit["se"][3],
                              "r2": fit["r2"], "delta_r2": fit["r2"] - base["r2"]}
            results[chain][dep] = out
            print(chain, dep, f"n={out['n']} baseR2={out['base_r2']:.3f}",
                  {k: f"coef {v['coef']:.3f} t {v['t']:.2f} dR2 {v['delta_r2']:+.3f}"
                   for k, v in out.items() if isinstance(v, dict)})
    with open(os.path.join(HERE, "dex_tvl_test_results.json"), "w") as f:
        json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
