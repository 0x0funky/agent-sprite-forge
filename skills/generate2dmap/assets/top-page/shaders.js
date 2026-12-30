'use strict';
/* The programs of the picture. Everything up to the last one works on whole cells: one pixel of a target = one cell of the map, row 0 = the top.
   A cell lies at (x, y) on the ground and z above it and is seen in row y - z. White light of power 1 shows flat ground exactly as it is painted. */
const Shaders = (() => {
  const head = `#version 300 es
precision highp float; precision highp int; precision highp sampler2D;
`;
  const wind = `
uniform sampler2D noise; uniform float time; uniform vec3 wind;                                                    /* wind: strength, speed, way (1 = to the right, -1 = to the left) */
/* gusts wander over the land with the wind; what stands in one leans, the rest only breathes */
float gust(vec2 p) { float t = time * wind.y, a = texture(noise, p / 512. - vec2(t * .15 * wind.z, t * .02)).r, b = texture(noise, p / 190. - vec2(t * .40 * wind.z, t * .05)).g; return smoothstep(.40, .92, a * .74 + b * .32) * wind.x; }
float sway(vec2 p, float seed, float g) { return g * .88 * wind.z + sin(time * wind.y * (1.5 + seed * .9) - wind.z * p.x * .043 + p.y * .021 + seed * 6.283) * (.12 * wind.x + .20 * g); }
`;
  const full = head + `void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0., 1.); }`;

  /* ---- things: one quad each, bent row by row and leaf clump by leaf clump from the still drawing.
     kind: 0 still, 1 tree, 2 tuft, 3 cloth, 4 hanging, 5 bush, 6 flat, 7 floating, 8 boat, 9 wheel, 10 a few flying cells */
  const thingV = head + wind + `
layout(location = 0) in vec4 i0; layout(location = 1) in vec4 i1; layout(location = 2) in vec4 i2; layout(location = 3) in vec4 i3; layout(location = 4) in vec4 i4; layout(location = 6) in vec4 i6;
uniform vec2 size; uniform ivec2 cam; uniform float mirror; uniform vec4 steps[24]; uniform int stepn;
flat out ivec4 base; flat out ivec4 rect; flat out ivec4 how; flat out vec4 move; flat out vec4 tint; flat out vec4 press;
void main() {
  int kind = int(i2.z + .5); float g = gust(i0.xy), lean = kind == 9 ? 0. : i3.x * sway(i0.xy, i3.z, g), low = 0.; vec2 at = floor(i0.xy + .5);
  if (kind == 2) for (int k = 0; k < stepn; k++) { vec2 d = (i0.xy - steps[k].xy) * vec2(1., 1.7); float r = length(d), f = max(0., 1. - r / 17.); if (f > 0.) { lean += (d.x < 0. ? -1. : 1.) * f * steps[k].z * 11.; low = max(low, f * steps[k].w); } }
  float limit = i1.w * .85; lean = clamp(lean, -limit, limit); int flip = i0.z < 0. ? -1 : 1, foot = int(i2.y + .5);
  base = ivec4(ivec2(at), flip, int(floor(i0.w + .5))); rect = ivec4(i1 + .5); how = ivec4(int(floor(i2.x)), foot, kind, int(i2.w + .5)); move = vec4(lean, i3.y, i3.z, g); tint = i4; press = vec4(low, i3.w, i6.z, i6.w);
  vec2 more = vec2(ceil(abs(lean)) + 3., 3.) + (kind == 9 ? max(vec2(0.), (i1.wz - i1.zw) * .5) + 8. : vec2(0.)), a = vec2(-more.x - 1., -more.y), b = vec2(i1.z + more.x + 1., i1.w + more.y), p = mix(a, b, vec2(gl_VertexID & 1, gl_VertexID >> 1));
  float x = at.x + (flip > 0 ? p.x - float(how.x) : float(how.x) + 1. - p.x), up = i1.w - i2.y - p.y, y = mirror > 0. ? at.y + up + 3. + i0.w : at.y - up - i0.w;
  float back = kind == 6 || kind == 7 ? i1.w - 2. : 0., d = clamp((i0.y - back - float(cam.y) + 90. + i3.z * .02) / (size.y + 460.), .003, .997);
  gl_Position = vec4((vec2(x, y) - vec2(cam)) / size * 2. - 1., 1. - 2. * d, 1.);
}`;
  const thingF = head + wind + `
uniform sampler2D atlas, slopes, moves, cover; uniform ivec2 cam; uniform float mirror, ghost, bright;
flat in ivec4 base; flat in ivec4 rect; flat in ivec4 how; flat in vec4 move; flat in vec4 tint; flat in vec4 press;                  /* press: trodden down, extra, not yet grown, its own light out */
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
bool inside(ivec2 q) { return q.x >= 0 && q.y >= 0 && q.x < rect.z && q.y < rect.w; }
/* how far the leaf clump with this phase has moved, in whole cells */
ivec2 nod(float ph) { float s = ph * 6.283, t = time * wind.y; vec2 m = vec2(float(base.z) * (sin(t * (1.5 + ph * 1.4) + s * 5.) * (.42 * wind.x + .62 * move.w) + move.w * .55 * wind.z), sin(t * (1.2 + ph) + s * 9.) * (.30 * wind.x + .42 * move.w)) * move.y; return ivec2(clamp(round(m), vec2(-2., -1.), vec2(2., 1.))); }
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy) + cam; int hf = rect.w - how.y, kind = how.z; ivec2 p = ivec2(base.z > 0 ? cell.x - base.x + how.x : base.x + how.x - cell.x, mirror > 0. ? hf - 1 - (cell.y - base.y - 3 - base.w) : cell.y - base.y + base.w + hf), q = p; int up = hf - p.y; float shine = 1., leaf = 0.; bool dark = false;
  if (mirror > 0. && up < 1) discard;
  float tall = float(max(hf, 1)), t = time * wind.y;
  if (kind == 1 || kind == 5) {
    q.x -= base.z * int(round(move.x * pow(clamp(float(up) / tall, 0., 1.), 1.6))); int best = -1; ivec2 found = q; float top = 0.; vec4 own = inside(q) ? texelFetch(moves, rect.xy + q, 0) : vec4(0.);
    for (int dy = -1; dy <= 1; dy++) for (int dx = -2; dx <= 2; dx++) { ivec2 c = ivec2(dx, dy), s = q - c; if (!inside(s)) continue; vec4 m = texelFetch(moves, rect.xy + s, 0); if (m.r > .5 && m.g > top && nod(m.g) == c) { top = m.g; found = s; best = 1; } }
    if (best > 0) { q = found; leaf = 1.; shine *= 1. + .10 * (move.w - .3 * wind.x) + .05 * wind.x * sin(t * 1.3 + top * 40.); } else if (own.r > .5) { if (own.b < .5) discard; dark = true; leaf = 1.; } else leaf = own.b * .5;
  } else if (kind == 2) {
    if (press.z > .98) discard; float low = (1. - press.x * .5 - min(.34, move.x * move.x / (tall * tall) * .55)) * (1. - press.z), src = float(up) / low, k = clamp(src / tall, 0., 1.);
    if (up > 0) { q.y = hf - int(ceil(src - .001)); q.x -= base.z * int(round(move.x * pow(k, 1.5))); } shine *= (move.y > .5 ? mix(.56, .96, smoothstep(.05, .9, k)) : 1.) * (1. + .20 * (move.w - .35 * wind.x) * k); leaf = 1.;
  } else if (kind == 3) {
    float k = clamp(float(p.y) / float(rect.w), 0., 1.), a = t * 4.6 - k * 4.2 + move.z * 6.283 - float(p.x) * .05; q.x -= base.z * int(round((sin(a) * .42 + move.w * 1.1 * wind.z) * press.y * (.3 * wind.x + .7 * move.w) * k * k * 1.2)); q.y += int(round(k * k * move.w * 2.4 + sin(a * .5) * k * .5 * wind.x)); shine *= 1. + .16 * cos(a) * k * (.4 * wind.x + .6 * move.w);
  } else if (kind == 4) { q.x -= base.z * int(round(sin(t * 1.7 + move.z * 6.) * float(p.y) / float(rect.w) * (.5 * wind.x + 1.4 * move.w))); }
  else if (kind == 7) q.y -= int(round(sin(time * 1.1 + move.z * 6. + float(p.x) * .12) * .6));
  else if (kind == 8) q.y -= int(round(sin(time * 1.25 + move.z * 6.) * 1.1 + sin(time * .8 + float(p.x) * .035) * .6));
  else if (kind == 9) {                                                                                           /* a wheel, the sails of a mill: turned about its middle, step by step; bend = how fast */
    float a = floor(time * 9. * press.y) * .0654498; vec2 v = vec2(p) + .5 - vec2(float(how.x) + .5, float(hf) + .5); mat2 r = mat2(cos(a), -sin(a), sin(a), cos(a)); q = ivec2(floor(r * v + vec2(float(how.x) + .5, float(hf) + .5))); if (!inside(q)) discard; vec4 c = texelFetch(atlas, rect.xy + q, 0); if (c.a < .5) discard; vec2 n = (transpose(r) * ((texelFetch(slopes, rect.xy + q, 0).xy * 255. - 128.) / 127.) * 127. + 128.) / 255.; o0 = vec4(c.rgb, mirror > 0. ? 1. : 0.); o1 = vec4(n, float(clamp(up + base.w, 0, 255)) / 255., float(how.w) / 255.); return; }
  else if (kind == 10) {                                                                                          /* a few cells flying in the air: the drawing is a number */
    if (!inside(p)) discard; int bit = p.y * rect.z + p.x; if (((int(press.z + .5) >> bit) & 1) == 0) discard; o0 = vec4(tint.rgb, press.y); o1 = vec4(.5, .5, clamp(float(base.w), 0., 255.) / 255., float(how.w) / 255.); return; }
  if (!inside(q)) discard; vec4 c = texelFetch(atlas, rect.xy + q, 0); if (c.a < .5) discard; vec4 n = texelFetch(slopes, rect.xy + q, 0); if (base.z < 0) n.x = 1.0039 - n.x;
  if (press.w > 0. && n.z > 0.) { c.rgb = mix(c.rgb, vec3(dot(c.rgb, vec3(.30, .52, .18))) * .72, .82 * press.w * smoothstep(0., .4, n.z)); n.z *= 1. - press.w; }
  c.rgb *= dark ? shine * .84 : shine; c.rgb = mix(c.rgb, tint.rgb, tint.a);
  if (ghost > 0.) { if ((int(texelFetch(cover, ivec2(gl_FragCoord.xy), 0).a * 255. + .5) & 127) < 8) discard; o0 = vec4(mix(c.rgb, vec3(1.), .08) * bright, ghost); return; }
  float z = kind == 6 || kind == 7 ? 0. : kind == 8 ? 3. : float(clamp(up + base.w, 0, 255)); o0 = vec4(c.rgb, mirror > 0. ? 1. : n.z); o1 = vec4(n.xy, z / 255., (float(how.w) + (leaf > .4 ? 128. : 0.)) / 255.);
}`;

  /* ---- the shadow every thing throws on the ground: how high the thing is that shades a place, and which one */
  const shadeV = head + wind + `
layout(location = 0) in vec4 i0; layout(location = 1) in vec4 i1; layout(location = 2) in vec4 i2; layout(location = 3) in vec4 i3; layout(location = 5) in vec4 i5; layout(location = 6) in vec4 i6;
uniform vec2 size, slope; uniform ivec2 cam; flat out ivec4 rect; flat out ivec4 at; flat out vec4 move;
void main() {
  if (int(i2.z + .5) == 9) { rect = ivec4(i1 + .5); at = ivec4(ivec2(floor(i0.xy + .5)), int(i2.w + .5), 2); move = vec4(i2.x, i1.w - i2.y, i0.w, i3.w); float r = max(i1.z, i1.w) * .5 + 2., lo = max(0., i0.w - r), hi = i0.w + r, y0 = i0.y + min(lo * slope.y, hi * slope.y), y1 = i0.y + max(lo * slope.y, hi * slope.y); vec2 a = vec2(i0.x - r + min(lo * slope.x, hi * slope.x), y0), b = vec2(i0.x + r + max(lo * slope.x, hi * slope.x), y1); gl_Position = i5.z < 1. ? vec4(2., 2., 2., 1.) : vec4((mix(a, b, vec2(gl_VertexID & 1, gl_VertexID >> 1)) - vec2(cam)) / size * 2. - 1., 0., 1.); return; }
  int kind = int(i2.z + .5); float g = gust(i0.xy); ivec2 b = ivec2(floor(i0.xy + .5)) + ivec2(floor(i6.xy + .5)); rect = ivec4(i5 + .5); at = ivec4(b, int(i2.w + .5), kind == 1 || kind == 5 ? 1 : 0); move = vec4(i3.x * sway(i0.xy, i3.z, g), i0.w, 0., 0.); float m = ceil(abs(move.x)) + 1.;
  vec2 p = mix(vec2(b) + vec2(-m, 0.), vec2(b) + i5.zw + vec2(m, 0.), vec2(gl_VertexID & 1, gl_VertexID >> 1)); gl_Position = i5.z < 2. ? vec4(2., 2., 2., 1.) : vec4((p - vec2(cam)) / size * 2. - 1., 0., 1.);
}`;
  const shadeF = head + `
uniform sampler2D stamps, atlas; uniform float time; uniform vec2 slope; uniform ivec2 cam; flat in ivec4 rect; flat in ivec4 at; flat in vec4 move; out vec4 o;
void main() { ivec2 p = ivec2(gl_FragCoord.xy) + cam - at.xy;
  if (at.w == 2) { float z = (float(p.y) + .5) / slope.y, a = floor(time * 9. * move.w) * .0654498; vec2 v = vec2(float(p.x) + .5 - z * slope.x, move.z - z), m = vec2(move.x + .5, move.y + .5); ivec2 q = ivec2(floor(mat2(cos(a), -sin(a), sin(a), cos(a)) * v + m)); if (z < 0. || q.x < 0 || q.y < 0 || q.x >= rect.z || q.y >= rect.w || texelFetch(atlas, rect.xy + q, 0).a < .5) discard; z = clamp(z, 1., 250.) / 255.; o = vec4(z, float(at.z) / 255., 0., 1.); gl_FragDepth = z; return; }
  float k = float(p.y) / float(rect.w); p.x -= int(round(move.x * k * k)); if (p.x < 0 || p.y < 0 || p.x >= rect.z || p.y >= rect.w) discard; float z = texelFetch(stamps, rect.xy + p, 0).r; if (z == 0.) discard; z = min(1., z + move.y / 255.); o = vec4(z, float(at.z) / 255., float(at.w), 1.); gl_FragDepth = z; }`;

  /* ---- the ground: painted, its tufts bent in the wind; the liquid in place of the painted blue */
  const groundF = head + wind + `
uniform sampler2D ground, groundN, groundK, flow, water, mirrored; uniform ivec2 cam, land; uniform vec3 deep[6], thin[6], drop[6], foam, tint; uniform float glint, shines, speed, mirrors, waves; uniform int smoothWater;
layout(location = 0) out vec4 o0; layout(location = 1) out vec4 o1;
ivec2 in_(ivec2 q) { return clamp(q, ivec2(0), land - 1); }
float level(vec2 p, bool fall) { ivec2 q = ivec2(floor(p)) & 255; vec2 v = texelFetch(water, q, 0).rg; return floor((fall ? v.g : v.r) * 255. / 40. + .5); }
/* Interpolate the painted levels across the repeat seam, still shading one logical cell at a time. */
float surfaceAt(vec2 p) {
  vec2 a = floor(p), u = fract(p);
  return mix(mix(level(a, false), level(a + vec2(1, 0), false), u.x),
             mix(level(a + vec2(0, 1), false), level(a + vec2(1, 1), false), u.x), u.y);
}
float rippleLevel(vec2 w, vec2 flowDir, float distanceToBank, float t) {
  /* Slow near banks and rocks. Use the map's flow vector, including its magnitude for still water. */
  float speedHere = mix(2., 6., smoothstep(0., 24., distanceToBank));
  const float rate = .17;
  float phase = t * rate + .12 * sin(dot(w, vec2(.038, .017)));
  float a = fract(phase), b = fract(phase + .5);
  vec2 scale = vec2(1.12, 1.45), delta = flowDir * speedHere * scale / rate;
  vec2 uv = w * scale + vec2(1.5 * sin(w.y * .17 + t * .95), .65 * sin(w.x * .083 + t * 1.35));
  /* Each sample has zero weight and zero weight derivative when its coordinates wrap. */
  float la = surfaceAt(uv - delta * (a - .5)), lb = surfaceAt(uv - delta * (b - .5) + vec2(97., 41.));
  float ripple = mix(lb, la, .5 - .5 * cos(6.2831853 * a));
  return clamp(.58 + .72 * ripple + .4 * smoothstep(3.3, 4.8, ripple), 0., 5.);
}
void main() {
  ivec2 cell = ivec2(gl_FragCoord.xy) + cam, p = in_(cell); vec4 k = texelFetch(groundK, p, 0); int code = int(k.r * 255. + .5); vec2 w = vec2(cell);
  if ((code & 32) == 0) {
    float g = gust(w); vec4 own = texelFetch(groundN, p, 0); ivec2 from = p; float top = 0.; bool found = false;
    for (int dy = 0; dy <= 1; dy++) for (int dx = -2; dx <= 2; dx++) {
      ivec2 d = ivec2(dx, dy), q = in_(p - d); vec4 n = texelFetch(groundN, q, 0); if (n.z < .12) continue; float ph = texelFetch(groundK, q, 0).g; if (ph < .003) continue; float s = clamp(sway(w, ph, g) * 2.5, -2.4, 2.4) * n.z; ivec2 m = ivec2(int(round(s)), int(round(abs(s) * .34 * n.z))); if (m == d && n.z >= top) { top = n.z; from = q; found = true; } }
    vec3 c = texelFetch(ground, from, 0).rgb; vec4 n = texelFetch(groundN, from, 0); if (!found && own.z > .12) c *= .78; if ((code & 16) != 0) c *= 1. + .17 * (g - .36 * wind.x);
    o0 = vec4(c, 0.); o1 = vec4(n.xy, 0., 0.); return;
  }
  /* the liquid: two layers of the painted pattern drift with the flow */
  bool fall = (code & 1) == 1; float t = time * speed, far = k.b * 255. / 4.; vec4 f4 = texture(flow, (w + .5) / vec2(land)); vec2 f = (f4.xy * 255. - 128.) / 100.; float up = f4.z * 255., l; vec3 c; float shine = 0.;
  if (fall) { float a = level(vec2(w.x, w.y - floor(t * 92.)), true), b = level(vec2(w.x * 1. + 71., w.y * .8 - floor(t * 61.)), true); l = max(a, b - 1.); float spray = texture(noise, vec2(w.x / 60. + t * .35, w.y / 60. + t * .8)).b; l = min(5., l + floor(k.g * 3.6 * (.45 + .8 * spray))); c = drop[int(max(l, 0.))]; c *= .80 + .20 * smoothstep(0., 5., min(far, 6.)); float lip = up - 1.5 - 3. * texelFetch(noise, ivec2(cell.x, 9) & 255, 0).b; if (lip < 0.) c = mix(thin[3], foam, .35); else if (lip < 2.) c = mix(c, foam, .30); }
  else {
    if (smoothWater != 0) l = rippleLevel(w, f, far, t);
    else {
      float a = fract(t * .11), b = fract(t * .11 + .5), q = abs(a * 2. - 1.); vec2 d = f * 150.; float la = level(w - floor(d * a), false), lb = level(w - floor(d * b) + vec2(97., 41.), false), mixd = q + (texelFetch(noise, cell & 255, 0).b - .5) * .35; l = mixd < .5 ? la : lb;
    }
    float bottom = smoothstep(2., 20., far + (texture(noise, w / 90.).g - .5) * 9.); bottom = floor(bottom * 5. + .5) / 5.;
    int i = int(l); c = mix(thin[i], deep[i], bottom);
    int wob = int(round((sin(w.y * .62 + t * 3.1) * 1.1 + sin(w.y * .23 - t * 2.2) * .9) * waves)); ivec2 at = ivec2(gl_FragCoord.xy) + ivec2(wob, 0); vec4 r = texelFetch(mirrored, clamp(at, ivec2(0), textureSize(mirrored, 0) - 1), 0);
    if (smoothWater != 0) {
      int j = min(i + 1, 5);
      c = mix(c, mix(thin[j], deep[j], bottom), smoothstep(.22, .78, fract(l)));
      if (r.a > .5) c = mix(c, r.rgb * tint, .48 * mirrors * (1. - smoothstep(2.4, 4., l)));
      else {
        float still = surfaceAt(w * .5 + vec2(sin(t * .4) * 3., -t * 1.2));
        c = mix(c, thin[4], (.04 + .035 * still) * mirrors * (1. - smoothstep(1.5, 3., l)));
      }
    } else {
      float still = level(w * .5 + vec2(sin(t * .4) * 3., t * 2.), false);
      if (r.a > .5 && l < 3.5) c = mix(c, r.rgb * tint, .5 * mirrors); else if (l < 2.5) c = mix(c, thin[4], (.05 + .05 * still) * mirrors);
    }
    float edge = far + sin(t * 1.5 + texture(noise, w / 70.).g * 18.) * .9;
    float ring = 4.6 + 1.7 * sin(t * .9 + texture(noise, w / 120. + .3).r * 12.), broken = texture(noise, w / 60. + vec2(t * .012, 0.)).g;
    if (smoothWater != 0) {
      c = mix(c, foam, .58 * (1. - smoothstep(.8, 2.2, edge)));
      c = mix(c, foam, .36 * (1. - smoothstep(.12, .86, abs(far - ring))) * smoothstep(.42, .61, broken));
    } else if (edge < 1.7) c = mix(c, foam, .72);
    else if (abs(far - ring) < .55 && broken > .48) c = mix(c, foam, .46);
    float spray = k.g; if (spray > .04) { float a = texture(noise, vec2(w.x / 74. + sin(t * 1.1) * .05, w.y / 48. - t * .16)).b, b = texture(noise, vec2(w.x / 40. - t * .09, w.y / 30. - t * .22)).b; float v = spray * 1.5 + a * .5 + b * .35 - .62; if (v > .62) c = mix(c, foam, .92); else if (v > .40) c = mix(c, foam, .55); else if (v > .26) c = mix(c, foam, .22); }
    if (smoothWater != 0) shine = glint * .52 * smoothstep(3.65, 4.65, l) * (.55 + .45 * sin(t * 2.1 + w.x * .2 + w.y * .14));
    else if (l > 4.5) { float tw = texelFetch(noise, (cell + ivec2(int(t * 3.) * 37, int(t * 3.) * 61)) & 255, 0).b; if (tw > .62) shine = glint; }
    if (up < 7.5) c *= mix(.56, 1., smoothstep(1.5, 8., up));
  }
  shine = max(shine, shines * (.40 + .12 * l)); o0 = vec4(c, min(shine, 1.)); o1 = vec4(.5, .5, 0., 1. / 255.);
}`;

  /* ---- light: sky and sun (its shadows, clouds, what lies under leaves), lamps (power 1 = the ground right below is as bright as in white daylight), a bright rim on the side of the sun */
  const lightF = head + `
uniform sampler2D g0, g1, shade, noise; uniform ivec2 cam, corner, room; uniform float time, glow, clouds, contrast, roundness, foot; uniform vec3 sun, sky, from, wind; uniform vec2 slope; uniform vec4 lamp[64], lampc[64]; uniform int lamps; out vec4 o;
float covered(vec2 at, float z, int id, out float leafy) { ivec2 s = clamp(ivec2(floor(at + .5)) - corner, ivec2(0), room - 1); vec4 v = texelFetch(shade, s, 0); leafy = v.b; return v.r * 255. > z + 2.5 && int(v.g * 255. + .5) != id ? 1. : 0.; }
float lay(ivec2 q, out float z, out int who) { vec4 v = texelFetch(g1, q, 0); z = v.z * 255.; who = int(v.a * 255. + .5) & 127; return float(q.y) + z; }
void main() {
  ivec2 c = ivec2(gl_FragCoord.xy), last = textureSize(g0, 0) - 1; vec4 a = texelFetch(g0, c, 0), b = texelFetch(g1, c, 0); int code = int(b.a * 255. + .5), id = code & 127; bool leaf = code > 127; vec3 n = vec3((b.xy * 255. - 128.) / 127. * roundness, 0.); n.z = sqrt(max(.05, 1. - dot(n.xy, n.xy))); float z = b.z * 255.; vec3 P = vec3(vec2(c + cam) + vec2(0., z), z); bool wet = id == 1;
  vec2 g = P.xy + slope * z; float s = 0., under = 0., l; float w[5] = float[](.36, .16, .16, .16, .16); vec2 t[5] = vec2[](vec2(0.), vec2(1.4, 0.), vec2(-1.4, 0.), vec2(0., 1.4), vec2(0., -1.4));
  for (int i = 0; i < 5; i++) { s += w[i] * covered(g + t[i], z, id, l); under = max(under, l); }
  float far = time * wind.y * wind.z, cloud = texture(noise, P.xy / 1500. - vec2(far * .010, time * .003)).r * .75 + texture(noise, P.xy / 620. - vec2(far * .017, 0.)).g * .25, veil = smoothstep(.56, .74, cloud) * clouds;
  if (under > .5 && s > 0.) { vec2 S = P.xy + vec2(.45, -.85) * z; float spot = texture(noise, (S - slope * 60.) / vec2(150., 110.) + vec2(sin(time * .55 + S.y * .02), sin(time * .43)) * .006 * wind.x).b * .6 + texture(noise, S / 210. + vec2(0., sin(time * .6) * .004 * wind.x)).g * .4; s *= 1. - smoothstep(.64, .74, spot) * .85; }
  float vis = (1. - s) * (1. - .72 * veil), lit = clamp(dot(n, from) * .75 + .42, 0., 1.35) / (from.z * .75 + .42), open = 1.; int who, side = slope.x < 0. ? -1 : 1; if (id == 2 || id == 7) { lit = max(lit, .80); vis = max(vis, .34); }
  if (z < 1. && !wet) for (int i = 0; i < 6; i++) { int k = i < 3 ? i + 1 : i * 2 - 1; float uz, y = lay(max(c - ivec2(0, k), ivec2(0)), uz, who); if (who != id && uz > .5 && uz < float(k) + 2.) open -= .085 * foot; }
  if (z < 1. && !wet) for (int k = -3; k <= 3; k += 2) { float uz, y = lay(clamp(c + ivec2(k, -1), ivec2(0), last), uz, who); if (who != id && uz > .5 && uz < 3.) open -= .04 * foot; }
  vec3 given = vec3(0.), light = sky * open * (.90 + .16 * n.z - .10 * n.y) / 1.06 + sun * vis * (wet ? 1. : lit); float zl, zu, yl = lay(clamp(c - ivec2(side, 0), ivec2(0), last), zl, who), yu = lay(max(c - ivec2(0, 1), ivec2(0)), zu, who), here = float(c.y) + z; vec3 rim = vec3(0.);
  if (z > 2. && (here - yl > 5. || here - yu > 6.)) rim = sun * vis * (leaf ? .12 : id == 2 ? .40 : .26) * (here - yl > 5. ? 1. : .7);
  for (int i = 0; i < lamps; i++) {
    vec3 d = lamp[i].xyz - P; d.y *= 1.2; float r = length(d) / lamp[i].w; if (r > 1.) continue; float f = 1. - r, below = 1. - min(lamp[i].z / lamp[i].w, .8); f = min(f * f * (1. + 1.4 * f) / (below * below * (1. + 1.4 * below)), 1.7); vec3 e = normalize(vec3(d.x, d.y * .8 - d.z * .55, abs(d.z) * .5 + 16.));
    given += lampc[i].rgb * f * lampc[i].a * (wet ? .55 : clamp(.38 + .75 * dot(n, e), .1, 1.2));
  }
  { float m = max(given.r, max(given.g, given.b)); given *= 1.58 / (1. + .58 * m); } light += given;
  /* up to the painted colour as it is, what is brighter bends gently towards white; only what is light itself, or brighter than white, shines (o.a) */
  vec3 v = a.rgb * light * (1. - .82 * a.a * min(glow, 1.)) + rim + a.rgb * a.a * glow; v = mix(v, v * v * (3. - 2. * min(v, vec3(1.))), contrast); float over = max(v.r, max(v.g, v.b)) - 1.; vec3 low = min(v, a.rgb), room_ = max(1. - low, vec3(.04)); v = low + room_ * (1. - exp(-(v - low) / room_));
  o = vec4(v, clamp(max(a.a * min(glow, 1.) * .9, over), 0., 1.));
}`;

  /* ---- smoke, mist, dust and soft light: round, cell by cell */
  const puffV = head + `
layout(location = 0) in vec4 i0; layout(location = 1) in vec4 i1; layout(location = 2) in vec4 i2; uniform vec2 size; uniform ivec2 cam; out vec2 at; flat out vec4 tone; flat out vec4 kind;
void main() { vec2 q = vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.; at = q * (i0.w + 1.); tone = i1; kind = vec4(i2.xyz, i0.w); gl_Position = vec4((vec2(i0.x, i0.y - i0.z) + at - vec2(cam)) / size * 2. - 1., 1. - 2. * clamp((i0.y - float(cam.y) + 90.) / (size.y + 460.), .003, .997), 1.); }`;
  const puffF = head + `
uniform sampler2D noise; uniform float time, side; in vec2 at; flat in vec4 tone; flat in vec4 kind; out vec4 o;
void main() { float r = length(at) / kind.w; if (kind.x < .5) { float n = texture(noise, floor(at) / 52. + kind.y + vec2(0., time * .02)).b, edge = mix(1.05, .30, kind.z * kind.z) * (.62 + .55 * n); if (r > edge) discard; float lit = (-at.x * .6 * side - at.y * .8) / kind.w + n * .5; vec3 c = tone.rgb * (lit > .42 ? 1.06 : lit > -.05 ? .93 : .78); float a = tone.a * (r > edge - .16 ? .55 : 1.); o = vec4(min(c, vec3(1.)) * a, a); } else { float f = max(0., 1. - r); f = floor(f * f * 9. + .5) / 9.; o = vec4(tone.rgb * f * tone.a, 0.); } }`;

  /* ---- soft light round what shines */
  const blurF = head + `uniform sampler2D t; uniform vec2 dir; uniform float first; out vec4 o; void main() { vec2 s = vec2(textureSize(t, 0)), p = first > 0. ? gl_FragCoord.xy * 2. / s : gl_FragCoord.xy / s; vec3 c = vec3(0.); float w = 0.; for (int i = -5; i <= 5; i++) { float k = exp(-float(i * i) / 11.); vec4 v = texture(t, p + dir * float(i) / s); if (first > 0.) v.rgb *= v.a; c += v.rgb * k; w += k; } o = vec4(c / w, 1.); }`;

  /* ---- the picture on the screen: cells with clean edges at any size; soft light, haze and beams over them; the interface on top */
  const lastF = head + `
uniform sampler2D t, soft, noise, face; uniform vec2 screen, view, shift; uniform float margin, time, air, beams, corners, softness, saturation, fade, side; uniform vec3 haze, tone, black; out vec4 o;
void main() {
  vec2 s = vec2(gl_FragCoord.x, screen.y - gl_FragCoord.y) / screen, p = s * view + margin + shift, size = vec2(textureSize(t, 0)), px = view / screen, f = fract(p - .5), b = floor(p - .5) + .5; f = clamp((f - .5) / px + .5, 0., 1.); vec3 c = texture(t, (b + f) / size).rgb;
  c += texture(soft, p / size).rgb * softness; vec2 e = vec2(side > 0. ? s.x : 1. - s.x, s.y); float a = dot(e - vec2(-.1, -.25), vec2(.80, -.60)), ray = texture(noise, vec2(a * .55 + time * .003, time * .004)).r * .6 + texture(noise, vec2(a * 1.6 - time * .005, .4)).g * .4, down = 1. - smoothstep(.15, 1.15, length(e * vec2(.8, 1.1)));
  c += haze * beams * smoothstep(.52, .92, ray) * down; c = mix(c, haze, air * mix(.35, 1., down)); vec2 q = s - .5; c *= 1. - corners * smoothstep(.22, .78, dot(q, q) * 2.); c = mix(vec3(dot(c, vec3(.3, .55, .15))), c, saturation) * tone; c = mix(c, black, fade); vec2 u = s * view, g = fract(u - .5), h = floor(u - .5) + .5; g = clamp((g - .5) / px + .5, 0., 1.); vec4 w = texture(face, (h + g) / view); o = vec4(w.rgb + c * (1. - w.a), 1.);
}`;
  return { full, thingV, thingF, shadeV, shadeF, groundF, lightF, puffV, puffF, blurF, lastF };
})();
