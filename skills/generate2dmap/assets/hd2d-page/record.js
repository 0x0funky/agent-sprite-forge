'use strict';
/* What a page without a window hands over for a film: its pictures and its sound. */
const Record = (() => {
  let strip = null;
  /* the picture as a film keeps it (NV12, bt709, from the top): brightness for every pixel, colour for every four of them. A third of the bytes. */
  function picture(gl, w, h) {
    if (!strip) {
      const shader = (kind, text) => { const s = gl.createShader(kind); gl.shaderSource(s, '#version 300 es\nprecision highp float; precision highp int;\n' + text); gl.compileShader(s); return s; }, p = gl.createProgram();
      gl.attachShader(p, shader(gl.VERTEX_SHADER, 'void main() { gl_Position = vec4(vec2(gl_VertexID & 1, gl_VertexID >> 1) * 4. - 1., 0., 1.); }'));
      gl.attachShader(p, shader(gl.FRAGMENT_SHADER, `uniform sampler2D t; uniform ivec2 s; out vec4 o; const vec3 k = vec3(.2126, .7152, .0722);
vec3 at(int x, int y) { return texelFetch(t, ivec2(x, s.y - 1 - y), 0).rgb; }
float light(int x, int y) { return (16. + 219. * dot(at(x, y), k)) / 255.; }
vec2 tint(int x, int y) { vec3 c = (at(x, y) + at(x + 1, y) + at(x, y + 1) + at(x + 1, y + 1)) * .25; float l = dot(c, k); return (128. + 224. * vec2((c.b - l) / 1.8556, (c.r - l) / 1.5748)) / 255.; }
void main() { ivec2 q = ivec2(gl_FragCoord.xy); int x = q.x * 4; if (q.y < s.y) o = vec4(light(x, q.y), light(x + 1, q.y), light(x + 2, q.y), light(x + 3, q.y)); else { int y = (q.y - s.y) * 2; o = vec4(tint(x, y), tint(x + 2, y)); } }`));
      gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error('film: ' + gl.getProgramInfoLog(p));
      const texture = (wide, high, kind) => { const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texStorage2D(gl.TEXTURE_2D, 1, kind, wide, high); for (const n of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, n, gl.NEAREST); const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0); return [t, f]; };
      gl.activeTexture(gl.TEXTURE0); strip = { p, seen: texture(w, h, gl.RGB8), packed: texture(w / 4, h * 3 / 2, gl.RGBA8), none: gl.createVertexArray(), bytes: new Uint8Array(w * h * 3 / 2) };
    }
    gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, strip.seen[0]); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.copyTexSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 0, 0, w, h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, strip.packed[1]); gl.viewport(0, 0, w / 4, h * 3 / 2); gl.useProgram(strip.p); gl.uniform1i(gl.getUniformLocation(strip.p, 't'), 0); gl.uniform2i(gl.getUniformLocation(strip.p, 's'), w, h); gl.bindVertexArray(strip.none); gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.readPixels(0, 0, w / 4, h * 3 / 2, gl.RGBA, gl.UNSIGNED_BYTE, strip.bytes); return strip.bytes;                /* fetch copies it at once */
  }
  /* what the page's own sound makes of a list of events [step, kind, ...], written into memory: 48000 a second, two channels -> the loudest value */
  async function sound(log, seconds, steps) {
    const R = 48000, ctx = new OfflineAudioContext(2, Math.ceil(seconds * R), R), at = new Map(); await Sound.start(Main.files.sound, Main.files.sounds, ctx);
    for (const [t, ...e] of log) { const q = Math.max(1, Math.round(t / steps * R / 128)) * 128 / R; if (q >= seconds) continue; if (!at.has(q)) at.set(q, []); at.get(q).push(e); }
    for (const [q, events] of at) ctx.suspend(q).then(() => { for (const e of events) Sound.event(e); ctx.resume(); });
    const b = await ctx.startRendering(), l = b.getChannelData(0), r = b.getChannelData(1), out = new Int16Array(2 * l.length); let peak = 0; for (let i = 0; i < l.length; i++) { peak = Math.max(peak, Math.abs(l[i]), Math.abs(r[i])); out[2 * i] = Math.max(-1, Math.min(1, l[i])) * 32767; out[2 * i + 1] = Math.max(-1, Math.min(1, r[i])) * 32767; }
    await fetch('/frame/sound', { method: 'POST', body: out }); return peak;
  }
  return { picture, sound };
})();
