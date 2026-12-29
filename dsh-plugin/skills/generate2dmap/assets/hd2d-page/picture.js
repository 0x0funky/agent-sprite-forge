'use strict';
/* The picture of an HD-2D fight, drawn anew in every frame: a stage of light layers with depth, pixel figures in the light that
   was measured on that stage, their shadows, new lamps, glow and the colour of the film. Plain WebGL2, no library.
   x goes right, y away from the camera, z up; a scene (see draw) says what is where. */
const RAD = Math.PI / 180;
const linear = hex => [0, 2, 4].map(i => {
  const c = parseInt(hex.substr(i, 2), 16) / 255;
  return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4;
});

const Picture = (() => {
  const MAX_LAMPS = 10, MAX_SHADOWS = 4, MAX_DRAWN = 260, FLOATS = 36, SHAPE = [512, 384, 256, 40, 40];     /* a shadow shape: width, height, foot, cells a unit */
  const NEAR = .5, FAR = 120;
  let gl, canvas, stage, art, board, quality = 2, wide = 0, high = 0, outW = 0, outH = 0;
  let empty, drawn, drawnBuffer, behind, inFront;
  const programs = {}, textures = {}, buffers = {}, instances = new Float32Array(MAX_DRAWN * FLOATS);
  const lampPlace = new Float32Array(MAX_LAMPS * 4), lampColour = new Float32Array(MAX_LAMPS * 4), lampOwner = new Float32Array(MAX_LAMPS * 2);

  /* ---------------------------------------------------------------- shaders */
  const num = v => { const s = Number(v).toFixed(8); return s; };
  function sources() {
    const lean = stage.camera.pitch * RAD, plate = Math.tan(stage.camera.view / 2 * RAD), eye = stage.camera.eye.map(num).join(',');
    const parts = Math.max(1, stage.parts.length), tiles = Math.max(1, Math.ceil(stage.parts.length / 2));
    const head = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D; precision highp sampler2DArray;
const float PI = 3.14159265, SINL = ${num(Math.sin(lean))}, COSL = ${num(Math.cos(lean))};
const vec3 UP = vec3(0., SINL, COSL), FACE = vec3(0., -COSL, SINL), EYE = vec3(${eye});      /* figures stand parallel to the picture */
const float PLATE = ${num(plate * stage.camera.wider)}, WIDE = ${num(16 / 9)};
vec3 decode(vec3 e) { vec3 y = min(pow(e, vec3(2.4)), vec3(.985)); return .5 * y / (1. - y); }
float hash(vec2 p) { vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y); }
/* the camera of this moment: place; sine, cosine, tangent, width */
uniform vec3 uEye; uniform vec4 uView;
vec3 seen(vec3 p) { vec3 q = p - uEye; return vec3(q.x, q.y * uView.x + q.z * uView.y, q.y * uView.y - q.z * uView.x); }
vec4 onScreen(vec3 v) { return vec4(v.x / (uView.z * uView.w), v.y / uView.z, ${num((FAR + NEAR) / (FAR - NEAR))} * v.z - ${num(2 * FAR * NEAR / (FAR - NEAR))}, v.z); }
vec3 ray(vec2 n) { return vec3(n.x * uView.z * uView.w, uView.y + n.y * uView.z * uView.x, -uView.x + n.y * uView.z * uView.y); }
/* where a place of the world lies on the plates, which the resting camera saw */
vec3 onPlate(vec3 p) { vec3 q = p - EYE; float away = q.y * COSL - q.z * SINL; return vec3(.5 + .5 * q.x / (away * PLATE * WIDE), .5 - .5 * (q.y * SINL + q.z * COSL) / (away * PLATE), away); }
`;
    const live = `
#define LAMPS ${MAX_LAMPS}
#define SHADOWS ${MAX_SHADOWS}
uniform int uLamps; uniform vec4 uLampPlace[LAMPS], uLampColour[LAMPS];                    /* place and size; colour x watts and: throws shadows */
uniform float uAir;
float inAir(vec3 o, vec3 d, float s, vec3 l) { vec3 q = l - o; float t = dot(q, d), h = sqrt(max(dot(q, q) - t * t, .05)); return (atan((s - t) / h) + atan(t / h)) / h; }
vec3 airlight(vec3 o, vec3 d, float s) { vec3 a = vec3(0.); for (int i = 0; i < uLamps; i++) a += uLampColour[i].rgb * inAir(o, d, s, uLampPlace[i].xyz); return a * uAir; }
`;
    const shadows = `
uniform sampler2DArray tShapes; uniform int uShapes; uniform vec4 uFoot[SHADOWS];
/* how much of a lamp at l the figures hide from p: the ray to it goes through their flat shapes, softer the farther and the larger the lamp is */
float hidden(vec3 p, vec3 l, float size) {
  float open = 1.;
  for (int i = 0; i < uShapes; i++) {
    vec3 d = l - p, at = uFoot[i].xyz; float t = dot(at - p, FACE) / dot(d, FACE); if (t <= .001 || t >= .999) continue;
    vec3 q = p + d * t - at; vec2 c = (vec2(q.x, dot(q, UP)) * ${SHAPE[4]}. + vec2(${SHAPE[2]}., ${SHAPE[3]}.)) / vec2(${SHAPE[0]}., ${SHAPE[1]}.);
    if (any(lessThan(c, vec2(0.))) || any(greaterThan(c, vec2(1.)))) continue;
    open *= 1. - textureLod(tShapes, vec3(c, float(i)), log2(max(1., size * t * ${SHAPE[4]}.))).r * uFoot[i].w;
  }
  return 1. - open;
}
/* the lamps of the stage: each part keeps its share of the light at rest, times its level, less the shadows */
#define PARTS ${parts}
uniform float uLevel[PARTS]; uniform vec4 uPart[PARTS]; uniform sampler2D tShare;           /* a part's lamp and its size (0: throws none) */
vec3 share(vec2 u, int i) { vec2 half_ = .5 / vec2(textureSize(tShare, 0)) * vec2(2., ${num(tiles)}); u = clamp(u, half_, 1. - half_);
  vec3 s = textureLod(tShare, (u + vec2(i % 2, i / 2)) / vec2(2., ${num(tiles)}), 0.).rgb; return s * s; }
vec3 changed(vec2 u, vec3 p) {
  vec3 k = vec3(1.);
  ${stage.parts.length ? `for (int i = 0; i < PARTS; i++) { float lit = uLevel[i]; if (uPart[i].w > 0.) lit *= 1. - ${num(.96)} * hidden(p, uPart[i].xyz, uPart[i].w); if (abs(lit - 1.) > .002) k += share(u, i) * (lit - 1.); }` : ''}
  return max(k, 0.);
}
`;
    const all = `#version 300 es
out vec2 v; void main() { vec2 p = vec2(gl_VertexID == 1 ? 3. : -1., gl_VertexID == 2 ? 3. : -1.); v = p * .5 + .5; gl_Position = vec4(p, 0., 1.); }`;
    /* ------------------------------------------------------------- the ground, with its depth */
    const ground = head + live + shadows + `
in vec2 v; layout(location = 0) out vec4 o;
uniform sampler2D tLight, tColour, tSlope, tDepth, tMirror, tActors; uniform int uSteps, uFine, uProbe; uniform float uTime, uWet, uMirror, uStir;
const float W0 = ${num(stage.depth.near)}, W1 = ${num(stage.depth.far)};
/* 1 / depth; at an edge the nearest value instead of one in between; past the plates there is nothing, a ray goes on until it comes over them */
bool past(vec2 u) { return any(greaterThan(abs(u - .5), vec2(.5))); }
float depth(vec2 u) { if (past(u)) return W1; vec2 q = textureLod(tDepth, u, 0.).rg; if (q.g > .001) { ivec2 z = textureSize(tDepth, 0); q = texelFetch(tDepth, clamp(ivec2(u * vec2(z)), ivec2(0), z - 1), 0).rg; } return W1 + q.r * (W0 - W1); }
void main() {
  vec2 n = v * 2. - 1.; vec3 d = ray(n), q = uEye - EYE;
  vec3 a = vec3(q.x, q.y * SINL + q.z * COSL, q.y * COSL - q.z * SINL), e = vec3(d.x, d.y * SINL + d.z * COSL, d.y * COSL - d.z * SINL);
  vec2 k = .5 / (PLATE * vec2(WIDE, -1.)), from = (a.xy - a.z / e.z * e.xy) * k, to = e.xy / e.z * k + .5;      /* the ray's place on the plate runs on a straight line with 1 / depth */
  float len = length(from * vec2(textureSize(tDepth, 0))) * (W0 - W1); int N = clamp(int(len / 2.) + 4, 5, uSteps);
  float st = (W0 - W1) / float(N), w = W0, before = W0;
  for (int i = 0; i < N; i++) { before = w; w -= st; if (w <= depth(from * w + to)) break; }
  for (int i = 0; i < 7; i++) { float m = .5 * (w + before); if (m <= depth(from * m + to)) w = m; else before = m; }
  vec2 u = from * w + to; if (uProbe > 0) { o = vec4(past(u) ? 1. : 0., 0., 0., 1.); gl_FragDepth = 1.; return; }
  float s = (1. / w - a.z) / e.z, ld = length(d); vec3 p = uEye + d * s, rd = d / ld;
  vec3 nr = normalize(textureLod(tSlope, u, 0.).rgb * 2. - 1. + 1e-4), albedo = pow(textureLod(tColour, u, 0.).rgb, vec3(2.2));
  float mirror = 0., wet = 0.; vec2 stir = vec2(0.);
  if (uMirror > 0.) { mirror = textureLod(tMirror, u, 0.).r; mirror *= mirror * uMirror; wet = uWet * smoothstep(.03, .16, mirror);
    stir = (vec2(noise(p.xy * 5.2 + uTime * vec2(.55, .4)), noise(p.xy * 5.2 + 40. - uTime * vec2(.45, .5))) - .5) * wet * (1. + uStir * 1.6); }
  vec2 ur = u + stir * vec2(.0022, .0040);
  vec3 c = decode(textureLod(tLight, ur, 0.).rgb) * (p.y < 14. ? changed(u, p) : vec3(1.));
  for (int i = 0; i < uLamps; i++) {
    vec3 l = uLampPlace[i].xyz - p; float d2 = dot(l, l), size = uLampPlace[i].w, sh = uFine > 0 && uLampColour[i].a > .5 ? 1. - .85 * hidden(p, uLampPlace[i].xyz, size * 2.) : 1.;
    c += uLampColour[i].rgb * sh * albedo * max(0., dot(nr, l) / sqrt(d2)) / (39.48 * (d2 + size * size));
    if (mirror > .002) { vec3 r = reflect(rd, normalize(nr + vec3(0., 0., 1.5 * wet))); vec3 z = r * max(0., dot(l, r)) - l; c += uLampColour[i].rgb * sh * mirror * .0045 / (.35 + dot(z, z) * (1. + 6. * wet)); }
  }
  if (mirror > .002 && p.y < 4.5 && uShapes > 0) {                                       /* the figures again in the ground */
    vec3 rn = normalize(vec3(mix(nr.xy * .22, stir * .055, wet), 1.)), r = reflect(rd, rn); int near = 0;
    for (int i = 1; i < uShapes; i++) if (abs(p.x - uFoot[i].x) < abs(p.x - uFoot[near].x) - 1.2) near = i;
    float t = dot(uFoot[near].xyz - p, FACE) / dot(r, FACE);
    if (t > 0.) { vec3 h = seen(p + r * t); vec2 z = vec2(h.x / (h.z * uView.z * uView.w), h.y / (h.z * uView.z)); float f = smoothstep(1., .86, max(abs(z.x), abs(z.y)));
      vec4 g = textureLod(tActors, z * .5 + .5, mix(3.4, .4 + log2(1. + 2.4 * t * (1. + uStir * 1.6)), wet)); g.rgb = min(g.rgb, vec3(6.));
      c = c * (1. - g.a * f * min(1., mirror * 2.2)) + g.rgb * f * mirror * 1.15; }
  }
  c += airlight(uEye, rd, s * ld);
  o = vec4(max(c, 0.), 1.); float z = s * 1.05 + .6;                                      /* a little behind: what stands on the ground is not cut by its softened edges */
  gl_FragDepth = .5 + .5 * (${num((FAR + NEAR) / (FAR - NEAR))} - ${num(2 * FAR * NEAR / (FAR - NEAR))} / max(z, .6));
}`;
    /* ------------------------------------------------------------- what stands on it: each thing a picture in its own depth */
    const thingV = head + `
layout(location = 0) in vec4 aBox; layout(location = 1) in vec4 aPlane; layout(location = 2) in vec4 aWind;       /* its box on the plate; depth, foot, leans, top; its place on the sheet; wind, phase */
out vec3 p; flat out vec2 shift; flat out vec4 wind; flat out vec2 span; flat out vec4 box;
void main() {
  vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1), u = mix(aBox.xy, aBox.zw, q) / vec2(${stage.plate.map(num).join(',')});
  vec2 n = vec2(u.x * 2. - 1., 1. - 2. * u.y) * PLATE; vec3 d = vec3(n.x * WIDE, COSL + n.y * SINL, -SINL + n.y * COSL), foot = vec3(0., aPlane.x, aPlane.y), m = aPlane.z > .5 ? FACE : vec3(0., -1., 0.);
  p = EYE + d * (dot(foot - EYE, m) / dot(d, m)); shift = aWind.xy - aBox.xy; wind = vec4(aWind.zw, 0., 0.); span = aPlane.yw; box = aBox; gl_Position = onScreen(seen(p));
}`;
    const thingF = head + live + shadows + `
in vec3 p; flat in vec2 shift; flat in vec4 wind; flat in vec2 span; flat in vec4 box; layout(location = 0) out vec4 o;
uniform sampler2D tLight, tColour, tSlope, tCover; uniform float uTime, uBreeze; uniform int uFine; uniform vec4 uGust[4];
float r1(float n) { return fract(sin(n * 127.1) * 43758.5453); }
float wander(float t) { float i = floor(t), f = t - i; f = f * f * (3. - 2. * f); return mix(r1(i), r1(i + 1.), f) * 2. - 1.; }
void main() {
  vec3 at = p;
  if (wind.x > .5) {                                       /* one wind for everything; it bends from the top or from the root, never cut and shifted */
    float h = clamp((p.z - span.x) / max(.1, span.y - span.x), 0., 1.), k = wind.x > 1.5 ? 1. - h : h, f = uTime * 30., y = wind.x > 1.5 ? p.z : 0.;
    float b = .45 + .55 * wander(.030 * f - .10 * p.x + wind.y) + .28 * sin(.115 * f - .55 * p.x + wind.y + 1.4 * y) + .10 * sin(.29 * f + 2.3 * wind.y + 2.2 * y);
    b *= uBreeze; for (int i = 0; i < 4; i++) { float r = length(p.xy - uGust[i].xy); b += uGust[i].z * sign(p.x - uGust[i].x + .01) * exp(-r * .16) * sin(max(0., uGust[i].w * 9. - r * .55)) * exp(-max(0., uGust[i].w - r * .06) * 1.7) * step(r * .06, uGust[i].w); }
    at.x -= clamp(.075 * b * k * k, -.2, .2);
  }
  vec2 u = onPlate(at).xy, z = u * vec2(${stage.plate.map(num).join(',')}); if (any(lessThan(z, box.xy)) || any(greaterThan(z, box.zw))) discard;
  vec2 k = (z + shift) / vec2(${stage.atlas.map(num).join(',')}); float cover = textureLod(tCover, k, 0.).r; if (cover < .004) discard;
  vec3 c = decode(textureLod(tLight, k, 0.).rgb) * changed(u, p);
  if (uLamps > 0) {
    vec3 albedo = pow(textureLod(tColour, k, 0.).rgb, vec3(2.2)), n = normalize(textureLod(tSlope, k, 0.).rgb * 2. - 1. + 1e-4), h = vec3(0.), rd = p - uEye; float s = length(rd);
    for (int i = 0; i < uLamps; i++) { vec3 l = uLampPlace[i].xyz - p; float d2 = dot(l, l), size = uLampPlace[i].w, sh = uFine > 0 && i < 2 && uLampColour[i].a > .5 ? 1. - .85 * hidden(p, uLampPlace[i].xyz, size * 2.) : 1.;
      h += uLampColour[i].rgb * sh * max(0., dot(n, l) / sqrt(d2)) / (39.48 * (d2 + size * size)); }
    c += cover * (albedo * h + airlight(uEye, rd / s, s));
  }
  o = vec4(max(c, 0.), cover);
}`;
    /* ------------------------------------------------------------- figures, pieces, effects, sparks */
    const L = stage.light, lights = L.lamps.length, blockRows = L.rows * L.lanes[2];
    const actorV = head + `
layout(location = 0) in vec4 a0; layout(location = 1) in vec4 a1; layout(location = 2) in vec4 a2; layout(location = 3) in vec4 a3; layout(location = 4) in vec4 a4;
layout(location = 5) in vec4 a5; layout(location = 6) in vec4 a6; layout(location = 7) in vec4 a7; layout(location = 8) in vec4 a8;
out vec2 c; out vec3 w; flat out vec4 k3, k4, k5, k6, k7; flat out vec4 box; out float away;
void main() {
  vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1), m = q * (a1.zw + 1.) - .5; c = a1.xy + m;
  vec2 l = vec2((m.x - a2.x) * a2.z, a2.y - m.y) * a6.z; float s = sin(a2.w), t = cos(a2.w); l = vec2(l.x * t - l.y * s, l.x * s + l.y * t);
  w = a0.xyz + vec3(l.x, 0., 0.) / a0.w + UP * l.y / a0.w; k3 = a3; k4 = a4; k5 = a5; k6 = a6; k7 = a7; box = a1; vec3 e = seen(w); away = e.z; gl_Position = onScreen(e);
}`;
    const actorF = head + live.replace('uniform vec4 uLampPlace', 'uniform vec2 uLampOwner[LAMPS]; uniform vec4 uLampPlace') + `
