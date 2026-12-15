#!/usr/bin/env python3
"""TVL-quality decomposition for the seven Aero chains.

Question: how much of young-chain TVL is layered/parked cash (curator
vault -> lending protocol pass-through, CEX wallet parking, idle
stablecoin supply) vs end-use risk capital (lending supplied, DEX
liquidity, derivatives margin)?

Sources (DefiLlama, key-free):
- /v2/chains + /v2/historicalChainTvl/{chain}: chain TVL (DefiLlama's
  deduplicated figure; see PANEL_NOTES for definition caveats).
- /protocols: current per-protocol chainTvls + category (snapshot only).
- /protocol/{slug}: per-protocol chainTvls history incl. *-borrowed
  keys for lending venues (utilization = borrowed / supplied).
- stablecoins.llama.fi/stablecoinchains: current stablecoin supply.

Outputs (local, gitignored): tvl_quality_snapshot.csv,
tvl_quality_history.csv, tvl_utilization.csv, tvl_quality_summary.json.
Raw JSON cached under panel/.cache/tvl_quality/.
Complete UTC days only for dated series (drop today's partial bucket).
"""
import csv
import json
import os
import time
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone

CHAINS = ["Ethereum", "Base", "Optimism", "Arbitrum", "Arc", "Ink",
          "Robinhood Chain"]
YOUNG = ["Arc", "Ink", "Robinhood Chain"]
CATEGORIES = ["Lending", "Risk Curators", "Onchain Capital Allocator",
              "CEX", "Dexs", "Derivatives", "Bridge", "Cross Chain Bridge",
              "Yield", "Yield Aggregator", "Liquid Staking"]
END_USE = {"Lending", "Dexs", "Derivatives"}
LAYER = {"Risk Curators", "Onchain Capital Allocator", "CEX", "Bridge",
         "Cross Chain Bridge"}
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache", "tvl_quality")
os.makedirs(CACHE, exist_ok=True)
TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")


def get(url, cache_name, max_age_h=6):
    path = os.path.join(CACHE, cache_name)
    if os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_h * 3600:
        with open(path) as f:
            return json.load(f)
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 research"})
    with urllib.request.urlopen(req, timeout=90) as r:
        data = json.load(r)
    with open(path, "w") as f:
        json.dump(data, f)
    time.sleep(0.3)
    return data


def day(ts):
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


