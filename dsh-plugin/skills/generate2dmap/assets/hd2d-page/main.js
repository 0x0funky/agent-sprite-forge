'use strict';
/* Start, clock, keys, mouse, finger and pad. */
const Main = (() => {
  const canvas = document.getElementById('picture'), loading = document.getElementById('loading'), progress = document.getElementById('progress'), TICK = 1000 / 60; let files, last = 0, rest = 0, on = false, times = [], pads = {};
  const driven = document.documentElement.dataset.driven === '1';        /* hd2d_page.py plays it without a window: the clock is its own */
  const KEYS = { Enter: 'ok', NumpadEnter: 'ok', Space: 'ok', KeyZ: 'ok', KeyJ: 'ok', KeyX: 'block', KeyK: 'block', ShiftLeft: 'block', ShiftRight: 'block', ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', KeyA: 'left', KeyD: 'right', KeyW: 'up', KeyS: 'down' };
  function fit() { const k = Math.min(innerWidth / 16, innerHeight / 9), w = Math.round(k * 16), h = Math.round(k * 9), r = Math.min(devicePixelRatio || 1, 1920 / w); canvas.style.width = w + 'px'; canvas.style.height = h + 'px'; Picture.size(Math.max(480, Math.round(w * r)), Math.max(270, Math.round(h * r))); }
  function show(ahead = 0) { const scene = Rules.view(ahead), v = Rules.G.view; Boards.draw(v.t, v.c); Picture.draw(scene); }
  function tick() { Rules.step(); if (Rules.G.over) Rules.fresh(); }
  function frame(now) {
    requestAnimationFrame(frame); if (!on) return; const d = now - last; last = now; rest += d > 250 ? TICK : d; let n = 0; while (rest >= TICK - .01 && n < 5) { tick(); rest -= TICK; n++; } if (n === 5) rest = 0; pad(); show(Math.max(0, Math.min(1, rest / TICK)));
    if (d < 250) { times.push(d); if (times.length >= 50) { const middle = times.slice().sort((a, b) => a - b)[25]; times.length = 0; if (middle > 21 && Picture.quality > 0) Picture.quality--; } }                /* too slow: a smaller picture */
  }
  function send(k) { if (!on) return; Sound.wake(); Rules.key(k); }
  function pad() { for (const p of (navigator.getGamepads ? navigator.getGamepads() : [])) { if (!p) continue; const b = i => p.buttons[i] && p.buttons[i].pressed, s = { ok: b(0), block: b(2) || b(1), left: b(14) || p.axes[0] < -.6, right: b(15) || p.axes[0] > .6, up: b(12) || p.axes[1] < -.6, down: b(13) || p.axes[1] > .6 }, before = pads[p.index] || {}; for (const k in s) if (s[k] && !before[k]) { Boards.touch = false; send(k); } pads[p.index] = s; } }
  addEventListener('keydown', e => {
    if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return; const k = KEYS[e.code]; if (k) { e.preventDefault(); Boards.touch = false; send(k); }
    else if (e.code === 'KeyL') Boards.next(); else if (e.code === 'KeyM') Sound.muted = !Sound.muted; else if (e.code === 'KeyF') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.().catch(() => { }); }
  });
  addEventListener('pointerdown', e => {
    if (!on || e.button > 0) return; const r = canvas.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 480, y = (e.clientY - r.top) / r.height * 270; Boards.touch = e.pointerType === 'touch'; const a = Boards.hit(x, y) || {}; Sound.wake(); if (a.button === 'language') Boards.next(); else Rules.key({ a: 'tap', x, y, part: a.part, move: a.move });
  });
  for (const n of ['pointerup', 'touchend', 'click']) addEventListener(n, () => { if (on) Sound.wake(); });                  /* some browsers let a finger wake the sound only when it is lifted */
  addEventListener('contextmenu', e => e.preventDefault()); addEventListener('resize', () => { if (on && !driven) fit(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) Sound.sleep(); else { last = performance.now(); rest = 0; if (Rules.G.introT !== undefined) Sound.wake(); } });
  const ready = (async () => {
    try {
      files = await Load.all(p => { progress.style.width = Math.round(p * 100) + '%'; }); Rules.begin({ stage: files.stage.stage, art: files.art }); const own = Object.keys(files.boards.languages), wanted = (navigator.languages || [navigator.language]).map(l => own.find(o => l.toLowerCase().startsWith(o.toLowerCase().split('-')[0]))).find(Boolean); Boards.language = wanted || own[0]; Boards.touch = matchMedia('(pointer: coarse)').matches && !matchMedia('(any-pointer: fine)').matches;
      const board = Boards.start(files); Picture.start(canvas, { stage: files.stage.stage, art: files.art, pictures: files, depth: files.depth, light: files.light.buffer, board }); if (matchMedia('(pointer: coarse)').matches) Picture.quality = 1;
      const sound = files.sounds ? Sound.start(files.sound, files.sounds).catch(e => console.error('sound: ' + e)) : null; Rules.listen = Sound.event; if (!driven) await sound; Rules.fresh(); on = true; if (!driven) { fit(); show(); last = performance.now(); requestAnimationFrame(frame); } loading.remove();
    } catch (e) { console.error(String(e?.stack || e)); loading.textContent = /WebGL|bright pictures/.test(String(e)) ? 'This browser cannot draw this page (it needs WebGL 2).' : 'The page could not start: ' + String(e?.message || e).slice(0, 300); throw e; }
  })();
  return { ready, tick, show, get on() { return on; }, get files() { return files; } };
})();
