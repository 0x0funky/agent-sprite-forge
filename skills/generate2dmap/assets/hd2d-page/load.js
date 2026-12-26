'use strict';
/* Everything the page needs is inside the page: pictures, light, sounds and numbers as text, each in its own <script id="d-NAME">. */
const Load = (() => {
  const KIND = { avif: 'image/avif', webp: 'image/webp', png: 'image/png' };
  function bytes(name) {
    const place = document.getElementById('d-' + name), text = atob(place.textContent.trim()), out = new Uint8Array(text.length); place.remove();
    for (let i = 0; i < text.length; i++) out[i] = text.charCodeAt(i); return out;
  }
  const inflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
  async function one(name) {
    const b = bytes(name), kind = name.split('.').pop();
    /* a transparency only says "there" or "not there": Safari turns the colour of a fully clear dot to black, so numbers have pictures of their own */
    if (KIND[kind]) return createImageBitmap(new Blob([b], { type: KIND[kind] }), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' });
    if (kind === 'json') return JSON.parse(new TextDecoder().decode(b));
    return kind === 'z' ? inflate(b) : b;
  }
  /* -> {name without its ending: picture, numbers or bytes} */
  async function all(progress) {
    const names = [...document.querySelectorAll('script[id^="d-"]')].map(e => e.id.slice(2)), out = {}; let done = 0;
    await Promise.all(names.map(async name => { out[name.replace(/\.\w+$/, '')] = await one(name); progress?.(++done / names.length); })); return out;
  }
  return { all };
})();
