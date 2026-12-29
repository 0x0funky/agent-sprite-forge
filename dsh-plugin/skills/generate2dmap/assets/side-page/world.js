'use strict';
/* The street as a body feels it: what it can stand on, walls, water, one step of its way; the keys; the camera that follows.
   Nothing here is drawn or heard, so a game can also run without a browser. x goes right, z up, in units of 36 cells (the level's
   "cells"); a body stands with its feet at z. Sixty steps a second. */
const World = (() => {
  const S = 60, NAMES = ['left', 'right', 'up', 'down', 'jump', 'attack', 'guard'], keys = {}, pressed = {}; let T = null, piers = [], low = -6, left = 0, right = 0;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), sign = v => v < 0 ? -1 : 1, toward = (v, to, by) => v < to ? Math.min(to, v + by) : Math.max(to, v - by);

  function start(town) {
    T = town; const floors = Object.values(T.floors), boxes = floors.map(f => f.box); for (const k of NAMES) keys[k] = pressed[k] = 0;
    left = Math.min(...boxes.map(b => b[0])) + 8; right = Math.min(T.end, Math.max(...boxes.map(b => b[1]))) - .6;                    /* the camera needs street beyond the place where a body has to stop */
    if (left > right - 4) left = Math.min(...boxes.map(b => b[0])) + .6;
    piers = boxes.filter(b => !boxes.some(o => o !== b && o[4] < b[4] - .5 && o[0] < b[1] && o[1] > b[0]));                             /* below its planks a pier is a wall; one can walk below a bridge */
    low = (T.water ?? Math.min(...boxes.map(b => b[4])) - 3) - 1.2;
  }
  /* chance that comes out the same every time: a film and a test see the same game */
  let seed = 7; const rnd = (a = 1, b = 0) => { seed = (seed * 48271) % 2147483647; return b + (a - b) * (seed / 2147483647); };

  /* every height one can stand on at x: floors, and the tops of things ("stands") */
  function grounds(x, r = .3) {
    const out = []; for (const n in T.floors) { const [a, b, , , z] = T.floors[n].box; if (x > a - r * .6 && x < b + r * .6) out.push(z); }
    for (const [a, b, z] of T.stands) if (x > a - r * .5 && x < b + r * .5) out.push(z); return out;
  }
  /* the side of a thing that cannot be passed -> [its edge, 1 when it stands to the right of the body, else -1] */
  function wall(x0, x1, z) { for (const [a, b, top, through] of T.stands) if (!through && z < top - .25 && x1 > a && x0 < b) return x1 - a < b - x0 ? [a, 1] : [b, -1]; return null; }

  /* one step of a body {x, z, vx, vz, ground, floor} by its speed -> 'land', 'fell' (into the water) or ''. o.toes: how far its toes reach for an edge */
  function move(o, r = .3) {
    o.x += o.vx / S; const w = wall(o.x - r, o.x + r, o.z); o.bump = 0; if (w) { o.x = w[0] - w[1] * (r + .001); o.vx = 0; o.bump = w[1]; }
    for (const [a, b, , , z] of piers) { if (o.z >= z - .5 || o.z < z - 5 || o.x <= a - r || o.x >= b + r) continue; if (o.x - a < b - o.x) { o.x = a - r; o.vx = Math.min(0, o.vx); } else { o.x = b + r; o.vx = Math.max(0, o.vx); } }
    if (o.x < left) { o.x = left; o.vx = Math.max(0, o.vx); } if (o.x > right) { o.x = right; o.vx = Math.min(0, o.vx); }
    if (o.toes && !o.ground && o.vz <= 0 && o.vx) { const x = o.x + sign(o.vx) * o.toes; for (const g of grounds(x, 0)) if (g > o.z + .02 && g < o.z + .5) { o.x = x; o.z = g + .01; } }
    const was = o.z; o.z += o.vz / S; if (o.vz > 0) { o.ground = false; return ''; }
    const under = grounds(o.x, r).filter(g => was >= g - .02 && o.z <= g); if (!under.length) { o.ground = false; return o.z < low ? 'fell' : ''; }
    const hit = !o.ground; o.fast = o.vz; o.z = o.floor = Math.max(...under); o.vz = 0; o.ground = true; return hit ? 'land' : '';
  }
  /* a place to come back to: not at an edge, on a floor and not on a thing */
  const safe = o => Object.values(T.floors).some(({ box: [a, b, , , z] }) => o.x > a + .7 && o.x < b - .7 && Math.abs(z - o.z) < .05 && b - a > 3);

  function key(name, down) { if (!(name in keys)) return; if (down && !keys[name]) pressed[name] = 1; keys[name] = down ? 1 : 0; }
  /* what was newly pressed since the last step */
  function news() { const out = { ...pressed }; for (const k in pressed) pressed[k] = 0; return out; }
  function still() { for (const k in keys) keys[k] = pressed[k] = 0; }

  /* the camera stands level, 20 units before the street, and shows `view` units from top to bottom; it is shifted up like a view camera, so that every front stays straight */
  const camera = (x, floor = 0, view = 12.5, more = {}) => ({ x, z: floor + view * .4, view, back: 20, shift: .24, ...more });
  /* dark things close to the lens ("near" of the level): they hang in from above or stand in from below, `share` of the picture's height */
  function near(cam) {
    const y = -8.2, d = cam.back + y, f = 2 * cam.back / cam.view, top = cam.z + (1 - cam.shift) * d / f, bottom = cam.z - (1 + cam.shift) * d / f, high = top - bottom, cells = 58, out = [];
    for (const n of T.air.near || []) { const [, , w, h] = T.air.things[n.thing], z = n.from === 'above' ? top - n.share * high : bottom + n.share * high - h / cells, one = { thing: n.thing, x: n.x, y, z, cells, turned: !!n.turned }; out.push(one); if (n.both) out.push({ ...one, x: n.x - w / cells, turned: !one.turned }); }
    return out;
  }
  /* what is in the air ("air" of the level) at the time t, as sparks for Draw.draw: bits that fall, rise or drift through the whole depth of the picture, and places
     smoke rises from. Nothing but the time moves them, so they are the same in every film. S: what a game shows; with S.air = false it has an air of its own */
  const dice = i => { const v = Math.sin(i * 127.1 + 311.7) * 43758.5453; return v - Math.floor(v); }, wrap = (v, w) => ((v % w) + w) % w;
  function air(S) {
    const list = T.weather || [], c = S.camera, t = S.time || 0, out = []; if (!list.length || S.air === false) return S;
    list.forEach((a, n) => {
      const many = a.count ?? (a.smoke ? 9 : 150), swing = a.swing ?? .25, drift = a.drift ?? 0, tone = i => a.colours[dice(i + .7) * a.colours.length | 0], look = { round: a.round ?? !!a.smoke, power: a.power ?? .8 };
      if (a.smoke) {
        const high = a.high ?? 2.6, fast = Math.abs(a.fall ?? .4) || .4; a.smoke.forEach(([x, y, z], j) => { for (let k = 0; k < many; k++) { const i = n * 997 + j * 61 + k, age = wrap(t * fast / high + k / many + dice(j + 3) + dice(i) * .05, 1);
          out.push({ ...look, spark: tone(i), x: x + drift * age * high / fast * (.4 + .6 * age) + swing * .5 * Math.sin(t * 1.3 + k * 2.4) * age, y, z: z + age * high, size: (a.size ?? .3) * (.25 + .75 * Math.sin(Math.PI * Math.min(1, age * 1.02)) ** .8), fade: (a.fade ?? .5) * Math.min(1, 4 - 4 * age) }); } }); return;
      }
      const [near_, far] = a.y || [-7, 26], fall = a.fall ?? 1;
      for (let k = 0; k < many; k++) {
        const i = n * 997 + k, p = dice(i), q = dice(i + .3), own = .7 + .6 * dice(i + .5), y = near_ + dice(i + .9) ** 2 * (far - near_), d = c.back + y, high = c.view * d / c.back * 1.3, wide = high * 2, top = c.z + high * (.5 - c.shift / 2);
        out.push({ ...look, spark: tone(i), x: c.x - wide / 2 + wrap(p * wide + drift * own * t + swing * Math.sin(t * (.7 + q) + q * 40) - c.x, wide), y, z: top - wrap(q * high + fall * own * t + swing * .3 * Math.sin(t * 1.6 + p * 40) + top, high), size: (a.size ?? .03) * (.7 + .6 * dice(i + .2)), fade: a.fade ?? 1 });
      }
    }); return { ...S, drawn: [...(S.drawn || []), ...out] };
  }
  /* a camera {x, floor, want, view, lead} that looks ahead of a runner and stays calm in height while he jumps */
  function follow(c, o, fast, at_once) {
    c.view ??= 12.5; c.lead = toward(c.lead || 0, clamp(o.vx / fast, -1, 1) * 1.9 + (o.face || 1) * .9, .045); const x = o.x + c.lead; c.x = c.x === undefined || at_once ? x : c.x + (x - c.x) * .085;
    if (o.ground) c.want = o.floor; else if (o.z < c.floor - .2) c.want = Math.max(c.floor - 1.2, o.z); else if (o.z - c.floor > 4.2) c.want = o.z - 3.2; c.floor = c.floor === undefined || at_once ? c.want ?? 0 : c.floor + (c.want - c.floor) * .07;
    const half = c.view * 8 / 9; c.x = clamp(c.x, Math.min(left, right) + half - 2, Math.max(left + half - 2, right - half + 2)); return c;
  }
  return { start, grounds, wall, move, safe, key, news, still, keys, camera, near, air, follow, rnd, clamp, sign, toward, S, get left() { return left; }, get right() { return right; }, get town() { return T; } };
})();
