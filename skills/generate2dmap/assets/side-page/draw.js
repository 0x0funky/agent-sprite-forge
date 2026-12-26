'use strict';
/* The picture of a long lit street, drawn anew in every frame: painted fronts with real depth in light that was worked out beforehand,
   pixel figures in the same light, lamps that move, wet ground that mirrors all of it, water, rain, fog, glow. Plain WebGL2.
   x goes right, y away from the camera, z up. The camera looks level and is shifted up like a view camera, so every front stays straight.
   What it needs is data (side_view.py pack); how it looks are the numbers of "look" in the level file. */
const Draw = (() => {
  const LAMPS = 10, MAX = 1200, FLOATS = 24, NEAR = 1, FAR = 420, RAIN = 1500, DROPS = 260;
  let gl, canvas, T, air, cast, K, wide = 0, high = 0, outW = 0, outH = 0, quality = 2, samples = 4, aniso = null;
  const tex = {}, prog = {}, buf = {}, items = new Float32Array(MAX * FLOATS), lampAt = new Float32Array(LAMPS * 4), lampOf = new Float32Array(LAMPS * 4);
  let solid, solidParts = [], sprites, spriteBuffer, rain, drops, empty;

  /* ------------------------------------------------------------------ shaders */
  const HEAD = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
uniform vec3 uEye; uniform vec4 uLens; uniform float uMirror, uTime;                 /* lens: scale x, scale y, shift, thinness of the air */
vec4 seen(vec3 p) { float d = p.y - uEye.y; return vec4((p.x - uEye.x) * uLens.x, (p.z - uEye.z) * uLens.y + uLens.z * d, d * ${((FAR + NEAR) / (FAR - NEAR)).toFixed(7)} - ${(2 * FAR * NEAR / (FAR - NEAR)).toFixed(7)}, d); }
vec3 decode(vec3 e) { vec3 y = min(pow(e, vec3(2.4)), vec3(.985)); return .5 * y / (1. - y); }
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
`;
  /* hard cells, soft only on their edges: where between two cells a pixel of the screen lies */
  const CRISP = `
vec2 crisp(vec2 p) { vec2 s = floor(p + .5), f = max(fwidth(p), vec2(1e-4)); return s + clamp((p - s) / f, -.5, .5); }
`;
  const LIVE = CRISP + `
uniform int uLamps; uniform vec4 uLampAt[${LAMPS}], uLampOf[${LAMPS}]; uniform vec3 uFog, uBolt; uniform float uFlash;                       /* bolt: the colour of lightning (light.flash of the level) */
#define BOLT uBolt
vec3 fogged(vec3 c, float d) { float t = exp(-max(0., d - 16.) * uLens.w); return mix(uFog * (1. + 5. * uFlash), c, t); }
vec3 near(vec3 w, vec3 n, float wrap) { vec3 a = vec3(0.); for (int i = 0; i < uLamps; i++) { vec3 l = uLampAt[i].xyz - w; float d2 = dot(l, l); a += uLampOf[i].rgb * max(0., (dot(n, l) / sqrt(d2) + wrap) / (1. + wrap)) / (d2 + uLampAt[i].w * uLampAt[i].w); } return a; }
/* the fog itself lights up round a moving lamp */
vec3 air(vec3 w) { vec3 o = uEye, d = w - o; float s = length(d); d /= s; vec3 a = vec3(0.); for (int i = 0; i < uLamps; i++) { vec3 q = uLampAt[i].xyz - o; float t = dot(q, d), h = sqrt(max(dot(q, q) - t * t, .04)); a += uLampOf[i].rgb * (atan((s - t) / h) + atan(t / h)) / h; } return a * .0035; }
`;
  function sources() {
    const V = a => `vec3(${a.map(x => x.toFixed(4)).join(',')})`;
    /* ---- the town: painted fronts with their depth */
    const solidV = HEAD + `layout(location = 0) in vec3 p; layout(location = 1) in vec4 uv; layout(location = 2) in vec4 k; out vec2 c, l; out vec3 w; flat out int side; out float shade; out float away;
void main() { c = uv.xy / 2.; l = uv.zw / 2.; side = int(k.x * 255. + .5); shade = k.y; w = p; vec3 q = p; if (uMirror > -99.) q.z = 2. * uMirror - q.z; gl_Position = seen(q); away = gl_Position.w; }`;
    const solidF = HEAD + LIVE + `in vec2 c, l; in vec3 w; flat in int side; in float shade; in float away; out vec4 o; uniform sampler2D tColour, tGlow, tLight, tBolt; uniform vec2 uColour, uLight;
void main() {
  if (uMirror > -99. && w.z < uMirror) discard;
  vec2 q = crisp(c), dx = dFdx(c) / uColour, dy = dFdy(c) / uColour; vec4 t = vec4(textureGrad(tColour, q / uColour, dx, dy).rgb, textureGrad(tGlow, q / uColour, dx, dy).r); vec3 a = t.rgb * t.rgb * (t.rgb * .3 + .7);
  vec2 m = crisp(l) / uLight; vec3 L = decode(textureLod(tLight, m, 0.).rgb); float B = decode(textureLod(tBolt, m, 0.).ggg).g;
  vec3 n = side == 0 ? vec3(0., -1., 0.) : side == 1 ? vec3(1., 0., 0.) : side == 2 ? vec3(-1., 0., 0.) : side == 3 ? vec3(0., 0., 1.) : vec3(0., 0., -1.); float s = side == 0 ? 1. : side < 3 ? .52 * shade : side == 3 ? 1.05 * shade : .34 * shade;
  if (side == 0 && uLamps > 0) { vec2 e = 1. / uColour; vec3 g = vec3(.3, .6, .1); float r = dot(textureLod(tColour, (floor(c) + vec2(1.5, .5)) * e, 0.).rgb - textureLod(tColour, (floor(c) + vec2(-.5, .5)) * e, 0.).rgb, g), u = dot(textureLod(tColour, (floor(c) + vec2(.5, -.5)) * e, 0.).rgb - textureLod(tColour, (floor(c) + vec2(.5, 1.5)) * e, 0.).rgb, g); n = normalize(vec3(-r * 1.6, -1., -u * 1.6)); }
  float flick = 1. + ${K.flicker.toFixed(4)} * sin(uTime * 9. + floor(w.x * .4) * 2.1) * noise(vec2(uTime * 3., floor(w.x * .3)));
  vec3 col = a * ((L * s + side3(side) + BOLT * B * uFlash * s) + near(w, n, .15)) + a * t.a * t.a * (side == 0 ? 1. : .14) * ${K.own.toFixed(3)} * flick;
  o = vec4(fogged(col, away) + air(w), 1.);
}`.replace('void main', `vec3 side3(int s) { return ${V(K.ambient)} * (s == 3 ? 1.5 : s == 0 ? 1. : .45); }\nvoid main`);
    /* ---- wet planks */
    const floorV = HEAD + `uniform vec4 uBox; uniform float uZ; out vec3 w; out float away; void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1); w = vec3(mix(uBox.x, uBox.y, q.x), mix(uBox.z, uBox.w, q.y), uZ); gl_Position = seen(w); away = gl_Position.w; }`;
    const RINGS = `
