#!/usr/bin/env python3
"""Moving-block bootstrap for Arc/Base common-factor loadings.

Resamples blocks of consecutive days (circular) from the common window,
all chains together (preserves cross-chain correlation and within-block
serial dependence), recomputes the leave-own-out factor on each draw,
and re-estimates Arc beta, Base beta, and their difference.
Block lengths 7 and 14 days as sensitivity. Spec matches
test_macro_loadings.py Spec A (weekday dummies, dep var dlog volume).

Correction 2026-12-31 (external code review, Prompt 5 P0): resampled
observations retain their ORIGINAL weekday controls. Previously the
resampled frame was relabeled with the original calendar index, so
weekday dummies came from the destination slot, not the sampled
observation. The factor also now has fixed constituents
(skipna=False, P1c). Original results are preserved in
bootstrap_results.json; corrected output goes to
bootstrap_results_corrected.json. The primary circular 7/14-day runs
keep the original seed and draw sequence so the only change vs the
original is the correction. Noncircular 7/14-day and circular 21-day
runs are added as nonstationarity sensitivity (P1), separate seeds.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_macro_loadings import CHAINS, COMMON, load  # noqa: E402

REPS = 2000
ORIGINAL_CI = {"block_7": [-0.49876393937812075, -0.08553668735673388],
               "block_14": [-0.5340881890258636, -0.04028116772901646]}


def betas(wide, weekdays=None):
    """Arc beta, Base beta from a wide dlog_volume frame (date x chain).

    `weekdays` (Mon=0..Sun=6) defaults to the frame index's weekdays;
    bootstrap resamples must pass the sampled observations' original
    weekdays explicitly (Prompt 5 P0).
    """
    wide = wide.reindex(columns=CHAINS)
    if weekdays is None:
        weekdays = wide.index.dayofweek.to_numpy()
    weekdays = np.asarray(weekdays)
    dummies = np.column_stack([(weekdays == k).astype(float)
                               for k in range(1, 7)])
    out = {}
    for chain in ("Arc", "Base"):
        y = wide[chain].values
        others = [c for c in CHAINS if c != chain]
        loo = wide[others].mean(axis=1, skipna=False).values
        ok = np.isfinite(y) & np.isfinite(loo)
        X = np.column_stack([np.ones(ok.sum()), loo[ok], dummies[ok]])
        beta, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
        out[chain] = beta[1]
    return out["Arc"], out["Base"], out["Arc"] - out["Base"]


def draw_indices(rng, n, block, circular=True):
    """Moving-block resample indices of length n."""
    n_blocks = int(np.ceil(n / block))
    if circular:
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([(np.arange(s, s + block) % n)
                              for s in starts])[:n]
    else:
        starts = rng.integers(0, n - block + 1, size=n_blocks)
        idx = np.concatenate([np.arange(s, s + block)
                              for s in starts])[:n]
    return idx


def run_bootstrap(wide, block, circular=True, seed=20261214, reps=REPS):
    n = len(wide)
    original_weekdays = wide.index.dayofweek.to_numpy()
    rng = np.random.default_rng(seed)
    draws = np.empty((reps, 3))
    for r in range(reps):
        idx = draw_indices(rng, n, block, circular=circular)
        sample = wide.iloc[idx]
        draws[r] = betas(sample, weekdays=original_weekdays[idx])
    stats = {}
    for j, name in enumerate(("arc", "base", "diff")):
        col = draws[:, j]
        stats[name] = {
            "boot_se": float(col.std(ddof=1)),
            "ci95_pct": [float(np.percentile(col, 2.5)),
                         float(np.percentile(col, 97.5))],
            "share_ge_0": float((col >= 0).mean()),
        }
    return stats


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
    results = {
        "window": COMMON, "n_days": n, "reps": REPS,
        "corrections": ["weekday controls travel with resampled "
                        "observations (P0)",
                        "fixed factor constituents, skipna=False (P1c)",
                        "dlog recomputed calendar-adjacent in load() "
                        "(P1a)"],
        "point": {"arc": point[0], "base": point[1], "diff": point[2]},
        "original_diff_ci95": ORIGINAL_CI,
    }
    # Primary: same seed/draw sequence as the original run (one RNG
    # stream, block 7 then block 14) so only the correction changes.
    rng_stream = np.random.default_rng(20261214)
    for block in (7, 14):
        # reproduce the original stream consumption via a shim seed:
        # run_bootstrap creates its own RNG, so instead inline draws
        # from the shared stream here.
        original_weekdays = wide.index.dayofweek.to_numpy()
        draws = np.empty((REPS, 3))
        for r in range(REPS):
            idx = draw_indices(rng_stream, n, block, circular=True)
            draws[r] = betas(wide.iloc[idx],
                             weekdays=original_weekdays[idx])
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
        print(f"block={block:2d} circular corrected: diff boot SE "
              f"{s['boot_se']:.3f}  95% CI [{s['ci95_pct'][0]:.3f}, "
              f"{s['ci95_pct'][1]:.3f}]  P(diff>=0)={s['share_ge_0']:.3f}  "
              f"(original CI {ORIGINAL_CI[f'block_{block}']})")
    # Nonstationarity sensitivity (P1): noncircular blocks, 21-day.
    sens = {}
    for label, block, circular, seed in [
            ("noncircular_7", 7, False, 20261215),
            ("noncircular_14", 14, False, 20261216),
            ("circular_21", 21, True, 20261217)]:
        sens[label] = run_bootstrap(wide, block, circular=circular,
                                    seed=seed)
        s = sens[label]["diff"]
        print(f"{label}: diff boot SE {s['boot_se']:.3f}  95% CI "
              f"[{s['ci95_pct'][0]:.3f}, {s['ci95_pct'][1]:.3f}]  "
              f"P(diff>=0)={s['share_ge_0']:.3f}")
    results["sensitivity"] = sens
    out = os.path.join(HERE, "bootstrap_results_corrected.json")
    with open(out, "w") as f:
        json.dump(results, f, indent=1)
    print("wrote", out)


if __name__ == "__main__":
    main()
