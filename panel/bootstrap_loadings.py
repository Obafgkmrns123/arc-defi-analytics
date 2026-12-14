#!/usr/bin/env python3
"""Moving-block bootstrap for Arc/Base common-factor loadings.

Resamples blocks of consecutive days (circular) from the common window,
all chains together (preserves cross-chain correlation and within-block
serial dependence), recomputes the leave-own-out factor on each draw,
and re-estimates Arc beta, Base beta, and their difference.
Block lengths 7 and 14 days as sensitivity. Spec matches
test_macro_loadings.py Spec A (weekday dummies, dep var dlog volume).
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_macro_loadings import COMMON, load  # noqa: E402

rng = np.random.default_rng(20261214)
REPS = 2000


def betas(wide):
    """Arc beta, Base beta from a wide dlog_volume frame (date x chain)."""
    out = {}
    dow = pd.Series(wide.index.dayofweek, index=wide.index)
    dummies = np.column_stack([(dow == k).astype(float).values
                               for k in range(1, 7)])
    for chain in ("Arc", "Base"):
        y = wide[chain].values
        loo = wide.drop(columns=[chain]).mean(axis=1, skipna=True).values
        ok = np.isfinite(y) & np.isfinite(loo)
        X = np.column_stack([np.ones(ok.sum()), loo[ok], dummies[ok]])
        beta, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
        out[chain] = beta[1]
    return out["Arc"], out["Base"], out["Arc"] - out["Base"]


def main():
    df = load()
    d = df[(df.date >= COMMON[0]) & (df.date <= COMMON[1])]
    wide = d.pivot(index="date", columns="chain",
                   values="dlog_volume").sort_index()
    n = len(wide)
    point = betas(wide)
    print(f"window {COMMON[0]}..{COMMON[1]}, n={n} days")
    print(f"point: Arc {point[0]:.3f}  Base {point[1]:.3f}  "
          f"diff {point[2]:.3f}")
    results = {"window": COMMON, "n_days": n, "reps": REPS,
               "point": {"arc": point[0], "base": point[1],
                         "diff": point[2]}}
    for block in (7, 14):
        draws = np.empty((REPS, 3))
        starts_max = n  # circular blocks
        n_blocks = int(np.ceil(n / block))
        for r in range(REPS):
            starts = rng.integers(0, starts_max, size=n_blocks)
            idx = np.concatenate([(np.arange(s, s + block) % n)
                                  for s in starts])[:n]
            sample = wide.iloc[idx].copy()
            sample.index = wide.index  # keep weekday structure of slots
            draws[r] = betas(sample)
        stats = {}
        for j, name in enumerate(("arc", "base", "diff")):
            col = draws[:, j]
            stats[name] = {
                "boot_se": float(col.std(ddof=1)),
                "ci95_pct": [float(np.percentile(col, 2.5)),
                             float(np.percentile(col, 97.5))],
                "share_ge_0": float((col >= 0).mean()),
            }
        results[f"block_{block}"] = stats
        s = stats["diff"]
        print(f"block={block:2d}: diff boot SE {s['boot_se']:.3f}  "
              f"95% CI [{s['ci95_pct'][0]:.3f}, {s['ci95_pct'][1]:.3f}]  "
              f"P(diff>=0)={s['share_ge_0']:.3f}  "
              f"Arc SE {stats['arc']['boot_se']:.3f}  "
              f"Base SE {stats['base']['boot_se']:.3f}")
    with open(os.path.join(HERE, "bootstrap_results.json"), "w") as f:
        json.dump(results, f, indent=1)


if __name__ == "__main__":
    main()
