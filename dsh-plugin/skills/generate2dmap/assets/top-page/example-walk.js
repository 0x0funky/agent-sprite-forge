'use strict';
/* A walk through the maps, the example every other game can start from: the hero goes where the keys, the pad or the finger want, whoever is
   in the map's "people" stands there, an exit leads to its other map.

   A game is these things; top_down.py build puts the page around them:
     Game.begin(how)   a new game; how.map, how.at, how.face = where it starts (default: the first map and its start)
     Game.step()       one of sixty steps a second; leaves in G.events what is heard: ['sound', name, loud, side]. A foot that comes down is
                       heard as step.NAME (NAME = the kind of ground, or its "step"), and as step when there is no such sound
     Game.view()       what Draw.draw shows: World.view() and whatever the game adds: things, lamps, bits, puffs; face = a canvas as big as
                       Draw.view (in cells) with the game's own interface, or null
     Game.press(key)   a key went down: left, right, up, down, act (space, enter, a tap), tool (X, shift)
     Game.buttons      the keys that also get a button for the finger, for example ['act', 'tool']
     Game.hint         false when the game itself tells which keys walk; otherwise the page shows them until the first step
   World has the rest: World.hero, World.people, World.body and World.go (somebody else who walks), World.path and World.toward (who finds
   his way by himself), World.stand (can a foot be here), World.walls (what stands there only for a while), World.puff, World.map.places. */
const Game = (() => {
  const G = { events: [] }; let fade = 0, to = null;

  function begin(how = {}) { const maps = Main.files.maps; fade = how.map ? 0 : 1; to = null; G.events = []; World.enter(how.map || maps.first, how.at, how.face); }
  function step() {
    G.events = World.step({ held: !!to }); if (to) { fade = Math.min(1, fade + .05); if (fade === 1) { World.enter(to.to, to.at, to.face); to = null; } return; }
    fade = Math.max(0, fade - .04); const h = World.hero; for (const e of World.map.exits) if (Main.files.maps.maps.includes(e.to) && h.x >= e.box[0] && h.y >= e.box[1] && h.x <= e.box[2] && h.y <= e.box[3]) to = e;
  }
  function view() { return World.view({ fade: fade * fade * (3 - 2 * fade) }); }
  return { G, begin, step, view, buttons: [], get leaving() { return !!to; } };
})();
