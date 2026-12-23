'use strict';
/* What is written over the picture, on 480 x 270 cells: boards with bars, the choice, rings, numbers, banners. Every letter comes as a
   picture from one sheet (hd2d_boards.py), so it looks the same everywhere; painted boards and signs take the place of the plain ones. */
const Boards = (() => {
  const W = 480, H = 270, { clamp, lerp, smooth, out, into, ramp, dying, chance, G, project } = Rules;
  let canvas, g, spare, s, sheet, at, text, languages, language, touch = false, areas = [], figures = null, signs = {}, F, plan;
  const PLAN = { boss: { name: [11, 13], bar: [13, 35, 88, 7], signs: [112, 11, 38] }, hero: { name: [7, 4], bar: [7, 11, 6], marks: [13, 28, 11] } };
  function start(files) {
    ({ at, text, languages } = files.boards); sheet = files.words; figures = files.figures; F = Rules.F; plan = { note: F.boards?.note || [240, 24], boss: { ...PLAN.boss, ...F.boards?.boss }, hero: { ...PLAN.hero, ...F.boards?.hero } }; language ??= Object.keys(languages)[0];
    canvas = document.createElement('canvas'); canvas.width = W; canvas.height = H; g = canvas.getContext('2d'); g.imageSmoothingEnabled = false; spare = document.createElement('canvas'); spare.width = 420; spare.height = 150; s = spare.getContext('2d'); s.imageSmoothingEnabled = false; return canvas;
  }
  /* ------------------------------------------------------------ pictures and plain shapes */
  const L = key => language + '.' + key, has = n => !!at[n], place = n => { const r = at[n]; if (!r && !Rules.problems.has('no word ' + n)) { Rules.problems.add('no word ' + n); console.error('no word ' + n); } return r || [0, 0, 0, 0]; }, size = n => place(n);
  function put(n, x, y, k = 1, z = 1, tint = null) {
    const r = place(n); if (!r[2] || k <= .01) return; const w = Math.max(1, Math.round(r[2] * z)), h = Math.max(1, Math.round(r[3] * z)); x = Math.round(x); y = Math.round(y); g.globalAlpha = clamp(k);
    if (tint && tint[1] > .02) { s.globalCompositeOperation = 'copy'; s.globalAlpha = 1; s.drawImage(sheet, r[0], r[1], r[2], r[3], 0, 0, r[2], r[3]); s.globalCompositeOperation = 'source-atop'; s.globalAlpha = clamp(tint[1]); s.fillStyle = tint[0]; s.fillRect(0, 0, r[2], r[3]); g.drawImage(spare, 0, 0, r[2], r[3], x, y, w, h); } else g.drawImage(sheet, r[0], r[1], r[2], r[3], x, y, w, h); g.globalAlpha = 1;
  }
  const mid = (n, x, y, k = 1, z = 1, tint = null) => { const r = size(n); put(n, x - Math.round(r[2] * z) / 2, y - Math.round(r[3] * z) / 2, k, z, tint); };
  const box = (x0, y0, x1, y1, colour, k = 1) => { if (x1 <= x0 || y1 <= y0) return; g.globalAlpha = k; g.fillStyle = colour; g.fillRect(Math.round(x0), Math.round(y0), Math.round(x1) - Math.round(x0), Math.round(y1) - Math.round(y0)); g.globalAlpha = 1; };
  function plate(x, y, w, h) {                                    /* a plain board: dark, a thin line of brass, cut corners */
    box(x + 2, y, x + w - 2, y + h, '#0d0812', .92); box(x, y + 2, x + 2, y + h - 2, '#0d0812', .92); box(x + w - 2, y + 2, x + w, y + h - 2, '#0d0812', .92); const a = '#d9a24e', b = '#7a4a24';
    box(x + 4, y + 2, x + w - 4, y + 3, a); box(x + 2, y + 4, x + 3, y + h - 4, a); box(x + 4, y + h - 3, x + w - 4, y + h - 2, b); box(x + w - 3, y + 4, x + w - 2, y + h - 4, b); for (const [i, j] of [[3, 3], [w - 4, 3], [3, h - 4], [w - 4, h - 4]]) box(x + i, y + j, x + i + 1, y + j + 1, a);
  }
  const BLUE = ['#d8faff', '#46d0fb', '#2464cc'], GOLD = ['#fff2b0', '#ffc03c', '#d8661c'], RED = ['#ffc8a0', '#f0583c', '#a02030'], GREEN = ['#f0ffc0', '#9be05a', '#3c8a3c'];
  function bar(x, y, w, h, v, late, c) { box(x - 1, y - 1, x + w + 1, y + h + 1, '#120608'); box(x, y, x + w, y + h, '#3a1a18'); box(x, y, x + Math.round(w * late), y + h, '#fff0dc'); const n = Math.round(w * v); if (n > 0) { box(x, y, x + n, y + h, c[1]); box(x, y, x + n, y + 1, c[0]); box(x, y + h - Math.max(1, Math.floor(h / 3)), x + n, y + h, c[2]); } }
  /* a dark stroke behind words: both torn ends stay whole, only the middle grows */
  function band(n, x, y, v, k = 1, e = 60) { const r = place(n), m = Math.round((r[2] - 2 * e) * clamp(v)), x0 = Math.round(x - m / 2 - e), y0 = Math.round(y - r[3] / 2); g.globalAlpha = clamp(k); g.drawImage(sheet, r[0], r[1], e, r[3], x0, y0, e, r[3]); if (m > 0) g.drawImage(sheet, r[0] + e, r[1], r[2] - 2 * e, r[3], x0 + e, y0, m, r[3]); g.drawImage(sheet, r[0] + r[2] - e, r[1], e, r[3], x0 + e + m, y0, e, r[3]); g.globalAlpha = 1; }
  function circle(cx, cy, r, w, colour, k = 1) {
    if (r < 1 || k <= .01) return; g.globalAlpha = clamp(k); g.fillStyle = colour; cx = Math.round(cx); cy = Math.round(cy); const q = Math.max(0, r - w);
    for (let y = -Math.ceil(r); y <= Math.ceil(r); y++) { const a = r * r - y * y; if (a <= 0) continue; const xo = Math.round(Math.sqrt(a)), b = q * q - y * y, xi = b > 0 ? Math.round(Math.sqrt(b)) : 0; if (xi <= 0) g.fillRect(cx - xo, cy + y, 2 * xo, 1); else { g.fillRect(cx - xo, cy + y, xo - xi, 1); g.fillRect(cx + xi, cy + y, xo - xi, 1); } } g.globalAlpha = 1;
  }
  const slide = (t, a, b, n = 10) => t >= a && t < b + n ? Math.min(out(ramp(t, a, a + n), 3), 1 - into(ramp(t, b, b + n), 2)) : 0, tremble = (since, steps = [1, -1, 1, 0, -1, 1, 0, 0]) => since >= 0 && since < steps.length ? steps[Math.floor(since)] : 0;
  /* the sign of a part: painted (sign.NAME.0 whole, sign.NAME.1 broken), else cut out of the boss's own drawing */
  function sign(name, x, y, broken, z, tint) {
    const own = `sign.${name}.${broken ? 1 : 0}`; if (has(own)) { mid(own, x, y, 1, z, tint); return; }
    if (!signs[name]) {
      const c = document.createElement('canvas'), k = c.getContext('2d'); c.width = c.height = 26; k.imageSmoothingEnabled = false; k.beginPath(); k.arc(13, 13, 12.5, 0, 7); k.clip(); k.fillStyle = '#4a3040'; k.fillRect(0, 0, 26, 26); const { picture, pose } = { ...Rules.boss.now(0) }, all = F.boss.spots || {}, q = all[pose]?.[name] || all['*']?.[name], r = Rules.art.at[picture], n = F.parts[name].sign || 60;
      if (q && r) k.drawImage(figures, r[1] + r[5] + q[0] - n / 2, r[2] + r[6] - q[1] - n / 2, n, n, 0, 0, 26, 26); signs[name] = c;
    }
    const w = Math.round(26 * z); g.drawImage(signs[name], Math.round(x - w / 2), Math.round(y - w / 2), w, w); circle(x, y, 13 * z, 2, broken ? '#5c1c1c' : '#e0aa58'); if (broken) { circle(x, y, 12 * z, 12, '#1a0808', .62); for (let i = -7; i < 8; i++) { box(x + i, y + i, x + i + 2, y + i + 1, '#ff6a4c'); box(x + i, y - i, x + i + 2, y - i + 1, '#ff6a4c'); } } if (tint && tint[1] > .02) circle(x, y, 12 * z, 12, tint[0], tint[1] * .6);
  }

  /* ------------------------------------------------------------ the two boards */
  const wide = (t) => G.state === 'title' ? 1 : G.bars.at(t);
  function boards(t) {
    if (G.boardT === undefined) return; const parts = G.order, B = plan.boss, v = slide(t, G.boardT, G.endT ? G.endT + 24 : 1e9), up = Math.round(17 * wide(t));
    if (v > 0) {
      const painted = has('board.boss'), w = painted ? size('board.boss')[2] : B.signs[0] + B.signs[2] * parts.length + 2, h = painted ? size('board.boss')[3] : 54, hit = Math.max(G.bossBar.t, ...parts.map(p => G.parts[p].t)), x = 6 + tremble(t - hit), y = H - 4 - h - up + Math.round((1 - v) * (h + 8)); painted ? put('board.boss', x, y) : plate(x, y, w, h); const n = size(L('boss')); put(L('boss'), x + B.name[0], y + B.name[1] + Math.round((18 - n[3]) / 2)); bar(x + B.bar[0], y + B.bar[1], B.bar[2], B.bar[3], G.bossBar.now(t), G.bossBar.late(t), BLUE);
      parts.forEach((k, i) => { const p = G.parts[k], mx = x + B.signs[0] + i * B.signs[2], my = y + B.signs[1], u = t - p.goneT, chosen = G.choice && G.choice.part === k; sign(k, mx + 13 + tremble(t - p.t, [0, 1, -1, 1, 0, -1]), my + 13, p.gone, p.gone && u < 10 ? 1 + .5 * (1 - u / 10) : 1, p.gone && u < 6 ? ['#ffffff', .75 * (1 - u / 6)] : chosen ? ['#fff0c0', .28 + .22 * Math.sin(t * .5)] : null); const q = p.bar.now(t); if (!p.gone || u < 6) bar(mx - 1, my + 28, 28, 4, q, p.bar.late(t), q > .3 ? GOLD : RED); else { box(mx - 2, my + 27, mx + 28, my + 33, '#120608'); box(mx - 1, my + 28, mx + 27, my + 32, '#4a1216'); } });
    }
    const Q = plan.hero, r = slide(t, G.boardT + 6, G.heroBoardOff ?? 1e9); if (r > 0) {
      const painted = has('board.hero'), n = size(L('hero')), w = painted ? size('board.hero')[2] : Math.max(114, 2 * Q.name[0] + n[2] + 62), h = painted ? size('board.hero')[3] : F.marks ? 42 : 26, x = W - 6 - w + tremble(t - G.hurtT, [2, -2, 2, 0, -1, 1, 0, 0]), y = H - 4 - h - up + Math.round((1 - r) * (h + 8)); painted ? put('board.hero', x, y) : plate(x, y, w, h); put(L('hero'), x + Q.name[0], y + Q.name[1] + Math.round((18 - n[3]) / 2)); const hx = x + Q.name[0] + n[2] + 5, hp = G.hpBar.now(t); bar(hx, y + Q.bar[1], x + w - Q.bar[0] - hx, Q.bar[2], hp, G.hpBar.late(t), hp > .34 ? GREEN : RED);
      const step = Q.marks[2] * (F.marks > 1 ? Math.min(1, (w - 24) / (Q.marks[2] * (F.marks - 1))) : 1), mark = i => [x + Q.marks[0] + i * step, y + Q.marks[1]];
      for (let i = 0; i < F.marks; i++) { const a = G.markT[i], on = a !== undefined, q = t - a; let [mx, my] = mark(i), tint = null, z = 1; if (G.readyT) { my -= Math.round(3 * Math.abs(Math.sin((t - G.readyT) * .35 + i * .7))); tint = ['#ffe0a0', .3 + .3 * Math.sin(t * .6 + i)]; } if (on && q < 9) { z = 1 + .7 * (1 - q / 9); if (q < 7) tint = ['#ffffff', 1 - q / 7]; } mid('mark.' + (on ? 1 : 0), mx, my, 1, z, tint); }
      for (const q of G.flying) { const a = q.t; if (t < a || t >= a + 26) continue; q.from ??= project(q.at); const e = smooth((t - a) / 26), [ex, ey] = mark(q.i); for (let k = 3; k >= 0; k--) { const f = Math.max(0, e - k * .035); mid('mark.1', lerp(q.from[0], ex, f), lerp(q.from[1], ey, f) - (60 - 14 * (q.i % 3)) * Math.sin(Math.PI * f), 1 - k * .27, (k ? 1 - .2 * k : 1) * 1.3); } }
    }
  }

  /* ------------------------------------------------------------ choosing */
  function around(p) { const at_ = Rules.boss.spot(p, G.view.c), [x, y, k] = project(at_), n = F.parts[p].box || [34, 34]; return [x, y, n[0] * k / Rules.boss.cells, n[1] * k / Rules.boss.cells]; }
  function choose(t) {
    const c = G.choice; if (!c) { areas = []; return; } areas = []; const v = c.ok ? 1 - into(ramp(t, c.ok + 5, c.ok + 13), 2) : out(ramp(t, c.t0, c.t0 + 8), 3), free = Rules.open(c.part), moves = Object.keys(F.moves);
    if (v > 0) {
      const ox = 368 + Math.round((1 - v) * 240), u = out(ramp(t, c.t, c.t + 5), 3), name = L('part.' + c.part); put('band.pick', ox - 128, 8); mid(L('pick'), ox, 25); mid(name, ox + Math.round(16 * (1 - u)), 51, u * (free ? 1 : .55)); const aw = clamp(size(name)[2] / 2 + 18, 58, 104); if (!touch && c.list.length > 1) { keycap('left', ox - aw, 51); keycap('right', ox + aw, 51); }
      const under = !free ? (has(L(`part.${c.part}.locked`)) ? `part.${c.part}.locked` : 'locked') : `part.${c.part}.sub`; if (has(L(under)) || !free) mid(L(under), ox + (free ? 0 : Math.round(3 * Math.sin((t - c.no) * 1.6) * dying(t - c.no, 5))), 77, u);
      band('band.hint', ox + 10, 112, .8, 1, 40); if (!touch && moves.length > 1) { keycap('up', ox - 116, 112); keycap('down', ox - 95, 112); } const step = moves.length > 2 ? 184 / moves.length : 92, x0 = ox + 2 - step * (moves.length - 1) / 2;
      moves.forEach((m, i) => { const on = c.move === m, x = x0 + i * step, n = L('move.' + m), w = size(n)[2]; mid(n, x + 6, 113, on ? 1 : .42, 1, on ? ['#ffffff', .8 * dying(t - c.moveT, 3)] : null); if (on) { mid('mark.1', x + 6 - w / 2 - 9, 112 + Math.round(Math.sin(t * .3))); } areas.push({ x: x - step / 2 + 6, y: 98, w: step, h: 46, move: m }); });
      const line = L(`move.${c.move}.sub`), a = has(line) ? size(line)[2] : 0, b = size(L('key.enter'))[2], e = size(L('h.ok')), all = a + (touch ? 0 : (a && 12) + b + 5 + e[2]); let q = Math.round(Math.min(ox + 4 - all / 2, 474 - all)); if (a) { put(line, q, 135 - Math.round(size(line)[3] / 2)); q += a + 12; } if (!touch) { keycap('enter', q + b / 2, 135); put(L('h.ok'), q + b + 5, 135 - Math.round(e[3] / 2)); }
    }
    for (const p of c.list) { const b = around(p); areas.push({ x: b[0] - b[2], y: b[1] - b[3], w: 2 * b[2], h: 2 * b[3], part: p }); } if (c.ok && t >= c.ok + 10) return;
    let [x, y, hw, hh] = around(c.part); const u = out(ramp(t, c.t, c.t + 6), 3); if (c.before && u < 1) { const a = around(c.before); x = lerp(a[0], x, u); y = lerp(a[1], y, u); hw = lerp(a[2], hw, u); hh = lerp(a[3], hh, u); }
    let q = 3 * Math.sin(t * .45), colour = '#ffd878'; if (c.ok) { q = -7 * out(ramp(t, c.ok, c.ok + 6)); if (Math.floor(t) % 4 < 2) colour = '#ffffff'; } if (!free) { x += 3 * Math.sin((t - c.no) * 1.6) * dying(t - c.no, 5); colour = '#8a88a0'; } if (v > .3) corners(x, y, hw + q, hh + q, colour);
  }
  function corners(x, y, w, h, colour) { for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { const px = Math.round(x + a * w), py = Math.round(y + b * h), n = 9; for (const [c, e, k] of [['#160a14', 1, .9], [colour, 0, 1]]) { box(Math.min(px, px - a * n) - e, py - 1 - e, Math.max(px, px - a * n) + e, py + 1 + e, c, k); box(px - 1 - e, Math.min(py, py - b * n) - e, px + 1 + e, Math.max(py, py - b * n) + e, c, k); } } }

  /* ------------------------------------------------------------ keys, rings, words, numbers */
  const KEY = { left: 'left', right: 'right', up: 'up', down: 'down', enter: 'ok', space: 'ok', x: 'block' }, cap = k => { const p = G.pressed[KEY[k]]; return L('key.' + k) + (p !== undefined && G.view.t - p < 6 ? '.1' : ''); }, keycap = (k, x, y) => mid(cap(k), x, y);
  function legend(rows, y) { const long = r => r.reduce((a, n) => a + size(n[0] === '#' ? L('key.' + n.slice(1)) : L(n))[2] + 5, -5), w = Math.max(...rows.map(long)), x = 472 - w; rows.forEach((r, i) => { band('band.hint', x + w / 2 + 12, y + 9 + i * 23, clamp((w - 40) / 180, .12, 1), .95); let q = x; for (const n of r) { const m = n[0] === '#' ? cap(n.slice(1)) : L(n); put(m, q, y + i * 23 + Math.round((19 - size(m)[3]) / 2)); q += size(m)[2] + 5; } }); }
  function rings(t, c) {
    for (const r of G.rings) {
      const left = r.hit - c, [x, y] = project(r.at), colour = { attack: '#ffcf5c', dodge: '#ff6a4c' }[r.kind] || '#8fe0ff', R = 13;
      if (r.state === 'wait') { if (left > Rules.SEEN || left < -3) continue; const a = clamp((Rules.SEEN - left) / 5), near = left <= 4.5, o = R + Math.max(0, left) * 2.1; circle(x, y, R + 1, 4, '#120818', a * .8); circle(x, y, R, 2, near ? '#ffffff' : colour, a); circle(x, y, o + 1, 4, '#120818', a * .55); circle(x, y, o, 2, near ? '#ffffff' : colour, a * .95); if (near) circle(x, y, R - 3, R, '#ffffff', .22); }
      else { const u = t - r.t; if (r.state === 'perfect') { const k = u / 12; if (k < 1) { circle(x, y, R + 26 * out(k), 3, '#fff4c8', 1 - k); circle(x, y, R + 12 * out(k), 2, colour, 1 - k); } } else if (r.state === 'good') { const k = u / 9; if (k < 1) circle(x, y, R + 12 * out(k), 2, colour, 1 - k); } else { const k = u / 8; if (k < 1) circle(x, y, R, 2, '#8a8298', .8 * (1 - k)); } }
    }
  }
  function labels(t) { for (const w of G.labels) { const u = t - w.t; if (u < 0 || u > w.life) continue; const [x, y] = project(w.at); mid(L(w.key), clamp(x + (w.dx || 0), 36, 444), Math.max(14, y + (w.dy || 0) - 8 * out(u / 8) - 6), 1 - into((u - w.life + 8) / 8), u < 4 ? 1 + .4 * (1 - u / 4) : 1, u < 2 ? ['#ffffff', .8] : null); } }
  const DIGITS = { small: 'a', perfect: 'b', break: 'c', last: 'd', hers: 'r' };
  function numbers(t) {
    const edge = G.banner && t > G.banner.t - 4 && t < G.banner.t + G.banner.n ? 226 : 470;
    for (const q of G.numbers) {
      const u = t - q.t, d = DIGITS[q.look] || 'a', life = q.look === 'last' ? 44 : q.look === 'break' ? 32 : 26; if (u < 0 || u >= life) continue; const j = u < 2 ? 0 : u < 4 ? 1 : 2, k = u < 4 ? [1.45, 1.3, 1.14, 1.04][Math.floor(u)] : 1, gap = d === 'a' ? 2 : 3, name = n => `n${d}${n}.${j}`; let w = 0; for (const n of q.text) w += (size(name(n))[2] - gap) * k;
      const [px, py] = project(q.at), h = size(name(0))[3] * k, x = clamp(px + q.dx, w / 2 + 2, edge - w / 2), y = Math.max(h / 2 + (q.under ? 24 : 2), py + q.dy - 7 * out(u / 8) - .25 * u), a = Math.min(1, (life - u) / 7); let X = x - w / 2; for (const n of q.text) { put(name(n), X, y - size(name(n))[3] * k / 2, a, k); X += (size(name(n))[2] - gap) * k; }
    }
  }
  function strip(key, y, v, x = 240) { if (v <= 0) return; const n = L(key), w = size(n)[2]; band('band.strip', x, y, v * clamp((w + 50) / 260, .3, 1), Math.min(1, v / .3)); mid(n, x, y, clamp((v - .8) / .2)); }
  /* a banner runs in from the right, letter by letter */
  function banner(t) {
    const b = G.banner; if (!b) return; const u = t - b.t, n = b.n, key = L(b.key), str = text[key]; if (u < 0 || u >= n + 9 || str === undefined) { if (str === undefined && u >= 0) place(key); return; } const v = u < n ? out(u / 6, 3) : 1 - into((u - n) / 9), letters = [...str], tight = /^[\x20-\x7e]+$/.test(str), space = tight ? 8 : 12, width = i => size(`${key}.${i}.2`)[2] - (tight ? 4 : 0);
    const w = letters.reduce((a, c, i) => a + (c === ' ' ? space : width(i)), 0), off = Math.round((1 - v) * 282), ox = u >= n ? off : 0, jx = Math.round(3 * Math.exp(-u / 5) * (chance(Math.floor(u)) * 2 - 1)); put('band.banner', W - 278 + off, 8); let x = 355 - w / 2 + ox, k = 0;
    letters.forEach((c, i) => { if (c === ' ') { x += space; return; } const a = u - 2 - k * (tight ? 1 : 2), q = `${key}.${i}.${a < 2 ? 0 : a < 4 ? 1 : 2}`, ww = width(i); if (a >= 0) { const z = 1 + .45 * Math.max(0, 1 - a / 4); mid(q, x + ww / 2 + jx, Math.max(size(q)[3] * z / 2 + 1, 44 - 12 * Math.max(0, 1 - a / 4)), 1, z); } x += ww; k++; }); if (u >= 13 && has(key + '.sub')) { const e = out(ramp(u, 13, 19)); mid(key + '.sub', 355 + ox + Math.round(12 * (1 - e)), 80, e); }
  }
  function cinema(b) { const n = Math.round(17 * b); if (n > 0) { box(0, 0, W, n, '#000000'); box(0, H - n, W, H, '#000000'); } }
  function prompt(key, word, tapped, y, t) {
    const on = .72 + .28 * Math.sin(t * .22); if (touch) { const w = size(L(tapped))[2]; band('band.hint', 240, y, clamp((w - 20) / 180, .1, 1)); mid(L(tapped), 240, y, on); return; }
    const a = size(L('key.' + key)), b = size(L(word)), w = a[2] + 6 + b[2]; band('band.hint', 240, y, clamp((w - 20) / 180, .1, 1)); put(L('key.' + key), 240 - w / 2, y - 10); put(L(word), 240 - w / 2 + a[2] + 6, y - Math.round(b[3] / 2), on);
  }
  function digits(str, x, y, k) { for (const d of str) { put('nt' + d, x, y + (d === ':' ? 5 : 1), k); x += size('nt' + d)[2] - 1; } }

  /* ------------------------------------------------------------ all of it */
  function draw(t, c) {
    const state = G.state; g.globalAlpha = 1; g.clearRect(0, 0, W, H); if (!G.choice) areas = [];
    if (state === 'title') {
      const u = Math.min(1, t / 20), n = L('title'); cinema(1); mid(n, 240, 62 - Math.round(4 * (1 - out(u))), u); if (has(L('title.sub'))) mid(L('title.sub'), 240, 62 + size(n)[3] / 2 + 12, smooth((t - 12) / 14)); if (t > 20) prompt('enter', 'h.start', 't.start', 224, t);
      const many = Object.keys(languages).length > 1, rows = [...(many ? [['l', 'h.language']] : []), ['m', 'h.sound']]; if (!touch) { const w = Math.max(...rows.map(r => size(L(r[1]))[2])); rows.forEach(([k, h], i) => { put(L('key.' + k), W - 32 - w, 248 - 22 * (rows.length - i)); put(L(h), W - 8 - w, 249 - 22 * (rows.length - i)); }); } else if (many) put(L('h.language'), W - 8 - size(L('h.language'))[2], 228); areas = many ? [{ x: W - 110, y: touch ? 216 : 248 - 22 * rows.length, w: 110, h: touch ? 40 : 22, button: 'language' }] : []; return;
    }
    cinema(wide(t)); if (state === 'intro' && t - G.introT > 8 && !touch) { const a = size(L('key.enter')), b = size(L('h.skip')); put(L('key.enter'), W - 14 - a[2] - b[2], H - 40, .8); put(L('h.skip'), W - 10 - b[2], H - 40, .8); }
    if (G.note) strip(G.note.key, plan.note[1], slide(t, G.note.t, G.note.t + G.note.n, 7), plan.note[0]); banner(t); boards(t); choose(t); rings(t, c); numbers(t); labels(t);
    if (state === 'choose' && touch && G.choice && !G.choice.ok) { const w = size(L('t.pick'))[2]; band('band.hint', 6 + w / 2, 16, clamp((w - 40) / 180, .12, 1), .95); put(L('t.pick'), 8, 16 - Math.round(size(L('t.pick'))[3] / 2)); }
    if (state === 'attack' && !G.choice) { const w = G.rings.filter(r => r.kind === 'attack'), last = Math.max(-1e9, ...w.map(r => r.t)); if (w.some(r => r.state === 'wait') || t - last < 9) legend(touch ? [['t.time']] : [['#space', 'h.time']], 12); }
    const a = G.aims.find(a => !a.over), shown = G.banner && t < G.banner.t + G.banner.n + 5; if (state === 'defend' && a && !shown && (!a.act || t - a.at < 9)) { const y = G.note && t < G.note.t + G.note.n + 6 && t > G.note.t - 2 ? 48 : 12, both = a.ok && a.block && a.ok !== a.block, one = a.ok || a.block; legend(touch ? [[both ? 't.both' : 't.' + one]] : both ? [['#space', 'h.' + a.ok], ['#x', 'h.' + a.block]] : a.block ? [['#space', 'h.' + one]] : [['#space', 'h.' + one], ['h.noblock']], y); }
    if (state === 'ready' && G.readyT) { strip('ready', 92, out((t - G.readyT) / 10)); if (t > G.readyT + 8) prompt('enter', 'h.finish', 't.finish', 124, t); }
    if (state === 'win') { cinema(1); const u = t - G.winT, e = out(u / 10, 3), T = Math.round((G.winT - G.clock0) / 30), q = G.stats; mid('band.result', 240, 98, e); mid(L('win'), 240, 62, e); [['r.time', `${Math.floor(T / 60)}:${String(T % 60).padStart(2, '0')}`], ['r.perfect', q.perfect], ['r.dodge', q.dodge], ['r.block', q.block], ['r.hurt', q.hurt]].forEach(([k, v], i) => { const f = smooth((u - 8 - 4 * i) / 6), x = i % 2 ? 262 : 128, y = 84 + 20 * (i >> 1); put(L(k), x, y, f); digits(String(v), x + 80, y, f); }); if (u > 24) prompt('enter', 'h.again', 't.again', 178, t); }
    if (state === 'lose') { const u = t - G.loseT; strip('lose', 88, out((u - 14) / 10)); if (u > 34) prompt('enter', 'h.retry', 't.retry', 122, t); }
  }
  const hit = (x, y) => areas.find(a => x >= a.x && y >= a.y && x < a.x + a.w && y < a.y + a.h);
  return { start, draw, hit, next() { const all = Object.keys(languages); language = all[(all.indexOf(language) + 1) % all.length]; }, get areas() { return areas; }, get canvas() { return canvas; }, get language() { return language; }, set language(l) { language = l; }, set touch(b) { touch = b; }, get touch() { return touch; } };
})();
