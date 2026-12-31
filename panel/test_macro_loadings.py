#!/usr/bin/env python3
"""Test: does Arc load on common/macro factors like Base/Ethereum?

Dependent variable: daily dlog DEX volume by chain (dlog fees as
robustness). Specs per chain:
  A: dlogvol ~ leave-own-out mean dlogvol of other 6 chains + weekday
     dummies. The LOO factor is the common crypto-activity factor; it is
     endogenous by construction (simultaneous co-movement), so beta is a
     LOADING, not a causal effect. ETH log return is the alternative,
     more plausibly exogenous factor (spec A').
  B: A + macro changes: dTGA (lagged 1 obs, publication lag; $100bn),
     dRRP ($100bn), dlog ICE DXY, dlog HYG (proxy, sign flipped vs OAS),
     dVIX (points). Business days only (macro NaN on weekends).
Windows: common 2026-09-15..2026-12-12 for all 7 chains (Arc-comparable);
full sample for Base/Ethereum. Newey-West HAC SEs (Bartlett, NW94 lag).
Pooled Arc+Base interaction with day-clustered SEs tests beta difference.
Weekly aggregation for TGA/liquidity (daily dTGA is tax-date noisy).

Inputs: chain_panel.csv, macro_daily.csv (same dir). Stdlib+numpy+pandas.

Corrections 2026-12-31 (external code review, Prompt 5):
- dlog columns are recomputed from levels in load() and are nonmissing
  only when the prior calendar day is present (P1a); stored CSV values
  from older builder vintages are not trusted.
- The leave-own-out factor has a FIXED constituent set: all other six
  chains must be present that day (skipna=False), else NaN (P1c).
  Previously it averaged whichever chains were available.
- Weekly volume buckets require exactly 7 daily observations; the
  weekly log change is NaN unless both adjacent weeks are complete
  (P1b).
- Pooled Arc-Base regression uses matched dates only: a date enters
  only if both chains have valid y and factor (Phase 1).
"""
import json
import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = ("2026-09-15", "2026-12-12")
CHAINS = ["Ethereum", "Base", "Arbitrum", "Optimism", "Ink", "Arc",
          "Robinhood"]


def ols(y, X, names, hac_lag=None, clusters=None):
    """OLS with Newey-West HAC or cluster-robust SEs. Returns dict."""
    y, X = np.asarray(y, float), np.asarray(X, float)
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ X.T @ y
    resid = y - X @ beta
    if clusters is not None:
        meat = np.zeros((k, k))
        for c in np.unique(clusters):
            idx = clusters == c
            s = X[idx].T @ resid[idx]
            meat += np.outer(s, s)
        g = len(np.unique(clusters))
        meat *= (g / (g - 1)) * ((n - 1) / (n - k))
        lag = None
    else:
        lag = hac_lag if hac_lag is not None else int(
            np.floor(4 * (n / 100) ** (2 / 9)))
        meat = (X * resid[:, None]).T @ (X * resid[:, None])
        for l in range(1, lag + 1):
            w = 1 - l / (lag + 1)
            s = (X[l:] * resid[l:, None]).T @ (X[:-l] * resid[:-l, None])
            meat += w * (s + s.T)
    cov = XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.diag(cov))
    ss_res = float(resid @ resid)
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return {"n": n, "k": k, "hac_lag": lag, "r2": 1 - ss_res / ss_tot,
            "beta": dict(zip(names, beta.round(4))),
            "se": dict(zip(names, se.round(4))),
            "t": dict(zip(names, (beta / se).round(2)))}


def recompute_dlogs(panel):
    """Recompute 1d log changes from levels, calendar-adjacent only.

    A change is nonmissing only when the same chain has a positive
    level exactly one calendar day earlier (Prompt 5 P1a).
    """
    panel = panel.sort_values(["chain", "date"]).copy()
    for level, col in [("tvl_usd", "dlog_tvl"),
                       ("dex_volume_usd", "dlog_volume"),
                       ("fees_usd", "dlog_fees")]:
        if level not in panel.columns:
            continue
        prev = panel.groupby("chain")[level].shift(1)
        gap = panel.groupby("chain")["date"].diff().dt.days
        valid = (gap == 1) & (panel[level] > 0) & (prev > 0)
        ratio = (panel[level] / prev).where(valid)
        panel[col] = np.log(ratio)
    return panel


def loo_factor(wide, chain):
    """Leave-own-out factor with fixed constituents (Prompt 5 P1c).

    Mean of the other six chains' dlog volume; NaN on any day a
    constituent is missing (skipna=False), so the factor is always
    the same cross-sectional portfolio.
    """
    wide = wide.reindex(columns=CHAINS)
    others = [c for c in CHAINS if c != chain]
    return wide[others].mean(axis=1, skipna=False)


def complete_weekly_volume(series):
    """Mon-Sun weekly volume sum, complete weeks only (Prompt 5 P1b).

    A bucket is kept only with exactly 7 daily observations; partial
    buckets (window edges, missing days, truncated final week) are
    NaN, which also NaNs the adjacent weekly log changes.
    """
    agg = series.resample("W-SUN").agg(["sum", "count"])
    return agg["sum"].where(agg["count"] == 7)


