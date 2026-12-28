"""Draw the pictures in README.md from the saved results. Nothing here is typed in by hand.

Run through `python run.py report`. Every picture is a plain SVG file in docs/img.
"""
import json
import math
from html import escape
from statistics import median

import pandas as pd

GREEN, BLUE, AMBER, RED, GREY = "#059669", "#2563eb", "#d97706", "#e11d48", "#9ca3af"
INK, SOFT, LINE, FILL = "#111827", "#6b7280", "#e5e7eb", "#f3f4f6"
WIDTH = 860
YEARS = {"dev": "2016 to 2022, the years we designed on", "locked": "2023 to 2026, held back"}
FIGURES = {}


def figure(name):
    """Register a picture. Each function takes the shared material and returns an SVG."""
    def add(draw):
        FIGURES[name] = draw
        return draw
    return add


def draw_all(home, cfg, market, scores):
    results = {n: json.loads((home / "results" / f"{n}.json").read_text()) for n in ("dev", "locked")}
    curves = {n: pd.read_csv(home / "results" / f"{n}_equity.csv", index_col=0, parse_dates=True) for n in results}
    trades = {n: pd.read_csv(home / "results" / f"{n}_trades.csv", parse_dates=["bought", "sold"]) for n in results}
    given = {"home": home, "results": results, "curves": curves, "trades": trades, "cfg": cfg, "market": market, "scores": scores}
    folder = home / "docs" / "img"
    folder.mkdir(parents=True, exist_ok=True)
    for name, draw in FIGURES.items():
        (folder / f"{name}.svg").write_text(draw(**given), encoding="utf-8")
    print("Drew", len(FIGURES), "pictures in docs/img")


class Canvas:
    """A white card we can draw on. It looks the same on GitHub's light and dark pages."""

    def __init__(self, height, title, note=""):
        self.height, self.title, self.parts = height, title, []
        self.text(28, 38, title, size=17, weight=700)
        if note:
            self.text(28, 59, note, size=13, color=SOFT)

    def text(self, x, y, words, size=12, color=INK, anchor="start", weight=400):
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" '
                          f'font-weight="{weight}">{escape(str(words))}</text>')

    def line(self, x1, y1, x2, y2, color=LINE, width=1, dash=""):
        self.parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                          f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def box(self, x, y, w, h, color, radius=4, opacity=1):
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{radius}" '
                          f'fill="{color}" opacity="{opacity}"/>')

    def dot(self, x, y, color, r=5):
        self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" stroke="#fff" stroke-width="1.5"/>')

    def path(self, points, color, width=2):
        self.parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" points="'
                          + " ".join(f"{x:.1f},{y:.1f}" for x, y in points) + '"/>')

    def node(self, x, y, w, h, lines, color=FILL, ink=INK, size=13):
        """A box with centred lines. The first line is bold."""
        self.box(x, y, w, h, color, 12)
        top = y + h / 2 - (len(lines) - 1) * 9 + 4.5
        for i, words in enumerate(lines):
            self.text(x + w / 2, top + i * 18, words, size=size if i == 0 else 12, color=ink if i == 0 or ink != INK else SOFT,
                      anchor="middle", weight=600 if i == 0 else 400)

    def arrow(self, points, label="", color=GREY):
        """A line through the points with a head at the end, and a small label on its first part."""
        self.path(points, color, 1.8)
        (x1, y1), (x2, y2) = points[-2:]
        dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
        a, b = (x2 - 8 * dx - 5 * dy, y2 - 8 * dy - 5 * dx), (x2 - 8 * dx + 5 * dy, y2 - 8 * dy + 5 * dx)
        self.parts.append(f'<path d="M{x2:.1f},{y2:.1f} L{a[0]:.1f},{a[1]:.1f} L{b[0]:.1f},{b[1]:.1f} Z" fill="{color}"/>')
        if label:
            (x1, y1), (x2, y2) = points[-2:]
            x, y, w = (x1 + x2) / 2 - 4 * dx, (y1 + y2) / 2 - 4 * dy, 14 + 7 * len(label)
            self.box(x - w / 2, y - 10, w, 20, "#fff", 10)
            self.text(x, y + 4, label, color=SOFT, anchor="middle", weight=600)

    def legend(self, y, items, x=28):
        for name, color in items:
            self.box(x, y - 8, 14, 5, color, 2)
            self.text(x + 20, y - 2, name, color=SOFT)
            x += 34 + 7 * len(name)

    def svg(self):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.height}" width="{WIDTH}" role="img" '
                f'aria-label="{escape(self.title)}" font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif">'
                f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{self.height - 1}" rx="16" fill="#fff" stroke="{LINE}"/>'
                + "".join(self.parts) + "</svg>\n")


