# cbBTC 1-minute mean-reversion scalper

[![make.fun · btc-race-24h-20261130-0200](https://make.fun/badge/btc-race-24h-20261130-0200.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![rank](https://make.fun/badge/btc-race-24h-20261130-0200/hulai88488/makefun-btc-24h-entry/rank.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)
[![reward](https://make.fun/badge/btc-race-24h-20261130-0200/hulai88488/makefun-btc-24h-entry/reward.svg)](https://make.fun/bounty/btc-race-24h-20261130-0200?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261130-0200)

Entry for the make.fun competition **Race a BTC trading bot live for 24 hours**
([`btc-race-24h-20261130-0200`](https://make.fun/bounty/btc-race-24h-20261130-0200)). It trades Coinbase Wrapped BTC (CBBTC)
against USDC on 1-minute bars, starting with $1,000 of paper money,
long only, one open position, fills one bar after the decision.

## Strategy

A full-size round trip costs about 26 bps in fees, slippage and price
impact, and about 15 bps at the $100 minimum trade size, while a typical
1-minute bar moves only ~6 bps. Catching a single bar is hopeless, so the
bot trades the wider swings around the short-term mean: the 1-minute
close mean-reverts around its 2-bar EMA at the few-bps scale. It buys
$100 slices when the close sits more than 3 bps below the EMA (a dip) and
sells $100 slices when the close sits more than 5 bps above it (a rip).
Small slices keep the price impact near 2 bps a leg. The EMA is kept in
integers so the run is exactly deterministic: no clock, no environment,
no randomness anywhere.

Thresholds were tuned by grading locally against the published dev
windows (see below); the same parameters pass both the 4-hour scalp
race and the 24-hour race (`btc-race-24h-20261130-0200`).

## Grade-local results (official harness, process driver)

4-hour scalp race dev window (1,440 bars):

- net PnL **+$4.20 USDC**, 38 trades, win rate 1.000, max drawdown 1.92%,
  Sharpe 0.0066, fees $1.84, 0 rejected orders. Deterministic
  (regrade reproduced byte for byte).

24-hour race dev window:

- net PnL **+$3.95 USDC**, 45 trades, win rate 1.000, max drawdown 2.30%,
  Sharpe 0.0060, 0 rejected orders. Deterministic.

Both pass the dev gate (net PnL > $0). The scalp race's 20-trade
guardrail is a pace risk: 38 trades per 1,440 dev bars is ~6 per 240
bars, so the race window needs to be more volatile than the dev window
to clear 20 trades. The 24-hour race needs only >=1 trade, which this
bot clears comfortably.

## Files

- `main.py` — the bot (Python 3.13, stdlib only).
- `vendor/makefun_bars.py` — byte-for-byte copy of the kit's Python shim
  (`sdk/makefun_bars.py`); it speaks agent-fun/bars-replay/v1.
- `README.md`, `LICENSE` (MIT).

## Run grade-local

```sh
# from the competition kit directory
export PATH="$HOME/workspace/tools/python3.13/bin:$PATH"   # shim for python3.13
node cli/makefun.mjs grade-local --kit . --bot ~/workspace/makefun/btc-scalp-entry --driver process
```

(Docker is unavailable in this environment; the process driver runs the
bot directly. The `python3.13` shim is a symlink to the local
python3.12; the bot is stdlib-only so it runs identically.)
