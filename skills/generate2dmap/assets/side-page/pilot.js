'use strict';
/* Beside the page, only while side_view.py runs it without a window: does the job it is given and tells what happened. */
(async () => {
  const say = message => fetch('/say', { method: 'POST', body: JSON.stringify(message) });
  addEventListener('error', e => say({ kind: 'failed', text: `${e.message} (${(e.filename || '').split('/').pop()}:${e.lineno})` }));
  addEventListener('unhandledrejection', e => say({ kind: 'failed', text: String(e.reason?.stack || e.reason).slice(0, 1200) }));
  const error = console.error; console.error = (...a) => { error(...a); say({ kind: 'error', text: a.map(String).join(' ').slice(0, 600) }); };
  const job = await (await fetch('/job.json')).json(); await Main.ready; const gl = Draw.gl, [W, H] = job.size; Main.size(W, H); Draw.quality = 2;
  const pixels = () => { const b = new Uint8Array(W * H * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; }, wait = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  const shot = (name, film) => fetch('/frame/' + name, { method: 'POST', body: film ? Record.picture(gl, W, H) : pixels() }), info = gl.getExtension('WEBGL_debug_renderer_info');

  /* Who plays: a list of keys [when, key, 1 or 0], when = a step, "+20" steps after the last one, ">31.5" as soon as the hero has passed x; or "run", who goes right and jumps when something is in the way */
  function keys(list) {
    let next = 0, last = 0; return step => { while (next < list.length) { const [when, name, down] = list[next], due = typeof when === 'number' ? step >= when : when[0] === '+' ? step >= last + +when.slice(1) : Game.G.hero.x >= +when.slice(1); if (!due) return; World.key(name, down); last = step; next++; } };
  }
  function runner() {
    let until = -1; const glides = !!World.town.game?.hero?.glide; return step => {
      const h = Game.G.hero, open = x => !World.grounds(x, 0).some(z => z <= h.z + .1 && z > h.z - 2.4); World.key('right', 1);
      if (step > until && (h.ground || !glides || !open(h.x))) World.key('jump', 0);                  /* who glides holds on while there is only water below */ if (h.ground && step > until + 2 && (h.bump > 0 || World.wall(h.x, h.x + 1.1, h.z) || open(h.x + .55))) { World.key('jump', 1); until = step + 24; }
    };
  }

  const JOBS = {
    /* the street at given places, without anybody in it */
    async stills() {
      for (const x of job.places) {
        const camera = World.camera(x, job.floor || 0, job.view || 12.5), scene = { time: 0, camera, near: job.view > 16 ? [] : World.near(camera), drawn: [], lamps: [], feet: [], thin: 12.5 / (job.view || 12.5) }, seen = job.view > 16 ? scene : World.air(scene); Draw.draw(seen); wait(); const began = performance.now(); Draw.draw(seen); wait();
        const ms = performance.now() - began, name = 'x' + String(Math.round(x * 10) / 10).replace('.', '_'); await shot(name); await say({ kind: 'drawn', name, ms: +ms.toFixed(1), missing: [...Draw.missing] });
      }
    },
    /* the game played: pictures at given steps, every so many, or all of them for a film; what was heard, where the hero is at the end */
    async play() {
      const next = job.player === 'run' ? runner() : keys(job.keys || []), from = job.from ?? 0, log = [[0, 'title']], waiting = [], speed = [], falls = []; let fell = 0, dry = 0; let far = -1e9, since = 0, shots = 0, alive = performance.now(); Game.begin(job.start || {});
      for (let i = 0; i < job.to; i++) {
        next(i); Game.step(); for (const e of Game.G.events) log.push([i, ...e]); { const g = Game.G; if (g.falls > fell) { fell = g.falls; falls.push(+dry.toFixed(1)); } if (g.hero?.ground) dry = g.hero.x; } if (Game.G.hero && Game.G.hero.x > far + .05) { far = Game.G.hero.x; since = i; }
        if (i >= from && (job.film || (job.at ? job.at.includes(i + 1) : job.every && (i + 1) % job.every === 0))) { Main.show(); waiting.push(shot(String(shots++).padStart(5, '0') + '_' + (i + 1), job.film)); if (waiting.length >= 3) await waiting.shift(); }
        if (performance.now() - alive > 3000) { alive = performance.now(); await say({ kind: 'alive', time: i }); }
        if (job.speed && i % 120 === 60) { for (const q of [2, 1, 0]) { Draw.quality = q; Main.size(1920, 1080); Main.show(); wait(); const t = performance.now(); Main.show(); wait(); (speed[2 - q] ??= []).push(performance.now() - t); } Draw.quality = 2; Main.size(W, H); }
      }
      await Promise.all(waiting); const G = Game.G, h = G.hero, peak = job.sound && Main.files.sounds ? await Record.sound(log, job.to / 60, 60) : undefined;
      await say({ kind: 'played', steps: job.to, hero: h && [+h.x.toFixed(2), +h.z.toFixed(2)], fell: G.falls, falls, short: job.player === 'run' && far < World.right - 1 ? [+far.toFixed(1), +World.right.toFixed(1)] : undefined, stuck: job.player === 'run' && far < World.right - 1 && job.to - since > 480 ? +far.toFixed(1) : undefined, result: G.result, missing: [...Draw.missing], quiet: Main.files.sounds ? [...Sound.missing] : [], peak, speed: job.speed ? speed.map(a => +a.sort((x, y) => x - y)[a.length >> 1].toFixed(1)) : undefined });
    },
  };
  await JOBS[job.what](); const fault = gl.getError(); if (fault) await say({ kind: 'error', text: 'the graphics card reports fault ' + fault }); await say({ kind: 'done', graphics: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '' });
})();
