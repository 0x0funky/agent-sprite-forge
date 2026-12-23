'use strict';
/* Start, clock, the size of the picture, keys, finger and pad around a game (see example-walk.js for what a game is). */
const Main = (() => {
  const canvas = document.getElementById('picture'), loading = document.getElementById('loading'), progress = document.getElementById('progress'), hands = document.getElementById('hands'), knob = document.getElementById('knob'), look = document.body.classList, TICK = 1000 / 60;
  const driven = document.documentElement.dataset.driven === '1';                       /* top_down.py plays it without a window: the clock is its own */
  let files = null, most = 2560, slow = 0, on = false, last = 0, rest = 0, held = false, pads = {}, stick = null, fingers = {};
  const KEYS = { ArrowLeft: 'left', KeyA: 'left', ArrowRight: 'right', KeyD: 'right', ArrowUp: 'up', KeyW: 'up', ArrowDown: 'down', KeyS: 'down', Space: 'act', Enter: 'act', NumpadEnter: 'act', KeyZ: 'act', KeyJ: 'act', KeyE: 'act', KeyX: 'tool', KeyK: 'tool', ShiftLeft: 'tool', ShiftRight: 'tool' };
  function size(w, h) { canvas.width = w; canvas.height = h; }

  /* the picture fills the window, with whole screen points for a cell where that is possible; in a window higher than wide the hands get the room below it */
  function fit() {
    const W = innerWidth, H = innerHeight, tall = H > W * 1.05, view = World.map?.view || 270, w = tall ? W : Math.min(W, H * 2.3), h = tall ? Math.min(H * .66, W * 1.3) : Math.min(H, W / 1.25), dev = devicePixelRatio || 1, narrow = Math.round(view * 32 / 27), want = tall ? w * dev / narrow : h * dev / view; let sharp = Math.min(dev, most / w), k = tall ? w * sharp / narrow : h * sharp / view, exact = false;
    const good = n => n > 0 && (tall ? w * dev / n >= narrow - 2 && n / want > .9 : n / want > .88 && n / want < 1.14), list = [Math.round(want), Math.floor(want), Math.ceil(want)].filter(good); find: for (let part = 1; part <= 9; part++) for (const n of list) if (n % part === 0 && w * dev / part <= most + 8) { sharp = dev / part; k = n / part; exact = true; break find; }                        /* a big window: painted at a half or a third and shown larger by a whole number, so that every cell stays sharp */
    const rows = Math.ceil(h * sharp / k), cols = Math.ceil(w * sharp / k / 2) * 2; size(Math.round(cols * k), Math.round(rows * k)); Draw.rows = rows; canvas.style.width = cols * k / sharp + 'px'; canvas.style.height = rows * k / sharp + 'px'; canvas.style.imageRendering = exact ? 'pixelated' : 'auto'; look.toggle('tall', tall); document.documentElement.style.setProperty('--low', tall ? Math.round(h) + 'px' : '0px'); if (on) show();
  }
  /* one step of the game, and what is heard of it */
  function tick() { const map = World.name; Game.step(); if (!driven) { for (const e of Game.G.events) Sound.event(e); if (World.name !== map) fit(); } }
  function show() { const v = Game.view(); if (v.face !== undefined) Draw.face(v.face); Draw.draw(v); }
  function frame(now) {
    requestAnimationFrame(frame); if (!on) return; const d = now - last; last = now; pad(); if (held) return; slow += d > 250 ? 0 : (d - slow) * .02; if (slow > 23 && most > 900) { most *= .7; slow = 12; fit(); }          /* a slow card gets fewer screen points, never fewer cells */
    rest += d > 250 ? TICK : d; let n = 0; while (rest >= TICK - .6 && n < 5) { tick(); rest -= TICK; n++; } if (n === 5) rest = 0; if (n) show();
  }

  const mark = (key, down) => hands.querySelector('.' + key)?.classList.toggle('down', down);
  function loose() { World.still(); stick = null; knob.classList.remove('on'); for (const id in fingers) mark(fingers[id], false); fingers = {}; }
  function pause(yes) { if (!on || held === yes) return; held = yes; look.toggle('held', yes); loose(); if (yes) Sound.sleep(); else { Sound.wake(); last = performance.now(); rest = 0; } }
  function send(name, down) { Sound.wake(); if (held) { if (down) pause(false); return; } if (down) look.remove('new'); World.key(name, down); if (down) Game.press?.(name); }
  function pad() {
    for (const p of (navigator.getGamepads ? navigator.getGamepads() : [])) {
      if (!p) continue; const b = i => !!p.buttons[i]?.pressed, now = { left: b(14) || p.axes[0] < -.4, right: b(15) || p.axes[0] > .4, up: b(12) || p.axes[1] < -.4, down: b(13) || p.axes[1] > .4, act: b(0), tool: b(2) || b(1), pause: b(9) }, before = pads[p.index] || {}; pads[p.index] = now;
      for (const k in now) if (now[k] !== !!before[k]) { look.remove('touch'); if (k !== 'pause') send(k, now[k]); else if (now[k]) pause(!held); }
    }
  }
  /* the finger's place around the place where it came down; far away, the stick comes along */
  const WAYS = [[1, 0], [1, 1], [0, 1], [-1, 1], [-1, 0], [-1, -1], [0, -1], [1, -1]];
  function way(e) {
    let x = e.clientX - stick.x, y = e.clientY - stick.y, r = Math.hypot(x, y); if (r > 54) { const m = (r - 54) / r; stick.x += x * m; stick.y += y * m; x -= x * m; y -= y * m; r = 54; }
    knob.style.transform = `translate(${stick.x}px, ${stick.y}px)`; const q = Math.min(1, 38 / (r || 1)); knob.firstElementChild.style.transform = `translate(${x * q}px, ${y * q}px)`; return r < 11 ? null : WAYS[Math.round(Math.atan2(y, x) / (Math.PI / 4)) & 7];
  }
  function down(e) {
    Sound.wake(); const finger = e.pointerType !== 'mouse', key = e.target.dataset?.key; if (finger) look.add('touch'); if (held) { pause(false); return; }
    if (key) { fingers[e.pointerId] = key; mark(key, true); send(key, true); return; } if (finger && !stick && e.clientX < innerWidth * .55) { stick = { id: e.pointerId, x: e.clientX, y: e.clientY }; knob.classList.add('on'); way(e); return; } fingers[e.pointerId] = 'act'; send('act', true);
  }
  function up(e) { if (!held) Sound.wake(); if (stick?.id === e.pointerId) { stick = null; World.stick = null; knob.classList.remove('on'); } const key = fingers[e.pointerId]; if (key) { delete fingers[e.pointerId]; mark(key, false); World.key(key, false); } }
  function typed(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.repeat) return; const k = KEYS[e.code]; if (k) e.preventDefault(); if (e.code === 'KeyF') { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.().catch(() => { }); return; }
    look.remove('touch'); if (e.code === 'KeyM') Sound.muted = !Sound.muted; else if (e.code === 'KeyP' || e.code === 'Escape') pause(!held); else if (k) send(k, true);
  }
  function alive() {
    addEventListener('keydown', typed); addEventListener('keyup', e => { const k = KEYS[e.code]; if (k) World.key(k, false); }); addEventListener('blur', loose); addEventListener('contextmenu', e => e.preventDefault()); addEventListener('resize', fit); document.addEventListener('visibilitychange', () => { if (document.hidden) pause(true); });
    addEventListener('pointerdown', down); addEventListener('pointermove', e => { if (stick?.id === e.pointerId) World.stick = way(e); }); for (const n of ['pointerup', 'pointercancel']) addEventListener(n, up); for (const n of ['touchend', 'click']) addEventListener(n, () => { if (!held) Sound.wake(); });                  /* some browsers let a finger wake the sound only when it is lifted */
    addEventListener('touchstart', e => e.preventDefault(), { passive: false }); for (const key of Game.buttons || []) { const b = document.createElement('i'); b.className = b.dataset.key = key; hands.append(b); } look.toggle('touch', matchMedia('(pointer: coarse)').matches); look.toggle('new', Game.hint !== false);
  }
  const ready = (async () => {
    try {
      files = await Load.all(p => { progress.style.width = Math.round(80 + p * 20) + '%'; }); World.start(files); Draw.start(canvas, { ...files, keep: driven }); if (driven) size(960, 540); Game.begin();
      if (!driven) { alive(); fit(); World.settle(); if (files.sounds) Sound.start(files.sound, files.sounds).then(() => Sound.event(['title']), e => console.error('sound: ' + e)); show(); on = true; last = performance.now(); requestAnimationFrame(frame); } loading.remove();
    } catch (e) { console.error(String(e?.stack || e)); loading.textContent = /WebGL/.test(String(e)) ? 'This browser cannot draw this page (it needs WebGL 2).' : 'The page could not start: ' + String(e?.message || e).slice(0, 300); throw e; }
  })();
  return { ready, tick, show, size, fit, pause, get files() { return files; } };
})();
