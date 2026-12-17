"""Quick descriptive correlation check: KBW Bank Index (BKX) vs crypto/SaaS.

Candidate-variable screen (user, 2026-12-16), not a wired spec.
Hypotheses: (1) BKX as credit-conditions proxy (residual after SPX/rates);
(2) AI-disruption beta: banks + SaaS incumbents lose from AI agents,
crypto/DeFi opposite long-run, positive short-run risk-off co-movement.

Data: Yahoo chart API daily closes (adjusted close where available):
^BKX, KRE, BTC-USD, ETH-USD, IGV (software/SaaS proxy), WCLD (cloud/SaaS,
if available), ^GSPC, HYG, ^TNX (10y yield level).
Alignment: equity trading days (SPX calendar); crypto sampled on those
dates, so Fri->Mon crypto return spans the weekend, matching equities.
Complete days only: sample ends 2026-12-15.
Output: bkx_correlations_results.json (gitignored, generated data local).
"""
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
START = "2023-12-01"  # buffer before 2024-01-01 window
END = "2026-12-15"
TICKERS = {
    "bkx": "^BKX", "kre": "KRE", "btc": "BTC-USD", "eth": "ETH-USD",
    "igv": "IGV", "wcld": "WCLD", "spx": "^GSPC", "hyg": "HYG",
    "tnx": "^TNX",
}


def yahoo(ticker):
    p1 = int(pd.Timestamp(START, tz="UTC").timestamp())
    p2 = int(pd.Timestamp(END, tz="UTC").timestamp()) + 86400
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(ticker, safe="")
           + f"?period1={p1}&period2={p2}&interval=1d&events=div,splits")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.loads(r.read())
    res = d["chart"]["result"][0]
    idx = pd.to_datetime(res["timestamp"], unit="s", utc=True).floor("D")
    ind = res["indicators"]
    closes = (ind.get("adjclose", [{}])[0].get("adjclose")
              or ind["quote"][0]["close"])
    s = pd.Series(closes, index=idx)
    s.index = s.index.tz_localize(None)
    s = s[~s.index.duplicated()].dropna()
    return s[s.index <= END]


def corr_table(rets, pairs):
    out = {}
    for a, b in pairs:
        sub = rets[[a, b]].dropna()
        out[f"{a}-{b}"] = {"corr": round(float(sub[a].corr(sub[b])), 3),
                           "n": int(len(sub))}
    return out


def residual(y, xs):
    sub = pd.concat([y] + xs, axis=1).dropna()
    X = np.column_stack([np.ones(len(sub))] +
                        [sub.iloc[:, i + 1].values for i in range(len(xs))])
    beta, *_ = np.linalg.lstsq(X, sub.iloc[:, 0].values, rcond=None)
    return pd.Series(sub.iloc[:, 0].values - X @ beta, index=sub.index), beta


def main():
    px, missing = {}, []
    for name, t in TICKERS.items():
        try:
            px[name] = yahoo(t)
            print(name, t, len(px[name]), px[name].index.min().date(),
                  px[name].index.max().date())
        except Exception as e:  # noqa: BLE001
            missing.append(name)
            print(name, t, "FAILED", e)
        time.sleep(0.3)

    df = pd.DataFrame(px).sort_index()
    # Equity trading-day calendar from SPX; crypto sampled on those dates.
    cal = df.index[df["spx"].notna()]
    df = df.reindex(cal)
    df[["btc", "eth"]] = df[["btc", "eth"]].ffill(limit=3)
    rets = np.log(df.drop(columns=["tnx"])).diff()
    rets["dtnx"] = df["tnx"].diff()  # pp change in 10y yield

    pairs = [("bkx", "btc"), ("bkx", "eth"), ("bkx", "igv"), ("bkx", "spx"),
             ("bkx", "hyg"), ("bkx", "kre"), ("igv", "btc"), ("igv", "eth"),
             ("kre", "btc"), ("kre", "igv")]
    if "wcld" in df and df["wcld"].notna().sum() > 100:
        pairs += [("bkx", "wcld"), ("wcld", "btc"), ("wcld", "eth")]

    windows = {"panel_2026-09-15_2026-12-12": ("2026-09-15", "2026-12-12"),
               "long_2024-01-01_2026-12-15": ("2024-01-01", END),
               "ytd_2026": ("2026-01-01", END)}
    results = {"missing": missing, "alignment": "equity trading days; "
               "crypto Fri->Mon spans weekend", "windows": {}}
    weekly = np.log(df.drop(columns=["tnx"]).resample("W-FRI").last()).diff()
    weekly["dtnx"] = df["tnx"].resample("W-FRI").last().diff()

    for wname, (a, b) in windows.items():
        r = rets.loc[a:b]
        w = weekly.loc[a:b]
        entry = {"daily": corr_table(r, pairs),
                 "weekly_fri": corr_table(w, pairs)}
        for label, frame in [("daily", r), ("weekly_fri", w)]:
            res_spx, beta = residual(frame["bkx"], [frame["spx"]])
            res_full, beta2 = residual(frame["bkx"],
                                       [frame["spx"], frame["dtnx"]])
            tmp = frame.copy()
            tmp["bkx_res_spx"] = res_spx
            tmp["bkx_res_spx_tnx"] = res_full
            entry[label + "_residual"] = corr_table(
                tmp, [("bkx_res_spx", "btc"), ("bkx_res_spx", "eth"),
                      ("bkx_res_spx", "igv"), ("bkx_res_spx_tnx", "btc"),
                      ("bkx_res_spx_tnx", "eth"),
                      ("bkx_res_spx_tnx", "igv")])
            entry[label + "_bkx_beta_spx"] = round(float(beta[1]), 3)
            entry[label + "_bkx_beta_spx_tnx"] = [round(float(x), 3)
                                                  for x in beta2[1:]]
        results["windows"][wname] = entry

    # Aug 2026 BKX peak -> Dec 15 relative levels
    aug = df.loc["2026-08-01":"2026-08-31", "bkx"]
    peak_date = aug.idxmax()
    seg = df.loc[peak_date:END]
    rel = {}
    for c in ["bkx", "kre", "igv", "spx", "hyg", "btc", "eth"]:
        rel[c + "_pct"] = round(float(seg[c].iloc[-1] / seg[c].iloc[0] - 1)
                                * 100, 1)
    for c in ["bkx", "kre", "igv"]:
        ratio = seg[c] / seg["spx"]
        rel[c + "_vs_spx_pct"] = round(float(ratio.iloc[-1] / ratio.iloc[0]
                                             - 1) * 100, 1)
    results["aug_peak"] = {"bkx_peak_date": str(peak_date.date()),
                           "to": END, **rel}

    with open(os.path.join(HERE, "bkx_correlations_results.json"), "w") as f:
        json.dump(results, f, indent=1)
    print(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
