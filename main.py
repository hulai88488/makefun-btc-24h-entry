"""cbBTC 1-minute mean-reversion scalper for the BTC scalp race.

Competition: btc-race-4h-20261129-1500. The bot trades Coinbase Wrapped BTC
(CBBTC) against USDC on 1-minute bars, starting with $1,000 of paper money,
long only, one open position, fills one bar after the decision.

Why this strategy: a full-size round trip costs about 26 bps in fees,
slippage and price impact, and about 15 bps at the $100 minimum trade size,
while a typical 1-minute bar moves only ~6 bps. Catching a single bar is
hopeless, so the bot trades the wider swings around the short-term mean:
the 1-minute close mean-reverts around its 2-bar EMA at the few-bps scale.
It buys $100 slices when the close sits more than 3 bps below the EMA (a
dip) and sells $100 slices when the close sits more than 5 bps above it (a
rip). Small slices keep the price impact near 2 bps a leg, and slicing a
position in and out bar by bar is what reaches the 20-trade bar on a
240-bar race window. The EMA is kept in integers so the run is exactly
deterministic: no clock, no environment, no randomness anywhere. The
thresholds are tuned on the published dev window: buy 3 bps below the
2-bar EMA, sell 5 bps above it, $100 slices.

Protocol: agent-fun/bars-replay/v1. The harness sends hello once, then one
batch per bar, then done. This bot answers every batch with exactly one
reply echoing its seq, carrying at most one order. Orders decided on the
batch of the bar that closes at minute t fill at the open of the next bar.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
EMA_N = 2
BUY_BPS = 3          # buy a dip: close more than this below the EMA
SELL_BPS = 5         # sell a rip: close more than this above the EMA
SLICE_QUOTE_UNITS = 100_000_000   # $100, the minimum buy notional
SELL_TARGET_QUOTE_UNITS = 100_000_000  # sell $100 worth a slice (targeted exactly: $101+ slices churn and lose)
MAX_SLIPPAGE_BPS = 50  # fills sit within ~30 bps of the latest close; 50 leaves room

_ema = None          # integer EMA of closes, in price units
_scales = None       # (qty_scale, price_scale, quote_scale) from hello


def on_hello(state):
    global _scales
    sym = None
    for s in state.hello["symbols"]:
        if s["symbol"] == SYMBOL:
            sym = s
            break
    if sym is None:
        sym = state.hello["symbols"][0]
    _scales = (
        sym["qty_scale"],
        sym["price_scale"],
        state.hello["capital"]["quote_scale"],
    )


def _qty_for_quote_units(close, quote_units):
    """Asset qty worth about quote_units at price close (ceiling division)."""
    qty_scale, price_scale, quote_scale = _scales
    num = quote_units * 10 ** (qty_scale + price_scale)
    den = close * 10 ** quote_scale
    return (num + den - 1) // den


def on_batch(state, batch):
    global _ema
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    # Integer EMA(2): ema = (2 * close + 1 * ema) // 3. Exact, deterministic.
    if _ema is None:
        _ema = close
    else:
        _ema = (2 * close + (EMA_N - 1) * _ema) // (EMA_N + 1)
    dev_bps = (close - _ema) * 10_000 // _ema
    if dev_bps < -BUY_BPS:
        # Dip: buy one $100 slice, if cash and the weight cap allow it.
        room = state.weight_room(SYMBOL)
        amount = min(SLICE_QUOTE_UNITS, state.cash, room)
        if amount >= SLICE_QUOTE_UNITS:
            return [{
                "side": "buy",
                "symbol": SYMBOL,
                "notional_quote_units": amount,
                "max_slippage_bps": MAX_SLIPPAGE_BPS,
            }]
        return []
    if dev_bps > SELL_BPS:
        # Rip: sell one $100 slice, but only while the position is worth
        # at least $100 (a smaller remainder is left for the final flatten;
        # selling it mid-window would trip the minimum-notional rule).
        held = state.positions.get(SYMBOL)
        if held is None or held.qty <= 0:
            return []
        if state.value(SYMBOL, held.qty) < SLICE_QUOTE_UNITS:
            return []
        qty = min(
            _qty_for_quote_units(close, SELL_TARGET_QUOTE_UNITS),
            held.qty,
        )
        if qty <= 0:
            return []
        return [{
            "side": "sell",
            "symbol": SYMBOL,
            "qty": qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        }]
    return []


makefun_bars.run(on_batch, on_hello=on_hello)
