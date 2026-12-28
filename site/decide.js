// The same rule as paanch/decision.py, so the page can answer "what if" questions.
// tests/test_dashboard.py checks that both give identical answers.
function decide(scores, health, rules, held = false) {
  if (scores.some(v => v === null)) return { action: held ? "SELL" : "STAY OUT", score: null, why: "not enough data" };
  const score = scores.reduce((a, b) => a + b, 0) / scores.length;
  if (held) return score < rules.sell ? { action: "SELL", score, why: "score fell below " + rules.sell } : { action: "HOLD", score, why: "score is still " + rules.sell + " or more" };
  if (score < rules.buy) return { action: "STAY OUT", score, why: "score below " + rules.buy };
  if (!(health >= rules.stop)) return { action: "STAY OUT", score, why: "good stock, unhealthy market" };
  return { action: "BUY", score, why: "strong score, healthy market" };
}
// Every stock judged in one week: its name, its scores (null when there is no data) and the decision.
function weekStocks(D, w, rules, held) {
  const read = b => new Uint16Array(Uint8Array.from(atob(b), c => c.charCodeAt(0)).buffer);
  const who = D.whoList ??= read(D.who), marks = D.scoreList ??= read(D.scores), F = D.factors.length, out = [];
  for (let i = 0; i < D.size; i++) {
    const at = (w * D.size + i) * F, s = [...marks.slice(at, at + F)].map(v => v === 65535 ? null : v / 600);
    if (s.every(v => v === null)) continue;
    out.push({ name: D.tickers[who[w * D.size + i]], s, d: decide(s, D.health[w][3], rules, held) });
  }
  return out;
}
if (typeof module !== "undefined") module.exports = { decide, weekStocks };