in vec2 c; in vec3 w; flat in vec4 k3, k4, k5, k6, k7; flat in vec4 box; in float away; layout(location = 0) out vec4 o;
uniform sampler2D tFigures, tMaps, tEffects, tPlaces, tFog; uniform vec2 uRes, uFigures, uEffects; uniform float uTime, uThin, uFog, uLight[${lights}];
vec2 crisp(vec2 p) { vec2 s = floor(p + .5), f = max(fwidth(p), vec2(1e-4)); return s + clamp((p - s) / f, -.5, .5); }        /* hard cells, soft only on their edges */
/* the light that was measured on the stage: at the height, in the lane and at the place of this cell */
vec4 place(int block, vec2 at, float lane) {
  float l = floor(lane), f = lane - l; vec2 z = vec2(textureSize(tPlaces, 0)); float x = (at.x + .5) / z.x, y = clamp(at.y, 0., ${num(L.rows - 1)}) + .5 + float(block * ${blockRows});
  return mix(texture(tPlaces, vec2(x, (y + l * ${num(L.rows)}) / z.y)), texture(tPlaces, vec2(x, (y + min(l + 1., ${num(L.lanes[2] - 1)}) * ${num(L.rows)}) / z.y)), f);
}
void main() {
  float thin = exp(-uThin * away); vec3 rd = w - uEye; float s = length(rd); rd /= s;
  if (k6.x > 1.5) { o = vec4(k5.rgb * k6.y * thin, 1.) * k3.w; if (k6.x > 2.5) { vec2 z = (c - box.xy) / box.zw * 2. - 1.; float r = max(0., 1. - dot(z, z)); o *= r * r; o.a = 0.; } return; }     /* a spark; a soft glow */
  if (k6.x > .5) { vec4 t = texture(tEffects, crisp(c) / uEffects); if (t.a < .004) discard; o = vec4(t.rgb * k5.rgb * k6.y * thin, t.a * k7.w) * k3.w; return; }                          /* a drawing that is light */
  float ember = 0.; vec2 cell = floor(c) - box.xy;
  if (k6.y < .999) { float n = noise(cell * .075) * .55 + noise(cell * .21 + 9.) * .30 + hash(cell) * .15, e = k6.y * 1.16 - (.55 * n + .45 * (1. - cell.y / box.w)); if (e < 0.) discard; ember = smoothstep(.13, .0, e); }     /* comes and goes cell by cell */
  vec2 q = crisp(c) / uFigures; vec4 t = texture(tFigures, q); if (t.a < .004) discard;
  vec3 albedo = t.rgb / t.a * k5.rgb, m = texture(tMaps, q).rgb; float b = m.b * 255., rim = b < 127.5 ? b / 127. : 0., glow = b < 127.5 ? 0. : (b - 128.) / 127.;
  vec2 g = m.rg * 2. - 1.; float up = sqrt(max(.02, 1. - dot(g, g))); vec3 n = vec3(g.x, 0., 0.) + UP * g.y + FACE * up, slope = vec3(g, up), front = vec3(0.), behind = vec3(0.);
  float h = w.z / COSL; vec2 at = vec2((clamp(w.x, ${num(L.x)}, ${num(L.x + (L.columns - 1) * L.step)}) - ${num(L.x)}) / ${num(L.step)}, (h - ${num(L.low)}) / ${num(L.step)}); float lane = clamp((w.y - w.z * SINL / COSL - ${num(L.lanes[0])}) / ${num(L.lanes[1])}, 0., ${num(L.lanes[2] - 1)});
  for (int i = 0; i < ${lights}; i++) { if (uLight[i] < .002) continue; vec4 a = place(i * 3, at, lane), d = place(i * 3 + 1, at, lane), r = place(i * 3 + 2, at, lane); vec3 side = vec3(a.a, d.a, r.a); front += uLight[i] * (a.rgb + d.rgb * max(0., dot(slope, side / max(length(side), 1e-3)))); behind += uLight[i] * r.rgb; }
  for (int i = 0; i < uLamps; i++) { vec3 l = uLampPlace[i].xyz - w; float d2 = dot(l, l), x = dot(n, l) / sqrt(d2); vec3 e = uLampColour[i].rgb / (39.48 * (d2 + uLampPlace[i].w * uLampPlace[i].w)) * (uLampOwner[i].x > .5 && abs(uLampOwner[i].x - k7.x) < .5 ? uLampOwner[i].y : 1.); front += e * max(0., x); behind += e * max(0., -dot(FACE, l) / sqrt(d2)); }
  vec3 col = albedo * front + mix(albedo, k4.rgb, .55) * rim * behind + albedo * k3.x;
  col = mix(col, albedo * k3.z * mix(1., .78 + .5 * noise(cell * .09 + vec2(0., uTime * 5.)), k7.y), glow * step(.001, k3.z));      /* cells that are light themselves */
  col = mix(col, 3. * mix(albedo, vec3(1.), .22), k3.y); col = mix(col, albedo * 4. + 1.2, ember);                /* where it burns away it glows in its own colours */
  vec3 fog = uFog > 0. ? decode(texture(tFog, gl_FragCoord.xy / uRes * vec2(1., -1.) + vec2(0., 1.)).rgb) * .25 * uFog : vec3(0.);
  o = vec4(col * thin + fog + airlight(uEye, rd, s), 1.) * t.a * k3.w;
}`;
    /* ------------------------------------------------------------- the flat shape of a figure, for its shadow */
    const shapeV = `#version 300 es
