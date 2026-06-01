"""
10 — Capstone: End-of-Day Analytics Report
============================================
This lesson simulates a real-world KDB+ analytics workflow.
You will build a multi-section end-of-day report from raw tick data,
touching every major qsql concept from the course.

Report sections produced:
  A. Universe summary     — daily volume, VWAP, price range per symbol
  B. Top movers           — symbols ranked by % price change
  C. Intraday volume profile — volume by 5-min bar (for market impact)
  D. Trade quality        — average effective spread and fill size
  E. Outlier alert        — ticks that deviated > 2σ from sym average

Run: uv run python 10_capstone_report.py
"""

from _kx_utils import kx, q, LICENSED

def section(title):
    print(f"\n{'═' * 60}")
    print(f"  {title}")
    print(f"{'═' * 60}")

def subsection(title):
    print(f"\n  ── {title}")


# ══════════════════════════════════════════════════════════════════
# SETUP — synthetic intraday data
# ══════════════════════════════════════════════════════════════════
section("SETUP — loading synthetic intraday data")

q("""
/ --- trades ---
trade:([]
    sym:   `AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL
           `MSFT`MSFT`MSFT`MSFT`MSFT`MSFT`MSFT`MSFT
           `GOOGL`GOOGL`GOOGL`GOOGL`GOOGL`GOOGL;
    time:  09:30:00 09:31:10 09:32:20 09:33:15 09:34:00
           09:35:30 09:36:45 09:37:10 09:38:50 09:39:20
           09:30:05 09:31:40 09:32:55 09:34:10 09:35:00
           09:36:20 09:37:45 09:39:00
           09:30:15 09:32:00 09:33:40 09:35:10 09:37:00 09:39:30t;
    price: 150.00 150.50 149.80 151.00 151.50
           150.90 152.00 151.70 152.50 153.00
           290.00 291.20 290.50 292.00 291.80
           292.50 291.00 293.00
           2800.0 2805.0 2798.0 2810.0 2807.0 2815.0;
    size:  100 250 150 300 200 400 350 200 150 500
           200 300 250 400 150 350 200 300
           50 75 100 60 80 90;
    side:  `buy`buy`sell`buy`sell`buy`buy`sell`buy`buy
           `buy`sell`buy`buy`sell`buy`sell`buy
           `buy`buy`sell`buy`sell`buy
)

/ --- quotes (bid/ask) ---
quote:([]
    sym:   `AAPL`AAPL`AAPL`AAPL`AAPL
           `MSFT`MSFT`MSFT`MSFT`MSFT
           `GOOGL`GOOGL`GOOGL`GOOGL`GOOGL;
    time:  09:29:58 09:32:00 09:35:00 09:37:00 09:39:00
           09:29:57 09:31:30 09:34:00 09:36:10 09:38:30
           09:29:59 09:31:50 09:34:20 09:36:40 09:39:00t;
    bid:   149.80 150.30 151.00 151.50 152.80
           289.80 291.00 291.70 292.30 292.80
           2799.0 2804.0 2797.5 2809.5 2806.0;
    ask:   150.20 150.70 151.40 151.90 153.20
           290.20 291.40 292.10 292.70 293.20
           2801.0 2806.0 2799.5 2811.5 2808.0
)

/ sort for time-series joins
trade: `sym`time xasc trade
quote: `sym`time xasc quote
""")

print("trade rows:", q("count trade").py() if LICENSED else "[no license]")
print("quote rows:", q("count quote").py() if LICENSED else "[no license]")
print("symbols:   ", q("exec distinct sym from trade").py() if LICENSED else "[no license]")


# ══════════════════════════════════════════════════════════════════
# SECTION A — UNIVERSE SUMMARY
# ══════════════════════════════════════════════════════════════════
section("SECTION A — Universe Summary")

universe = q("""
    select
        open:       first price,
        close:      last  price,
        high:       max   price,
        low:        min   price,
        volume:     sum   size,
        notional:   sum   price * size,
        vwap:       (sum price*size) % sum size,
        trade_cnt:  count i,
        avg_size:   avg   size
    by sym
    from trade
""")
print(universe)


# ══════════════════════════════════════════════════════════════════
# SECTION B — TOP MOVERS
# ══════════════════════════════════════════════════════════════════
section("SECTION B — Top Movers (by % price change)")

movers = q("""
    `chg_pct xdesc
    0! select
        open:    first price,
        close:   last  price,
        chg:     last[price] - first price,
        chg_pct: 100 * (last[price] - first price) % first price
    by sym
    from trade
""")
print(movers)


# ══════════════════════════════════════════════════════════════════
# SECTION C — INTRADAY VOLUME PROFILE
# ══════════════════════════════════════════════════════════════════
section("SECTION C — Intraday Volume Profile (5-min bars)")

# Build 5-minute OHLCV bars
bars = q("""
    select
        open:   first price,
        high:   max   price,
        low:    min   price,
        close:  last  price,
        volume: sum   size,
        vwap:   (sum price*size) % sum size,
        trades: count i
    by sym, bar: 5 xbar time.minute
    from trade
""")
print(bars)