/* rings of falling drops: one a square of the deck, each at its own time */
vec2 rings(vec2 p, float t) { vec2 a = vec2(0.); for (int k = 0; k < 2; k++) { vec2 g = p * (k == 0 ? 1.7 : 2.6) + float(k) * 7.3, i = floor(g), f = fract(g) - .5; float h = hash(i + float(k) * 31.), age = fract(t * 1.25 + h), n = floor(t * 1.25 + h); vec2 m = (vec2(hash(i + n * 1.7), hash(i + n * 2.9 + 5.)) - .5) * .5; f -= m; float r = length(f), w = r - age * .42; a += f / max(r, .02) * sin(clamp(w * 60., -3.14, 3.14)) * exp(-age * 3.2) * step(abs(w), .052); } return a; }
`;
    const floorF = HEAD + LIVE + RINGS + `in vec3 w; in float away; out vec4 o; uniform sampler2D tPlanks, tLight, tBolt, tMirror; uniform float uRainy; uniform vec4 uBox, uAt; uniform vec2 uLight, uRes; uniform float uPlanks, uWet; uniform vec4 uFeet[8]; uniform int uShadows;
void main() {
  if (uMirror > -99.) discard;
  vec2 c = vec2(w.x, -w.y) * ${'CELLS'}, q = crisp(c); vec3 t = textureGrad(tPlanks, q / uPlanks, dFdx(c) / uPlanks, dFdy(c) / uPlanks).rgb, a = t * t * (t * .3 + .7);
  vec2 m = (uAt.xy + vec2((w.x - uBox.x) / (uBox.y - uBox.x), (uBox.w - w.y) / (uBox.w - uBox.z)) * uAt.zw) / uLight; vec3 L = decode(textureLod(tLight, m, 0.).rgb); float B = decode(textureLod(tBolt, m, 0.).ggg).g;
  float dark = 1.; for (int i = 0; i < uShadows; i++) { vec2 d = (w.xy - uFeet[i].xy) / vec2(uFeet[i].z, .42); dark *= 1. - uFeet[i].w * exp(-dot(d, d) * 1.6); }
  float pool = smoothstep(.42, .62, noise(w.xy * vec2(.42, .9) + 3.) * .7 + noise(w.xy * vec2(1.7, 2.6)) * .3), wet = mix(.42, 1., pool) * uWet;
  vec3 n = vec3(0., 0., 1.); vec3 col = a * mix(1., .55, wet) * ((L + BOLT * B * uFlash) * dark + near(w, n, .1) * mix(1., dark, .6));
  /* what the wet boards mirror: the town upside down, long and soft downward, broken by the joints and by the rings of the drops */
  vec2 ring = rings(w.xy, uTime) * wet * min(uRainy, 1.), rough = (vec2(noise(w.xy * vec2(9., 14.)), noise(w.yx * vec2(11., 9.) + 7.)) - .5); vec2 s = gl_FragCoord.xy / uRes + vec2(ring.x * .006 + rough.x * mix(.010, .003, pool), ring.y * .012 + rough.y * mix(.03, .008, pool)); vec3 r = vec3(0.); float lod = mix(3.6, 1.6, pool);
  for (int i = -2; i <= 2; i++) r += textureLod(tMirror, s + vec2(0., float(i) * mix(.016, .005, pool)), lod).rgb * (i == 0 ? .3 : .175);
  vec3 v = normalize(uEye - w); float f = .05 + .95 * pow(1. - v.z, 4.); float lum = dot(t, vec3(.3, .6, .1)); col += r * f * wet * mix(.55, 1.25, smoothstep(.12, .4, lum)) * mix(1., .55, 1. - dark);
  col += (L + .2) * (length(ring) * .045);
  o = vec4(fogged(col, away) + air(w), 1.);
}`.replace('${CELLS}', 'CELLS').replace(/CELLS/g, String(T.cells) + '.');
    /* ---- the water below */
    const waterF = HEAD + LIVE + RINGS + `in vec3 w; in float away; out vec4 o; uniform sampler2D tMirror; uniform vec2 uRes; uniform float uRainy;
void main() {
  if (uMirror > -99.) discard; vec2 p = w.xy; float a = noise(vec2(p.x * .8, p.y * 2.2 + uTime * .7)) - .5, b = noise(vec2(p.x * 2.1 - uTime * .5, p.y * 5. + uTime * .9)) - .5; vec2 ring = rings(p * .8, uTime) * min(uRainy, 1.);
  vec2 s = gl_FragCoord.xy / uRes + vec2((a * .012 + b * .006) + ring.x * .004, (a * .03 + b * .016) * min(1., 26. / away) + ring.y * .006 + .012); vec3 r = vec3(0.); for (int i = -2; i <= 2; i++) r += textureLod(tMirror, s + vec2(0., float(i) * .010), 1.6).rgb * (i == 0 ? .3 : .175);
  vec3 v = normalize(uEye - w); float f = .10 + .90 * pow(1. - v.z, 3.); vec3 own = ${V(K.water)}, col = own + r * f * .92 + near(w, vec3(0., 0., 1.), 0.) * (own * .6 + .015); col += (r * .5 + .08) * smoothstep(.30, .44, b + a * .5) * .10 * (1. + 9. * uFlash); o = vec4(fogged(col, away) + air(w), 1.);
}`;
    /* ---- flat painted pictures: far roofs, ropes with washing, dark things close to the lens */
    const flatV = HEAD + `uniform vec4 uBox, uRect; uniform float uY; out vec2 c; out vec3 w; out float away; void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1); c = uRect.xy + vec2(q.x, 1. - q.y) * uRect.zw; w = vec3(mix(uBox.x, uBox.z, q.x), uY, mix(uBox.y, uBox.w, q.y)); vec3 p = w; if (uMirror > -99.) p.z = 2. * uMirror - p.z; gl_Position = seen(p); away = gl_Position.w; }`;
    const flatF = HEAD + LIVE + `in vec2 c; in vec3 w; in float away; out vec4 o; uniform sampler2D tFlat, tLane; uniform vec2 uSize; uniform vec4 uHow, uTint, uRect, uLane; uniform float uSoft;      /* how: 0 far and self lit, 1 hangs in the light of the lane, 2 dark and near; strength; wind; alpha */