uniform vec4 uBox, uAnchor; uniform float uCells; out vec2 c; void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1); c = uBox.xy + q * uBox.zw;
  vec2 l = vec2((q.x * uBox.z - uAnchor.x) * uAnchor.z, uAnchor.y - q.y * uBox.w) / uCells * ${SHAPE[4]}.; gl_Position = vec4((l + vec2(${SHAPE[2]}., ${SHAPE[3]}.)) / vec2(${SHAPE[0]}., ${SHAPE[1]}.) * 2. - 1., 0., 1.); }`;
    const shapeF = `#version 300 es
precision highp float; in vec2 c; uniform sampler2D tFigures; uniform vec2 uFigures; uniform float uOn; out vec4 o; void main() { o = vec4(texture(tFigures, c / uFigures).a * uOn); }`;
    /* ------------------------------------------------------------- put together, what stands before the lens, glow, colour */
    const copy = head + `in vec2 v; uniform sampler2D tActors; out vec4 o; void main() { o = textureLod(tActors, v, 0.); }`;
    const near = head + `in vec2 v; uniform sampler2D tLight, tCover; uniform float uFade, uTime, uBreeze, uAt; out vec4 o;
void main() { vec3 d = ray(v * 2. - 1.); float t = (uAt - uEye.y) / d.y; if (t < .4) discard; vec3 p = uEye + d * t; p.x += .04 * uBreeze * sin(uTime * .9 + p.x * 1.3) * (1. + .6 * sin(uTime * .37)) * smoothstep(-.5, 2.5, p.z);
  vec3 q = p - EYE; float away = q.y * COSL - q.z * SINL; vec2 u = .5 + .5 * vec2(q.x / WIDE, -(q.y * SINL + q.z * COSL)) / (away * ${num(plate * stage.camera.nearWider)}); if (any(lessThan(u, vec2(0.))) || any(greaterThan(u, vec2(1.)))) discard;
  float l = log2(max(1., ${num(Math.abs((stage.near ?? 0) - stage.camera.eye[1]))} / t)) * 1.6, a = textureLod(tCover, u, l).r; if (a < .004) discard; o = vec4(decode(textureLod(tLight, u, l).rgb), a) * smoothstep(1.2, 3.2, t) * uFade; }`;
    const bright = head + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uPixel; uniform float uExposure; out vec4 o;
vec3 f(vec2 u) { vec3 a = max(textureLod(tFrom, u, 0.).rgb, 0.) * uExposure; float l = max(a.r, max(a.g, a.b)); return min(a * clamp((l - .9) / (l + 1e-6), 0., 1.), vec3(14.)); }
void main() { o = vec4(.25 * (f(v + uPixel * vec2(-1, -1)) + f(v + uPixel * vec2(1, -1)) + f(v + uPixel * vec2(-1, 1)) + f(v + uPixel * vec2(1, 1))), 1.); }`;
    const half = head + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uPixel; out vec4 o;
