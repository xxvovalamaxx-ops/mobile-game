const { Street: S } = require('../street.js'); const { P, pick } = require('./run.js'); const { Lives } = require('../lives.js');
// every thing you do: did a mark within 3 nights trace back to it?
const st = {}; for (let k = 0; k < 400; k++) { const W = S.make(40000 + k), r = Lives.rng(k); const acts = {}; const N = 10; for (let n = 0; n < N + 3; n++) { const from = W.ev.length; if (n < N) P.ordinary(W, r); for (let i = from; i < W.ev.length; i++) if (W.ev[i].by === 'you') { const t = W.ev[i].text.replace(/\d[AB]/g, 'X').replace(/floor \d/, '').replace(/ slowly| in a hurry| with a key/, ''); acts[i] = { t, n, used: null }; } S.night(W);
    W.marks.forEach(m => S.causes(W, m.ev).forEach(e => { const a = acts[e.id]; if (a && a.used == null && n - a.n <= 2) a.used = n - a.n; })); 
    // events, too: not only marks
  } Object.values(acts).forEach(a => { const o = st[a.t] = st[a.t] || { n: 0, u: 0, first: 0 }; o.n++; if (a.used != null) { o.u++; if (a.used === 0) o.first++; } }); }
for (const t in st) console.log(t.padEnd(60), 'n', st[t].n, 'left a mark within 3 nights', (100 * st[t].u / st[t].n).toFixed(0) + '%', 'same night', (100 * st[t].first / st[t].n).toFixed(0) + '%');
