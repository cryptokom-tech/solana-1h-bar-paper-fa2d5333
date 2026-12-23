"""Solana 1H Bar Paper Sprint (Dec 23) — washout buyer with a quiet-tape scout.

Idea: on this template the tape mean-reverts at the few-hour horizon. A sharp
8-hour washout that is still falling tends to bounce within a day, while
chasing hourly momentum loses money. So every bar the bot buys fresh
washouts and sells the bounce, a stop, or on age; when the tape is quiet
and no core position is open, a small scout on the deepest mild dipper
keeps the bot trading through flat windows so it clears the 8-trade
minimum.

All comparisons are exact integer cross-multiplication on the raw scaled
closes. No clock, no randomness, no network: two runs produce identical
action logs. Standard library only; speaks agent-fun/bars-replay/v1
through the kit's shim in vendor/.

Parameters (swept on the dev window + three 72-bar sub-windows, ~60 + 72
+ 144 combinations; the pick maximises the worst sub-window margin over
buy-and-hold, full-window PnL as tie-break):
  core:   7h return <= -2.5% AND 2h return <= -0.3% (drop still fresh),
          25% of equity per position, at most 4 core positions,
          exit at +3.5% over the entry-bar close, -7% stop, or 24 bars.
  scout:  only when no core position is open; the single deepest dipper
          with 8h return <= -1.2% gets 3% of equity, exited at +1.5%,
          -6% stop, or 8 bars.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOLS = ["FARTCOIN", "JITOSOL", "POPCAT", "RAY", "SOL", "WETH", "WIF"]

# Core sleeve: fresh 7h washouts.
CORE_LOOKBACK = 7
CORE_FRESH_LOOKBACK = 2
CORE_DROP_BPS = -250
CORE_FRESH_BPS = -30
CORE_SIZE_BPS = 2500
CORE_MAX_POS = 4
CORE_TP_BPS = 350
CORE_STOP_BPS = -700
CORE_MAX_HOLD = 24

# Scout sleeve: quiet-tape only, deepest mild dipper.
SCOUT_LOOKBACK = 8
SCOUT_DROP_BPS = -120
SCOUT_SIZE_BPS = 300
SCOUT_TP_BPS = 150
SCOUT_STOP_BPS = -600
SCOUT_MAX_HOLD = 8

MAX_SLIP_BPS = 300

# Close history per symbol (raw scaled closes, oldest first).
_history = {s: [] for s in SYMBOLS}
# Open entries: symbol -> (entry_close, entry_seq, sleeve, tp_bps, stop_bps, max_hold).
_entries = {}


def _below(now, then, bps):
    """True when now/then - 1 <= bps/10000, exact integer cross-multiplication."""
    return now * 10000 < then * (10000 + bps) if bps < 0 else now * 10000 <= then * (10000 + bps)


def _above(now, then, bps):
    """True when now/then - 1 >= bps/10000, exact integer cross-multiplication."""
    return now * 10000 >= then * (10000 + bps)


def on_batch(state, batch):
    if state.warming_up:
        return []
    orders = []

    # Record this bar's closes.
    for sym in SYMBOLS:
        c = state.close(sym)
        if c is not None:
            _history[sym].append(c)

    # Drop entry records whose buy never filled: a fill lands on the very
    # next bar, so a symbol with an entry older than this bar and no
    # position means the order was rejected.
    for sym in list(_entries):
        if sym not in state.positions and state.seq > _entries[sym][1]:
            del _entries[sym]

    # --- Exits: take-profit, stop, or age on every held position. ---
    for sym in SYMBOLS:
        held = state.positions.get(sym)
        if held is None:
            continue
        entry = _entries.get(sym)
        if entry is None:
            # Position without a record (should not happen): anchor it at
            # this bar's close so exits are managed from the next bar.
            _entries[sym] = (state.close(sym), state.seq, "core",
                             CORE_TP_BPS, CORE_STOP_BPS, CORE_MAX_HOLD)
            continue
        entry_close, entry_seq, _sleeve, tp, stop, max_hold = entry
        now = state.close(sym)
        if now is None:
            continue
        if (_above(now, entry_close, tp)
                or _below(now, entry_close, stop)
                or state.seq - entry_seq >= max_hold):
            orders.append({"side": "sell", "symbol": sym, "qty": held.qty,
                           "max_slippage_bps": MAX_SLIP_BPS})
            del _entries[sym]

    # --- Entries: rank dippers by depth, deepest first. ---
    def drop_depth(sym, lookback):
        hist = _history[sym]
        if len(hist) <= lookback:
            return None
        now = hist[-1]
        then = hist[-1 - lookback]
        if then <= 0:
            return None
        return (then - now) * 10000 // then  # positive bps when down

    # Core positions live plus core buys pending a fill (not in
    # state.positions until the next bar). Each symbol counted once.
    core_open = sum(1 for s, e in _entries.items() if e[2] == "core")

    # Core candidates: fresh washouts, no position, no pending entry.
    core_cands = []
    for sym in SYMBOLS:
        if sym in state.positions or sym in _entries:
            continue
        hist = _history[sym]
        if len(hist) <= CORE_LOOKBACK:
            continue
        now = hist[-1]
        if not _below(now, hist[-1 - CORE_LOOKBACK], CORE_DROP_BPS):
            continue
        if not _below(now, hist[-1 - CORE_FRESH_LOOKBACK], CORE_FRESH_BPS):
            continue
        core_cands.append((drop_depth(sym, CORE_LOOKBACK), sym))
    core_cands.sort(key=lambda t: (-t[0], t[1]))

    bought_core = 0
    for _depth, sym in core_cands:
        if core_open + bought_core >= CORE_MAX_POS:
            break
        size = min(CORE_SIZE_BPS * state.equity // 10000,
                   state.weight_room(sym), state.cash)
        if size < 1000000:  # min notional
            continue
        orders.append({"side": "buy", "symbol": sym,
                       "notional_quote_units": size,
                       "max_slippage_bps": MAX_SLIP_BPS})
        _entries[sym] = (state.close(sym), state.seq, "core",
                         CORE_TP_BPS, CORE_STOP_BPS, CORE_MAX_HOLD)
        bought_core += 1

    # Scout: only when no core position is open and none was just bought.
    if core_open == 0 and bought_core == 0:
        scout_cands = []
        for sym in SYMBOLS:
            if sym in state.positions or sym in _entries:
                continue
            hist = _history[sym]
            if len(hist) <= SCOUT_LOOKBACK:
                continue
            if not _below(hist[-1], hist[-1 - SCOUT_LOOKBACK], SCOUT_DROP_BPS):
                continue
            scout_cands.append((drop_depth(sym, SCOUT_LOOKBACK), sym))
        scout_cands.sort(key=lambda t: (-t[0], t[1]))
        if scout_cands:
            sym = scout_cands[0][1]
            size = min(SCOUT_SIZE_BPS * state.equity // 10000,
                       state.weight_room(sym), state.cash)
            if size >= 1000000:
                orders.append({"side": "buy", "symbol": sym,
                               "notional_quote_units": size,
                               "max_slippage_bps": MAX_SLIP_BPS})
                _entries[sym] = (state.close(sym), state.seq, "scout",
                                 SCOUT_TP_BPS, SCOUT_STOP_BPS, SCOUT_MAX_HOLD)

    return orders


makefun_bars.run(on_batch)
