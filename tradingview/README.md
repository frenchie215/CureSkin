# Scalp Brain // XAUUSD + NAS100 · 5m (TradingView)

Tells you **when to enter** and **whether it's a BUY or a SELL** on gold (XAUUSD) and the Nasdaq (NAS100),
with the exact entry, stop loss and take profit. **It doesn't place orders.** You place every trade yourself.

## Install (2 minutes)
1. Open an **XAUUSD** or **NAS100** chart in TradingView and set it to **5m**.
2. Open the **Pine Editor** tab at the bottom, then **New → Indicator**.
3. Delete what's there, paste everything from `scalp_brain.pine`, click **Save**, then **Add to chart**.
4. Open a second chart for the other symbol and add it there too. The indicator detects which market it's on
   (`XAUUSD`, `GOLD`, `NAS100`, `US100`, `USTEC`, `NQ`/`MNQ`, `GC`/`MGC`) and switches presets.

## Reading the panel (top right)
The big box at the top is the answer:

| Panel says | What to do |
|---|---|
| **▲ BUY NOW** (bright green) | A BUY just confirmed on the candle that closed. Enter now and set the **SL** and **TP** shown under it. |
| **▼ SELL NOW** (bright red) | Same, for a sell. |
| **▲ IN BUY · hold** / **▼ IN SELL · hold** | You're in a trade. Leave your SL and TP alone. The trade closes at TP, at SL, or after 1 hour. |
| **GET READY · BUY/SELL forming** | Trend is lined up and a trigger is close. Get ready, but **only enter if BUY NOW appears**. |
| **WAIT · no setup yet** | Do nothing. The checklist shows which conditions are ✗. |
| **WAIT · outside best hours** | Do nothing until the trading hours below. |

The chart also shows a **BUY** or **SELL** label with the entry, SL and TP, and draws dashed green (TP) and red (SL) lines.

### The checklist (all ✓ in one column = signal)
| Check | BUY needs | SELL needs |
|---|---|---|
| Best trading hours | inside the hours below | same |
| 5m trend | price above 200 EMA | price below 200 EMA |
| 15m trend | 15m close above its 50 EMA | below |
| VWAP side | price above VWAP | below |
| RSI zone | 50–72 | 28–50 |
| Trigger candle | 9 EMA crosses up through 21 EMA, **or** price dips into the 9 EMA and closes back above it with a green candle | the mirror image |

Signals only appear **when a 5m candle closes**, so they never flicker or disappear. Watch the "Candle closes in" countdown.

## Trading hours (New York time, editable)
- **XAUUSD:** 03:00–11:30, from the London open through the New York morning, when gold moves most.
- **NAS100:** 09:35–11:30 and 13:30–15:45. This skips the first 5 minutes after the open and the lunch chop.

**News:** the indicator can't see the economic calendar. Don't take signals in the 15 minutes around CPI, NFP, FOMC
or Powell speeches. Gold and NAS100 can jump right through your stop.

## Stop loss and take profit
- **Stop = 1× ATR** (shown as "Stop size now" in the panel) and **target = 1.5× ATR**. Both prices are printed for you.
- If neither is hit within 12 candles (1 hour), close the trade at market. The panel shows the bar count.
- **Lot size:** risk the same small amount every trade (e.g. 0.5–1% of the account). Most MT4/MT5 and TradingView position tools
  let you enter the stop price and work out the lots. Contract sizes differ between brokers, so the indicator doesn't guess.

## The scoreboard: is it working on *your* broker's chart?
It scores every past signal on the loaded history, with costs subtracted:
- **R** = multiples of what you risked. +1.5R is a full target and −1R is a full stop.
- **Win rate** turns green only if it beats the break-even rate (40% at 1.5:1).
- **Profit factor** above 1.0 means the signals made more than they lost on this chart.
- Set your real costs in Settings → *Stop loss / take profit*: default **0.35** for gold, **1.5 points** for NAS100.
  If your spread is wider, raise them.

If the scoreboard is red on a symbol, **don't trade it**. Try the *Entry type* setting (cross only / pullback only),
or the trading hours, and check again.

## Alerts (so you don't have to stare at the chart)
On each chart: **Alert → Condition: Scalp Brain → "Any alert() function call" → Create**. Turn on app or phone notifications. You'll get:
- `XAUUSD GET READY: BUY setup forming`
- `XAUUSD BUY NOW @ 2650.30 | SL 2648.10 | TP 2653.60`
- `XAUUSD CLOSE BUY (take profit) +1.38R @ 2653.60`

## Be honest with yourself
- If the stop and target are both touched inside one candle, the scoreboard counts it as a loss, because it can't tell which came first.
- The scoreboard only covers the history TradingView has loaded (a few weeks of 5m bars).
- **Paper-trade first** (TradingView has a free paper-trading account). Once your results match the scoreboard for a couple of weeks, go live with the smallest size.
