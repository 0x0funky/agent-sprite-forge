'use strict';
/* A small whole fight, to read and to take apart: one figure against a guardian with an arm that breaks off and a core behind it.
   Copy it beside your stage script, give the sets, poses and places of your own drawings, and then change what happens: the moves, the
   order and the camera belong to your fight, not to this file.
   Times are frames of 1/30 s; places are [across, depth, up] in units of the stage; `yield n` waits n frames.
   Drawings: set "hero": idle, run, cut (moving), hold, jump, hurt, down; set "guard": idle, raise, strike, struck, bare (without its arm),
   dead; effects "spark", "dust". A pose with several drawings (hero_cut_0, hero_cut_1 ...) moves by itself. */
Rules.define(kit => {
  const { G, lerp, out, hero, boss, cam, sound, effect, wait, later, lampOf } = kit, gone = p => !!G.parts[p]?.gone;
  const HIT = 9;                                                    /* so many frames after the start of "cut" the blade arrives */

  /* what is seen at a blow; sparks, light, a shake and the pause come by themselves */
  const looks = {
    hit(at, big) { effect('spark', at, { scale: big > 1 ? 1.4 : 1, step: 2 }); },
    dust(at, much) { effect('dust', [at[0], at[1], 0], { scale: .5 + .3 * much, step: 2.2 }); },
    hurt(at) { effect('spark', at, { step: 2 }); },
    block(at, big) { effect('spark', at, { scale: big ? 1.6 : 1, step: 2 }); },
  };

  /* ---------------------------------------------------------------- the hero's moves: run there, a ring shows when to press, the blow lands */
  function* slash(part) {
    const [x, y, z] = boss.spot(part), stand = x + 1.7, way = 14, lead = way + HIT, late = kit.onBeat(lead);      /* the blow falls on the beat of the music */
    const ring = kit.ring(lead + late, [x, y - .4, z]); sound('dash'); hero.pose(c => ['run', c / 2]);
    hero.way(way, u => [lerp(hero.home[0], stand, out(u)), lerp(hero.home[1], y - .3, u), 0]); yield way + late;
    hero.pose([['cut', 1e9, 3]]); yield HIT - 3; sound('swing'); yield 3;
    kit.strike(part, { ring, base: 26, perfect: 38, kind: 'slash', at: [x, y - .4, z], big: 2, last: true }); yield 14;      /* last: this blow may break the part */
  }
  function* bolt(part) {                                            /* three small lights fly over, each with a ring of its own */
    const [x, y, z] = boss.spot(part), to = i => [x + .2 * (i - 1), y - .4, z + .2 * (1 - i)], first = 22 + kit.onBeat(34); hero.pose([['hold', 1e9]]); sound('charge');
    const rings = [0, 1, 2].map(i => kit.ring(first + 12 * i + 12, to(i))); yield first;
    for (let i = 0; i < 3; i++) {
      kit.toss({ set: 'spark', drawing: c => ['spark', c / 2], from: [hero.x - .6, hero.y - .1, 1.3], to: to(i), frames: 12, high: .8 - .3 * i, light: [90, 'ffffff', .15], tail: ['ffffff', 3, 8] }); sound('shot');
      wait(12, () => kit.strike(part, { ring: rings[i], base: 10, perfect: 15, kind: 'bolt', at: to(i), last: i === 2, stop: i === 2 ? 4 : 0 })); yield 12;
    }
    yield 14; hero.pose([['idle', 6]], 6);
  }

  /* ---------------------------------------------------------------- its moves: show what comes, then land it */
  function* sweep() {                                               /* with its arm: dodge or block; a perfect block is answered at once */
    if (!G.told.sweep) { G.told.sweep = 1; kit.note('note.sweep', 70); }          /* a line only the first time */
    const ready = 26 + kit.onBeat(26 + 5), a = kit.aim(ready + 5); cam('close', 20); boss.pose([['raise', ready], ['strike', 20]], ready + 20); sound('creak'); boss.shiver(ready); yield ready; sound('swing.low'); boss.to(boss.home[0] + 1.6, 5); yield 5;
    kit.shake(.16, 6); kit.gust(hero.x - 1, 0, 1); const v = kit.land(a, { damage: 22, *counter() { hero.pose([['cut', 1e9, 3]]); yield HIT; kit.strike(gone('arm') ? 'core' : 'arm', { base: 20, kind: 'slash', last: true }); yield 12; } });
    yield v === 'block!' ? 26 : 12; boss.to(boss.home[0], 18); cam('rest', 24); yield 18;
  }
  function* quake() {                                               /* cannot be blocked, only jumped: block: null */
    if (!G.told.quake) { G.told.quake = 1; kit.note('note.quake', 70); }
    const ready = 30, a = kit.aim(ready + 14, { ok: 'up', block: null, at: [hero.home[0], hero.home[1], .5], plain: true }); boss.pose([['struck', 6], [gone('arm') ? 'bare' : 'raise', ready - 6], ['struck', 12]], ready + 12); boss.hop(1.2, ready); yield ready;
    sound('slam'); kit.shake(.3, 8); kit.freeze(3); looks.dust([boss.x + 1, boss.y - .3, 0], 2); for (let i = 0; i < 4; i++) wait(3 * i, () => looks.dust([boss.x + 2 + 1.4 * i, 0, 0], 1)); yield 14; kit.land(a, { damage: 26 }); yield 20;
  }

  return {
    looks, beat: 12,                                                /* frames between two beats of the music (0: none) */
    light: { blow: 'ffffff', guard: 'ffffff', hurt: 'ffffff', end: 'ffffff' },      /* the colour of what flashes at a blow, a block, a hurt, a part that breaks: yours; the interface has its ink in words.json */
    hero: {
      set: 'hero', at: [4.2, -.6, 0], hp: 100, idle: c => ['idle', c / 7],
      poses: { jump: [['jump']], settle: [['idle']], hold: [['hold']], hurt: [['hurt', 18]], down: [['hurt', 8], ['down']] },
    },
    boss: {
      set: 'guard', at: [-3.8, .6, 0], idle: c => gone('arm') ? 'bare' : ['idle', c / 9],
      flinch(part, big) { if (big > 1) boss.pose([['struck', 7]], 7); },
      spots: { '*': { arm: [34, 52], core: [4, 60] }, bare: { core: [4, 58] }, raise: { arm: [26, 96], core: [2, 62] } },      /* cells to the right of its foot, cells up: hd2d_page.py places */
    },
    parts: {
      arm: { hp: 110, takes: { slash: 1.2, bolt: .8 }, box: [40, 40], *breaks(at) { sound('break'); kit.freeze(8); kit.shake(.2, 7); kit.flare(at, 1200, 10, 'ffffff'); boss.shiver(16); yield 34; } },
      core: { hp: 110, takes: { slash: .8, bolt: 1.4 }, open: () => gone('arm'), box: [40, 40], *breaks(at) { sound('break'); kit.freeze(10); kit.shake(.24, 8); kit.flare(at, 1500, 12, 'ffffff'); boss.pose([['struck', 1e9]]); yield 40; } },
    },
    moves: { slash, bolt },
    *enemy() { G.turn = (G.turn ?? -1) + 1; if (gone('arm') || G.turn % 2) yield* quake(); else yield* sweep(); },
    *intro() { cam('close', 40); yield 24; boss.pose([['raise', 20]], 20); sound('roar'); kit.gust(boss.x, 0, 1); kit.shake(.1, 16); yield 20; cam('rest', 30); yield 28; },
    *finish() {                                                     /* runs on the time that never stops, so that it stays with its music */
      kit.dim('key', .35, 20); cam('close', 24); hero.pose([['hold', 1e9]]); sound('charge'); yield 34; hero.pose(c => ['run', c / 2]); hero.to([boss.x + 1.7, boss.y - .3, 0], 10); sound('dash'); yield 10; hero.pose([['cut', 1e9, 3]]); yield HIT;
      const at = boss.spot('core'); looks.hit(at, 2); kit.sparks(at, 30, 'ffffff', { wide: 2 }); kit.flare([at[0], at[1] - 1.6, at[2]], 2600, 12, 'ffffff'); kit.shake(.3, 9); kit.freeze(9); sound('last'); kit.finishing(1, 9999, at, { dy: -40 });
      boss.pose([['struck', 16], ['dead', 1e9]]); lampOf('core').go(0, 40); kit.dim('key', 1, 40); later(16, () => { sound('thud'); kit.shake(.2, 7); looks.dust([boss.x, boss.y - .4, 0], 2); }); yield 40; hero.pose([['idle', 10]], 10); cam('rest', 40); yield 40;
    },
    /* [across, depth, up, degrees down]: never higher than the camera at rest; to show more, step back and look down less */
    cameras: { start: [1, -16, 5, 11], close: [-.4, -17, 5.4, 11], arm: [-1.2, -15.8, 5.3, 11], core: [-1.4, -15.6, 5.4, 11], ready: [.2, -18.4, 5.7, 11] },
    lamps: { core: { at: (t, c) => { const p = boss.spot('core', c); return [p[0], p[1] - .3, p[2]]; }, watts: 80, colour: 'ffffff', size: .3, flicker: .15, of: 'boss', own: .4 } },      /* a lamp nearer than 1.6 washes a figure out: own keeps its light off the one it belongs to */
    air: [{ colour: 'ffffff', count: 18, power: 3, box: [-7, 0, .4, 8, 6, 5], drift: [.5, 0, .5], life: 200 }],
  };
});
