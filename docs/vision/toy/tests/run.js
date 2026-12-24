const { Street: S } = require('../street.js');
const { Lives } = require('../lives.js');
// four people: one only sleeps, one careful, one ordinary, one careless
const P = {
  sleeper() {},
  careful(W, r) { const f = pick(W, r); S.Do.enter(W, f, true); S.Do.take(W, f, 0); S.Do.leave(W, f, false); if (W.weather.frost && r() < .5) S.Do.stove(W, true); S.Do.bar(W, 'chair'); if (W.street.open) S.Do.street(W, false); },
  ordinary(W, r) { for (let i = 0; i < 2; i++) { const f = pick(W, r); S.Do.enter(W, f, r() < .6); S.Do.take(W, f, i); if (r() < .15) S.Do.glass(W, f); if (r() < .15 && W.flats[f].chair.at === f) S.Do.chair(W, f, 1); S.Do.leave(W, f, r() < .4); } if (r() < .4) S.Do.stove(W, true); if (r() < .6) S.Do.bar(W, 'chair'); if (r() < .2) S.Do.street(W, true); },
  careless(W, r) { for (let i = 0; i < 3; i++) { const f = pick(W, r); S.Do.enter(W, f, false); S.Do.take(W, f, i); if (r() < .5) S.Do.glass(W, f); if (r() < .3 && W.flats[f].chair.at === f) S.Do.chair(W, f, 1); S.Do.leave(W, f, true); } S.Do.stove(W, true); S.Do.street(W, true); },
};
P.mender = function (W, r) { const F = Object.values(W.flats).filter(f => f.no !== '1A'); const t = F.find(f => f.tap) || F.find(f => f.roof) || F.filter(f => f.glass !== 'shut').sort((a, b) => b.wet - a.wet)[0] || F.filter(f => f.wet > .9).sort((a, b) => b.wet - a.wet)[0]; if (W.street.open) S.Do.street(W, false); if (!t) { S.Do.bar(W, 'chair'); return; } S.Do.enter(W, t.no, true); if (t.tap) S.Do.tap(W, t.no); if (t.roof) S.Do.roof(W, t.no); if (t.glass !== 'shut') S.Do.mend(W, t.no); S.Do.leave(W, t.no, false); S.Do.bar(W, 'chair'); };
P.trapper = function (W, r) { const up = W.res.filter(x => ['drifter', 'thin'].includes(x.form)); if (up.length) { const t = Object.values(W.flats).filter(f => f.no !== '1A' && !W.res.some(x => x.at === f.no && x.form !== 'dry')).sort((a, b) => a.wet - b.wet + (Math.abs(S.lv(a.no) - S.lv(up[0].at)) - Math.abs(S.lv(b.no) - S.lv(up[0].at))) * .8)[0]; if (t) { S.Do.enter(W, t.no, true); S.Do.heat(W, t.no); S.Do.leave(W, t.no, true); } } S.Do.bar(W, 'chair'); };
// the whole loop: three visits a day. reads homes, wakes the dry ones, mends before rain, bars doors. skill = how often the guess is right
const saver = skill => function (W, r) { const D = S.Day; W.left = 3; W.water = 1; W.stuff = W.stuff == null ? 1 : W.stuff; let bar = false;
  for (let k = 0; k < 3 && W.left > 0; k++) { const up = no => W.res.some(x => x.at === no && ['drifter', 'thin', 'heavy'].includes(x.form) && !W.known[x.home]);
    const dry = W.res.filter(x => x.form === 'dry' && x.clean && W.flats[x.at] && !up(x.at)).sort((a, b) => b.m - a.m); const know = dry.find(x => W.known[x.home]); const leak = Object.values(W.flats).filter(f => f.no !== '1A' && (f.roof || f.glass !== 'shut' || f.tap) && !up(f.no)).sort((a, b) => (b.roof ? 3 : 0) - (a.roof ? 3 : 0) + b.wet - a.wet)[0];
    let t = know ? know.at : W.weather.rain && leak && W.stuff > 0 ? leak.no : dry[0] ? dry[0].home : leak ? leak.no : null; if (!t || t === '1A' || up(t)) { const o = Object.keys(W.flats).filter(n => n !== '1A' && !up(n) && !W.flats[n].seen); t = o[0]; } if (!t) break;
    D.go(W, t); if (!W.in) break; const f = W.flats[t]; if (f.tap) D.fix(W, 'tap'); if (f.roof && W.stuff > 0) D.fix(W, 'roof'); if (f.glass !== 'shut' && W.stuff > 0) D.fix(W, 'window');
    if (!W.known[t] && W.res.some(x => x.home === t) ) D.guess(W, r() < skill); const z = W.res.find(x => x.at === t && (x.form === 'dry' ? x.clean : true) && W.known[x.home]); if (z && W.in && W.water) D.glass(W, z.id); if (W.in) D.shut(W); }
  S.Do.bar(W, 'chair'); if (W.weather.rain && W.stuff > 0) { W.stuff--; S.Do.barStreet(W); } W.in = null; };
