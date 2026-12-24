/* A small street that runs on rules. Ten rules, no script: every event keeps what caused it.
   Works in node and in a page (window.Street). Needs Lives. */
(function (root, Lives) {
const FL = 5;
const P = { roof: .16, win: .05, leak: .02, dry: .022, soak: .06, wake: .62, stir: 2.4, fold: .8, lit: 560, street: 260 };
// one number from many, the same every time: a changed door never shifts anybody else's luck
function hash() { let h = 2166136261; for (const a of arguments) { const s = String(a); for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); } h ^= 124; h = Math.imul(h, 16777619); } h ^= h >>> 15; h = Math.imul(h, 2246822507); h ^= h >>> 13; h = Math.imul(h, 3266489909); h ^= h >>> 16; return (h >>> 0) / 4294967296; }
const HABITS = {
  sit:   { h: 1, say: 'sat down at dusk every day of its life' },
  lock:  { h: 3, say: 'went down every night to see that the doors were shut' },
  home:  { h: 2, say: 'came home from work at ten' },
  wash:  { h: 2, say: 'washed its hands before supper' },
  watch: { h: 1, say: 'opened the window to see who was coming' },
  knock: { h: 4, say: 'knocked on the neighbour\'s wall at midnight: still here' },
  carry: { h: 3, say: 'could not leave a thing lying on the stairs' },
};
const PUSH = { calm: 160, look: 260, hunt: 460, heavy: 900 };
const NAME = { dry: 'asleep', drifter: 'up and wandering', thin: 'hunting', heavy: 'heavy', knot: 'grown together', flower: 'gone to flower' };

function make(seed) {
  const B = Lives.build(seed, 2), R = (...k) => hash(seed, ...k);
  const W = { seed, night: 0, ev: [], marks: [], flats: {}, land: [], street: { open: false, by: null }, home: '1A', stove: { on: false, by: null }, block: { n: 0, what: '', by: null }, res: [], loose: [], keys: [], pack: [], out: false, stop: B.stop, day: B.day, hole: R('hole') < .5 ? 0 : 1 };
  B.flats.forEach(f => {
    const top = f.floor === 5 && f.side === W.hole;
    const g = R('glass', f.no) > .28;
    const o = W.flats[f.no] = { no: f.no, floor: f.floor, side: f.side, life: f, wet: f.no === '1A' ? 0 : top ? 2 : f.floor === 4 && f.side === W.hole ? 1.1 : g ? .2 : 1.3, wetBy: null, roof: top, glass: g ? 'shut' : 'broken', glassBy: null, tap: false, tapBy: null, bucket: false,
      door: { open: false, lock: R('lock', f.no) < .4, broken: false, swell: 0, by: null }, food: R('food', f.no) < .55, foodBy: null, chair: { at: f.no, by: null }, taken: [], seen: false, warm: 0 };
    if (f.no === '1A') { Object.assign(o, { glass: 'shut', food: false }); o.door.lock = false; o.wet = 0; return; }
    const weak = f.people.filter(p => p.age >= 66 || p.age < 13), p = weak.length ? weak[Math.floor(R('who', f.no) * weak.length)] : R('ill', f.no) < .45 ? f.people[0] : null;
    if (!p) return;
    const ks = Object.keys(HABITS), r = { id: W.res.length, name: p.name, age: p.age, sex: p.sex, home: f.no, at: f.no, form: 'dry', m: o.wet / 3 * .55, stir: 0, stirBy: null, by: null, habit: p.age < 13 ? ['sit', 'watch', 'knock', 'carry'][Math.floor(R('h', f.no) * 4)] : ks[Math.floor(R('h', f.no) * ks.length)], heard: null, chase: 0, fast: 0, lean: null, done: false, clean: true, manner: R('m', f.no) };
    W.res.push(r);
  });
  // neighbours kept each other's keys
  Object.values(W.flats).filter(f => f.door.lock).forEach(f => { const c = Object.values(W.flats).filter(g => g !== f && g.no !== '1A' && Math.abs(g.floor - f.floor) <= 2); const g = c[Math.floor(R('key', f.no) * c.length)]; f.keyAt = g.no; });
  for (let i = 0; i <= FL; i++) W.land[i] = { wet: 0, wetBy: null, glass: 0 };
  W.lost = []; W.saved = []; W.known = {}; W.res.forEach(r => { if (W.flats[r.home].roof) { r.form = 'drifter'; r.clean = false; r.m = .8; W.step = -1; W.night = W.night || 0; r.by = E(W, 'Water', r.home, `Years of rain had come through the roof onto ${r.name}`, [], 'sky'); } });
  W.tank = 0; W.nFar = 0; W.lean = {}; W.streetBar = 0; W.weather = weather(W, 1);
  return W;
}
function weather(W, n) { const r = hash(W.seed, 'sky', n); const rain = n > 1 && (r < .16 || (n % 4 === 3 && r < .8)); const wind = hash(W.seed, 'wind', n); return { rain, wind: rain ? .35 + wind * .5 : wind * .8, frost: !rain && hash(W.seed, 'frost', n) < .35, from: 2 + Math.floor(hash(W.seed, 'from', n) * 3) }; }
function E(W, rule, cell, text, because, by) { const e = { id: W.ev.length, night: W.night, step: W.step == null ? -1 : W.step, rule, cell, text, because: (because || []).filter(x => x != null), by: by || null }; W.ev.push(e); return e.id; }
function M(W, cell, kind, text, ev) { if (W.marks.some(m => m.cell === cell && m.kind === kind)) return; W.marks.push({ cell, kind, text, ev }); }
const isL = c => c[0] === 'L', lv = c => c === 'S' ? 0 : isL(c) ? +c.slice(1) : +c[0];
const F = (W, c) => W.flats[c];

