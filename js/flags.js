// Flags (tools/build_flags.py, data/flags/): the flag of each state in each year it is on the map, as a large
// badge under the state's name and larger still in the click panel; and today's country's flag, small, after
// the name (what that land is now). Badge images are loaded one by one for the states that show one.
import { tx } from './i18n.js';
import { getJSON, dataUrl } from './data.js';
import { h } from './ui.js';
import { formatYear } from './year.js';

let idx = null;
export const loadFlagColors = () => getJSON('flags/colors.json');
export const loadFlags = () => getJSON('flags/index.json').then((d) => (idx = d));

const fileTitle = (f) => f.replace(/\.(svg|png|jpe?g|gif)$/i, '');
const commonsUrl = (f) => 'https://commons.wikimedia.org/wiki/File:' + encodeURIComponent(f.replace(/ /g, '_'));

/** The flag of a map state in a year: {id, from, to, flags, item, note, file, lic, by} or null. */
export function flagFor(name, year) {
  const rs = idx?.s?.[name];
  if (!rs) return null;
  for (const r of rs) {
    if (r[0] <= year && year <= r[1]) {
      const f = idx.f[r[2]];
      return { id: r[2], from: r[0], to: r[1], flags: r[3] || '', item: r[4], note: r[5] != null ? idx.n[r[5]] : null, file: f[0], lic: f[1], by: f[2] || '' };
    }
  }
  return null;
}

/** The coverage of the flags (data/flags/index.json stats): {states, flags, coverage: {era: [with a flag, drawn]}}. */
export const flagStats = () => idx?.stats || null;

/** A coat of arms for a state with no flag at all (Wikidata P94 on the state's own item), or null. */
export function emblemFor(name) {
  const e = idx?.e?.[name];
  if (!e) return null;
  const f = idx.f[e[0]];
  return { id: e[0], item: e[1], file: f[0], lic: f[1], by: f[2] || '' };
}

// ---- today's countries' flags: a small atlas (data/flags/now.webp from now.png, tools/make_now_flags.cjs and
// tools/make_webp.py), 48 pixels high
let NOW = null, nowImg = null, nowLoading = null;
const loadImage = (url) => new Promise((res, rej) => {
  const im = new Image();
  if (new URL(url, location.href).origin !== location.origin) im.crossOrigin = 'anonymous';
  im.onload = () => res(im); im.onerror = rej; im.src = url;
});
export function loadNow() {
  nowLoading ||= Promise.all([getJSON('flags/now.json'), loadImage(dataUrl('flags/now.webp'))])
    .then(([d, im]) => { NOW = d; nowImg = im; return d; })
    .catch((e) => { nowLoading = null; throw e; });
  return nowLoading;
}
/** The name of one of today's countries by ISO code, or null (also null until loadNow() has finished). */
export const nowName = (iso) => NOW?.n?.[iso] || null;
/** Today's flag of a country as an element `px` pixels high (a piece of the atlas), or null. */
export function nowFlag(iso, px = 18) {
  const r = NOW?.a?.[iso];
  if (!r || !nowImg) return null;
  const k = px / r[3];
  return h('span.nowflag', { role: 'img', 'aria-label': tx`Flag of ${NOW.n[iso] || iso}`, title: tx`Today: ${NOW.n[iso] || iso}`,
    style: `width:${Math.round(r[2] * k)}px;height:${px}px;background-image:url("${dataUrl('flags/now.webp')}");background-size:${nowImg.naturalWidth * k}px auto;background-position:${-r[0] * k}px ${-r[1] * k}px` });
}

