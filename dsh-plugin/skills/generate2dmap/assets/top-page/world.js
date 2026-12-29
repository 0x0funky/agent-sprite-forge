'use strict';
/* Whoever walks through a map: keys, walking, what stops a foot, the camera that follows, the grass that gives way, what flies in the wind. 60 steps a second, lengths in cells. */
const World = (() => {
  let files, map, walk, kinds, W, H, ww, kw, noise, half = 7, deep = 5, hold = {}, order = [], stick = null, hero = null, people = [], cam = null, tick = 0, steps = [], bits = [], puffs = [], feet = [], walls = [], events = [], seed = 1, name = '', who = null;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647, clamp = (v, a, b) => v < a ? a : v > b ? b : v, figures = () => files.maps.figures;

  /* the same wind as in the picture */
  function read(picture) { const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(picture, 0, 0); const d = x.getImageData(0, 0, 256, 256).data; return (u, v, k) => d[((((v * 256) | 0) & 255) * 256 + (((u * 256) | 0) & 255)) * 4 + k] / 255; }
  function gust(x, y) { const [strength, speed, way] = map.light.wind, t = tick / 60 * speed, a = noise(x / 512 - t * .15 * way + 4096, y / 512 - t * .02 + 4096, 0), b = noise(x / 190 - t * .4 * way + 4096, y / 190 - t * .05 + 4096, 1), v = clamp((a * .74 + b * .32 - .4) / .52, 0, 1); return v * v * (3 - 2 * v) * strength; }

  const free = (x, y) => { x |= 0; y |= 0; if (x < 0 || y < 0 || x >= W || y >= H) return false; const i = x >> 1; return (walk[(y >> 1) * ww + (i >> 3)] >> (7 - (i & 7)) & 1) === 1; };
  const walled = (x, y) => walls.some(b => Math.abs(x - b[0]) < b[2] + half && y > b[1] - b[3] && y < b[1] + deep);                          /* what stands there only for a while: [x, y of its foot, half its width, its depth] */
  const at_ = (p, x, y) => Math.abs(x - p.x) < 6.5 + half && y > p.y - 5.5 && y < p.y + deep, met = (x, y) => people.some(p => p !== who && !p.going && !p.hidden && !p.open && at_(p, x, y) && !(who && at_(p, who.x, who.y)));      /* somebody stands there. Whoever walks is no wall, and nobody is held by one he already stands in; open: he lets everybody through */
  const stand = (x, y) => !walled(x, y) && !met(x, y) && free(x - half, y) && free(x + half, y) && free(x - half, y - deep) && free(x + half, y - deep) && free(x, y) && free(x, y - deep);
  const under = (x, y) => map.kinds[kinds[(clamp(y | 0, 0, H - 1) >> 2) * kw + (clamp(x | 0, 0, W - 1) >> 2)]] || { step: '' };                    /* the kind of ground under a place: {step: its name for the sound, dust: a colour or nothing} */

  function start(all) { files = all; noise = read(files.noise); }
  /* somebody of map.figures at a place; face: front, back, left, right, and front_left, front_right, back_left, back_right (a figure without such drawings shows its side) */
  function body(figure, x, y, face = 'front') { const b = { figure, x, y, face: 'front', flip: false, going: false, phase: 0, rest: 0, dx: 0, dy: 0, hidden: false }; look(b, face); return b; }
  function look(b, face) { const to = /left|right/.exec(face)?.[0], deep = /front|back/.exec(face)?.[0]; b.face = !to ? face : deep ? deep + '_side' : 'side'; b.flip = !!to && (figures()[b.figure].sideLooks === 'left') !== (to === 'left'); b.late = 0; }
  function enter(which, at, face) {
    name = which; map = files[which + '-map']; walk = files[which + '-walk']; kinds = files[which + '-kinds']; [W, H] = map.size; [half, deep] = map.body; ww = Math.ceil(Math.ceil(W / 2) / 8); kw = Math.ceil(W / 4); steps = []; puffs = []; walls = []; feet = []; events = [];
    Draw.land(which); Draw.rows = map.view; const [x, y] = at || map.start; hero = who = body('hero', x, y, face || map.face); people = map.people.map(([figure, x, y, face], i) => ({ ...body(figure, x, y, face), rest: i * 37 })); settle(); return map;
  }
  /* the camera at once at the hero, what flies all over the view: at the start, and when the picture has got another shape */
  function settle() { if (!hero) return; cam = { x: hero.x, y: hero.y - 20, v: 0 }; hold_(); bits = map.air.flatMap(blown); }
  function hold_() { const [vw, vh] = Draw.view; cam.x = W > vw ? clamp(cam.x, vw / 2, W - vw / 2) : W / 2; cam.y = H > vh ? clamp(cam.y, vh / 2, H - vh / 2) : H / 2; }
  function key(k, down) { if (['left', 'right', 'up', 'down'].includes(k)) { order = order.filter(q => q !== k); if (down) order.push(k); } hold[k] = down ? 1 : 0; }
  function still() { hold = {}; order = []; stick = null; }
  /* where the keys, the pad or the finger want to go: -1, 0, 1 across and down */
  function wish() { return stick || [(hold.right ? 1 : 0) - (hold.left ? 1 : 0), (hold.down ? 1 : 0) - (hold.up ? 1 : 0)]; }

  /* ---- walking. The drawings follow the clock of the figure's own motion; a foot that comes down is told to the caller */
  function at(ms, t, once) { let all = 0; for (const m of ms) all += m; let left = once ? Math.min(t, all - 1) : t % all, k = 0; while (left >= ms[k]) left -= ms[k++]; return k; }
  const MS = 1000 / 60, either = (set, b) => [b.flip ? b.face + '_left' : b.face, b.face, b.face.endsWith('_side') ? 'side' : b.face, 'front', 'side', 'back'].find(n => set[n]);      /* its own drawings of the left side where it has them, else the mirrored ones */
  function picture(b) { const f = figures()[b.figure], set = b.going || !Object.keys(f.stand).length ? 'walk' : 'stand', use = Object.keys(f[set]).length ? set : 'stand', side = either(f[use], b), k = b.going || use === 'stand' ? at(f[use][side].ms, (b.going ? b.phase : b.rest) * MS) : 0; return `${b.figure}.${use}_${side}.${k}`; }
  /* which way it looks when it goes there. Two keys are never let go in the same moment: who walked on a slant and wants to go on straight turns a few steps later, so that he can also stop on a slant */
  function turn(b, dx, dy) { const to = dx < 0 ? 'left' : dx ? 'right' : '', deep = dy < 0 ? 'back' : dy ? 'front' : '', w = figures()[b.figure].walk, slant = w.front_side || w.back_side; if (slant && b.face.endsWith('_side') && !(to && deep) && b.late++ < 5) return; look(b, slant && to && deep ? deep + '_' + to : to || deep); }
  /* stopped along a: to which side along b is the nearest opening, at most 11 cells away */
  function aside(b, ax, ay, bx, by) { let side = 0, near = 12; for (const s of [1, -1]) for (let n = 1; n < near; n++) { const x = b.x + bx * s * n, y = b.y + by * s * n; if (!stand(x, y)) break; if (stand(x + ax * 3, y + ay * 3)) { side = s; near = n; break; } } return side; }
  function go(b, dx, dy) { who = b; const came = go_(b, dx, dy); who = hero; return came; }
  function go_(b, dx, dy) {
    const f = figures()[b.figure], fast = f.speed / 60, v = dx && dy ? fast * 2 / 3 : fast, ox = b.x, oy = b.y; b.dx = dx; b.dy = dy; if (dx || dy) turn(b, dx, dy);
    if (dx) { if (stand(b.x + dx * v, b.y)) b.x += dx * v; else if (!dy) b.y += aside(b, dx, 0, 0, 1); }
    if (dy) { if (stand(b.x, b.y + dy * v)) b.y += dy * v; else if (!dx) b.x += aside(b, 0, dy, 1, 0); }
    const gone = Math.hypot(b.x - ox, b.y - oy) > .3; if (gone !== b.going) { b.going = gone; b.phase = 0; b.rest = 0; } if (!gone) { b.rest++; return -1; }
    const set = f.walk[either(f.walk, b)]; if (!set) return -1; const before = b.phase ? at(set.ms, (b.phase - 1) * MS) : -1, now = at(set.ms, b.phase * MS); b.phase++; return now !== before && set.feet.includes(now) ? now : -1;
  }
  function step_(b) { const g = under(b.x, b.y); events.push(['sound', 'step.' + g.step, .5, clamp((b.x - cam.x) / 300, -.8, .8)]); if (g.dust) for (let i = 0; i < 2; i++) puff({ x: b.x - b.dx * 5 + rnd() * 6 - 3, y: b.y - 1 + rnd() * 2, z: 1, r: 1.5, c: g.dust, a: .3, life: 24, vx: -b.dx * .15 + rnd() * .1, vz: .12, grow: .07 }); }

  /* the way from one place to another as its corners, or null: for everybody who walks by himself */
  function path(x0, y0, x1, y1) { who = [hero, ...people].find(b => b && Math.hypot(b.x - x0, b.y - y0) < 2) || null; const way = path_(x0, y0, x1, y1); who = hero; return way; }
  function path_(x0, y0, x1, y1) {
    const S = 4, w = W / S | 0, h = H / S | 0, known = new Int8Array(w * h), far = new Int32Array(w * h).fill(1e9), from = new Int32Array(w * h).fill(-1), X = i => (i % w) * S + 2, Y = i => (i / w | 0) * S + 2, open = (i, j) => { if (i < 0 || j < 0 || i >= w || j >= h) return false; const k = j * w + i; if (!known[k]) known[k] = stand(i * S + 2, j * S + 2) ? 1 : 2; return known[k] === 1; };
    const near = (x, y, ok, most) => { let best = -1, d = most; const a = x / S | 0, b = y / S | 0; for (let j = b - 4; j <= b + 4; j++) for (let i = a - 4; i <= a + 4; i++) if (open(i, j)) { const e = Math.hypot(i * S + 2 - x, j * S + 2 - y); if (e < d && ok(j * w + i)) { d = e; best = j * w + i; } } return best; }, clear = (ax, ay, bx, by) => { const n = Math.ceil(Math.max(Math.abs(bx - ax), Math.abs(by - ay)) / 2); for (let k = 0; k <= n; k++) if (!stand(ax + (bx - ax) * k / n, ay + (by - ay) * k / n)) return false; return true; };
    const begin = near(x0, y0, k => clear(x0, y0, X(k), y0) && clear(X(k), y0, X(k), Y(k)) || clear(x0, y0, x0, Y(k)) && clear(x0, Y(k), X(k), Y(k)), 18); if (begin < 0) return null; far[begin] = 0; const piles = [[begin]];
    for (let d = 0; d < piles.length; d++) for (const k of piles[d] || []) { if (far[k] < d) continue; const i = k % w, j = k / w | 0; for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { if ((!a && !b) || !open(i + a, j + b) || (a && b && !(open(i + a, j) && open(i, j + b)))) continue; const q = (j + b) * w + i + a, e = d + (a && b ? 3 : 2); if (e < far[q]) { far[q] = e; from[q] = k; (piles[e] ||= []).push(q); } } }
    const end = near(x1, y1, k => far[k] < 1e9, 14); if (end < 0) return null; const all = []; for (let k = end; k >= 0; k = from[k]) all.push([X(k), Y(k)]); all.reverse(); const out = [];
    for (let i = 0; i < all.length; i++) { const a = all[i - 1], b = all[i], c = all[i + 1]; if (!a || !c || c[0] - b[0] !== b[0] - a[0] || c[1] - b[1] !== b[1] - a[1]) out.push(b); } if (stand(x1, y1) && clear(all[all.length - 1][0], all[all.length - 1][1], x1, all[all.length - 1][1]) && clear(x1, all[all.length - 1][1], x1, y1)) out.push([x1, y1]); return out;
  }
  /* which way the first corner of a way lies; corners that are reached go */
  function toward(b, way) { while (way.length) { const ex = way[0][0] - b.x, ey = way[0][1] - b.y, tight = figures()[b.figure].speed / 60 * .72; const dx = Math.abs(ex) < tight ? 0 : Math.sign(ex), dy = Math.abs(ey) < tight ? 0 : Math.sign(ey); if (dx || dy) return [dx, dy]; way.shift(); } return [0, 0]; }

  /* ---- what is in the air. An entry of map.air is about the whole view (count: petals, snow, rain, ash, bubbles), about places (around: insects, sparks over a pond) or a place smoke rises from (smoke) */
  const spot = q => typeof q === 'string' ? map.places[q] : q, room = a => [Draw.view[0] + 60, Draw.view[1] + 60 + top(a)], top = a => a.high ?? 110;
  function blown(a) {
    if (a.smoke) return []; const tone = () => a.colours[rnd() * a.colours.length | 0], out = [];
    if (a.around) { for (const q of a.around) { const [x, y] = spot(q); for (let i = 0; i < (a.count ?? 4); i++) out.push({ a, home: [x, y], x, y, z: 0, c: tone(), p: rnd() * 6.28, q: rnd() * 6.28, k: i }); } return out; }
    const [w, h] = room(a); for (let i = 0; i < (a.count ?? 26); i++) out.push({ a, x: cam.x + (rnd() - .5) * w, y: cam.y - Draw.view[1] / 2 + rnd() * h, z: rnd() * top(a), c: tone(), p: rnd() * 6.28, v: .6 + rnd() * .8, k: i, lies: 0 }); return out;
  }
  function air() {
    const t = tick / 60;
    for (const b of bits) {
      const a = b.a; if (b.home) { const s = t * .7 * (a.speed ?? 1) + b.p, wide = a.wide ?? 26, high = a.high ?? 14; b.x = b.home[0] + Math.sin(s * 1.3) * wide * .76 + Math.sin(s * 3.1 + b.q) * wide * .24; b.y = b.home[1] + Math.cos(s * .9 + b.q) * wide * .46; b.z = high * (1 + .5 * Math.sin(s * 2.3 + b.q)); b.on = a.blinks ? Math.max(0, Math.sin(t * 1.5 + b.p * 3)) ** .6 : 1; continue; }
      const [w, h] = room(a), y0 = cam.y - Draw.view[1] / 2 - 30, x0 = cam.x - w / 2; if (b.lies > 0) { if (--b.lies === 0) { b.z = top(a); b.x = x0 + rnd() * w; b.y = y0 + rnd() * h; } }
      else { const g = gust(b.x, b.y), [strength, , way] = map.light.wind, fall = (a.fall ?? .14) * b.v, swing = a.swing ?? .2; b.x += (.25 * strength + g * 1.9) * way * (a.drift ?? 1) * b.v + Math.sin(t * 2.1 + b.p) * swing * .6; b.y += Math.sin(t * 1.6 + b.p) * swing * .4; b.z += -fall + Math.sin(t * 2.6 + b.p) * swing + (fall > 0 && fall < .5 ? g * .16 * (a.drift ?? 1) : 0); if (fall > 0 && b.z <= 0) { b.z = 0; b.lies = a.lies ?? 1; } else if (b.z > top(a) + 10 && fall <= 0) b.z = 0; b.z = Math.max(0, b.z); }
      b.x = x0 + ((b.x - x0) % w + w) % w; b.y = y0 + ((b.y - y0) % h + h) % h;                                                                    /* always as many as there should be, wherever the camera goes */
    }
    for (const [i, a] of map.air.entries()) if (a.smoke && tick % (a.every ?? 17) === (i * 5) % (a.every ?? 17)) for (const s of a.smoke) puff({ x: s[0] + rnd() * 3 - 1.5, y: s[1], z: s[2] || 0, r: (a.wide ?? 3) * (1 + rnd() * .5), c: a.colours[rnd() * a.colours.length | 0], a: a.power ?? .6, life: 260 / (a.speed ?? 1), vx: 0, vz: -(a.fall ?? -.2), grow: a.grows ?? .036, blown: a.drift ?? 1 });
    for (const p of puffs) { p.age++; const g = p.blown ? gust(p.x, p.y) * map.light.wind[2] * p.blown : 0; p.x += p.vx + g * .20 + (p.blown ? .05 * map.light.wind[2] * p.blown : 0); p.z += p.vz * (1 - .3 * Math.min(1, Math.abs(g))); p.r += p.grow; } puffs = puffs.filter(p => p.age < p.life);
  }
  /* a small cloud (dust, spray, smoke): {x, y, z, r, c, a: how thick, life, vx, vz, grow}; light: true = a soft light instead */
  function puff(p) { if (puffs.length < 560) puffs.push({ age: 0, vx: 0, vz: 0, grow: 0, seed: rnd() * 9, ...p }); }

  /* one step: how = {held: true} while the hero is not free to go, {eye: [x, y, how fast]} when the camera looks somewhere else */
  function step(how = {}) {
    tick++; events = []; const [dx, dy] = how.held ? [0, 0] : wish(), foot = go(hero, dx, dy); if (foot >= 0) step_(hero); for (const p of people) p.rest++;
    for (const s of steps) s[4]++; steps = steps.filter(s => s[4] < 95); if (hero.going && tick % 5 === 0) steps.push([hero.x, hero.y, 0, 0, 0]); if (steps.length > 23) steps.shift();
    const lead = hero.going ? 26 : 8, sideways = hero.face.endsWith('side'), right = sideways && (hero.flip === (figures().hero.sideLooks === 'left')), aim = how.eye || [hero.x + (sideways ? (right ? lead : -lead) : 0), hero.y - 22 + (hero.going ? hero.dy * 16 : 0)], k = how.eye?.[2] || .045; let ex = (aim[0] - cam.x) * k, ey = (aim[1] - cam.y) * (how.eye?.[2] || .05); const far = Math.hypot(ex, ey), v = Math.min(far, cam.v + .11, 5.5); if (far > v) { ex *= v / far; ey *= v / far; } cam.v = v; cam.x += ex; cam.y += ey; hold_(); air();              /* it sets off gently and never races */
    return events;
  }
  function lamps() { const [vw, vh] = Draw.view, t = tick / 60, far = l => Math.hypot(l.x - cam.x, l.y - cam.y); return map.lamps.filter(l => Math.abs(l.x - cam.x) < vw / 2 + l.reach && Math.abs(l.y - cam.y) < vh / 2 + l.reach + l.z).sort((a, b) => far(a) - far(b)).slice(0, 24).map((l, i) => ({ x: l.x, y: l.y, z: l.z, r: l.reach, c: l.colour, k: (l.power ?? 1) * (1 - (l.flicker ?? 0) * (.5 + .5 * Math.sin(t * 7.3 + l.x) * Math.sin(t * 11.9 + l.y))) })); }
  /* what Draw.draw shows; a game may add to things, lamps, steps, bits and puffs before it hands it on */
  function view(more = {}) {
    const t = tick / 60, [vw, vh] = Draw.view, sx = Math.round(hero.x) - hero.x, sy = Math.round(hero.y) - hero.y, p = [cam.x, cam.y]; if (hero.going) { if (p[0] > vw / 2 + .6 && p[0] < W - vw / 2 - .6) p[0] += sx; if (p[1] > vh / 2 + .6 && p[1] < H - vh / 2 - .6) p[1] += sy; }                                 /* the hero stands still on the screen while the land goes by */
    const seen = b => ({ s: picture(b), x: b.x, y: b.y, flip: b.flip && !picture(b).includes('_left.'), up: b.up, extra: 0, wet: true, bend: 0 }), flying = [];
    for (const b of bits) { const a = b.a, k = a.frames[((tick / (a.every ?? 7) | 0) + b.k) % a.frames.length], glow = (a.glow || 0) * (b.on ?? 1); if (b.on === undefined || b.on > .06) flying.push({ x: b.x, y: b.y, z: b.z, w: k[0], h: k[1], bits: k[2], c: b.c, id: 5, glow }); }
    return { x: p[0], y: p[1], t, things: [...hero.hidden ? [] : [{ ...seen(hero), id: 2 }], ...people.map(q => ({ ...seen(q), id: 7 }))], ghost: hero.hidden ? -1 : 0, bits: flying, steps: [...hero.hidden ? [] : [[hero.x, hero.y, 1, 1]], ...feet, ...steps.map(s => { const q = s[4] / 60; return [s[0], s[1], Math.exp(-2.6 * q) * Math.cos(8.5 * q), Math.exp(-3 * q)]; })], puffs: puffs.map(p => ({ ...p, old: p.age / p.life, a: p.a * Math.min(1, (p.life - p.age) / (p.life * .45)) })), lamps: lamps(), ...more };
  }
  return { start, enter, settle, key, still, wish, step, view, gust, stand, under, rnd, body, look, go, picture, path, toward, puff, get walls() { return walls; }, set walls(w) { walls = w; }, get feet() { return feet; }, set feet(f) { feet = f; }, get held() { return hold; }, set stick(s) { stick = s; }, get hero() { return hero; }, get people() { return people; }, set people(p) { people = p; }, get map() { return map; }, get cam() { return cam; }, get tick() { return tick; }, get name() { return name; } };
})();
