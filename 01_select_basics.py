"""
01 — QSQL: SELECT Basics
=========================
QSQL is q's built-in SQL-like query language.  It looks like SQL but
evaluates right-to-left (like all q), and its clauses map directly to
efficient in-memory column operations.

General form:
    select [cols] [by grouping] from table [where conditions]

Run: uv run python 01_select_basics.py
"""

from _kx_utils import kx, q, section, LICENSED


# ── Shared sample table used throughout this file ─────────────────────────────
# A simple trade table: sym, time, price, size, side
q("""
trade:([]
    sym:  `AAPL`AAPL`GOOGL`GOOGL`MSFT`MSFT`AAPL;
    time: 09:30 09:45 09:31 09:50 09:33 09:48 10:00t;
    price: 150.1 151.3 2800.5 2805.0 290.2 291.5 152.0;
    size: 100 200 50 75 300 150 250;
    side: `buy`sell`buy`buy`sell`buy`sell
)
""")


# ══════════════════════════════════════════════════════════════════
# 1. SELECT ALL COLUMNS
# ══════════════════════════════════════════════════════════════════
section("1. select all columns")

result = q("select from trade")
print(result)
# Equivalent to SQL: SELECT * FROM trade
# In q: omitting the column list means "all columns"


# ══════════════════════════════════════════════════════════════════
# 2. SELECT SPECIFIC COLUMNS
# ══════════════════════════════════════════════════════════════════
section("2. select specific columns")

result = q("select sym, price, size from trade")
print(result)
# Column names are symbols (no quotes needed in q)
# Result is always a table (dictionary of lists)


# ══════════════════════════════════════════════════════════════════
# 3. COMPUTED (DERIVED) COLUMNS
# ══════════════════════════════════════════════════════════════════
section("3. computed columns — rename and derive")

result = q("select sym, price, notional: price * size from trade")
print(result)
# colon (:) assigns a new column name to any expression
# price*size is element-wise multiplication of two columns


# ══════════════════════════════════════════════════════════════════
# 4. RENAME EXISTING COLUMNS
# ══════════════════════════════════════════════════════════════════
section("4. rename a column")

result = q("select sym, px: price, qty: size from trade")
print(result)
# Renaming is just an alias assignment — the underlying table is unchanged


# ══════════════════════════════════════════════════════════════════
# 5. VIRTUAL COLUMN  i
# ══════════════════════════════════════════════════════════════════
section("5. virtual column i (row index)")

result = q("select i, sym, price from trade")
print(result)
# `i` is a built-in virtual column: the 0-based row index.
# It is NOT stored — it is computed on the fly.
# Very useful for slicing (see where clause lesson).


# ══════════════════════════════════════════════════════════════════
# 6. LIMIT ROWS  — using `i` as a row counter
# ══════════════════════════════════════════════════════════════════
section("6. first N rows via i < N")

result = q("select from trade where i < 3")
print(result)
# There is no LIMIT keyword in QSQL.
# Use `i < N` to get the first N rows.
# Alternatively: `3 sublist trade` outside a query context.


# ══════════════════════════════════════════════════════════════════
# 7. DISTINCT / UNIQUE VALUES
# ══════════════════════════════════════════════════════════════════
section("7. distinct values")

result = q("select distinct sym from trade")
print(result)
# `distinct` removes duplicate rows (after column projection)
# Works on the full projected result, not per-column


# ══════════════════════════════════════════════════════════════════
# 8. COLUMN ORDERING  — xasc / xdesc
# ══════════════════════════════════════════════════════════════════
section("8. sort result — xasc / xdesc")

result = q("`price xasc select sym, price from trade")
print("Ascending by price:")
print(result)

result = q("`price xdesc select sym, price from trade")
print("\nDescending by price:")
print(result)
# `col xasc table` sorts a table by col ascending
# `col xdesc table` sorts descending
# Multiple sort keys: `col1`col2 xasc table (primary col1, secondary col2)


# ══════════════════════════════════════════════════════════════════
# 9. APPLYING q FUNCTIONS IN SELECT
# ══════════════════════════════════════════════════════════════════
section("9. applying q functions in column expressions")

result = q("select sym, price, logpx: log price from trade")
print(result)
# Any monadic or dyadic q function can be used in a column expression.
# Common ones: log, exp, sqrt, abs, neg, floor, ceiling, reciprocal

result = q("select sym, uppersym: upper string sym from trade")
print("\nSymbol → uppercase string:")
print(result)
# string converts symbol to string; upper uppercases it


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  • select always returns a TABLE (even a single column is a 1-col table).
  • Use exec (lesson 04) to return a plain list or dictionary.
  • Column expressions evaluate column-at-a-time (vector operations) —
    no row-by-row looping needed.
  • `i` is the virtual row index; there is no LIMIT keyword.
  • xasc / xdesc sort after the query runs.
  • QSQL is NOT standard SQL: evaluation is right-to-left, no sub-selects
    in from, and the by clause groups before aggregation (lesson 03).
""")