void main() { o = .25 * (texture(tFrom, v + uPixel * vec2(-.5, -.5)) + texture(tFrom, v + uPixel * vec2(.5, -.5)) + texture(tFrom, v + uPixel * vec2(-.5, .5)) + texture(tFrom, v + uPixel * vec2(.5, .5))); }`;
    const blur = head + `in vec2 v; uniform sampler2D tFrom; uniform vec2 uWay; uniform float uSize; out vec4 o;
void main() { vec3 a = vec3(0.); float t = 0.; int n = int(ceil(uSize * 2.8)); for (int i = -n; i <= n; i++) { float w = exp(-.5 * float(i * i) / (uSize * uSize)); a += w * textureLod(tFrom, v + uWay * float(i), 0.).rgb; t += w; } o = vec4(a / t, 1.); }`;
    const K = stage.look, vec = a => `vec3(${a.map(num).join(',')})`;
    const colour = head + `in vec2 v; uniform sampler2D tFrom, tGlow0, tGlow1, tGlow2, tGlow3, tBoard; uniform vec2 uGlow3, uBoardShake; uniform float uTime, uBoard, uExposure; uniform vec4 uEdge; out vec4 o;
vec3 smoothly(sampler2D t, vec2 u, vec2 s) { vec2 p = u * s - .5, i = floor(p), f = p - i;
  vec2 b0 = (1. - f) * (1. - f) * (1. - f) / 6., b1 = (4. - 6. * f * f + 3. * f * f * f) / 6., b2 = (1. + 3. * f + 3. * f * f - 3. * f * f * f) / 6., b3 = f * f * f / 6.;
  vec2 g0 = b0 + b1, g1 = b2 + b3, h0 = (i - .5 + b1 / g0) / s, h1 = (i + 1.5 + b3 / g1) / s;
  return g0.y * (g0.x * texture(t, vec2(h0.x, h0.y)).rgb + g1.x * texture(t, vec2(h1.x, h0.y)).rgb) + g1.y * (g0.x * texture(t, vec2(h0.x, h1.y)).rgb + g1.x * texture(t, vec2(h1.x, h1.y)).rgb); }
