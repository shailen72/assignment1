#!/usr/bin/env python3
"""Hourly RSI alert check.

Looks up the hourly, daily and weekly RSI (14) of every ticker in watchlist.txt
and reports any that have just moved INTO overbought (70 or more) or
oversold (below 35) since the last check.

State from the last check is kept in alerts/state.json.
Alert text (if any) is written to alerts/alert.md for the workflow to send.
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

    new, alerts, table, failed = {}, [], [], []
    for t in tickers:
        try:
            d = get_rsi_data(t)
        except Exception as e:  # keep going if one ticker fails
            print(f"{t}: could not get data ({e})", file=sys.stderr)
            failed.append(t)
            if t in old:
                new[t] = old[t]
            continue
        row = [t, f"{d['price']:.2f}" if d.get("price") else "—"]
        new[t] = {}
        for tf, info in d["timeframes"].items():
            v = info["latest"]
            z = zone(v)
            new[t][tf] = z
            was = (old.get(t) or {}).get(tf)
            mark = ""
            # Alert only on a move INTO a zone, and not on the very first check.
            if was is not None and z in ("Overbought", "Oversold") and z != was:
                alerts.append(f"- **{t}** {tf} RSI is now **{z}** ({v:.1f}), was {was}")
                mark = " ⚠"
            row.append("—" if v is None else f"{v:.1f} {z}{mark}")
        table.append(row)
        time.sleep(0.5)

    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w") as f:
        json.dump(new, f, indent=1, sort_keys=True)

    if os.path.exists(ALERT):
        os.remove(ALERT)
    if alerts:
        lines = ["New RSI signals:", "", *alerts, "",
                 "| Ticker | Price | Hourly | Daily | Weekly |",
                 "|---|---|---|---|---|",
                 *["| " + " | ".join(r) + " |" for r in table], "",
                 f"Overbought = {OVERBOUGHT} or more. Oversold = below {OVERSOLD}. Not financial advice."]
        if failed:
            lines.append(f"\nCould not get data for: {', '.join(failed)}")
        with open(ALERT, "w") as f:
            f.write("\n".join(lines) + "\n")
        print("\n".join(alerts))
    else:
        print("No new signals.")


if __name__ == "__main__":
    main()
