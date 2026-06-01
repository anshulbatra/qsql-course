"""
07 — QSQL: As-of Join (aj) and Window Join (wj)
=================================================
Time-series joins are KDB+'s killer feature.  They let you correlate
events at different timestamps without explicit bucketing.

aj  — as-of join: for each row in the left table, find the LAST row
       in the right table whose time is <= left row's time (per key group).
       Classic use: snap the last quote to each trade.

aj0 — like aj but uses strict < (last quote BEFORE the trade time).

wj  — window join: for each row in the left table, collect all rows in
       the right table that fall within a time window around it, and
       apply aggregation functions.

Run: uv run python 07_asof_window_joins.py
"""

from _kx_utils import kx, q, section, LICENSED


# ── Sample data ───────────────────────────────────────────────────
q("""
/ Trade table — must be sorted by time within each sym
trade:([] sym:`AAPL`AAPL`GOOGL`AAPL`GOOGL;
          time:09:30:01 09:30:05 09:30:02 09:31:00 09:31:30t;
          price:150.1 151.0 2800.5 151.5 2802.0;
          size:100 200 50 300 75)

/ Quote table — must be sorted by time, THEN keyed by sym
/ aj requires: `sym`time xasc quote  (sorted ascending by key then time)
quote:([] sym:`AAPL`AAPL`AAPL`GOOGL`GOOGL`GOOGL;
          time:09:29:58 09:30:00 09:30:55 09:29:59 09:30:01 09:31:20t;
          bid:149.9 150.0 150.8 2799.0 2800.0 2801.5;
          ask:150.1 150.2 151.0 2801.0 2801.0 2803.0)

/ IMPORTANT: both tables must be sorted by time for aj to work correctly
trade: `sym`time xasc trade
quote: `sym`time xasc quote
""")


# ══════════════════════════════════════════════════════════════════
# 1. aj — AS-OF JOIN
# ══════════════════════════════════════════════════════════════════
section("1. aj — as-of join syntax")

result = q("aj[`sym`time; trade; quote]")
print(result)
# Syntax: aj[key_columns; left_table; right_table]
# key_columns: list of join keys — the LAST key is the time column
# For each trade row, finds the LAST quote row where:
#   quote.sym = trade.sym  AND  quote.time <= trade.time
#
# AAPL trade at 09:30:01 → snaps to AAPL quote at 09:30:00 (bid=150.0)
# AAPL trade at 09:30:05 → snaps to AAPL quote at 09:30:00 (same, nothing newer yet)
# AAPL trade at 09:31:00 → snaps to AAPL quote at 09:30:55 (bid=150.8)
print("\nNote: each trade gets the bid/ask from the LAST quote at or before that time")


# ══════════════════════════════════════════════════════════════════
# 2. aj0 — STRICT LESS-THAN (excludes exact time match)
# ══════════════════════════════════════════════════════════════════
section("2. aj0 — strict as-of join (< not <=)")

result = q("aj0[`sym`time; trade; quote]")
print(result)
# aj0 uses strictly < instead of <=.
# Useful when a quote at the exact same timestamp as a trade should NOT
# be considered "prior" — e.g. if timestamps are exchange-stamped at
# the same microsecond.


# ══════════════════════════════════════════════════════════════════
# 3. NULL WHEN NO PRIOR QUOTE EXISTS
# ══════════════════════════════════════════════════════════════════
section("3. null when no prior quote exists")

q("""
early_trade:([] sym:`AAPL; time:enlist 09:25:00t; price:enlist 149.0; size:enlist 10)
""")
result = q("aj[`sym`time; early_trade; quote]")
print(result)
# AAPL had no quote before 09:25:00 → bid/ask are null (0n)
# aj never fabricates values; missing lookups produce nulls.


# ══════════════════════════════════════════════════════════════════
# 4. aj WITH ADDITIONAL SELECT COLUMNS
# ══════════════════════════════════════════════════════════════════
section("4. combining aj with select to control output columns")

result = q("""
    select sym, time, price, size, bid, ask,
           spread: ask - bid
    from aj[`sym`time; trade; quote]
""")
print(result)
# aj returns all columns from both tables.
# Wrap in select to pick and compute only what you need.


# ══════════════════════════════════════════════════════════════════
# 5. wj — WINDOW JOIN
# ══════════════════════════════════════════════════════════════════
section("5. wj — window join syntax")

# wj syntax: wj[windows; keys; left_table; (right_table; (agg1;col1); ...)]
# windows: a pair of offset lists (negative = before, positive = after)
#          relative to the time in each left-table row

result = q("""
    wj[-00:00:05 00:00:00t+\:trade`time;
       `sym`time;
       trade;
       (quote; (avg;`bid); (avg;`ask))]
""")
print("Window: 5 seconds before each trade (avg bid/ask in that window):")
print(result)
# For each trade, collect all quotes in [time-5s, time] per sym.
# Apply avg to bid and avg to ask across those quotes.
# Result columns are named avg_bid and avg_ask.


section("5b. wj with a symmetric window (±5 seconds)")

result = q("""
    wj[-00:00:05 00:00:05t+\:trade`time;
       `sym`time;
       trade;
       (quote; (min;`bid); (max;`ask); (count;`bid))]
""")
print("Window: ±5 seconds around each trade:")
print(result)
# count;`bid counts how many quotes fell in the window


section("5c. wj1 — uses only valid (non-null) windows (stricter boundary)")

result = q("""
    wj1[-00:00:05 00:00:00t+\:trade`time;
        `sym`time;
        trade;
        (quote; (last;`bid); (last;`ask))]
""")
print("wj1 result — last bid/ask in 5-second pre-window:")
print(result)
# wj1 is a stricter version: it uses step-function interpolation
# and is slightly faster for large datasets.


# ══════════════════════════════════════════════════════════════════
# 6. PRACTICAL PATTERN — VWAP in a window
# ══════════════════════════════════════════════════════════════════
section("6. practical: compute VWAP in a 10-second window around each trade")

q("""
ticks:([] sym:`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL;
          time:09:30:00 09:30:02 09:30:04 09:30:06 09:30:08 09:30:10t;
          price:100.0 100.1 100.2 100.3 100.4 100.5;
          qty:  100 200 150 300 250 200)

events:([] sym:`AAPL`AAPL; time:09:30:05 09:30:10t; event:`trade`trade)
events: `sym`time xasc events
ticks:  `sym`time xasc ticks
""")

result = q("""
    wj[-00:00:05 00:00:05t+\:events`time;
       `sym`time;
       events;
       (ticks; ({(sum x*y)%sum y};`price;`qty))]
""")
print("10-second window VWAP:")
print(result)
# Custom aggregation: use a lambda {(sum x*y)%sum y} for VWAP
# x and y are the collected price and qty lists within the window


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  aj[keys; left; right]:
    • Right table must be sorted by keys (xasc) — unsorted gives WRONG results.
    • Finds the LAST right row with time <= left row's time per key group.
    • Returns nulls when no prior right row exists.
    • aj0 uses strict < (excludes exact time match).
    • Classic use: snap last quote to each trade.

  wj[windows; keys; left; (right; (agg;col)...)]:
    • windows = pair of time-offset vectors, one per left row.
    • Build with: low_offset high_offset t+\\:left`time
    • Collects all right rows within [low, high] per left row per key.
    • Applies aggregation (avg, sum, count, min, max, or custom lambda).
    • wj1 is slightly faster / stricter about boundary conditions.

  Both require SORTED inputs — always `sym`time xasc your tables.
  Forgetting to sort is the #1 source of wrong results with aj/wj.
""")