/* ---- sound: travels through what is open ---- */
function loud(W, from, L) {
  const out = {}, q = [[from, L]];
  while (q.length) { q.sort((a, b) => b[1] - a[1]); const [c, l] = q.shift(); if (l < .25 || out[c] >= l) continue; out[c] = l;
    const go = (d, k) => q.push([d, l * k - .12]);
    if (c === 'S') go('L1', W.street.open ? .8 : .4);
    else if (isL(c)) { const f = lv(c); if (f < FL) go('L' + (f + 1), .74); if (f > 1) go('L' + (f - 1), .74); if (f === 1) go('S', W.street.open ? .8 : .4); for (const s of 'AB') { const d = W.flats[f + s].door; go(f + s, d.open || d.broken ? .82 : .42); } }
    else { const f = F(W, c), d = f.door; go('L' + f.floor, d.open || d.broken ? .82 : .42); if (f.floor < FL) go((f.floor + 1) + c[1], .38); if (f.floor > 1) go((f.floor - 1) + c[1], .38); go(f.floor + (c[1] === 'A' ? 'B' : 'A'), .33); } }
  return out;
}
function noise(W, cell, L, ev) {
  if (W.hits) W.hits.push([cell, L]);
  const m = loud(W, cell, L);
  W.res.forEach(r => { const l = m[r.at]; if (!l) return;
    if (r.form === 'dry') return;
    const need = { drifter: .9, thin: .45, heavy: 1.9 }[r.form]; if (need == null || l < need) return;
    if (!r.heard || l > r.heard.l || W.t > r.heard.t) r.heard = { cell, l, ev, t: W.t }; });
}
/* ---- water: runs down, swells wood, spoils loot, wakes the dry ---- */
function water(W, sky, raining) {
  if (raining) W.tank = Math.min(6, W.tank + .5);
  const fs = Object.values(W.flats), add = {}; const put = (c, n, ev) => { (add[c] = add[c] || []).push([n, ev]); };
  fs.forEach(f => {
    if (raining) { if (f.roof) put(f.no, P.roof, W.rainEv); if (f.glass !== 'shut') put(f.no, P.win + sky.wind * P.win, f.glassBy != null ? [f.glassBy, W.rainEv] : W.rainEv); }
    if (f.tap && W.tank > 0) { put(f.no, .3, f.tapBy); W.tank -= .3; }
    if (f.wet > 1.7 && f.floor > 1 && !f.bucket) put((f.floor - 1) + f.no[1], P.leak + (f.wet - 1.7) * P.leak * 1.6, f.wetBy);
    if (f.wet > 1.4 && (f.door.open || f.door.broken) && f.floor > 1) { const l = 'L' + (f.floor - 1); W.land[f.floor].wet = Math.min(3, W.land[f.floor].wet + .2); if (W.land[f.floor].wetBy == null) W.land[f.floor].wetBy = E(W, 'Open', 'L' + f.floor, `Water left ${f.no} by the open door`, [f.wetBy, f.door.by]);
      put(l, .15, W.land[f.floor].wetBy); for (const s of 'AB') { const g = W.flats[(f.floor - 1) + s]; if (g.door.open || g.door.broken) put(g.no, .16, [W.land[f.floor].wetBy, g.door.by]); } }
  });
  for (const c in add) { const tot = add[c].reduce((a, b) => a + b[0], 0), best = add[c].sort((a, b) => b[0] - a[0])[0]; const t = isL(c) ? W.land[lv(c)] : F(W, c); const was = t.wet; t.wet = Math.min(3, t.wet + tot);
    if (Math.floor(t.wet + .3) > Math.floor(was + .3) || t.wetBy == null) { const b = [].concat(best[1]); t.wetBy = E(W, 'Water', c, isL(c) ? 'Water ran down the stairs' : best[1] === W.rainEv ? `Rain got into ${c}` : F(W, c).tap ? `The tap in ${c} ran over` : `Water came through into ${c}`, b); if (!isL(c)) M(W, c, 'wet', t.wet > 2 ? 'The ceiling is down in one corner' : 'A new stain on the ceiling, still growing', t.wetBy); else M(W, c, 'wet', 'The stairs are wet and nobody is', t.wetBy); } }
  fs.forEach(f => { const heat = f.warm; if (!raining && !f.tap) f.wet = Math.max(0, f.wet - (f.roof || f.glass !== 'shut' ? P.dry * .5 : P.dry) - heat * .12); if (heat) f.wet = Math.max(0, f.wet - heat * .06);
    const s = f.wet > 2.1 ? 2 : f.wet > 1.15 ? 1 : 0; if (s !== f.door.swell) { if (s > f.door.swell) { const e = E(W, 'Water', f.no, `The door of ${f.no} drank and swelled`, [f.wetBy]); f.door.swellBy = e; if (!f.door.open) M(W, f.no, 'swell', 'The door has swollen shut. It will have to be shouldered', e); } f.door.swell = s; } });
  W.land.forEach(l => { l.wet = Math.max(0, l.wet - .03); if (l.wet === 0) l.wetBy = null; });
}
/* ---- wind: slams what stands open to the sky ---- */
function wind(W, sky) {
  Object.values(W.flats).forEach(f => { const d = f.door; if (!d.open || d.broken || d.wedge) return; const air = f.glass !== 'shut'; d.byYou = d.by != null && W.ev[d.by].by === 'you'; if (!air && !(W.street.open && f.floor < 3)) return;
    if (hash(W.seed, 'gust', W.night, W.step, f.no) < sky.wind * .34) { const e = E(W, 'Wind', f.no, `Wind slammed the door of ${f.no}`, [d.by, air ? f.glassBy : W.street.by]); d.open = false; d.by = e; noise(W, 'L' + f.floor, 3.1, e); M(W, f.no, 'slam', d.byYou ? 'A door you left open is shut' : 'An open door has slammed shut', e); } });
  const h = W.flats[W.home]; if (W.stove.on && !W.block.n && sky.wind > .45 && hash(W.seed, 'loose', W.night, W.step) < .3) { const e = E(W, 'Wind', W.home, 'Your stove had dried your door, and it knocked in the wind', [W.stove.by]); noise(W, 'L1', 1.7, e); }
}
/* ---- the residents ---- */
function next(W, a, b) { if (a === b) return a; if (a === 'S') return 'L1'; if (!isL(a)) return 'L' + F(W, a).floor; const f = lv(a), g = lv(b); if (b === 'S') return f > 1 ? 'L' + (f - 1) : 'S'; if (f < g) return 'L' + (f + 1); if (f > g) return 'L' + (f - 1); return b; }
function print(W, r, cell, ev) { r.trail = r.trail || []; r.trail.push(cell); }
function step(W, r, to, why, mode) {
  const c = next(W, r.at, to); if (c === r.at) return true;
  if ((c === 'S') !== (r.at === 'S') && !W.street.open) { const push = r.form === 'heavy' ? PUSH.heavy : r.form === 'thin' ? PUSH.look : PUSH.calm, hold = r.at === 'S' ? P.street + (W.streetBar || 0) : 0; if (push <= hold) { if (!r.lean || r.lean.no !== 'S') { const e = E(W, 'Push', 'S', `${r.name} leaned on the street door`, [why, r.by, W.street.by]); r.lean = { no: 'S', e }; M(W, 'S', 'lean', 'The street door is wet to the height of a face', e); } (W.lean.S = W.lean.S || []).push([r, push, hold]); r.leaned = (r.leaned || 0) + 1; return false; } W.street = { open: true, by: E(W, 'Push', 'S', `${r.name} opened the street door`, [why, r.by]) }; }
  const flat = !isL(c) && c !== 'S' ? F(W, c) : !isL(r.at) && r.at !== 'S' ? F(W, r.at) : null, out = flat && r.at === flat.no;
  const push = r.form === 'heavy' ? PUSH.heavy : r.form === 'thin' ? (mode === 'look' ? PUSH.hunt : PUSH.look) : mode === 'look' ? PUSH.look : PUSH.calm;
  if (flat) { const d = flat.door; if (!d.open && !d.broken) {
      let hold = d.swell * 170; const own = r.home === flat.no; if (d.lock && !out && !own) hold += 650; if (flat.no === W.home) hold += W.block.n + (W.held ? 380 : 0); if (flat.wedged != null) hold += 420; if (flat.lit && !out) hold += P.lit;
      if (push > hold) { const crash = r.form === 'heavy' && hold > 300; if (d.lock && !own && !out) d.broken = true; if (crash) d.broken = true; if (own || out) d.lock = false;
        const e = E(W, 'Push', flat.no, crash || d.broken ? `${r.name} went through the door of ${flat.no}` : `${r.name} ${out ? 'came out of' : 'opened'} ${flat.no}`, [why, r.by]); d.open = true; d.by = e; r.last = e;
        if (hold > 100) noise(W, 'L' + flat.floor, crash ? 4 : 2.4, e);
        if (flat.no === W.home) { M(W, flat.no, 'in', crash ? 'Your door is in two pieces' : 'Your door is open. You shut it', e); W.visited = { r, e }; } else M(W, flat.no, 'open', crash ? 'The door is broken from the wrong side' : 'A shut door stands open', e); }
      else { if (!r.lean || r.lean.no !== flat.no) { const e = E(W, 'Push', flat.no, `${r.name} leaned on the door of ${flat.no} and could not get in`, [why, r.by, flat.no === W.home ? W.block.by : flat.wedged != null ? flat.wedged : d.swellBy]); r.lean = { no: flat.no, e }; M(W, 'L' + flat.floor, 'lean' + flat.no, flat.no === W.home ? 'Wet prints come to your door, stand there, and turn round' : `Nail marks round the handle of ${flat.no}`, e); }
        (W.lean[flat.no] = W.lean[flat.no] || []).push([r, push, hold]); r.leaned = (r.leaned || 0) + 1; return false; } } }
  if (isL(c) || isL(r.at)) { const l = 'L' + (isL(c) ? lv(c) : lv(r.at)); (W.trail[l] = W.trail[l] || {})[r.id] = r; const g = W.land[lv(l)]; if (g.glass && !g.trod) { g.trod = true; g.glass--; const e = E(W, 'Sound', l, `${r.name} trod on your broken glass`, [g.glassBy, why]); noise(W, l, 2, e); M(W, l, 'glass', 'Your broken glass has been trodden to crumbs, and there is blood that is not red', e); } }
  r.at = c; return c === to;
}
function change(W, r, form, text, because, mark) { const e = E(W, 'Body', r.at, text, because); if (mark !== false) M(W, r.at, 'skin' + r.id, mark || 'A shed skin, split down the back, still soft', e); r.form = form; r.by = e; r.fast = 0; r.chase = 0; return e; }
function act(W, r, sky) {
  if (r.form === 'dry') { const here = F(W, r.at) || W.land[lv(r.at)] || { wet: sky.rain ? 2 : 0 }; r.m += (Math.min(1, here.wet / 2.6) - r.m) * P.soak;
    if (r.m > P.wake) { change(W, r, 'drifter', r.clean ? `The water reached ${r.name}, and the body got up without the person` : `Damp woke ${r.name} again`, [here.wetBy], r.clean ? `${r.name} is up. A split skin on the bed, still soft. You could have woken that one whole` : null); if (r.clean) { r.clean = false; W.lost.push(r.name); } } return; }
  if (r.form === 'flower' || r.form === 'knot') { if (r.form === 'knot' && W.step === 5) { const e = E(W, 'Body', r.at, 'The ones who grew together called out', [r.by]); noise(W, r.at, 2.4, e); } return; }
  const here = isL(r.at) || r.at === 'S' ? null : F(W, r.at);
  // food
  if (here && here.food && (r.form === 'thin' || (r.form === 'drifter' && r.fast > 2)) && here.no !== W.home) { here.food = false; const e = change(W, r, 'heavy', `${r.name} found food in ${here.no} and ate all of it`, [r.by, here.door.by, here.foodBy], 'A skin split from inside, and every tin in the room bitten open'); here.foodBy = e; return; }
  if (here && W.loose.some(x => x.at === r.at && x.kind === 'pack')) { const x = W.loose.find(x => x.at === r.at && x.kind === 'pack'); if (x.food && r.form !== 'heavy') { x.food = false; change(W, r, 'heavy', `${r.name} ate what was in your bag`, [x.by, r.by], 'Your bag, emptied by somebody with a very large mouth'); return; } }
  const speed = r.form === 'thin' ? 2 : r.form === 'heavy' ? (W.step % 2) : 1;
  for (let k = 0; k < speed; k++) {
    if (r.heard && W.t - r.heard.t <= 5) { if (!r.heard.told) { r.heard.told = E(W, 'Ear', r.at, `${r.name} went to see what that was`, [r.heard.ev]); r.chase++; } const there = step(W, r, r.heard.cell, r.heard.told, 'look'); if (there) { const c0 = r.heard.cell; if (!isL(c0) || W.ev[r.heard.ev].by === 'you') M(W, r.at, 'look', W.ev[r.heard.ev].by === 'you' ? 'Prints come to where you made that noise, stand there, and turn away' : 'Prints come in, stand in the middle of the room, and go', r.heard.told); r.heard = null; } else if (r.lean && W.t - r.heard.t > 2) r.heard = null; continue; }
    r.heard = null;
    const h = HABITS[r.habit] || { h: 0, say: '' }; const fires = (W.stove.on ? [[W.home, W.stove.by]] : []).concat(Object.values(W.flats).filter(f => f.stove != null || f.lit).map(f => [f.no, f.stove != null ? f.stove : f.lit.e])).map(x => [...x, Math.abs(lv(x[0]) - lv(r.at))]).filter(x => x[2] <= (sky.frost ? 3 : 1)).sort((a, b) => a[2] - b[2]);
    if (fires.length && r.form !== 'heavy' && W.step > 1) { const w = fires[0]; if (!r.warmEv || r.warmN !== W.night) { r.warmN = W.night; r.warmEv = E(W, 'Warmth', r.at, `${r.name} felt ${w[0] === W.home ? 'your stove' : 'the warmth of ' + w[0]} through the walls`, [w[1], r.by]); } if (step(W, r, w[0], r.warmEv, 'calm') || r.at === w[0]) { r.done = r.sat = true; r.last = r.warmEv; } continue; }
    if (r.form === 'thin') { const g = 'L' + (1 + Math.floor(hash(W.seed, 'roam', W.night, W.step, r.id) * FL)); step(W, r, g, r.by, 'calm'); continue; }
    if (W.step >= h.h && !r.done) { habit(W, r, h); continue; }
    if (r.done && r.at !== r.home && !r.sat) step(W, r, r.home, r.by, 'calm');
  }
  if (r.form === 'drifter' && r.chase >= 3) change(W, r, 'thin', `${r.name} had been called out by noise three times, and stayed listening`, [r.heard ? r.heard.ev : W.ev.length - 1, r.by]);
}
function habit(W, r, h) {
  const say = `${r.name} ${h.say.replace(/\bits\b/g, r.sex === 'm' ? 'his' : 'her')}`, own = F(W, r.home) || W.flats[W.home];
  if (r.habit === 'seek') { const t = Object.values(W.flats).filter(f => f.wet < 1).map(f => [f, Math.abs(lv(f.no) - lv(r.at)) + (f.door.open || f.door.broken ? 0 : 1.5) + (W.res.some(x => x !== r && x.at === f.no) ? 1 : 0) + (f.no === W.home ? .5 : 0) + (r.lean && r.lean.no === f.no ? 2 : 0)]).sort((a, b) => a[1] - b[1])[0]; if (!t) { r.done = true; return; } if (step(W, r, t[0].no, r.by, 'calm') || r.at === t[0].no) { r.done = r.sat = true; r.last = E(W, 'Habit', r.at, `${r.name} found ${r.at === W.home ? 'your room' : r.at} dry and stayed`, [r.by, t[0].door.by]); if (r.at !== W.home) M(W, r.at, 'far', 'Somebody is in here who never lived in this house', r.last); } return; }
  if (r.habit === 'sit') { const ch = Object.values(W.flats).map(f => f.chair).filter(c => isL(c.at)).sort((a, b) => Math.abs(lv(a.at) - lv(r.at)) - Math.abs(lv(b.at) - lv(r.at)))[0]; const to = own.chair.at === r.home ? r.home : ch ? ch.at : own.chair.at === W.home ? W.home : r.home;
    if (step(W, r, to, r.by, 'calm') || r.at === to) { r.done = true; r.sat = to !== r.home; if (to !== r.home) { const e = E(W, 'Habit', to, `${say}. Your armchair was the nearest`, [(ch || own.chair).by, r.by, r.last]); M(W, to, 'sits', `${r.name} is sitting in the armchair you left`, e); r.last = e; } } return; }
  if (r.habit === 'lock') { r.way = r.way || 'S'; const there = step(W, r, r.way === 'S' ? 'L1' : r.home, r.by, 'calm'); if (isL(r.at)) { for (const s of 'AB') { const f = W.flats[lv(r.at) + s]; if (f.door.open && !f.door.broken && f.no !== r.home && f.no !== W.home) { const e = E(W, 'Habit', f.no, `${say}. It shut ${f.no}`, [f.door.by, r.by]); f.door.open = false; f.door.by = e; f.door.wedge = false; M(W, f.no, 'shut', W.ev[e].because.some(x => W.ev[x].by === 'you') ? 'A door you left open has been shut, quietly' : 'An open door has been shut, quietly', e); } } if (r.at === 'L1' && W.street.open) { const e = E(W, 'Habit', 'S', `${say}. It shut the street door`, [W.street.by, r.by]); W.street = { open: false, by: e }; M(W, 'S', 'shut', 'The street door is shut. You left it open', e); } } if (r.way === 'S' && r.at === 'L1') r.way = 'up'; else if (r.way === 'up' && r.at === r.home) { r.done = true; r.way = null; } return; }
  if (r.habit === 'home') { r.way = r.way || 'down'; if (r.way === 'down') { if (step(W, r, 'L1', r.by, 'calm')) r.way = 'up'; return; } const wrong = hash(W.seed, 'wrong', W.night, r.id) < .45 ? W.home : r.home; if (!r.key) r.key = E(W, 'Habit', 'L1', `${say}. It tried a key in the wrong door`, [r.by]); const ok = step(W, r, wrong, wrong === W.home ? r.key : r.by, 'calm'); if (ok || r.lean) { r.done = true; r.way = null; r.key = null; } return; }
  if (r.habit === 'wash') { if (r.at !== r.home) { step(W, r, r.home, r.by, 'calm'); return; } r.done = true; if (!own.tap && !own.tapShut) { const e = E(W, 'Habit', r.home, `${say}, and left the tap open`, [r.by]); own.tap = true; own.tapBy = e; M(W, r.home, 'tap', 'A tap is running that was not', e); } return; }
  if (r.habit === 'watch') { if (r.at !== r.home) { step(W, r, r.home, r.by, 'calm'); return; } r.done = true; if (own.glass === 'shut') { const e = E(W, 'Habit', r.home, `${say}`, [r.by]); own.glass = 'open'; own.glassBy = e; M(W, r.home, 'win', 'A window stands open, with the curtain outside', e); } return; }
  if (r.habit === 'knock') { if (r.at !== r.home) { step(W, r, r.home, r.by, 'calm'); return; } r.done = true; const e = E(W, 'Habit', r.home, `${say}`, [r.by]); noise(W, own.floor + (r.home[1] === 'A' ? 'B' : 'A'), 2.1, e); M(W, r.home, 'knock', 'Fresh plaster dust under a worn spot on the wall', e); return; }
  if (r.habit === 'carry') { const ch = Object.values(W.flats).find(f => isL(f.chair.at)); const lo = W.loose.find(x => isL(x.at)); const t = ch ? ch.chair.at : lo ? lo.at : null; if (!t) { r.done = true; return; } if (r.at !== t) { step(W, r, t, r.by, 'calm'); return; } r.done = true; if (ch) { const e = E(W, 'Habit', r.at, `${say}. It carried the armchair back to ${ch.no}`, [ch.chair.by, r.by]); ch.chair = { at: ch.no, by: e }; M(W, r.at, 'tidy', 'The armchair you left here is gone. The dust on the stairs is swept by its feet', e); noise(W, r.at, 1.9, e); } else { const e = E(W, 'Habit', r.at, `${say}. It took your ${lo.kind === 'pack' ? 'bag' : lo.what.toLowerCase()} home`, [lo.by, r.by]); lo.at = r.home; lo.by = e; M(W, r.at, 'tidy', 'What you left here is gone. Slipper prints go up', e); } }
}
function shot(W, rain) { const f = {}; for (const k in W.flats) { const x = W.flats[k]; f[k] = [x.door.open || x.door.broken, x.wet, x.glass, x.chair.at, x.door.broken]; } const from = W.filmed || 0; W.filmed = W.ev.length; return { rain, res: W.res.map(r => [r.id, r.at, r.form]), f, ev: W.ev.slice(from).map(e => [e.rule, e.cell, e.text]), hits: W.hits ? W.hits.splice(0) : [] }; }
/* ---- one night ---- */
function night(W) { dusk(W); for (let i = 0; i < 10; i++) hour(W); return dawn(W); }
function dusk(W, film) {
  W.hits = film ? [] : null; W.filmed = W.ev.length;
  W.night++; W.marks = []; W.trail = {}; W.visited = null; const sky = W.weather; W.t = (W.t || 0) + 1; W.step = -1; W.rainEv = sky.rain ? E(W, 'Water', 'S', 'It rained', [], 'sky') : null;
  const before = W.res.map(r => r.at + r.form);
  Object.values(W.flats).forEach(f => { f.warm = f.stove != null || (f.no === W.home && W.stove.on) ? 1 : f.lit ? .6 : f.no === '2A' && W.stove.on ? .35 : 0; if (f.lit) { f.door.open = false; if (f.tap) f.tap = false; } });
  W.lean = {}; W.res = W.res.filter(r => !(r.far && r.at === 'S')); W.res.forEach(r => { r.done = false; r.sat = false; r.lean = null; r.leaned = 0; r.way = null; r.key = null; r.stir *= .4; r.last = null; });
  W.sky = sky; W.before = before; W.step = 0; W.held = false;
}
function together(W) { for (const no in W.lean) { const L = W.lean[no], sum = L.reduce((a, b) => a + b[1], 0), hold = L[0][2]; if (L.length < 2 || sum <= hold) continue; const e = E(W, 'Push', no, `${L.length === 2 ? 'Two' : L.length === 3 ? 'Three' : L.length} of them pushed together, and ${no === 'S' ? 'the street door' : no === W.home ? 'your door' : 'the door of ' + no} gave`, L.map(x => x[0].lean ? x[0].lean.e : x[0].by)); noise(W, no === 'S' ? 'L1' : 'L' + F(W, no).floor, 3.6, e); if (no === 'S') { W.street = { open: true, by: e }; M(W, 'S', 'gave', 'The street door is off its latch', e); } else { const f = F(W, no); f.door.open = true; f.door.by = e; f.wedged = null; if (no === W.home) { W.block = { n: 0, what: '', by: null }; M(W, no, 'gave', 'Your door gave. The chair is across the room', e); } else M(W, no, 'gave', 'The door gave under several hands', e); } } W.lean = {}; }
const FAR = ['from number 9', 'from the corner house', 'from the low street', 'from across the road', 'from the school', 'from the yard'];
function arrive(W, sky) { // the wet street looks for a dry house
  const dry = Object.values(W.flats).filter(f => f.wet < .8).length, fire = W.stove.on || Object.values(W.flats).some(f => f.stove != null); const lit = Object.values(W.flats).filter(f => f.lit).length; const pull = dry / 10 * .5 + (fire ? .2 : 0) + lit * .16, pool = Math.min(4, 1 + W.night / 5 + lit * .6); let n = 0; for (let i = 0; i < 4; i++) if (i < pool && hash(W.seed, 'far', W.night, i) < pull * (i < 1 ? 1.1 : .7)) n++;
  const inside = W.res.filter(r => r.far && r.form !== 'dry').length; n = Math.min(n, 4 - inside); W.came = n; for (let i = 0; i < n; i++) { const w = FAR[Math.floor(hash(W.seed, 'where', W.night, i) * 6)], woman = hash(W.seed, 'sx', W.night, i) < .5; W.res.push({ id: 100 + W.nFar++, name: `${woman ? 'A woman' : 'A man'} ${w}`, far: w, sex: woman ? 'w' : 'm', home: 'S', at: 'S', form: hash(W.seed, 'ff', W.night, i) < .18 ? 'heavy' : 'drifter', m: .9, stir: 0, stirBy: null, by: E(W, 'Water', 'S', `Rain drove ${woman ? 'a woman' : 'a man'} ${w} to look for a dry house`, [W.rainEv]), habit: 'seek', heard: null, chase: 0, fast: 0, lean: null, done: false }); } }