vec4 place(float block, vec2 at) { vec2 z = vec2(textureSize(tLane, 0)); return texture(tLane, vec2((at.x + .5) / z.x, (clamp(at.y, 0., uLane.w - 1.) + .5 + block * uLane.w) / z.y)); }
void main() {
  if (uMirror > -99. && w.z < uMirror) discard; vec2 p = c;
  if (uHow.x > .5 && uHow.x < 1.5) { float down = max(0., c.y - uRect.y - 6.), wave = sin(uTime * 1.9 + c.x * .045 + w.x * .3) + .5 * sin(uTime * 3.1 + c.x * .09); p.x += floor(uHow.z * wave * pow(down / uRect.w, 1.5) * 5. + .5); if (p.x < uRect.x || p.x > uRect.x + uRect.z) discard; }
  vec2 u = crisp(p) / uSize; vec4 t = uSoft > 0. ? textureLod(tFlat, p / uSize, uSoft) : textureGrad(tFlat, u, dFdx(c) / uSize, dFdy(c) / uSize); if (t.a < .01) discard; vec3 a = t.rgb / t.a; vec3 col;
  if (uHow.x < .5) { float warm = max(0., a.r - a.b * 1.15); col = a * uTint.rgb * uHow.y + a * warm * warm * 5. * uTint.a + a * BOLT * uFlash * 1.4; }
  else if (uHow.x < 1.5) { vec2 at = vec2((w.x - uLane.x) / uLane.z, (w.z - uLane.y) / uLane.z); vec3 L = place(0., at).rgb + place(1., at).rgb * .5 + place(2., at).rgb * .25; col = a * (L * .9 + near(w, vec3(0., -1., 0.), .6) + BOLT * uFlash * 1.4) + a * uTint.a * smoothstep(.35, .7, a.r - a.b) * 1.3; }
  else col = a * uTint.rgb * uHow.y + a * BOLT * uFlash * .35 + a * near(w, vec3(0., 1., 0.), .8) * .4;
  o = vec4((uHow.x > 1.5 ? col : fogged(col, uHow.x < .5 ? 16. : away)), 1.) * t.a * uHow.w;
}`;
    const skyF = HEAD + LIVE + `in vec2 v; out vec4 o; uniform sampler2D tFlat; uniform vec4 uRect; uniform vec2 uSize; uniform float uClear;
void main() { vec2 n = v; if (uMirror > -99.) n.y = 2. * (.5 + uLens.z * .5) - n.y; vec2 u = uRect.xy + vec2(n.x, 1. - n.y) * uRect.zw; vec2 p = crisp(u * uSize) / uSize; vec3 a = texture(tFlat, clamp(p, .002, .998)).rgb; float l = dot(a, vec3(.3, .6, .1)); vec3 col = a * a * (a * .3 + .7) * .7 + a * smoothstep(.72, .97, l) * mix(.5, 1.7, uClear); col += a * BOLT * uFlash * 2.4; o = vec4(mix(col * ${K.sky.toFixed(3)}, uFog * 1.6, min(.35, uLens.w * 28.) * mix(1., .3, uClear) * smoothstep(1.1, .3, n.y)), 1.); }`;                /* as it was painted; what is brightest shines a little */
    /* ---- figures, drawings that are light, sparks and halos */
    const actorV = HEAD + `layout(location = 0) in vec4 a0; layout(location = 1) in vec4 a1; layout(location = 2) in vec4 a2; layout(location = 3) in vec4 a3; layout(location = 4) in vec4 a4; layout(location = 5) in vec4 a5; out vec2 c; out vec3 w; flat out vec4 k3, k4, k5, box; out float away;
void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1), m = q * (a1.zw + 1.) - .5; c = a1.xy + m; vec2 l = vec2((m.x - a2.x) * a2.z, a2.y - m.y); float s = sin(a2.w), t = cos(a2.w); l = vec2(l.x * t - l.y * s, l.x * s + l.y * t); w = a0.xyz + vec3(l.x, 0., l.y) / a0.w; k3 = a3; k4 = a4; k5 = a5; box = a1; vec3 p = w; if (uMirror > -99.) p.z = 2. * uMirror - p.z; gl_Position = seen(p); away = gl_Position.w;
  { float d = max(gl_Position.w - ${K.front.toFixed(3)}, 1.5); gl_Position.z = (d * ${((FAR + NEAR) / (FAR - NEAR)).toFixed(7)} - ${(2 * FAR * NEAR / (FAR - NEAR)).toFixed(7)}) / d * gl_Position.w; } }`;                /* nobody is hidden by the crate he passes */
    const actorF = HEAD + LIVE + `in vec2 c; in vec3 w; flat in vec4 k3, k4, k5, box; in float away; out vec4 o; uniform sampler2D tCast, tMaps, tFx, tLane; uniform vec2 uCast, uFx; uniform vec4 uLane;
/* k3: kind (0 figure, 1 drawing of light, 2 spark, 3 halo), fade, flash, own light; k4: tint, power; k5: burn, wind, side, lamp that is its own */
vec4 place(float block, vec2 at) { vec2 z = vec2(textureSize(tLane, 0)); return texture(tLane, vec2((at.x + .5) / z.x, (clamp(at.y, 0., uLane.w - 1.) + .5 + block * uLane.w) / z.y)); }
void main() {
  if (uMirror > -99. && w.z < uMirror) discard;
  if (k3.x > 1.5) { vec2 z = (c - box.xy) / box.zw * 2. - 1.; float r = max(0., 1. - dot(z, z)); o = k3.x > 2.5 ? vec4(k4.rgb * k4.w * r * r * r * k3.y, 0.) : vec4(k4.rgb * k4.w, 1.) * k3.y * (k3.x > 1.9 ? 1. : step(.001, r)); return; }
  if (k3.x > .5) { vec4 t = texture(tFx, crisp(c) / uFx); if (t.a < .004) discard; o = vec4(t.rgb * k4.rgb * k4.w, t.a * k5.y) * k3.y; return; }
  vec2 cell = floor(c) - box.xy; float ember = 0.; if (k5.x < .999) { float n = noise(cell * .09) * .6 + noise(cell * .24 + 9.) * .25 + hash(cell) * .15, e = k5.x * 1.16 - (.55 * n + .45 * (1. - cell.y / box.w)); if (e < 0.) discard; ember = smoothstep(.13, 0., e); }
  vec2 q = crisp(c) / uCast; vec4 t = texture(tCast, q); if (t.a < .004) discard; vec3 a = t.rgb / t.a * k4.rgb, m = texture(tMaps, q).rgb; float b = m.b * 255., rim = b < 127.5 ? b / 127. : 0., glow = b < 127.5 ? 0. : (b - 128.) / 127.;
  vec2 g = m.rg * 2. - 1.; g.x *= k5.z; float up = sqrt(max(.02, 1. - dot(g, g))); vec3 slope = vec3(g, up), n = vec3(g.x, -up, g.y), front = vec3(0.), back = vec3(0.); vec2 at = vec2((w.x - uLane.x) / uLane.z, (w.z - uLane.y) / uLane.z);
  { vec4 a0 = place(0., at), d = place(1., at), r = place(2., at); vec3 s = vec3(a0.a, d.a, r.a); front = a0.rgb + d.rgb * max(0., dot(slope, s / max(length(s), 1e-3))); back = r.rgb; }
  if (uFlash > .002) { vec4 a0 = place(3., at), d = place(4., at), r = place(5., at); vec3 s = vec3(a0.a, d.a, r.a); front += uFlash * (a0.rgb + d.rgb * max(0., dot(slope, s / max(length(s), 1e-3)))); back += uFlash * r.rgb * 2.; }
  for (int i = 0; i < uLamps; i++) { vec3 l = uLampAt[i].xyz - w; float d2 = dot(l, l), x = dot(n, l) / sqrt(d2), of = abs(uLampOf[i].w - k5.w) < .5 && k5.w > .5 ? .13 : 1.; vec3 e = uLampOf[i].rgb / (d2 + uLampAt[i].w * uLampAt[i].w) * of; front += e * max(0., (x + .2) / 1.2); back += e * max(0., l.y / sqrt(d2)); }
  vec3 col = a * (front * 1.35 + ${V(K.ambient)} * 2.8) + mix(a, vec3(1.), .4) * rim * ${K.rim.toFixed(3)} * (back * 1.1 + ${V(K.ambient)} * 3.8) + a * k3.w; col = mix(col, a * k4.w, glow * step(.01, k4.w)); col = mix(col, 2.6 * mix(a, vec3(1.), .7), k3.z); col = mix(col, a * 4. + 1., ember);
  o = vec4(fogged(col, away) + air(w), 1.) * t.a * k3.y;
}`;
    /* ---- rain, lit by the lane it falls through */
    const rainV = HEAD + `layout(location = 0) in vec4 a; uniform sampler2D tLane; uniform vec4 uLane; uniform vec4 uRain; uniform int uLamps; uniform vec4 uLampAt[${LAMPS}], uLampOf[${LAMPS}]; uniform float uFlash; uniform vec3 uBolt; out vec4 k; out vec2 q;
