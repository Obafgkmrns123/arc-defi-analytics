#!/usr/bin/env python3
"""Surviving checks from external Copilot review (2026-12-31, Prompt 1).

Pre-stated specs (logged in RESEARCH_LOG.md 2026-12-31 before results):
Window 2026-09-15..2026-12-12 (n=89), y = daily dlog USD DEX volume,
weekday dummies (Mon base), const. Baseline factor = leave-own-out mean
of other 6 chains (Spec A, test_macro_loadings.py).
 a. Three estimands per chain: loading, R2, residual variance/SD.
 b. Fixed reference factor excl. Arc+Base: equal-weighted standardized
    dlog volume of {Ethereum, Arbitrum, Optimism, Ink, Robinhood}
    (standardized on window moments); Arc/Base loadings+R2. Raw-mean
    variant as sensitivity.
 c. Leave-one-benchmark-chain-out: Arc factor = mean of other 6 minus
    one; Arc loading/R2 each.
 d. HAC (Newey-West Bartlett) lags 3/7/14 for separate-regression
    Arc-Base loading difference, joint stacked-score HAC covariance
    (cross-equation correlation preserved).
 f. Turnover = DEX volume / DEX TVL distribution by chain
    (dex_tvl_daily.csv), same window.
(e) bootstrap factor reconstruction: code inspection, see log entry.
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CHAINS = ["Ethereum", "Base", "Arbitrum", "Optimism", "Ink", "Arc",
          "Robinhood"]
WIN = ("2026-09-15", "2026-12-12")


def ols(y, X):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    ss_res, ss_tot = float(resid @ resid), float(((y - y.mean()) ** 2).sum())
    return beta, resid, 1 - ss_res / ss_tot


def design(factor, dow):
    dummies = np.column_stack([(dow == k).astype(float) for k in range(1, 7)])
    return np.column_stack([np.ones(len(factor)), factor, dummies])


def hac_cov(scores, lag):
    """Newey-West covariance of mean of score rows (n x k)."""
    n = len(scores)
    meat = scores.T @ scores
    for l in range(1, lag + 1):
        w = 1 - l / (lag + 1)
        s = scores[l:].T @ scores[:-l]
        meat += w * (s + s.T)
    return meat / n ** 2


def main():
    panel = pd.read_csv(os.path.join(HERE, "chain_panel.csv"),
                        parse_dates=["date"])
    w = panel[(panel.date >= WIN[0]) & (panel.date <= WIN[1])]
    wide = w.pivot(index="date", columns="chain",
                   values="dlog_volume").sort_index()[CHAINS]
    assert len(wide) == 89 and wide.notna().all().all(), wide.shape
    dow = wide.index.dayofweek.values
    out = {"window": WIN, "n": 89}

    # a. three estimands, LOO factor
    rows = {}
    for c in CHAINS:
        f = wide.drop(columns=[c]).mean(axis=1).values
        y = wide[c].values
        beta, resid, r2 = ols(y, design(f, dow))
        rows[c] = {"beta": round(float(beta[1]), 3), "r2": round(r2, 3),
                   "resid_var": round(float(resid.var(ddof=8)), 4),
                   "resid_sd": round(float(resid.std(ddof=8)), 3),
                   "y_sd": round(float(y.std(ddof=1)), 3),
                   "factor_sd": round(float(f.std(ddof=1)), 3)}
    out["a_three_estimands_loo"] = rows

    # b. fixed reference factor excl Arc+Base
    ref = ["Ethereum", "Arbitrum", "Optimism", "Ink", "Robinhood"]
    z = (wide[ref] - wide[ref].mean()) / wide[ref].std(ddof=1)
    for name, f in [("standardized", z.mean(axis=1).values),
                    ("raw_mean", wide[ref].mean(axis=1).values)]:
        res = {}
        for c in ("Arc", "Base"):
            beta, resid, r2 = ols(wide[c].values, design(f, dow))
            res[c] = {"beta": round(float(beta[1]), 3), "r2": round(r2, 3),
                      "resid_sd": round(float(resid.std(ddof=8)), 3)}
        res["diff_beta"] = round(res["Arc"]["beta"] - res["Base"]["beta"], 3)
        res["r2_gap_base_minus_arc"] = round(res["Base"]["r2"]
                                             - res["Arc"]["r2"], 3)
        out[f"b_fixed_factor_{name}"] = res

    # c. leave-one-benchmark-out for Arc
    others = [c for c in CHAINS if c != "Arc"]
    lobo = {}
    for drop in others:
        f = wide[[c for c in others if c != drop]].mean(axis=1).values
        beta, resid, r2 = ols(wide["Arc"].values, design(f, dow))
        lobo[drop] = {"beta": round(float(beta[1]), 3), "r2": round(r2, 3)}
    out["c_arc_leave_one_benchmark_out"] = lobo

    # d. HAC lags for separate-regression Arc-Base diff (stacked scores)
    fits = {}
    for c in ("Arc", "Base"):
        f = wide.drop(columns=[c]).mean(axis=1).values
        X = design(f, dow)
        beta, resid, r2 = ols(wide[c].values, X)
        fits[c] = (X, beta, resid)
    # influence-function scores for beta_1 in each equation
    psi = []
    for c in ("Arc", "Base"):
        X, beta, resid = fits[c]
        XtX_inv = np.linalg.inv(X.T @ X)
        psi.append((X @ XtX_inv[1]) * resid)  # n-vector, sum ~0
    psi = np.column_stack(psi)
    diff = float(fits["Arc"][1][1] - fits["Base"][1][1])
    hac = {}
    for lag in (0, 3, 4, 7, 14):
        # psi_i = [(X'X)^-1 x_i] e_i; normalized scores n*psi_i,
        # var(beta) = HAC covariance of their mean. Cross-checked
        # against explicit joint sandwich (identical SEs).
        cov = hac_cov(psi * 89, lag)
        var_diff = cov[0, 0] + cov[1, 1] - 2 * cov[0, 1]
        se = float(np.sqrt(var_diff))
        hac[f"lag_{lag}"] = {"se_diff": round(se, 3),
                             "t": round(diff / se, 2),
                             "ci95": [round(diff - 1.96 * se, 3),
                                      round(diff + 1.96 * se, 3)]}
    out["d_hac_diff"] = {"diff": round(diff, 3), **hac}

    # f. turnover distribution
    dex = pd.read_csv(os.path.join(HERE, "dex_tvl_daily.csv"),
                      parse_dates=["date"])
    dex["chain"] = dex.chain.replace({"Robinhood Chain": "Robinhood"})
    dw = dex[(dex.date >= WIN[0]) & (dex.date <= WIN[1])]
    turn = {}
    for c in CHAINS:
        s = dw[dw.chain == c].turnover_vol_over_dex_tvl.dropna()
        turn[c] = {"n": int(len(s)), "median": round(float(s.median()), 3),
                   "p25": round(float(s.quantile(.25)), 3),
                   "p75": round(float(s.quantile(.75)), 3),
                   "p90": round(float(s.quantile(.90)), 3),
                   "max": round(float(s.max()), 3)}
    out["f_turnover_vol_over_dex_tvl"] = turn

    print(json.dumps(out, indent=1))
    with open(os.path.join(HERE, "copilot_review_results.json"), "w") as fh:
        json.dump(out, fh, indent=1)


if __name__ == "__main__":
    main()
