"""
Shared utilities for the qsql-course lesson scripts.

In pykx 3.x, kx.q() requires an embedded q license.
This module provides a graceful fallback: when no license is found,
it displays the q expressions so the user can study the syntax,
and returns a NullResult placeholder instead of crashing.

Get a free license:
  • Online REPL:     code.kx.com
  • Personal Edition: kx.com/kdb-personal-edition
"""

import os


class _NullResult:
    """Returned by q() when no q license is available."""
    def __str__(self):      return "  [no q license — result not shown]"
    def __repr__(self):     return "  [no q license — result not shown]"
    def __bool__(self):     return False
    def __len__(self):      return 0
    def __iter__(self):     return iter([])
    def py(self):           return None

_NULL = _NullResult()


# ── License probe ─────────────────────────────────────────────────────────────
try:
    import pykx as kx
    kx.q("1+1")                           # probe: raises LicenseException if no license
    LICENSED = True
    print("  [Embedded q available — running live examples]\n")
except Exception as _exc:
    os.environ.setdefault("PYKX_UNLICENSED", "true")
    import pykx as kx                     # rebind — already loaded, just unlicensed
    LICENSED = False
    print(f"  [No q license ({type(_exc).__name__}) — displaying queries, results not shown]")
    print("  [To run live: code.kx.com (online) or kx.com/kdb-personal-edition]\n")


# ── Wrappers ──────────────────────────────────────────────────────────────────

def q(code, *args):
    """Execute q code, or display it when running without a license."""
    if LICENSED:
        return kx.q(code, *args)
    stripped = code.strip()
    preview = (stripped[:74] + " ...") if len(stripped) > 78 else stripped
    print(f"  q> {preview}")
    return _NULL


def section(title):
    print(f"\n{'─' * 60}")
    print(f"  {title}")
    print(f"{'─' * 60}")