def matched_dates(df, chains=("Arc", "Base")):
    """Dates on which every listed chain has valid y and loo_factor."""
    valid = (df.assign(valid=df.y.notna() & df.loo_factor.notna())
             .pivot(index="date", columns="chain", values="valid"))
    for c in chains:
        if c not in valid.columns:
            valid[c] = False
    return valid.index[valid[list(chains)].fillna(False).all(axis=1)]


def load():
    panel = pd.read_csv(os.path.join(HERE, "chain_panel.csv"),
                        parse_dates=["date"])
    panel = recompute_dlogs(panel)
    panel = panel[panel.date <= COMMON[1]]
    macro = pd.read_csv(os.path.join(HERE, "macro_daily.csv"),
                        parse_dates=["date"]).sort_values("date")
    # macro changes on each series' own consecutive available
    # (business-day) observations, then aligned back to calendar dates;
    # diffing the calendar frame would NaN out every Monday etc.
    def chg(col, log=False, scale=1.0):
        s = macro.set_index("date")[col].dropna()
        if log:
            s = np.log(s)
        return (s.diff() / scale).reindex(macro.date).values
    macro["d_tga_100bn"] = chg("tga_mn", scale=1e5)        # $mn -> $100bn
    # publication lag: shift by one TGA observation, not one calendar day
    tga_chg = macro.set_index("date")["tga_mn"].dropna().diff() / 1e5
    macro["d_tga_100bn_lag1"] = tga_chg.shift(1).reindex(macro.date).values
    macro["d_rrp_100bn"] = chg("rrp_usd", scale=1e11)
    macro["dlog_dxy"] = chg("dxy", log=True)
    macro["dlog_hyg"] = chg("hyg_usd", log=True)
    macro["d_vix"] = chg("vix")
    macro["eth_ret"] = chg("eth_usd", log=True)
    macro["btc_ret"] = chg("btc_usd", log=True)
    # leave-own-out common factor per chain-date
    wide = panel.pivot(index="date", columns="chain", values="dlog_volume")
    loo = {c: loo_factor(wide, c) for c in CHAINS}
    panel["loo_factor"] = [loo[c].get(d, np.nan)
                           for c, d in zip(panel.chain, panel.date)]
    df = panel.merge(macro, on="date", how="left")
    df["dow"] = df.date.dt.dayofweek
    return df


MACRO_VARS = ["d_tga_100bn_lag1", "d_rrp_100bn", "dlog_dxy", "dlog_hyg",
              "d_vix"]


def design(df, factor, macro=False):
    cols = [factor] + (MACRO_VARS if macro else [])
    d = df.dropna(subset=["y"] + cols).copy()
    X = [np.ones(len(d)), d[factor].values]
    names = ["const", factor]
    if macro:
        for v in MACRO_VARS:
            X.append(d[v].values)
            names.append(v)
    for dow in range(1, 7):  # Mon = base
        if (d.dow == dow).any():
            X.append((d.dow == dow).astype(float).values)
            names.append(f"dow{dow}")
    return d, np.column_stack(X), names


def run_chain(df, chain, start, end, ycol="dlog_volume"):
    d = df[(df.chain == chain) & (df.date >= start) & (df.date <= end)].copy()
    d["y"] = d[ycol]
    out = {}
    for spec, factor, macro in [("A_loo", "loo_factor", False),
                                ("A_eth", "eth_ret", False),
                                ("B_loo_macro", "loo_factor", True),
                                ("B_eth_macro", "eth_ret", True)]:
        dd, X, names = design(d, factor, macro)
        out[spec] = ols(dd.y.values, X, names)
        out[spec]["window"] = [str(dd.date.min().date()),
                               str(dd.date.max().date())]
    return out


def pooled_arc_base(df):
    d = df[df.chain.isin(["Arc", "Base"])
           & (df.date >= COMMON[0]) & (df.date <= COMMON[1])].copy()
    d["y"] = d.dlog_volume
    # matched dates only (Prompt 5 Phase 1): both chains valid same day
    keep = matched_dates(d)
    d = d[d.date.isin(keep)].dropna(subset=["y", "loo_factor"])
    assert (d.groupby("date").chain.nunique() == 2).all()
    arc = (d.chain == "Arc").astype(float).values
    X = [np.ones(len(d)), arc, d.loo_factor.values,
         d.loo_factor.values * arc]
    names = ["const", "arc_fe", "loo_factor", "loo_x_arc"]
    for dow in range(1, 7):
        X.append((d.dow == dow).astype(float).values)
        names.append(f"dow{dow}")
    res = ols(d.y.values, np.column_stack(X), names,
              clusters=d.date.astype(str).values)
    res["matched_dates"] = int(d.date.nunique())
    res["note"] = ("loo_x_arc = Arc beta minus Base beta; day-clustered SEs "
                   f"({d.date.nunique()} matched-date clusters); "
                   "Base beta = loo_factor coef; common weekday effects")
    return res


