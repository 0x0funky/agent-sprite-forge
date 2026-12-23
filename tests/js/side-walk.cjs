// Plays a street of side_view.py without a browser: the page's own world.js and pilot.js and a game, with stand-ins for picture, sound
// and page. node side-walk.cjs ASSETS GAME.js DATA.json  (DATA: {town, at, job})  -> the pilot's messages, a line of JSON each.
'use strict';
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const [assets, game, data] = process.argv.slice(2), told = JSON.parse(fs.readFileSync(data, 'utf8')), read = name => fs.readFileSync(path.join(assets, name), 'utf8');
const world = vm.createContext({
  console: { error() { }, log() { } }, performance, setTimeout, Promise, told, addEventListener() { },
  fetch: async (url, o) => { if (url === '/say') process.stdout.write(o.body + '\n'); else if (url.startsWith('/frame/')) process.stdout.write(JSON.stringify({ kind: 'frame', name: url.slice(7) }) + '\n'); return { json: async () => told.job }; },
});
vm.runInContext(`
const shown = new Set(), heard = new Set(); let bits = 0;
const Draw = { quality: 2, missing: new Set(), gl: { getExtension: () => null, getError: () => 0, bindFramebuffer() { }, readPixels() { } }, draw(s) {
  for (const v of [s.camera.x, s.camera.z, s.camera.view, s.time]) if (!Number.isFinite(v)) throw Error('the camera has no place');
  for (const d of s.drawn) { if (d.picture && !(d.picture in told.at)) Draw.missing.add(d.picture); if (d.picture) shown.add(d.picture); for (const k of ['x', 'y', 'z']) if (!Number.isFinite(d[k])) throw Error((d.picture || 'something') + ' has no place'); } bits = Math.max(bits, s.drawn.filter(d => d.spark).length); } };
const Sound = { missing: new Set() }, Record = { picture: () => '' };
const Main = { ready: Promise.resolve(), files: { cast: { at: told.at } }, size() { }, show() { Draw.draw(World.air(Game.view())); } };`, world);
vm.runInContext(read('world.js') + '\n' + fs.readFileSync(game, 'utf8') + `
World.start(told.town); { const step = Game.step; Object.defineProperty(Game, 'step', { value: () => { step(); for (const e of Game.G.events) heard.add(e[1]); } }); }`, world);
vm.runInContext(read('pilot.js').replaceAll("await say({ kind: 'done'", "await say({ kind: 'shown', shown: [...shown].sort(), heard: [...heard].sort(), bits }); await say({ kind: 'done'"), world);
