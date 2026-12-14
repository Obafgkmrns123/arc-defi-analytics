#!/usr/bin/env python3
"""Arc physical-activity loadings (Isogram) vs growthepie chains.

Same design as test_macro_loadings.py spec A / test_throughput_
loadings.py: daily dlog activity ~ common factor + weekday dummies,
Newey-West HAC. Factor = mean dlog of the OTHER chains in the same
measure (leave-own-out; for Arc that is the mean of the six growthepie
chains, for a growthepie chain the mean of the other five plus Arc --
probe-comparable six-chain LOO also reported in the JSON).

Measures (growthepie column / Arc Isogram column):
  txcount          txcount / tx_count        (physical; NOT throughput)
  gas_fees         chain_revenue_usd / usdc_gas_paid
                   (Arc gas is USDC-denominated: monetization/physical
                   hybrid, base-fee and tx-mix contaminated)
  active_addresses daa / active_addresses    (distinct senders)

Window 2026-09-29..2026-12-12 (first usable Arc dlog is Sep 29, since
Sep 27 is partial/backfill; end matches the Arc USD common window),
n=75; active addresses n=72 (Arc series starts 2026-10-01). Extension
to 2026-12-13 as sensitivity. Moving-block bootstrap (7/14d, 2000
reps, days resampled jointly across chains, factor recomputed per
draw) for Arc tx-count beta/R2 and the Arc-Base beta difference.

Benchmarks from earlier entries: Arc USD-volume R2 0.26 (beta 0.64);
throughput R2 Ink 0.28, Optimism 0.07, Base 0.69 (window Sep 15..
Dec 12, n=89 -- longer window, so R2 comparisons are indicative).
Inputs: isogram_daily.csv, growthepie_daily.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_macro_loadings import ols  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOW = ("2026-09-29", "2026-12-12")
GTP_CHAINS = ["Ethereum", "Base", "Arbitrum", "Optimism", "Ink",
              "Robinhood"]
MEASURES = {"txcount": ("txcount", "tx_count"),
            "gas_fees": ("chain_revenue_usd", "usdc_gas_paid"),
            "active_addresses": ("daa", "active_addresses")}
rng = np.random.default_rng(20261214)
REPS = 2000


def dlog_wide(gtp, iso, gtp_col, iso_col):
    wide = gtp.pivot(index="date", columns="chain",
                     values=gtp_col)[GTP_CHAINS].sort_index()
    wide["Arc"] = iso.set_index("date")[iso_col]
    return np.log(wide.where(wide > 0)).diff()


def regress(y, factor, start, end):
    d = pd.DataFrame({"y": y, "loo": factor}).loc[start:end].dropna()
    X = [np.ones(len(d)), d.loo.values]
    names = ["const", "loo"]
    dow = d.index.dayofweek
    for k in range(1, 7):
        X.append((dow == k).astype(float))
        names.append(f"dow{k}")
    res = ols(d.y.values, np.column_stack(X), names)
    res["window"] = [str(d.index.min().date()), str(d.index.max().date())]
    res["sd_y"] = float(d.y.std())
    return res


def loadings(wide, label, start, end, universe, report=None):
    """LOO loadings for chains in `report` (factor over universe rest)."""
    out = {}
    for chain in (report or universe):
        factor = wide[[c for c in universe if c != chain]].mean(axis=1)
        res = regress(wide[chain], factor, start, end)
        out[chain] = res
        print(f"{label:18s} {chain:10s} beta={res['beta']['loo']:+.3f} "
              f"(SE {res['se']['loo']:.3f}, t={res['t']['loo']:+.2f}) "
              f"R2={res['r2']:.3f} n={res['n']} sd_y={res['sd_y']:.3f}")
    return out


def beta_r2(wide, chain):
    """Point beta/R2 for one chain, LOO factor over all other columns."""
    y = wide[chain].values
    loo = wide.drop(columns=[chain]).mean(axis=1, skipna=True).values
    ok = np.isfinite(y) & np.isfinite(loo)
    dow = wide.index.dayofweek
    dummies = np.column_stack([(dow == k).astype(float)
                               for k in range(1, 7)])
    X = np.column_stack([np.ones(ok.sum()), loo[ok], dummies[ok]])
    beta, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
    resid = y[ok] - X @ beta
    r2 = 1 - float(resid @ resid) / float(((y[ok] - y[ok].mean()) ** 2)
                                          .sum())
    return beta[1], r2


def bootstrap(wide):
    """Moving-block bootstrap: Arc beta/R2, Base beta, Arc-Base diff."""
    wide = wide.loc[WINDOW[0]:WINDOW[1]].dropna()
    n = len(wide)
    point = {"arc_beta": beta_r2(wide, "Arc")[0],
             "arc_r2": beta_r2(wide, "Arc")[1],
             "base_beta": beta_r2(wide, "Base")[0]}
    point["diff"] = point["arc_beta"] - point["base_beta"]
    print(f"\nbootstrap txcount window {WINDOW[0]}..{WINDOW[1]} n={n} "
          f"point Arc beta {point['arc_beta']:.3f} R2 "
          f"{point['arc_r2']:.3f} Base beta {point['base_beta']:.3f} "
          f"diff {point['diff']:.3f}")
    results = {"window": WINDOW, "n_days": n, "reps": REPS,
               "point": point}
    for block in (7, 14):
        draws = np.empty((REPS, 4))
        n_blocks = int(np.ceil(n / block))
        for r in range(REPS):
            starts = rng.integers(0, n, size=n_blocks)
            idx = np.concatenate([(np.arange(s, s + block) % n)
                                  for s in starts])[:n]
            sample = wide.iloc[idx].copy()
            sample.index = wide.index  # weekday structure of slots
            ab, ar2 = beta_r2(sample, "Arc")
            bb, _ = beta_r2(sample, "Base")
            draws[r] = [ab, ar2, bb, ab - bb]
        stats = {}
        for j, name in enumerate(["arc_beta", "arc_r2", "base_beta",
                                  "diff"]):
            col = draws[:, j]
            stats[name] = {
                "boot_se": float(col.std(ddof=1)),
                "ci95_pct": [float(np.percentile(col, 2.5)),
                             float(np.percentile(col, 97.5))],
                "share_ge_0": float((col >= 0).mean())}
        results[f"block_{block}"] = stats
        s, d = stats["arc_beta"], stats["diff"]
        print(f"block={block:2d}: Arc beta SE {s['boot_se']:.3f} 95% CI "
              f"[{s['ci95_pct'][0]:.3f}, {s['ci95_pct'][1]:.3f}]  "
              f"Arc R2 CI [{stats['arc_r2']['ci95_pct'][0]:.3f}, "
              f"{stats['arc_r2']['ci95_pct'][1]:.3f}]  diff SE "
              f"{d['boot_se']:.3f} CI [{d['ci95_pct'][0]:.3f}, "
              f"{d['ci95_pct'][1]:.3f}] P(diff>=0)={d['share_ge_0']:.3f}")
    return results


def main():
    gtp = pd.read_csv(os.path.join(HERE, "growthepie_daily.csv"),
                      parse_dates=["date"])
    iso = pd.read_csv(os.path.join(HERE, "isogram_daily.csv"),
                      parse_dates=["date"])
    results = {"window": WINDOW,
               "note": "Arc from Isogram (unaudited third party); "
                       "factor = mean dlog of other chains, same measure",
               "benchmarks": {"arc_usd_volume_r2": 0.26,
                              "ink_throughput_r2": 0.28,
                              "optimism_throughput_r2": 0.07,
                              "base_throughput_r2": 0.69}}
    for label, (gtp_col, iso_col) in MEASURES.items():
        wide = dlog_wide(gtp, iso, gtp_col, iso_col)
        print(f"\n=== {label}: {WINDOW[0]}..{WINDOW[1]}, LOO factor "
              f"(7-chain universe), weekday dummies, NW HAC ===")
        results[label] = loadings(wide, label, *WINDOW,
                                  GTP_CHAINS + ["Arc"])
        print(f"--- {label} extended to 2026-12-13 (Arc only) ---")
        results[f"{label}_ext_arc"] = loadings(
            wide, label, WINDOW[0], "2026-12-13",
            GTP_CHAINS + ["Arc"], report=["Arc"])["Arc"]
        if label == "txcount":
            results["bootstrap_txcount"] = bootstrap(wide)
    with open(os.path.join(HERE, "isogram_loadings_results.json"),
              "w") as f:
        json.dump(results, f, indent=1, default=str)
    print("\nwrote isogram_loadings_results.json")


if __name__ == "__main__":
    main()
