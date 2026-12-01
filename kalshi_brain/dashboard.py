"""Kalshi Brain dashboard -- serves static/index.html and a JSON snapshot of the recorder DB.

    python dashboard.py            # http://localhost:8050
"""
import argparse
import json
import os
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from common import DEFAULT_DB, connect, meta_get

STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")


def snapshot(con):
    hb = float(meta_get(con, "heartbeat", 0) or 0)
    mode = meta_get(con, "mode", "live")
    start = float(meta_get(con, "start_ts", 0) or 0)
    goal = float(meta_get(con, "goal_days", 7) or 7)
    last = con.execute("SELECT * FROM ticks ORDER BY ts DESC LIMIT 1").fetchone()
    now = hb or time.time()
    ticks = [dict(r) for r in con.execute(
        "SELECT ts, btc, feeds, yes_bid, yes_ask, target, ticker FROM ticks WHERE ts>=? ORDER BY ts",
        (now - 30 * 60,))]
    wins = [dict(r) for r in con.execute("SELECT * FROM windows ORDER BY close_ts")]
    n = len(wins)
    ups = sum(w["result"] == "up" for w in wins)
    agree = sum(w["result"] == w["standin_result"] for w in wins)
    gaps = [w["standin"] - w["official"] for w in wins if w["standin"] is not None and w["official"] is not None]
    btc_15m = con.execute("SELECT btc FROM ticks WHERE ts<=? ORDER BY ts DESC LIMIT 1", (now - 15 * 60,)).fetchone()
    return {
        "server_ts": time.time(),
        "sim_ts": now,
        "heartbeat_age": time.time() - float(meta_get(con, "heartbeat_real", 0) or 0),
        "mode": mode,
        "start_ts": start,
        "goal_days": goal,
        "speed": float(meta_get(con, "speed", 1) or 1),
        "tick": dict(last) if last else None,
        "btc_15m_ago": btc_15m["btc"] if btc_15m else None,
        "ticks": ticks,
        "score": {
            "windows": n, "up": ups, "down": n - ups,
            "up_pct": ups / n * 100 if n else None,
            "agree": agree, "agree_pct": agree / n * 100 if n else None,
            "gap": sum(gaps) / len(gaps) if gaps else None,
        },
        # compact rows for the spiral: [close_ts, up?, standin_agrees?, move]
        "windows": [[w["close_ts"], w["result"] == "up", w["result"] == w["standin_result"],
                     round((w["official"] or w["standin"] or 0) - (w["target"] or 0), 2)] for w in wins],
        "latest": [dict(w) for w in wins[-35:][::-1]],
    }


def make_handler(db):
    con = connect(db)

    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=STATIC, **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.startswith("/api/state"):
                body = json.dumps(snapshot(con)).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                super().do_GET()
    return H


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=DEFAULT_DB)
    ap.add_argument("--port", type=int, default=8050)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(a.db))
    print(f"Kalshi Brain dashboard -> http://{a.host}:{a.port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
