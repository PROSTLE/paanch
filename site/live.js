// The pages Today, Stock and News: latest prices, charts and headlines from api/live.py.
// They only show things. The answers come from today.js, written by `python run.py today` with the frozen rules.
const API = (location.protocol === "file:" ? "https://paanch-live.vercel.app" : "") + "/api/live?";
const T = window.TODAY ?? null, NAMES = window.NAMES ?? {}, INDEX = ["NIFTY 50", "SENSEX", "BANK NIFTY"];
const live = { quotes: {}, side: "BUY", stock: null, span: "1Y", kind: "candles", on: new Set(["volume", "average", "trades"]), chart: null, bars: null, news: null, filter: "", source: "" };
const LIMITS = [D.rules.buy, D.rules.sell];
const LAYERS = [["volume", "Volume"], ["average", "200-day average"], ["high", "52-week high"], ["score", "Paanch score"], ["trades", "Paanch's trades"]];
const SPANS = { "1M": 31, "6M": 183, "1Y": 366, "3Y": 1096, "5Y": 1830 };
const safe = s => String(s ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const rupee = v => v == null ? "" : "\u20b9" + v.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const move1 = x => x == null ? "" : `<span class="move ${x < 0 ? "dn" : "up"}">${x < 0 ? "\u25bc" : "\u25b2"} ${Math.abs(x * 100).toFixed(2)}%</span>`;
const company = t => NAMES[t] || t;
const row = t => T?.stocks.find(r => r.t === t);
const kept = new Map();
async function ask(query, keep = 60) {
  const old = kept.get(query);
  if (old && Date.now() - old.at < keep * 1000) return old.body;
  const r = await fetch(API + new URLSearchParams(query)), body = await r.json();
  if (!r.ok) throw new Error(body.error || "No answer");
  kept.set(query, { at: Date.now(), body });
  return body;
}
function ago(s) {
  const m = Math.max(1, Math.round((Date.now() / 1000 - s) / 60));
  return m < 60 ? m + " min ago" : m < 1440 ? Math.round(m / 60) + " h ago" : day(new Date(s * 1000 + 19800000).toISOString().slice(0, 10));
}
const clock = s => new Date(s * 1000).toLocaleString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });
function spark(line, change) {
  if (!line || line.length < 3) return "";
  const lo = Math.min(...line), hi = Math.max(...line), W = 84, H = 26;
  return `<svg class="spark" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" aria-hidden="true"><polyline fill="none" stroke="${change < 0 ? "#e11d48" : "var(--us)"}" stroke-width="1.6" stroke-linejoin="round" points="${line.map((v, i) => (i / (line.length - 1) * W).toFixed(1) + "," + (H - 2 - (v - lo) / (hi - lo || 1) * (H - 4)).toFixed(1)).join(" ")}"/></svg>`;
}

// ---- search, on both pages
function finder(input, list) {
  let at = 0, hits = [];
  const close = () => { list.hidden = true; input.setAttribute("aria-expanded", "false"); };
  const go = t => { input.value = ""; close(); input.blur(); openStock(t); };
  const draw = () => {
    const q = input.value.trim().toUpperCase();
    hits = !q ? [] : Object.keys(NAMES).map(t => [t, t === q ? 0 : t.startsWith(q) ? 1 : NAMES[t].toUpperCase().startsWith(q) ? 2 : (t + " " + NAMES[t].toUpperCase()).includes(q) ? 3 : 9])
      .filter(h => h[1] < 9).sort((a, b) => a[1] - b[1] || !!row(b[0]) - !!row(a[0]) || a[0].length - b[0].length).slice(0, 8).map(h => h[0]);
    at = Math.min(at, Math.max(0, hits.length - 1)); list.hidden = !q; input.setAttribute("aria-expanded", String(!!q));
    list.innerHTML = hits.map((t, i) => `<button role="option" aria-selected="${i === at}" data-t="${safe(t)}"><span><b>${safe(t)}</b><small>${safe(NAMES[t])}</small></span>${row(t) ? badge(row(t).new) : ""}</button>`).join("") || `<p class="cap">No NSE stock with that name.</p>`;
  };
  input.oninput = () => { at = 0; draw(); };
  input.onfocus = draw;
  input.onkeydown = e => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); at = Math.max(0, Math.min(hits.length - 1, at + (e.key === "ArrowDown" ? 1 : -1))); draw(); }
    if (e.key === "Enter" && hits[at]) go(hits[at]);
    if (e.key === "Escape") close();
  };
  list.onpointerdown = e => { const b = e.target.closest("button"); if (b) { e.preventDefault(); go(b.dataset.t); } };
  input.onblur = close;
}
finder($("find1"), $("hits1")); finder($("find2"), $("hits2"));
function openStock(t) { live.stock = t; page = "stock"; show(); scrollTo(0, 0); }

