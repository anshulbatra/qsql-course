"""
03 — QSQL: BY Clause (Grouping & Aggregation)
===============================================
The `by` clause groups rows and applies aggregation expressions in
`select`.  The result is a KEYED table (dictionary) whose keys are
the group columns and whose values are the aggregated columns.

General form:
    select [agg_cols] by [group_cols] from table [where ...]

Run: uv run python 03_by_clause.py
"""

from _kx_utils import kx, q, section, LICENSED


q("""
trade:([]
    sym:   `AAPL`AAPL`GOOGL`GOOGL`MSFT`MSFT`AAPL`GOOGL;
    date:  2024.01.02 2024.01.02 2024.01.02 2024.01.03
           2024.01.02 2024.01.03 2024.01.03 2024.01.03;
    price: 150.1 151.3 2800.5 2805.0 290.2 291.5 152.0 2810.0;
    size:  100 200 50 75 300 150 250 90;
    side:  `buy`sell`buy`buy`sell`buy`sell`sell
)
""")


# ══════════════════════════════════════════════════════════════════
# 1. SIMPLE GROUP + AGGREGATE
# ══════════════════════════════════════════════════════════════════
section("1. group by sym — count, sum, avg")

result = q("select cnt: count i, total: sum size, avgpx: avg price by sym from trade")
print(result)
# Result is a KEYED table: sym is the key column (shown on left of |)
# count i  → number of rows per group  (i = row index, always available)
# sum size → total size per group
# avg price → average price per group


# ══════════════════════════════════════════════════════════════════
# 2. MULTI-COLUMN GROUPING
# ══════════════════════════════════════════════════════════════════
section("2. group by multiple columns — sym and date")

result = q("select cnt: count i, vwap: (sum price*size) % sum size by sym, date from trade")
print(result)
# Multiple by-columns create a compound key
# vwap = volume-weighted average price: sum(price*size) / sum(size)


# ══════════════════════════════════════════════════════════════════
# 3. COMMON AGGREGATION FUNCTIONS
# ══════════════════════════════════════════════════════════════════
section("3. common aggregations")

result = q("""
    select
        cnt:   count i,
        total: sum size,
        avg_px: avg price,
        min_px: min price,
        max_px: max price,
        first_px: first price,
        last_px:  last price,
        dev_px:   dev price
    by sym from trade
""")
print(result)
# first / last → first / last value in group (ordered by original table order)
# dev  → standard deviation


# ══════════════════════════════════════════════════════════════════
# 4. BY WITHOUT AGGREGATION → LAST ROW PER GROUP
# ══════════════════════════════════════════════════════════════════
section("4. select without aggregation — last row per group")

result = q("select price, size by sym from trade")
print(result)
# When you don't aggregate, QSQL keeps the LAST row per group.
# This is a very common pattern: "latest price per symbol".
# Equivalent to: last value in the group for each unaggregated column.


# ══════════════════════════════════════════════════════════════════
# 5. UNKEYED RESULT — use `0!` to remove the key
# ══════════════════════════════════════════════════════════════════
section("5. unkey the result with 0!")

result = q("0! select cnt: count i, avgpx: avg price by sym from trade")
print(result)
# `0! table` removes all keys → returns a plain (unkeyed) table
# `n! table` sets the first n columns as the key
# This is often used before joining or writing results to disk.


# ══════════════════════════════════════════════════════════════════
# 6. fby — FILTER BY GROUP AGGREGATE
# ══════════════════════════════════════════════════════════════════
section("6. fby — SQL HAVING equivalent")

result = q("select from trade where size > (avg;size) fby sym")
print(result)
# fby syntax: (agg_fn; column) fby group_column
# This computes avg size per sym, then keeps rows where size > that group avg.
# SQL equivalent: HAVING avg(size) — but fby filters ROWS, not groups.
#
# More examples:
result = q("select from trade where price = (max;price) fby sym")
print("\nBest-price row per symbol:")
print(result)
# Keep only the row(s) with the maximum price per symbol


# ══════════════════════════════════════════════════════════════════
# 7. xbar — TIME/NUMBER BUCKETING
# ══════════════════════════════════════════════════════════════════
section("7. xbar — bucket/bin grouping")

q("""
ticks:([]
    time:  09:30:00 09:30:15 09:30:45 09:31:10 09:31:50 09:32:05t;
    price: 100.1 100.2 100.3 100.5 100.4 100.6;
    size:  100 200 150 300 250 200
)
""")

result = q("select cnt: count i, vwap: (sum price*size)%sum size by 1 xbar time.minute from ticks")
print("1-minute OHLCV buckets:")
print(result)
# `n xbar x` rounds x DOWN to nearest multiple of n.
# `time.minute` extracts the minute component from a time value.
# Combining them: 1 xbar time.minute  groups by 1-minute buckets.

result = q("select cnt: count i, vwap: (sum price*size)%sum size by 30 xbar time.second from ticks")
print("\n30-second buckets:")
print(result)

result = q("select cnt: count i by 50 xbar size from ticks")
print("\nSize bucketed by 50:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 8. SELECTING SUBSETS PER GROUP — each result column is a LIST
# ══════════════════════════════════════════════════════════════════
section("8. each result column is a list inside each group")

result = q("select prices: price by sym from trade")
print(result)
# When you select a non-aggregated column, the result is a LIST of values
# per group.  This is different from SQL which would require an aggregate.
# Useful for: collecting all prices per symbol, then applying a function.

result = q("select deltas: deltas price by sym from trade")
print("\nPrice deltas within each symbol group:")
print(result)
# deltas computes successive differences — applied per-group here


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  • by clause produces a KEYED table (key = group columns).
  • Use `0!` to strip the key if you need a plain table.
  • Without aggregation, QSQL returns the LAST value per group —
    very useful for "latest snapshot per symbol".
  • fby is the HAVING equivalent: (agg;col) fby group_col.
  • xbar bins numeric/time values — essential for OHLCV bar building.
  • count i  is the idiomatic row-count per group (i is always valid).
  • VWAP: (sum price*size) % sum size  — a standard finance pattern.
  • Each unaggregated column in a by-query holds a LIST per group cell.
""")