def main():
    chains_now = {c["name"]: c["tvl"] for c in get(
        "https://api.llama.fi/v2/chains", "chains.json")}
    protocols = get("https://api.llama.fi/protocols", "protocols.json")
    stables = {}
    try:
        for c in get("https://stablecoins.llama.fi/stablecoinchains",
                     "stablecoinchains.json"):
            v=(c.get("totalCirculatingUSD") or {}).get("peggedUSD")
            if v: stables[c["name"]] = v
    except Exception as e:
        print("stablecoin fetch failed:", e)

    # ---- snapshot decomposition -------------------------------------------
    snap_rows, summary = [], {}
    top_slugs = {}
    for chain in CHAINS:
        rows = []
        for p in protocols:
            tvl = (p.get("chainTvls") or {}).get(chain)
            if tvl and tvl > 0:
                rows.append((tvl, p["name"], p.get("slug"), p.get("category") or "Other"))
        rows.sort(reverse=True)
        total = sum(r[0] for r in rows)
        cats = defaultdict(float)
        for tvl, _, _, cat in rows:
            cats[cat if cat in CATEGORIES else "Other"] += tvl
        chain_tvl = chains_now.get({"Optimism": "OP Mainnet"}.get(chain, chain))
        end_use = sum(v for k, v in cats.items() if k in END_USE)
        layer = sum(v for k, v in cats.items() if k in LAYER)
        cex = cats.get("CEX", 0.0)
        curator = cats.get("Risk Curators", 0.0) + cats.get("Onchain Capital Allocator", 0.0)
        row = {
            "date": TODAY, "chain": chain, "chain_tvl_usd": chain_tvl,
            "protocol_sum_usd": total,
            "layering_multiple": total / chain_tvl if chain_tvl else None,
            "n_protocols_gt_1m": sum(1 for r in rows if r[0] > 1e6),
            "top1_share_of_protocol_sum": rows[0][0] / total if rows else None,
            "top3_share_of_protocol_sum": sum(r[0] for r in rows[:3]) / total if rows else None,
            "top1_name": rows[0][1] if rows else None,
            "dex_share": cats.get("Dexs", 0) / total,
            "cex_share": cex / total,
            "curator_allocator_share": curator / total,
            "lending_share": cats.get("Lending", 0) / total,
            "end_use_usd": end_use, "end_use_share": end_use / total,
            "layer_usd": layer, "layer_share": layer / total,
            # DefiLlama chain TVL appears to exclude CEX-category TVL
            # (CEX sum exceeds chain TVL on Ethereum/OP/Arbitrum), so
            # ex-CEX is only meaningful where 0 < cex < chain_tvl.
            "chain_tvl_ex_cex_usd": (chain_tvl - cex if chain_tvl and 0 < cex < chain_tvl else None),
            "stablecoin_supply_usd": stables.get({"Optimism": "OP Mainnet"}.get(chain, chain)),
            "stablecoin_to_chain_tvl": None,
        }
        for cat in CATEGORIES + ["Other"]:
            row[f"cat_{cat}"] = cats.get(cat, 0.0)
        if row["stablecoin_supply_usd"] and chain_tvl:
            row["stablecoin_to_chain_tvl"] = row["stablecoin_supply_usd"] / chain_tvl
        snap_rows.append(row)
        summary[chain] = row
        top_slugs[chain] = [(r[2], r[1], r[3]) for r in rows if r[0] > 10e6][:15]
        print(f"{chain}: chain ${chain_tvl/1e9:.2f}B sum ${total/1e9:.2f}B "
              f"x{row['layering_multiple']:.2f} dex {row['dex_share']:.0%} "
              f"cex {row['cex_share']:.0%} curator {row['curator_allocator_share']:.0%} "
              f"enduse {row['end_use_share']:.0%}")

    with open(os.path.join(HERE, "tvl_quality_snapshot.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(snap_rows[0].keys()))
        w.writeheader(); w.writerows(snap_rows)

    # ---- utilization + protocol history (top protocols per chain) ---------
    util_rows, hist = [], defaultdict(dict)  # (chain,date) -> cat sums
    seen_slugs = {}
    for chain in CHAINS:
        for slug, name, cat in top_slugs[chain]:
            if slug not in seen_slugs:
                try:
                    seen_slugs[slug] = get(f"https://api.llama.fi/protocol/{slug}",
                                           f"protocol_{slug}.json")
                except Exception as e:
                    print("protocol fetch failed", slug, e)
                    seen_slugs[slug] = None
            d = seen_slugs[slug]
            if not d:
                continue
            ct = d.get("currentChainTvls") or {}
            supplied, borrowed = ct.get(chain), ct.get(f"{chain}-borrowed")
            if supplied and borrowed is not None:
                util_rows.append({
                    "date": TODAY, "chain": chain, "venue": name, "slug": slug,
                    "supplied_usd": supplied, "borrowed_usd": borrowed,
                    "utilization": borrowed / supplied if supplied else None})
            # history: weekly sampling of this protocol's chain TVL
            series = ((d.get("chainTvls") or {}).get(chain) or {}).get("tvl") or []
            by_day = {}
            for pt in series:
                dd = day(pt["date"])
                if dd < TODAY:  # complete days only
                    by_day[dd] = pt["totalLiquidityUSD"]
            for dd, v in by_day.items():
                key = (chain, dd)
                hist[key].setdefault("cats", defaultdict(float))
                hist[key]["cats"][cat if cat in CATEGORIES else "Other"] += v
                hist[key]["protocol_sum_top"] = hist[key].get("protocol_sum_top", 0) + v

    with open(os.path.join(HERE, "tvl_utilization.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(util_rows[0].keys()))
        w.writeheader(); w.writerows(util_rows)
    for r in util_rows:
        print(f"util {r['chain']} {r['venue']}: {r['utilization']:.0%} "
              f"(${r['borrowed_usd']/1e6:.0f}M/${r['supplied_usd']/1e6:.0f}M)")

    # ---- chain TVL history + weekly decomposition --------------------------
    hist_rows = []
    for chain in CHAINS:
        try:
            series = get(f"https://api.llama.fi/v2/historicalChainTvl/{chain.replace(' ', '%20')}",
                         f"histchain_{chain}.json")
        except Exception as e:
            print("hist chain failed", chain, e); series = []
        chain_by_day = {day(p["date"]): p["tvl"] for p in series if day(p["date"]) < TODAY}
        dates = sorted(d for (c, d) in hist if c == chain)
        for dd in dates:
            if dd < "2026-08-01":
                continue
            h = hist[(chain, dd)]
            tot = h["protocol_sum_top"]
            cats = h["cats"]
            hist_rows.append({
                "date": dd, "chain": chain,
                "chain_tvl_usd": chain_by_day.get(dd),
                "protocol_sum_top_usd": tot,
                "layering_multiple_top": (tot / chain_by_day[dd]
                                          if chain_by_day.get(dd) else None),
                "curator_allocator_share_top": (cats.get("Risk Curators", 0)
                    + cats.get("Onchain Capital Allocator", 0)) / tot if tot else None,
                "cex_share_top": cats.get("CEX", 0) / tot if tot else None,
                "dex_share_top": cats.get("Dexs", 0) / tot if tot else None,
                "lending_share_top": cats.get("Lending", 0) / tot if tot else None,
            })
    hist_rows.sort(key=lambda r: (r["chain"], r["date"]))
    with open(os.path.join(HERE, "tvl_quality_history.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(hist_rows[0].keys()))
        w.writeheader(); w.writerows(hist_rows)

    # weekly prints for young chains + Base
    for chain in YOUNG + ["Base"]:
        rows = [r for r in hist_rows if r["chain"] == chain and r['chain_tvl_usd'] and r['chain_tvl_usd'] > 1e6 and r['date'] >= '2026-09-01']
        print(f"\n{chain} weekly (top-protocol decomposition):")
        for r in rows[::7][-16:]:
            if not r['chain_tvl_usd']:
                continue
            print(f"  {r['date']} chain ${r['chain_tvl_usd']/1e6:7.0f}M "
                  f"x{r['layering_multiple_top']:.2f} curator {r['curator_allocator_share_top']:.0%} "
                  f"cex {r['cex_share_top']:.0%} dex {r['dex_share_top']:.0%} "
                  f"lend {r['lending_share_top']:.0%}")

    with open(os.path.join(HERE, "tvl_quality_summary.json"), "w") as f:
        json.dump({"date": TODAY, "snapshot": summary, "utilization": util_rows},
                  f, indent=1, default=str)
    print("\nwrote tvl_quality_snapshot.csv, tvl_quality_history.csv, "
          "tvl_utilization.csv, tvl_quality_summary.json")




def dex_block():
    """DEX TVL history per chain from Dexs-category protocols (>$1M now,
    cap 25/chain), DEX share of end-use TVL, turnover = DEX volume /
    DEX TVL (volume from chain_panel.csv). Caveat: LP TVL can be
    incentive-inflated; DEX TVL is not risk-free of parking either."""
    protocols = get("https://api.llama.fi/protocols", "protocols.json")
    panel = {}
    with open(os.path.join(HERE, "chain_panel.csv")) as f:
        for r in csv.DictReader(f):
            panel[(r["chain"], r["date"])] = r
    hist_rows = {}
    with open(os.path.join(HERE, "tvl_quality_history.csv")) as f:
        for r in csv.DictReader(f):
            hist_rows[(r["chain"], r["date"])] = r
    out = []
    for chain in CHAINS:
        dexes = []
        for p in protocols:
            if p.get("category") != "Dexs":
                continue
            tvl = (p.get("chainTvls") or {}).get(chain)
            if tvl and tvl > 1e6:
                dexes.append((tvl, p["slug"], p["name"]))
        dexes.sort(reverse=True)
        by_day = defaultdict(float)
        for _, slug, _ in dexes[:25]:
            try:
                d = get(f"https://api.llama.fi/protocol/{slug}",
                        f"protocol_{slug}.json")
            except Exception as e:
                print("dex fetch failed", slug, e); continue
            series = ((d.get("chainTvls") or {}).get(chain) or {}).get("tvl") or []
            tmp = {}
            for pt in series:
                dd = day(pt["date"])
                if dd < TODAY:
                    tmp[dd] = pt["totalLiquidityUSD"]
            for dd, v in tmp.items():
                by_day[dd] += v
        for dd in sorted(by_day):
            if dd < "2026-08-01":
                continue
            dex_tvl = by_day[dd]
            pr = panel.get(({"Robinhood Chain": "Robinhood"}.get(chain, chain), dd)) or {}
            vol = float(pr["dex_volume_usd"]) if pr.get("dex_volume_usd") else None
            hr = hist_rows.get((chain, dd)) or {}
            end_use = None
            if hr.get("protocol_sum_top_usd"):
                tot = float(hr["protocol_sum_top_usd"])
                end_use = tot * (float(hr["lending_share_top"] or 0)
                                 + float(hr["dex_share_top"] or 0))
            out.append({
                "date": dd, "chain": chain, "dex_tvl_usd": dex_tvl,
                "n_dex_protocols": len(dexes[:25]),
                "dex_share_of_end_use": dex_tvl / end_use if end_use else None,
                "dex_volume_usd": vol,
                "turnover_vol_over_dex_tvl": vol / dex_tvl if vol and dex_tvl else None,
                "chain_tvl_usd": float(pr["tvl_usd"]) if pr.get("tvl_usd") else None,
                "fees_usd": float(pr["fees_usd"]) if pr.get("fees_usd") else None,
            })
        recent = [r for r in out if r["chain"] == chain][-7:]
        if recent:
            tv = [r["turnover_vol_over_dex_tvl"] for r in recent
                  if r["turnover_vol_over_dex_tvl"]]
            print(f"DEX {chain}: TVL ${recent[-1]['dex_tvl_usd']/1e6:.0f}M "
                  f"share-enduse {recent[-1]['dex_share_of_end_use']} "
                  f"turnover7d {sorted(tv)[len(tv)//2]:.2f}x/day" if tv else chain)
    with open(os.path.join(HERE, "dex_tvl_daily.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    print("wrote dex_tvl_daily.csv", len(out), "rows")


if __name__ == "__main__":
    main()
    dex_block()
