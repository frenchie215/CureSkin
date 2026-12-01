# Scalp Brain // Commodities 5m (TradingView)

A TradingView indicator for 5-minute scalping on commodities (gold, silver, crude oil, natural gas, etc.).
It works like the Kalshi Brain dashboard: live dashboard, signals, and a scoreboard of how past signals played out.
**It doesn't place orders.** You decide and place every trade yourself.

## Install (2 minutes)
1. Open a chart in TradingView and set the timeframe to **5m**.
2. Open the **Pine Editor** tab at the bottom, then **New → Indicator**.
3. Delete what's there, paste everything from `scalp_brain.pine`, and click **Save**, then **Add to chart**.

Good symbols: `MGC1!` / `GC1!` (gold), `SIL1!` / `SI1!` (silver), `MCL1!` / `CL1!` (crude), `NG1!` (nat gas),
or broker CFDs like `XAUUSD`. On CFDs with no volume the VWAP filter switches itself off.

## The signal
**BUY** when *all* of these are true on a closed 5m bar (SELL is the mirror image):
- 9 EMA crosses above 21 EMA
- price is above the 200 EMA (5m trend up)
- the 15m trend is up (last closed 15m bar above its 50 EMA)
- price is above VWAP
- RSI is between 50 and 70 (momentum, but not stretched)

Each trade gets a **stop = 1× ATR** and a **target = 1.5× ATR**, drawn on the chart. If neither is hit within 12 bars (1 hour), it's closed at market.

## The dashboard
- **Top right:** price, countdown to bar close, 5m and 15m trend, distance from VWAP, RSI, ATR in ticks, the open trade with its live P/L in R.
- **Scoreboard:** every signal on the loaded chart history, scored with your trading costs subtracted.
  - **R** = multiples of what you risked. +1.5R is a full target and −1R is a full stop.
  - **Win rate** turns green only if it beats the break-even rate for your target/stop ratio (40% at 1.5:1).
  - **Profit factor** above 1.0 means the signals made more than they lost on this chart.
- **Bottom right:** the last 35 trades in green and red, like the results grid in the video.

## Alerts
Click **Alert → Condition: Scalp Brain → "Any alert() function call"**. You'll get
`MGC1! BUY @ 2650.3 | TP 2652.1 | SL 2649.1` on entries and a message with the R result on exits.

## Tuning
Everything is in the indicator's **Settings**: EMA lengths, RSI band, ATR stop and target, max bars, session filter (e.g. only trade the 08:00 to 13:30 Chicago session), and **cost per trade in ticks**.
Set the cost honestly (spread + commission + slippage). On micros, 1 to 2 ticks is typical. A system that only works with zero costs doesn't work.

## Be careful
- Scoring uses bar highs and lows, so it can't know which came first inside a bar. If the stop and target are both touched in one bar, it counts as a loss.
- The scoreboard only covers the history TradingView has loaded (usually a few weeks of 5m bars). Check several symbols and time periods.
- Do what the video's creator did: **record first, then trade.** Paper-trade it (TradingView has a free paper-trading account) until the scoreboard and your own results agree, then start with one micro contract.