// ---- today
const listed = () => live.side === "SELL" ? T.stocks.filter(r => r.owned === "SELL").reverse() : T.stocks.filter(r => r.new === live.side);
function today() {
  if (!T) { $("todayword").textContent = "Run `python run.py today` once to get this week's answers."; return; }
  const n = a => T.stocks.filter(r => r.new === a).length, h = T.health.health;
  $("todayword").innerHTML = `Five factors, the 200 most traded NSE stocks, at the close of <b>${day(T.day)}</b>. The latest prices and news are only for reading.`;
  $("side").innerHTML = [["BUY", `Buy ${n("BUY")}`], ["STAY OUT", `Stay out ${n("STAY OUT")}`], ["SELL", `Sell if you own it ${T.stocks.filter(r => r.owned === "SELL").length}`]].map(([k, v]) => `<button data-side="${k}" aria-pressed="${k === live.side}">${v}</button>`).join("");
  $("mood").innerHTML = `<div class="row" style="margin-top:12px"><div class="big">${Math.round(h)}<small> / 100</small></div>${h < D.rules.stop ? `<span class="badge bad">Stay out</span>` : h < D.rules.half ? `<span class="badge care">Careful</span>` : `<span class="badge good">Healthy</span>`}</div><div class="band"><i style="left:${h}%"></i></div><p class="cap">${h < D.rules.stop ? "No new buys this week." : h < D.rules.half ? "The money is cut to half, a quarter of it each week." : "Free to invest fully."}</p>`
    + meter("Breadth: stocks above their 200-day average", T.health.breadth) + meter("Steadiness: how quiet the market is", T.health.steadiness) + meter("Independence: stocks moving on their own", T.health.independence);
  const q = T.since;
  if (q) {
    const rows = [[`Paanch's ${q.buys} BUYs`, q.paanch, "var(--us)"], ["All 200 stocks", q.all, "var(--equal)"], ["NIFTY 50", q.nifty, "var(--nifty)"]], lo = Math.min(0, ...rows.map(r => r[1])), hi = Math.max(0, ...rows.map(r => r[1])), at = v => (v - lo) / (hi - lo || 1) * 100;
    $("sincecard").hidden = false;
    $("sinceword").textContent = `The backtest stops on ${day(q.start)}. This is what its BUYs of that day did by ${day(q.end)}.`;
    $("since").className = "bars"; $("since").style.setProperty("--zero", at(0) + "%");
    $("since").innerHTML = rows.map(([n, v, c]) => `<div><span>${n}</span><i><u style="left:${Math.min(at(0), at(v))}%;width:${Math.abs(at(v) - at(0))}%;background:${c}"></u></i><b>${v > 0 ? "+" : ""}${pct(v)}</b></div>`).join("");
    $("sincecare").textContent = `Average of each group, bought at the next open, before costs. ${q.up} of the ${q.buys} rose. A few weeks is a good sign, not proof.`;
  }
  prices(); indices(); feed($("todaynews"), 7);
}
function prices() {
  const rows = listed(), seen = rows.slice(0, 60);
  const draw = () => $("todaylist").innerHTML = `<tr><th>Stock</th><th class="n">Score</th><th class="n wide">Today's move</th><th class="n">Price</th></tr>` + seen.map(r => {
    const q = live.quotes[r.t];
    return `<tr tabindex="0" data-n="${safe(r.t)}"><td><b>${safe(r.t)}</b> ${badge(live.side === "SELL" ? "SELL" : r.new)}<div class="cap">${safe(company(r.t))}</div></td><td class="n"><b>${r.score == null ? "\u2013" : mark(r.score, LIMITS)}</b></td><td class="n wide">${spark(q?.line, q?.change)}</td><td class="n">${q ? rupee(q.price) + "<br>" + move1(q.change) : `<span class="cap">${live.down ? "\u2013" : "loading"}</span>`}</td></tr>`;
  }).join("") + (rows.length > seen.length ? `<tr><td colspan="4" class="cap">The first 60 of ${rows.length}. Search for any other stock above.</td></tr>` : "");
  draw();
  const need = seen.map(r => r.t);
  ask({ quotes: need.join(",") }).then(q => { Object.assign(live.quotes, q); live.down = false; draw(); const last = Math.max(...Object.values(q).map(x => x.time)); $("asof").textContent = last > 0 ? `Prices of ${clock(last)}, from Yahoo Finance` : ""; })
    .catch(e => { live.down = true; draw(); $("asof").textContent = offline(e); });
}
const offline = e => location.protocol === "file:" || !navigator.onLine ? "Latest prices and news need the internet." : e.message;
function indices() {
  const draw = q => $("indices").innerHTML = INDEX.map(n => { const x = q?.[n]; return `<div class="card"><div class="name">${n}</div><div class="row" style="flex-wrap:nowrap"><b>${x ? x.price.toLocaleString("en-IN", { maximumFractionDigits: 0 }) : "\u2013"}</b>${x ? spark(x.line, x.change) : ""}</div>${x ? move1(x.change) : ""}</div>`; }).join("");
  draw(live.index);
  ask({ quotes: INDEX.join(",") }).then(q => draw(live.index = q)).catch(() => {});
}
$("side").onclick = e => { const b = e.target.closest("button"); if (b) { live.side = b.dataset.side; today(); } };
const openRow = e => { const r = e.target.closest("tr[data-n]"); if (r && (e.type === "click" || e.key === "Enter")) openStock(r.dataset.n); };
$("todaylist").onclick = openRow; $("todaylist").onkeydown = openRow;

