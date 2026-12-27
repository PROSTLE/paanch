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
if (typeof module !== "undefined") module.exports = { decide };
