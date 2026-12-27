// The same rule as paanch/decision.py, so the page can answer "what if" questions.
// tests/test_dashboard.py checks that both give identical answers.
function decide(scores, health, rules) {
  if (scores.some(v => v === null)) return { action: "STAY OUT", score: null, why: "not enough data" };
  const score = scores.reduce((a, b) => a + b, 0) / scores.length;
  const agree = scores.filter(v => v >= 50).length;
  if (score < rules.buy) return { action: "STAY OUT", score, why: "score below " + rules.buy };
  if (agree < rules.agree) return { action: "STAY OUT", score, why: "only " + agree + " of " + scores.length + " factors agree" };
  if (!(health >= rules.stop)) return { action: "STAY OUT", score, why: "good stock, unhealthy market" };
  return { action: "BUY", score, why: agree + " of " + scores.length + " factors agree" };
}
if (typeof module !== "undefined") module.exports = { decide };
