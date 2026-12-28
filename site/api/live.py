"""Latest prices, price history and news for the dashboard. Only the standard library, no keys.

On Vercel this file answers /api/live. On your computer `python run.py live` serves the whole site with it.
It is for display. It never sees or changes a decision.

  /api/live?quotes=TITAN,SBIN     last price and today's change
  /api/live?chart=TITAN&range=5y  daily open, high, low, close and volume
  /api/live?news=TITAN&name=Titan Company Limited      headlines about one company
  /api/live?news=market           headlines about the Indian market
"""
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

YAHOO = ("https://query1.finance.yahoo.com", "https://query2.finance.yahoo.com")
INDICES = {"NIFTY 50": "^NSEI", "SENSEX": "^BSESN", "BANK NIFTY": "^NSEBANK"}
RANGES = {"1y": "1d", "5y": "1d", "max": "1wk"}
MARKET_NEWS = (("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
               ("Mint", "https://www.livemint.com/rss/markets"),
               ("BusinessLine", "https://www.thehindubusinessline.com/markets/feeder/default.rss"))
SITE = pathlib.Path(__file__).resolve().parents[1]
MAX_QUOTES, MAX_NEWS = 60, 40


def get(url, timeout=8):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Paanch dashboard)"})
    with urllib.request.urlopen(request, timeout=timeout) as r:
        return r.read(3_000_000)


def yahoo(path):
    for host in YAHOO:
        try:
            return json.loads(get(host + path))
        except Exception as e:
            error = e
    raise error


def symbol(name):
    """TITAN becomes TITAN.NS. Anything that does not look like an NSE symbol is refused."""
    if name in INDICES:
        return INDICES[name]
    if not re.fullmatch(r"[A-Z0-9&-]{1,20}", name):
        raise ValueError("That is not an NSE symbol.")
    return name + ".NS"


def quotes(names):
    wanted = {symbol(n): n for n in names[:MAX_QUOTES]}
    parts = [list(wanted)[i:i + 20] for i in range(0, len(wanted), 20)]       # Yahoo takes 20 at a time

    def one(part):
        return yahoo("/v8/finance/spark?range=1d&interval=5m&symbols=" + urllib.parse.quote(",".join(part)))
    out = {}
    with ThreadPoolExecutor(4) as pool:
        for found in pool.map(one, parts):
            for s, q in found.items():
                closes = [c for c in q.get("close") or [] if c is not None]
                before = q.get("chartPreviousClose") or q.get("previousClose")
                if closes and before and s in wanted:
                    out[wanted[s]] = {"price": closes[-1], "change": closes[-1] / before - 1, "time": q["timestamp"][-1],
                                      "line": [round(c, 2) for c in closes[::3]]}
    return out


def chart(name, span):
    if span not in RANGES:
        raise ValueError("Range must be 1y, 5y or max.")
    r = yahoo(f"/v8/finance/chart/{urllib.parse.quote(symbol(name))}?range={span}&interval={RANGES[span]}")["chart"]["result"][0]
    q, m = r["indicators"]["quote"][0], r["meta"]
    bars = [[time.strftime("%Y-%m-%d", time.gmtime(t + 19800)), *(round(x, 2) for x in row[:4]), int(row[4] or 0)]
            for t, *row in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"], q["volume"]) if None not in row[:4]]
    return {"name": m.get("longName") or name, "price": m.get("regularMarketPrice"), "time": m.get("regularMarketTime"),
            "high52": m.get("fiftyTwoWeekHigh"), "low52": m.get("fiftyTwoWeekLow"), "bars": bars}


def read_feed(source, url):
    rows = []
    for item in ET.fromstring(get(url)).iter("item"):
        title, link = (item.findtext("title") or "").strip(), (item.findtext("link") or "").strip()
        named = (item.findtext("source") or "").strip()
        if named and title.endswith(" - " + named):
            title = title[:-len(named) - 3]
        try:
            when = int(parsedate_to_datetime(item.findtext("pubDate")).timestamp())
        except (TypeError, ValueError):
            continue
        if title and link.startswith("https://"):
            rows.append({"title": title, "link": link, "source": named or source, "time": when})
    return rows


def newest_first(rows, days):
    seen, out = set(), []
    for r in sorted(rows, key=lambda r: -r["time"]):
        key = re.sub(r"\W+", "", r["title"].lower())[:60]
        if key not in seen and r["time"] > time.time() - days * 86400:
            seen.add(key)
            out.append(r)
    return out[:MAX_NEWS]


def market_news():
    def one(feed):
        try:
            return read_feed(*feed)
        except Exception:
            return []                # one feed being down should not hide the others
    with ThreadPoolExecutor(len(MARKET_NEWS)) as pool:
        return newest_first([r for rows in pool.map(one, MARKET_NEWS) for r in rows], 7)


def company_news(ticker, name):
    symbol(ticker)
    name = re.sub(r"\b(Limited|Ltd\.?|Company|Corporation|Corp\.?)(?=\W|$)|[^\w\s&.'-]", " ", name)[:60].strip()
    words = f'"{name}"' if len(name) > 3 else f'"{ticker}" NSE'
    query = urllib.parse.quote(f"{words} (share OR stock OR shares) when:30d")
    rows = read_feed("Google News", f"https://news.google.com/rss/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en")
    dull = re.compile(r"share price (today|live)|stock price, news, quote|live (nse|bse)|share price -|price target", re.I)
    return newest_first([r for r in rows if not dull.search(r["title"])], 30)


def answer(q):
    """Returns the data and how many seconds it may be kept."""
    if "quotes" in q:
        return quotes([n for n in q["quotes"].split(",") if n]), 60
    if "chart" in q:
        return chart(q["chart"], q.get("range", "5y")), 300
    if q.get("news") == "market":
        return market_news(), 300
    if "news" in q:
        return company_news(q["news"], q.get("name", "")), 900
    raise ValueError("Ask for quotes, chart or news.")


class handler(BaseHTTPRequestHandler):       # Vercel looks for this name
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path.rstrip("/") != "/api/live":
            return self.page(url.path)
        try:
            body, keep = answer(dict(urllib.parse.parse_qsl(url.query)))
            self.reply(200, json.dumps(body, ensure_ascii=False).encode(), "application/json; charset=utf-8", keep)
        except ValueError as e:
            self.reply(400, json.dumps({"error": str(e)}).encode(), "application/json")
        except Exception as e:
            print("live data:", type(e).__name__, e)
            self.reply(502, b'{"error": "The price or news source did not answer. Try again in a minute."}', "application/json")

    def page(self, path):
        """Only used on your own computer. On Vercel the site's files are served without Python."""
        file = (SITE / (path.lstrip("/") or "index.html")).resolve()
        kinds = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8"}
        if SITE not in file.parents or file.suffix not in kinds or not file.is_file():
            return self.reply(404, b"Not found", "text/plain")
        self.reply(200, file.read_bytes(), kinds[file.suffix])

    def reply(self, status, body, kind, keep=0):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", f"public, max-age={min(keep, 60)}, s-maxage={keep}, stale-while-revalidate={keep * 4}" if keep else "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")       # so site/index.html also works when opened as a file
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    import webbrowser
    port = 8750
    print(f"Dashboard: http://localhost:{port}   (press Ctrl+C to stop)")
    webbrowser.open(f"http://localhost:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()
