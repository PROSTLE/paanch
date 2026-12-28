// The brain of brain/brain.py, thinking again in the browser from the same memories.
// tests/test_brain.py checks that it expects the same as the Python one.
function makeBrain(D, B) {
  const read = (b, Kind) => new Kind(Uint8Array.from(atob(b), c => c.charCodeAt(0)).buffer);
  const who = D.whoList ??= read(D.who, Uint16Array), marks = D.scoreList ??= read(D.scores, Uint16Array), size = D.size, F = D.factors.length;
  const edges = read(B.edges, Int16Array), expected = read(B.expected, Int32Array), NOTHING = -32768, room = B.weeks.length * size;
  const at = B.weeks.map(d => D.weeks.indexOf(d));            // the same week in the page's list
  const S = Array.from({ length: F }, () => new Float64Array(room)), edge = new Float64Array(room), week = new Int32Array(room), stock = new Int32Array(room), upTo = [0];
  let n = 0;
  for (let w = 0; w < B.weeks.length; w++) {                  // one memory for each stock of each finished week
    for (let i = 0; i < size; i++) {
      const e = edges[w * size + i], from = (at[w] * size + i) * F;
      if (e === NOTHING) continue;
      for (let k = 0; k < F; k++) S[k][n] = marks[from + k];
      edge[n] = e / 1e4; week[n] = w; stock[n] = who[at[w] * size + i]; n++;
    }
    upTo.push(n);
  }
  const cap = e => Math.max(-B.rules.cap, Math.min(B.rules.cap, e)), count = w => upTo[B.known[w]];      // memories finished by week w

  // The most similar memories known in week w, nearest first, and what they add up to.
  function recall(scores, w) {
    const all = count(w), want = Math.max(B.rules.at_least, Math.floor(B.rules.similar * all));
    if (B.known[w] < B.rules.first) return null;                // too young to say anything
    const far = new Float64Array(all);
    for (let i = 0; i < all; i++) { let d = 0; for (let k = 0; k < F; k++) { const x = S[k][i] - scores[k]; d += x * x; } far[i] = d; }
    const reach = far.slice().sort()[want - 1], found = [];
    for (let i = 0; i < all; i++) if (far[i] <= reach) found.push(i);
    const sum = found.reduce((t, i) => t + cap(edge[i]), 0);
    return { found: found.sort((a, b) => far[a] - far[b] || b - a), expected: sum / found.length, beat: found.filter(i => edge[i] > 0).length / found.length,
      stocks: new Set(found.map(i => stock[i])).size };
  }
  // Every stock of week w: what the brain expected, and the scores all three sides give it.
  function judge(w) {
    const rows = [];
    for (let i = 0; i < size; i++) {
      const from = (at[w] * size + i) * F, s = [...marks.slice(from, from + F)];
      if (s.includes(65535)) continue;
      const e = edges[w * size + i];
      rows.push({ name: D.tickers[who[at[w] * size + i]], s, paanch: s.reduce((a, b) => a + b, 0) / F / 600, expected: expected[w * size + i] / 1e8, edge: e === NOTHING ? null : e / 1e4 });
    }
    const best = [...rows].sort((a, b) => b.paanch - a.paanch).map(r => r.paanch), hand = (order, key) => [...rows].sort(order).forEach((r, i) => { r[key] = best[i]; r[key + "Place"] = i + 1; });
    const ranks = f => { const o = [...rows].sort((a, b) => f(a) - f(b)), m = new Map(); for (let i = 0; i < o.length;) { let j = i; while (j < o.length && f(o[j]) === f(o[i])) j++; for (let k = i; k < j; k++) m.set(o[k], (i + j + 1) / 2); i = j; } return m; };
    const a = ranks(r => r.expected), b = ranks(r => r.paanch), v = B.vote[w];
    rows.forEach(r => { r.both = v * a.get(r) + (1 - v) * b.get(r); });
    hand((x, y) => y.expected - x.expected || y.paanch - x.paanch, "brain");
    hand((x, y) => y.both - x.both || y.paanch - x.paanch, "team");
    return rows;
  }
  // The landscape: what memories near each pair of scores did on average, pulled to zero while there are few.
  const G = 17, WIDE = 10 * 600;
  function landscape(a, b) {
    const top = new Float64Array(G * G), low = new Float64Array(G * G), saved = new Map(); let done = 0;
    return w => {
      const goal = B.known[w];
      if (goal < done) { const key = Math.floor(goal / 26) * 26, old = saved.get(key); done = key; top.set(old ? old[0] : new Float64Array(G * G)); low.set(old ? old[1] : new Float64Array(G * G)); if (!old) done = 0; }
      for (; done < goal; done++) {
        if (done % 26 === 0) saved.set(done, [top.slice(), low.slice()]);
        for (let i = upTo[done]; i < upTo[done + 1]; i++) {
          const wide = [], e = cap(edge[i]);
          for (let y = 0; y < G; y++) { const q = (S[b][i] - y * 60000 / (G - 1)) / WIDE; wide.push(Math.exp(-q * q / 2)); }
          for (let x = 0; x < G; x++) { const q = (S[a][i] - x * 60000 / (G - 1)) / WIDE, h = Math.exp(-q * q / 2); if (h > .01) for (let y = 0; y < G; y++) { const z = h * wide[y]; top[x * G + y] += z * e; low[x * G + y] += z; } }
        }
      }
      return Array.from(top, (t, i) => t / (low[i] + 150));
    };
  }
  return { G, S, edge, week, stock, count, recall, judge, landscape, names: D.tickers, total: n };
}
if (typeof module !== "undefined") module.exports = { makeBrain };