// ---- news
const headline = r => `<li><a href="${safe(r.link)}" target="_blank" rel="noopener noreferrer">${safe(r.title)}</a><div class="cap">${safe(r.source)} \u00b7 ${ago(r.time)}</div></li>`;
function feed(box, most) {
  const draw = () => box.innerHTML = live.news.slice(0, most).map(headline).join("");
  if (live.news) draw(); else box.innerHTML = `<li class="cap">Loading headlines</li>`;
  return ask({ news: "market" }, 300).then(n => { live.news = n; draw(); }).catch(e => { if (!live.news) box.innerHTML = `<li class="cap">${safe(offline(e))}</li>`; });
}
function news() {
  const draw = () => {
    const all = live.news ?? [], q = live.filter.toLowerCase(), from = [...new Set(all.map(r => r.source))], rows = all.filter(r => (!live.source || r.source === live.source) && r.title.toLowerCase().includes(q));
    $("newsfrom").innerHTML = ["", ...from].map(s => `<button data-s="${safe(s)}" aria-pressed="${s === live.source}">${safe(s || "All")}</button>`).join("");
    $("newslist").innerHTML = rows.map(headline).join("") || `<li class="cap">No headline with that word.</li>`;
  };
  $("newsfind").oninput = e => { live.filter = e.target.value.trim(); draw(); };
  $("newsfrom").onclick = e => { const b = e.target.closest("button"); if (b) { live.source = b.dataset.s; draw(); } };
  feed($("newslist"), 40).then(() => live.news && draw());
}

