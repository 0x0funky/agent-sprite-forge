'use strict';
/* Beside the page, only while top_down.py runs it without a window: does the job it is given and tells what happened. */
(async () => {
  const say = message => fetch('/say', { method: 'POST', body: JSON.stringify(message) });
  addEventListener('error', e => say({ kind: 'failed', text: `${e.message} (${(e.filename || '').split('/').pop()}:${e.lineno})` }));
  addEventListener('unhandledrejection', e => say({ kind: 'failed', text: String(e.reason?.stack || e.reason).slice(0, 2400) }));
  const error = console.error; console.error = (...a) => { error(...a); say({ kind: 'error', text: a.map(String).join(' ').slice(0, 1200) }); };
  const job = await (await fetch('/job.json')).json(); await Main.ready; const gl = Draw.gl, [W, H] = job.size; Main.size(W, H); Draw.rows = Draw.rows; World.settle();
  const pixels = () => { const b = new Uint8Array(W * H * 4); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; }, wait = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4));
  const shot = (name, film) => fetch('/frame/' + name, { method: 'POST', body: film ? Record.picture(gl, W, H) : pixels() }), info = gl.getExtension('WEBGL_debug_renderer_info'), WAYS = ['left', 'right', 'up', 'down'];
  const beating = f => { const b = setInterval(() => say({ kind: 'alive', time: 0 }), 3000); return f().finally(() => clearInterval(b)); }, press = (dx, dy) => { for (const [k, down] of [['left', dx < 0], ['right', dx > 0], ['up', dy < 0], ['down', dy > 0]]) if (!!World.held[k] !== down) World.key(k, down); };

  /* keys: [when, key, 1 or 0]; when = a step, or "+20" steps after the last one */
  function keys(list) { let next = 0, last = 0; return step => { while (next < list.length) { const [when, name, down] = list[next], due = typeof when === 'number' ? step >= when : step >= last + +when.slice(1); if (!due) return true; World.key(name, down); if (down) Game.press?.(name); last = step; next++; } return false; }; }

  /* somebody who walks with the same keys as a player. goals: a place's name, [x, y], ['wait', seconds], ['look', face] */
  const told = { visited: 0, lost: [] };
  function walker(goals) {
    let goal = null, way = null, still = 0, tries = 0, pause = 0, x = 0, y = 0, on = ''; const list = goals.slice(), name = g => typeof g === 'string' ? g : JSON.stringify(g);
    const drop = found => { if (found) told.visited++; else told.lost.push([World.name, name(goal)]); goal = null; way = null; press(0, 0); };
    const step = () => {
      if (Game.leaving) { press(0, 0); return true; } if (pause > 0) { pause--; return true; } const h = World.hero;
      if (goal === null) { if (!list.length) return false; goal = list.shift(); tries = still = 0; way = null; if (goal[0] === 'wait') { pause = Math.round(goal[1] * 60); goal = null; return true; } if (goal[0] === 'look') { World.look(h, goal[1]); goal = null; return true; } }
      if (!way || on !== World.name) { const [gx, gy] = typeof goal === 'string' ? World.map.places[goal] || [-99, -99] : goal; on = World.name; way = World.path(h.x, h.y, gx, gy); if (!way || ++tries > 4) { drop(false); return true; } }
      const [dx, dy] = World.toward(h, way); press(dx, dy); if (!dx && !dy) { drop(true); return true; } if (Math.hypot(h.x - x, h.y - y) > 3) { x = h.x; y = h.y; still = 0; } else if (++still > 45) { still = 0; way = null; } return true;
    };
    step.left = () => [...goal ? [name(goal)] : [], ...list.map(name)]; return step;
  }
  /* to every place of every map, the nearest first; from one map to the next through its exit, or straight there when none leads to it */
  function tour() {
    const maps = Main.files.maps.maps, been = new Set(), left = {}; let walk = null, on = '', leaving = false; for (const n of maps) left[n] = Object.keys(Main.files[n + '-map'].places);
    const step = () => {
      if (on !== World.name) { on = World.name; been.add(on); walk = null; leaving = false; } if (walk?.()) return true; if (Game.leaving) return true;
      const h = World.hero, at = World.map.places, more = left[on]; if (more.length) { more.sort((a, b) => Math.hypot(at[a][0] - h.x, at[a][1] - h.y) - Math.hypot(at[b][0] - h.x, at[b][1] - h.y)); walk = walker([more.shift()]); return true; }
      const next = maps.filter(n => !been.has(n)); if (!next.length) return false; const exit = World.map.exits.find(e => next.includes(e.to)); if (exit && !leaving) { leaving = true; const [l, t, r, b] = exit.box; walk = walker([[(Math.max(8, l) + Math.min(World.map.size[0] - 8, r)) / 2, (Math.max(10, t) + Math.min(World.map.size[1] - 2, b)) / 2]]); return true; }
      if (exit) told.lost.push([on, 'the exit to ' + exit.to]); Game.begin({ map: next[0] }); return true;
    };
    step.left = () => [...walk?.left() || [], ...Object.entries(left).flatMap(([n, list]) => list.map(p => n + ': ' + p))]; return step;
  }
  /* somebody who holds any key: tells the longest time without getting away from a place */
  function wander(seed) {
    let s = seed, until = 0, x = 0, y = 0, still = 0; const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
    return i => { if (i >= until) { const a = rnd() * 8 | 0; press([1, 1, 0, -1, -1, -1, 0, 1][a], [0, 1, 1, 1, 0, -1, -1, -1][a]); until = i + 20 + (rnd() * 150 | 0); } const h = World.hero; if (Game.leaving || Math.hypot(h.x - x, h.y - y) > 14) { x = h.x; y = h.y; still = 0; } else if (++still > (told.still || 0)) told.still = still; if (!World.stand(h.x, h.y)) told.outside = [World.name, Math.round(h.x), Math.round(h.y)]; return true; };
  }

  const JOBS = {
    /* a whole map in one picture, without anybody in it */
    async whole() { Game.begin({ map: job.map }); World.map.view = H; Draw.rows = H; const v = { ...World.view(), x: W / 2, y: H / 2, things: [], ghost: -1, steps: [], bits: [], lamps: World.map.lamps.slice(0, 64).map(l => ({ x: l.x, y: l.y, z: l.z, r: l.reach, c: l.colour, k: l.power ?? 1 })), fade: 0 }; Draw.draw(v); await shot(job.map); await say({ kind: 'played', steps: 0, missing: [...Draw.missing] }); },
    /* the game played: pictures at given steps, every so many, or all of them for a film; what was heard, where the hero is at the end */
    async play() {
      Game.begin({ map: job.map, at: job.place, face: job.face, ...job.game }); World.settle(); const next = job.tour ? tour() : job.go ? walker(job.go) : null, hand = job.keys ? keys(job.keys) : null, loose = job.wander ? wander(job.wander) : null, after = wander(7), from = job.from || 0, log = [[0, 'title']], waiting = [], speed = [], maps = []; let shots = 0, alive = performance.now(), over = 0;
      for (let i = 0; i < job.to; i++) {
        hand?.(i); if (next && !next() && job.tour && !over) over = i + 30 * 60; if (over && !job.film) { after(i); if (i >= over) { job.to = i; break; } } loose?.(i); Game.step(); if (maps[maps.length - 1] !== World.name) maps.push(World.name); for (const e of Game.G.events) log.push([i, ...e]);
        if (i >= from && (job.film || (job.at ? job.at.includes(i + 1) : job.every && (i + 1) % job.every === 0))) { Main.show(); waiting.push(shot(String(shots++).padStart(5, '0') + '_' + (i + 1), job.film)); if (waiting.length >= 3) await waiting.shift(); }
        if (performance.now() - alive > 3000) { alive = performance.now(); await say({ kind: 'alive', time: i }); }
        if (job.speed && i % 240 === 100) { Main.size(1920, 1080); Main.show(); wait(); const t = performance.now(); Main.show(); wait(); speed.push(performance.now() - t); Main.size(W, H); }
      }
      await Promise.all(waiting); const h = World.hero, peak = job.sound && Main.files.sounds ? await beating(() => Record.sound(log, job.to / 60, 60)) : undefined;
      await say({ kind: 'played', steps: job.to, hero: [World.name, +h.x.toFixed(1), +h.y.toFixed(1)], maps, ...told, late: next?.left() || [], missing: [...Draw.missing], quiet: Main.files.sounds ? [...Sound.missing] : [], peak, speed: speed.length ? +speed.sort((a, b) => a - b)[speed.length >> 1].toFixed(1) : undefined });
    },
  };
  await JOBS[job.what](); const fault = gl.getError(); if (fault) await say({ kind: 'error', text: 'the graphics card reports fault ' + fault }); await say({ kind: 'done', graphics: info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : '' });
})();