def percent(x, digits=0):
    return ("\u2212" if x < 0 else "") + f"{abs(x) * 100:.{digits}f}%"


def scale(low, high, start, end):
    return lambda v: start + (end - start) * (v - low) / (high - low)


@figure("banner")
def banner(cfg, **_):
    parts = [f'<rect width="{WIDTH}" height="230" rx="20" fill="#001f3f"/>',
             '<text x="44" y="112" font-size="72" font-weight="800" letter-spacing="-3" fill="#fff">Paanch'
             '<tspan fill="#2ecc40">.</tspan></text>',
             '<text x="46" y="152" font-size="20" fill="#cbd5e1">Buy, sell, or stay out. Five factors, 200 NSE stocks,</text>',
             '<text x="46" y="180" font-size="20" fill="#cbd5e1">and a reason for every answer.</text>']
    for i, (h, on) in enumerate(((62, 1), (92, 1), (120, 1), (84, 1), (140, 0))):
        parts.append(f'<rect x="{610 + i * 42}" y="{190 - h}" width="28" height="{h}" rx="8" fill="{"#2ecc40" if on else "#fff"}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} 230" width="{WIDTH}" role="img" aria-label="Paanch" '
            f'font-family="system-ui,-apple-system,Segoe UI,Roboto,sans-serif">' + "".join(parts) + "</svg>\n")


RIVALS = (("paanch", "Paanch", GREEN), ("equal_weight", "All 200 equally", AMBER), ("nifty_fund", "NIFTY 50 fund", BLUE))


def year_marks(c, dates, x, y):
    first = pd.Series(range(len(dates)), dates).groupby(dates.year).first()
    for year, i in first.iloc[1:].items():
        c.text(x(i), y, year, color=SOFT, anchor="middle")


@figure("growth")
def growth(curves, **_):
    """What Rs 10 lakh became in the held-back years."""
    c = Canvas(400, "What Rs 10 lakh became, 2023 to 2026", "After all costs. These years were held back while designing.")
    t = curves["locked"].iloc[::-5].iloc[::-1] / 1e5
    top, low = t.max().max() * 1.04, t[[k for k, *_ in RIVALS]].min().min() * 0.97
    x, y = scale(0, len(t) - 1, 70, 700), scale(math.log(low), math.log(top), 350, 84)
    for v in (10, 12, 15, 20):
        c.line(70, y(math.log(v)), 700, y(math.log(v)))
        c.text(28, y(math.log(v)) + 4, f"{v} lakh", color=SOFT)
    year_marks(c, t.index, x, 376)
    ends = []
    for key, name, color in reversed(RIVALS):
        c.path([(x(i), y(math.log(v))) for i, v in enumerate(t[key])], color, 2.5 if key == "paanch" else 1.8)
        ends.append([y(math.log(t[key].iloc[-1])), name, color])
    ends.sort()
    for i, (height, name, color) in enumerate(ends):
        height = ends[i][0] = max(height, ends[i - 1][0] + 18) if i else height
        c.box(708, height - 3, 10, 5, color, 2)
        c.text(724, height + 4, name, weight=600)
    return c.svg()


