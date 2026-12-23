'use strict';
/* Beside the page, only while hd2d_page.py runs it without a window: does the job it is given and tells what happened. */
(async () => {
  const say = message => fetch('/say', { method: 'POST', body: JSON.stringify(message) });
  addEventListener('error', e => say({ kind: 'failed', text: `${e.message} (${(e.filename || '').split('/').pop()}:${e.lineno})` }));
  addEventListener('unhandledrejection', e => say({ kind: 'failed', text: String(e.reason?.stack || e.reason).slice(0, 1200) }));
  const error = console.error; console.error = (...a) => { error(...a); say({ kind: 'error', text: a.map(String).join(' ').slice(0, 600) }); };
  const job = await (await fetch('/job.json')).json(), shot = (name, film) => fetch('/frame/' + name, { method: 'POST', body: film ? Record.picture(Picture.gl, ...job.size) : Picture.pixels() });
  const graphics = () => { const gl = Picture.gl, info = gl.getExtension('WEBGL_debug_renderer_info'); return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : ''; };

  /* A player made of rules. how: skill (frames before the blow it presses; small = perfect), plan [[part, move] ...], miss (every so many-th key is left out), answers (away or hold, in turn), skip (the intro) */
  function player(how) {
    let wait = 0, seen = null, since = 0, turn = 0, keys = 0, answered = 0; const last = new Set(), CODE = { ok: 'Space', block: 'KeyX', left: 'ArrowLeft', right: 'ArrowRight', up: 'ArrowUp', down: 'ArrowDown', enter: 'Enter' };
    const press = (k, n = 5) => { wait = Rules.G.T + n; dispatchEvent(new KeyboardEvent('keydown', { code: CODE[k], bubbles: true })); };
    return () => {
      const G = Rules.G, F = Rules.F; if (G.T < wait) return; const lead = how.skill ?? 1.5, misses = () => how.miss && ++keys % how.miss === 0;
      if (G.state === 'title') { if (G.T > (how.title ?? 30)) press('enter', 10); }
      else if (G.state === 'intro') { if (how.skip && G.T > G.introT + 8) press('enter', 10); }
      else if (G.state === 'choose' && G.choice && !G.choice.ok) {
        const s = G.choice; if (seen !== s) { seen = s; since = G.T; turn++; } if (G.T - since < (how.think ?? 14)) return; const plan = how.plan?.[turn - 1] || [], part = s.list.includes(plan[0]) && Rules.open(plan[0]) ? plan[0] : s.list.find(Rules.open), moves = Object.keys(F.moves), worth = m => F.parts[part].takes?.[m] ?? 1, move = plan[1] || moves.slice().sort((a, b) => worth(b) - worth(a))[0];
        if (s.part !== part) press('right', 9); else if (s.move !== move) press('down', 9); else press('enter', 10);
      }
      else if (G.state === 'attack') { const r = G.rings.find(r => r.kind === 'attack' && r.state === 'wait' && !last.has(r)); if (r && r.hit - G.C <= lead) { last.add(r); if (!misses()) press('ok', 2); } }
      else if (G.state === 'defend') { const a = G.aims.find(a => !a.over && !a.act && !last.has(a)); if (a && a.hit - G.C <= Math.max(lead, a.ok === 'up' ? 3 : 0)) { last.add(a); if (!misses()) { const both = a.ok && a.block && a.ok !== a.block, way = both ? (how.answers || ['hold', 'away'])[answered++ % (how.answers?.length || 2)] : ''; press(both && way === 'hold' ? 'block' : 'ok', 2); } } }
      else if (G.state === 'ready') { if (G.readyT && G.T > G.readyT + 26) press('enter', 20); }
      else if (G.state === 'win') { if (how.again && G.T > G.winT + 60) press('enter', 20); }
      else if (G.state === 'lose') { if (G.T > G.loseT + 60) press('enter', 20); }
    };
  }

  const JOBS = {
    /* pictures of given scenes, drawn without the fight */
    async stills() {
      const canvas = document.getElementById('picture'), files = await Load.all();
      Picture.start(canvas, { stage: files.stage.stage, art: files.art, pictures: files, depth: files.depth, light: files.light.buffer, board: null }); Picture.size(...job.size); Picture.quality = job.quality ?? 2;
      for (const [name, scene] of Object.entries(job.scenes)) { const t = performance.now(); Picture.draw({ time: 0, drawn: [], figures: [], lamps: [], ...scene, camera: { x: 0, y: -19.6, z: 5.9, pitch: 11, ...scene.camera } }); await shot(name); await say({ kind: 'drawn', name, ms: performance.now() - t }); }
      await say({ kind: 'done', graphics: graphics() });
    },
    /* the whole fight, or a part of it: pictures (at given times, every so many frames, or 60 a second for a film), what was seen, heard and missing */
    async play() {
      await Main.ready; Picture.size(...job.size); Picture.quality = job.quality ?? 2; if (job.language) Boards.language = job.language; const G0 = () => Rules.G, next = player(job.player || {}), from = job.from ?? 0, to = job.to ?? 1e9, most = job.most ?? 9000, seen = [], past = {}; const speed = {}; let state = '', shots = 0, n = 0, over = 0, waiting = [], alive = performance.now();
      for (; ;) {
        const G = G0(); next(); if (job.force) for (const [t, k] of job.force) if (Math.abs(G.T - t) < .25) Rules.key(k); Main.tick(); n++; const g = G0(); if (g.state !== state) { seen.push([g.T, g.state]); state = g.state; }
        const film = job.at ? job.at.some(t => Math.abs(g.T - t) < .25) : job.film ? n % (60 / job.film) === 0 : job.every ? n % (2 * job.every) === 0 : false; if (g.T >= from && g.T <= to && film) { Main.show(); waiting.push(shot(String(shots++).padStart(5, '0') + '_' + g.T, !!job.film)); if (waiting.length >= 3) await waiting.shift(); }
        if (performance.now() - alive > 3000) { alive = performance.now(); await say({ kind: 'alive', time: g.T }); }
        if (job.edges && n % 12 === 0) { const b = g.camera.b, name = Object.keys(Rules.F.cameras).find(k => { const p = Rules.F.cameras[k]; return p[0] === b[0] && p[1] === b[1] && p[2] === b[2]; }) || b.map(v => +v.toFixed(2)).join(','), share = Picture.edge(g.view.camera); if (share > .0005 && share > (past[name]?.[0] ?? 0)) past[name] = [+share.toFixed(4), g.T]; }
        if (job.speed && n % 90 === 0) { for (const q of [2, 1, 0]) { Picture.quality = q; Picture.size(1920, 1080); Main.show(); Picture.wait(); const t = performance.now(); Main.show(); Picture.wait(); (speed[q] ??= []).push(performance.now() - t); } Picture.quality = job.quality ?? 2; Picture.size(...job.size); }
        if (g.state === 'win' && !over) over = g.T; if ((over && g.T > over + (job.after ?? 60)) || g.T > to || g.T > most) break;
      }
      await Promise.all(waiting); const g = G0(), peak = job.sound && Main.files.sounds ? await Record.sound(g.log, g.T / 30 + (job.tail ?? 0), 30) : undefined; await say({ kind: 'played', states: seen, time: g.T, stats: g.stats, hp: g.hp, log: job.log ? g.log : undefined, sounds: [...new Set(g.log.filter(e => e[1] === 'sound').map(e => e[2]))], missing: [...Rules.problems], pictures: [...(Picture.missing || [])], quiet: [...Sound.missing], past, peak, shots, sounded: !!Main.files.sounds, speed: job.speed ? Object.fromEntries(Object.entries(speed).map(([q, a]) => { a.sort((x, y) => x - y); return [q, [+a[a.length >> 1].toFixed(1), +a[a.length - 1].toFixed(1)]]; })) : undefined }); await say({ kind: 'done', graphics: graphics() });
    },
  };
  await JOBS[job.what]();
})();