# Volume participation: each bar's share of day volume
subsection("Volume participation per bar")
vol_part = q("""
    0!
    update vol_pct: 100 * volume % sum volume
    by sym
    from 0! bars
""")
print(vol_part)


# ══════════════════════════════════════════════════════════════════
# SECTION D — TRADE QUALITY
# ══════════════════════════════════════════════════════════════════
section("SECTION D — Trade Quality (Effective Spread & Fill Rate)")

# Snap last quote to each trade via as-of join
trade_with_quote = q("""
    aj[`sym`time; trade; quote]
""")

quality = q("""
    select
        trades:       count i,
        avg_size:     avg size,
        avg_spread:   avg ask - bid,
        avg_eff_sprd: avg 2 * abs[price - (bid+ask)%2],
        avg_mid:      avg (bid+ask)%2,
        buy_vol:      sum $[side=`buy;  size; 0],
        sell_vol:     sum $[side=`sell; size; 0]
    by sym
    from trade_with_quote
    where not null bid
""")
print(quality)

subsection("Buy/Sell imbalance")
imbalance = q("""
    0! select
        buy_vol:  sum $[side=`buy;  size; 0],
        sell_vol: sum $[side=`sell; size; 0],
        imbalance: (sum $[side=`buy; size; 0]) - sum $[side=`sell; size; 0],
        imb_pct:  100 * ((sum $[side=`buy; size; 0]) - sum $[side=`sell; size; 0])
                      % sum size
    by sym
    from trade
""")
print(imbalance)


# ══════════════════════════════════════════════════════════════════
# SECTION E — OUTLIER ALERT
# ══════════════════════════════════════════════════════════════════
section("SECTION E — Outlier Alert (ticks > 2σ from sym mean)")

outliers = q("""
    select sym, time, price, size, side, zscore
    from (
        update zscore: (price - avg price) % dev price
        by sym
        from trade
    )
    where abs[zscore] > 1.5
""")

if LICENSED and q("count", outliers).py() > 0:
    print("Outlier trades detected:")
    print(outliers)
elif LICENSED:
    print("No outliers detected above 1.5σ threshold.")


# ══════════════════════════════════════════════════════════════════
# SECTION F — ROLLING INTRADAY VWAP RIBBON
# ══════════════════════════════════════════════════════════════════
section("SECTION F — Rolling Intraday VWAP (cumulative, per sym)")

# Cumulative VWAP up to each tick: ideal for intraday charts
cum_vwap = q("""
    select sym, time, price, size,
           cum_vol:  sums size,
           cum_notl: sums price * size,
           cvwap:    (sums price*size) % sums size
    from trade
    where sym = `AAPL
""")
print("Cumulative VWAP ribbon for AAPL:")
print(cum_vwap)


# ══════════════════════════════════════════════════════════════════
# SECTION G — CROSS-ASSET CORRELATION SETUP
# ══════════════════════════════════════════════════════════════════
section("SECTION G — Cross-Symbol Return Correlation (setup)")

# Build per-symbol return series, then pivot for correlation
returns = q("""
    select sym, time,
           ret: (price - prev price) % prev price
    from trade
""")

# Pivot into wide format: one column per sym
aapl_ret  = q("exec ret from returns where sym=`AAPL,  not null ret")
msft_ret  = q("exec ret from returns where sym=`MSFT,  not null ret")
googl_ret = q("exec ret from returns where sym=`GOOGL, not null ret")

if LICENSED:
    print("AAPL tick returns:", aapl_ret.py())
    print("MSFT tick returns:", msft_ret.py())

    # Quick correlation (pearson) using cor built-in:
    n = min(len(aapl_ret.py()), len(msft_ret.py()))
    if n > 1:
        cor = q(
            "{x cor y}",
            q("{x[til y]}", aapl_ret, kx.LongAtom(n)),
            q("{x[til y]}", msft_ret,  kx.LongAtom(n)),
        )
        print(f"\nAAPL vs MSFT return correlation (first {n} ticks): {float(cor):.4f}")


# ══════════════════════════════════════════════════════════════════
# REPORT SUMMARY
# ══════════════════════════════════════════════════════════════════
section("REPORT COMPLETE — Summary of techniques used")
print("""
  A. Universe summary    → select + by + aggregation (sum, avg, first, last, max, min)
  B. Top movers          → computed column (chg_pct), xdesc sort, 0! unkey
  C. Volume profile      → xbar bucketing, update + by for vol_pct, 0! chaining
  D. Trade quality       → aj (as-of join), $[cond;a;b] conditional, derived cols
  E. Outlier alert       → nested select (sub-query), zscore = (x-avg)%dev
  F. Cumulative VWAP     → sums (running cumsum), per-sym via where filter
  G. Correlation setup   → exec to extract vectors, cor built-in

  Full pipeline pattern for any analytics report:
    1. Load / filter raw data        (select … where …)
    2. Enrich with reference data    (lj keyed meta table)
    3. Enrich with prior-tick data   (aj quote to trade)
    4. Aggregate                     (select … by …)
    5. Post-process / rank           (xasc/xdesc, update derived cols)
    6. Detect anomalies              (nested select + where abs[z]>N)
""")
