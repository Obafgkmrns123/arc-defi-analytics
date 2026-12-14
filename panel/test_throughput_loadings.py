#!/usr/bin/env python3
"""Robustness: common-factor loadings on physical activity measures.

Same design as test_macro_loadings.py spec A (leave-own-out mean of
other chains' dlog, weekday dummies, Newey-West HAC), but the activity
measure is growthepie throughput (Mgas/s, EVM-equivalent gas) and,
secondarily, daily active addresses -- physical quantities, not
USD-denominated DEX volume. Question: is mature-chain coupling a
denomination artifact (all USD volumes share the ETH-price factor)?
Arc is absent from growthepie, so this cannot test Arc directly; it
tests whether the comparison chains' tight coupling survives removing
the dollar.

Factor construction differs from the USD spec in one respect: the LOO
mean is over the other growthepie-covered chains (Ethereum, Base,
Ink, Robinhood, Optimism, Arbitrum), not the seven Aero chains.
USD-volume loadings are therefore re-estimated on the same six-chain
factor universe for comparability, alongside the original seven-chain
figures quoted in MACRO_NOTES.md.

Window: 2026-09-15..2026-12-12 (the Arc common window), n=89 days;
dlog on 2026-09-15 uses 2026-09-14, so regressions have n=89 if no
gaps. Inputs: growthepie_daily.csv, chain_panel.csv.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_macro_loadings import ols  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOW = ("2026-09-15", "2026-12-12")
CHAINS = ["Ethereum", "Base", "Arbitrum", "Optimism", "Ink", "Robinhood"]


def loadings(wide_dlog, label):
    """Per-chain LOO-factor loadings from a date x chain dlog frame."""
    out = {}
    for chain in wide_dlog.columns:
        d = pd.DataFrame({
            "y": wide_dlog[chain],
            "loo": wide_dlog.drop(columns=[chain]).mean(axis=1,
                                                        skipna=True)})
        d = d.loc[WINDOW[0]:WINDOW[1]].dropna()
        X = [np.ones(len(d)), d.loo.values]
        names = ["const", "loo"]
        dow = d.index.dayofweek
        for k in range(1, 7):
            X.append((dow == k).astype(float))
            names.append(f"dow{k}")
        res = ols(d.y.values, np.column_stack(X), names)
        res["window"] = [str(d.index.min().date()),
                         str(d.index.max().date())]
        out[chain] = res
        print(f"{label:22s} {chain:10s} beta={res['beta']['loo']:+.3f} "
              f"(SE {res['se']['loo']:.3f}, t={res['t']['loo']:+.2f}) "
              f"R2={res['r2']:.3f} n={res['n']}")
    return out


def dlog_wide(df, col):
    wide = df.pivot(index="date", columns="chain", values=col)
    wide = wide[[c for c in CHAINS if c in wide.columns]].sort_index()
    return np.log(wide.where(wide > 0)).diff()


def main():
    gtp = pd.read_csv(os.path.join(HERE, "growthepie_daily.csv"),
                      parse_dates=["date"])
    panel = pd.read_csv(os.path.join(HERE, "chain_panel.csv"),
                        parse_dates=["date"])
    results = {"window": WINDOW, "note": "Arc absent from growthepie; "
               "LOO factor over six covered chains"}
    print(f"=== Window {WINDOW[0]}..{WINDOW[1]}, LOO factor, weekday "
          f"dummies, NW HAC ===")
    results["throughput"] = loadings(
        dlog_wide(gtp, "throughput_mgas_s"), "dlog throughput")
    results["daa"] = loadings(dlog_wide(gtp, "daa"), "dlog daa")
    results["usd_volume_6chain"] = loadings(
        dlog_wide(panel, "dex_volume_usd"), "dlog USD vol (6ch)")
    # raw co-movement scale: sd of dlog by measure, window
    print("\nsd(dlog) in window:")
    for label, wide in [("throughput", dlog_wide(gtp, "throughput_mgas_s")),
                        ("daa", dlog_wide(gtp, "daa")),
                        ("usd_volume", dlog_wide(panel, "dex_volume_usd"))]:
        sd = wide.loc[WINDOW[0]:WINDOW[1]].std()
        print(label, {c: round(float(sd[c]), 3) for c in sd.index})
        results[f"sd_{label}"] = {c: float(sd[c]) for c in sd.index}
    with open(os.path.join(HERE, "growthepie_loadings_results.json"),
              "w") as f:
        json.dump(results, f, indent=1, default=str)
    print("\nwrote growthepie_loadings_results.json")


if __name__ == "__main__":
    main()