function hour(W) { const sky = W.sky; W.t++; W.lean = {}; if (sky.rain && W.step === sky.from + 1) arrive(W, sky); const raining = sky.rain && W.step >= sky.from; water(W, sky, raining); wind(W, sky); W.res.forEach(r => act(W, r, sky)); together(W); const s = W.hits ? shot(W, raining) : null; W.step++; return s; }
function dawn(W) {
  const sky = W.sky, before = W.before; W.step = 10;
  Object.values(W.flats).forEach(f => { if (f.lit && W.res.some(r => r.at === f.no && r.form !== 'dry')) { const r = W.res.find(r => r.at === f.no && r.form !== 'dry'), e = E(W, 'Body', f.no, `${f.lit.name} ran from ${f.no}`, [r.last, r.by, f.door.by]); M(W, f.no, 'dark', `The light in ${f.no} is out. The door is open and ${f.lit.name}'s shoes are gone`, e); W.gone = (W.gone || 0) + 1; f.lit = null; } });
  // who folds up, who flowers, who grows together
  W.res.forEach(r => { if (r.form === 'dry') return; r.fast++; const f = isL(r.at) || r.at === 'S' ? null : F(W, r.at); const wet = f ? f.wet : 1;
    if (r.form === 'drifter' || (f && f.stove != null && r.form === 'thin')) { r.m += ((f && f.stove != null ? 0 : Math.min(1, wet / 2.6)) - r.m) * (f && f.stove != null ? .8 : .5); if (f && (wet < P.fold || f.stove != null) && !(f.tap && W.tank > 0) && r.m < .40) { change(W, r, 'dry', `${r.name} dried and folded up in ${r.at}`, [f.stove != null ? r.last : r.by, f.door.by], r.at === W.home ? 'Somebody is folded up in your room, dry as paper' : f.stove != null ? 'Somebody came in to the warm, dried, and folded up' : 'Somebody is folded up in here. The dust on them is new'); r.m = .2; } }
    if (r.form === 'thin' && r.fast > 3) { if (wet > 1.4 && f) change(W, r, 'flower', `${r.name} starved in the wet, and mushrooms grew on what was left`, [r.by, f.wetBy], 'Orange gills under the door'); else change(W, r, 'drifter', `${r.name} grew too weak to hunt`, [r.by]); }
    if (r.form === 'heavy' && r.fast > 4) change(W, r, 'drifter', `${r.name} had used up the food`, [r.by]); 
    if (r.form === 'flower' && f && f.food) { f.food = false; } });
  if (sky.rain) Object.values(W.flats).forEach(f => { if (f.tinned != null && f.wet < 2.2) M(W, f.no, 'held', 'Rain drummed on your tin all night. Not a drop came in', E(W, 'Water', f.no, `Your tin held over ${f.no}`, [f.tinned, W.rainEv])); else if (f.boarded != null && f.wet < 1.4) M(W, f.no, 'held', 'Your boarded window is wet outside and dry inside', E(W, 'Water', f.no, `Your boards held in ${f.no}`, [f.boarded, W.rainEv])); });
  Object.values(W.flats).forEach(f => { f.stove = null; });
  const byCell = {}; W.res.forEach(r => { if (['drifter', 'thin', 'heavy'].includes(r.form) && F(W, r.at)) (byCell[r.at] = byCell[r.at] || []).push(r); });
  for (const c in byCell) if (byCell[c].length > 2 && F(W, c).wet > 1.2 && c !== W.home) byCell[c].forEach(r => change(W, r, 'knot', `${byCell[c].map(x => x.name).join(', ')} slept in one wet room and grew together`, [r.by, F(W, c).wetBy], 'Breathing in step behind the door'));
  for (const l in W.trail) { const rs = Object.values(W.trail[l]); M(W, l, 'prints', rs.length > 1 ? `Prints of ${rs.length} different pairs of feet` : `Wet prints, one pair, ${rs[0].at === rs[0].home ? 'out and back again' : 'going one way'}`, rs[0].last != null ? rs[0].last : rs[0].by); }
  const h = W.flats[W.home]; W.marks.forEach(m => m.you = causes(W, m.ev).some(e => e.by === 'you')); h.door.open = false; h.door.broken = false; W.land.forEach(l => l.trod = false);
  W.moved = W.res.filter((r, i) => before[i] !== r.at + r.form).length; W.stoveWas = W.stove.on; W.stove = { on: false, by: null }; W.block = { n: 0, what: '', by: null }; W.streetBar = 0;
  W.weather = weather(W, W.night + 1); return W.marks;
}
/* ---- why: walk back to what began it ---- */
function chain(W, id) { let best = null; const walk = (i, path) => { const e = W.ev[i]; const p = [e].concat(path); const b = e.because.filter(x => x < i); if (!b.length || p.length > 11) { const you = e.by === 'you' ? 1 : 0; const sc = p.length + you * 3; if (!best || sc > best.sc) best = { sc, p, you }; return; } b.forEach(x => walk(x, p)); }; if (id != null) walk(id, []); return best ? best.p : []; }
function causes(W, id) { const seen = new Set(); const go = i => { if (i == null || seen.has(i)) return; seen.add(i); W.ev[i].because.forEach(go); }; go(id); return [...seen].map(i => W.ev[i]); }
function roots(W, id) { const seen = new Set(), out = []; const go = i => { if (seen.has(i)) return; seen.add(i); const e = W.ev[i], b = e.because; if (!b.length) out.push(e); else b.forEach(go); }; if (id != null) go(id); return out; }
/* ---- what you do by day ---- */
const Y = (W, rule, cell, text, because) => { W.step = -1; return E(W, rule, cell, text, because, 'you'); };
const Do = {
  enter(W, no, quiet) { const f = F(W, no), d = f.door; W.t = (W.t || 0) + 1; if (d.open || d.broken) return { how: 'open', e: d.by };
    const key = d.lock && W.keys.includes(no); if (d.lock && !key) { const e = Y(W, 'Push', no, `You broke open ${no}`); d.broken = true; d.open = true; d.lock = false; d.by = e; noise(W, 'L' + f.floor, 3.9, e); return { how: 'broke', e }; }
    d.lock = false; const L = d.swell ? 2.6 + d.swell * .3 : quiet ? .8 : 2.2; const e = Y(W, d.swell ? 'Water' : 'Push', no, d.swell ? `You put your shoulder to the swollen door of ${no}` : key ? `You let yourself into ${no} with a key` : `You opened ${no}${quiet ? ' slowly' : ' in a hurry'}`, d.swell ? [d.swellBy] : []); d.open = true; d.by = e; noise(W, 'L' + f.floor, L, e); return { how: d.swell ? 'shoulder' : key ? 'key' : 'opened', e }; },
  leave(W, no, open) { const d = F(W, no).door; if (d.broken) return; if (!open) { d.open = false; d.by = Y(W, 'Open', no, `You shut ${no} behind you`); } else d.by = Y(W, 'Open', no, `You left ${no} open`); },
  take(W, no, i) { const f = F(W, no); if (!f.taken.includes(i)) { f.taken.push(i); W.pack.push([no, i]); } },
  food(W, no) { const f = F(W, no); f.food = false; },
  chair(W, no, floors) { const f = F(W, no); const at = 'L' + Math.max(1, f.floor - floors); const e = Y(W, 'Load', at, floors >= f.floor - 1 && floors > 0 ? `You carried the armchair from ${no} all the way down` : `You left the armchair from ${no} on the stairs, floor ${lv(at)}`); f.chair = { at, by: e }; noise(W, 'L' + f.floor, 2.3, e); noise(W, at, 2.0, e); return e; },
  chairHome(W, no) { const f = F(W, no); const e = Y(W, 'Load', W.home, `You brought home the armchair from ${no}`); f.chair = { at: W.home, by: e }; noise(W, 'L1', 2, e); },
  glass(W, no) { const f = F(W, no), l = 'L' + f.floor; const e = Y(W, 'Sound', l, `You dropped a jar outside ${no}`); const g = W.land[f.floor]; g.glass = 3; g.glassBy = e; noise(W, l, 3.2, e); },
  window(W, no, open) { const f = F(W, no); if (f.glass === 'broken') return; f.glass = open ? 'open' : 'shut'; f.glassBy = Y(W, 'Open', no, `You ${open ? 'opened' : 'shut'} the window in ${no}`); },
  roof(W, no) { const f = F(W, no); if (f.roof) { f.roof = false; f.tinned = Y(W, 'Water', no, `You laid a sheet of tin over the hole above ${no}`); } },
  mend(W, no) { const f = F(W, no); f.glass = 'shut'; f.boarded = f.glassBy = Y(W, 'Open', no, `You boarded the window of ${no}`); },
  tap(W, no) { const f = F(W, no); if (f.tap) { f.tap = false; f.tapShut = true; } },
  back(W, no, i) { const f = F(W, no); f.taken = f.taken.filter(x => x !== i); W.pack = W.pack.filter(p => !(p[0] === no && p[1] === i)); },
  stove(W, on) { W.stove = { on, by: on ? Y(W, 'Warmth', W.home, 'You lit your stove') : null }; },
  heat(W, no) { const f = F(W, no); f.stove = Y(W, 'Warmth', no, `You lit the stove in ${no}`); },
  bar(W, what) { const n = { chair: 450, wardrobe: 900 }[what] || 0; W.block = { n, what, by: n ? Y(W, 'Push', W.home, `You put a ${what} against your door`) : null }; },
  barStreet(W) { W.street = { open: false, by: Y(W, 'Push', 'S', 'You shut the street door and wedged it') }; W.streetBar = 450; },
  street(W, open) { W.street = { open, by: Y(W, 'Open', 'S', open ? 'You left the street door open' : 'You shut the street door') }; },
};
/* ---- a day in the small game: three visits, then dark ---- */
const Day = {
  start(seed) { const W = make(seed); W.left = 3; W.stuff = 1; W.water = 1; W.in = null; W.said = ''; return W; },
  signs(W, no) { const f = F(W, no), d = f.door, r = W.res.filter(x => x.at === no); const a = [];
    a.push(d.broken ? 'The door hangs in pieces' : d.open ? 'The door stands open' : d.lock ? 'Shut and locked' : d.swell ? 'Shut, and swollen in its frame' : 'Shut');
    const up = r.filter(x => ['drifter', 'thin', 'heavy'].includes(x.form)); if (up.length) a.push(up[0].form === 'thin' ? 'behind it something hums, and stops when you breathe' : up[0].form === 'heavy' ? 'behind it something chews' : 'behind it bare feet cross the floor'); else if (r.some(x => x.form === 'flower')) a.push('orange gills under it'); else if (r.some(x => x.form === 'knot')) a.push('several breaths, all in step'); else if (r.length) a.push('one dry, slow breath behind it'); else a.push('nothing breathes behind it');
    return a.join('; ') + '.'; },
  go(W, no) { const f = F(W, no), d = f.door; if (W.left < 1) return; W.left--; const u = W.res.find(x => x.at === no && ['drifter', 'thin', 'heavy'].includes(x.form) && !(W.known[x.home]));
    const r = Do.enter(W, no, true); if (u) { W.stuffLost = W.stuff; W.stuff = 0; const e = Y(W, 'Ear', no, `You walked in on ${u.name}, who felt your face and put you out`, [r.e]); if (W.stuffLost) { W.loose = W.loose.filter(x => x.kind !== 'pack'); W.loose.push({ kind: 'pack', what: 'bag', at: no, by: e, food: true, n: W.stuffLost }); } W.left = 0; W.in = null; W.said = `${u.name} felt your face. Not family. You are out on the step${W.stuffLost ? ', and your bag is in ' + no : ''}. The day is gone.`; return; }
    W.in = no; const first = !f.seen; f.seen = true; const got = first ? 1 + (f.wet < .9 ? 1 : 0) : 0; W.stuff += got; const p = W.loose.find(x => x.kind === 'pack' && x.at === no); if (p) { W.stuff += p.n; W.loose = W.loose.filter(x => x !== p); }
    W.said = { open: 'You walk in.', broke: 'You broke the lock. Everybody heard that.', shoulder: 'You put your shoulder to it. It screamed in the frame.', key: 'The key turns without a sound.', opened: 'You open it by a finger\'s width at a time.' }[r.how] + (got ? ` You take ${got > 1 ? 'two things' : 'one thing'} that will close a hole.` : '') + (p ? ' Your bag is here.' : ''); },
  shut(W) { if (!W.in) return; Do.leave(W, W.in, false); W.in = null; W.said = 'You shut it behind you.'; },
  leave(W) { if (!W.in) return; const no = W.in; W.in = null; Do.leave(W, no, true); W.said = F(W, no).door.broken ? '' : `You left ${no} open.`; },
  fix(W, what) { const no = W.in; if (!no) return; if (what === 'tap') { Do.tap(W, no); W.said = 'The tap is shut.'; return; } if (what === 'window' && F(W, no).glass === 'open') { Do.window(W, no, false); W.said = 'The window is shut.'; return; } if (W.stuff < 1) { W.said = 'You have nothing to mend it with. Search a flat you have not been in.'; return; } W.stuff--; if (what === 'roof') { Do.roof(W, no); W.said = 'Tin over the hole. It will hold this winter.'; } else { Do.mend(W, no); W.said = 'A wardrobe door fits the window.'; } },
  chair(W) { const no = W.in; if (!no) return; Do.leave(W, no, true); W.in = null; if (W.left > 0) { W.left--; Do.chairHome(W, no); W.said = 'You carried it down with both arms. The door is still open up there.'; } else { Do.chair(W, no, 1); W.said = 'It is too heavy and it is nearly dark. You leave it on the stairs.'; } },
  stove(W) { Do.stove(W, !W.stove.on); }, bar(W) { Do.bar(W, W.block.n ? '' : 'chair'); }, street(W) { Do.street(W, !W.street.open); },
  guess(W, right) { const no = W.in, f = F(W, no); if (right) { W.known[no] = true; W.said = 'You know who waited here, and you know the sign.'; } else { const e = Y(W, 'Sound', no, `You knocked in ${no} the way no one there ever knocked`); noise(W, no, 3, e); f.wrong = (f.wrong || 0) + 1; if (W.left > 0) W.left--; W.said = 'Wrong sign. Nothing opens its mouth, and everything that is up has heard you.'; } },
  glass(W, id) { if (W.water < 1) { W.said = 'You have used today\'s glass. Clean water comes one glass a day.'; return; } W.water--; const r = W.res.find(x => x.id === id), f = F(W, W.in); W.res = W.res.filter(x => x !== r); if (r.form === 'dry' && r.clean) { const home = F(W, r.home); const e = Y(W, 'Water', r.home, `You gave ${r.name} the glass`); home.lit = { name: r.name, e }; W.saved.push(r.name); W.keys = [...new Set(W.keys.concat(r.home))]; if (W.in === r.home) W.in = null; home.door.open = false; W.said = `The mouth opens. ${r.name} drinks, looks at the table laid for everybody, and gets up. Tonight there is a light in ${r.home}.`; } else { W.rest = (W.rest || 0) + 1; W.said = `${r.name} stops, and opens its mouth. For one minute it is ${r.name}. Then ${r.sex === 'm' ? 'he' : 'she'} sits down and folds up, for good.`; } },
  heat(W) { const no = W.in; if (!no || W.stuff < 1) { W.said = 'You have nothing left to burn.'; return; } W.stuff--; Do.heat(W, no); W.said = `You light the stove in ${no}. Whoever is cold will come in. Leave the door open.`; },
  wedge(W, no) { if (W.stuff < 1) { W.said = 'You have nothing to wedge it with.'; return; } W.stuff--; const f = F(W, no); f.wedged = Y(W, 'Push', no, `You wedged ${no} shut from outside`); W.said = `${no} is wedged shut. Nothing calm will get out.`; },
  dusk(W) { if (W.in) Day.leave(W); W.said = ''; dusk(W, true); }, hour(W, held) { W.held = held; return hour(W); }, dawn(W) { dawn(W); W.left = 3; W.water = 1; if (W.visited && W.stuff > 0) W.stuff--; },
};
root.Street = { P, Day, make, night, dusk, hour, dawn, chain, roots, causes, Do, HABITS, NAME, hash, lv, isL, FL };
})(typeof module !== 'undefined' ? module.exports : window, typeof module !== 'undefined' ? require('./lives.js').Lives : window.Lives);
