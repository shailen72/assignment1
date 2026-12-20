#!/usr/bin/env python3
"""RSI alert check (run every 2 hours by the GitHub workflow).

Looks up the hourly, daily and weekly RSI (14) of every ticker in watchlist.txt
and reports any that have just moved INTO overbought (70 or more) or
oversold (below 35) since the last check.

State from the last check is kept in alerts/state.json.
The short alert line (if any) is written to alerts/alert.md, e.g.
"RSI: TQQQ hourly Overbought 77.2, NVDL weekly Oversold 32.7".
"""
import json
import os
import sys
import time

from rsi_app import get_rsi_data

OVERBOUGHT = 70
OVERSOLD = 35
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "alerts", "state.json")
ALERT = os.path.join(HERE, "alerts", "alert.md")


def zone(v):
    if v is None:
        return None
    if v >= OVERBOUGHT:
        return "Overbought"
    if v < OVERSOLD:
        return "Oversold"
    return "Neutral"


def main():
    with open(os.path.join(HERE, "watchlist.txt")) as f:
        tickers = [t.strip().upper() for t in f if t.strip() and not t.startswith("#")]
    try:
        with open(STATE) as f:
            old = json.load(f)
    except (OSError, ValueError):
        old = {}

    new, alerts = {}, []
    for t in tickers:
        try:
            d = get_rsi_data(t)
        except Exception as e:  # keep going if one ticker fails
            print(f"{t}: could not get data ({e})", file=sys.stderr)
            if t in old:
                new[t] = old[t]
            continue
        new[t] = {}
        for tf, info in d["timeframes"].items():
            v = info["latest"]
            z = zone(v)
            new[t][tf] = z
            was = (old.get(t) or {}).get(tf)
            # Alert only on a move INTO a zone, and not on the very first check.
            if was is not None and z in ("Overbought", "Oversold") and z != was:
                alerts.append(f"{t} {tf} {z} {v:.1f}")
        time.sleep(0.5)

    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(new, f, indent=1, sort_keys=True)

    if os.path.exists(ALERT):
        os.remove(ALERT)
    if alerts:
        with open(ALERT, "w") as f:
            f.write("RSI: " + ", ".join(alerts) + "\n")
        print("\n".join(alerts))
    else:
        print("No new signals.")


if __name__ == "__main__":
    main()
