"""
09 — Time-Series Analytics Patterns
=====================================
This lesson covers the core analytics patterns used in KDB+ reporting
for financial time-series data.  These appear constantly in real-world
analytics roles:

  • OHLCV bar building (any interval)
  • Running / rolling statistics (moving average, rolling std)
  • Returns and log-returns
  • VWAP and participation rate
  • Drawdown
  • Spread and mid-price analytics
  • Intraday session slicing

Run: uv run python 09_timeseries_analytics.py
"""

from _kx_utils import kx, q, section, LICENSED


# ── Shared tick data ──────────────────────────────────────────────
q("""
/ Realistic intraday tick data for two symbols
ticks:([]
    sym:   `AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL`AAPL
           `GOOGL`GOOGL`GOOGL`GOOGL`GOOGL`GOOGL`GOOGL`GOOGL;
    time:  09:30:00 09:30:15 09:30:45 09:31:10 09:31:50
           09:32:05 09:32:40 09:33:10 09:33:55 09:34:20
           09:30:05 09:30:30 09:31:00 09:31:35 09:32:10
           09:32:50 09:33:20 09:34:00t;
    price: 150.00 150.20 149.90 150.50 151.00
           151.30 150.80 151.50 152.00 151.80
           2800.0 2802.0 2799.0 2803.0 2805.0
           2801.0 2806.0 2808.0;
    size:  100 200 150 300 250 200 400 300 150 500
           50 75 100 60 80 90 70 120
)

quote:([]
    sym:   `AAPL`AAPL`AAPL`AAPL`AAPL
           `GOOGL`GOOGL`GOOGL`GOOGL`GOOGL;
    time:  09:29:58 09:30:30 09:31:00 09:32:00 09:33:00
           09:29:59 09:30:20 09:31:10 09:32:30 09:33:15t;
    bid:   149.90 150.10 150.40 151.10 151.40
           2799.0 2801.0 2798.5 2804.0 2805.5;
    ask:   150.10 150.30 150.60 151.30 151.60
           2801.0 2803.0 2800.5 2806.0 2807.5
)

ticks: `sym`time xasc ticks
quote: `sym`time xasc quote
""")


# ══════════════════════════════════════════════════════════════════
# 1. OHLCV BAR BUILDING
# ══════════════════════════════════════════════════════════════════
section("1. OHLCV bars — any interval using xbar")

result = q("""
    select
        open:  first price,
        high:  max   price,
        low:   min   price,
        close: last  price,
        volume: sum  size,
        vwap:  (sum price*size) % sum size,
        ticks: count i
    by sym, bar: 1 xbar time.minute
    from ticks
""")
print("1-minute OHLCV bars:")
print(result)

# 2-minute bars
result = q("""
    select open:first price, high:max price, low:min price,
           close:last price, volume:sum size
    by sym, bar: 2 xbar time.minute
    from ticks
""")
print("\n2-minute OHLCV bars:")
print(result)

