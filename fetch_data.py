"""Download daily NSE prices from Yahoo Finance into data/prices.parquet.

Usage:  python fetch_data.py [--end 2026-11-28]

Every ticker is downloaded in one request for its whole history. We keep the
close with and without dividends taken out: the first is right for returns, the
second for measuring how many rupees really traded.
"""
import argparse
import pathlib
import time

import pandas as pd
import yfinance as yf

HERE = pathlib.Path(__file__).parent
FIELDS = {"Open": "open", "High": "high", "Low": "low", "Close": "close", "Adj Close": "adj_close", "Volume": "volume"}
PRICES = ["open", "high", "low", "close"]
INDICES = ["^NSEI", "NIFTYBEES.NS"]

# Real sessions for which Yahoo's daily file holds only copies of the previous
# close, but whose hourly prices exist. Yahoo keeps hourly prices for two years.
REBUILD = ["2025-03-18"]


def download(symbols, **kw):
    raw = yf.download(symbols, auto_adjust=False, group_by="ticker", threads=8, progress=False, **kw)
    out = []
    for s in symbols:
        if s not in raw.columns.get_level_values(0):
            continue
        d = raw[s][list(FIELDS)].dropna(subset=["Close"])
        if len(d):
            d = d.rename(columns=FIELDS)
            d.index.name = "date"
            out.append(d.reset_index().assign(ticker=s.removesuffix(".NS")))
    return out


def in_batches(symbols, tries=3, **kw):
    todo, frames = list(symbols), []
    for attempt in range(tries):
        for i in range(0, len(todo), 100):
            try:
                frames += download(todo[i:i + 100], **kw)
            except Exception as e:
                print("batch failed, will retry:", i, type(e).__name__, flush=True)
            print(f"pass {attempt + 1}: {min(i + 100, len(todo))}/{len(todo)}", flush=True)
            time.sleep(1)
        got = {f["ticker"].iloc[0] for f in frames}
        todo = [s for s in todo if s.removesuffix(".NS") not in got]
        if not todo:
            break
        time.sleep(20)
    return pd.concat(frames, ignore_index=True), todo


def rebuild_session(daily, day):
    """Replace one day's copied prices with prices made from hourly bars.

    Hourly prices are not adjusted for later splits, so they are scaled by
    comparing the previous day's hourly bars with its daily bar. Hourly volume
    is incomplete, so volume is left empty rather than guessed.
    """
    day = pd.Timestamp(day)
    names = daily.loc[daily.date == day, "ticker"]
    symbols = [n if n.startswith("^") else n + ".NS" for n in names]
    hourly, _ = in_batches(symbols, tries=1, start=str((day - pd.Timedelta(days=4)).date()),
                           end=str((day + pd.Timedelta(days=1)).date()), interval="1h")
    local = pd.to_datetime(hourly["date"], utc=True).dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
    bars = hourly.assign(date=local.dt.normalize()).groupby(["ticker", "date"]).agg(
        open=("open", "first"), high=("high", "max"), low=("low", "min"), close=("close", "last")).reset_index()

    before = daily.loc[daily.date < day, "date"].max()
    bar_now = bars[bars.date == day].set_index("ticker")[PRICES]
    bar_before = bars[bars.date == before].set_index("ticker")
    day_before = daily[daily.date == before].set_index("ticker")
    scale = (day_before.high + day_before.low) / (bar_before.high + bar_before.low)
    new = bar_now.mul(scale, axis=0).dropna()
    new["adj_close"] = new.close * day_before.adj_close / day_before.close
    new["volume"] = float("nan")
    new = new.reset_index(names="ticker").assign(date=day)

    replaced = (daily.date == day) & daily.ticker.isin(new.ticker)
    print(f"rebuilt {day.date()} for {len(new)} of {len(names)} tickers", flush=True)
    return pd.concat([daily[~replaced], new], ignore_index=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2015-01-01")
    ap.add_argument("--end", default="2026-11-28")
    a = ap.parse_args()
    names = (HERE / "data" / "tickers.txt").read_text().split()
    target = HERE / "data" / "prices.parquet"
    p, missing = in_batches([n + ".NS" for n in names] + INDICES, start=a.start, end=a.end)
    p["date"] = pd.to_datetime(p["date"]).dt.tz_localize(None).dt.normalize()
    p["volume"] = p["volume"].astype("float64")
    p = p.drop_duplicates(["ticker", "date"])
    p.to_parquet(target, index=False)            # keep this even if the next step fails
    for day in REBUILD:
        p = rebuild_session(p, day)
    p = p.sort_values(["ticker", "date"])
    p.to_parquet(target, index=False)
    (HERE / "data" / "missing.txt").write_text("\n".join(missing))
    print("DONE", p.ticker.nunique(), "tickers", len(p), "rows", p.date.min(), p.date.max(), "missing", len(missing))


if __name__ == "__main__":
    main()