@figure("crash")
def crash(home, **_):
    """The years 2005 to 2014, with the 2008 crash. Every line starts at Rs 10 lakh, the index on the average stock."""
    t = pd.read_csv(home / "before2015" / "results" / "again" / "equity.csv", index_col="date", parse_dates=True)[["paanch", "equal_weight", "nifty"]] / 1e5
    t["nifty"] *= t.equal_weight[t.nifty.first_valid_index()] / t.nifty.dropna().iloc[0]
    t = t.iloc[::-5].iloc[::-1]
    c = Canvas(400, "The 2008 crash, with the same frozen rules", "What Rs 10 lakh became, 2005 to 2014. Shaded: January 2008 to March 2009. Each step up is a doubling.")
    x, y = scale(0, len(t) - 1, 70, 700), scale(math.log(t.min().min() * 0.94), math.log(t.max().max() * 1.05), 350, 84)
    a, b = t.index.searchsorted(pd.Timestamp("2008-01-01")), t.index.searchsorted(pd.Timestamp("2009-03-31"))
    c.box(x(a), 84, x(b) - x(a), 266, FILL, 0)
    for v in (10, 20, 40, 80):
        c.line(70, y(math.log(v)), 700, y(math.log(v)))
        c.text(28, y(math.log(v)) + 4, f"{v} lakh", color=SOFT)
    year_marks(c, t.index, x, 376)
    ends = []
    for key, name, color in (("nifty", "NIFTY 50 index", BLUE), ("equal_weight", "All 200 equally", AMBER), ("paanch", "Paanch", GREEN)):
        c.path([(x(i), y(math.log(v))) for i, v in enumerate(t[key]) if v == v], color, 2.5 if key == "paanch" else 1.8)
        ends.append([y(math.log(t[key].iloc[-1])), name, color])
    ends.sort()
    for i, (height, name, color) in enumerate(ends):
        height = ends[i][0] = max(height, ends[i - 1][0] + 18) if i else height
        c.box(708, height - 3, 10, 5, color, 2)
        c.text(724, height + 4, name, weight=600)
    return c.svg()


@figure("falls")
def falls(curves, **_):
    """How far below its last peak each portfolio was, over both periods."""
    c = Canvas(560, "How deep were the falls?", "Distance below the last peak. Closer to the top line is better.")
    for row, name in enumerate(("dev", "locked")):
        t = curves[name]
        t = (t / t.cummax() - 1).resample("W-FRI").min()
        top, bottom = 104 + row * 232, 264 + row * 232
        c.text(28, top - 14, YEARS[name][0].upper() + YEARS[name][1:], size=13, weight=600)
        low = -0.55 if name == "dev" else -0.30
        x, y = scale(0, len(t) - 1, 70, 832), scale(low, 0, bottom, top)
        for v in ((0, -0.2, -0.4) if name == "dev" else (0, -0.1, -0.2)):
            c.line(70, y(v), 832, y(v))
            c.text(28, y(v) + 4, percent(v), color=SOFT)
        year_marks(c, t.index, x, bottom + 18)
        for key, _, color in reversed(RIVALS):
            c.path([(x(i), y(v)) for i, v in enumerate(t[key])], color, 2.2 if key == "paanch" else 1.5)
    c.legend(544, [(n, color) for _, n, color in RIVALS])
    return c.svg()


@figure("years")
def years(results, **_):
    """Profit in every year, next to the rivals."""
    c = Canvas(360, "Year by year", "2016 and 2026 are part years. Everything from 2023 on was held back.")
    rows = {**{k: {} for k, *_ in RIVALS}}
    for r in results.values():
        for k in rows:
            rows[k] |= r["by_year"][k]
    labels = sorted(rows["paanch"])
    y, step = scale(-0.25, 0.75, 310, 84), 800 / len(labels)
    for v in (0, 0.25, 0.5):
        c.line(28, y(v), 832, y(v), GREY if v == 0 else LINE)
        c.text(832, y(v) - 4, percent(v), color=SOFT, anchor="end")
    for i, year in enumerate(labels):
        for j, (k, _, color) in enumerate(RIVALS):
            v = rows[k][year]
            c.box(34 + i * step + j * 17, min(y(v), y(0)), 15, abs(y(v) - y(0)), color, 3)
        c.text(34 + i * step + 25, 330, year, color=SOFT, anchor="middle")
    c.legend(352, [(n, color) for _, n, color in RIVALS])
    return c.svg()