// ---- flags on the map. Two kinds of image, both drawn here with rounded corners and a thin light frame:
//   flag-<id>   the flag of a state at the time, large, under its name (data/flags/w/<id>.webp, made from
//               data/flags/b/<id>.png by tools/make_webp.py)
//   now-<ISO>   today's country's flag, small, after the name (from the atlas above)
export const BADGE_H = 26;      // CSS pixels: the height of a flag-<id> image at icon-size 1
const RATIO = 2;
/** A flag drawn into a rounded card: ImageData of (w + 2 pad) x (h + 2 pad) device pixels. */
function card(cx, img, sx, sy, sw, sh, hpx, { frame = 2, radius = 5 } = {}) {
  const hh = hpx * RATIO, w = Math.max(hh * 0.9, Math.min(hh * 2.1, Math.round((sw / sh) * hh)));
  const W = Math.round(w) + 2 * frame, H = hh + 2 * frame;
  cx.canvas.width = W; cx.canvas.height = H;
  const rr = (x, y, ww, h2, r) => { cx.beginPath(); cx.moveTo(x + r, y); cx.arcTo(x + ww, y, x + ww, y + h2, r); cx.arcTo(x + ww, y + h2, x, y + h2, r); cx.arcTo(x, y + h2, x, y, r); cx.arcTo(x, y, x + ww, y, r); cx.closePath(); };
  // the frame: white with a faint dark rim, so the flag stands off any colour of land
  rr(0, 0, W, H, radius + frame); cx.fillStyle = 'rgba(15, 20, 28, 0.55)'; cx.fill();
  rr(1, 1, W - 2, H - 2, radius + frame - 1); cx.fillStyle = '#ffffff'; cx.fill();
  cx.save();
  rr(frame, frame, W - 2 * frame, H - 2 * frame, radius); cx.clip();
  cx.imageSmoothingEnabled = true; cx.imageSmoothingQuality = 'high';
  cx.drawImage(img, sx, sy, sw, sh, frame, frame, W - 2 * frame, H - 2 * frame);
  cx.restore();
  return cx.getImageData(0, 0, W, H);
}
const scratch = () => document.createElement('canvas').getContext('2d', { willReadFrequently: true });

/** The width in CSS pixels of the image 'now-<ISO>' (as card() below draws it), or 0 when there is none. */
export function nowChipWidth(iso) {
  const r = NOW?.a?.[iso];
  if (!r) return 0;
  const hh = 11 * RATIO;
  return (Math.round(Math.max(hh * 0.9, Math.min(hh * 2.1, Math.round((r[2] / r[3]) * hh)))) + 4) / RATIO;
}

/** Add today's flags to the map as images 'now-<ISO>' (once): 13 CSS pixels high with the frame, about the
 *  height of a capital letter of a name (MapLibre draws an image inside a text at its own size). */
export async function addNowImages(map) {
  await loadNow();
  const cx = scratch();
  for (const [iso, [x, y, w, hh]] of Object.entries(NOW.a)) {
    const nm = 'now-' + iso;
    if (!map.hasImage(nm)) map.addImage(nm, card(cx, nowImg, x, y, w, hh, 11, { frame: 2, radius: 3 }), { pixelRatio: RATIO });
  }
  cx.canvas.width = cx.canvas.height = 0;   // released at once: iOS counts canvas memory until a canvas is collected
}

const big = new Map();   // flag id -> Promise (its image is on the map)
/** Add the large flag images that a set of badge features needs (each once; a flag that fails to load is left out). */
export function ensureBadgeImages(map, features) {
  const ids = [...new Set(features.map((f) => f.properties.id))].filter((nm) => !map.hasImage(nm));
  return Promise.all(ids.map((nm) => {
    if (!big.has(nm)) {
      const p = loadImage(dataUrl(`flags/w/${nm.slice(5)}.webp`)).then((img) => {
        if (map.hasImage(nm)) return;
        const cx = scratch();
        map.addImage(nm, card(cx, img, 0, 0, img.naturalWidth, img.naturalHeight, BADGE_H, { frame: 3, radius: 6 }), { pixelRatio: RATIO });
        cx.canvas.width = cx.canvas.height = 0;
      });
      p.catch(() => big.delete(nm));
      big.set(nm, p);
    }
    return big.get(nm).catch(() => {});
  }));
}

const MIN_PX2 = 900;      // a badge shows once the state covers about 30 by 30 pixels
/** Badge points for a prepared map document: [{type:'Feature', ...}] with properties
 *  id (image), k ('s' state, 'e' empire at world zoom, 'p' part when zoomed in), a (area), zm (smallest
 *  zoom at which the state is large enough), r (rank by area among the badges of its zoom range). */