vec3 lane(vec2 p) { vec2 z = vec2(textureSize(tLane, 0)), at = vec2((p.x - uLane.x) / uLane.z, clamp((p.y - uLane.y) / uLane.z, 0., uLane.w - 1.)); vec3 s = vec3(0.); for (int b = 0; b < 3; b++) s += textureLod(tLane, vec2((at.x + .5) / z.x, (at.y + .5 + float(b) * uLane.w) / z.y), 0.).rgb * (b == 0 ? 1. : .6); return s; }
void main() { vec2 e = vec2(gl_VertexID & 1, gl_VertexID >> 1); q = e; float y = mix(-7., 9., a.z), d = y - uEye.y, W = d * 1.32, H = d * .78, speed = mix(17., 25., a.w), slant = uRain.x; float z = uEye.z + H * (.62 - fract(a.y + uTime * speed / H)) , x = uEye.x + W * (fract(a.x + (uTime * speed * slant - uEye.x) / W + (uEye.z * 0.)) - .5); vec3 p = vec3(x, y, z); float len = mix(.38, .85, a.w);
  p.x += (e.x - .5) * .021 + (1. - e.y) * len * slant; p.z += (e.y - 1.) * len; if (uMirror > -99.) p.z = 2. * uMirror - p.z; gl_Position = seen(p); if (uMirror > -99. && z < uMirror) gl_Position = vec4(2.); vec3 L = lane(vec2(x, z)); vec3 w = vec3(x, y, z); for (int i = 0; i < uLamps; i++) { vec3 l = uLampAt[i].xyz - w; L += uLampOf[i].rgb / (dot(l, l) + .5) * .5; }
  k = vec4(L * .30 + ${V(K.ambient)} * .7 + uBolt * uFlash * .4, mix(.4, 1., a.w)) * uRain.y; }`;
    const rainF = `#version 300 es
precision highp float; in vec4 k; in vec2 q; out vec4 o; void main() { o = vec4(k.rgb * k.a * smoothstep(0., .5, q.y) * .85, 0.); }`;
    /* ---- drops that burst on the boards: little crowns of three to five cells */
    const dropV = HEAD + `layout(location = 0) in vec4 a; uniform sampler2D tLane; uniform vec4 uLane; uniform vec4 uRain; uniform float uFlash; uniform vec3 uBolt; uniform vec4 uDeck[5]; out vec2 q; flat out float age; out vec3 k;
void main() { vec2 e = vec2(gl_VertexID & 1, gl_VertexID >> 1); float t = uTime * 2.6 + a.w * 7.; float n = floor(t); age = fract(t); vec2 r = vec2(hash(vec2(a.x * 91., n)), hash(vec2(a.y * 57., n + 3.))); float x = uEye.x + (r.x - .5) * 27., y = 0., z = -50.; for (int i = 0; i < 5; i++) if (x > uDeck[i].x && x < uDeck[i].y && uDeck[i].w > z) { z = uDeck[i].w; y = mix(-1.9, uDeck[i].z, r.y); }
  vec3 p = vec3(x + (e.x - .5) * .25, y, z + e.y * .22); q = e * vec2(7., 6.); gl_Position = z < -40. || uMirror > -99. ? vec4(2.) : seen(p); vec2 s = vec2(textureSize(tLane, 0)); float cx = (x - uLane.x) / uLane.z, cz = max(0., (z + .5 - uLane.y) / uLane.z); vec3 L = textureLod(tLane, vec2((cx + .5) / s.x, (cz + .5) / s.y), 0.).rgb + textureLod(tLane, vec2((cx + .5) / s.x, (cz + .5 + uLane.w) / s.y), 0.).rgb * .6; k = (L * .55 + ${V(K.ambient)} + uBolt * uFlash * .5) * uRain.y; }`;
    const dropF = `#version 300 es