@figure("health")
def health(market, scores, cfg, **_):
    """Our own factor through ten years, with the two lines that change what the system does."""
    c = Canvas(350, "Market health since 2016", "Our own factor. Average of breadth, steadiness and independence, once a week.")
    h = scores["health"]["health"].loc[cfg.dev_start:cfg.locked_end].iloc[::5]
    x, y = scale(0, len(h) - 1, 60, 668), scale(0, 100, 306, 84)
    c.box(60, y(cfg.health_stop), 608, y(0) - y(cfg.health_stop), RED, 0, .10)
    c.box(60, y(cfg.health_half), 608, y(cfg.health_stop) - y(cfg.health_half), AMBER, 0, .10)
    for v in (0, 25, 50, 75, 100):
        c.line(60, y(v), 668, y(v))
        c.text(50, y(v) + 4, v, color=SOFT, anchor="end")
    c.path([(x(i), y(v)) for i, v in enumerate(h)], INK, 1.6)
    c.text(680, y(75) + 4, "free to invest fully", color=SOFT)
    c.text(680, y(37.5) + 4, "each sleeve cut to half", color=AMBER, weight=600)
    c.text(680, y(12.5) + 4, "nothing new is bought", color=RED, weight=600)
    year_marks(c, h.index, x, 328)
    worst = int(h.reset_index(drop=True).idxmin())
    c.dot(x(worst), y(h.iloc[worst]), RED)
    c.text(x(worst) + 10, y(h.iloc[worst]) - 6, f"{h.index[worst]:%b %Y}: {h.iloc[worst]:.0f}", weight=600)
    return c.svg()


@figure("example")
def example(scores, cfg, trades, ticker="ADANIENT", day="2023-01-06", **_):
    """One real decision, from four scores to an answer. It lost money, which is why we show it."""
    row = {f: float(scores[f].at[pd.Timestamp(day), ticker]) for f in cfg.factors}
    score, health_now = sum(row.values()) / len(row), scores["health"].at[pd.Timestamp(day), "health"]
    c = Canvas(300, f"One real decision: {ticker}, 6 January 2023", "Each bar says how many of the 200 stocks it beats, from 0 to 100.")
    words = {"momentum": "Has it been rising for a year?", "near_high": "Is it close to its 52-week high?",
             "smoothness": "Is it climbing in small steps?", "conviction": "Is money flowing in?"}
    for i, (f, v) in enumerate(row.items()):
        y = 88 + i * 34
        c.text(28, y + 13, words[f], size=13)
        c.box(240, y, 300, 16, FILL, 8)
        c.box(240, y, 3 * v, 16, GREEN, 8)
        c.text(552, y + 13, f"{v:.0f}", size=13, weight=700)
    c.line(240 + 3 * cfg.buy_score, 80, 240 + 3 * cfg.buy_score, 214, INK, 1.5, "4 3")
    c.text(240 + 3 * cfg.buy_score, 230, f"buy line, {cfg.buy_score:.0f}", color=SOFT, anchor="middle")
    c.box(612, 84, 220, 130, FILL, 14)
    c.text(632, 112, "Average score", size=13, color=SOFT)
    c.text(632, 146, f"{score:.0f}", size=30, weight=700)
    c.text(632, 172, f"Market health {health_now:.0f}", size=13, color=SOFT)
    c.box(632, 182, 58, 23, GREEN, 11)
    c.text(661, 198, "BUY", size=13, color="#fff", anchor="middle", weight=700)
    t = trades["locked"]
    lot = t[(t.ticker == ticker) & (t.bought > day)].iloc[0]
    lost = -lot.profit / (lot.money_then / cfg.sleeves)
    c.text(28, 266, f"Bought at the next open, {lot.bought.day} {lot.bought:%B}. Hindenburg Research published its report on the group on 24 January.", size=13)
    c.text(28, 286, f"The stop sold it on {lot.sold.day} {lot.sold:%B} at a loss of {percent(-lot['return'], 1)}. Because the lot was small, that cost {percent(lost, 1)} of its sleeve.", size=13)
    return c.svg()


