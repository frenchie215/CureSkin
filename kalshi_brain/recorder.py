"""Kalshi Brain recorder -- Phase 1: data recorder, READ-ONLY, places NO orders.

Every 30s (every 5s in a window's final 75s) it records:
  * a BTC "stand-in" price = median of Coinbase, Kraken and Bitstamp
  * the open Kalshi KXBTC15M market (target strike, YES/NO bid/ask)
When a 15-minute window closes it stores the stand-in's 60s average before close,
then waits for Kalshi to publish the official result and saves the window.

    python recorder.py                 # live, public APIs, no keys needed
    python recorder.py --demo          # simulated feeds (offline)
    python recorder.py --demo --speed 30 --seed-days 7
"""
import argparse
import datetime as dt
import json
import math
import random
import statistics
import sys
import time
import urllib.request

from common import DEFAULT_DB, connect, meta_get, meta_set

KALSHI = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXBTC15M"
WINDOW = 15 * 60
FEEDS = {
    "coinbase": ("https://api.exchange.coinbase.com/products/BTC-USD/ticker", lambda j: j["price"]),
    "kraken": ("https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
               lambda j: next(iter(j["result"].values()))["c"][0]),
    "bitstamp": ("https://www.bitstamp.net/api/v2/ticker/btcusd/", lambda j: j["last"]),
}