def weekly(df):
    """Weekly (Mon-Sun) dlog volume vs weekly macro changes."""
    m = df.drop_duplicates("date").set_index("date").sort_index()
    wk_macro = pd.DataFrame({
        "d_tga_wk": m.tga_mn.resample("W-SUN").last().diff() / 1e5,
        "d_rrp_wk": m.rrp_usd.resample("W-SUN").last().diff() / 1e11,
        "eth_ret_wk": np.log(m.eth_usd.resample("W-SUN").last()).diff(),
    })
    out = {}
    for chain in CHAINS:
        d = df[df.chain == chain].set_index("date").sort_index()
        vol_wk = complete_weekly_volume(d.dex_volume_usd)
        y = np.log(vol_wk.where(vol_wk > 0)).diff().rename("y")
        dd = pd.concat([y, wk_macro], axis=1).dropna()
        for label, sub in [("common", dd.loc["2026-09-15":"2026-12-12"]),
                           ("full", dd)]:
            if len(sub) < 15:
                out[f"{chain}_{label}"] = {"n": len(sub),
                                           "note": "too few weeks"}
                continue
            X = np.column_stack([np.ones(len(sub)), sub.eth_ret_wk,
                                 sub.d_tga_wk, sub.d_rrp_wk])
            out[f"{chain}_{label}"] = ols(
                sub.y.values, X,
                ["const", "eth_ret_wk", "d_tga_wk_100bn", "d_rrp_wk_100bn"])
    return out


def main():
    df = load()
    results = {"common_window": COMMON, "chains": {}, "full_sample": {},
               "fees_robustness": {}}
    for chain in CHAINS:
        results["chains"][chain] = run_chain(df, chain, *COMMON)
    # full sample: volume > $1mn days, macro era (2021+)
    for chain in ["Ethereum", "Base"]:
        d = df[(df.chain == chain) & (df.dex_volume_usd > 1e6)
               & (df.date >= "2021-01-01")]
        results["full_sample"][chain] = run_chain(
            df, chain, str(d.date.min().date()), COMMON[1])
    for chain in ["Ethereum", "Base", "Arc"]:
        results["fees_robustness"][chain] = run_chain(
            df, chain, *COMMON, ycol="dlog_fees")
    results["pooled_arc_base"] = pooled_arc_base(df)
    results["weekly"] = weekly(df)

    def show(title, res, factor):
        b, s, t = res["beta"][factor], res["se"][factor], res["t"][factor]
        print(f"{title:34s} beta={b:+.3f} (SE {s:.3f}, t={t:+.2f}) "
              f"R2={res['r2']:.3f} n={res['n']}")

    print(f"=== Common window {COMMON[0]}..{COMMON[1]}, dep: dlog volume ===")
    for chain in CHAINS:
        show(f"{chain} A LOO factor", results["chains"][chain]["A_loo"],
             "loo_factor")
        show(f"{chain} A' ETH return", results["chains"][chain]["A_eth"],
             "eth_ret")
        show(f"{chain} B LOO+macro", results["chains"][chain]["B_loo_macro"],
             "loo_factor")
    print("\n=== Macro coefs, spec B (LOO+macro), common window ===")
    for chain in CHAINS:
        r = results["chains"][chain]["B_loo_macro"]
        print(chain, {v: f"{r['beta'][v]:+.3f} (t={r['t'][v]:+.2f})"
                      for v in MACRO_VARS}, f"n={r['n']} R2={r['r2']:.3f}")
    print("\n=== Full sample Base/Ethereum ===")
    for chain in ["Ethereum", "Base"]:
        for spec, f in [("A_loo", "loo_factor"), ("A_eth", "eth_ret"),
                        ("B_loo_macro", "loo_factor")]:
            r = results["full_sample"][chain][spec]
            show(f"{chain} {spec} {r['window']}", r, f)
    p = results["pooled_arc_base"]
    print(f"\nPooled Arc vs Base: Base beta={p['beta']['loo_factor']:+.3f}, "
          f"Arc-Base diff={p['beta']['loo_x_arc']:+.3f} "
          f"(SE {p['se']['loo_x_arc']:.3f}, t={p['t']['loo_x_arc']:+.2f}), "
          f"n={p['n']}")
    print("\n=== Weekly ===")
    for k, r in results["weekly"].items():
        if "beta" in r:
            print(f"{k:22s} eth={r['beta']['eth_ret_wk']:+.3f} "
                  f"(t={r['t']['eth_ret_wk']:+.2f}) "
                  f"dTGA={r['beta']['d_tga_wk_100bn']:+.3f} "
                  f"(t={r['t']['d_tga_wk_100bn']:+.2f}) "
                  f"dRRP={r['beta']['d_rrp_wk_100bn']:+.3f} "
                  f"(t={r['t']['d_rrp_wk_100bn']:+.2f}) "
                  f"R2={r['r2']:.3f} n={r['n']}")
        else:
            print(k, r)
    with open(os.path.join(HERE, "macro_loadings_results.json"), "w") as f:
        json.dump(results, f, indent=1, default=str)
    print("\nwrote macro_loadings_results.json")


if __name__ == "__main__":
    main()