# 30-second bars (xbar on seconds)
result = q("""
    select open:first price, high:max price, low:min price,
           close:last price, volume:sum size
    by sym, bar: 30 xbar time.second
    from ticks
""")
print("\n30-second bars:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 2. VWAP and PARTICIPATION RATE
# ══════════════════════════════════════════════════════════════════
section("2. VWAP and participation rate")

result = q("""
    select
        vwap:   (sum price*size) % sum size,
        volume: sum size,
        trades: count i,
        avgsize: avg size
    by sym
    from ticks
""")
print("Overall VWAP per symbol:")
print(result)

# Participation rate: each tick's contribution to total volume
result = q("""
    update part_pct: 100 * size % sum size
    by sym
    from ticks
""")
print("\nWith participation rate per tick:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 3. PRICE RETURNS
# ══════════════════════════════════════════════════════════════════
section("3. tick-by-tick returns and log returns")

result = q("""
    update
        ret:     1 _ deltas[1.0; price] % prev price,
        log_ret: 1 _ log[price] - prev log price
    by sym
    from ticks
""")
print("Tick returns (first row per sym is null — no prior price):")
print(result)

# Simpler: using deltas directly
result = q("""
    select sym, time, price,
           abs_chg: deltas price,
           pct_chg: 100 * (deltas price) % prev price
    from ticks
""")
print("\nAbsolute and % change per tick:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 4. ROLLING / MOVING STATISTICS
# ══════════════════════════════════════════════════════════════════
section("4. rolling statistics — mavg, mdev, mmax, mmin")

result = q("""
    select sym, time, price,
           ma3:  3 mavg  price,
           ma5:  5 mavg  price,
           mstd3: 3 mdev  price,
           mhi3: 3 mmax  price,
           mlo3: 3 mmin  price
    from ticks
    where sym = `AAPL
""")
print("Rolling stats for AAPL (3-tick and 5-tick windows):")
print(result)
# mavg  = moving average (trailing N window)
# mdev  = moving standard deviation
# mmax  = moving maximum
# mmin  = moving minimum
# All return nulls for the first (N-1) rows


section("4b. rolling stats WITHIN each sym group")

result = q("""
    update ma5: 5 mavg price, mstd5: 5 mdev price
    by sym
    from ticks
""")
print("Rolling MA5 and rolling std5 within each sym group:")
print(result)
# The `by sym` here applies mavg/mdev per group independently —
# the window resets at each group boundary.


# ══════════════════════════════════════════════════════════════════
# 5. CUMULATIVE STATISTICS
# ══════════════════════════════════════════════════════════════════
section("5. cumulative stats — sums, max-to-date, etc.")

result = q("""
    select sym, time, price, size,
           cum_vol:    sums size,
           cum_notl:   sums price * size,
           running_hi: maxs price,
           running_lo: mins price
    from ticks
    where sym = `AAPL
""")
print("Cumulative stats for AAPL:")
print(result)
# sums  = running cumulative sum
# maxs  = running cumulative maximum (all-time high up to each tick)
# mins  = running cumulative minimum


# ══════════════════════════════════════════════════════════════════
# 6. DRAWDOWN
# ══════════════════════════════════════════════════════════════════
section("6. intraday drawdown from running high")

result = q("""
    select sym, time, price,
           run_hi:   maxs price,
           drawdown: price - maxs price,
           dd_pct:   100 * (price - maxs price) % maxs price
    from ticks
    where sym = `AAPL
""")
print("Drawdown from intraday high (AAPL):")
print(result)
# drawdown  = price - running_high  (always <= 0)
# dd_pct    = percentage drawdown from peak


# ══════════════════════════════════════════════════════════════════
# 7. SPREAD AND MID-PRICE FROM QUOTES
# ══════════════════════════════════════════════════════════════════
section("7. quote analytics — spread, mid, effective spread")

result = q("""
    select sym, time,
           bid, ask,
           spread:     ask - bid,
           mid:        (bid + ask) % 2,
           spread_bps: 10000 * (ask - bid) % (bid + ask) % 2
    from quote
""")
print("Quote analytics:")
print(result)

# Effective spread: how far trade price is from the mid
result = q("""
    select sym, time, price, bid, ask,
           mid:        (bid + ask) % 2,
           eff_spread: 2 * abs[price - (bid + ask) % 2]
    from aj[`sym`time; ticks; quote]
""")
print("\nEffective spread (trade vs quote mid):")
print(result)


# ══════════════════════════════════════════════════════════════════
# 8. INTRADAY SESSION SLICING
# ══════════════════════════════════════════════════════════════════
section("8. intraday session analysis")

# Compare first 30-min vs rest-of-day
result = q("""
    select
        volume:   sum size,
        vwap:     (sum price*size) % sum size,
        hi:       max price,
        lo:       min price,
        ticks:    count i,
        session:  $[first time < 10:00:00t; `open_auction; `continuous]
    by sym, session: $[time < 10:00:00t; `open_auction; `continuous]
    from ticks
""")
print("Volume split by session (open 30 min vs rest):")
print(result)

# Hourly buckets
result = q("""
    select volume: sum size, vwap: (sum price*size)%sum size
    by sym, hour: `hh$time
    from ticks
""")
print("\nHourly volume/vwap breakdown:")
print(result)
# `hh$time  casts time to its hour component (integer 0–23)


# ══════════════════════════════════════════════════════════════════
# 9. INTER-TICK DURATION
# ══════════════════════════════════════════════════════════════════
section("9. inter-tick duration — time between trades")

result = q("""
    select sym, time, price, size,
           gap_ms: `int$ 1000 * (deltas `second$ time) % 1
    from ticks
    where sym = `AAPL
""")
print("Inter-tick gap (milliseconds) for AAPL:")
print(result)

# Average trade arrival rate per minute
result = q("""
    select avg_gap_sec: avg `float$ `second$ deltas time,
           ticks_per_min: 60 % avg `float$ `second$ deltas time
    by sym
    from ticks
""")
print("\nAverage arrival rate by sym:")
print(result)


# ══════════════════════════════════════════════════════════════════
# 10. ANOMALY DETECTION — PRICE OUTLIERS
# ══════════════════════════════════════════════════════════════════
section("10. outlier / anomaly detection")

result = q("""
    update
        mu:    avg price,
        sigma: dev price,
        zscore: (price - avg price) % dev price
    by sym
    from ticks
""")
print("Z-score of each tick price per symbol:")
print(result)

# Flag outliers: |z| > 1.5
result = q("""
    select from
    (update zscore: (price - avg price) % dev price by sym from ticks)
    where abs[zscore] > 1.5
""")
print("\nOutlier ticks (|z-score| > 1.5):")
print(result)


# ══════════════════════════════════════════════════════════════════
# KEY INTERVIEW POINTS
# ══════════════════════════════════════════════════════════════════
section("KEY POINTS")
print("""
  OHLCV bars:
    select open:first, high:max, low:min, close:last, vol:sum size
    by sym, bar: N xbar time.minute from ticks

  VWAP:  (sum price*size) % sum size   — both overall and windowed

  Returns:
    deltas price            → absolute tick changes
    deltas[1.0; price]      → differences with fill value
    log[price] - prev log price  → log returns (by sym group!)

  Rolling windows:
    N mavg col   N mdev col   N mmax col   N mmin col
    Apply `by sym` to reset the window at each group boundary.

  Cumulative:
    sums, maxs, mins, prds  — trailing cumulative functions

  Drawdown:  price - maxs price

  Session slicing:
    $[condition; `label1; `label2]  in a by clause for conditional grouping
    `hh$time  → hour; time.minute / time.second → minute / second component

  Z-score outlier:  (price - avg price) % dev price  (by sym group)

  Always sort by `sym`time xasc before any time-series operation.
""")
