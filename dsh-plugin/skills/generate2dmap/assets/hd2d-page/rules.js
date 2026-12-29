'use strict';
/* The rules of a fight in turns with timing: time, figures, blows, parts that break, camera, lamps. What happens in one fight is told
   by its own fight.js:  Rules.define(kit => ({ hero, boss, parts, moves, *enemy() { ... }, ... }))
   Time counts in frames of 1/30 s and goes on in half frames, 60 steps a second: the same keys at the same moments always give the same
   fight. G.T never stops; G.C is the time on the stage: it stands still or slows down when something heavy lands. */
const Rules = (() => {
  const STEP = .5, SEEN = 24, COUNTS = 26;                    /* a ring is seen so long before the blow; an answer given earlier does not count */
  const WINDOWS = { attack: [16, 4.5], away: [13.5, 5.5], up: [13.5, 5.5], hold: [12, 4.5], cut: [10, 4.5] };       /* pressed at most so long before: good, perfect */

  /* ------------------------------------------------------------ numbers */
  const clamp = (v, a = 0, b = 1) => v < a ? a : v > b ? b : v, lerp = (a, b, u) => a + (b - a) * u, even = u => clamp(u);
  const smooth = u => { u = clamp(u); return u * u * (3 - 2 * u); }, out = (u, p = 2) => 1 - (1 - clamp(u)) ** p, into = (u, p = 2) => clamp(u) ** p;
  const ramp = (t, a, b) => clamp((t - a) / Math.max(1e-6, b - a)), dying = (age, k) => age >= 0 ? Math.exp(-age / k) : 0;
  const chance = (n, s = 0) => { const v = Math.sin(n * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };
  const wander = (t, s = 0) => { const i = Math.floor(t); return lerp(chance(i, s), chance(i + 1, s), smooth(t - i)) * 2 - 1; };
  const flicker = (t, s = 0, a = .1) => 1 + a * wander(t * .37, s) + a * .6 * wander(t * .91, s + 9);

  let F = null, told = null, art = null, stage = null, listen = () => { }, upright = [0, 1];
  const G = {}, actors = [], known = new Map(), problems = new Set();
  const problem = text => { if (!problems.has(text)) { problems.add(text); console.error(text); } };

  /* ------------------------------------------------------------ drawings by name */
  /* 'cut' of the set 'beetle' = beetle_cut, or beetle_cut_0, _1 ... when it moves; a whole name (broken_rest) is found as well */
  function find(set, pose) {
    const key = set + ' ' + pose; if (known.has(key)) return known.get(key); let r = null;
    for (const name of [`${set}_${pose}`, pose, set]) { if (art.at[name]) r = [name, 0]; else { let n = 0; while (art.at[`${name}_${n}`]) n++; if (n) r = [name, n]; } if (r) break; if (name === set) break; }
    if (!r) { problem(`no drawing ${set}_${pose}`); r = null; } known.set(key, r); return r;
  }
  const frame = (set, pose, k = 0) => { const r = find(set, pose); return !r ? null : r[1] ? `${r[0]}_${((Math.floor(k) % r[1]) + r[1]) % r[1]}` : r[0]; };
  const count = (set, pose = '') => { const r = find(set, pose || set); return r ? r[1] || 1 : 0; };

  /* ------------------------------------------------------------ values on their way, bars */
  class Value {
    constructor(v, clock = 'C') { this.clock = clock; this.set(v); }
    set(v) { this.a = this.b = v; this.t = -1e9; this.d = 1; this.e = smooth; return this; }
    at(t = G[this.clock]) { return lerp(this.a, this.b, this.e(clamp((t - this.t) / this.d))); }
    go(to, frames, ease = smooth) { this.a = this.at(); this.b = to; this.t = G[this.clock]; this.d = Math.max(frames, .001); this.e = ease; return this; }
  }
  class Bar {                                                   /* the bar falls at once, a pale one follows */
    constructor() { this.v = this.from = 1; this.t = -1e9; }
    set(v) { this.from = this.now(G.T); this.v = v; this.t = G.T; }
    now(t) { return lerp(this.from, this.v, out(ramp(t, this.t, this.t + 5))); }
    late(t) { return lerp(this.from, this.v, smooth(ramp(t, this.t + 12, this.t + 24))); }
  }

  /* ------------------------------------------------------------ figures */
  class Actor {
    constructor(name) { this.name = name; actors.push(this); }
    fresh(o) {
      const [x, y, z = 0] = o.at; Object.assign(this, { o, set: o.set, x, y, z, home: [x, y, z], doing: null, going: null, lifts: [], kicks: [], flashes: [], trail: 0, shaking: 0, hidden: !!o.hidden, flip: !!o.flip, turn: 0, tint: null, own: undefined, shadow: o.shadow ?? 1 });
      this.fade = new Value(1); this.burn = new Value(1); this.glow = new Value(1); this.scale = new Value(1); this.cells = art.sets.find(s => s.name === o.set)?.cells || 50;
    }
    /* what it does: [pose, frames] or [pose, frames, frames a drawing] one after the other, or a function age -> pose or [pose, k]; null: it waits (idle) */
    pose(list, lasts = 1e9) { this.doing = list ? { t: G.C, end: G.C + lasts, f: typeof list === 'function' ? list : row(list) } : null; return this; }
    now(c = G.C) {
      const d = this.doing, r = d && c < d.end ? d.f(c - d.t) : this.o.idle(c), [pose, k] = Array.isArray(r) ? r : [r, c / 5], q = find(this.set, pose);
      return { pose, base: q ? q[0] : '', picture: q ? q[1] ? `${q[0]}_${((Math.floor(k) % q[1]) + q[1]) % q[1]}` : q[0] : null };
    }
    /* where it is: its way, its leaps, how it is pushed */
    place(c = G.C) {
      const g = this.going; let p = g && c < g.t + g.d ? g.f(ramp(c, g.t, g.t + g.d)) : [this.x, this.y, this.z]; p = [p[0], p[1], p[2]];
      for (const l of this.lifts) if (c >= l.t && c < l.t + l.d) p[2] += l.f((c - l.t) / l.d);
      for (const [t, w, k] of this.kicks) p[0] += w * dying(c - t, k); if (c < this.shaking) p[0] += (Math.floor(c / 2) % 2) / this.cells; return p;
    }
    way(frames, path) { this.going = { t: G.C, d: frames, f: path };[this.x, this.y, this.z] = path(1); return this; }                /* path(0..1) -> [x, y, z] */
    to(at, frames, ease = smooth) { const a = this.place(), b = Array.isArray(at) ? [at[0], at[1], at[2] ?? this.home[2]] : [at, a[1], this.home[2]]; if (!Array.isArray(at)) a[2] = this.home[2]; return this.way(frames, u => { const e = ease(u); return [lerp(a[0], b[0], e), lerp(a[1], b[1], e), lerp(a[2], b[2], e)]; }); }
    stop() { const p = this.place(); this.going = null; this.lifts = [];[this.x, this.y] = p; this.z = this.home[2]; return this; }
    hop(high, frames) { this.lifts.push({ t: G.C, d: frames, f: u => 4 * high * u * (1 - u) }); return this; }
    drop(high, frames) { this.lifts.push({ t: G.C, d: frames, f: u => high * (1 - u * u) }); return this; }
    kick(way, frames = 6) { this.kicks.push([G.C, way, frames]); return this; }
    shiver(frames) { this.shaking = G.C + frames; return this; }
    flash(power = .5, frames = 2) { this.flashes.push([G.T, power, frames]); return this; }
    /* where a named place of its body is: o.spots = {'*': {eye: [cells right of its feet, cells up]}, 'pose': {...}} */
    spot(name, c = G.C) {
      const all = this.o.spots || {}, { pose, base } = this.now(c), q = all[pose]?.[name] ?? all[base]?.[name] ?? all['*']?.[name]; if (!q) { problem(`${this.name} has no place called ${name} (spots)`); return this.place(c); }
      const [x, y, z] = this.place(c), k = this.scale.at(c) / this.cells; return [x + (this.flip ? -1 : 1) * q[0] * k, y + q[1] * k * upright[0], z + q[1] * k * upright[1]];
    }
    draw(t, c, list) {
      const { picture } = this.now(c); if (!picture) return; const [x, y, z] = this.place(c); let white = 0; for (const [t0, v, n] of this.flashes) if (t >= t0 && t < t0 + n) white = Math.max(white, v);
      const one = { who: this.name, flip: this.flip, turn: this.turn, scale: this.scale.at(c), burn: this.burn.at(c) }, fade = this.fade.at(c);
      if (c < this.trail + 5) for (let i = 3; i > 0; i--) { const b = c - i * 1.3; if (b < this.trail && b > (this.going?.t ?? 0)) { const p = this.place(b), n = this.now(b).picture; if (n) list.push({ ...one, picture: n, x: p[0], y: p[1] + .03 * i, z: p[2], fade: fade * (.42 - .1 * i), tint: [1, .72, .6] }); } }          /* what is seen of her a moment ago */
      return list[list.push({ ...one, picture, x, y, z, fade, flash: white, tint: this.tint, own: this.own, glow: this.glow.at(c), shadow: this.shadow }) - 1];
    }
  }
  /* a list of poses -> age -> [pose, drawing] */
  const row = list => age => { age = Math.max(0, age); for (let i = 0; i < list.length; i++) { const q = list[i], long = q[1] ?? 1e9; if (age < long || i === list.length - 1) return [q[0], age / (q[2] || 4)]; age -= long; } };
  const hero = new Actor('hero'), boss = new Actor('boss');
  function actor(name, o) { let a = actors.find(a => a.name === name); if (!a) a = new Actor(name); a.fresh({ idle: () => '', shadow: 0, ...o }); G.guests.add(a); return a; }

  /* ------------------------------------------------------------ scripts: function*, yield n = wait n frames */
  const script = g => typeof g === 'function' ? g() : g, run = g => { G.onStage.push({ g: script(g), at: G.C }); }, always = g => { G.onClock.push({ g: script(g), at: G.T }); };
  function turn(list, now) {
    for (let i = 0; i < list.length; i++) { const s = list[i]; let k = 0; while (!s.end && s.at <= now + 1e-6) { const r = s.g.next(); if (r.done) s.end = true; else s.at += Math.max(0, r.value ?? STEP); if (++k > 500) throw new Error('a script of the fight does not wait: every loop needs a yield'); } }
    return list.filter(s => !s.end);
  }
  const later = (n, f) => always(function* () { yield n; f(); }), wait = (n, f) => run(function* () { yield n; f(); });                       /* later: on the time that never stops; wait: on the stage */
  const onBeat = (lead, n = F.beat) => { if (!n) return 0; const r = (G.T - G.beat0 + lead) % n; return r < .01 ? 0 : n - r; };                    /* wait so long, and what comes `lead` frames after falls on the beat */
  const freeze = (frames, speed = 0, after = 0) => { G.slows.push([G.T + after, G.T + after + frames, speed]); };
  const speed = t => { let v = 1; for (const s of G.slows) if (t >= s[0] - 1e-6 && t < s[1] - 1e-6) v = Math.min(v, s[2]); return v; };

  /* ------------------------------------------------------------ sound and what is written */
  const emit = (...e) => { G.log.push([G.T, ...e]); listen(e); }, sound = (name, gain = 1, pan = 0) => emit('sound', name, gain, clamp(pan, -1, 1));
  const mood = (name, frames = 6) => { if (G.mood !== name) { G.mood = name; emit('mood', name, frames); } }, hush = frames => emit('hush', frames), cue = name => emit('cue', name), sting = (name, after = 0) => later(after, () => emit('sting', name));
  const label = (key, at, o = {}) => { G.labels = [{ key, at, t: G.T, life: 26, ...o }]; }, note = (key, frames = 60, after = 4) => { G.note = { key, t: G.T + after, n: frames }; }, banner = (key, frames = 60) => { G.banner = { key, t: G.T, n: frames }; };
  const number = (v, look, at, o = {}) => { G.numbers.push({ text: String(v), look, at, dx: 0, dy: -26, t: G.T, ...o }); };                       /* look: small, perfect, break, last, hers */

  /* ------------------------------------------------------------ what comes and goes: effects, sparks, lights, thrown things */
  /* the drawings of a set one after the other; o: pose, frames [0, 1, 2 ...], step, flip, turn, scale, power, fade, after, stay (the last one stays so long), tint */
  function effect(set, at, o = {}) { const n = count(set, o.pose), frames = o.frames || Array.from({ length: n }, (_, i) => i); if (n) G.effects.push({ set, step: 2.5, ...o, frames, at, t: G.C + (o.after || 0) }); }
  function sparks(at, n, colour, { wide = 1, drift = 0, up = .02 } = {}) {
    for (let i = 0; i < n; i++) { const s = G.C * 7.1 + i, a = lerp(-.3, Math.PI + .3, chance(s, 1)), v = (.05 + .16 * chance(s, 2)) * wide; G.dots.push({ at: [at[0], at[1] - .05, at[2]], v: [Math.cos(a) * v + drift, -.03 * chance(s, 3), Math.sin(a) * v + up], t: G.C, life: 10 + 14 * chance(s, 4), colour: linear(colour), size: 1.3 + 1.1 * chance(s, 5) }); }
  }
  /* a light that dies away; it falls whole on the stage, but only in part on the figure beside it (own), or the drawing would burn out */
  const flare = (at, watts, frames, colour, size = .45, own = .4) => { G.flares.push({ at, watts, frames, colour: linear(colour), size, own, of: Math.abs(at[0] - hero.x) < Math.abs(at[0] - boss.x) ? hero.name : boss.name, t: G.C }); };
  const shake = (much, frames) => { G.shakes.push([G.T, much, frames]); }, gust = (x, y = 0, power = 1) => { G.gusts.push({ x, y, power: power * 9, t: G.C }); if (G.gusts.length > 4) G.gusts.shift(); };
  /* something flies from here to there: o: drawing (pose, or age -> pose or [pose, k]), set, frames, high (the bow), rate (frames a drawing), spin (degrees a frame), rests (the drawing or [pose, k] it ends as), stays (so long;
     else it is gone), bounces, scale, power, own, light [watts, colour, size], tail [colour, sparks, size], lands(at), path((0..1), age) -> [x, y, z] in place of the bow */
  function toss(o) {
    const [x0, y0, z0] = o.from, legs = [{ t: 0, d: o.frames, a: o.from, b: o.to, high: o.high ?? 1 }]; let last = legs[0];
    for (let i = 1; i <= (o.bounces || 0); i++) { const k = .22 ** i, dx = (o.to[0] - x0) * .16 * .5 ** i, dy = (o.to[1] - y0) * .16 * .5 ** i; last = { t: last.t + last.d, d: o.frames * .42 * .7 ** i, a: last.b, b: [last.b[0] + dx, last.b[1] + dy, last.b[2]], high: Math.max(.05, (o.high ?? 1) * k + Math.max(0, z0 - o.to[2]) * k * .5) }; legs.push(last); }
    const q = { ...o, legs, end: last.t + last.d, t: G.C + (o.after || 0) }; G.tossed.push(q); if (o.lands) wait((o.after || 0) + o.frames, () => o.lands(o.to)); return q;
  }
  function tossedAt(q, age) { if (q.path) return q.path(clamp(age / q.frames), age); const leg = q.legs.findLast(l => age >= l.t) || q.legs[0], u = ramp(age, leg.t, leg.t + leg.d); return [lerp(leg.a[0], leg.b[0], u), lerp(leg.a[1], leg.b[1], u), lerp(leg.a[2], leg.b[2], u) + 4 * leg.high * u * (1 - u)]; }
  /* a lamp that belongs to the fight: {at: place or () => place, watts, colour, size, flicker, of (the figure it belongs to), own (how much of it falls on that figure), shadow} */
  const lit = name => F.light?.[name] || 'ffffff';                 /* the light of what happens, as the fight says it: blow, guard, hurt, end; white when it says nothing */
  function lamp(name, o) { const q = G.lamps[name] = { size: .2, flicker: .1, ...o, watts: new Value(o.watts || 0), colour: linear(o.colour || 'ffffff') }; return q.watts; }
  const lampOf = name => { if (!G.lamps[name]) { problem('no lamp ' + name); return new Value(0); } return G.lamps[name].watts; };
  const dim = (part, to, frames = 20) => { const v = G.levels[part]; if (v) v.go(to, frames); else problem(`no lamp of the stage is called ${part}; there are ${Object.keys(G.levels).join(', ')}`); };

  /* ------------------------------------------------------------ camera: [x, y, z, pitch] */
  const cameraRaw = t => { const q = G.camera, u = q.e(ramp(t, q.t, q.t + q.d)); return q.a.map((v, i) => lerp(v, q.b[i], u)); };
  function cam(to, frames = 20, dx = 0, ease = smooth) { const p = typeof to === 'string' ? F.cameras[to] : to; if (!p) { problem('no camera ' + to); return; } G.camera = { a: cameraRaw(G.T), b: [p[0] + dx, p[1], p[2], p[3] ?? F.cameras.rest[3]], t: G.T, d: Math.max(.01, frames), e: ease }; }
  function cameraAt(t) {
    const p = cameraRaw(t); p[0] += .05 * Math.sin(t * .021); p[2] += .03 * Math.sin(t * .033 + 1); let x = 0, z = 0;
    for (const [t0, much, k] of G.shakes) { const e = much * dying(t - t0, k), n = Math.floor(t); x += e * (chance(n, t0) * 2 - 1); z += e * (chance(n, t0 + 7) * 2 - 1); }
    const near = Math.abs(p[1] / stage.camera.eye[1]); return { x: p[0] + x * near, y: p[1], z: p[2] + z * near, pitch: p[3] };
  }
  function project([x, y, z], cm = G.view.camera) {                /* -> cells of the 480 x 270 boards, cells a unit there */
    const r = cm.pitch * RAD, dx = x - cm.x, dy = y - cm.y, dz = z - cm.z, away = dy * Math.cos(r) - dz * Math.sin(r), up = dy * Math.sin(r) + dz * Math.cos(r), s = 135 / Math.tan(stage.camera.view / 2 * RAD) / Math.max(.2, away); return [240 + s * dx, 135 - s * up, s];
  }

  /* ------------------------------------------------------------ her blows */
  const ring = (lead, at, o = {}) => { const r = { hit: G.C + lead, at, state: 'wait', t: 0, kind: 'attack', ...o }; G.rings.push(r); return r; };
  const look = (name, ...a) => F.looks[name]?.(...a), side = x => clamp(x / 9, -.6, .6);
  /* a blow of hers lands. Seen at once; the count comes a moment later, since a key may be a little late. o: ring, base and perfect (damage), kind (the move, for parts[..].takes), big 1 or 2,
     last (only a last blow breaks a part), stop (frames everything stands still), at, colour, sound, dx, dy (where the number is written) */
  function strike(part, o = {}) {
    o = { base: 20, big: 1, stop: 4, colour: lit('blow'), dx: -20, dy: -34, ...o }; const at = o.at || boss.spot(part), r = o.ring; o.perfect ??= o.base * 1.4; if (r) r.landed = G.T;
    look('hit', at, o.big, o.kind); sparks([at[0], at[1] - .5, at[2]], 8 + 3 * o.big, o.colour, { drift: -.04 }); flare([at[0], at[1] - 1.3, at[2]], 240 + 90 * o.big, 4 + o.big, o.colour); shake(.05 + .03 * o.big, 3 + o.big); sound(o.sound || (o.big > 1 ? 'hit.big' : 'hit'), 1, side(at[0])); boss.flash(.18, 2).kick(-.08 - .06 * o.big); if (o.stop) freeze(o.stop); F.boss.flinch?.(part, o.big);
    always(function* () { let n = 0; while (r && r.state === 'wait' && n++ < 5) yield STEP; const well = !!r && r.state === 'perfect'; if (r && r.state === 'wait') { r.state = 'late'; r.t = G.T; } hurt(part, (well ? o.perfect : o.base) * (F.parts[part].takes?.[o.kind] ?? 1), well, { ...o, at }); });
  }
  function hurt(part, damage, well, { at, last = false, dx = 0, dy = -26 }) {
    const p = G.parts[part]; if (p.gone) return; let hp = p.hp - damage; const breaks = hp <= 0 && last; if (!breaks) hp = Math.max(1, hp); const lost = p.hp - Math.max(0, hp); p.hp = Math.max(0, hp); p.bar.set(p.hp / p.max); p.t = G.T; G.whole = Math.max(F.finishTakes, G.whole - (1 - F.finishTakes) * lost / G.sum); G.bossBar.set(G.whole);
    if (breaks) G.numbers.length = 0; number(Math.round(damage * F.scale * (breaks ? 2 : 1) + chance(G.T, 3) * 12), breaks ? 'break' : well ? 'perfect' : 'small', at, { dx, dy, under: well });
    if (well) { G.stats.perfect++; sound('perfect', 1, side(at[0])); label('perfect', at, { dx, dy: dy - (breaks ? 32 : 24) }); sparks([at[0], at[1] - .6, at[2]], 12, lit('blow'), { wide: 1.1 }); boss.flash(.24, 2); } if (breaks) run(shatter(part, at));
  }
  function* shatter(part, at) {
    const p = G.parts[part], own = F.parts[part]; G.breaking++; p.gone = true; p.goneT = G.T; later(5, () => banner('part.' + part + '.break', own.shown ?? 56)); if (F.marks) marks(own.marks ?? Math.ceil(F.marks / G.order.length), at); boss.flash(.42, 2);
    if (own.breaks) yield* own.breaks(at); else { sound('break'); shake(.2, 7); freeze(8); flare(at, 1200, 10, lit('end')); yield 30; } G.breaking--;
  }
  function marks(n, at) { const first = G.marks; for (let i = 0; i < n && first + i < F.marks; i++) { G.flying.push({ i: first + i, t: G.T + 18 + 4 * i, at }); later(44 + 4 * i, () => { G.markT[first + i] = G.T; sound('mark.' + (first + i + 1), 1, .4); }); G.marks++; } }

  /* ------------------------------------------------------------ blows at her: aim() when it starts, land() when it gets there */
  /* o: at (where the ring is), ok and block (her answer on that key: away, up, hold, cut or one of hero.answers; null: that key does nothing) */
  function aim(lead, o = {}) {
    const a = { ok: 'away', block: 'hold', ...o, hit: G.C + lead, act: null, over: false, struck: false }; a.ring = ring(lead, o.at || [hero.home[0] - .15, hero.home[1], 1.0], { kind: a.block ? 'defend' : 'dodge' }); G.aims.push(a); G.state = 'defend'; return a;
  }
  function answer(key) {
    const a = G.aims.find(a => !a.over && !a.act && a.hit - G.C <= COUNTS); if (!a) return; const left = key.a === 'block' || (key.a === 'tap' && key.x < 240 && a.block && a.ok), name = left ? a.block : a.ok || a.block; if (!name) return;
    a.act = name; a.lead = a.hit - G.C; a.at = G.T; a.ring.t = G.T; her(until(a, (F.hero.answers?.[name] || ANSWERS[name])(a)));
  }
  const her = g => run(function* () { G.hers++; yield* script(g); G.hers--; });
  function* until(a, g) { for (; ;) { const r = g.next(); if (r.done) return; yield r.value; if (a.struck) return; } }                     /* she stops what she does when the blow gets her */
  /* -> hit; dodge, dodge! ; block, block! ; cut, cut! (with ! = at the last moment). o: damage, counter (what she does after a perfect block), light (a small blow in a row: she keeps her place and can answer the next one) */
  function land(a, { damage = 20, counter = null, light = false } = {}) {
    const kind = { hold: 'block', cut: 'cut' }[a.act] || 'dodge', [far, near] = F.windows[a.act] || F.windows.away, v = !a.act || a.lead > far ? 'hit' : kind + (a.lead <= near ? '!' : ''), [x, y, z] = hero.place();
    a.over = true; a.result = v; a.ring.t = G.T; a.ring.state = v === 'hit' ? (a.act ? 'early' : 'late') : v.endsWith('!') ? 'perfect' : 'good';
    if (v === 'hit') { a.struck = true; if (a.act) label('early', [x, y, 2.1]); her(struck(damage, light)); }
    else if (kind === 'dodge') { G.stats.dodge++; label('dodged', [x, y, z + 2.1]); if (v === 'dodge!') { sound('perfect', .8, .4); if (!a.plain) { sound('slow'); freeze(12, .35); } } }
    else if (kind === 'cut') { G.stats.block++; look('cut', [x - .7, y - .1, 1.1], v === 'cut!'); sound(v === 'cut!' ? 'cut.big' : 'cut', 1, .3); if (v === 'cut!') { G.stats.perfect++; label('perfect', [x, y, 2.2]); } }
    else her(blocked(v, damage, counter)); return v;
  }
  function hurtHer(damage, through) { G.hp = Math.max(0, G.hp - damage); G.hpBar.set(G.hp / F.hero.hp); G.hurtT = G.T; if (!through) G.stats.hurt++; const [x, y, z] = hero.place(); number(Math.round(damage * F.scale + chance(G.T) * 9), 'hers', [x, y, z + 1.5], { dy: -6 }); }
  function* struck(damage, light) {
    const [x, y] = hero.place(), P = F.hero.poses; hero.stop(); sound('hurt', light ? .8 : 1, .4); shake(light ? .06 : .12, 5); freeze(light ? 2 : 4); flare([x - .4, y - 1.2, 1.2], 260, 4, lit('hurt')); look('hurt', [x - .3, y - .1, 1.1]); hero.flash(.55, 2.5); hurtHer(damage); if (light && G.hp > 0) { hero.pose(P.graze || P.hurt, 6).kick(.22, 4); return; }
    hero.pose(G.hp > 0 ? P.hurt : [...P.hurt.slice(0, -1), ...(P.down || P.hurt.slice(-1))], G.hp > 0 ? 18 : 1e9).to(x + .8, 12, out); if (G.hp > 0) { yield 20; yield* goHome(); }
  }
  function* blocked(v, damage, counter) {
    const [x, y] = hero.place(), big = v === 'block!', at = [x - .75, y - .15, 1.15]; hero.stop(); sound(big ? 'block.big' : 'block', 1, .3); look('block', at, big); sparks(at, big ? 26 : 12, lit('guard'), { wide: 1.4, drift: .03 }); flare([x - .8, y - 1.2, 1.2], big ? 620 : 300, 6, lit('guard')); freeze(big ? 8 : 3); shake(.1, 5); label('blocked', [x, y, 2.2]); G.stats.block++; hero.to(x + (big ? .22 : .75), 9, out);
    if (!big) { hurtHer(Math.round(damage * F.throughBlock), true); yield 16; hero.pose(F.hero.poses.settle, 6); yield* goHome(); return; } yield 7; if (counter) { label('counter', [x - .2, y, 2.7]); yield* counter(); } else yield 6; yield* goHome();
  }

  /* ------------------------------------------------------------ how she moves by herself */
  const dust = (x, y, much = 1) => look('dust', [x, y, 0], much);
  function* leapTo(x1, high, frames, y1 = hero.home[1]) { const [x0, y0, z0] = hero.place(); hero.stop(); sound('hop', 1, .1); hero.pose(F.hero.poses.jump).way(frames, u => [lerp(x0, x1, u), lerp(y0, y1, u), lerp(z0, hero.home[2], u) + 4 * high * u * (1 - u)]); yield frames; sound('step', 1, .1); dust(x1, y1 - .1, .6); hero.pose(F.hero.poses.settle, 6); }
  function* goHome() { const x = hero.home[0], d = x - hero.place()[0]; if (Math.abs(d) < .15 && !hero.going) { hero.x = x; return; } if (d > 6) { yield* leapTo(x - .45 * d, 1.25, 17); yield 4; yield* leapTo(x, .95, 14); } else yield* leapTo(x, lerp(.7, 1.6, clamp(d / 5)), lerp(11, 20, clamp(d / 5))); yield 4; }
  const ANSWERS = {
    *away() { yield* leapTo(hero.home[0] + 1.35, 1.35, 17); yield 5; yield* goHome(); },
    *up(a) { const [x, y] = hero.place(), n = Math.max(20, a.lead + 12); hero.stop(); sound('hop', 1.2, .4); hero.pose(F.hero.poses.jump).way(n, u => [x + .4 * u, y, hero.home[2] + 4 * 2.4 * u * (1 - u)]); yield n; sound('step', 1, .4); dust(x + .4, y - .1, .6); hero.pose(F.hero.poses.settle, 6); yield 6; yield* goHome(); },
    *hold() { hero.stop(); sound('ready'); hero.pose(F.hero.poses.hold); },
    *cut(a) { hero.stop(); hero.pose(F.hero.poses.cut || F.hero.poses.hold); yield a.lead + 12; if (!G.aims.some(b => !b.over)) hero.pose(F.hero.poses.settle, 6); },
  };
  function* settled() { while (G.hers || G.breaking || (G.hp > 0 && Math.abs(hero.place()[0] - hero.home[0]) > .2)) { yield STEP; } }                       /* until she is home and nothing falls any more */

  /* ------------------------------------------------------------ choosing, and the way of the whole fight */
  const PRESS = new Set(['ok', 'block', 'tap']), press = () => G.keys.some(k => PRESS.has(k.a)), open = p => !F.parts[p].open || !!F.parts[p].open(), left = () => G.order.filter(p => !G.parts[p].gone);
  function* pressed() { do yield STEP; while (!press()); }
  function* choose() {
    G.state = 'choose'; mood('menu'); const list = left().filter(p => !F.parts[p].hidden?.()), moves = Object.keys(F.moves), next = (all, one, by) => all[(all.indexOf(one) + by + all.length) % all.length]; cam('choose', 26);
    const s = G.choice = { t0: G.T, list, part: list.includes(G.last) && open(G.last) ? G.last : list.find(open) || list[0], move: G.lastMove || moves[0], t: G.T, before: null, moveT: -1e9, ok: 0, no: -1e9 };
    for (; ;) {
      for (const k of G.keys) {
        let p = s.part, m = s.move, ok = k.a === 'ok'; if (k.a === 'left' || k.a === 'right') p = next(list, p, k.a === 'left' ? -1 : 1); if (k.a === 'up' || k.a === 'down') m = next(moves, m, k.a === 'up' ? -1 : 1); if (k.a === 'tap') { if (k.part && list.includes(k.part)) p = k.part; if (k.move) { m = k.move; ok = true; } }
        if (p !== s.part) { s.before = s.part; s.part = p; s.t = G.T; sound('move'); } if (m !== s.move) { s.move = m; s.moveT = G.T; sound('move', .8); }
        if (ok) { if (!open(s.part)) { s.no = G.T; sound('no'); } else { s.ok = G.T; sound('ok'); G.last = s.part; G.lastMove = s.move; yield 7; G.state = 'attack'; later(8, () => { if (G.choice === s) G.choice = null; }); return s; } }
      } yield STEP;
    }
  }
  function* story() {
    G.state = 'title'; emit('title'); cam(F.cameras.start || 'rest', .01); yield* pressed(); G.state = 'intro'; G.introT = G.T; G.beat0 = G.T; sound('start'); cue('intro');
    const g = F.intro ? F.intro() : null; if (g) for (; ;) { const r = g.next(); if (r.done) break; let n = r.value ?? STEP; while (n > 1e-6 && !G.skipped) { yield Math.min(n, STEP); n -= STEP; if (G.T > G.introT + 6 && press()) G.skipped = true; } }                 /* a key goes past the intro: it runs to its end without waiting */
    if (G.skipped) { emit('stopcue'); G.beat0 = G.T; G.shakes.length = G.effects.length = G.flares.length = 0; boss.pose(null).stop(); hero.pose(null).stop(); boss.x = boss.home[0]; hero.x = hero.home[0]; }
    cam('rest', G.skipped ? .01 : 20); G.bars.go(0, 16); emit('loops'); G.boardT = G.T; sound('board', 1, -.3); G.clock0 = G.T; yield 8;
    while (left().length) {
      const s = yield* choose(); mood('fight'); cam(s.part in F.cameras ? s.part : 'rest', 18); yield* F.moves[s.move](s.part); while (G.breaking) yield STEP; yield* goHome(); yield* settled(); G.rings = []; if (!left().length) break;
      G.state = 'watch'; cam('rest', 20); yield* F.enemy(); yield* settled(); G.aims = []; boss.pose(null); if (G.hp <= 0) yield* fallen();
    }
    G.state = 'ready'; cam('ready' in F.cameras ? 'ready' : 'rest', 20); mood('ready'); while (F.marks && G.markT.filter(t => t !== undefined).length < G.marks) yield STEP; G.readyT = G.T; sound('charged'); yield 6; yield* pressed(); sound('ok'); yield onBeat(0); G.state = 'finish'; G.bars.go(1, 16); mood('', 2); cue('finish'); G.finishT = G.T;
    if (F.finish) { let done = false; always(function* () { yield* F.finish(); done = true; }); while (!done) yield STEP; } G.state = 'win'; G.winT = G.T; sound('win', .9); yield 20; yield* pressed(); sound('ok'); G.over = true;
  }
  /* the last blow of the finish: the bar runs empty */
  function finishing(share = 1, shown = 9999, at = boss.spot('*'), o = {}) { G.whole = share >= 1 ? 0 : Math.max(.02, G.whole - F.finishTakes * share); G.bossBar.set(G.whole); if (share >= 1) { G.endT = G.T; G.numbers.length = 0; } number(shown, share >= 1 ? 'last' : 'break', at, o); }
  function* fallen() {
    G.state = 'lose'; mood('', 6); cue('lose'); G.loseT = G.T; dim('key', .42, 40); yield 40; yield* pressed(); sound('ok'); G.state = 'watch'; G.hp = F.hero.hp; G.hpBar.set(1); dim('key', 1, 20); G.rings = []; G.aims = []; G.loseT = 0; hero.pose(F.hero.poses.settle, 8); yield* goHome(); F.again?.(); yield 10;
  }

  /* ------------------------------------------------------------ start, keys, one step */
  function define(f) { told = f; }
  function begin(data) {                                           /* {stage, art}: once, when everything is there */
    if (!told) throw new Error('fight.js does not call Rules.define(...)'); ({ stage, art } = data); const lean = stage.camera.pitch * RAD, [x, y, z] = stage.camera.eye; upright = [Math.sin(lean), Math.cos(lean)]; fresh(true); const f = told(kit);
    F = { beat: 12, scale: 13, finishTakes: .3, throughBlock: .25, marks: 0, looks: {}, air: [], lamps: {}, flicker: {}, ...f, windows: { ...WINDOWS, ...f.windows } };
    F.cameras = { rest: [x, y, z, stage.camera.pitch], choose: [f.boss.at[0] * .4, y * .87, z * .91, stage.camera.pitch], ...f.cameras }; F.hero = { hp: 100, idle: c => ['idle', c / 6], ...f.hero }; F.hero.poses = { jump: [['idle']], settle: [['idle']], hold: [['idle']], hurt: [['idle']], ...f.hero.poses }; F.boss = { idle: c => ['idle', c / 6], ...f.boss };
    for (const [name, p] of Object.entries(f.parts)) if (!(p.hp > 0)) throw new Error(`parts.${name} needs hp`); if (!Object.keys(f.moves || {}).length || typeof f.enemy !== 'function') throw new Error('a fight needs moves and *enemy()');
  }
  function fresh(empty) {
    for (const k in G) delete G[k]; Object.assign(G, { T: 0, C: 0, n: 0, state: '', keys: [], pressed: {}, log: [], onStage: [], onClock: [], slows: [], parts: {}, order: [], hp: 100, hpBar: new Bar(), hurtT: -1e9, whole: 1, bossBar: new Bar(), sum: 1, breaking: 0, hers: 0, marks: 0, markT: [], flying: [], stats: { perfect: 0, dodge: 0, block: 0, hurt: 0 }, effects: [], dots: [], flares: [], shakes: [], gusts: [], tossed: [], lamps: {}, levels: {}, rings: [], aims: [], labels: [], numbers: [], banner: null, note: null, choice: null, guests: new Set(), told: {}, mood: '', beat0: 0 });
    for (const name of ['key', 'sky', ...stage.parts]) G.levels[name] = new Value(1, 'T'); G.exposure = new Value(1, 'T'); G.near = new Value(1, 'T'); G.bars = new Value(1, 'T'); G.camera = { a: [0, -19.6, 5.9, 11], b: [0, -19.6, 5.9, 11], t: 0, d: 1, e: smooth }; G.view = { camera: { x: 0, y: -19.6, z: 5.9, pitch: 11 }, t: 0, c: 0 };
    if (empty) return; for (const [name, p] of Object.entries(F.parts)) { G.order.push(name); G.parts[name] = { hp: p.hp, max: p.hp, gone: false, bar: new Bar(), t: -1e9, goneT: -1e9 }; } G.sum = Object.values(F.parts).reduce((a, p) => a + p.hp, 0); G.hp = F.hero.hp; hero.fresh(F.hero); boss.fresh(F.boss); for (const [name, l] of Object.entries(F.lamps)) lamp(name, l);
    const first = F.cameras.start || F.cameras.rest; G.camera.a = G.camera.b = first.slice(); F.start?.(); run(story()); return G;
  }
  function key(k) { if (typeof k === 'string') k = { a: k }; G.pressed[k.a] = G.T; G.keys.push(k); }
  function onKeys() {
    const k = G.keys.find(k => PRESS.has(k.a)); if (!k) return; if (G.state === 'defend') { answer(k); return; } if (G.state !== 'attack') return; const r = G.rings.find(r => r.kind === 'attack' && r.state === 'wait'); if (!r) return; const d = r.hit - G.C, [far, near] = F.windows.attack; if (d > far) return;
    r.state = r.landed && G.T - r.landed > 2.6 ? 'late' : d > near ? 'early' : 'perfect'; r.t = G.T; if (r.state === 'early') { sound('early'); label('early', r.at, { dy: -72 }); }
  }
  function step() {
    const v = speed(G.T); G.n++; G.T += STEP; G.C += STEP * v; if (G.keys.length) onKeys(); G.onStage = turn(G.onStage, G.C); G.onClock = turn(G.onClock, G.T); G.keys.length = 0; if (G.n % 30) return; const { T, C } = G;
    G.effects = G.effects.filter(e => C - e.t < e.step * e.frames.length + (e.stay || 0)); G.flares = G.flares.filter(l => C - l.t < l.frames * 7); G.shakes = G.shakes.filter(s => T - s[0] < s[2] * 7); G.slows = G.slows.filter(s => T < s[1]); G.dots = G.dots.filter(d => C - d.t < d.life); G.rings = G.rings.filter(r => r.state === 'wait' || T - r.t < 30); G.labels = G.labels.filter(w => T - w.t < w.life + 10); G.numbers = G.numbers.filter(q => T - q.t < 60);
    G.flying = G.flying.filter(q => T < q.t + 30); G.tossed = G.tossed.filter(q => C - q.t < (q.stays === true ? 1e9 : q.end + (q.stays || 0))); for (const a of actors) { a.kicks = a.kicks.filter(k => C - k[0] < 60); a.flashes = a.flashes.filter(f => T < f[0] + f[2]); a.lifts = a.lifts.filter(l => C < l.t + l.d); }
  }

  /* ------------------------------------------------------------ the picture of this moment */
  function view(ahead = 0) {
    const t = G.T + ahead * STEP, c = G.C + ahead * STEP * speed(G.T), drawn = [], lamps = [], figures = [], camera = cameraAt(t); G.view = { camera, t, c };
    for (const a of actors) { if (a.hidden || !(a === hero || a === boss || G.guests.has(a))) continue; const d = a.draw(t, c, drawn); if (d && d.shadow) figures.push(d); }
    for (const e of G.effects) { const i = Math.floor((c - e.t) / e.step), n = e.frames.length; if (c < e.t || (i >= n && c - e.t >= n * e.step + (e.stay || 0))) continue; const picture = frame(e.set, e.pose || e.set, e.frames[Math.min(i, n - 1)]); if (picture) drawn.push({ picture, x: e.at[0], y: e.at[1], z: e.at[2], flip: e.flip, turn: e.turn, scale: e.scale, power: e.power, fade: e.fade, tint: e.tint }); }
    for (const q of G.tossed) {
      const age = c - q.t; if (age < 0) continue; const [x, y, z] = tossedAt(q, Math.min(age, q.end)), flies = age < q.legs[0].d, over = age > q.end, end = q.stays === true ? 1e9 : q.end + (q.stays || 0); if (age >= end) continue; const r = over && q.rests !== undefined ? q.rests : typeof q.drawing === 'function' ? q.drawing(age) : [q.drawing ?? '', Math.min(age, q.end) / (q.rate || 3)], [pose, k] = Array.isArray(r) ? r : [r, 0], picture = frame(q.set, pose === '' ? q.set : pose, k);
      if (picture) drawn.push({ picture, x, y, z, flip: q.flip, scale: q.scale, power: q.power, own: q.own, tint: q.tint, turn: q.spin ? Math.round(q.spin * Math.min(age, q.end) / 15) * 15 * RAD : 0, fade: (q.fade ?? 1) * clamp((end - age) / 8) });
      if (q.light && flies) lamps.push({ x, y: y - .35, z, watts: q.light[0] * flicker(t * 1.5, 40), colour: linear(q.light[1]), size: q.light[2] || .15, shadow: false });
      if (q.tail && flies) for (let i = 1; i <= q.tail[1]; i++) { const p = tossedAt(q, Math.max(0, age - .8 * i)); drawn.push({ spark: linear(q.tail[0]), x: p[0], y: p[1] + .01, z: p[2], size: (q.tail[2] || 8) * (1 - i / (q.tail[1] + 2)), power: 2.2 - 1.6 * i / q.tail[1], soft: true }); }
    }
    for (const q of G.dots) { const a = c - q.t; if (a < 0 || a > q.life) continue; const z = q.at[2] + q.v[2] * a - .0045 * a * a; if (z > 0) drawn.push({ spark: q.colour, x: q.at[0] + q.v[0] * a, y: q.at[1] + q.v[1] * a, z, size: q.size, power: 9 * (1 - a / q.life) }); }
    /* what drifts in the air: {colour, count, power, size, box: [x0, y0, z0, x1, y1, z1], drift: [x, y, z] in its life, life} */
    F.air.forEach((a, j) => { const b = a.box, d = a.drift || [0, 0, 1], colour = linear(a.colour); for (let i = 0; i < a.count; i++) { const life = (a.life || 160) * (.7 + .6 * chance(i, j)), q = t + i * 37.7, u = q / life % 1, n = Math.floor(q / life), show = Math.sin(Math.PI * u) * (.55 + .45 * Math.sin(t * .11 + i * 2.4)); if (show > .05) drawn.push({ spark: colour, x: lerp(b[0], b[3], chance(n, i + 9)) + d[0] * u + .35 * Math.sin(t * .02 + i), y: lerp(b[1], b[4], chance(n, i + 70)) + d[1] * u, z: lerp(b[2], b[5], chance(n, i + 31)) + d[2] * u, size: i % 3 ? a.size || 1.3 : (a.size || 1.3) * 1.5, power: (a.power || 4) * show }); } });
    for (const [name, l] of Object.entries(G.lamps)) { const watts = l.watts.at(l.watts.clock === 'T' ? t : c); if (watts < 1.5) continue; const at = typeof l.at === 'function' ? l.at(t, c) : l.at; if (at) lamps.push({ x: at[0], y: at[1], z: at[2], watts: watts * flicker(t, name.length * 7, l.flicker), colour: l.colour, size: l.size, of: l.of, own: l.own, shadow: l.shadow }); }
    let strong = G.flares.map(l => ({ l, v: l.watts * dying(c - l.t, l.frames) })).filter(q => q.v > 6).sort((a, b) => b.v - a.v).slice(0, 2); for (const { l, v } of strong) lamps.push({ x: l.at[0], y: l.at[1], z: l.at[2], watts: v, colour: l.colour, size: l.size, of: l.of, own: l.own });
    const low = G.hp > 0 && G.hp <= F.hero.hp * .34 && !['win', 'finish', 'title'].includes(G.state) ? .10 + .05 * Math.sin(t * .22) : 0, lost = G.loseT ? smooth((t - G.loseT) / 40) : 0, levels = {}; for (const name in G.levels) levels[name] = G.levels[name].at(t) * (name === 'key' || name === 'sky' ? 1 : flicker(t, name.length, F.flicker[name] ?? .09));
    const scene = { time: t / 30, camera, levels, lamps, drawn, figures: figures.slice(0, 4), near: G.near.at(t), exposure: G.exposure.at(t) * (1 - .35 * lost), breeze: F.breeze ?? 1, gusts: G.gusts.map(b => ({ x: b.x, y: b.y, power: b.power, time: (c - b.t) / 30 })), stir: Math.max(0, ...G.gusts.map(b => b.power / 9 * dying(c - b.t, 14))), edge: [.32, .02, .03, clamp(Math.max(low, .5 * dying(t - G.hurtT, 6)) + lost * .5)] };
    F.view?.(scene, t, c); drawn.sort((a, b) => b.y - a.y); return scene;
  }

  const kit = {
    G, clamp, lerp, smooth, out, into, even, ramp, dying, chance, wander, flicker, Value, hero, boss, actor, find, frame, count, row, run, always, later, wait, onBeat, freeze, sound, mood, hush, cue, sting, label, note, banner, number, effect, sparks, flare, shake, gust, toss, lamp, lampOf, dim, cam, project, ring, strike, aim, land, her, struck, leapTo, goHome, settled, pressed, finishing, dust, open, left, linear,
  };
  return { ...kit, define, begin, fresh, step, view, key, press, STEP, SEEN, problems, cameraAt, get F() { return F; }, get art() { return art; }, set listen(f) { listen = f; } };
})();
