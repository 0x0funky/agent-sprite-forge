'use strict';
/* Start, clock, keys, finger and pad around a game (see example-walk.js for what a game is). */
const Main = (() => {
  const canvas = document.getElementById('picture'), loading = document.getElementById('loading'), progress = document.getElementById('progress'), TICK = 1000 / 60;
  const driven = document.documentElement.dataset.driven === '1';                       /* side_view.py plays it without a window: the clock is its own */
  let files = null, on = false, last = 0, rest = 0, held = false, times = [], pads = {};
  const KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'jump', KeyZ: 'jump', KeyX: 'attack', KeyJ: 'attack', Enter: 'attack', KeyC: 'guard', KeyK: 'guard', ShiftLeft: 'guard', ShiftRight: 'guard' };

  function size(w, h) { canvas.width = w; canvas.height = h; }
  function fit() {
    const tall = innerHeight > innerWidth * 1.05, k = Math.min(innerWidth / 16, innerHeight * (tall ? .62 : 1) / 9), w = Math.round(k * 16), h = Math.round(k * 9), sharp = Math.min(devicePixelRatio || 1, 1920 / w);
    canvas.style.width = w + 'px'; canvas.style.height = h + 'px'; size(Math.max(480, Math.round(w * sharp)), Math.max(270, Math.round(h * sharp))); document.body.classList.toggle('tall', tall);
  }
  /* one step of the game, and what is heard of it */
  function tick() { Game.step(); for (const e of Game.G.events) Sound.event(e); }
  function show() { const board = Game.board?.(); if (board) Draw.board(board); Draw.draw(World.air(Game.view())); }

  function frame(now) {
    requestAnimationFrame(frame); if (!on) return; const d = now - last; last = now; pad(); if (held) return;
    rest += d > 250 ? TICK : d; let n = 0; while (rest >= TICK - .6 && n < 5) { tick(); rest -= TICK; n++; } if (n === 5) rest = 0; if (n) show();
    if (d < 250) { times.push(d); if (times.length >= 60) { const middle = times.slice().sort((a, b) => a - b)[30]; times.length = 0; if (middle > 21 && Draw.quality > 0) Draw.quality--; } }                /* too slow: a smaller picture */
  }
  function pause(yes) { held = yes; World.still(); if (!yes) { last = performance.now(); rest = 0; } }
  function send(name, down) { Sound.wake(); if (held) { if (down) pause(false); return; } World.key(name, down); }
  function pad() {
    for (const p of (navigator.getGamepads ? navigator.getGamepads() : [])) {
      if (!p) continue; const b = i => !!p.buttons[i]?.pressed, now = { left: b(14) || p.axes[0] < -.45, right: b(15) || p.axes[0] > .45, up: b(12) || p.axes[1] < -.6, down: b(13) || p.axes[1] > .6, jump: b(0), attack: b(2) || b(3), guard: b(1) || b(4) || b(5) || b(6) || b(7) }, before = pads[p.index] || {};
      for (const k in now) if (now[k] !== !!before[k]) send(k, now[k]); pads[p.index] = now;
    }
  }
  function alive() {
    addEventListener('keydown', e => {
      if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; const k = KEYS[e.code]; if (k) { e.preventDefault(); Touch.show(false); send(k, true); }
      else if (e.code === 'KeyM') Sound.muted = !Sound.muted; else if (e.code === 'KeyP' || e.code === 'Escape') pause(!held); else if (e.code === 'KeyF') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.().catch(() => { }); }
    });
    addEventListener('keyup', e => { const k = KEYS[e.code]; if (k) World.key(k, false); }); addEventListener('blur', () => World.still()); addEventListener('contextmenu', e => e.preventDefault()); addEventListener('resize', fit);
    for (const n of ['pointerup', 'touchend', 'click']) addEventListener(n, () => Sound.wake());                  /* some browsers let a finger wake the sound only when it is lifted */
    document.addEventListener('visibilitychange', () => { if (document.hidden) { Sound.sleep(); pause(true); } });
  }

  /* buttons for the finger: left and right under one thumb, the game's own under the other; a finger may slide from one to the next */
  const Touch = (() => {
    const box = document.getElementById('buttons'), buttons = {}, fingers = {};
    function start() {
      for (const n of ['left', 'right', ...(Game.buttons || [])]) { const b = document.createElement('i'); b.className = n; box.appendChild(b); buttons[n] = b; }
      const under = e => { let best = null, near = .85; for (const n in buttons) { const r = buttons[n].getBoundingClientRect(), d = Math.hypot(e.clientX - r.left - r.width / 2, e.clientY - r.top - r.height / 2) / r.width; if (d < near) { near = d; best = n; } } return best; };
      const set = () => { const now = new Set(Object.values(fingers)); for (const n in buttons) { const b = buttons[n], down = now.has(n); if (down !== b.classList.contains('down')) { b.classList.toggle('down', down); send(n, down); } } }, way = n => n === 'left' || n === 'right';
      addEventListener('pointerdown', e => { if (e.pointerType !== 'touch') { Sound.wake(); if (held) pause(false); return; } show(true); const n = under(e); if (n) { fingers[e.pointerId] = n; set(); } else send('', true); });
      addEventListener('pointermove', e => { if (!(e.pointerId in fingers)) return; const n = under(e); if (n && way(n) === way(fingers[e.pointerId])) { fingers[e.pointerId] = n; set(); } });
      for (const n of ['pointerup', 'pointercancel']) addEventListener(n, e => { delete fingers[e.pointerId]; set(); }); show(matchMedia('(pointer: coarse)').matches);
    }
    function show(yes) { box.classList.toggle('on', yes); }
    return { start, show };
  })();

  const ready = (async () => {
    try {
      files = await Load.all(p => { progress.style.width = Math.round(p * 100) + '%'; }); World.start(files.town); Draw.start(canvas, { ...files, keep: driven }); Game.begin();
      if (!driven) { if (files.sounds) Sound.start(files.sound, files.sounds).then(() => Sound.event(['title']), e => console.error('sound: ' + e)); alive(); Touch.start(); fit(); show(); on = true; last = performance.now(); requestAnimationFrame(frame); } loading.remove();
    } catch (e) { console.error(String(e?.stack || e)); loading.textContent = /WebGL/.test(String(e)) ? 'This browser cannot draw this page (it needs WebGL 2).' : 'The page could not start: ' + String(e?.message || e).slice(0, 300); throw e; }
  })();
  return { ready, tick, show, size, get files() { return files; } };
})();
