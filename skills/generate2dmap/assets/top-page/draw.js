'use strict';
/* The picture: things and ground into cells, light on the cells, cells onto the screen (see shaders.js). */
const Draw = (() => {
  const M = 4, FLOATS = 28, MOST = 12000, LAMPS = 64;
  let gl, map, files, sprites = {}, pro = {}, tex = {}, target = {}, rows = 270, vw = 480, vh = 270, w = 488, h = 278, side = [0, 0, 0], list = null, still = [], buffer, frame, puffs, empty, missing = [], solid = null, broad = 0, veil = 0;

  function program(name, vertex, fragment) {
    const make = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, text); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(name + ': ' + gl.getShaderInfoLog(s)); return s; }, p = gl.createProgram(), at = {};
    gl.attachShader(p, make(gl.VERTEX_SHADER, vertex)); gl.attachShader(p, make(gl.FRAGMENT_SHADER, fragment)); gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(name + ': ' + gl.getProgramInfoLog(p));
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const u = gl.getActiveUniform(p, i); at[u.name.replace('[0]', '')] = [gl.getUniformLocation(p, u.name), u.type]; } pro[name] = { p, at };
  }
  /* uniforms by name: numbers, lists, or textures of `tex` by their name */
  function use(name, values) {
    const { p, at } = pro[name]; gl.useProgram(p); let unit = 0;
    for (const k in at) {
      const [place, type] = at[k], v = values[k]; if (v === undefined) throw Error(name + ' misses ' + k);
      if (type === gl.SAMPLER_2D) { gl.activeTexture(gl.TEXTURE0 + unit); gl.bindTexture(gl.TEXTURE_2D, typeof v === 'string' ? tex[v] : v); gl.uniform1i(place, unit++); }
      else if (type === gl.FLOAT) gl.uniform1f(place, v); else if (type === gl.INT) gl.uniform1i(place, v); else if (type === gl.INT_VEC2) gl.uniform2iv(place, v); else if (type === gl.FLOAT_VEC2) gl.uniform2fv(place, v); else if (type === gl.FLOAT_VEC3) gl.uniform3fv(place, v); else if (type === gl.FLOAT_VEC4) { if (v.length) gl.uniform4fv(place, v); } else throw Error(name + ' ' + k);
    }
  }
  function texture(wide, high, smooth, round, data) {
    const t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    if (data && data.width) gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, data); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, wide, high, 0, gl.RGBA, gl.UNSIGNED_BYTE, data || null);
    for (const n of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, n, smooth ? gl.LINEAR : gl.NEAREST); for (const n of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, n, round ? gl.REPEAT : gl.CLAMP_TO_EDGE); return t;
  }
  function surface(name, wide, high, count, depth, smooth) {
    const old = target[name]; if (old) { for (const t of old.t) gl.deleteTexture(t); gl.deleteFramebuffer(old.f); if (old.own) gl.deleteRenderbuffer(old.d); }
    const f = gl.createFramebuffer(), t = []; for (let i = 0; i < count; i++) t.push(texture(wide, high, smooth, false)); gl.bindFramebuffer(gl.FRAMEBUFFER, f); t.forEach((x, i) => gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + i, gl.TEXTURE_2D, x, 0)); gl.drawBuffers(t.map((_, i) => gl.COLOR_ATTACHMENT0 + i));
    let d = null; if (depth) { d = depth === true ? gl.createRenderbuffer() : depth; gl.bindRenderbuffer(gl.RENDERBUFFER, d); if (depth === true) gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, wide, high); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); }
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw Error('surface ' + name); target[name] = { f, t, d, w: wide, h: high, own: depth === true };
  }
  /* side: how far beyond the view (left, right, below) lies ground whose shadow falls on something in the view */
  function surfaces() {
    w = vw + 2 * M; h = vh + 2 * M; surface('cells', w, h, 2, true); surface('mirror', w, h, 2, true); surface('shade', w + side[0] + side[1], h + side[2], 1, true); surface('lit', w, h, 1, target.cells.d, true); surface('soft1', w >> 1, h >> 1, 1, false, true); surface('soft2', w >> 1, h >> 1, 1, false, true);
  }

  /* one thing as the numbers the shaders read. more: kind, bend, extra, tint [r, g, b, how much], grown (0 ... 1), off (1 = its own light is out), noshade */
  function put(a, s, x, y, flip, up, id, seed, more) {
    const r = sprites[s]; if (!r) { if (!missing.includes(s)) missing.push(s); return null; } const both = map.shades[s], q = both ? both[flip ? 1 : 0] : [0, 0, 1, 1, 0, 0], k = more || {};
    a.set([x, y, flip ? -1 : 1, up || 0, r.at[0], r.at[1], r.w, r.h, r.ax, r.foot, k.kind ?? r.k, id, r.bend * (k.bend ?? 1), r.nod, seed, k.extra ?? r.bend, 0, 0, 0, 0, q[0], q[1], k.noshade ? 0 : q[2], q[3], q[4], q[5], 1 - (k.grown ?? 1), k.off || 0]);
    if (k.tint) a.set(k.tint, 16); return { a, x, y, r, q, big: Math.max(r.w, r.h) + 8 };
  }
  const rand = i => { const s = Math.sin(i * 127.1 + 11.7) * 43758.5453; return s - Math.floor(s); };
  function start(canvas, all) {
    files = all; sprites = files.sprites; gl = canvas.getContext('webgl2', { alpha: false, antialias: false, preserveDrawingBuffer: !!all.keep, powerPreference: 'high-performance' }); if (!gl) throw Error('WebGL 2 is missing');
    const S = Shaders; program('thing', S.thingV, S.thingF); program('shade', S.shadeV, S.shadeF); program('ground', S.full, S.groundF); program('light', S.full, S.lightF); program('puff', S.puffV, S.puffF); program('blur', S.full, S.blurF); program('last', S.full, S.lastF);
    const rowsOf = (data, floats, many) => { const b = gl.createBuffer(), f = gl.createVertexArray(); gl.bindVertexArray(f); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data.byteLength, gl.DYNAMIC_DRAW); for (let i = 0; i < many; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, floats * 4, i * 16); gl.vertexAttribDivisor(i, 1); } return [b, f]; };
    list = new Float32Array(MOST * FLOATS); [buffer, frame] = rowsOf(list, FLOATS, 7); puffs = { data: new Float32Array(600 * 12) }; [puffs.buffer, puffs.frame] = rowsOf(puffs.data, 12, 3); gl.bindVertexArray(null); empty = gl.createVertexArray();
    tex.noise = texture(0, 0, true, true, files.noise); for (const [k, f] of [['atlas', 'atlas'], ['slopes', 'atlas_n'], ['moves', 'atlas_m']]) tex[k] = texture(0, 0, false, false, files[f]); tex.face = texture(1, 1, false, false, new Uint8Array(4)); gl.disable(gl.BLEND); outlines(files.atlas);
  }
  /* another map: its pictures and its standing things */
  function land(name) {
    map = files[name + '-map']; for (const [k, f, smooth, round] of [['stamps', 'shade'], ['ground', 'ground'], ['groundN', 'ground_n'], ['groundK', 'ground_k'], ['flow', 'flow', true], ['water', 'water', false, true]]) { if (tex[k]) gl.deleteTexture(tex[k]); tex[k] = texture(0, 0, !!smooth, !!round, files[name + '-' + f]); }
    still = map.things.map((t, i) => { const r = sprites[t.s], s = put(new Float32Array(FLOATS), t.s, t.x, t.y, t.f, t.z, 6, t.seed ?? rand(i), t); if (!s) return null; if (r.k === 1 || s.q[2] > 30 || r.h > 45) s.a[11] = 8 + i % 118; s.wet = t.m; s.t = t; return s; }).filter(Boolean);
    const [x, y] = map.light.slope, tall = Math.min(250, Math.max(64, ...still.map(s => s.r.h - s.r.foot + s.a[3]))); side = [Math.ceil(Math.max(0, -x) * tall) + 2, Math.ceil(Math.max(0, x) * tall) + 2, Math.ceil((1 + y) * tall) + 2]; surfaces(); return map;
  }
  /* one more standing thing while the game runs; a tuft can grow: thing.a[26] = 1 (not there yet) ... 0 */
  function plant(t) { const s = put(new Float32Array(FLOATS), t.s, t.x, t.y, t.f, t.z, t.id ?? 6, t.seed ?? rand(t.x * 3 + t.y), t); if (s) { s.t = t; still.push(s); } return s; }
  function pull(s) { const i = still.indexOf(s); if (i >= 0) still.splice(i, 1); }
  /* the game's own interface: a canvas as big as the view in cells, or null */
  function face(canvas) {
    gl.activeTexture(gl.TEXTURE0); const wide = canvas ? canvas.width : 1, high = canvas ? canvas.height : 1; if (tex.face.w !== wide || tex.face.h !== high) { gl.deleteTexture(tex.face); tex.face = texture(wide, high, true, false, canvas ? null : new Uint8Array(4)); tex.face.w = wide; tex.face.h = high; } if (!canvas) return;
    gl.bindTexture(gl.TEXTURE_2D, tex.face); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, canvas); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
  }
  function size() { const across = Math.round(rows * gl.canvas.width / gl.canvas.height / 2) * 2; if (across !== vw || rows !== vh) { vw = across; vh = rows; if (map) surfaces(); } }

  /* how much of a figure's upper half is behind something: 0 ... 1. In grass up to the chest nobody needs to be seen through it */
  function outlines(picture) { const c = document.createElement('canvas'); broad = c.width = picture.width; c.height = picture.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(picture, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data; solid = new Uint8Array(d.length >> 2); for (let i = 0; i < solid.length; i++) solid[i] = d[i * 4 + 3] >> 7; }
  function covered(o) {
    const before = still.filter(s => s.a[11] >= 8 && s.r.k !== 9 && s.y > o.y && Math.abs(s.x - o.x) < s.big + 12 && s.y - s.r.h < o.y); if (!before.length) return 0; const high = o.r.h - o.r.foot, half = Math.max(4, o.r.w * .22); let n = 0, all = 0;
    for (let dy = high * .5; dy <= high * .95; dy += high * .075) for (let dx = -half; dx <= half; dx += half / 2) { all++; const x = Math.round(o.x + dx), y = Math.round(o.y - dy); if (before.some(s => { const r = s.r, u = Math.round(s.a[2] > 0 ? x - s.x + r.ax : r.ax + s.x - x), v = Math.round(y - s.y + s.a[3] + r.h - r.foot); return u >= 0 && v >= 0 && u < r.w && v < r.h && solid[(r.at[1] + v) * broad + r.at[0] + u]; })) n++; } return n / all;
  }
  function bind(name) { const s = target[name]; gl.bindFramebuffer(gl.FRAMEBUFFER, s.f); gl.viewport(0, 0, s.w, s.h); return s; }
  const triangle = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); };

  /* v: {x, y: middle of the view (cells, may be broken), t: seconds, things: [{s, x, y, flip, up, id, tint, ...}], ghost: index into them or -1, steps, lamps: [{x, y, z, r, c, k}], bits, puffs, fade, black, tone} */
  function draw(v) {
    if (gl.isContextLost()) return 0; size(); const cx = v.x - vw / 2, cy = v.y - vh / 2, ix = Math.floor(cx), iy = Math.floor(cy), cam = [ix - M, iy - M], corner = [cam[0] - side[0], cam[1]], shift = [cx - ix, cy - iy], L = map.light, K = map.look, wide = w + side[0] + side[1], high = h + side[2], from = L.slope[0] < 0 ? -1 : 1, steps = new Float32Array(96); let n = 0, wet = 0;
    v.steps.slice(-24).forEach((s, i) => steps.set(s, i * 4)); const stepn = Math.min(24, v.steps.length), space = { noise: 'noise', time: v.t, wind: L.wind, cam, size: [w, h], steps, stepn };
    /* first the things near water (their mirror picture needs only them), then the rest in view, then what only throws its shadow here */
    const x0 = cam[0], y0 = cam[1], x1 = x0 + w, y1 = y0 + h, sx = corner[0], sy = corner[1], rest = [], add = a => { if (n < MOST) { list.set(a, n * FLOATS); n++; } }, own = v.things.map(t => { const s = put(new Float32Array(FLOATS), t.s, t.x, t.y, t.flip, t.up, t.id ?? 7, t.seed ?? .5, t); if (s) s.wet = t.wet; return s; });
    for (const s of [...still, ...own]) { if (!s) continue; const b = s.big, q = s.q, seen = s.x + b > x0 && s.x - b < x1 && s.y + (s.wet ? b : 40) > y0 && s.y - s.r.h - s.a[3] - 8 < y1; if (seen && s.wet) { add(s.a); wet++; } else if (seen || (s.x + q[4] + q[2] + b * .2 > sx && s.x + q[4] - b * .2 < sx + wide && s.y + q[5] + q[3] > sy && s.y + q[5] < sy + high) || (s.r.k === 9 && Math.abs(s.x - v.x) < wide && Math.abs(s.y - v.y) < high)) rest.push(s.a); }
    for (const a of rest) add(a); for (const t of v.bits || []) { if (n >= MOST) break; list.set([t.x, t.y, 1, t.z, 0, 0, t.w, t.h, t.w >> 1, 0, 10, t.id ?? 5, 0, 0, 0, t.glow || 0, ...t.c, 0, 0, 0, 0, 0, 0, 0, t.bits, 0], n * FLOATS); n++; }
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.bufferSubData(gl.ARRAY_BUFFER, 0, list, 0, n * FLOATS); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND);
    /* shadows */
    const slope = [L.slope[0], Math.abs(L.slope[1]) < .1 ? .1 : L.slope[1]]; bind('shade'); gl.clearColor(0, 0, 0, 0); gl.clearDepth(0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.depthFunc(gl.GREATER); gl.bindVertexArray(frame); use('shade', { ...space, cam: corner, stamps: 'stamps', atlas: 'atlas', slope, size: [wide, high] }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n);
    /* the mirror picture on the water */
    const things = { ...space, atlas: 'atlas', slopes: 'slopes', moves: 'moves', ghost: 0, bright: Math.max(.45, Math.min(1, L.bright)), cover: 'noise' }; gl.depthFunc(gl.LESS); gl.clearDepth(1); bind('mirror'); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); if (wet) { use('thing', { ...things, mirror: 1 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, wet); }
    /* things, then the ground behind them */
    bind('cells'); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); use('thing', { ...things, mirror: 0 }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); gl.depthFunc(gl.LEQUAL); const W = map.water; gl.depthRange(.9995, .9995); use('ground', { ...space, ground: 'ground', groundN: 'groundN', groundK: 'groundK', flow: 'flow', water: 'water', mirrored: target.mirror.t[0], land: map.size, deep: W.deep.flat(), thin: W.thin.flat(), drop: W.drop.flat(), foam: W.foam, tint: W.tint, glint: W.glint, shines: W.shines, speed: W.speed, mirrors: W.mirror, waves: W.waves, smoothWater: W.smooth ? 1 : 0 }); triangle(); gl.depthRange(0, 1);
    /* light */
    const lamps = new Float32Array(LAMPS * 4), tints = new Float32Array(LAMPS * 4), near = (v.lamps || []).slice(0, LAMPS); near.forEach((l, i) => { lamps.set([l.x, l.y, l.z, l.r], i * 4); tints.set([...l.c, l.k ?? 1], i * 4); });
    bind('lit'); gl.disable(gl.DEPTH_TEST); use('light', { g0: target.cells.t[0], g1: target.cells.t[1], shade: target.shade.t[0], noise: 'noise', cam, corner, room: [wide, high], time: v.t, wind: L.wind, glow: L.glow, clouds: L.clouds, contrast: K.contrast, roundness: K.round ?? 1, foot: K.foot ?? 1, sun: L.sun, sky: L.sky, from: L.from, slope: L.slope, lamp: lamps, lampc: tints, lamps: near.length }); triangle();
    /* the hero seen through what hides them */
    const hidden = v.ghost >= 0 && own[v.ghost] ? covered(own[v.ghost]) : 0; veil = hidden ? veil + ((hidden > .34 ? 1 : 0) - veil) * .14 : 0; if (veil > .03) { gl.enable(gl.DEPTH_TEST); gl.depthMask(false); gl.depthFunc(gl.GREATER); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); gl.bufferSubData(gl.ARRAY_BUFFER, 0, own[v.ghost].a); gl.bindVertexArray(frame); use('thing', { ...things, mirror: 0, ghost: .66 * veil, cover: target.cells.t[1] }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, 1); gl.depthMask(true); gl.disable(gl.BLEND); }
    const F = v.puffs || []; if (F.length) { const m = Math.min(600, F.length), d = puffs.data; for (let i = 0; i < m; i++) { const p = F[i]; d.set([p.x, p.y, p.z, p.r, p.c[0], p.c[1], p.c[2], p.a, p.light ? 1 : 0, p.seed || 0, p.old || 0, 0], i * 12); } gl.bindBuffer(gl.ARRAY_BUFFER, puffs.buffer); gl.bufferSubData(gl.ARRAY_BUFFER, 0, d, 0, m * 12); gl.bindVertexArray(puffs.frame); gl.enable(gl.DEPTH_TEST); gl.depthMask(false); gl.depthFunc(gl.LEQUAL); gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ZERO, gl.ONE); use('puff', { noise: 'noise', time: v.t, side: from, size: [w, h], cam }); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, m); gl.depthMask(true); gl.disable(gl.BLEND); }
    gl.disable(gl.DEPTH_TEST); bind('soft1'); use('blur', { t: target.lit.t[0], dir: [2.4, 0], first: 1 }); triangle(); bind('soft2'); use('blur', { t: target.soft1.t[0], dir: [0, 1.2], first: 0 }); triangle();
    const canvas = gl.canvas; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, canvas.width, canvas.height); use('last', { t: target.lit.t[0], soft: target.soft2.t[0], noise: 'noise', face: 'face', screen: [canvas.width, canvas.height], view: [vw, vh], shift, margin: M, time: v.t, side: from, haze: L.haze, air: L.air, beams: L.beams, corners: K.corners, softness: K.soft, saturation: K.saturation, fade: v.fade || 0, tone: v.tone || [1, 1, 1], black: v.black || [0, 0, 0] }); triangle();
    return n;
  }
  return { start, land, draw, missing, face, plant, pull, get still() { return still; }, get map() { return map; }, get gl() { return gl; }, get view() { return [vw, vh]; }, get sprites() { return sprites; }, get rows() { return rows; }, set rows(n) { rows = n; size(); } };
})();
