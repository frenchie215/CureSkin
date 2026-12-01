# Kalshi Brain // KXBTC15M

A rebuild of the "Kalshi Brain" setup from the TikTok video: a **read-only data recorder**
for Kalshi's 15-minute Bitcoin Up/Down markets (series `KXBTC15M`), plus a live dashboard.

It is Phase 1 only: it **records prices and places no orders**. The idea is to collect a
week of data first and then backtest (Phase 2) before ever trading.

## What it does

**`recorder.py`** (terminal window in the video)
- Every 30s (every 5s in the last 75s of a window) it fetches BTC from Coinbase, Kraken and
  Bitstamp and takes the **median** as a "stand-in" for Kalshi's settlement index (CF Benchmarks BRTI).
- It reads the open `KXBTC15M` market from Kalshi's public API: target (strike), YES/NO bid/ask, close time.
- When a window closes it averages the stand-in over the final 60s (that's how Kalshi settles),
  waits for Kalshi's official result, and saves the window to SQLite (`brain.db`).

**`dashboard.py`** (the browser view, http://localhost:8050)
- Header: BTC stand-in, countdown to window close, YES (Up) price, recording time, live status.
- Current window: target, distance to target, YES/NO prices.
- BTC chart for the last 30 minutes, with the target as a dashed yellow line.
- Scoreboard: windows recorded, Up %, how often the stand-in agrees with Kalshi's result, average stand-in gap.
- Recording progress toward the 7-day goal.
- Brain: a 3D torus with one dot per window (ring = time of day, tube = day, spike = size of move; drag to rotate).
- Results: the latest 35 windows (green Up / red Down, last YES price, move vs target; a yellow dot means the stand-in missed).

No API keys and no dependencies: Python 3.9+ standard library only.

## Run it

```bash
cd kalshi_brain

# live (two terminals)
python recorder.py
python dashboard.py          # open http://localhost:8050

# offline demo: simulated feeds, 60x speed, with a week of history pre-filled
python recorder.py --demo --speed 60 --seed-days 7 --db demo.db
python dashboard.py --db demo.db
```

Options: `--goal-days N` (recording goal, default 7), `--port`, `--db`.

## About the rest of the video
The Coinbase "Received USDC" screen in the video is just a deposit history and isn't part of this
software. The dashboard in the video says "read-only · no orders" too, so it can't be where that money
came from. Nothing here makes money. These markets are close to a coin flip (about 47 to 51% Up), and
prices near the close already reflect the outcome.
