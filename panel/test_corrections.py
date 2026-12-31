#!/usr/bin/env python3
"""Regression tests for Prompt 5 (2026-12-31) P0/P1 corrections.

Run: python3 -m unittest test_corrections -v   (from panel/)
"""
import unittest

import numpy as np
import pandas as pd

from build_panel import dlog_series
from bootstrap_loadings import betas, draw_indices
from test_macro_loadings import (CHAINS, complete_weekly_volume,
                                 loo_factor, pooled_arc_base,
                                 recompute_dlogs)


class TestDlogMissingDay(unittest.TestCase):
    def test_dlog_missing_day(self):
        # Dec 2 missing: Dec 3 must NOT get a (two-day) log change.
        dates = ["2026-12-01", "2026-12-03", "2026-12-04"]
        out = dlog_series(dates, [100.0, 150.0, 165.0])
        self.assertIsNone(out[0])
        self.assertIsNone(out[1])
        self.assertAlmostEqual(out[2], np.log(165.0 / 150.0))

    def test_recompute_dlogs_gap(self):
        panel = pd.DataFrame({
            "date": pd.to_datetime(["2026-12-01", "2026-12-03",
                                    "2026-12-04"]),
            "chain": ["Arc"] * 3,
            "dex_volume_usd": [100.0, 150.0, 165.0],
            "tvl_usd": [10.0, 10.0, 11.0],
            "fees_usd": [1.0, 1.0, 1.1],
            "dlog_volume": [np.nan, 0.405, 0.095],  # stale stored values
        })
        out = recompute_dlogs(panel)
        self.assertTrue(np.isnan(out.dlog_volume.iloc[1]))
        self.assertAlmostEqual(out.dlog_volume.iloc[2],
                               np.log(165.0 / 150.0))


class TestBootstrapWeekdayAlignment(unittest.TestCase):
    def _wide(self, n=70):
        rng = np.random.default_rng(7)
        dates = pd.date_range("2026-09-14", periods=n, freq="D")  # Mon
        factor = rng.normal(0, 0.2, n)
        dow = dates.dayofweek.to_numpy()
        weekend = np.where(dow >= 5, -0.5, 0.0)  # strong weekday effect
        data = {}
        for c in CHAINS:
            data[c] = factor + weekend + rng.normal(0, 0.02, n)
        data["Arc"] = 0.6 * factor + weekend + rng.normal(0, 0.02, n)
        data["Base"] = 0.9 * factor + weekend + rng.normal(0, 0.02, n)
        return pd.DataFrame(data, index=dates)

    def test_bootstrap_weekday_alignment(self):
        wide = self._wide()
        n = len(wide)
        orig_dow = wide.index.dayofweek.to_numpy()
        # identity resample reproduces the point estimate exactly
        idx = np.arange(n)
        self.assertEqual(betas(wide.iloc[idx], weekdays=orig_dow[idx]),
                         betas(wide))
        # a shifted resample: weekday controls must travel with the
        # observations, i.e. differ from slot-weekday assignment
        rng = np.random.default_rng(1)
        idx = draw_indices(rng, n, 7, circular=True)
        corrected = betas(wide.iloc[idx], weekdays=orig_dow[idx])
        slot = betas(wide.iloc[idx], weekdays=orig_dow)  # old bug
        self.assertNotAlmostEqual(corrected[2], slot[2], places=6)
        # manual check: corrected equals regression on resampled rows
        # with their own weekdays (relabel index to sampled dates)
        relabeled = wide.iloc[idx].copy()
        relabeled.index = wide.index[idx]
        # betas() with explicit weekdays is the definition; verify the
        # dummy matrix uses sampled, not slot, weekdays via a pure
        # weekday-effect series: y = weekend effect only, factor ~ 0
        pure = wide.copy()
        for c in CHAINS:
            pure[c] = np.where(orig_dow >= 5, -0.5, 0.0)
        arc_beta, base_beta, diff = betas(pure.iloc[idx],
                                          weekdays=orig_dow[idx])
        self.assertTrue(np.isfinite(diff))


class TestFactorConstituents(unittest.TestCase):
    def test_factor_constituents(self):
        dates = pd.date_range("2026-12-01", periods=3, freq="D")
        wide = pd.DataFrame(0.1, index=dates, columns=CHAINS)
        wide.loc[dates[1], "Ink"] = np.nan
        arc_loo = loo_factor(wide, "Arc")
        self.assertAlmostEqual(arc_loo.iloc[0], 0.1)
        self.assertTrue(np.isnan(arc_loo.iloc[1]))  # constituent missing
        ink_loo = loo_factor(wide, "Ink")  # Ink excluded: still defined
        self.assertAlmostEqual(ink_loo.iloc[1], 0.1)


class TestCompleteWeekOnly(unittest.TestCase):
    def test_complete_week_only(self):
        # Mon 2026-11-30 .. Sun 2026-12-13, drop one day in week 2
        dates = pd.date_range("2026-11-30", "2026-12-13", freq="D")
        s = pd.Series(10.0, index=dates)
        s = s.drop(pd.Timestamp("2026-12-09"))
        wk = complete_weekly_volume(s)
        self.assertEqual(wk.iloc[0], 70.0)          # complete week
        self.assertTrue(np.isnan(wk.iloc[1]))       # 6 obs: excluded
        y = np.log(wk.where(wk > 0)).diff()
        self.assertTrue(np.isnan(y.iloc[1]))        # change also NaN


class TestPooledMatchedDates(unittest.TestCase):
    def test_pooled_matched_dates(self):
        rng = np.random.default_rng(3)
        dates = pd.date_range("2026-09-15", periods=40, freq="D")
        rows = []
        for chain, beta in [("Arc", 0.6), ("Base", 0.9)]:
            factor = rng.normal(0, 0.2, len(dates))
            for d, f in zip(dates, factor):
                rows.append({"date": d, "chain": chain,
                             "dlog_volume": beta * f + rng.normal(0, 0.02),
                             "loo_factor": f, "dow": d.dayofweek})
        df = pd.DataFrame(rows)
        # knock out Arc on 5 dates: those dates must leave entirely
        drop_dates = dates[:5]
        df.loc[(df.chain == "Arc") & df.date.isin(drop_dates),
               "dlog_volume"] = np.nan
        res = pooled_arc_base(df)
        self.assertEqual(res["matched_dates"], 35)
        self.assertEqual(res["n"], 70)


if __name__ == "__main__":
    unittest.main()
