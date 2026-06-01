"""
04 — QSQL: EXEC Statement
==========================
`exec` is like `select` but returns simpler data structures instead
of a table:

  • Single column   → plain LIST
  • Multiple columns → DICTIONARY  {col_name → list}
  • With by clause  → DICTIONARY  {key → value} (keyed lookup)

This makes `exec` ideal for extracting values you want to use in
further q expressions — e.g. building a lookup dict, feeding a filter,
or extracting a single vector for math.

Run: uv run python 04_exec_statement.py
"""

from _kx_utils import kx, q, section, LICENSED


q("""
trade:([]
    sym:   `AAPL`AAPL`GOOGL`GOOGL`MSFT`MSFT`AAPL;
    date:  2024.01.02 2024.01.02 2024.01.02 2024.01.03
           2024.01.02 2024.01.03 2024.01.03;
    price: 150.1 151.3 2800.5 2805.0 290.2 291.5 152.0;
    size:  100 200 50 75 300 150 250;
    side:  `buy`sell`buy`buy`sell`buy`sell
)
""")


# ══════════════════════════════════════════════════════════════════
# 1. SINGLE COLUMN → LIST
# ══════════════════════════════════════════════════════════════════
section("1. exec single column — returns a plain list")

result = q("exec price from trade")
print("type:", type(result))
print("value:", result)
# Returns a float vector, NOT a single-column table.
# `select price from trade` would return a table.

section("1b. compare with select")
sel = q("select price from trade")
exc = q("exec price from trade")
print("select result type:", type(sel))   # pykx.Table
print("exec   result type:", type(exc))   # pykx.FloatVector (list)


# ══════════════════════════════════════════════════════════════════
# 2. MULTIPLE COLUMNS → DICTIONARY
# ══════════════════════════════════════════════════════════════════
section("2. exec multiple columns — returns a dictionary")

result = q("exec sym, price from trade")
print("type:", type(result))
print(result)
# Returns a dictionary: {`sym: [...], `price: [...]}
# Equivalent to a column dict, not a table.


# ══════════════════════════════════════════════════════════════════
# 3. SINGLE ROW — ATOM VS LIST
# ══════════════════════════════════════════════════════════════════
section("3. exec on a single-row filter — returns an atom")

result = q("exec first price from trade where sym = `AAPL")
print("First AAPL price (atom):", result)
# When exec produces a single element, it returns an ATOM (scalar).
# Useful for feeding a value into another expression.

price_threshold = q("exec first price from trade where sym = `AAPL")
if LICENSED:
    result = q("select from trade where price > {0}".format(float(price_threshold)))
    print("\nTrades with price > first AAPL price:")
    print(result)


# ══════════════════════════════════════════════════════════════════
# 4. exec WITH by — RETURNS KEY→VALUE DICTIONARY
# ══════════════════════════════════════════════════════════════════
section("4. exec with by — builds a lookup dictionary")

result = q("exec last price by sym from trade")
print("type:", type(result))
print(result)
# Returns a dictionary: sym → last price
# This is the canonical way to build a fast O(1) lookup map in q.

# Real-world usage: look up latest price for a symbol
q("latestpx: exec last price by sym from trade")
result = q("latestpx `AAPL")
print("\nLatest AAPL price from dict:", result)
result = q("latestpx `GOOGL`MSFT")
print("Latest GOOGL and MSFT prices:", result)


# ══════════════════════════════════════════════════════════════════
# 5. exec WITH AGGREGATION
# ══════════════════════════════════════════════════════════════════
section("5. exec with aggregation — single scalar result")

result = q("exec sum size from trade")
print("Total size (atom):", result)

result = q("exec avg price from trade where sym = `AAPL")
print("Average AAPL price:", result)
# Useful for computing a quick scalar summary to use in logic


# ══════════════════════════════════════════════════════════════════
# 6. exec MULTI-COL WITH by → DICT OF DICTS / COL DICT
# ══════════════════════════════════════════════════════════════════
section("6. exec multiple agg cols with by")

result = q("exec avgpx: avg price, totvol: sum size by sym from trade")
print(result)
# Returns a dictionary where each key is a sym and each value is a
# dictionary of {avgpx: ..., totvol: ...}
# This is equivalent to the keyed table from `select … by`, but as
# a nested dict rather than a table structure.


# ══════════════════════════════════════════════════════════════════
# 7. PRACTICAL PATTERN — build filter list from exec
# ══════════════════════════════════════════════════════════════════
section("7. practical: use exec to build a filter list")

# Get all syms that traded more than 200 total size
heavy_syms = q("exec sym from (select total: sum size by sym from trade) where total > 200")
print("Heavy-volume syms:", heavy_syms)

# Or do it purely in q:
result = q("""
    select from trade
    where sym in exec sym from (select total: sum size by sym from trade) where total > 200
""")
print("\nTrades for heavy-volume syms:")
print(result)


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  • exec vs select:
      select col → 1-column TABLE
      exec   col → plain LIST (or atom if single-element)

  • exec with multiple cols → DICTIONARY (col_name → list)
  • exec … by col          → DICTIONARY (group_key → value)
        → canonical q pattern for O(1) symbol lookups

  • Use exec when you need the result as a vector/dict for further q math.
  • Use select when you need a table (for display, joins, writing, etc.).
  • `exec first … from …` is the idiom for extracting a single scalar.
""")
