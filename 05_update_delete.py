"""
05 — QSQL: UPDATE and DELETE
==============================
UPDATE modifies column values (or adds new columns) in a table.
DELETE removes rows or columns.

IMPORTANT: In q, `update` and `delete` on in-memory tables return a
NEW table by default — the original is NOT modified unless you reassign
(`:` operator on a global variable, or use in-place forms).

Run: uv run python 05_update_delete.py
"""

from _kx_utils import kx, q, section, LICENSED

def reset():
    q("""
    trade:([]
        sym:   `AAPL`AAPL`GOOGL`GOOGL`MSFT`MSFT`AAPL;
        price: 150.1 151.3 2800.5 2805.0 290.2 291.5 152.0;
        size:  100 200 50 75 300 150 250;
        side:  `buy`sell`buy`buy`sell`buy`sell;
        fee:   0.0 0.0 0.0 0.0 0.0 0.0 0.0
    )
    """)

reset()


# ══════════════════════════════════════════════════════════════════
# UPDATE — BASICS
# ══════════════════════════════════════════════════════════════════
section("1. update — modify an existing column")

result = q("update price: price * 1.1 from trade")
print("10% price increase (new table, original unchanged):")
print(result)
print("\nOriginal trade still unchanged:")
print(q("trade"))


section("2. update with WHERE — conditional update")

result = q("update price: price * 0.99 from trade where sym = `AAPL")
print("1% discount on AAPL rows:")
print(result)
# Only the rows matching the where clause are changed.
# Other rows are left as-is.


section("3. update — add a new column")

result = q("update notional: price * size from trade")
print("New notional column added:")
print(result)
# If the column doesn't exist, update ADDS it.
# The original trade table still lacks notional.


section("4. update — replace a column with a constant")

result = q("update fee: 0.01 from trade")
print("Set fee to 0.01 for all rows:")
print(result)
# Scalar on the right is broadcast across all rows.


section("5. update — multiple columns at once")

result = q("update fee: 0.005, notional: price * size from trade")
print("Multiple column updates in one statement:")
print(result)


section("6. IN-PLACE update — modify the global variable")

q("update fee: price * 0.001 from `trade")
# Passing the table NAME as a SYMBOL (backtick `trade) modifies it in place.
print("After in-place update (fee = price * 0.001):")
print(q("trade"))
# This is the key distinction:
#   update … from trade    → returns new table, original unchanged
#   update … from `trade   → modifies trade in place, returns `trade symbol


section("7. update with functional form of expression")

result = q("update upper_sym: upper string sym from trade")
print("Upper-case sym added:")
print(result)


# ══════════════════════════════════════════════════════════════════
# DELETE — ROWS
# ══════════════════════════════════════════════════════════════════
reset()
section("8. delete rows — with WHERE clause")

result = q("delete from trade where sym = `GOOGL")
print("After deleting GOOGL rows (new table):")
print(result)
print("\nOriginal trade unchanged:")
print(q("count trade"), "rows")

section("9. delete rows IN PLACE")

q("delete from `trade where sym = `MSFT")
print("After in-place delete of MSFT (trade now has", q("count trade").py() if LICENSED else "?", "rows):")
print(q("trade"))


# ══════════════════════════════════════════════════════════════════
# DELETE — COLUMNS
# ══════════════════════════════════════════════════════════════════
reset()
section("10. delete columns — named in the select position")

result = q("delete fee from trade")
print("Removed fee column:")
print(result)
# To delete a column, name it like a select column (no `from` + where).
# Syntax: delete col1, col2 from table

result = q("delete fee, side from trade")
print("\nRemoved fee and side columns:")
print(result)


section("11. delete column IN PLACE")

q("delete side from `trade")
print("trade after in-place column drop:")
print(q("trade"))


# ══════════════════════════════════════════════════════════════════
# SUMMARY OF FORM
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  UPDATE forms:
    update col: expr from table              → new table returned
    update col: expr from table where cond   → conditional, new table
    update col: expr from `tableName         → IN-PLACE (uses symbol)

  DELETE forms:
    delete from table where cond             → remove rows, new table
    delete from `tableName where cond        → remove rows IN-PLACE
    delete col1, col2 from table             → remove columns, new table
    delete col1 from `tableName              → remove column IN-PLACE

  Key rules:
  • Passing a SYMBOL (`name) is the in-place modifier for both update & delete.
  • `update` can ADD columns — if the name doesn't exist it is created.
  • Scalar RHS is broadcast to all (matching) rows.
  • Multiple columns in one statement: comma-separated assignments.
  • On partitioned/splayed on-disk tables, use `.Q.en` and column-level
    writes — in-memory update/delete do not apply to on-disk tables.
""")
