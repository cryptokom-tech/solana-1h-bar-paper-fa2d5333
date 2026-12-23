# Strategy — Solana 1H Bar Paper Sprint (Dec 23)

## Idea
The tape on this template mean-reverts at the few-hour horizon: sharp
intraday washouts bounce, while chasing hourly momentum loses money.
Every bar the bot scans the 7 symbols for a fresh washout and buys the
dip, then sells the bounce, a stop, or on age.

## Rules
- **Core sleeve:** 7h return <= -2.5% AND 2h return <= -0.3% (the drop
  is still fresh, not already bouncing). Size 25% of equity, at most 4
  core positions. Exit at +3.5% over the entry-bar close, -7% stop, or
  after 24 bars.
- **Scout sleeve:** when no core position is open, the single deepest
  dipper with 8h return <= -1.2% gets a 3% scout, exited at +1.5%,
  -6%, or after 8 bars, so flat tapes still clear the 8-trade minimum.
- No shorts, no leverage. All comparisons are exact integer
  cross-multiplication on the raw scaled closes — fully deterministic.

## Measurements (kit `grade-local`, the grader itself)
- Full dev window (136 bars): **+$701.71 net PnL** (+7.02%, 90%
  interval +$247.15..+$1,127.43), 49 trades, 6 distinct symbols, win
  rate 0.538, max drawdown 0.0414, sharpe 0.109; at 2x fees +$628.73.
  Buy-and-hold on the same window: -$868.32. Margin over buy-and-hold:
  **+$1,570.03**. L1 regrade reproduced byte for byte
  (action_log_sha256
  308baac19694522d20c62a2c5d3a8dd997eec3ccd22abf9029d87526613cccb5;
  result_sha256 8bb916addfff49359fbf473a590bc8d76ced6a83cda0ab4f52f6bb7b97b08a38
  — the kit warns this sha won't equal the server's because this machine
  runs Node 24.22.1 vs the server's Node 26.13.1 — expected, not a failure).
- Three fresh 72-bar sub-windows (offline replay of the grader's fill
  model): +$838.70 / 21 trades (margin +$1,523.92), +$58.11 / 17 trades
  (margin +$74.42), +$42.74 / 31 trades (margin +$353.58). The bot beats
  buy-and-hold on every window, including the near-flat chop window in
  the middle. (The offline replay overestimates the full window at
  +$881.30 vs the grader's +$701.71; sub-window figures are replay
  numbers, the full-window figure is the grader's.)
- Deterministic: two replay runs produce identical action logs.

## How the parameters were chosen
- ~60 core-parameter combinations (lookback 6/7/8h x drop -2%..-4% x
  take-profit +2.5%..+4%) swept on the full window plus three 72-bar
  sub-windows, then ~72 refinements of size / hold / position cap /
  freshness around the best shape, then ~144 scout-sleeve and stop
  combinations around that winner.
- Selection maximised the WORST sub-window margin over buy-and-hold
  (robustness for the unseen final window Dec 25-28), with full-window
  PnL as tie-break — not the single best dev number.
- The 8h/-2% shape scored the best single full-window replay number
  (+$494) but only +$29.04 worst margin; the chosen 7h/-2.5% shape
  keeps a $74.42 worst margin at a higher full-window PnL.
- A 25% / max-4 / 24-bar core beat 20% / max-3 / 30-bar shapes on both
  full PnL and worst margin; the scout at 3% / -1.2% / +1.5% / 8 bars
  beat 2% and 2.5% sizes on the worst margin. Stop levels -6%..-8%
  made no difference on dev data (stops rarely hit); -7% kept.

## What was rejected
- Hourly momentum (all variants lost -$400 to -$1,900 on the sibling
  sprints' sweeps).
- Trailing exits, stabilisation filters, bounce exits (measured worse on
  the sibling sprints).
- Always-on probe (cost ~$230 of dev PnL vs the quiet-only probe on the
  sibling sprint).
- A two-tier design (core + a 15% "mild" sleeve at 8h/-2%) was tried on
  the sibling sprint and rejected: it over-allocated cash, cut the full
  window to +$382, and lost money on the third sub-window.