@figure("factors")
def factors(results, cfg, **_):
    """Sharpe with all five, minus Sharpe without this one."""
    names = {"momentum": "Momentum", "near_high": "Near high", "smoothness": "Smoothness", "conviction": "Volume conviction", "market_health": "Market health"}
    c = Canvas(394, "Did each factor help?", "Change in Sharpe ratio when the factor joins the other four. Under about 0.1 is within the noise.")
    x = scale(-0.2, 0.42, 190, 832)
    c.box(x(-0.1), 78, x(0.1) - x(-0.1), 280, FILL, 0)
    c.line(x(0), 78, x(0), 358, GREY)
    for i, (f, name) in enumerate(names.items()):
        y = 88 + i * 54
        c.text(28, y + 22, name, size=14, weight=600)
        for j, (period, color) in enumerate((("dev", GREY), ("locked", GREEN))):
            r = results[period]["remove_one_factor"]
            v = r["all five"]["sharpe"] - r[f"without {f}"]["sharpe"]
            c.box(min(x(0), x(v)), y + j * 18, abs(x(v) - x(0)), 15, color, 4)
            c.text(x(v) + (7 if v >= 0 else -7), y + j * 18 + 12, f"{v:+.2f}".replace("-", "\u2212"), color=SOFT, anchor="start" if v >= 0 else "end")
    c.legend(384, [(YEARS["dev"], GREY), (YEARS["locked"], GREEN)])
    return c.svg()


@figure("luck")
def luck(results, **_):
    """Our Sharpe ratio among 1,000 runs of the same engine with random scores."""
    r = results["locked"]
    v, ours, middle_run = r["random_scores"]["sharpes"], r["paanch"]["sharpe"], median(x["sharpe"] for x in r["tiny_changes"].values())
    c = Canvas(330, f"Our Sharpe beats {r['random_scores']['beats_share_sharpe']:.0%} of {len(v):,} random runs",
               "Same engine, stops, costs and market health. Only the stock scores are random. 2023 to 2026.")
    low, high = math.floor(min(v) * 10), math.ceil(max(v) * 10)
    bins = [0] * (high - low)
    for q in v:
        bins[min(int(math.floor(q * 10)) - low, len(bins) - 1)] += 1
    x, y = scale(low, high, 40, 820), scale(0, max(bins), 278, 96)
    for i, n in enumerate(bins):
        c.box(x(low + i) + 1, y(n), x(1) - x(0) - 2, y(0) - y(n), "#d1d5db", 4)
        if (low + i) % 2 == 0:
            c.text(x(low + i), 296, f"{(low + i) / 10:.1f}".replace("-", "\u2212"), color=SOFT, anchor="middle")
    c.line(40, 278, 820, 278, GREY)
    c.text(430, 316, "Sharpe ratio", color=SOFT, anchor="middle")
    for value, words, top, dash in ((ours, f"Paanch {ours:.2f}", 90, ""), (middle_run, f"Median of 11 settings {middle_run:.2f}", 112, "4 3")):
        c.line(x(value * 10), top - 8, x(value * 10), 278, GREEN, 2.5 if not dash else 1.5, dash)
    c.text(x(ours * 10) + 8, 94, f"Paanch {ours:.2f}", size=14, weight=700)
    c.text(x(middle_run * 10) - 8, 116, f"median of 11 settings {middle_run:.2f}", color=SOFT, anchor="end")
    return c.svg()


