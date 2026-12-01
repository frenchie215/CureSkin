"""Shared storage + helpers for Kalshi Brain (stdlib only)."""
import os
import sqlite3
import time

DEFAULT_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "brain.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS ticks (
    ts REAL PRIMARY KEY,
    btc REAL, feeds INTEGER, coinbase REAL, kraken REAL, bitstamp REAL,
    ticker TEXT, target REAL, close_ts REAL,
    yes_bid REAL, yes_ask REAL, no_bid REAL, no_ask REAL
);
CREATE TABLE IF NOT EXISTS windows (
    ticker TEXT PRIMARY KEY,
    open_ts REAL, close_ts REAL, target REAL,
    standin REAL,          -- our 60s average of the 3-feed median before close
    standin_result TEXT,   -- 'up' / 'down' according to the stand-in
    official REAL,         -- Kalshi expiration_value
    result TEXT,           -- 'up' / 'down' according to Kalshi
    last_yes REAL          -- last YES mid (cents) we saw before close
);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
"""


def connect(path=DEFAULT_DB):
    con = sqlite3.connect(path, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.executescript(SCHEMA)
    return con


def meta_get(con, key, default=None):
    row = con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default


def meta_set(con, key, value):
    con.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (key, str(value)))
    con.commit()


def now():
    return time.time()
