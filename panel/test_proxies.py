#!/usr/bin/env python3
"""Test funding rates + equity/token proxies (pre-stated Dec 15 2026,
see RESEARCH_LOG.md). Window Sep 15-Dec 12 2026, HAC (NW), weekday
dummies, LOO common factor baseline. Full grid incl nulls.

Funding: lagged level (ann %), lagged 1d change (pp), contemporaneous
level/change; BTC and ETH separately; y = dlog volume, dlog fees.
Equities: sponsor-placebo. Primary sample trading days only (equity
return = dlog close on consecutive trading days, matched to same
calendar date's chain activity; note US close is after most of the
UTC day, so contemporaneous is partly look-ahead -- lagged equity
return, known before the UTC day, is the cleaner spec; both run).
Sensitivity: forward-filled closes (weekend return 0, Monday return
spans weekend). SECZ has no sponsor chain: all chains placebo /
tokenization-beta check.
Tokens UNI/AERO: lead-lag both directions vs Base/Aero-relevant
activity (all chains for UNI; AERO vs Base + family proxy = Base).
BNB (added Dec 18 2026, user-approved covariate Dec 15): same
lead-lag specs, all chains. BNB has no sponsor chain in the panel
(BSC is out of scope), so it is a pure placebo: if lagged BNB
predicts chain volume the way lagged AERO predicted Base volume
(beta 0.58, t=3.6, Dec 15), that result is common crypto-beta /
momentum, not Aero-specific; if BNB is null, the AERO cell is
slightly more specific (still endogenous, still descriptive).
"""
import json
import os

import numpy as np
import pandas as pd

from test_macro_loadings import CHAINS, COMMON, load, ols

HERE = os.path.dirname(os.path.abspath(__file__))


def run(df, ycol, extra_cols):
    """Baseline (factor+weekday) vs +extra; return incremental stats."""
    d = df.dropna(subset=[ycol, "loo_factor"] + extra_cols).copy()
    if len(d) < 40:
        return None
    def design(cols):
        X = [np.ones(len(d)), d.loo_factor.values]
        names = ["const", "loo_factor"]
        for c in cols:
            X.append(d[c].values); names.append(c)
        for dow in range(1, 7):
            if (d.dow == dow).any():
                X.append((d.dow == dow).astype(float).values)
                names.append(f"dow{dow}")
        return np.column_stack(X), names
    X0, n0 = design([])
    base = ols(d[ycol].values, X0, n0)
    X1, n1 = design(extra_cols)
    full = ols(d[ycol].values, X1, n1)
    return {"n": full["n"], "r2_base": round(base["r2"], 3),
            "r2_full": round(full["r2"], 3),
            "dr2": round(full["r2"] - base["r2"], 3),
            **{c: {"beta": full["beta"][c], "t": full["t"][c]}
               for c in extra_cols}}


def main():
    df = load()
    prox = pd.read_csv(os.path.join(HERE, "proxies_daily.csv"),
                       parse_dates=["date"]).sort_values("date")
    # funding transforms (calendar days; funding trades daily)
    for coin in ["btc", "eth"]:
        f = prox[f"funding_{coin}_ann_pct"]
        prox[f"fund_{coin}_lvl_lag1"] = f.shift(1) / 10.0  # per 10pp ann
        prox[f"fund_{coin}_chg_lag1"] = f.diff().shift(1) / 10.0
        prox[f"fund_{coin}_lvl"] = f / 10.0
        prox[f"fund_{coin}_chg"] = f.diff() / 10.0
    # equity returns: trading-day consecutive (primary)
    for t in ["crcl", "coin", "hood", "secz"]:
        s = prox.set_index("date")[t].dropna()
        ret = np.log(s).diff()
        prox[f"{t}_ret"] = ret.reindex(prox.date).values
        prox[f"{t}_ret_lag1"] = ret.shift(1).reindex(prox.date).values
        # forward-fill sensitivity: calendar return, 0 on non-trading
        ff = prox.set_index("date")[t].ffill()
        prox[f"{t}_ret_ff"] = np.log(ff).diff().reindex(prox.date).values
    for t in ["uni", "aero", "bnb"]:
        s = prox.set_index("date")[f"{t}_usd"].dropna()
        ret = np.log(s).diff()
        prox[f"{t}_ret"] = ret.reindex(prox.date).values
        prox[f"{t}_ret_lag1"] = ret.shift(1).reindex(prox.date).values
        prox[f"{t}_ret_lead1"] = ret.shift(-1).reindex(prox.date).values
    df = df.merge(prox, on="date", how="left")
    df = df[(df.date >= COMMON[0]) & (df.date <= COMMON[1])]

    results = {"window": COMMON, "funding": {}, "equity": {},
               "equity_ff_sensitivity": {}, "tokens": {}}
    fund_specs = [f"fund_{c}_{k}" for c in ["btc", "eth"]
                  for k in ["lvl_lag1", "chg_lag1", "lvl", "chg"]]
    for chain in CHAINS:
        sub = df[df.chain == chain]
        results["funding"][chain] = {
            f"{y}|{spec}": run(sub, y, [spec])
            for y in ["dlog_volume", "dlog_fees"] for spec in fund_specs}
        results["equity"][chain] = {
            f"{y}|{t}_{k}": run(sub, y, [f"{t}_{k}"])
            for y in ["dlog_volume"]
            for t in ["crcl", "coin", "hood", "secz"]
            for k in ["ret", "ret_lag1"]}
        results["equity_ff_sensitivity"][chain] = {
            t: run(sub, "dlog_volume", [f"{t}_ret_ff"])
            for t in ["crcl", "coin", "hood", "secz"]}
    # tokens: activity ~ lagged token ret; token ret ~ activity (reverse,
    # no factor control needed beyond weekday; use run() with loo as
    # control anyway for comparability, y = token ret lead)
    for chain in CHAINS:
        sub = df[df.chain == chain]
        results["tokens"][chain] = {
            "vol|uni_ret_lag1": run(sub, "dlog_volume", ["uni_ret_lag1"]),
            "vol|aero_ret_lag1": run(sub, "dlog_volume", ["aero_ret_lag1"]),
            "uni_ret_lead1|vol": run(sub, "uni_ret_lead1", ["dlog_volume"]),
            "aero_ret_lead1|vol": run(sub, "aero_ret_lead1", ["dlog_volume"]),
            "vol|bnb_ret_lag1": run(sub, "dlog_volume", ["bnb_ret_lag1"]),
            "bnb_ret_lead1|vol": run(sub, "bnb_ret_lead1", ["dlog_volume"]),
        }
    json.dump(results, open(os.path.join(HERE, "proxies_test_results.json"),
                            "w"), indent=1)

    def show(section, filt=lambda k: True):
        print(f"\n== {section} (beta, t, dR2, n) ==")
        for chain in CHAINS:
            cells = []
            for k, v in results[section][chain].items():
                if v and filt(k):
                    var = [c for c in v if c not in
                           ("n", "r2_base", "r2_full", "dr2")][0]
                    cells.append(f"{k}: {v[var]['beta']:+.3f} "
                                 f"(t={v[var]['t']:+.1f}, dR2={v['dr2']:.3f},"
                                 f" n={v['n']})")
            print(chain, " | ".join(cells))
    show("funding", lambda k: k.startswith("dlog_volume"))
    show("funding", lambda k: k.startswith("dlog_fees"))
    show("equity")
    show("equity_ff_sensitivity")
    show("tokens")


if __name__ == "__main__":
    main()
