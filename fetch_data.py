"""Download daily NSE prices from Yahoo Finance into data/prices.parquet.

Usage:  python fetch_data.py [--end 2026-11-28]

Every ticker is downloaded in ONE request for its whole history, so splits,
bonuses and dividends are adjusted consistently. (Appending new days to an old
file is how a real 1:2 bonus ends up looking like a 33% crash on the wrong day.)
"""
import argparse
import pathlib
import time

import pandas as pd
import yfinance as yf

HERE = pathlib.Path(__file__).parent
FIELDS = ["Open", "High", "Low", "Close", "Volume"]
INDICES = ["^NSEI", "NIFTYBEES.NS"]


def download(symbols, start, end):
    raw = yf.download(symbols, start=start, end=end, auto_adjust=True,
                      group_by="ticker", threads=8, progress=False)
    out = []
    for s in symbols:
        if s not in raw.columns.get_level_values(0):
            continue
        d = raw[s][FIELDS].dropna(subset=["Close"])
        if len(d):
            d = d.rename(columns=str.lower).reset_index(names="date")
            d["ticker"] = s.removesuffix(".NS")
            out.append(d)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default="2026-11-28")
    a = ap.parse_args()
    names = (HERE / "data" / "tickers.txt").read_text().split()
    todo, frames = [n + ".NS" for n in names] + INDICES, []
    for attempt in range(3):
        for i in range(0, len(todo), 100):
            try:
                frames += download(todo[i:i + 100], a.start, a.end)
            except Exception as e:
                print("batch failed, will retry:", i, type(e).__name__, flush=True)
            print(f"pass {attempt + 1}: {min(i + 100, len(todo))}/{len(todo)}", flush=True)
            time.sleep(1)
        got = {f["ticker"].iloc[0] for f in frames}
        todo = [s for s in todo if s.removesuffix(".NS") not in got]
        if not todo:
            break
        time.sleep(20)
    p = pd.concat(frames, ignore_index=True)
    p["date"] = pd.to_datetime(p["date"]).dt.tz_localize(None).dt.normalize()
    p = p.drop_duplicates(["ticker", "date"]).sort_values(["ticker", "date"])
    p.to_parquet(HERE / "data" / "prices.parquet", index=False)
    (HERE / "data" / "missing.txt").write_text("\n".join(todo))
    print("DONE", p.ticker.nunique(), "tickers", len(p), "rows", p.date.min(), p.date.max(), "missing", len(todo))


if __name__ == "__main__":
    main()