precision highp float; in vec2 q; flat in float age; in vec3 k; out vec4 o; void main() { vec2 c = floor(q); float f = floor(age * 5.), on = 0.; float dx = abs(c.x - 3.); if (f < 1.) on = c.x == 3. && c.y < 2. ? 1. : 0.; else if (f < 2.) on = (dx == 1. && c.y < 2.) || (dx == 0. && c.y == 0.) ? 1. : 0.; else if (f < 3.) on = (dx == 2. && c.y > 0. && c.y < 3.) || (dx == 0. && c.y == 3.) ? 1. : 0.; else if (f < 4.) on = (dx == 3. && c.y == 2.) || (dx == 0. && c.y == 4.) ? 1. : 0.; if (on < .5) discard; o = vec4(k * (1. - age * .6), 0.); }`;
    const all = HEAD + `out vec2 v; void main() { v = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2.; gl_Position = vec4(v * 2. - 1., 0., 1.); }`;
    const bright = HEAD + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uPixel; out vec4 o; vec3 f(vec2 u) { vec3 a = max(textureLod(tFrom, u, 0.).rgb, 0.); float l = max(a.r, max(a.g, a.b)); return min(a * clamp((l - .62) / (l + 1e-6), 0., 1.), vec3(9.)); } void main() { o = vec4(.25 * (f(v + uPixel * vec2(-1, -1)) + f(v + uPixel * vec2(1, -1)) + f(v + uPixel * vec2(-1, 1)) + f(v + uPixel * vec2(1, 1))), 1.); }`;
    const half = HEAD + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uPixel; out vec4 o; void main() { o = .25 * (texture(tFrom, v + uPixel * vec2(-.5, -.5)) + texture(tFrom, v + uPixel * vec2(.5, -.5)) + texture(tFrom, v + uPixel * vec2(-.5, .5)) + texture(tFrom, v + uPixel * vec2(.5, .5))); }`;
    const blur = HEAD + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uWay; uniform float uSize; out vec4 o; void main() { vec3 a = vec3(0.); float t = 0.; int n = int(ceil(uSize * 2.8)); for (int i = -n; i <= n; i++) { float w = exp(-.5 * float(i * i) / (uSize * uSize)); a += w * textureLod(tFrom, v + uWay * float(i), 0.).rgb; t += w; } o = vec4(a / t, 1.); }`;
    const colour = HEAD + CRISP + `in vec2 v; uniform sampler2D tFrom, tGlow0, tGlow1, tGlow2, tGlow3, tBoard; uniform vec2 uBoardShake; uniform float uBoard, uExposure; uniform vec4 uEdge; uniform vec2 uGlow3; out vec4 o;
vec3 smoothly(sampler2D t, vec2 u, vec2 s) { vec2 p = u * s - .5, i = floor(p), f = p - i; vec2 b0 = (1. - f) * (1. - f) * (1. - f) / 6., b1 = (4. - 6. * f * f + 3. * f * f * f) / 6., b2 = (1. + 3. * f + 3. * f * f - 3. * f * f * f) / 6., b3 = f * f * f / 6., g0 = b0 + b1, g1 = b2 + b3, h0 = (i - .5 + b1 / g0) / s, h1 = (i + 1.5 + b3 / g1) / s; return g0.y * (g0.x * texture(t, vec2(h0.x, h0.y)).rgb + g1.x * texture(t, vec2(h1.x, h0.y)).rgb) + g1.y * (g0.x * texture(t, vec2(h0.x, h1.y)).rgb + g1.x * texture(t, vec2(h1.x, h1.y)).rgb); }
vec3 shoulder(vec3 x) { return clamp((x * (2.2 * x + .06)) / (x * (2. * x + .62) + .12), 0., 1.); }
void main() {
  vec3 a = texture(tFrom, v).rgb; a += (texture(tGlow0, v).rgb * .20 + texture(tGlow1, v).rgb * .17 + smoothly(tGlow2, v, uGlow3 * 2.) * .14 + smoothly(tGlow3, v, uGlow3) * .12) * ${K.glow.toFixed(3)}; a *= uExposure;
  vec3 c = shoulder(a); float top = max(a.r, max(a.g, a.b)); c += (a / max(top, 1e-6) * shoulder(vec3(top)) - c) * ${K.keep_hue.toFixed(3)} * clamp((top - .7) / 1.6, 0., 1.);
  float l = dot(c, vec3(.2126, .7152, .0722)); c = l + (c - l) * ${K.saturation.toFixed(3)}; c += pow(clamp(1. - l / .38, 0., 1.), 1.5) * ${V(K.shadows)} + clamp((l - .5) / .5, 0., 1.) * ${V(K.lights)};
  float r = length((v - .5) * vec2(1., .86)); c = clamp(c * (1. - pow(clamp((r - .30) / .42, 0., 1.), 1.6) * ${K.corners.toFixed(3)}), 0., 1.); c = mix(c, uEdge.rgb, clamp(uEdge.a * smoothstep(.18, .62, r), 0., 1.));
  c = mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(.0031308, c)); c += (hash(gl_FragCoord.xy + fract(uTime * 7.13) * 511.) + hash(gl_FragCoord.xy * 1.31 + fract(uTime * 3.7) * 377.) - 1.) * ${(K.grain * 2).toFixed(4)};
  if (uBoard > 0.) { vec2 z = vec2(textureSize(tBoard, 0)), p = vec2(v.x, 1. - v.y) * z + uBoardShake; vec4 u = texture(tBoard, crisp(p) / z); c = c * (1. - u.a * uBoard) + u.rgb * uBoard; }
  o = vec4(c, 1.); }`;
    return { solid: [solidV, solidF], floor: [floorV, floorF], water: [floorV, waterF], flat: [flatV, flatF], sky: [all, skyF], actor: [actorV, actorF], rain: [rainV, rainF], drop: [dropV, dropF], bright: [all, bright], half: [all, half], blur: [all, blur], colour: [all, colour] };
  }

  /* ------------------------------------------------------------------ helpers */
  function compile(list) {
    const waiting = Object.entries(list).map(([name, two]) => { const p = gl.createProgram(), both = [gl.VERTEX_SHADER, gl.FRAGMENT_SHADER].map((kind, i) => { const s = gl.createShader(kind); gl.shaderSource(s, two[i]); gl.compileShader(s); gl.attachShader(p, s); return s; }); gl.linkProgram(p); return [name, p, both]; });
    for (const [name, p, both] of waiting) {
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`shader ${name}: ${both.map(s => gl.getShaderInfoLog(s) || '').join('')}${gl.getProgramInfoLog(p) || ''}`); const at = {}; let unit = 0; gl.useProgram(p);
      for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const u = gl.getActiveUniform(p, i), key = u.name.replace('[0]', ''), where = gl.getUniformLocation(p, u.name); at[key] = where; if (u.type === gl.SAMPLER_2D) { gl.uniform1i(where, unit); at['#' + key] = unit++; } } prog[name] = { p, at };
    }
  }
  const use = (name, pictures = {}) => { const c = prog[name]; gl.useProgram(c.p); for (const key in pictures) { const slot = c.at['#' + key]; if (slot === undefined) continue; gl.activeTexture(gl.TEXTURE0 + slot); gl.bindTexture(gl.TEXTURE_2D, pictures[key]); } return c.at; };
  function filtering(min, mag, wrap) { for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, min], [gl.TEXTURE_MAG_FILTER, mag], [gl.TEXTURE_WRAP_S, wrap || gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, wrap || gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); }
  function picture(image, { srgb = false, mips = 0, premultiplied = false, repeat = false } = {}) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premultiplied); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, image); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    if (mips) { gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAX_LEVEL, mips); gl.generateMipmap(gl.TEXTURE_2D); if (aniso) gl.texParameterf(gl.TEXTURE_2D, aniso.TEXTURE_MAX_ANISOTROPY_EXT, 8); } filtering(mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, gl.LINEAR, repeat ? gl.REPEAT : 0); return t;
  }
  function target(w, h, { mips = false, depth = false } = {}) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, mips ? 6 : 1, gl.RGBA16F, w, h); filtering(mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, gl.LINEAR); const b = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); let r = null;
    if (depth) { r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); } return { t, b, w, h, r };
  }
  function manySamples(w, h) { const b = gl.createFramebuffer(), c = gl.createRenderbuffer(), d = gl.createRenderbuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.bindRenderbuffer(gl.RENDERBUFFER, c); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.RGBA16F, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.RENDERBUFFER, c); gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d); if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('this browser cannot draw into bright pictures'); return { b, c, d, w, h }; }
  const into = q => { gl.bindFramebuffer(gl.FRAMEBUFFER, q ? q.b : null); gl.viewport(0, 0, q ? q.w : outW, q ? q.h : outH); };
  const everywhere = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); }, quad = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); };
  function sizes(w, h) {
    if (wide === w && high === h) return; wide = w; high = h; for (const k in buf) { const q = buf[k]; if (q.t) gl.deleteTexture(q.t); if (q.r) gl.deleteRenderbuffer(q.r); if (q.c) gl.deleteRenderbuffer(q.c); if (q.d) gl.deleteRenderbuffer(q.d); gl.deleteFramebuffer(q.b); delete buf[k]; }
    buf.many = manySamples(w, h); buf.light = target(w, h); buf.mirror = target(w >> 1, h >> 1, { mips: true, depth: true }); let a = Math.round(w / 4), b = Math.round(h / 4); for (let i = 0; i < 4; i++) { buf['glow' + i] = target(a, b); buf['back' + i] = target(a, b); a = Math.max(4, Math.round(a / 2)); b = Math.max(4, Math.round(b / 2)); }
  }
  function instances(data, floats, parts) { const v = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(v); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW); for (let i = 0; i < parts; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, floats * 4, i * 16); gl.vertexAttribDivisor(i, 1); } return [v, b]; }

  /* the faces of all pieces -> one long list of corners, piece by piece where they were put */
  function build(raw) {
    const n = T.faces, cols = new Int16Array(raw.buffer, raw.byteOffset, raw.byteLength / 2), f = new Int16Array(n * 24); for (let k = 0; k < 24; k++) { let a = 0; for (let i = 0; i < n; i++) { a = (a + cols[k * n + i]) << 16 >> 16; f[i * 24 + k] = a; } }        /* column k: corner k % 4, number k / 4 */
    let total = 0; for (const p of T.put) total += T.pieces[p.piece].count; const bytes = new ArrayBuffer(total * 4 * 24), F = new Float32Array(bytes), U = new Uint16Array(bytes), B = new Uint8Array(bytes), index = new Uint32Array(total * 6); let v = 0, q = 0; const C = T.cells;
    for (const p of T.put) {
      const s = T.pieces[p.piece], w = s.size[0], from = q; for (let i = s.first; i < s.first + s.count; i++) {
        for (let c = 0; c < 4; c++) { const g = k => f[i * 24 + k * 4 + c], o = v * 6, x = p.turned ? w - g(0) : g(0); F[o] = p.x + x / C; F[o + 1] = p.y - g(1) / C; F[o + 2] = p.z + g(2) / C; U[o * 2 + 6] = s.at[0] * 2 + g(3); U[o * 2 + 7] = s.at[1] * 2 + g(4); U[o * 2 + 8] = p.light[0] * 2 + g(3); U[o * 2 + 9] = p.light[1] * 2 + g(4); let code = g(5), side = code >> 8; if (p.turned && (side === 1 || side === 2)) side = 3 - side; B[o * 4 + 20] = side; B[o * 4 + 21] = code & 255; v++; }
        index.set([v - 4, v - 3, v - 2, v - 4, v - 2, v - 1], q * 6); q++;
      } solidParts.push({ from: from * 6, count: (q - from) * 6, x0: p.x - 1, x1: p.x + w / C + 1, y: p.y });
    }
    solid = gl.createVertexArray(); gl.bindVertexArray(solid); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, bytes, gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 24, 0); gl.enableVertexAttribArray(1); gl.vertexAttribPointer(1, 4, gl.UNSIGNED_SHORT, false, 24, 12); gl.enableVertexAttribArray(2); gl.vertexAttribPointer(2, 4, gl.UNSIGNED_BYTE, true, 24, 20);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, index, gl.STATIC_DRAW);
  }

  /* ------------------------------------------------------------------ start */
  function start(c, data) {
    canvas = c; T = data.town; air = T.air; cast = data.cast; K = { front: 1.6, rim: 1.35, ...T.look }; gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance', preserveDrawingBuffer: !!data.keep }); if (!gl) throw new Error('WebGL2'); if (!gl.getExtension('EXT_color_buffer_float')) throw new Error('WebGL2 colour buffers'); gl.getExtension('OES_texture_float_linear'); aniso = gl.getExtension('EXT_texture_filter_anisotropic');
    samples = Math.min(4, Math.max(...(gl.getInternalformatParameter(gl.RENDERBUFFER, gl.RGBA16F, gl.SAMPLES) || [0]))); compile(sources()); empty = gl.createVertexArray();
    const flat = (image, mips) => image && picture(image, { srgb: true, premultiplied: true, mips }), none = new ImageData(new Uint8ClampedArray([0, 0, 0, 255]), 1, 1);
    tex.colour = picture(data.town_colour, { mips: 2 }); tex.glow = picture(data.town_glow, { mips: 2 }); tex.light = picture(data.town_light); tex.bolt = picture(data.town_flash || none); for (const name in T.tiles) tex['tile_' + name] = picture(data['tile_' + name], { mips: 7, repeat: true });
    if (data.sky) tex.sky = picture(data.sky); (air.farSizes || []).forEach((_, i) => { tex['far' + i] = flat(data['far' + i], 4); }); tex.hang = flat(data.hang, 3); tex.near = flat(data.near, 5);
    tex.cast = flat(data.figures); tex.maps = picture(data.figures_maps); tex.fx = flat(data.effects) || picture(new ImageData(1, 1)); tex.board = gl.createTexture();
    const L = T.lane; tex.lane = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, tex.lane); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, L.columns, L.rows * 3 * L.states, 0, gl.RGBA, gl.HALF_FLOAT, new Uint16Array(data.lane.buffer, data.lane.byteOffset, data.lane.byteLength / 2)); filtering(gl.LINEAR, gl.LINEAR);
    build(data.town_faces); [sprites, spriteBuffer] = instances(items.byteLength, FLOATS, 6); let seed = 7; const r = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const many = n => new Float32Array(Array.from({ length: n * 4 }, r)); [rain] = instances(many(RAIN), 4, 1); [drops] = instances(many(DROPS), 4, 1);
  }

  /* ------------------------------------------------------------------ one picture */
  const missing = new Set(), find = name => { const r = cast.at[name]; if (!r && !missing.has(name)) { missing.add(name); console.error('no drawing', name); } return r; };
  /* a drawing {picture, x, y, z, flip, turn, scale, fade, flash, own, tint, burn, power, who}; light {fx, ...}; {spark: colour, size, power, round}; {halo: colour, size, power} */
  function fill(list) {
    let n = 0; for (const s of list) {
      if (n >= MAX) break; const at = n * FLOATS, fade = s.fade ?? 1; if (fade <= 0) continue;
      if (s.halo || s.spark) { const r = (s.size || .05) * 64; items.set([s.x, s.y, s.z, 32, 0, 0, r, r, r / 2, r / 2, 1, 0, s.halo ? 3 : s.round ? 1.75 : 2, fade, 0, 0, ...(s.halo || s.spark), s.power ?? 1, 1, 0, 1, 0], at); n++; continue; }
      if (s.fx) { const r = effect(s.fx); if (!r) continue; items.set([s.x, s.y, s.z, (r[6] || T.cells) / (s.scale || 1), r[0], r[1], r[2], r[3], r[4], r[5], s.flip ? -1 : 1, s.turn || 0, 1, fade, 0, 0, ...(s.tint || [1, 1, 1]), s.power ?? 2.2, 1, s.cover ?? .25, 1, 0], at); n++; continue; }
      const r = find(s.picture); if (!r) continue; const set = s.picture.split('.')[0]; items.set([s.x, s.y, s.z, (cast.cells[set] || T.cells) / (s.scale || 1), r[0], r[1], r[2], r[3], r[4], r[5], s.flip ? -1 : 1, s.turn || 0, 0, fade, s.flash || 0, s.own || 0, ...(s.tint || [1, 1, 1]), s.power || 0, s.burn ?? 1, 0, s.flip ? -1 : 1, s.who || 0], at); n++;
    } return n;
  }
  const effect = name => { const r = cast.effects && cast.effects[name]; if (!r && !missing.has(name)) { missing.add(name); console.error('no effect', name); } return r; };
  function board(source) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, tex.board); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, source); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); filtering(gl.LINEAR, gl.LINEAR); board.on = true; }

  function draw(S) {
    const cw = canvas.clientWidth || canvas.width, ch = canvas.clientHeight || canvas.height; outW = canvas.width; outH = canvas.height; const q = [.5, .75, 1][quality]; sizes(Math.max(64, Math.round(outW * q)), Math.max(36, Math.round(outH * q)));
    const E = S.camera, D = E.back, f = 2 * D / E.view, aspect = wide / high, lens = [f / aspect, f, E.shift, K.thin * (S.thin ?? 1)], half = E.view * aspect / 2, rainy = S.rain ?? K.rain; const fog = K.fog.map(v => v * (S.fog ?? 1)), lit = (S.lamps || []).slice().sort((a, b) => b.power - a.power).slice(0, LAMPS);
    lit.forEach((l, i) => { lampAt.set([l.x, l.y, l.z, l.size || .35], i * 4); lampOf.set([l.colour[0] * l.power, l.colour[1] * l.power, l.colour[2] * l.power, l.of || 0], i * 4); });
    const setup = (at, mirror) => { gl.uniform3f(at.uEye, E.x, -D, E.z); gl.uniform4f(at.uLens, ...lens); gl.uniform1f(at.uMirror, mirror); gl.uniform1f(at.uTime, S.time); if (at.uLamps) { gl.uniform1i(at.uLamps, lit.length); if (lit.length) { gl.uniform4fv(at.uLampAt, lampAt); gl.uniform4fv(at.uLampOf, lampOf); } } if (at.uFog) gl.uniform3fv(at.uFog, fog); if (at.uFlash) gl.uniform1f(at.uFlash, T.flash ? S.flash || 0 : 0); if (at.uBolt) gl.uniform3fv(at.uBolt, T.flash || [1, 1, 1]); if (at.uRainy) gl.uniform1f(at.uRainy, rainy); };
    const L = T.lane, laneUse = at => gl.uniform4f(at.uLane, L.x, L.z, L.step, L.rows), count = fill(S.drawn); gl.bindBuffer(gl.ARRAY_BUFFER, spriteBuffer); gl.bufferSubData(gl.ARRAY_BUFFER, 0, items.subarray(0, count * FLOATS));
    const reach = d => half * d / D;

    function world(mirror) {
      const m = mirror === undefined ? -100 : mirror; gl.disable(gl.DEPTH_TEST); gl.disable(gl.BLEND); gl.depthMask(true); gl.clearColor(...fog, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      let at; if (tex.sky) { at = use('sky', { tFlat: tex.sky }); setup(at, m); const slide = E.x / T.end; gl.uniform4f(at.uRect, .04 + slide * .10, .06 - (E.z - 5) * .006, .82, .86); gl.uniform2f(at.uSize, ...air.sky); gl.uniform1f(at.uClear, S.clear || 0); everywhere(); }
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); at = use('flat', { tLane: tex.lane }); setup(at, m); laneUse(at); gl.uniform1f(at.uSoft, 0);
      const flat = (t, size, rect, box, y, how, tint, soft) => { const d = y + D; if (box[2] < E.x - reach(d) || box[0] > E.x + reach(d)) return; gl.activeTexture(gl.TEXTURE0 + prog.flat.at['#tFlat']); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform2f(at.uSize, ...size); gl.uniform4f(at.uRect, ...rect); gl.uniform4f(at.uBox, ...box); gl.uniform1f(at.uY, y); gl.uniform4f(at.uHow, ...how); gl.uniform4f(at.uTint, ...tint); gl.uniform1f(at.uSoft, soft || 0); quad(); };
      for (const F of air.far) {                                       /* a far row of roofs or trees goes on for ever: every second one turned */
        const [w, h] = air.farSizes[F.picture], s = F.cells, W = w / s, step = W - 4 / s, d = reach(F.y + D); for (let i = Math.floor((E.x - d - F.x - W) / step); F.x + i * step < E.x + d; i++) { const x = F.x + i * step; flat(tex['far' + F.picture], [w, h], i & 1 ? [w, 0, -w, h] : [0, 0, w, h], [x, F.z, x + W, F.z + h / s], F.y, [0, F.strength, 0, 1], [...F.tint, F.warm]); }
      }
      gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND); at = use('solid', { tColour: tex.colour, tGlow: tex.glow, tLight: tex.light, tBolt: tex.bolt }); setup(at, m); gl.uniform2f(at.uColour, ...T.sheet); gl.uniform2f(at.uLight, ...T.light); gl.bindVertexArray(solid); for (const p of solidParts) { const d = reach(p.y + D); if (p.x1 > E.x - d && p.x0 < E.x + d) gl.drawElements(gl.TRIANGLES, p.count, gl.UNSIGNED_INT, p.from * 4); }
      if (m < -99) {
        if (T.water !== null) { at = use('water', { tMirror: buf.mirror.t }); setup(at, m); gl.uniform4f(at.uBox, E.x - 60, E.x + 60, -9, 60); gl.uniform1f(at.uZ, T.water); gl.uniform2f(at.uRes, wide, high); quad(); }
        at = use('floor', { tLight: tex.light, tBolt: tex.bolt, tMirror: buf.mirror.t }); setup(at, m); gl.uniform2f(at.uLight, ...T.light); gl.uniform2f(at.uRes, wide, high); for (const n in T.floors) { const F = T.floors[n], [x0, x1, y0, y1, z] = F.box; if (x1 < E.x - half * 1.4 || x0 > E.x + half * 1.4) continue; const feet = (S.feet || []).filter(s => Math.abs(s.floor - z) < .1).slice(0, 8), A = new Float32Array(32); feet.forEach((s, i) => A.set([s.x, s.y || 0, s.wide || .7, s.dark ?? .75], i * 4)); gl.uniform1i(at.uShadows, feet.length); gl.uniform4fv(at.uFeet, A); gl.uniform4f(at.uBox, x0, x1, y0, y1); gl.uniform1f(at.uZ, z); gl.uniform4f(at.uAt, ...F.light, ...F.size); gl.uniform1f(at.uWet, F.wet * (S.wet ?? K.wet)); gl.uniform1f(at.uPlanks, T.tiles[F.tile]); gl.activeTexture(gl.TEXTURE0 + prog.floor.at['#tPlanks']); gl.bindTexture(gl.TEXTURE_2D, tex['tile_' + F.tile]); quad(); }
      }
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); if (tex.hang) { at = use('flat', { tLane: tex.lane }); setup(at, m); laneUse(at); for (const h of air.hang) { const [a, b] = air.lines[h.line], w = air.hangSize[0], s = h.cells || T.cells; flat(tex.hang, air.hangSize, h.turned ? [w, a, -w, b - a] : [0, a, w, b - a], [h.x, h.z - (b - a) / s, h.x + w / s, h.z], h.y, [1, 1, h.wind ?? 1, 1], [1, 1, 1, h.glow || 0]); } }
      gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); if (count) { at = use('actor', { tCast: tex.cast, tMaps: tex.maps, tFx: tex.fx, tLane: tex.lane }); setup(at, m); laneUse(at); gl.uniform2f(at.uCast, ...cast.size); gl.uniform2f(at.uFx, ...(cast.effectsSize || [1, 1])); gl.bindVertexArray(sprites); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count); }
      if (rainy > 0) { at = use('rain', { tLane: tex.lane }); setup(at, m); laneUse(at); gl.uniform4f(at.uRain, .16, rainy, 0, 0); gl.bindVertexArray(rain); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, m < -99 ? RAIN : RAIN >> 1); if (m < -99) { at = use('drop', { tLane: tex.lane }); setup(at, m); laneUse(at); gl.uniform4f(at.uRain, 0, rainy, 0, 0); const A = new Float32Array(20); Object.values(T.floors).filter(F => F.box[1] > E.x - 14 && F.box[0] < E.x + 14).slice(0, 5).forEach((F, i) => A.set([F.box[0], F.box[1], F.box[3], F.box[4]], i * 4)); gl.uniform4fv(at.uDeck, A); gl.bindVertexArray(drops); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, DROPS); } }
      if (m < -99 && tex.near) { gl.disable(gl.DEPTH_TEST); at = use('flat', { tLane: tex.lane }); setup(at, m); laneUse(at); for (const n of S.near || []) { const [x, y, w, h] = air.things[n.thing], s = n.cells; flat(tex.near, air.nearSize, n.turned ? [x + w, y, -w, h] : [x, y, w, h], [n.x, n.z, n.x + w / s, n.z + h / s], n.y, [2, air.nearLit[3], 0, n.fade ?? 1], [...air.nearLit.slice(0, 3), 0], n.soft ?? 1.8); } }
      gl.depthMask(true); gl.disable(gl.BLEND);
    }
    /* one mirror for the whole picture: at the height of what is wet in it, the planks or else the water */
    const wet = Object.values(T.floors).find(F => F.wet * (S.wet ?? K.wet) > .02 && F.box[1] > E.x - half * 1.2 && F.box[0] < E.x + half * 1.2);
    into(buf.mirror); world(S.mirror ?? (wet ? wet.box[4] : T.water ?? 0)); gl.bindTexture(gl.TEXTURE_2D, buf.mirror.t); gl.generateMipmap(gl.TEXTURE_2D);
    gl.bindFramebuffer(gl.FRAMEBUFFER, buf.many.b); gl.viewport(0, 0, wide, high); world(); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, buf.many.b); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, buf.light.b); gl.blitFramebuffer(0, 0, wide, high, 0, 0, wide, high, gl.COLOR_BUFFER_BIT, gl.NEAREST); gl.disable(gl.DEPTH_TEST);
    let at = use('bright', { tFrom: buf.light.t }); into(buf.glow0); gl.uniform2f(at.uPixel, 1 / wide, 1 / high); everywhere(); for (let i = 0; i < 4; i++) { const g = buf['glow' + i], b = buf['back' + i]; if (i) { at = use('half', { tFrom: buf['glow' + (i - 1)].t }); into(g); gl.uniform2f(at.uPixel, 1 / buf['glow' + (i - 1)].w, 1 / buf['glow' + (i - 1)].h); everywhere(); } at = use('blur', { tFrom: g.t }); gl.uniform1f(at.uSize, 2.6); into(b); gl.uniform2f(at.uWay, 1 / g.w, 0); everywhere(); use('blur', { tFrom: b.t }); into(g); gl.uniform2f(at.uWay, 0, 1 / g.h); everywhere(); }
    at = use('colour', { tFrom: buf.light.t, tGlow0: buf.glow0.t, tGlow1: buf.glow1.t, tGlow2: buf.glow2.t, tGlow3: buf.glow3.t, tBoard: tex.board }); into(null); gl.uniform1f(at.uTime, S.time); gl.uniform1f(at.uExposure, K.exposure * (S.exposure ?? 1)); gl.uniform2f(at.uGlow3, buf.glow3.w, buf.glow3.h); gl.uniform4f(at.uEdge, ...(S.edge || [0, 0, 0, 0])); gl.uniform1f(at.uBoard, board.on ? S.board ?? 1 : 0); gl.uniform2f(at.uBoardShake, ...(S.boardShake || [0, 0])); everywhere();
  }
  return { start, draw, board, missing, get look() { return K; }, set quality(q) { quality = q; }, get quality() { return quality; }, get samples() { return samples; }, get gl() { return gl; } };
})();
