#!/usr/bin/env python3
"""Build an Arc physical-activity block from Isogram daily rollups.

Why: growthepie does not cover Arc (not an Ethereum L2), so Arc had no
physical (non-USD) activity series. Isogram (github.com/only1angelnath/
isogram, built for the Arc Mainnet Microgrants program) ingests Arc RPC
and serves daily rollups at isogramapi.onrender.com (free, anonymous
60 req/min): tx_count, failed tx/rate, usdc_gas_paid, avg gas per tx,
contract creations, blocks, token transfers, distinct active senders.

Credibility: small third-party project, NOT official Circle, unaudited.
Open-source ingestion, missing data as null (not zero), partial flag on
the current day. Cross-checks 2026-12-14: Dec 13 active addresses
4,937 matches explorer.arc.io (via Registrai); Dec 7 active 6,483 and
tx 355,526 match DefiLlama's Dec 8 snapshot (6,483 / 355,524, 24h
window offset); Dec 3 tx 560,730 and gas 5,715 USDC match Echova's
Dec 3 complete-day cards (560.73K / 5.72K). Usable-but-verify.

Traps:
- History starts 2026-09-27, but Sep 27 is a partial/backfill day
  (248k tx vs 1.65M Sep 28) and Sep 28 is raw_backfill with null
  failed/blocks/contract fields. CSV starts 2026-09-28; dlog into
  Sep 28 must be excluded downstream (first usable dlog is Sep 29).
- active_addresses null Sep 27-30, available from 2026-10-01.
- The API caps `days` at 90: history older than 90 days becomes
  unreachable. This builder therefore ARCHIVES every fetched row in
  panel/.cache/isogram/archive.json (merge, never delete; a complete
  row is never overwritten by a partial one) plus a timestamped raw
  snapshot per fetch. Re-running can only add/revise days, so the
  archive survives the cap as long as it is run at least every ~90
  days. Cache dir is gitignored -- the archive is local state, back
  it up with the rest of panel/.cache if the machine matters.
- No gas-units series: usdc_gas_paid is fees in USDC (Arc gas token).
  With Arc's base-fee floor it is closer to physical than ETH fees,
  but base-fee variation, priority fees, and tx mix contaminate it as
  a throughput proxy; it is a monetization/physical hybrid. tx_count
  is the cleanest physical measure here but is NOT throughput
  (Mgas/s): spam/complexity mix differs across chains.

Output isogram_daily.csv: complete UTC days only (partial flag and
rows after yesterday UTC dropped), regenerable from the archive, not
committed (same convention as chain_panel.csv / growthepie_daily.csv).
"""
import csv
import datetime
import json
import os
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (arc-defi-analytics research)"}
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache", "isogram")
ARCHIVE = os.path.join(CACHE, "archive.json")
OUT = os.path.join(HERE, "isogram_daily.csv")
URL = "https://isogramapi.onrender.com/metrics/network/daily?days=90"
FIRST_DAY = "2026-09-28"  # Sep 27 partial/backfill, excluded
YESTERDAY = (datetime.datetime.now(datetime.timezone.utc).date()
             - datetime.timedelta(days=1)).isoformat()
COLS = ["date", "chain", "tx_count", "failed_tx_count", "failed_rate",
        "usdc_gas_paid", "avg_gas_per_tx_usdc", "contract_creations",
        "blocks", "token_transfer_count", "active_addresses", "source"]


def fetch():
    for i in range(3):
        try:
            req = urllib.request.Request(URL, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:
            if i == 2:
                raise
            print(f"retry fetch: {e}")
            time.sleep(10)


def main():
    os.makedirs(CACHE, exist_ok=True)
    archive = {}
    if os.path.exists(ARCHIVE):
        with open(ARCHIVE) as f:
            archive = json.load(f)
    rows = fetch()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime(
        "%Y%m%dT%H%M%SZ")
    with open(os.path.join(CACHE, f"network_daily_{stamp}.json"), "w") as f:
        json.dump(rows, f)
    added = revised = kept = 0
    for row in rows:
        day = row["day"]
        old = archive.get(day)
        if old is None:
            archive[day] = row
            added += 1
        elif old.get("partial") and not row.get("partial"):
            archive[day] = row
            revised += 1
        elif not old.get("partial") and row.get("partial"):
            kept += 1  # never overwrite a complete day with a partial
        elif old != row:
            print(f"revision {day}: tx {old.get('tx_count')} -> "
                  f"{row.get('tx_count')}, gas {old.get('usdc_gas_paid')}"
                  f" -> {row.get('usdc_gas_paid')}")
            archive[day] = row
            revised += 1
    with open(ARCHIVE, "w") as f:
        json.dump(archive, f, sort_keys=True)
    print(f"fetched {len(rows)} rows; archive {len(archive)} days "
          f"({added} added, {revised} revised/completed, "
          f"{kept} partial-over-complete refused)")

    out = []
    for day in sorted(archive):
        row = archive[day]
        if day < FIRST_DAY or day > YESTERDAY or row.get("partial"):
            continue
        out.append({"date": day, "chain": "Arc",
                    **{c: row.get(c) for c in COLS[2:]}})
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(out)
    dates = [r["date"] for r in out]
    span = (datetime.date.fromisoformat(dates[-1])
            - datetime.date.fromisoformat(dates[0])).days + 1
    print(f"wrote {OUT}: {len(out)} complete days {dates[0]}..{dates[-1]}"
          f", interior gaps {span - len(out)}")
    for col in COLS[2:-1]:
        have = [r["date"] for r in out if r[col] is not None]
        print(f"  {col:22s} {have[0]}..{have[-1]} n={len(have)} "
              f"nulls={len(out) - len(have)}")


if __name__ == "__main__":
    main()
