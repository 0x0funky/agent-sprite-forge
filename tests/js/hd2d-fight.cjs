// Plays a fight of an HD-2D page without a browser: the page's own rules.js and pilot.js, with stand-ins for picture, boards, sound
// and page. node hd2d-fight.cjs ASSETS FIGHT.js DATA.json  (DATA: {stage, art, job})  -> the pilot's messages, a line of JSON each.
'use strict';
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const [assets, fight, data] = process.argv.slice(2), told = JSON.parse(fs.readFileSync(data, 'utf8')), read = name => fs.readFileSync(path.join(assets, name), 'utf8');
const KEYS = { Space: 'ok', KeyX: 'block', ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down', Enter: 'ok' }, stage = JSON.stringify(told.stage), art = JSON.stringify(told.art);
const world = vm.createContext({
  console: { error() { }, log() { } }, performance, setTimeout, Promise, told,
  addEventListener() { }, KeyboardEvent: class { constructor(kind, o) { Object.assign(this, o); } },
  fetch: async (url, o) => { if (url === '/say') process.stdout.write(o.body + '\n'); return { json: async () => told.job }; },
});
world.window = world;
world.dispatchEvent = e => vm.runInContext(`Rules.key(${JSON.stringify(KEYS[e.code])})`, world);
vm.runInContext(read('picture.js').replace('const Picture =', 'const Drawn =') + '\n' + read('rules.js') + '\n' + fs.readFileSync(fight, 'utf8') + `
Rules.begin({ stage: ${stage}, art: ${art} }); Rules.fresh();
const Picture = { size() { }, quality: 2, edge: () => 0, wait() { }, pixels: () => '', missing: new Set(), gl: { getExtension: () => null } }, Boards = { language: '' }, Sound = { missing: new Set() }, shown = new Set();
const Main = { ready: Promise.resolve(), files: {}, tick() { Rules.step(); if (Rules.G.over) Rules.fresh(); if (Rules.G.n % 4 === 0) this.show(); },
  show() { const s = Rules.view(); for (const d of s.drawn) { if (d.picture && !told.art.at[d.picture]) Picture.missing.add(d.picture); if (d.picture) shown.add(d.picture); for (const k of ['x', 'y', 'z']) if (!Number.isFinite(d[k])) throw Error(d.picture + ' has no place'); } } };`, world);
vm.runInContext(read('pilot.js').replaceAll("await say({ kind: 'done'", "await say({ kind: 'shown', shown: [...shown].sort() }); await say({ kind: 'done'"), world);
