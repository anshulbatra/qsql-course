# qsql Course

A hands-on course in **qsql** — the SQL-like query language built into KDB+/q.
Targeted at analytics and reporting roles that work with KDB+ time-series data.

Each lesson is a self-contained Python script using **pykx** to run q code.
Without a q license the scripts display every query so you can study the syntax;
with a license they execute live and print real results.

---

## Prerequisites

```bash
# Install dependencies (uses uv)
cd /Users/anshulbatra/Projects/learning/qsql-course
uv sync
```

> **No q license?**  
> Scripts run in study mode — every q query is printed but not executed.  
> To run live, get a free license:
> - **Online REPL**: [code.kx.com](https://code.kx.com/q/learn/startingkdbplus/sandbox/)
> - **Personal Edition**: [kx.com/kdb-personal-edition](https://kx.com/kdb-personal-edition/)

---

## Running the lessons

```bash
# Run a single lesson
uv run python 01_select_basics.py

# Run all lessons in order
for f in 0{1..9}_*.py 10_*.py; do uv run python "$f"; done
```

---

## Lesson index

| # | File | Topic | Key concepts |
|---|------|-------|-------------|
| 01 | `01_select_basics.py` | SELECT basics | Column projection, derived cols, virtual `i`, `xasc`/`xdesc`, `distinct` |
| 02 | `02_where_clause.py` | WHERE clause | Comma-AND, `in`, `within`, `null`, time ranges, `|` for OR |
| 03 | `03_by_clause.py` | BY clause | Group aggregation, keyed tables, `fby` (HAVING), `xbar` bucketing, `0!` |
| 04 | `04_exec_statement.py` | EXEC statement | `exec` vs `select`, list/dict/atom return types, `exec … by` lookup dict |
| 05 | `05_update_delete.py` | UPDATE / DELETE | Column add/modify, conditional update, in-place `` `tableName `` form |
| 06 | `06_standard_joins.py` | Standard joins | `lj`, `ij`, `uj`, `pj`, `xkey`, `0!`, self-join pattern |
| 07 | `07_asof_window_joins.py` | As-of & window joins | `aj`, `aj0`, `wj`, `wj1`, time-series lookups, VWAP in window |
| 08 | `08_functional_qsql.py` | Functional qsql | `parse`, `?[...]` / `![...]`, dynamic where/column lists, `meta`/`cols` |
| 09 | `09_timeseries_analytics.py` | Time-series analytics | OHLCV, VWAP, returns, `mavg`/`mdev`, drawdown, spread, z-score |
| 10 | `10_capstone_report.py` | Capstone report | Full EOD analytics pipeline: universe summary, movers, volume profile, outliers |

---

## Quick qsql reference

```q
/ Basic form
select [cols] by [groups] from table where [conditions]

/ Select all
select from trade

/ Derived column
select sym, notional: price * size from trade

/ Filter (comma = AND, | = OR)
select from trade where sym = `AAPL, size > 100

/ Group + aggregate
select vwap: (sum price*size)%sum size, vol: sum size by sym from trade

/ xbar — bucket by time interval
select open: first price by sym, 1 xbar time.minute from trade

/ fby — filter on group aggregate (SQL HAVING)
select from trade where size > (avg;size) fby sym

/ exec — return list, not table
exec price from trade
exec last price by sym from trade   / → sym→price dict

/ As-of join — snap last quote to each trade
aj[`sym`time; trade; quote]

/ Window join — aggregate within ±N seconds per event
wj[-00:00:05 00:00:05t+\:events`time; `sym`time; events; (ticks; (avg;`price))]
```

---

## Interview cheat-sheet

| Pattern | q syntax |
|---------|----------|
| LIMIT N | `select from t where i < N` |
| DISTINCT | `select distinct col from t` |
| ORDER BY | `` `col xasc t `` / `` `col xdesc t `` |
| GROUP BY + HAVING | `select … by … where …` + `fby` |
| Null check | `null col` / `not null col` |
| VWAP | `(sum price*size) % sum size` |
| Rolling avg | `N mavg col` |
| Cumulative sum | `sums col` |
| Running max | `maxs col` |
| Unkey result | `0! keyed_table` |
| Key a table | `` `col xkey table `` |
| Row count | `count table` |
| Add column | `update newcol: expr from t` |
| In-place update | `` update … from `t `` |