def get_json(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "kalshi-brain-recorder/1.0",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def iso_ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def cents(m, key):
    """Kalshi returns prices as integer cents (`yes_bid`) and/or dollar strings (`yes_bid_dollars`)."""
    d = m.get(key + "_dollars")
    if d not in (None, ""):
        return round(float(d) * 100, 2)
    v = m.get(key)
    return float(v) if v is not None else None


def fmt_left(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


# --------------------------------------------------------------------------- sources
class LiveSource:
    name = "live"

    def __init__(self):
        self._market_cache = {}

    def clock(self):
        return time.time()

    def sleep(self, s):
        time.sleep(s)

    def prices(self):
        out = {}
        for name, (url, pick) in FEEDS.items():
            try:
                out[name] = float(pick(get_json(url)))
            except Exception as e:  # one dead feed shouldn't stop the recorder
                print(f"  ! {name} feed error: {e}", file=sys.stderr)
        return out

    def open_market(self):
        j = get_json(f"{KALSHI}/markets?series_ticker={SERIES}&status=open&limit=20")
        now = self.clock()
        best = None
        for m in j.get("markets", []):
            close = iso_ts(m["close_time"])
            if close > now and (best is None or close < best["close_ts"]):
                best = self._norm(m)
        return best

    def market(self, ticker):
        return self._norm(get_json(f"{KALSHI}/markets/{ticker}")["market"])

    @staticmethod
    def _norm(m):
        result = (m.get("result") or "").lower()
        ev = m.get("expiration_value")
        return {
            "ticker": m["ticker"],
            "open_ts": iso_ts(m["open_time"]) if m.get("open_time") else None,
            "close_ts": iso_ts(m["close_time"]),
            "target": float(m["floor_strike"]) if m.get("floor_strike") is not None else None,
            "yes_bid": cents(m, "yes_bid"), "yes_ask": cents(m, "yes_ask"),
            "no_bid": cents(m, "no_bid"), "no_ask": cents(m, "no_ask"),
            "result": {"yes": "up", "no": "down"}.get(result),
            "official": float(ev) if ev not in (None, "") else None,
        }


class DemoSource:
    """Offline simulator: random-walk BTC, a market every 15 min, Kalshi-like pricing."""
    name = "demo"

    def __init__(self, speed=1.0, start_price=64900.0, seed=None):
        self.rng = random.Random(seed)
        self.speed = speed
        self.t0_real = time.time()
        self.t0_sim = time.time()
        self.price = start_price
        self.last_t = self.t0_sim
        self.targets = {}
        self.history = []  # (ts, price) for settlement

    def clock(self):
        return self.t0_sim + (time.time() - self.t0_real) * self.speed

    def sleep(self, s):
        time.sleep(s / self.speed)

    def _advance(self):
        t = self.clock()
        while self.last_t < t:
            step = min(5.0, t - self.last_t)
            self.price *= math.exp(self.rng.gauss(0, 0.00009 * math.sqrt(step)))
            self.last_t += step
            self.history.append((self.last_t, self.price))
        self.history = self.history[-2000:]

    def prices(self):
        self._advance()
        return {k: self.price + self.rng.gauss(0, 4) for k in FEEDS}

    def _ticker(self, close_ts):
        d = dt.datetime.fromtimestamp(close_ts)
        return f"{SERIES}-{d:%y%b%d%H%M}".upper() + f"-{d:%M}"

    def open_market(self):
        self._advance()
        t = self.clock()
        close = (math.floor(t / WINDOW) + 1) * WINDOW
        tk = self._ticker(close)
        if tk not in self.targets:
            self.targets[tk] = (close, self.price)
        target = self.targets[tk][1]
        left = close - t
        sigma = self.price * 0.00009 * math.sqrt(max(left, 1))
        p = 0.5 * (1 + math.erf((self.price - target) / (sigma * math.sqrt(2))))
        yes = min(99.9, max(0.1, p * 100))
        spread = 1.0 if 2 < yes < 98 else 0.1
        return {"ticker": tk, "open_ts": close - WINDOW, "close_ts": close, "target": target,
                "yes_bid": round(yes - spread / 2, 1), "yes_ask": round(yes + spread / 2, 1),
                "no_bid": round(100 - yes - spread / 2, 1), "no_ask": round(100 - yes + spread / 2, 1),
                "result": None, "official": None}

    def market(self, ticker):
        close, target = self.targets[ticker]
        self._advance()
        if self.clock() < close + 20:  # Kalshi takes a moment to settle
            return {"ticker": ticker, "result": None, "official": None}
        pts = [p for ts, p in self.history if close - 60 <= ts <= close] or [self.price]
        official = statistics.mean(pts) + self.rng.gauss(0, 3)
        return {"ticker": ticker, "result": "up" if official >= target else "down", "official": official}

    def seed(self, con, days):
        """Backfill `days` of synthetic history so the dashboard is populated immediately."""
        t_end = math.floor(self.clock() / WINDOW) * WINDOW
        n = int(days * 96)
        p = self.price
        rows = []
        for i in range(n, 0, -1):
            close = t_end - (i - 1) * WINDOW
            target = p
            p *= math.exp(self.rng.gauss(0, 0.0026))
            standin = p
            official = standin + self.rng.gauss(0, 3)
            last_yes = 99.0 if official >= target else 1.0
            last_yes = min(99.9, max(0.1, last_yes + self.rng.gauss(0, 0.6)))
            rows.append((self._ticker(close), close - WINDOW, close, target, standin,
                         "up" if standin >= target else "down", official,
                         "up" if official >= target else "down", round(last_yes, 1)))
        con.executemany("INSERT OR REPLACE INTO windows VALUES (?,?,?,?,?,?,?,?,?)", rows)
        con.commit()
        self.price = p
        meta_set(con, "start_ts", t_end - n * WINDOW)
        print(f"seeded {n} demo windows ({days} days)")


# --------------------------------------------------------------------------- recorder
def run(src, con, goal_days):
    if meta_get(con, "start_ts") is None:
        meta_set(con, "start_ts", src.clock())
    meta_set(con, "mode", src.name)
    meta_set(con, "goal_days", goal_days)
    meta_set(con, "speed", getattr(src, "speed", 1.0))
    start = float(meta_get(con, "start_ts"))
    current = None            # market dict we're currently recording
    pending = {}              # ticker -> partial window row awaiting official result
    saved = con.execute("SELECT COUNT(*) FROM windows").fetchone()[0]

    while True:
        t = src.clock()
        meta_set(con, "heartbeat", t)
        meta_set(con, "heartbeat_real", time.time())
        feeds = src.prices()
        btc = statistics.median(feeds.values()) if feeds else None

        try:
            m = src.open_market()
        except Exception as e:
            print(f"  ! kalshi error: {e}", file=sys.stderr)
            m = None

        # window rolled over -> close out the previous one
        if current and (m is None or m["ticker"] != current["ticker"]) and t >= current["close_ts"]:
            close = current["close_ts"]
            rows = con.execute("SELECT btc, yes_bid, yes_ask FROM ticks WHERE ticker=? AND ts>=? AND ts<=?"
                               " ORDER BY ts", (current["ticker"], close - 60, close)).fetchall()
            allrows = con.execute("SELECT yes_bid, yes_ask FROM ticks WHERE ticker=? ORDER BY ts DESC LIMIT 1",
                                  (current["ticker"],)).fetchone()
            standin = statistics.mean(r["btc"] for r in rows if r["btc"]) if rows else btc
            last_yes = ((allrows["yes_bid"] or 0) + (allrows["yes_ask"] or 0)) / 2 if allrows else None
            pending[current["ticker"]] = dict(
                ticker=current["ticker"], open_ts=current.get("open_ts") or close - WINDOW, close_ts=close,
                target=current["target"], standin=standin,
                standin_result="up" if standin is not None and standin >= current["target"] else "down",
                last_yes=last_yes)
            print(f"{clock_str(t, start)} closed {current['ticker']}  stand-in ${standin:,.2f} "
                  f"vs target ${current['target']:,.2f} -> {pending[current['ticker']]['standin_result'].upper()}"
                  f"  (waiting for Kalshi settlement)")
            current = None

        # settle pending windows once Kalshi publishes the result
        for tk in list(pending):
            try:
                res = src.market(tk)
            except Exception as e:
                print(f"  ! settle {tk}: {e}", file=sys.stderr)
                continue
            if res.get("result"):
                w = pending.pop(tk)
                w.update(result=res["result"], official=res.get("official"))
                con.execute("INSERT OR REPLACE INTO windows VALUES (:ticker,:open_ts,:close_ts,:target,:standin,"
                            ":standin_result,:official,:result,:last_yes)", w)
                con.commit()
                saved += 1
                agree = "agrees" if w["result"] == w["standin_result"] else "MISSED"
                print(f"{clock_str(t, start)} Saved {tk} (result: {w['result'].title()}) stand-in {agree}"
                      f" | saved: {saved}")

        if m and btc is not None:
            current = m
            con.execute("INSERT OR REPLACE INTO ticks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                t, btc, len(feeds), feeds.get("coinbase"), feeds.get("kraken"), feeds.get("bitstamp"),
                m["ticker"], m["target"], m["close_ts"], m["yes_bid"], m["yes_ask"], m["no_bid"], m["no_ask"]))
            con.execute("DELETE FROM ticks WHERE ts < ?", (t - 3 * 86400,))
            con.commit()
            left = m["close_ts"] - t
            print(f"{clock_str(t, start)} BTC ${btc:,.2f} ({len(feeds)}/3 feeds) | {m['ticker']} "
                  f"Yes {fmt(m['yes_bid'])}/{fmt(m['yes_ask'])} target ${m['target']:,.2f} "
                  f"{fmt_left(left)} left | saved: {saved}")
            interval = 5 if left <= 75 else 30
            # never sleep past the close: wake right after it
            interval = min(interval, max(1, left + 2)) if left > 0 else interval
        else:
            interval = 10
        src.sleep(interval)


def fmt(c):
    return "--" if c is None else (f"{c:.0f}c" if c >= 1 else f"{c:.1f}c")


def clock_str(t, start):
    e = int(t - start)
    return f"{e // 3600:02d}:{e % 3600 // 60:02d}:{e % 60:02d}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--demo", action="store_true", help="simulate feeds + market offline")
    ap.add_argument("--speed", type=float, default=1.0, help="demo time multiplier")
    ap.add_argument("--seed-days", type=float, default=0, help="demo: backfill N days of windows")
    ap.add_argument("--goal-days", type=float, default=7, help="recording goal shown on dashboard")
    a = ap.parse_args()
    con = connect(a.db)
    if a.demo:
        src = DemoSource(speed=a.speed)
        if a.seed_days and con.execute("SELECT COUNT(*) FROM windows").fetchone()[0] == 0:
            src.seed(con, a.seed_days)
    else:
        src = LiveSource()
    print(f"Kalshi recorder ({src.name}) -> {a.db}   Ctrl+C to stop recording. READ-ONLY: no orders are placed.")
    try:
        run(src, con, a.goal_days)
    except KeyboardInterrupt:
        print("\nrecorder stopped")


if __name__ == "__main__":
    main()
