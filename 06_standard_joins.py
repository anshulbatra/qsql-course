"""
06 — QSQL: Standard Joins (lj, ij, uj, pj)
============================================
KDB+ has a rich join vocabulary.  The "standard" joins operate on
keyed tables and are the QSQL equivalents of SQL left/inner/union joins.

Join syntax:  table1 JOIN_KEYWORD table2
  - table1 (left)  = plain (unkeyed) table
  - table2 (right) = KEYED table (the key columns are the join keys)

Joins covered here:
  lj  — left join        (keep all left rows)
  ij  — inner join       (keep only matching rows)
  uj  — union join       (all rows from both, schema union)
  pj  — plus join        (add/accumulate numeric values)

Run: uv run python 06_standard_joins.py
"""

from _kx_utils import kx, q, section, LICENSED


# ── Reference tables ─────────────────────────────────────────────
q("""
/ left side: trade with sym column (unkeyed)
trade:([]
    sym:   `AAPL`AAPL`GOOGL`MSFT`TSLA;
    price: 150.1 151.3 2800.5 290.2 220.0;
    size:  100 200 50 300 75
)

/ right side: instrument metadata (keyed on sym)
meta: ([sym: `AAPL`GOOGL`MSFT`AMZN]
    sector:   `Tech`Tech`Tech`Tech;
    currency: `USD`USD`USD`USD;
    lotsize:  100 1 100 1
)

/ another right side: daily close prices (keyed on sym)
close: ([sym: `AAPL`GOOGL`MSFT]
    close_px: 152.0 2810.0 292.0
)
""")


# ══════════════════════════════════════════════════════════════════
# 1. lj — LEFT JOIN
# ══════════════════════════════════════════════════════════════════
section("1. lj — left join")

result = q("trade lj meta")
print(result)
# All rows from trade are kept.
# Matching rows from meta are joined by key (sym).
# Non-matching rows (TSLA has no metadata) get nulls for right columns.
# AMZN is in meta but not in trade — it does NOT appear in the result.

print("\nNote: TSLA has nulls for sector/currency/lotsize (no match in meta)")
print("Note: AMZN (only in meta) does NOT appear")


# ══════════════════════════════════════════════════════════════════
# 2. ij — INNER JOIN
# ══════════════════════════════════════════════════════════════════
section("2. ij — inner join")

result = q("trade ij meta")
print(result)
# Only rows with a matching key in BOTH tables are kept.
# TSLA (no meta) is dropped.
# AMZN (no trade) is dropped.
print("\nNote: TSLA row dropped (no match in meta)")


# ══════════════════════════════════════════════════════════════════
# 3. uj — UNION JOIN
# ══════════════════════════════════════════════════════════════════
section("3. uj — union join (stacks both tables)")

q("""
trade2:([]
    sym:   `AMZN`NFLX;
    price: 180.0 450.0;
    size:  60 40
)
""")

result = q("trade uj trade2")
print(result)
# uj stacks two tables: all rows from both.
# Columns present in one but not the other are filled with nulls.
# Both tables must be UNKEYED for uj.
# This is the QSQL equivalent of SQL UNION ALL (no deduplication).

q("""
extra:([] sym: `AMZN`NFLX; price: 180.0 450.0; size: 60 40; exchange: `NASDAQ`NASDAQ)
""")
result = q("trade uj extra")
print("\nUnion join where extra has an 'exchange' column trade doesn't:")
print(result)
# trade rows get null for exchange; extra rows get the exchange value


# ══════════════════════════════════════════════════════════════════
# 4. pj — PLUS JOIN (accumulate numeric values)
# ══════════════════════════════════════════════════════════════════
section("4. pj — plus join")

q("""
/ base positions (keyed on sym)
positions: ([sym: `AAPL`GOOGL`MSFT]
    qty:  100 20 300;
    cost: 15010.0 140025.0 87060.0
)

/ today's fills (keyed on sym)
fills: ([sym: `AAPL`MSFT`TSLA]
    qty:  50 -100 75;
    cost: 7600.0 -29000.0 16500.0
)
""")

result = q("positions pj fills")
print(result)
# pj adds numeric columns from the right table to matching rows in the left.
# AAPL:  qty 100+50=150,   cost 15010+7600=22610
# MSFT:  qty 300-100=200,  cost 87060-29000=58060
# TSLA not in positions → pj does NOT add new rows (unlike uj)
# GOOGL not in fills   → keeps original position values unchanged
print("\nNote: TSLA (only in fills) is NOT added — pj only updates existing keys")


# ══════════════════════════════════════════════════════════════════
# 5. SELF-JOIN PATTERN
# ══════════════════════════════════════════════════════════════════
section("5. self-join pattern — join a table to an aggregated version of itself")

result = q("""
    trade lj `sym xkey select avgpx: avg price by sym from trade
""")
print(result)
# Step 1: compute average price per sym (keyed table, key=sym)
# Step 2: lj it back to trade to add avgpx as a new column per row
# This is the QSQL equivalent of SQL window AVG OVER (PARTITION BY sym)


# ══════════════════════════════════════════════════════════════════
# 6. KEYING / UNKEYING TABLES
# ══════════════════════════════════════════════════════════════════
section("6. keying tables — xkey")

result = q("`sym xkey trade")
print("trade keyed on sym:")
print(result)
# `n xkey table` sets the first n columns as keys (if n is an integer)
# `col xkey table` sets the named column as the key
# `0! table` strips all keys → plain table

plain = q("0! `sym xkey trade")
print("\nBack to unkeyed with 0!:")
print(plain)


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  Join     | Left rows kept? | Right rows kept? | Notes
  ─────────|─────────────────|──────────────────|──────────────────────────
  lj       | ALL             | matching only    | nulls for no-match cols
  ij       | matching only   | matching only    | drops non-matching rows
  uj       | ALL             | ALL              | stacks; nulls for schema gaps
  pj       | ALL             | matching only    | ADDS numeric values (+=)

  • Right table MUST be keyed (except uj where both are unkeyed).
  • Key column names in the right table must match column names in left.
  • `sym xkey table` to key by sym; `0! table` to unkey.
  • Self-join pattern: lj an aggregated sub-query to add per-group stats.
  • For time-series joins (prev tick, within window) → use aj/wj (lesson 07).
""")