@figure("settings")
def settings(results, **_):
    """Our system against simpler versions of itself, at 11 slippage settings each."""
    names = {"all five": "All five factors", "momentum and market health": "Momentum and health", "momentum only": "Momentum only",
             "without volume conviction": "Without conviction", "without market health": "Without health"}
    c = Canvas(470, "Do we need all five? The answer flips", "Sharpe ratio. Each dot is one of 11 slippage settings, 0.01% apart. The line is their median.")
    x = scale(0.75, 1.55, 200, 832)
    for row, period in enumerate(("dev", "locked")):
        r, top = results[period], 98 + row * 190
        c.text(28, top, YEARS[period][0].upper() + YEARS[period][1:], size=13, weight=600)
        for v in (0.8, 1.0, 1.2, 1.4):
            c.line(x(v), top + 10, x(v), top + 146)
            c.text(x(v), top + 160, f"{v:.1f}", color=SOFT, anchor="middle")
        for i, (key, name) in enumerate(names.items()):
            runs = [q["sharpe"] for q in (r["tiny_changes"] if key == "all five" else r["simpler_across_costs"][key]).values()]
            y, color = top + 26 + i * 27, GREEN if key == "all five" else GREY
            c.text(28, y + 4, name, size=13, weight=600 if key == "all five" else 400)
            for q in runs:
                c.dot(x(q), y, color, 5)
            c.line(x(median(runs)), y - 11, x(median(runs)), y + 11, INK, 2)
    return c.svg()


@figure("sleeves")
def sleeves(cfg, **_):
    """The money is in four parts. Each week one of them is reviewed."""
    c = Canvas(300, "Four sleeves, one review a week", "Rs 10 lakh in four parts. Each decides once in four weeks, so one lucky or unlucky week matters less.")
    for w in range(8):
        c.text(203 + w * 79, 92, f"Week {w + 1}", color=SOFT, anchor="middle")
    for s in range(cfg.sleeves):
        y = 104 + s * 40
        c.text(28, y + 20, f"Sleeve {s + 1}", size=13, weight=600)
        for w in range(8):
            mine = w % cfg.sleeves == s
            c.box(168 + w * 79, y, 71, 30, GREEN if mine else FILL, 8)
            if mine:
                c.text(203 + w * 79, y + 19, "review", color="#fff", anchor="middle", weight=600)
    c.text(28, 286, "Shared by all four: the cash, the 8% limit for one stock, and the 20% circuit breaker.", size=13)
    return c.svg()


@figure("week")
def week(cfg, **_):
    """From the week's last close to Monday's open."""
    c = Canvas(400, "How a week works", "Decide on evening prices. Trade at the next open, never at a price we already knew.")
    c.node(28, 184, 120, 62, ["Last close", "of the week"])
    c.node(184, 184, 130, 62, ["Pick 200 stocks", "the most traded"])
    c.node(350, 112, 150, 62, ["Score each stock", "4 factors, 0 to 100"])
    c.node(350, 256, 150, 62, ["Market health", "the 5th factor, 0 to 100"])
    c.node(536, 184, 90, 62, ["Decide"], INK, "#fff")
    c.arrow([(148, 215), (184, 215)])
    c.arrow([(314, 215), (332, 215), (332, 143), (350, 143)])
    c.arrow([(314, 215), (332, 215), (332, 287), (350, 287)])
    c.arrow([(500, 143), (581, 143), (581, 184)])
    c.arrow([(500, 287), (581, 287), (581, 246)])
    for y, name, text, color in ((92, "BUY", "at the next open", GREEN), (184, "SELL", "at the next open", RED), (276, "STAY OUT", "do nothing", SOFT)):
        c.node(690, y, 142, 62, [name, text], color, "#fff", 15)
        c.arrow([(626, 215), (658, 215), (658, y + 31), (690, y + 31)] if y != 184 else [(626, 215), (690, 215)])
    c.text(28, 372, "In between, every day: if a stock falls 5 average daily ranges below its buying price, the stop sells it.", size=13)
    return c.svg()


