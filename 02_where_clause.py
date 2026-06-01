"""
02 — QSQL: WHERE Clause (Filtering)
=====================================
The where clause filters rows.  Multiple conditions are separated by
commas — NOT "AND".  Each condition is evaluated left-to-right and is
applied to the subset that survived the previous condition, making the
comma a short-circuit filter (like successive pandas boolean masks, but
more efficient because each step shrinks the working set).

Run: uv run python 02_where_clause.py
"""

from _kx_utils import kx, q, section, LICENSED


q("""
trade:([]
    sym:   `AAPL`AAPL`GOOGL`GOOGL`MSFT`MSFT`AAPL`GOOGL;
    time:  09:30 09:45 09:31 09:50 09:33 09:48 10:00 10:05t;
    price: 150.1 151.3 2800.5 2805.0 290.2 291.5 152.0 2810.0;
    size:  100 200 50 75 300 150 250 90;
    side:  `buy`sell`buy`buy`sell`buy`sell`sell
)
""")


# ══════════════════════════════════════════════════════════════════
# 1. SINGLE CONDITION
# ══════════════════════════════════════════════════════════════════
section("1. single condition — equality")

result = q("select from trade where sym = `AAPL")
print(result)
# Symbols are compared with backtick notation (no quotes)


section("1b. numeric comparison")
result = q("select from trade where price > 200.0")
print(result)


# ══════════════════════════════════════════════════════════════════
# 2. MULTIPLE CONDITIONS (comma = AND)
# ══════════════════════════════════════════════════════════════════
section("2. multiple conditions — comma acts as AND")

result = q("select from trade where sym = `AAPL, side = `buy")
print(result)
# Each comma adds another filter applied to the surviving rows.
# This is more efficient than a single compound boolean because each
# step reduces the working set before the next predicate runs.


# ══════════════════════════════════════════════════════════════════
# 3. OR — use the `in` operator or explicit boolean OR
# ══════════════════════════════════════════════════════════════════
section("3. OR conditions — in operator")

result = q("select from trade where sym in `AAPL`MSFT")
print(result)
# `in` tests membership in a list of symbols (or any type)
# Equivalent to: where sym=`AAPL or sym=`MSFT  (boolean OR with |)

section("3b. boolean OR with |")
result = q("select from trade where (sym=`AAPL) | (sym=`MSFT)")
print(result)
# | is element-wise OR on boolean vectors


# ══════════════════════════════════════════════════════════════════
# 4. NEGATION — <>  and  not in
# ══════════════════════════════════════════════════════════════════
section("4. negation — <> and not in")

result = q("select from trade where sym <> `GOOGL")
print(result)

result = q("select from trade where not sym in `GOOGL`MSFT")
print("\nnot in `GOOGL`MSFT:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 5. RANGE FILTER — between (inclusive)
# ══════════════════════════════════════════════════════════════════
section("5. range filter — within")

result = q("select from trade where price within 150 300")
print(result)
# `within` checks: low <= value <= high
# Works for any ordered type: numbers, times, dates, symbols


# ══════════════════════════════════════════════════════════════════
# 6. NULL CHECKS
# ══════════════════════════════════════════════════════════════════
section("6. null handling — null and not null")

# Add a row with a null price to demonstrate
q("trade: trade , ([] sym: enlist `IBM; time: enlist 10:10t; price: enlist 0n; size: enlist 100; side: enlist `buy)")

result = q("select from trade where null price")
print("Rows with null price:")
print(result)

result = q("select from trade where not null price")
print("\nRows with non-null price:")
print(result)
# 0n = null float, 0N = null int, 0Nd = null date, etc.
# `null x` returns a boolean vector — true where the value is null


# ══════════════════════════════════════════════════════════════════
# 7. TIME / DATE RANGE
# ══════════════════════════════════════════════════════════════════
section("7. time range filter")

result = q("select from trade where time within 09:30 09:45t")
print(result)
# Time literals: HH:MM or HH:MM:SS.mmm  with trailing `t`
# Date literals: YYYY.MM.DD  (no suffix needed)


# ══════════════════════════════════════════════════════════════════
# 8. ROW INDEX  i
# ══════════════════════════════════════════════════════════════════
section("8. row index i — first N / last N / slice")

result = q("select from trade where i < 3")
print("First 3 rows:")
print(result)

result = q("select from trade where i >= (count trade) - 3")
print("\nLast 3 rows:")
print(result)

result = q("select from trade where i in 2 3 4")
print("\nRows 2, 3, 4:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 9. APPLYING FUNCTIONS IN WHERE
# ══════════════════════════════════════════════════════════════════
section("9. function in where clause")

result = q("select from trade where (mod; size; 100) ~ 0")
print("Sizes divisible by 100 (using mod):")
# Simpler inline version:
result = q("select from trade where 0 = mod[size; 100]")
print(result)

result = q("select from trade where size > avg size")
print("\nRows where size > average size:")
print(result)
# Aggregates in the where clause reference the whole column —
# avg size is computed over all rows, then compared element-wise.


# ══════════════════════════════════════════════════════════════════
# 10. COMBINING COMMA (AND) AND | (OR)
# ══════════════════════════════════════════════════════════════════
section("10. combining AND (comma) and OR (|)")

result = q("""
    select from trade
    where sym in `AAPL`GOOGL,
          (side=`buy) | (price > 2800)
""")
print(result)
# Comma: first narrow to AAPL or GOOGL rows,
# then keep only rows that are buys OR have price > 2800


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  • Comma in where = sequential AND (each step shrinks the working set).
  • Use | for OR (element-wise boolean OR on boolean columns).
  • `in` for set membership; `not … in` for exclusion.
  • `within` for closed interval [low, high].
  • `null x` / `not null x` for missing value checks.
  • Virtual column `i` gives row index — the only way to do LIMIT/OFFSET.
  • Aggregates (avg, sum, …) in the where clause scan the full column
    once to produce a scalar, then compare element-wise — this is fine.
  • Comma short-circuits: put the most selective filter FIRST for speed.
""")