export function badgeFeatures(doc, year, emp) {
  if (!idx || !doc?.groups) return [];
  const pols = doc.polities;
  const out = [];
  const zmin = (a, lat) => Math.log2((40075 * Math.sqrt(MIN_PX2)) / (512 * Math.max(0.2, Math.cos((lat * Math.PI) / 180)) * Math.sqrt(Math.max(a, 1))));
  // o: how far below the label point: 2 for a name that wraps onto two lines, 0 else
  const add = (k, f, at, a, n, label = n) => out.push({ type: 'Feature', geometry: { type: 'Point', coordinates: at },
    properties: { id: 'flag-' + f.id, k, a, zm: Math.round(zmin(a, at[1]) * 100) / 100, n, re: 9999, rp: 9999,
      o: label.length > 10 && /\s/.test(label) ? 2 : 0 } });
  for (const g of doc.groups) {
    if (g.kind === 'region' || !g.at) continue;
    if (g.kind === 'state') {
      const p = pols[g.members[0]];
      if (p.under && !p.s) continue;
      const f = flagFor(p.n, year);
      if (f) add('s', f, g.at, g.area, p.n, p.ln || p.n);
      continue;
    }
    // an empire: its ruling state's flag at world zoom; each part with a flag of its own when zoomed in
    const ms = g.members.map((k) => pols[k]);
    const core = ms.find((p) => p.core);
    const coreName = core?.n || emp?.empires?.[g.id]?.core?.find((n) => flagFor(n, year));
    const fe = coreName && flagFor(coreName, year);
    if (fe) add('e', fe, g.at, g.area, coreName, g.name);
    for (const p of ms) {
      if (!p.l) continue;
      const f = flagFor(p.n, year);
      if (f) add('p', f, p.l, p.a, p.n);
    }
  }
  // ranks: world zoom (states and empires) and zoomed in (states and parts)
  for (const set of [['s', 'e'], ['s', 'p']]) {
    const fs = out.filter((f) => set.includes(f.properties.k)).sort((a, b) => b.properties.a - a.properties.a);
    fs.forEach((f, i) => { f.properties['r' + set[1]] = i; });
  }
  return out;
}

// ---- the click panel
/** The flag block of a territory or empire panel for the state `name` in `year`. */
export async function flagBlock(name, year, { label = null } = {}) {
  try { await loadFlags(); } catch { return null; }
  const f = flagFor(name, year);
  const box = h('div.flagbox');
  if (f) {
    const notes = [];
    if (f.flags.includes('s')) notes.push(tx('A royal banner or standard: the state had no national flag.'));
    if (f.flags.includes('u')) notes.push(tx('Uncertain: not an official national flag, or the source gives no dates (dated from the file name).'));
    box.append(
      h('img.flagbig', { src: dataUrl(`flags/w/${f.id}.webp`), alt: fileTitle(f.file), loading: 'lazy', decoding: 'async', width: 132, height: 85 }),
      h('div.flagtext', null,
        h('p.flagname', null, fileTitle(f.file)),
        h('p.muted', null, `${label || name}, shown for ${formatYear(f.from)}${f.to !== f.from ? tx` to ${formatYear(f.to)}` : ''}`),
        f.note ? h('p.note', null, f.note) : null,
        notes.length ? h('p.note.flagwarn', null, notes.join(' ')) : null,
        /^redrawn/.test(f.lic) ? h('p.note.flagwarn', null, tx('Redrawn from description: Wikimedia Commons would not serve this image, so it was drawn here from the published description of its design (a simple geometric flag).')) : null,
        h('p.note', null, h('a', { href: commonsUrl(f.file), target: '_blank', rel: 'noopener' }, /^redrawn/.test(f.lic) ? tx('The original on Wikimedia Commons') : tx('Wikimedia Commons')),
          /^redrawn/.test(f.lic) ? tx(' · redrawn from description') : ` · ${f.lic}${f.by ? ', ' + f.by : ''}`,
          /^Q\d+$/.test(f.item) ? [' · ', h('a', { href: `https://www.wikidata.org/wiki/${f.item}#P41`, target: '_blank', rel: 'noopener' }, tx('Wikidata'))] : tx(' · curated'))));
    return box;
  }
  const e = emblemFor(name);
  if (e) {
    box.append(h('img.flagbig.emblem', { src: dataUrl(`flags/w/${e.id}.webp`), alt: fileTitle(e.file), loading: 'lazy', decoding: 'async', width: 96, height: 96 }),
      h('div.flagtext', null,
        h('p.flagname', null, h('span.unver', null, tx('emblem, not a flag')), ' ', fileTitle(e.file)),
        h('p.note', null, tx('No flag is recorded for this state. This is the coat of arms Wikidata gives for it, undated.')),
        h('p.note', null, h('a', { href: commonsUrl(e.file), target: '_blank', rel: 'noopener' }, tx('Wikimedia Commons')), ` · ${e.lic}${e.by ? ', ' + e.by : ''}`)));
    return box;
  }
  return null;   // no flag recorded: nothing is shown
}