P.saver = saver(.8); P.unsure = saver(.45); P.slow = function (W, r) { if (r() < .5) saver(.6)(W, r); };
function pick(W, r) { const k = Object.keys(W.flats).filter(x => x !== '1A'); return k[Math.floor(r() * k.length)]; }
module.exports = { P, pick };
if (require.main === module) {
  const N = +process.argv[2] || 400, D = 20;
  const t0 = process.hrtime.bigint(); let nights = 0;
  for (const p in P) { const s = { marks: 0, quiet: 0, len: {}, you: 0, door: 0, inn: 0, kinds: {}, forms: {}, rules: {}, nocause: 0, long: 0, awake: 0, sig: {}, won: 0, wonAt: 0 }; const awakeBy = Array(D + 1).fill(0), markBy = Array(D + 1).fill(0);
    for (let k = 0; k < N; k++) { const W = S.make(1000 + k); const r0 = Lives.rng(k * 7 + 3), r = () => r0() ;
      for (let n = 1; n <= D; n++) { P[p](W, r); S.night(W); nights++; s.marks += W.marks.length; markBy[n] += W.marks.length; if (!W.marks.length) s.quiet++; let any = false;
        W.marks.forEach(m => { if (m.ev == null) { s.nocause++; return; } const c = S.chain(W, m.ev); s.len[Math.min(9, c.length)] = (s.len[Math.min(9, c.length)] || 0) + 1; if (m.you) s.you++; const rec = c.filter(e => e.night >= W.night - 2); const rs = new Set(rec.map(e => e.rule)); if (rs.size >= 3 && rec[0].by === 'you') { any = true; const g = rec.map(e => e.rule).filter((x, i, a) => x !== a[i - 1]).join('>') + ':' + m.kind.replace(/\d.*/, ''); s.sig[g] = (s.sig[g] || 0) + 1; } s.kinds[m.kind.replace(/\d.*/, '')] = (s.kinds[m.kind.replace(/\d.*/, '')] || 0) + 1; c.forEach(e => s.rules[e.rule] = (s.rules[e.rule] || 0) + 1); if (m.kind === 'lean1A') s.door++; if (m.kind === 'in') s.inn++; }); if (any) s.long++;
        if (!W.won && W.res.every(x => ['dry', 'flower'].includes(x.form))) { W.calm = (W.calm || 0) + 1; if (W.calm > 2 && n > 6) { W.won = n; s.won++; s.wonAt += n; } } else W.calm = 0;
        awakeBy[n] += W.res.filter(x => !['dry', 'flower'].includes(x.form)).length; }
      W.res.forEach(x => s.forms[x.form] = (s.forms[x.form] || 0) + 1); }
    const T = N * D; console.log(`\n== ${p}: marks/night ${(s.marks / T).toFixed(2)}, nights with no mark ${(100 * s.quiet / T).toFixed(0)}%, from you ${(100 * s.you / s.marks).toFixed(0)}%, nights with a fresh chain through 3+ rules that you began ${(100 * s.long / T).toFixed(0)}%, no cause ${s.nocause}`);
    console.log(' chain length', JSON.stringify(s.len)); console.log(' came to your door', (s.door / N).toFixed(1), 'got in', (s.inn / N).toFixed(2), 'per 20 nights'); console.log(' awake by night 1,5,10,20:', [1, 5, 10, 20].map(n => (awakeBy[n] / N).toFixed(1)).join(' '), ' marks:', [1, 5, 10, 20].map(n => (markBy[n] / N).toFixed(1)).join(' ')); console.log(' whole house asleep 3 nights running:', (100 * s.won / N).toFixed(0) + '%', s.won ? 'by night ' + (s.wonAt / s.won).toFixed(0) : '', '| different chains seen', Object.keys(s.sig).length); console.log(' kinds', JSON.stringify(s.kinds)); console.log(' forms at end', JSON.stringify(s.forms)); console.log(' rules', JSON.stringify(s.rules)); }
  console.log('\n', nights, 'nights,', (Number(process.hrtime.bigint() - t0) / 1e6 / nights).toFixed(3), 'ms each');
}
