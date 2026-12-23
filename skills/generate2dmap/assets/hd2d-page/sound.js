'use strict';
/* Every sound comes out of one file (hd2d_page.py build puts it together). It starts with a click, so that the first moment is found
   again whatever a decoder puts before it. A sound that is not there is left out: a fight can be played before it has any; for
   bite.3 or step.sand bite and step are taken when there is no such one. */
const Sound = (() => {
  const FRAME = 1 / 30, LOUD = .55; let ctx = null, buffer, at = {}, plan = {}, lead = 0, bus, music, muted = false, ready = false, gains = {}, loops = [], cues = [], title = null, air = [], last = {}, still = 0, played = 0;     /* still: until then nothing brings the music back */
  const missing = new Set();
  async function start(bytes, list, own) {                         /* own: a context that writes into memory, for a film */
    const Context = window.AudioContext || window.webkitAudioContext; if ((!Context && !own) || !bytes) return; ctx = own || new Context({ latencyHint: 'interactive' }); loops = []; cues = []; air = []; gains = {}; title = null; last = {}; still = played = 0; at = list.at; plan = list.plan || {};
    buffer = await new Promise((yes, no) => { const p = ctx.decodeAudioData(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), yes, no); if (p && p.then) p.then(yes, no); });
    const d = buffer.getChannelData(0), n = Math.floor(buffer.sampleRate * .3); let i = 0; while (i < n && Math.abs(d[i]) < .3) i++; lead = i < n ? i / buffer.sampleRate - list.click : 0;
    const soft = ctx.createWaveShaper(), curve = new Float32Array(4097); for (let k = 0; k < curve.length; k++) curve[k] = Math.tanh((k / 2048 - 1) * 4 * 1.05) / Math.tanh(1.05) * .76; soft.curve = curve; soft.oversample = '2x'; bus = ctx.createGain(); bus.gain.value = muted ? 0 : LOUD / 4; bus.connect(soft); soft.connect(ctx.destination); music = ctx.createGain(); music.connect(bus); ready = true;
  }
  function voice(name, to, when, loop) { const q = at[name], s = ctx.createBufferSource(), o = q[0] + lead; s.buffer = buffer; s.connect(to); if (loop) { s.loop = true; s.loopStart = o; s.loopEnd = o + q[1]; s.start(when, o); } else s.start(when, o, q[1]); return s; }
  const gain = (v, to) => { const g = ctx.createGain(); g.gain.value = v; g.connect(to); return g; }, known = name => at[name] ? name : at[name.replace(/\.\w+$/, '')] ? name.replace(/\.\w+$/, '') : null, has = name => { if (at[name]) return true; missing.add(name); return false; }, loud = name => at[name][2] ?? 1;
  const ramp = (p, v, d, t = ctx.currentTime) => { p.cancelScheduledValues(t); p.setValueAtTime(p.value, t); p.linearRampToValueAtTime(v, t + Math.max(.01, d)); }, stop = (q, d) => { if (!q) return; ramp(q.g.gain, 0, d); try { q.s.stop(ctx.currentTime + d + .05); } catch (e) { /* over already */ } };
  function play(asked, v = 1, pan = 0) {
    const t = ctx.currentTime, name = known(asked); if (!name) { missing.add(asked); return; } if (last[name] && t - last[name] < .012) return; last[name] = t; const g = gain(loud(name) * v, bus); let to = g; if (pan && ctx.createStereoPanner) { to = ctx.createStereoPanner(); to.pan.value = Math.max(-1, Math.min(1, pan)); to.connect(g); } const s = voice(name, to, t), much = plan.vary?.[asked] ?? plan.vary?.[name]; if (much) { const v = Math.sin(++played * 78.233) * 43758.5453; s.playbackRate.value = 1 + much * (2 * (v - Math.floor(v)) - 1); }          /* never twice quite the same */
    const duck = plan.duck?.[asked] || plan.duck?.[name]; if (duck && t >= still) { music.gain.cancelScheduledValues(t); music.gain.setValueAtTime(duck[0], t); music.gain.linearRampToValueAtTime(1, t + duck[1]); }
  }
  const track = name => 'music.' + name;                              /* music.menu, music.fight ... run side by side and only one is heard; music.title, music.intro, music.finish, music.lose stand alone; air.* (wind, water) is always there */
  function event(e) {
    if (!ready) return; const t = ctx.currentTime, [kind, a, b, c] = e;
    if (kind === 'sound') play(a, b, c);
    else if (kind === 'title') { for (const l of loops) stop(l, .3); loops = []; gains = {}; if (!air.length) air = Object.keys(at).filter(n => n.startsWith('air.')).map(n => voice(n, gain(loud(n), bus), t, true)); if (has(track('title'))) { const g = gain(loud(track('title')), music); title = { g, s: voice(track('title'), g, t, true) }; } }
    else if (kind === 'cue') { if (a === 'intro') { stop(title, .8); title = null; } if (has(track(a))) { const g = gain(loud(track(a)), music); cues.push({ g, s: voice(track(a), g, t) }); } }
    else if (kind === 'stopcue') { for (const q of cues) stop(q, .15); cues = []; }
    else if (kind === 'loops') { loops = (plan.loops || []).filter(n => has(track(n))).map(n => { const g = gain(0, music); gains[n] = g; return { g, s: voice(track(n), g, t + .005, true) }; }); }
    else if (kind === 'mood') { const to = gains[a] ? a : a ? plan.instead?.[a] || 'fight' : ''; for (const n in gains) ramp(gains[n].gain, n === to ? loud(track(n)) : 0, b * FRAME); }
    else if (kind === 'hush') { const g = music.gain; still = t + a * FRAME; g.cancelScheduledValues(t); g.setValueAtTime(0, t); g.setValueAtTime(0, t + a * FRAME - .01); g.linearRampToValueAtTime(1, t + a * FRAME + .03); }
    else if (kind === 'sting' && has(a)) { const g = gain(loud(a), bus); cues.push({ g, s: voice(a, g, t) }); }
  }
  return { start, event, missing, wake() { if (ctx && ctx.state !== 'running') ctx.resume(); }, sleep() { if (ctx && ctx.state === 'running') ctx.suspend(); }, set muted(m) { muted = m; if (bus) bus.gain.value = m ? 0 : LOUD / 4; }, get muted() { return muted; }, get state() { return ctx ? ctx.state + ' ' + lead.toFixed(4) : 'none'; } };
})();
