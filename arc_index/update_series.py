"""Refresh data/arc_index.json with the daily composite history.

Run by the daily GitHub Action (02:30 UTC, after the UTC day closes and
DefiLlama backfill has had time to settle). Complete UTC days only.
"""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from arc_index.index import build_history, fetch_series

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "arc_index.json")


def main():
    history = build_history(fetch_series())
    payload = {"series": "Arc Health Index (0-100, complete UTC days)",
               "source": "DefiLlama public API",
               "points": history}
    with open(OUT, "w") as f:
        json.dump(payload, f, indent=1)
    print(f"wrote {len(history)} points, latest {history[-1]}")


if __name__ == "__main__":
    main()