@figure("rule")
def rule(cfg, **_):
    """The whole of decision.py."""
    c = Canvas(452, "How it decides", "The whole rule. The score is the average of the four factor scores.")
    c.node(350, 82, 160, 48, ["Do we own it?"], INK, "#fff")
    c.node(130, 172, 190, 48, [f"Score {cfg.buy_score:.0f} or more?"])
    c.node(560, 172, 190, 48, [f"Score below {cfg.sell_score:.0f}?"])
    c.node(210, 266, 210, 48, [f"Market health {cfg.health_stop:.0f} or more?"])
    c.arrow([(350, 106), (225, 106), (225, 172)], "no")
    c.arrow([(510, 106), (655, 106), (655, 172)], "yes")
    c.arrow([(170, 220), (170, 360)], "no")
    c.arrow([(290, 220), (290, 266)], "yes")
    c.arrow([(255, 314), (255, 360)], "no")
    c.arrow([(385, 314), (385, 360)], "yes")
    c.arrow([(605, 220), (605, 360)], "yes")
    c.arrow([(710, 220), (710, 360)], "no")
    c.node(110, 360, 190, 54, ["STAY OUT"], SOFT, "#fff", 15)
    c.node(335, 360, 110, 54, ["BUY"], GREEN, "#fff", 15)
    c.node(550, 360, 110, 54, ["SELL"], RED, "#fff", 15)
    c.node(675, 360, 110, 54, ["HOLD"], BLUE, "#fff", 15)
    return c.svg()


@figure("signs")
def signs(cfg, **_):
    """What market health is made of, and what it does."""
    c = Canvas(330, "What market health is made of", "Three signs, averaged with equal weight.")
    for i, lines in enumerate((["Breadth", "How many stocks are above their 200-day average?"], ["Steadiness", "How quiet is the market, against its own past?"],
                               ["Independence", "Do stocks move on their own news, or together?"])):
        c.node(28, 84 + i * 74, 320, 58, lines)
        c.arrow([(348, 113 + i * 74), (384, 113 + i * 74), (384, 187), (420, 187)] if i != 1 else [(348, 187), (420, 187)])
    c.node(420, 156, 120, 62, ["Health", "0 to 100"], INK, "#fff", 15)
    for y, label, lines, color in ((84, "50 or more", ["Invest fully"], GREEN), (158, f"below {cfg.health_half:.0f}", ["Each sleeve is", "cut to half"], AMBER),
                                   (232, f"below {cfg.health_stop:.0f}", ["Nothing new", "is bought either"], RED)):
        c.node(692, y, 140, 58, lines, color, "#fff")
        c.arrow([(540, 187), (560, 187), (560, y + 29), (692, y + 29)] if y != 158 else [(540, 187), (692, 187)], label)
    return c.svg()


@figure("size")
def size(cfg, **_):
    """The five limits behind every order."""
    c = Canvas(400, "How big is an order?", "Five limits. The smallest one wins.")
    limits = ((f"{cfg.risk_per_stock:.0%} of the sleeve", "lost if the stop is hit"), (f"{cfg.max_weight:.0%} of the sleeve", "in one lot"),
              (f"{cfg.max_weight:.0%} of all our money", "in one stock, all sleeves together"), (f"{cfg.max_volume_share:.0%} of its daily trading", "so the market can absorb it"),
              ("The money left", "in this sleeve"))
    for i, lines in enumerate(limits):
        y = 80 + i * 61
        c.node(28, y, 330, 50, list(lines))
        c.arrow([(358, y + 25), (420, y + 25), (420, 227), (480, 227)] if i != 2 else [(358, 227), (480, 227)])
    c.node(480, 196, 130, 62, ["Smallest", "wins"], INK, "#fff", 15)
    c.arrow([(610, 227), (672, 227)])
    c.node(672, 196, 160, 62, ["Whole shares", "at that day's real price"], GREEN, "#fff", 15)
    return c.svg()