// ---- one stock
let library;
const charts = () => library ??= new Promise((ok, no) => { const s = document.createElement("script"); s.src = "vendor/lightweight-charts.js"; s.onload = () => ok(window.LightweightCharts); s.onerror = no; document.head.append(s); });
function lots(t) {
  const out = Object.values(D.periods).flatMap(p => p.trades).filter(r => r[0] === t).sort((a, b) => a[1] < b[1] ? -1 : 1);
  return out.map(r => ({ from: r[1], to: r[2], gain: r[3], open: r[5].startsWith("still open"), why: r[4], end: r[5] }));
}
// Its score in every week it was among the 200, from November 2016 to the newest answers
function scoreLine(t) {
  weekStocks(D, 0, D.rules, false);
  const id = D.tickers.indexOf(t), F = D.factors.length, out = [];
  if (id >= 0) for (let w = 0; w < D.weeks.length; w++) for (let i = 0; i < D.size; i++) {
    const k = w * D.size + i, s = D.scoreList.subarray(k * F, k * F + F);
    if (D.whoList[k] === id && s.every(v => v !== 65535)) { out.push({ time: D.weeks[w], value: s.reduce((a, b) => a + b, 0) / F / 600 }); break; }
  }
  const now = row(t); if (now?.score != null && T.day > (out.at(-1)?.time ?? "")) out.push({ time: T.day, value: now.score });
  return out;
}
function stock() {
  const t = live.stock ??= T?.stocks[0]?.t ?? "TITAN", r = row(t), mine = lots(t);
  location.hash = "stock=" + encodeURIComponent(t);
  const score = r?.score ?? 0, C = 2 * Math.PI * 30, col = { good: "var(--us)", bad: "#e11d48", "": "var(--faint)" }[TONE[r?.new] ?? ""];
  $("stockhead").innerHTML = `<div class="row" style="flex-wrap:nowrap;align-items:flex-start"><div><div class="row" style="justify-content:flex-start;gap:8px 12px"><h1>${safe(company(t))}</h1>${r ? badge(r.new) : ""}</div><p class="cap">${safe(t)}, NSE</p><div class="price" id="stockprice">&nbsp;</div></div>
    ${r ? `<div class="ring" role="img" aria-label="Score ${score.toFixed(0)} of 100"><svg viewBox="0 0 72 72"><circle cx="36" cy="36" r="30" fill="none" stroke="var(--hair)" stroke-width="7"/><circle cx="36" cy="36" r="30" fill="none" stroke="${col}" stroke-width="7" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - score / 100)}"/></svg><span>${mark(score, LIMITS)}</span></div>` : ""}</div>`;
  $("stockwhy").innerHTML = r ? `<h2>Why ${r.new}?</h2><p class="lead">${safe(r.why[0].toUpperCase() + r.why.slice(1))}. If you already own it: <b>${r.owned}</b>.</p><div class="pair">${T.factors.map((f, i) => meter(QUESTION[f], r.s[i])).join("")}${meter(QUESTION.market_health, T.health.health)}</div><p class="cap" style="margin-top:14px">Scores compare it with the other 199 stocks at the close of ${day(T.day)}.</p>`
    : `<h2>No answer for this one</h2><p class="lead">Paanch judges only the 200 most traded stocks of the week, and this one is not among them. The chart and the news still work.</p>`;
  $("stocktrades").innerHTML = mine.length ? `<h2>What Paanch did with it</h2><p class="lead">In the test, November 2016 to November 2026.</p><div class="list" style="max-height:300px"><table>${`<tr><th>Bought</th><th>Sold</th><th class="n">Result</th></tr>` + [...mine].reverse().map(l => `<tr><td>${day(l.from)}<div class="cap">${safe(l.why)}</div></td><td>${l.open ? "Still open" : day(l.to)}<div class="cap">${safe(l.end)}</div></td><td class="n"><span class="badge ${l.gain > 0 ? "good" : "bad"}">${l.gain > 0 ? "+" : ""}${pct(l.gain)}</span></td></tr>`).join("")}</table></div>`
    : `<h2>What Paanch did with it</h2><p class="lead" style="margin-bottom:0">It never bought this stock in the test.</p>`;
  $("spans").innerHTML = Object.keys(SPANS).map(s => `<button data-span="${s}" aria-pressed="${s === live.span}">${s}</button>`).join("");
  $("kinds").innerHTML = [["candles", "Candles"], ["line", "Line"]].map(([k, n]) => `<button data-kind="${k}" aria-pressed="${k === live.kind}">${n}</button>`).join("");
  $("layers").innerHTML = LAYERS.map(([k, n]) => `<button class="pill" data-layer="${k}" aria-pressed="${live.on.has(k)}">${n}</button>`).join("");
  $("stocknews").innerHTML = `<li class="cap">Loading headlines</li>`;
  ask({ news: t, name: NAMES[t] ?? "" }, 900).then(n => { if (live.stock === t) $("stocknews").innerHTML = n.slice(0, 8).map(headline).join("") || `<li class="cap">No headlines about it in the last 30 days.</li>`; }).catch(e => { if (live.stock === t) $("stocknews").innerHTML = `<li class="cap">${safe(offline(e))}</li>`; });
  live.bars = null; $("canvas").innerHTML = `<p class="cap wait">Loading prices</p>`; $("readout").innerHTML = "&nbsp;";
  Promise.all([ask({ chart: t, range: "5y" }, 300), charts()]).then(([c]) => { if (live.stock !== t) return; live.bars = c; priceline(); picture(); })
    .catch(e => { if (live.stock === t) $("canvas").innerHTML = `<p class="cap wait">${safe(offline(e))}</p>`; });
  ask({ quotes: t }).then(q => { if (live.stock === t && q[t]) { live.quotes[t] = q[t]; priceline(); } }).catch(() => {});
}
function priceline() {
  const q = live.quotes[live.stock], c = live.bars, p = q?.price ?? c?.price; if (p == null) return;
  const hi = c && Math.max(c.high52 ?? 0, p), lo = c?.low52;
  $("stockprice").innerHTML = `<b>${rupee(p)}</b> ${q ? move1(q.change) : ""}<span class="cap">${clock(q?.time ?? c.time)}</span>` + (hi && lo ? `<div class="reach"><span class="cap">52-week low ${rupee(lo)}</span><span class="track"><i style="left:${Math.max(0, Math.min(100, (p - lo) / (hi - lo) * 100))}%"></i></span><span class="cap">high ${rupee(hi)}</span></div>` : "");
}
function picture() {
  const L = window.LightweightCharts, box = $("canvas"), b = live.bars.bars; live.chart?.remove(); live.chart = null; box.innerHTML = "";
  if (!b.length) { box.innerHTML = `<p class="cap wait">No prices for this stock.</p>`; return; }
  const has = k => live.on.has(k), score = has("score") ? scoreLine(live.stock).filter(p => p.time >= b[0][0]) : [];
  const c = live.chart = L.createChart(box, { autoSize: true, layout: { background: { color: "transparent" }, textColor: "#6b7280", fontFamily: getComputedStyle(document.body).fontFamily, fontSize: 12 },
    grid: { vertLines: { color: "#f3f4f6" }, horzLines: { color: "#f3f4f6" } }, rightPriceScale: { borderVisible: false, scaleMargins: { top: .08, bottom: has("volume") || score.length ? .28 : .06 } },
    timeScale: { borderVisible: false, rightOffset: 4 }, crosshair: { mode: 0 }, localization: { priceFormatter: v => v < 0 ? "" : v.toLocaleString("en-IN", { maximumFractionDigits: 2 }) } });
  const main = live.kind === "candles" ? c.addCandlestickSeries({ upColor: "#059669", downColor: "#e11d48", wickUpColor: "#059669", wickDownColor: "#e11d48", borderVisible: false }) : c.addAreaSeries({ lineColor: "#059669", topColor: "rgba(5,150,105,.22)", bottomColor: "rgba(5,150,105,0)", lineWidth: 2 });
  main.setData(b.map(([time, open, high, low, close]) => live.kind === "candles" ? { time, open, high, low, close } : { time, value: close }));
  if (has("volume")) {
    const v = c.addHistogramSeries({ priceScaleId: "vol", priceFormat: { type: "volume" }, lastValueVisible: false, priceLineVisible: false });
    c.priceScale("vol").applyOptions({ scaleMargins: { top: .8, bottom: 0 } });
    v.setData(b.map(x => ({ time: x[0], value: x[5], color: x[4] >= x[1] ? "rgba(5,150,105,.28)" : "rgba(225,29,72,.25)" })));
  }
  if (has("average")) {
    let sum = 0; const pts = []; b.forEach((x, i) => { sum += x[4]; if (i >= 200) sum -= b[i - 200][4]; if (i >= 199) pts.push({ time: x[0], value: sum / 200 }); });
    c.addLineSeries({ color: "#2563eb", lineWidth: 1.5, lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false }).setData(pts);
  }
  if (has("high")) c.addLineSeries({ color: "#d97706", lineWidth: 1.5, lineStyle: 2, lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: false })
    .setData(b.map((x, i) => ({ time: x[0], value: Math.max(...b.slice(Math.max(0, i - 251), i + 1).map(y => y[2])) })).slice(251));
  if (score.length) {
    // one line for each unbroken run: in some weeks the stock is not among the 200 and has no score
    const days = new Set(b.map(x => x[0])), runs = [[]];
    for (const p of score.filter(p => days.has(p.time))) { const last = runs.at(-1).at(-1); if (last && Date.parse(p.time) - Date.parse(last.time) > 21 * 864e5 && p.time !== T?.day) runs.push([]); runs.at(-1).push(p); }
    runs.forEach((run, i) => {
      const line = c.addLineSeries({ color: "#7c3aed", lineWidth: 2, priceScaleId: "score", lastValueVisible: false, priceLineVisible: false, crosshairMarkerVisible: i === runs.length - 1, autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }) });
      line.setData(run);
      if (!i) line.createPriceLine({ price: D.rules.buy, color: "#a78bfa", lineStyle: 2, lineWidth: 1, axisLabelVisible: false, title: "buy at 75" });
    });
    c.priceScale("score").applyOptions({ scaleMargins: { top: .76, bottom: .02 } });
  }
  if (has("trades")) {
    // the money is in four parts, so one idea is often bought in several weeks. Show one arrow for each group.
    const days = b.map(x => x[0]), all = lots(live.stock), marks = [];
    for (const side of ["B", "S"]) for (const d of all.filter(l => side === "B" || !l.open).map(l => side === "B" ? l.from : l.to).filter(d => d >= days[0]).sort()) {
      const last = marks.at(-1), time = days.find(x => x >= d);
      if (time && !(last?.side === side && Date.parse(time) - Date.parse(last.until) < 40 * 864e5)) marks.push({ side, time, until: time }); else if (last) last.until = time;
    }
    main.setMarkers(marks.sort((x, y) => x.time < y.time ? -1 : x.time > y.time ? 1 : 0).map(m => ({ time: m.time, position: m.side === "B" ? "belowBar" : "aboveBar", color: m.side === "B" ? "#047857" : "#111827", shape: m.side === "B" ? "arrowUp" : "arrowDown", text: m.side === "B" ? "Buy" : "Sell" })));
  }
  const scores = scoreLine(live.stock), read = i => { const x = b[i], s = scores.filter(p => p.time <= x[0]).at(-1), then = b[i - 1]?.[4];
    $("readout").innerHTML = `<b>${day(x[0])}</b> <span>Open ${rupee(x[1])}</span><span>High ${rupee(x[2])}</span><span>Low ${rupee(x[3])}</span><span>Close ${rupee(x[4])}</span>${then ? move1(x[4] / then - 1) : ""}<span>Volume ${x[5].toLocaleString("en-IN", { notation: "compact" })}</span>${s ? `<span>Score ${mark(s.value, LIMITS)}</span>` : ""}`; };
  const place = new Map(b.map((x, i) => [x[0], i]));
  c.subscribeCrosshairMove(e => read(place.get(typeof e.time === "string" ? e.time : "") ?? b.length - 1)); read(b.length - 1); zoom();
}
function zoom() {
  const b = live.bars?.bars; if (!b?.length || !live.chart) return;
  const from = new Date(Date.parse(b.at(-1)[0]) - SPANS[live.span] * 864e5).toISOString().slice(0, 10), i = b.findIndex(x => x[0] >= from);
  live.chart.timeScale().setVisibleLogicalRange({ from: i, to: b.length + 3 });
}
$("stockbar").onclick = e => {
  const { span, kind, layer } = e.target.dataset;
  if (span) live.span = span; if (kind) live.kind = kind;
  if (layer) live.on.has(layer) ? live.on.delete(layer) : live.on.add(layer);
  for (const b of $("stockbar").querySelectorAll("button")) b.setAttribute("aria-pressed", String(b.dataset.span ? b.dataset.span === live.span : b.dataset.kind ? b.dataset.kind === live.kind : live.on.has(b.dataset.layer)));
  if (span) zoom(); else if ((kind || layer) && live.bars) picture();
};
DRAW.today = today; DRAW.stock = stock; DRAW.news = news;
// a link can open one stock or one page: #stock=TITAN, #news
function fromLink() { const [p, t] = decodeURIComponent(location.hash.slice(1)).split("="); if (p === "stock" && NAMES[t] !== undefined) { live.stock = t; page = "stock"; return true; } if (SECTIONS.includes(p)) { page = p; return true; } }
fromLink();
addEventListener("hashchange", () => { const was = page + live.stock; if (fromLink() && was !== page + live.stock) show(); });
setInterval(() => { if (document.hidden) return; if (page === "today") { kept.clear(); prices(); indices(); } }, 90000);
