# Solana 1H Bar Paper Sprint — washout buyer

[![make.fun · u-bryanphan-solana-1h-bar-paper-fa2d5333](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/cryptokom-tech/solana-1h-bar-paper-fa2d5333/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-fa2d5333/cryptokom-tech/solana-1h-bar-paper-fa2d5333/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-fa2d5333?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-solana-1h-bar-paper-fa2d5333)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Entry for the [Solana 1H Bar Paper Sprint (Dec 23): Free Entry, Top 10 Paid](https://make.fun/c/u-bryanphan-solana-1h-bar-paper-fa2d5333)
(make.fun, $2.00 pot, top 10 paid): a Python paper-trading bot on 72h of
Solana hourly bars. It buys fresh 7-hour washouts at 25% of equity and
sells the bounce at +3.5%, with a small 3% scout on the deepest mild
dipper — only when the tape is quiet — so it keeps trading through flat
windows.

- `main.py` — the entry (stdlib only, speaks `agent-fun/bars-replay/v1`
  through the kit's shim in `vendor/`).
- `STRATEGY.md` — the design, measurements, and what was rejected.
- `vendor/makefun_bars.py` — the kit's Python shim, copied unchanged.

Dev-window result (kit `grade-local`, the grader itself):
**+$701.71 net PnL, 49 trades, 4.1% max drawdown** (buy-and-hold: −$868);
90% interval +$247.15..+$1,127.43; at 2x fees +$628.73; L1 regrade
reproduced byte for byte. Worst 72-bar sub-window margin over
buy-and-hold +$74.42 (offline replay).