vec3 shoulder(vec3 x) { return clamp((x * (2.2 * x + .06)) / (x * (2. * x + .62) + .12), 0., 1.); }
/* the same steps as grade() in hd2d_stage.py */
void main() {
  vec3 a = texture(tFrom, v).rgb * uExposure; a += (texture(tGlow0, v).rgb * .20 + texture(tGlow1, v).rgb * .16 + smoothly(tGlow2, v, uGlow3 * 2.) * .12 + smoothly(tGlow3, v, uGlow3) * .09) * ${num(K.glow)};
  vec3 c = shoulder(a); float top = max(a.r, max(a.g, a.b)); c += (a / max(top, 1e-6) * shoulder(vec3(top)) - c) * ${num(K.keep_hue)} * clamp((top - .7) / 1.6, 0., 1.);
  float l = dot(c, vec3(.2126, .7152, .0722)); c = l + (c - l) * ${num(K.saturation)}; c += pow(clamp(1. - l / .38, 0., 1.), 1.5) * ${vec(K.shadows)} + clamp((l - .5) / .5, 0., 1.) * ${vec(K.lights)};
  float r = length((v - .5) * vec2(1., .86)); c = clamp(c * (1. - pow(clamp((r - .30) / .42, 0., 1.), 1.6) * ${num(K.corners)}), 0., 1.); c = mix(c, uEdge.rgb, clamp(uEdge.a * smoothstep(.18, .62, r), 0., 1.));
  c = mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1. / 2.4)) - .055, step(.0031308, c)); c += (hash(gl_FragCoord.xy + fract(uTime * 7.13) * 511.) + hash(gl_FragCoord.xy * 1.31 + fract(uTime * 3.7) * 377.) - 1.) * ${num(K.grain * 2.4)};
  if (uBoard > 0.) { vec2 p = vec2(v.x, 1. - v.y) * vec2(480., 270.) + uBoardShake, s = floor(p + .5), f = fwidth(p); p = (s + clamp((p - s) / f, -.5, .5)) / vec2(480., 270.); vec4 u = texture(tBoard, p); c = c * (1. - u.a * uBoard) + u.rgb * uBoard; }
  o = vec4(c, 1.);
}`;
    return { ground: [all, ground], thing: [thingV, thingF], actor: [actorV, actorF], shape: [shapeV, shapeF], copy: [all, copy], near: [all, near], bright: [all, bright], half: [all, half], blur: [all, blur], colour: [all, colour] };
  }

  /* ---------------------------------------------------------------- helpers */
  function compile(list) {
    const waiting = Object.entries(list).map(([name, [vs, fs]]) => {
      const p = gl.createProgram(), both = [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]].map(([kind, source]) => { const s = gl.createShader(kind); gl.shaderSource(s, source); gl.compileShader(s); gl.attachShader(p, s); return s; });
      gl.linkProgram(p); return [name, p, both];
    });
    for (const [name, p, both] of waiting) {
      if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(`shader ${name}: ${both.map(s => gl.getShaderInfoLog(s) || '').join('')}${gl.getProgramInfoLog(p) || ''}`);
      const at = {}; let unit = 0; gl.useProgram(p);
      for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) {
        const u = gl.getActiveUniform(p, i), key = u.name.replace('[0]', ''), where = gl.getUniformLocation(p, u.name); at[key] = where;
        if (u.type === gl.SAMPLER_2D || u.type === gl.SAMPLER_2D_ARRAY) { gl.uniform1i(where, unit); at['#' + key] = [unit++, u.type === gl.SAMPLER_2D ? gl.TEXTURE_2D : gl.TEXTURE_2D_ARRAY]; }
      }
      programs[name] = { p, at };
    }
  }
  let current;
  const use = (name, pictures = {}) => {
    current = programs[name]; gl.useProgram(current.p);
    for (const key in pictures) { const slot = current.at['#' + key]; if (!slot) continue; gl.activeTexture(gl.TEXTURE0 + slot[0]); gl.bindTexture(slot[1], pictures[key]); }
    return current.at;
  };
  function filtering(kind, min, mag) { gl.texParameteri(kind, gl.TEXTURE_MIN_FILTER, min); gl.texParameteri(kind, gl.TEXTURE_MAG_FILTER, mag); gl.texParameteri(kind, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(kind, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE); }
  function picture(image, { srgb = false, mips = false, premultiplied = false } = {}) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, premultiplied); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, image); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    if (mips) gl.generateMipmap(gl.TEXTURE_2D); filtering(gl.TEXTURE_2D, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, gl.LINEAR); return t;
  }
  function buffer(w, h, { mips = false, depth = false } = {}) {
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, mips ? 1 + Math.floor(Math.log2(Math.max(w, h))) : 1, gl.RGBA16F, w, h); filtering(gl.TEXTURE_2D, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR, gl.LINEAR);
    const b = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, b); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); let r = null;
    if (depth) { r = gl.createRenderbuffer(); gl.bindRenderbuffer(gl.RENDERBUFFER, r); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, r); }
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE) throw new Error('this browser cannot draw into bright pictures'); return { t, b, w, h, r };
  }
  const drop = q => { if (q) { gl.deleteTexture(q.t); gl.deleteFramebuffer(q.b); if (q.r) gl.deleteRenderbuffer(q.r); } };
  const into = q => { gl.bindFramebuffer(gl.FRAMEBUFFER, q ? q.b : null); gl.viewport(0, 0, q ? q.w : outW, q ? q.h : outH); };
  const everywhere = () => { gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLES, 0, 3); };
  function depthPicture(raw, w, h) {                       /* two differences, high bytes first -> 1 / depth, and whether there is an edge */
    const n = w * h, v = new Float32Array(n), row = new Int32Array(w), out = new Float32Array(n * 2), jump = .0008 / (stage.depth.near - stage.depth.far);
    for (let y = 0; y < h; y++) { let a = 0; for (let x = 0; x < w; x++) { const i = y * w + x; a = (a + ((raw[i] << 8) | raw[n + i])) & 0xffff; row[x] = (row[x] + a) & 0xffff; v[i] = row[x] / 65535; } }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x, q = v[i]; const m = Math.max(x ? Math.abs(q - v[i - 1]) : 0, x < w - 1 ? Math.abs(q - v[i + 1]) : 0, y ? Math.abs(q - v[i - w]) : 0, y < h - 1 ? Math.abs(q - v[i + w]) : 0); out[i * 2] = q; out[i * 2 + 1] = m > jump ? 1 : 0; }
    const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, w, h, 0, gl.RG, gl.FLOAT, out); filtering(gl.TEXTURE_2D, gl.LINEAR, gl.LINEAR); return t;
  }
  function sizes(w, h) {
    if (wide === w && high === h) return; wide = w; high = h; for (const key in buffers) { drop(buffers[key]); delete buffers[key]; }
    buffers.light = buffer(w, h, { depth: true }); buffers.actors = buffer(w, h, { mips: true }); let a = Math.round(w / 4), b = Math.round(h / 4);
    for (let i = 0; i < 4; i++) { buffers['glow' + i] = buffer(a, b); buffers['back' + i] = buffer(a, b); a = Math.max(4, Math.round(a / 2)); b = Math.max(4, Math.round(b / 2)); }
  }
  function instanced(attributes, floats) {
    const array = gl.createVertexArray(), b = gl.createBuffer(); gl.bindVertexArray(array); gl.bindBuffer(gl.ARRAY_BUFFER, b);
    for (let i = 0; i < attributes; i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, floats * 4, i * 16); gl.vertexAttribDivisor(i, 1); } return [array, b];
  }

  /* ---------------------------------------------------------------- start */
  function start(target, data) {
    canvas = target; stage = data.stage; art = data.art; board = data.board;
    gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, stencil: false, powerPreference: 'high-performance' }); if (!gl) throw new Error('WebGL2');
    if (!gl.getExtension('EXT_color_buffer_float') && !gl.getExtension('EXT_color_buffer_half_float')) throw new Error('WebGL2 colour buffers'); gl.getExtension('OES_texture_float_linear');
    compile(sources());
    const P = data.pictures;
    for (const key of ['ground_light', 'ground_colour', 'ground_slope', 'ground_share', 'things_light', 'things_colour', 'things_slope', 'things_cover', 'things_share', 'mirror', 'air']) if (P[key]) textures[key] = picture(P[key]);
    for (const key of ['near_light', 'near_cover']) if (P[key]) textures[key] = picture(P[key], { mips: true });
    textures.none = picture(new ImageData(1, 1)); textures.figures = picture(P.figures, { srgb: true, premultiplied: true }); textures.maps = picture(P.figures_maps); textures.effects = P.effects ? picture(P.effects, { srgb: true, premultiplied: true }) : textures.none;
    textures.depth = depthPicture(data.depth, ...stage.depth.size);
    const L = stage.light; textures.places = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, textures.places); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA16F, L.columns, L.lamps.length * 3 * L.lanes[2] * L.rows, 0, gl.RGBA, gl.HALF_FLOAT, new Uint16Array(data.light)); filtering(gl.TEXTURE_2D, gl.LINEAR, gl.LINEAR);
    empty = gl.createVertexArray(); [drawn, drawnBuffer] = instanced(9, FLOATS); gl.bufferData(gl.ARRAY_BUFFER, instances.byteLength, gl.DYNAMIC_DRAW);
    const middle = L.lanes[0] + L.lanes[1] * (L.lanes[2] - 1) / 2, list = stage.things.slice().sort((a, b) => b.y - a.y);
    const array = some => { const [a] = instanced(3, 12); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(some.flatMap(t => [...t.box, t.y, t.foot, t.lean, t.top, ...t.at, { root: 1, hang: 2 }[t.wind] || 0, 1.7 * list.indexOf(t)])), gl.STATIC_DRAW); return { a, n: some.length }; };
    behind = array(list.filter(t => t.y > middle)); inFront = array(list.filter(t => t.y <= middle));                 /* figures walk between them */
    const t = textures.shapes = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D_ARRAY, t); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, 10, gl.R8, SHAPE[0], SHAPE[1], MAX_SHADOWS); filtering(gl.TEXTURE_2D_ARRAY, gl.LINEAR_MIPMAP_LINEAR, gl.LINEAR); textures.shapeBuffer = gl.createFramebuffer();
    textures.board = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, textures.board); gl.texStorage2D(gl.TEXTURE_2D, 1, gl.RGBA8, 480, 270); filtering(gl.TEXTURE_2D, gl.LINEAR, gl.LINEAR);
  }

  /* ---------------------------------------------------------------- one picture */
  const missing = new Set();
  function find(name) { const r = art.at[name]; if (!r && !missing.has(name)) { missing.add(name); console.error('no drawing', name); } return r; }
  const LIGHT = { own_light: .1, rim: [1, 1, 1], glow_power: 0 }, owners = new Map();
  const owner = name => { if (!name) return 0; if (!owners.has(name)) owners.set(name, owners.size + 1); return owners.get(name); };
  /* one drawing: {picture, x, y, z} and what differs from plain: flip, turn, scale, fade, tint, flash (0..1), burn (1 = whole), glow (times its own), power, cover, who;
     or a spark: {spark: linear colour, size, power, soft} */
  function fill(list) {
    let n = 0;
    for (const s of list) {
      if (n >= MAX_DRAWN) break; const at = n * FLOATS, fade = s.fade ?? 1, tint = s.tint || [1, 1, 1];
      if (s.spark) { const r = s.size || 1.4; instances.set([s.x, s.y, s.z, s.cells || 32, 0, 0, r, r, r / 2, r / 2, 1, 0, 0, 0, 0, fade, 0, 0, 0, 0, ...s.spark, 1, s.soft ? 3 : 2, s.power ?? 1, 1, 1, 0, 0, 0, 1, 0, 0, 0, 0], at); n++; continue; }
      const r = find(s.picture); if (!r) continue; const set = art.sets[r[7]] || {};
      if (r[0]) instances.set([s.x, s.y, s.z, set.cells || 32, r[1], r[2], r[3], r[4], r[5], r[6], s.flip ? -1 : 1, s.turn || 0, 0, 0, 0, fade, 0, 0, 0, 0, ...tint, 1, 1, (set.power || 3) * (s.power ?? 1), s.scale || 1, 1, 0, 0, 0, s.cover ?? 1, 0, 0, 0, 0], at);
      else { const k = { ...LIGHT, ...set.light }; instances.set([s.x, s.y, s.z, set.cells || 32, r[1], r[2], r[3], r[4], r[5], r[6], s.flip ? -1 : 1, s.turn || 0, s.own ?? k.own_light, s.flash || 0, k.glow_power * (s.glow ?? 1), fade, ...k.rim, 1, ...tint, 1, 0, s.burn ?? 1, s.scale || 1, 1, owner(s.who), k.flicker || 0, 0, 1, 0, 0, 0, 0], at); }
      n++;
    }
    return n;
  }
  function look(at, camera) { const r = camera.pitch * RAD; gl.uniform3f(at.uEye, camera.x, camera.y, camera.z); gl.uniform4f(at.uView, Math.sin(r), Math.cos(r), Math.tan((camera.view || stage.camera.view) / 2 * RAD), wide / high); }
  function lamps(at, count) { gl.uniform1i(at.uLamps, count); gl.uniform1f(at.uAir, .0032 * stage.thin); if (count) { gl.uniform4fv(at.uLampPlace, lampPlace); gl.uniform4fv(at.uLampColour, lampColour); if (at.uLampOwner) gl.uniform2fv(at.uLampOwner, lampOwner); } }
  function shapes(figures) {
    const list = figures.filter(f => f.shadow !== 0 && (f.fade ?? 1) > .3 && find(f.picture)).slice(0, MAX_SHADOWS), feet = new Float32Array(MAX_SHADOWS * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, textures.shapeBuffer); gl.viewport(0, 0, SHAPE[0], SHAPE[1]);
    list.forEach((f, i) => {
      const r = find(f.picture), set = art.sets[r[7]] || {}; feet.set([f.x, f.y, f.z, f.shadow ?? 1], i * 4); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, textures.shapes, 0, i); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
      const at = use('shape', { tFigures: r[0] ? textures.effects : textures.figures }); gl.uniform4f(at.uBox, r[1], r[2], r[3], r[4]); gl.uniform4f(at.uAnchor, r[5], r[6], f.flip ? -1 : 1, 0); gl.uniform1f(at.uCells, (set.cells || 32) / (f.scale || 1)); gl.uniform2f(at.uFigures, ...(r[0] ? art.effects : art.figures)); gl.uniform1f(at.uOn, f.fade ?? 1); gl.bindVertexArray(empty); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    });
    if (list.length) { gl.bindTexture(gl.TEXTURE_2D_ARRAY, textures.shapes); gl.generateMipmap(gl.TEXTURE_2D_ARRAY); } return [list.length, feet];
  }
  /* scene = {time, camera: {x, y, z, pitch}, levels: {key: 1, candles: .8}, lamps: [{x, y, z, colour, watts, size, shadow, of, own}] (own: how much of it falls on the one it belongs to), drawn: [see fill], figures: [those that throw a shadow],
     breeze, gusts: [{x, y, power, time}], near, exposure, edge: [r, g, b, a], stir, board: 0..1, boardShake} */
  function draw(scene, only) {
    const w = Math.min(outW, [854, 1280, 1920][quality]); sizes(w, Math.round(w * 9 / 16));
    const chosen = (scene.lamps || []).filter(l => l.watts > 1.5).sort((a, b) => b.watts - a.watts).slice(0, MAX_LAMPS), count = chosen.length;
    chosen.forEach((l, i) => { lampPlace.set([l.x, l.y, l.z, l.size || .15], i * 4); lampColour.set([l.colour[0] * l.watts, l.colour[1] * l.watts, l.colour[2] * l.watts, i < 4 && l.shadow !== false ? 1 : 0], i * 4); lampOwner.set([owner(l.of), l.own ?? 1], i * 2); });
    const levels = stage.parts.map(name => scene.levels?.[name] ?? 1), places = new Float32Array(Math.max(1, stage.parts.length) * 4);
    stage.parts.forEach((name, i) => { const lamp = name === 'key' ? stage.key : name === 'sky' ? stage.sky : stage.lamps.find(l => l.name === name); if (lamp && lamp.at) places.set([...lamp.at, lamp.size], i * 4); });
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.depthMask(false); const [shaped, feet] = shapes(scene.figures || []);
    const shadowed = at => { gl.uniform1i(at.uShapes, shaped); gl.uniform4fv(at.uFoot, feet); if (at.uLevel) gl.uniform1fv(at.uLevel, levels.length ? levels : [1]); if (at.uPart) gl.uniform4fv(at.uPart, places); };
    /* figures and effects into their own picture */
    const n = fill(scene.drawn); into(buffers.actors); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    let at = use('actor', { tFigures: textures.figures, tMaps: textures.maps, tEffects: textures.effects, tPlaces: textures.places, tFog: textures.air || textures.none }); look(at, scene.camera); lamps(at, count);
    gl.uniform2f(at.uRes, wide, high); gl.uniform2f(at.uFigures, ...art.figures); gl.uniform2f(at.uEffects, ...(art.effects || [1, 1])); gl.uniform1f(at.uTime, scene.time); gl.uniform1f(at.uThin, stage.thin); gl.uniform1f(at.uFog, textures.air ? 1 : 0); gl.uniform1fv(at.uLight, stage.light.lamps.map(name => name === 'others' ? 1 : levels[stage.parts.indexOf(name)]));
    gl.bindVertexArray(drawn); gl.bindBuffer(gl.ARRAY_BUFFER, drawnBuffer); gl.bufferSubData(gl.ARRAY_BUFFER, 0, instances, 0, n * FLOATS); if (n) gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); gl.disable(gl.BLEND);
    if (stage.mirror) { gl.bindTexture(gl.TEXTURE_2D, buffers.actors.t); gl.generateMipmap(gl.TEXTURE_2D); }
    /* the ground, then what stands on it, the farthest first */
    into(buffers.light); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.ALWAYS); gl.depthMask(true);
    at = use('ground', { tLight: textures.ground_light, tColour: textures.ground_colour, tSlope: textures.ground_slope, tShare: textures.ground_share || textures.none, tDepth: textures.depth, tMirror: textures.mirror || textures.none, tActors: buffers.actors.t, tShapes: textures.shapes });
    look(at, scene.camera); lamps(at, count); shadowed(at); gl.uniform1i(at.uSteps, quality ? 56 : 28); gl.uniform1i(at.uFine, quality); gl.uniform1i(at.uProbe, only === 'edge' ? 1 : 0); gl.uniform1f(at.uTime, scene.time); gl.uniform1f(at.uWet, stage.wet > .1 ? 1 : 0); gl.uniform1f(at.uMirror, stage.mirror); gl.uniform1f(at.uStir, scene.stir || 0); everywhere(); if (only === 'edge') return;
    gl.depthFunc(gl.LEQUAL); gl.depthMask(false); gl.enable(gl.BLEND);
    const things = some => {
      if (!some.n) return; const at = use('thing', { tLight: textures.things_light, tColour: textures.things_colour, tSlope: textures.things_slope, tCover: textures.things_cover, tShare: textures.things_share || textures.none, tShapes: textures.shapes }); look(at, scene.camera); lamps(at, count); shadowed(at);
      gl.uniform1i(at.uFine, quality); gl.uniform1f(at.uTime, scene.time); gl.uniform1f(at.uBreeze, scene.breeze ?? 1); const gusts = new Float32Array(16); (scene.gusts || []).slice(-4).forEach((b, i) => gusts.set([b.x, b.y, b.power, b.time], i * 4)); gl.uniform4fv(at.uGust, gusts);
      gl.bindVertexArray(some.a); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, some.n);
    };
    things(behind); gl.disable(gl.DEPTH_TEST); if (only !== 'stage') { use('copy', { tActors: buffers.actors.t }); everywhere(); } gl.enable(gl.DEPTH_TEST); things(inFront); gl.disable(gl.DEPTH_TEST);
    if (stage.near !== null && (scene.near ?? 1) > 0) { at = use('near', { tLight: textures.near_light, tCover: textures.near_cover }); look(at, scene.camera); gl.uniform1f(at.uFade, scene.near ?? 1); gl.uniform1f(at.uTime, scene.time); gl.uniform1f(at.uBreeze, scene.breeze ?? 1); gl.uniform1f(at.uAt, stage.near); everywhere(); }
    gl.disable(gl.BLEND);
    /* glow */
    const exposure = stage.look.exposure * (scene.exposure ?? 1); into(buffers.glow0); at = use('bright', { tFrom: buffers.light.t }); gl.uniform2f(at.uPixel, 1 / wide, 1 / high); gl.uniform1f(at.uExposure, exposure); everywhere();
    for (let i = 1; i < 4; i++) { const from = buffers['glow' + (i - 1)]; into(buffers['glow' + i]); at = use('half', { tFrom: from.t }); gl.uniform2f(at.uPixel, 1 / from.w, 1 / from.h); everywhere(); }
    [1.2, 3.5 / 2, 9 / 4, 24 / 8].forEach((size, i) => { const a = buffers['glow' + i], b = buffers['back' + i]; into(b); at = use('blur', { tFrom: a.t }); gl.uniform1f(at.uSize, Math.max(.6, size * high / 1080)); gl.uniform2f(at.uWay, 1 / a.w, 0); everywhere(); into(a); use('blur', { tFrom: b.t }); gl.uniform2f(at.uWay, 0, 1 / a.h); everywhere(); });
    /* colour and the boards */
    if (board && scene.board !== 0) { gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, textures.board); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true); gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, gl.RGBA, gl.UNSIGNED_BYTE, board); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); }
    into(null); at = use('colour', { tFrom: buffers.light.t, tGlow0: buffers.glow0.t, tGlow1: buffers.glow1.t, tGlow2: buffers.glow2.t, tGlow3: buffers.glow3.t, tBoard: textures.board }); gl.uniform2f(at.uGlow3, buffers.glow3.w, buffers.glow3.h); gl.uniform1f(at.uTime, scene.time); gl.uniform1f(at.uBoard, board ? scene.board ?? 1 : 0); gl.uniform1f(at.uExposure, exposure); gl.uniform4f(at.uEdge, ...(scene.edge || [0, 0, 0, 0])); gl.uniform2f(at.uBoardShake, ...(scene.boardShake || [0, 0])); everywhere();
  }
  return {
    start, draw, missing, size(w, h) { outW = canvas.width = w; outH = canvas.height = h; }, wait() { gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4)); },          /* until the picture is really drawn */
    /* how much of the picture (0..1) a camera shows that is not on the plates: the resting camera never saw it */
    edge(camera) { draw({ time: 0, camera, drawn: [], figures: [], lamps: [] }, 'edge'); const q = buffers.light, a = new Float32Array(q.w * q.h * 4); gl.readPixels(0, 0, q.w, q.h, gl.RGBA, gl.FLOAT, a); let n = 0; for (let i = 0; i < a.length; i += 4) n += a[i]; return n / (q.w * q.h); },
    pixels() { const a = new Uint8Array(outW * outH * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, outW, outH, gl.RGBA, gl.UNSIGNED_BYTE, a); return a; },
    light(which = 'light') { const q = buffers[which], a = new Float32Array(q.w * q.h * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, q.b); gl.readPixels(0, 0, q.w, q.h, gl.RGBA, gl.FLOAT, a); return { w: q.w, h: q.h, a }; },
    get gl() { return gl; }, get quality() { return quality; }, set quality(q) { quality = q; }, get stage() { return stage; }, get art() { return art; },
  };
})();
