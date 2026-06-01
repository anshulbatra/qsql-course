"""
08 — Functional qsql (Dynamic Queries)
========================================
qsql keywords (select/exec/update/delete) are syntactic sugar over
four underlying functions: ?[table;where;by;cols] for select/exec
and ![table;where;by;cols] for update/delete.

The functional form lets you build queries programmatically at runtime —
essential for parameterised reports, dynamic column lists, and generic
query builders.

Run: uv run python 08_functional_qsql.py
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
# 1. UNDERSTANDING parse — convert qsql to functional form
# ══════════════════════════════════════════════════════════════════
section("1. parse — see the functional form of any qsql query")

result = q('parse "select sym, price from trade where sym=`AAPL"')
print(result)
# parse shows you the internal functional representation.
# Use this to learn the structure before writing functional queries by hand.
# Output: (?; `trade; ...; ...; ...)

result = q('parse "select sum size by sym from trade"')
print("\nWith by clause:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 2. FUNCTIONAL SELECT — ?[table; where; by; cols]
# ══════════════════════════════════════════════════════════════════
section("2. functional select — ? operator")

# Equivalent to: select sym, price from trade where sym=`AAPL
result = q("""
    ?[trade;
      enlist (=; `sym; enlist `AAPL);
      0b;
      `sym`price ! `sym`price]
""")
print("Functional select (sym=`AAPL, cols sym+price):")
print(result)

# Arguments:
#   table  = trade
#   where  = list of conditions (each is a (function; arg; arg) triple)
#   by     = 0b (no grouping); or a dictionary for group columns
#   cols   = dictionary mapping output_col_name → expression
#            for simple passthrough: `col1`col2 ! `col1`col2


# ══════════════════════════════════════════════════════════════════
# 3. BUILDING DYNAMIC WHERE CONDITIONS
# ══════════════════════════════════════════════════════════════════
section("3. dynamic where list — the most useful pattern")

# Build where conditions from Python variables
def query_by_sym(sym_value):
    """Return trades for a given symbol — dynamically built."""
    result = q(
        "?[trade; enlist (=; `sym; enlist `{0}); 0b; (enlist `sym)!(enlist `sym)]".format(sym_value)
    )
    return result

print("AAPL trades:")
print(query_by_sym("AAPL"))
print("\nMSFT trades:")
print(query_by_sym("MSFT"))


section("3b. composing multiple conditions programmatically")

# In q: build the where list as a variable and pass it in
q("""
/ Dynamic where builder:
/ conditions is a list of (op; col; val) triples
queryTrade: {[syms; minprice]
    conds: ();
    if[count syms;   conds,: enlist (in;  `sym; enlist syms)];
    if[not null minprice; conds,: enlist (>;  `price; minprice)];
    ?[trade; conds; 0b; `sym`price`size!`sym`price`size]
}
""")

result = q("queryTrade[`AAPL`GOOGL; 151.0]")
print("AAPL or GOOGL, price > 151:")
print(result)

result = q("queryTrade[`AAPL`GOOGL`MSFT; 0n]")
print("\nAll three syms, no price filter:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 4. DYNAMIC COLUMN SELECTION
# ══════════════════════════════════════════════════════════════════
section("4. dynamic column list")

# Select only the columns passed in as a parameter
q("""
selectCols: {[tbl; cols]
    ?[tbl; (); 0b; cols ! cols]   / passthrough: col_name -> col_name
}
""")

result = q("selectCols[trade; `sym`price]")
print("Dynamic 2-col select:")
print(result)

result = q("selectCols[trade; `sym`date`size]")
print("\nDynamic 3-col select:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 5. FUNCTIONAL UPDATE — ! operator
# ══════════════════════════════════════════════════════════════════
section("5. functional update — ! operator")

# Equivalent to: update notional: price*size from trade
result = q("""
    ![trade;
      ();
      0b;
      (enlist `notional)! enlist (*; `price; `size)]
""")
print("Functional update — adds notional column:")
print(result)

# Functional conditional update:
# Equivalent to: update price: price * 0.99 from trade where sym=`AAPL
result = q("""
    ![trade;
      enlist (=; `sym; enlist `AAPL);
      0b;
      (enlist `price)! enlist (*; `price; 0.99)]
""")
print("\nFunctional conditional update — 1% discount on AAPL:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 6. COLUMN NAMES FROM METADATA
# ══════════════════════════════════════════════════════════════════
section("6. inspect table metadata — meta / cols / keys")

print("Column metadata (meta):")
print(q("meta trade"))
# meta returns: column name, type char, foreign key, attribute

print("\nColumn names (cols):")
print(q("cols trade"))

print("\nRow count (count):")
print(q("count trade"))

# Filter to only float columns dynamically
q("""
floatCols: {cols[x] where `f = exec t from meta x}
""")
float_cols = q("floatCols trade")
print("\nFloat columns only:", float_cols)

result = q("?[trade; (); 0b; floatCols[trade] ! floatCols[trade]]")
print("\nSelect only float columns:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 7. GENERIC PARAMETERISED REPORT BUILDER
# ══════════════════════════════════════════════════════════════════
section("7. practical: generic report builder function")

q("""
/ buildReport[table; filterDict; groupCols; aggDict]
/   filterDict: (col!value) pairs for equality filters  (or () for none)
/   groupCols:  symbols list of by-clause columns       (or () for none)
/   aggDict:    dict mapping output_name -> (agg_fn; col)
buildReport: {[tbl; fdict; gcols; agg]
    / Build where list from filterDict
    wconds: $[count fdict;
              {[d] {[k;v] (=; k; enlist v)}[;] .' flip (key d; value d)} fdict;
              ()];
    / Build by clause
    byclause: $[count gcols; gcols!gcols; 0b];
    / Build select clause: map (fn; col) pairs → functional parse tree
    selclause: agg;
    ?[tbl; wconds; byclause; selclause]
}
""")

# Example 1: total and average size by sym, no filter
result = q("""
    buildReport[trade;
        ()!();
        enlist `sym;
        `total`avgpx ! ((sum;`size); (avg;`price))]
""")
print("Report: total size & avg price by sym (no filter):")
print(result)

# Example 2: same report but filtered to only AAPL and GOOGL
result = q("""
    buildReport[trade;
        (enlist `date)! enlist 2024.01.02;
        enlist `sym;
        `total`avgpx ! ((sum;`size); (avg;`price))]
""")
print("\nReport: filtered to date=2024.01.02:")
print(result)


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  Functional form:
    select/exec  →  ?[table; where_list; by_dict_or_0b; col_dict]
    update/delete →  ![table; where_list; 0b; col_dict]

  • Use parse "..." to inspect the functional form of any qsql string.
  • where_list: a list of (op; col; val) triples — () means no filter.
  • by_dict: col_names ! col_exprs  — 0b means no grouping.
  • col_dict: output_name ! expression  — passthrough: `c`c!`c`c.
  • Building where conditions programmatically enables:
      - Parameterised reports (filter by sym, date, side from user input)
      - Generic query builders across multiple tables
      - Safe dynamic queries (no string concatenation / injection risk)
  • meta tbl  — inspect types; cols tbl  — column names;
    keys tbl  — key column names.
""")