@figure("peek")
def peek(**_):
    """The check behind `python run.py check`."""
    c = Canvas(300, "Delete the future. Does the past change?", "If a trade in 2024 depends on a price from 2025, the two runs will differ.")
    for y, lines in ((92, ["All prices", "2015 to 2026"]), (186, ["The same prices", "everything after 2024 deleted"])):
        c.node(28, y, 210, 62, lines)
        c.arrow([(238, y + 31), (282, y + 31)])
        c.node(282, y, 170, 62, ["Run the system", "until 31 Dec 2024"])
        c.arrow([(452, y + 31), (545, y + 31), (545, 139 if y < 150 else 201)])
    c.node(480, 139, 130, 62, ["Same trades?", "Same money?"], INK, "#fff")
    c.arrow([(610, 170), (640, 170), (640, 123), (712, 123)], "yes")
    c.arrow([(610, 170), (640, 170), (640, 217), (712, 217)], "no")
    c.node(712, 92, 120, 62, ["Honest", "difference Rs 0"], GREEN, "#fff")
    c.node(712, 186, 120, 62, ["Peeking", "find the leak"], RED, "#fff")
    return c.svg()


@figure("modules")
def modules(**_):
    """Which file does what. Start reading at decision.py."""
    c = Canvas(360, "Where things are", "Read decision.py first, then factors.py, then engine.py.")
    c.node(28, 92, 160, 62, ["data.py", "clean prices"])
    c.node(236, 92, 160, 62, ["factors.py", "five factors"], GREEN, "#fff")
    c.node(444, 92, 176, 62, ["decision.py", "one answer, one reason"], GREEN, "#fff")
    c.node(668, 92, 164, 62, ["engine.py", "day by day"], GREEN, "#fff")
    c.node(28, 252, 160, 62, ["config.py, costs.py", "settings, NSE charges"])
    c.node(236, 252, 160, 62, ["report.py, figures.py", "report and pictures"])
    c.node(434, 252, 196, 62, ["evaluate.py, baselines.py", "Sharpe, rivals, luck test"])
    c.node(668, 252, 164, 62, ["experiments.py", "try to break it"])
    for x1, x2 in ((188, 236), (396, 444), (620, 668)):
        c.arrow([(x1, 123), (x2, 123)])
    c.arrow([(730, 154), (730, 220), (532, 220), (532, 252)])
    c.arrow([(770, 154), (770, 252)])
    c.arrow([(434, 283), (396, 283)])
    c.arrow([(790, 314), (790, 336), (316, 336), (316, 314)])
    c.arrow([(108, 252), (108, 186), (694, 186), (694, 154)])
    return c.svg()


@figure("runs")
def runs(results, home, **_):
    """Every use of the held-back years, with the result it gave."""
    c = Canvas(250, "Every use of the held-back years", "The rules were frozen on 27 December 2026. Later runs fix errors. No factor, weight, threshold or limit changed.")
    steps = (("original", "First run", "rules frozen"), ("second", "Second run", "price data corrected"),
             ("third", "Third run", "whole shares, real prices"), ("", "Fourth run", "unfilled orders fixed"))
    c.line(130, 104, 730, 104, GREY, 2)
    for i, (folder, name, change) in enumerate(steps):
        r = json.loads((home / "results" / folder / "locked.json").read_text())["paanch"] if folder else results["locked"]["paanch"]
        x = 130 + i * 200
        c.dot(x, 104, GREEN, 9)
        c.text(x, 140, name, size=14, anchor="middle", weight=700)
        c.text(x, 160, change, color=SOFT, anchor="middle")
        c.text(x, 188, f"{percent(r['return_per_year'], 1)} a year", size=13, anchor="middle", weight=600)
        c.text(x, 208, f"Sharpe {r['sharpe']:.2f}", size=13, anchor="middle")
    c.text(130, 232, "passed 2 of 3 tests", color=GREEN, anchor="middle", weight=600)
    c.text(730, 232, "nothing changed", color=SOFT, anchor="middle")
    return c.svg()
