'use strict';
/* A walk through the level, the example every other game can start from: run, jump, land, fall into the water and come back.
   It needs one figure of the level, "hero", with drawings called run1 ... run8 and stand (or stand_0 ... for a living one); rise, top, fall
   and land are used when they are there. The level's "game" may say more:
     {"hero": {"run": ["hero.a", ...], "steps": [3, 7], "stride": 0.62, "lamp": [1, 0.6, 0.27], "glide": 2.3, "dust": [r, g, b], "drops": [r, g, b]}}
   steps = the drawings (from 0) on which a foot comes down, stride = the way of one drawing, lamp = the colour of a light he carries,
   glide = how fast he sinks while the jump key stays held (a cloak, wings; drawings called glide are used), dust = what flies up
   under his feet (drops when it rains), drops = the colour of a splash.

   A game is these four things; side_view.py build puts the page around them:
     Game.begin(how)   a new game; how.x = where it starts
     Game.step()       one of sixty steps a second: reads World.keys, moves everybody, leaves in G.events what is heard: ['sound', name, loud, side]
     Game.view()       what Draw.draw shows of it: drawings, lamps, shadows under the feet, the camera
     Game.buttons      the keys that also get a button for the finger, besides left and right */
const Game = (() => {
  const RUN = 7.5, SPEED_UP = 62, TURN = 1.7, IN_AIR = 46;                              /* units a second, and units a second a second */
  const JUMP = 18.6, RISE = 52, CUT = 100, SINK = 60, FASTEST = 23;                     /* a held key jumps 3.3 units high, a short press half of it */
  const LATE = 7, EARLY = 8;                                                             /* steps: a jump still counts after the edge, and already before the ground */
  let G = null, own = {}, poses = {}, bits = [];

  /* the drawings by their names: run1, run2 ... in the order of their numbers */
  function drawings() {
    own = World.town.game?.hero || {}; const who = own.figure || 'hero', all = Object.keys(Main.files.cast.at), number = n => +(n.match(/(\d+)$/)?.[1] ?? 0);
    const find = name => Array.isArray(own[name]) ? own[name] : all.filter(n => new RegExp(`^${who}\\.${name}(_?\\d+)?$`).test(n)).sort((a, b) => number(a) - number(b)); const any = [all.find(n => n.startsWith(who + '.')) || all[0]];
    for (const name of ['stand', 'run', 'rise', 'top', 'fall', 'land', 'glide']) poses[name] = find(name); if (!poses.stand.length) poses.stand = any; if (!poses.run.length) poses.run = poses.stand;
    if (!poses.rise.length) poses.rise = poses.top.length ? poses.top : poses.run.slice(0, 1); if (!poses.fall.length) poses.fall = poses.top.length ? poses.top : poses.rise; if (!poses.top.length) poses.top = poses.rise; if (!poses.land.length) poses.land = null; if (!poses.glide.length) poses.glide = poses.fall;
  }
  function begin(how = {}) {
    drawings(); const x = how.x ?? Math.max(World.left + 1, 2), z = how.z ?? Math.max(...World.grounds(x).filter(z => z < 1), Math.min(...World.grounds(x), 0));
    G = { t: 0, events: [], falls: 0, camera: {}, hero: { x, z, vx: 0, vz: 0, face: 1, ground: true, floor: z, toes: .42, late: 0, early: 0, run: 0, landed: 0, back: 0, safe: [x, z], picture: poses.stand[0] } }; bits = []; World.follow(G.camera, G.hero, RUN, true); return G;
  }
  const hear = (name, loud = 1) => G.events.push(['sound', name, loud, World.clamp((G.hero.x - G.camera.x) / 14, -1, 1)]);
  const splash = (x, z, many, fast, wet = false) => { for (let i = 0; i < many; i++) bits.push({ wet, x: x + World.rnd(.3, -.3), z, vx: World.rnd(fast, -fast), vz: World.rnd(fast * 1.3, fast * .4), t: 0, life: 12 + fast * 2 }); };

  function step() {
    const K = World.keys, news = World.news(), h = G.hero, d = K.right - K.left, S = World.S; G.events.length = 0; G.t++;
    if (d) h.face = d; h.vx = World.toward(h.vx, d * RUN, (h.ground ? SPEED_UP : IN_AIR) / S * (d && World.sign(d) !== World.sign(h.vx) ? TURN : 1));
    h.late = h.ground ? LATE : h.late - 1; h.early = news.jump ? EARLY : h.early - 1;
    if (h.early > 0 && h.late > 0) { h.vz = JUMP; h.ground = false; h.held = true; h.early = h.late = 0; hear('jump'); splash(h.x, h.z + .05, 5, 2.6); }
    if (!h.ground) { if (!K.jump) h.held = false; h.vz = Math.max(-FASTEST, h.vz - (h.vz > 0 ? (h.held ? RISE : CUT) : SINK) / S); }
    h.glides = !!own.glide && !h.ground && !!K.jump && h.vz < 0; if (h.glides) h.vz = Math.max(h.vz, -own.glide);
    const was = h.z, how = World.move(h), water = World.town.water;
    if (how === 'land' && h.fast < -4) { h.landed = h.fast < -9 ? 7 : 3; hear('land', Math.min(1, -h.fast / 20)); splash(h.x, h.z + .05, 9, 3.2); }
    if (water !== null && was > water && h.z <= water) { hear('splash'); splash(h.x, water, 26, 7, true); }
    if (how === 'fell') { G.falls++; [h.x, h.z] = h.safe; h.vx = h.vz = 0; h.ground = true; h.floor = h.z; h.back = 60; }
    if (h.ground && World.safe(h) && G.t % 5 === 0) h.safe = [h.x, h.z]; if (h.back > 0) h.back--;
    if (!h.ground) h.picture = h.glides ? poses.glide[Math.floor(G.t / 5) % poses.glide.length] : (h.vz > 6 ? poses.rise : h.vz > -5 ? poses.top : poses.fall)[0];
    else if (Math.abs(h.vx) > 1.2 && !h.bump) {
      const n = poses.run.length; h.run += Math.abs(h.vx) / S / (own.stride || .625); const k = Math.floor(h.run) % n; h.picture = poses.run[k];               /* the drawings follow the way, not the clock: no sliding feet */
      if (k !== h.at && (own.steps || [Math.floor(n * .375), Math.floor(n * .875)]).includes(k)) { hear('step.' + (1 + G.t % 3)); splash(h.x - h.face * .3, h.z + .04, 3, 1.6); } h.at = k;
    } else { h.run = 0; h.picture = h.landed > 0 && poses.land ? poses.land[0] : poses.stand[Math.floor(G.t / 8) % poses.stand.length]; }
    if (h.landed > 0) h.landed--; for (const b of bits) { b.t++; b.vz -= 26 / S; b.x += b.vx / S; b.z += b.vz / S; } bits = bits.filter(b => b.t < b.life);
    World.follow(G.camera, h, RUN);
  }

  function view() {
    const h = G.hero, c = G.camera, camera = World.camera(c.x, c.floor, c.view), under = World.grounds(h.x).filter(z => z <= h.z + .1), S = { time: G.t / 60, camera, near: World.near(camera), drawn: [], lamps: [], feet: [] };
    S.drawn.push({ picture: h.picture, x: h.x, y: 0, z: h.z, flip: h.face < 0, fade: h.back > 0 && G.t % 8 < 3 ? .35 : 1, own: .06, who: 1 });
    if (under.length) { const floor = Math.max(...under), away = h.z - floor; S.feet.push({ x: h.x, floor, wide: 1 - Math.min(.5, away * .12), dark: .8 * Math.max(.15, 1 - away * .28) }); }
    if (own.lamp) S.lamps.push({ x: h.x - .16 * h.face, y: -.5, z: h.z + 1.15, colour: own.lamp, power: 3.4, size: .45, of: 1 });
    const drop = own.drops || [.70, .74, .76], dust = own.dust || (World.town.look.rain ? drop : [.56, .53, .49]);
    for (const b of bits) S.drawn.push({ spark: b.wet ? drop : dust, x: b.x, y: -.3, z: b.z, size: .024, power: .3 }); return S;
  }
  return { begin, step, view, buttons: ['jump'], get G() { return G; } };
})();
