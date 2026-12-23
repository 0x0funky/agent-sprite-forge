// Plays the maps of top_down.py without a browser: the page's own world.js and pilot.js and a game, with stand-ins for picture, sound
// and page. node top-walk.cjs ASSETS GAME.js DATA  (DATA: the folder pack wrote, with a job.json beside it)  -> the pilot's messages, a line of JSON each.
'use strict';
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm'), zlib = require('node:zlib');
const [assets, game, data, asked] = process.argv.slice(2), read = name => fs.readFileSync(path.join(assets, name), 'utf8'), files = {}, job = JSON.parse(fs.readFileSync(asked, 'utf8'));
for (const name of fs.readdirSync(data)) if (name.endsWith('.json')) files[name.slice(0, -5)] = JSON.parse(fs.readFileSync(path.join(data, name), 'utf8')); else if (name.endsWith('.z')) files[name.slice(0, -2)] = new Uint8Array(zlib.inflateSync(fs.readFileSync(path.join(data, name))));
const hazy = new Uint8Array(256 * 256 * 4).map((_, i) => 128 + 90 * Math.sin((i >> 2) % 256 / 256 * 6.2832) * Math.cos((i >> 10) / 256 * 6.2832));
const world = vm.createContext({
  console: { error() { }, log() { } }, performance, setTimeout, setInterval, clearInterval, Promise, files, job, addEventListener() { },
  document: { createElement: () => ({ getContext: () => ({ drawImage() { }, getImageData: () => ({ data: hazy }) }) }) },
  fetch: async (url, o) => { if (url === '/say') process.stdout.write(o.body + '\n'); else if (url.startsWith('/frame/')) process.stdout.write(JSON.stringify({ kind: 'frame', name: url.slice(7) }) + '\n'); return { json: async () => job }; },
});
vm.runInContext(`
const shown = new Set(), heard = new Set(), air = { most: 0 };
const Draw = { view: [213, 120], rows: 120, missing: new Set(), land() { }, gl: { getExtension: () => null, getError: () => 0, bindFramebuffer() { }, readPixels() { } }, draw(v) {
  for (const n of [v.x, v.y, v.t]) if (!Number.isFinite(n)) throw Error('the camera has no place');
  for (const d of [...v.things, ...v.bits, ...v.puffs]) for (const k of ['x', 'y']) if (!Number.isFinite(d[k])) throw Error((d.s || 'something in the air') + ' has no place');
  for (const d of v.things) if (d.s in files.sprites) shown.add(d.s); else Draw.missing.add(d.s); air.most = Math.max(air.most, v.bits.length); } };
const Sound = { missing: new Set() }, Record = { picture: () => '' };
const Main = { ready: Promise.resolve(), files, size() { }, show() { Draw.draw(Game.view()); } };`, world);
vm.runInContext(read('world.js') + '\n' + fs.readFileSync(game, 'utf8') + `
World.start(files); { const step = Game.step; Object.defineProperty(Game, 'step', { value: () => { step(); for (const e of Game.G.events) heard.add(e[1]); } }); }`, world);
vm.runInContext(read('pilot.js').replaceAll("await say({ kind: 'done'", "await say({ kind: 'shown', shown: [...shown].sort(), heard: [...heard].sort(), air: air.most }); await say({ kind: 'done'"), world);
