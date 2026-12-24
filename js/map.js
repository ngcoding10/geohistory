// The map: MapLibre GL with only our own data (no tile servers). Globe and flat views; territories filled by
// ruling power; empires drawn as one at world zoom and as their parts when zoomed in; peoples without a state
// as soft regional tints; a sea layer above the territories so that every coast is the same crisp line;
// year changes that animate only the land that changed hands (no whole-map cross-fade: borders snap, each
// changed piece settles in calmly, sweeping out from its new owner); each state one solid colour, with its flag
// of the time under its name and today's country's flag after it (js/flags.js; the older flag fill of
// js/flagfill.js only with ?fill=flag); US states and colonies; occupation hatching; war markers; event markers.
import { tx, LANG } from './i18n.js';
import { typeColor, TYPES } from './types.js';
import { tones, hexToLch, lchToHex } from './groups.js';
import { makeAreaTest } from './geo.js';
import { runSliced, runSync, wantFrames, holdFrames } from './steps.js';
import { MOVE_FULL } from './prepare.js';
import { direction, arrow, sweepSteps, areaIndex, mercY as amercY, unmercY } from './advance.js';
import { loadFills, fillsReady, fillsOf, ensureImages, extentFor, extentOk, paint, flagTile, setCanvasCap, canvasCap, setFlagPaper, mx, my } from './flagfill.js';

// Large GeoJSON goes to the map's worker as a file (a blob: URL) that the worker reads and parses itself. Handed
// over as an object, it is deep-copied on the main thread first (about 200 ms for a map of the 20th century on a
// laptop, longer on a phone), which stalls whatever is moving on screen; the next map is handed over while a change
// is still running. The text is written a few features at a time, with frames drawn in between (js/steps.js).
// MapLibre's worker does not fetch a blob: URL itself: it asks the page to, and the page then parses the file and
// deep-copies the result back to the worker, the very stall this avoids. So the workers get a protocol of their own,
// ghblob://<blob URL>, with which they fetch and parse the file themselves. And a worker sends a GeoJSON it loaded
// from a URL back to the page whole (for getData(), which this site does not use), where it is copied in again on
// the main thread (about 280 ms for a map of the 20th century here): for these files it keeps it. (MapLibre 5.23
// internals, looked for and left alone when not found.) Without the protocol the object goes as it is.
const WORKER_BLOB = `self.addProtocol('ghblob', (p, ac) => fetch(p.url.slice(9), { signal: ac.signal })
  .then((r) => { if (!r.ok) throw new Error('ghblob ' + r.status); return r.json(); }).then((data) => ({ data })));
(() => {
  const a = self.worker && self.worker.actor, h = a && a.messageHandlers && a.messageHandlers.LD;
  if (typeof h !== 'function') return;
  a.messageHandlers.LD = (id, q, ac) => Promise.resolve(h(id, q, ac)).then((r) => {
    if (r && r.data && q && q.request && /^ghblob:/.test(q.request.url)) delete r.data;
    return r;
  });
})();`;
let blobProto = null;
const blobProtocol = () => (blobProto ||= (async () => {
  if (typeof Blob === 'undefined' || !URL.createObjectURL || !maplibregl?.importScriptInWorkers) return false;
  const url = URL.createObjectURL(new Blob([WORKER_BLOB], { type: 'text/javascript' }));
  try { await maplibregl.importScriptInWorkers(url); return true; } catch (e) { console.warn('ghblob', e); return false; } finally { URL.revokeObjectURL(url); }
})());
// Each slice's text goes into a Blob of its own within the slice (one Blob of all the text, made at the end, was
// one long step); the Blob of those Blobs is quick. A large country is written a ring at a time, and a long ring
// a few thousand points at a time (one empire's outline as one string was a step of 15 ms and more).
const RUN = 4000;
// The text of a shape's coordinates is kept with the shape: shapes are shared by the maps of many years (js/data.js),
// and so are the lines of a piece (js/outline.js), so the next year's map writes only what is new (playing from
// 1985, writing the maps out was half the work of the changes). Kept for the shapes written last, up to TEXT_KEEP
// characters (the shapes of one map of the 1990s are about 4 million). The text of a large shape is kept as a Blob:
// a Blob made of Blobs refers to them, and copying the text into Blobs again was most of what was left; a small
// one as text (a Blob each for thousands of small shapes would cost more than it saves).
const TEXT_KEEP = 12e6, BLOB_OWN = 16384;
const texts = new Map();   // coordinates -> [their text (Blob, or the pieces of it), its length]; written last at the end
let textChars = 0;
function keepText(c, pieces, len) {
  texts.set(c, [len >= BLOB_OWN ? new Blob(pieces) : pieces, len]);
  textChars += len;
  for (const [q, v] of texts) {
    if (textChars <= TEXT_KEEP || q === c) break;
    texts.delete(q);
    textChars -= v[1];
  }
}
function* jsonParts(features, keep = false) {
  const blobs = [];
  let parts = ['{"type":"FeatureCollection","features":['];
  let n = 0;
  let cap = null, capLen = 0;   // (the text of the shape being written, to keep)
  const put = (t) => { parts.push(t); n += t.length; if (cap) { cap.push(t); capLen += t.length; } };
  const putKept = (k) => { if (k[0] instanceof Blob) { parts.push(k[0]); n += k[1]; } else for (const t of k[0]) put(t); };
  const full = () => {
    if (n <= 100000) return false;
    blobs.push(new Blob(parts)); parts = []; n = 0;
    return true;
  };
  function* coords(c) {
    if (!c.length || typeof c[0] === 'number') { put(JSON.stringify(c)); return; }
    if (typeof c[0][0] === 'number') {
      // a ring or line: its points, a run at a time
      if (c.length <= RUN) { put(JSON.stringify(c)); if (full()) yield; return; }
      put('[');
      for (let a = 0; a < c.length; a += RUN) {
        put((a ? ',' : '') + JSON.stringify(c.slice(a, a + RUN)).slice(1, -1));
        if (full()) yield;
      }
      put(']');
      return;
    }
    put('[');
    for (let i = 0; i < c.length; i++) { if (i) put(','); yield* coords(c[i]); }
    put(']');
  }
  for (let i = 0; i < features.length; i++) {
    const f = features[i], g = f.geometry;
    put((i ? ',' : '') + '{"type":"Feature"' + (f.id != null ? ',"id":' + JSON.stringify(f.id) : '')
      + ',"properties":' + JSON.stringify(f.properties ?? {}) + ',"geometry":');
    if (g?.coordinates) {
      const c = g.coordinates;
      put('{"type":' + JSON.stringify(g.type) + ',"coordinates":');
      const kept = keep && typeof c[0] !== 'number' ? texts.get(c) : null;
      if (kept) {
        texts.delete(c); texts.set(c, kept);
        putKept(kept);
      } else if (!keep || typeof c[0] === 'number') yield* coords(c);
      else {
        cap = []; capLen = 0;
        yield* coords(c);
        keepText(c, cap, capLen);
        cap = null;
      }
      put('}}');
    } else put(JSON.stringify(g ?? null) + '}');
    if (full()) yield;
  }
  put(']}');
  blobs.push(new Blob(parts));
  return blobs;
}
// (a collection with fewer points than this goes over as it is: the copy is quick)
const BLOB_MIN = 2500;
const bigger = (features, n) => {
  let k = 0;
  const walk = (c) => { if (typeof c[0] === 'number') k++; else if (typeof c[0]?.[0] === 'number') k += c.length; else for (const x of c) { walk(x); if (k >= n) return; } };
  for (const f of features) { if (f.geometry?.coordinates) walk(f.geometry.coordinates); if (k >= n) return true; }
  return false;
};
/** `keep`: the shapes are a map's own (shared from year to year), and the text of each is kept for the next time. */
async function setFeatures(src, features, keep = false) {
  if (!bigger(features, BLOB_MIN) || !(await blobProtocol())) return src.setData({ type: 'FeatureCollection', features }, true);
  const url = URL.createObjectURL(new Blob(await runSliced(jsonParts(features, keep)), { type: 'application/json' }));
  try { await src.setData('ghblob://' + url, true); } finally { setTimeout(() => URL.revokeObjectURL(url), 1000); }
}

const maplibregl = window.maplibregl;
// (setFilter without MapLibre's check: the check makes a copy of the whole style every time, several ms with this
// many layers, and our filters are of a few fixed shapes)
const NV = { validate: false };
const reduceMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
export const isDark = () => document.documentElement.dataset.theme === 'dark'
  || (document.documentElement.dataset.theme !== 'light' && window.matchMedia('(prefers-color-scheme: dark)').matches);

const COLORS = {
  light: { sea: '#cfe2f0', seaLine: '#9dbdd2', lake: '#d9e9f4', land: '#f0eee8', line: '#ffffff', inner: '#ffffff', edge: '#ffffff', uline: '#b3ac9c',
    text: '#111111', textPart: '#111111', textUnder: '#4a4a4a', textSea: '#7d9bb0',
    us: '#3d4652', modern: '#1d4f91', sel: '#111827', marker: '#ffffff', cluster: '#1f2937', clusterText: '#ffffff' },
  dark: { sea: '#17222e', seaLine: '#2c4257', lake: '#1b2937', land: '#2a2f38', line: '#f4f7fa', inner: '#f4f7fa', edge: '#f4f7fa', uline: '#5b6470',
    text: '#f4f4f4', textPart: '#f4f4f4', textUnder: '#c2c8d0', textSea: '#5b7389',
    us: '#e8edf4', modern: '#9cc3ef', sel: '#ffffff', marker: '#10161d', cluster: '#f3f5f8', clusterText: '#1b2430' },
};
/** The colour of the map's pale, italic names (peoples, regions, rough borders); the key's sample name uses it. */
export const underInk = (dark) => COLORS[dark ? 'dark' : 'light'].textUnder;
// map labels: Inter (tools/make_glyphs.cjs), one weight per role. State and empire names are bold, black on
// light land and white on dark land, with no halo.
const POWER = ['Atlas Sans Bold'];          // empires and major powers, in capitals
const STATE_F = ['Atlas Sans Bold'];        // ordinary states and the parts of empires
const ITALIC = ['Atlas Sans Italic'];       // peoples, sketch regions, US states and colonies
const SEA_F = ['Atlas Sans Light Italic'];  // oceans and seas
const SANS = ['Noto Sans Regular'];
const BADGE_EM = 16;      // the text size of the flag badges' layers: their offsets are in these ems
const NONE = ['==', ['get', 'id'], '__none'];
const EMPTY = { type: 'FeatureCollection', features: [] };
export const SLOTS = 7;
const STACKS = ['A', 'B', 'C'];   // one shown, one leaving (only its changed land, on top), one being loaded with the next map
export const Z_SPLIT = 3.2;    // above this zoom an empire is drawn as its parts
const Z_PEOPLES = 3.4;         // above this zoom peoples are drawn one by one instead of as regions
// Lines (one rule for the whole map): every outline of a state is the same thin line in one colour (white by
// day, near-black at night), BORDER_W wide, whatever lies beyond it: another state, land of no state or the sea
// (there the sea covers its outer half). Lines inside an empire are the same line, thinner, zoomed in only. The
// coast is one soft line of EDGE_W; peoples a light hairline, zoomed in only.
const BORDER_W = ['interpolate', ['linear'], ['zoom'], 1, 1.5, 4, 2.3, 7, 3.2];
const EDGE_W = ['interpolate', ['linear'], ['zoom'], 1, 1, 4, 1.5, 7, 2];
const COVER_W = ['interpolate', ['linear'], ['zoom'], 1, 2.7, 4, 3.7, 7, 4.9];   // a border overrun by an advance, covered
// Outlines are simplified by MapLibre per zoom to about this many screen pixels (tile pixels of 512): the borders
// are as detailed as the data when zoomed in and smooth at world zoom. Pieces smaller than this squared are
// left out at that zoom (fill and line), and the outline of a piece smaller than SPECK square pixels on screen
// is not drawn (a fat outline round a speck reads as a blot).
const TOLERANCE = 1.4;
const SPECK = 20;
const EDGE_OP = 0.9;
/** A line width that is `w(z)` at zoom z, and 0 (no line) for the outline of a piece under SPECK square pixels.
 *  The rule is in the width, which is set once, and not in the opacity, which _mode() switches on and off: a
 *  data-driven paint value that is changed makes MapLibre cut the whole stack again in its worker and hand all of
 *  it to the page again, and that happened at the start of every change. */
const unlessSpeck = (w) => ['interpolate', ['linear'], ['zoom'],
  ...Array.from({ length: 19 }, (_, i) => i / 2).flatMap((z) => [z, ['case', ['<', ['get', 'pa'], SPECK / 4 ** z], 0, w(z)]])];
/** The value of ['interpolate', ['linear'], ['zoom'], z0, v0, z1, v1, ...] at zoom z. */
const atZoom = (e, z) => {
  const st = e.slice(3);
  if (z <= st[0]) return st[1];
  for (let i = 2; i < st.length; i += 2) if (z <= st[i]) return st[i - 1] + ((st[i + 1] - st[i - 1]) * (z - st[i - 2])) / (st[i] - st[i - 2]);
  return st[st.length - 1];
};
const INNER_W0 = ['interpolate', ['linear'], ['zoom'], Z_SPLIT, 1.1, 7, 1.8];
const LINE_W = unlessSpeck((z) => Math.round(atZoom(BORDER_W, z) * 1000) / 1000);        // borders and open edges of the stacks
const INNER_W = unlessSpeck((z) => Math.round(atZoom(INNER_W0, z) * 1000) / 1000);       // lines inside an empire
const INNER_OP = ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, 0, Z_SPLIT + 0.4, 0.7];

const SEAS = [
  [tx('Atlantic Ocean'), -38, 30, 0], [tx('Atlantic Ocean'), -18, -25, 0], [tx('Pacific Ocean'), -150, 15, 0], [tx('Pacific Ocean'), -125, -30, 0], [tx('Pacific Ocean'), 165, 22, 0],
  [tx('Indian Ocean'), 78, -22, 0], [tx('Arctic Ocean'), 0, 82, 0], [tx('Southern Ocean'), 60, -62, 0], [tx('Southern Ocean'), -120, -62, 0],
  [tx('Mediterranean Sea'), 18.5, 34.6, 2.6], [tx('Caribbean Sea'), -75, 15, 2.6], [tx('Arabian Sea'), 64, 15.5, 2.6], [tx('Bay of Bengal'), 88.5, 14, 2.6],
  [tx('South China Sea'), 114.5, 13, 2.6], [tx('Gulf of Mexico'), -91, 25, 3], [tx('Black Sea'), 34.5, 43.3, 3], [tx('North Sea'), 3, 56.3, 3.2], [tx('Baltic Sea'), 19.5, 57.3, 3.6],
  [tx('Caspian Sea'), 50.7, 41.5, 3.4], [tx('Red Sea'), 38.3, 20.3, 3.6], [tx('Persian Gulf'), 51.7, 26.8, 4], [tx('Sea of Japan'), 135, 40, 3.2], [tx('Bering Sea'), -178, 58, 2.6],
  [tx('Hudson Bay'), -86, 60, 2.8], [tx('Tasman Sea'), 161, -38, 2.8], [tx('Coral Sea'), 155, -17, 3], [tx('Norwegian Sea'), 2, 67, 2.8], [tx('Gulf of Guinea'), 2, 1.5, 3],
  [tx('Sea of Okhotsk'), 149, 54, 2.8], [tx('East China Sea'), 125, 29, 3.4], [tx('Labrador Sea'), -54, 58, 3], [tx('Mozambique Channel'), 41, -18, 3.4],
];

export class HistoryMap extends EventTarget {
  constructor(el) {
    super();
    this.el = el;
    this.active = 'A';
    this.snapshotYear = null;
    this.usDate = null;
    this.selK = null;
    this.selG = null;
    this.ready = false;
  }

  init({ projection = 'globe', center = [10, 30], zoom = 1.4 } = {}) {
    const c = isDark() ? COLORS.dark : COLORS.light;
    this.c = c;
    this.dark = isDark();
    const glyphs = new URL('../fonts/{fontstack}/{range}.pbf', import.meta.url).href.replace(/%7B/g, '{').replace(/%7D/g, '}');
    this.map = new maplibregl.Map({
      // MapLibre's own buttons and labels in Spanish on the Spanish pages
      ...(LANG === 'es' ? { locale: { 'AttributionControl.ToggleAttribution': 'Mostrar u ocultar atribución', 'AttributionControl.MapFeedback': 'Comentarios sobre el mapa',
        'FullscreenControl.Enter': 'Pantalla completa', 'FullscreenControl.Exit': 'Salir de pantalla completa', 'GeolocateControl.FindMyLocation': 'Mi ubicación',
        'GeolocateControl.LocationNotAvailable': 'Ubicación no disponible', 'LogoControl.Title': 'Logo de MapLibre', 'Map.Title': 'Mapa',
        'Marker.Title': 'Marcador', 'NavigationControl.ResetBearing': 'Orientar al norte', 'NavigationControl.ZoomIn': 'Acercar',
        'NavigationControl.ZoomOut': 'Alejar', 'Popup.Close': 'Cerrar', 'ScaleControl.Feet': 'pies', 'ScaleControl.Meters': 'm', 'ScaleControl.Kilometers': 'km',
        'GlobeControl.Enable': 'Ver como globo', 'GlobeControl.Disable': 'Ver como mapa plano', 'TerrainControl.Enable': 'Activar relieve',
        'TerrainControl.Disable': 'Desactivar relieve', 'CooperativeGesturesHandler.WindowsHelpText': 'Usa Ctrl + rueda para hacer zoom',
        'CooperativeGesturesHandler.MacHelpText': 'Usa ⌘ + rueda para hacer zoom', 'CooperativeGesturesHandler.MobileHelpText': 'Usa dos dedos para mover el mapa' } } : {}),
      container: this.el,
      style: {
        version: 8,
        projection: { type: projection },
        glyphs,
        sources: {},
        layers: [{ id: 'bg', type: 'background', paint: { 'background-color': c.land } }],
      },
      center, zoom, minZoom: 0, maxZoom: 9,
      attributionControl: false, dragRotate: false, pitchWithRotate: false, renderWorldCopies: true,
      fadeDuration: reduceMotion() ? 0 : 200,
    });
    this.map.touchZoomRotate.disableRotation();
    this.map.keyboard.disableRotation?.();
    // sliced work (js/steps.js) leaves each frame its time while the map moves: dragged or zoomed here, a change, a
    // sweep or a fade below (wantFrames); otherwise it gets more of the time between frames and is done sooner
    holdFrames(() => this.map.isMoving());
    this.map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'top-right');
    this.map.addControl(new maplibregl.AttributionControl({
      compact: true,
      customAttribution: tx('Borders: <a href="https://github.com/aourednik/historical-basemaps" target="_blank" rel="noopener">historical-basemaps</a> (GPL-3.0), <a href="https://www.naturalearthdata.com/" target="_blank" rel="noopener">Natural Earth</a>, <a href="https://github.com/Seshat-Global-History-Databank/cliopatria" target="_blank" rel="noopener">Cliopatria</a> (CC BY 4.0), <a href="https://publications.newberry.org/ahcb/" target="_blank" rel="noopener">Newberry AHCB</a> · Events: <a href="https://www.wikidata.org/" target="_blank" rel="noopener">Wikidata</a>'),
    }), 'bottom-left');
    // on a phone the sources' credits start folded behind their (i) button (MapLibre folds them on the first drag):
    // unfolded, their text was redrawn each time a source loaded, which counted as the page's largest paint
    if (window.innerWidth < 900) {
      const at = this.el.querySelector('.maplibregl-ctrl-attrib');
      at?.classList.remove('maplibregl-compact-show');
      at?.removeAttribute('open');
    }
    return new Promise((resolve, reject) => {
      this.map.on('error', (e) => { if (!this.ready) reject(e.error || e); else console.warn(e.error || e); });
      this.map.on('load', () => { this._build(); this.ready = true; resolve(this); });
    });
  }

  _build() {
    const m = this.map, c = this.c;
    const zoomIn = (lo, hi, a, b) => ['interpolate', ['linear'], ['zoom'], lo, a, hi, b];
    // Three stacks (A, B, C) for the transitions between years: the shown map, the one fading out and the next
    // one being loaded. In each stack:
    //   ufill          peoples and cultures from the sketch maps: pale, no outline at world zoom
    //   uline          their light hairlines, only when zoomed in
    //   fill<s>        for s in 0..SLOTS-1: the states' plain colours (groups that touch are in different slots)
    //   (the flags: a canvas per stack, or the pattern fallback, over the plain colours)
    //   open           the outline of a state where no state is beyond it (the sea, peoples, unclaimed land):
    //                  a thin dark line like the coast
    //   inner          lines between the parts of an empire, thin and grey, only when zoomed in
    //   bord           borders between states: one solid black line, the same width everywhere, over flags
    //                  and plain colours alike
    // The lines come from js/outline.js, which classes each edge of each state by what lies beyond it, so a
    // border inside an empire is not drawn at world zoom and no line is drawn twice as wide in places.
    const STATE = ['all', ['>=', ['get', 'k'], 0], ['!=', ['get', 'u'], 1]];
    const UNDER = ['all', ['>=', ['get', 'k'], 0], ['==', ['get', 'u'], 1]];
    const fillColor = ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, ['to-color', ['get', 'c']], Z_SPLIT + 0.3, ['to-color', ['get', 'c2']]];
    for (const id of STACKS) {
      m.addSource('t' + id, { type: 'geojson', data: EMPTY, tolerance: TOLERANCE, buffer: 8 });
      m.addLayer({ id: 'ufill' + id, type: 'fill', source: 't' + id, filter: UNDER,
        paint: { 'fill-color': ['interpolate', ['linear'], ['zoom'], Z_PEOPLES - 0.5, ['to-color', ['get', 'c']], Z_PEOPLES + 0.3, ['to-color', ['get', 'c2']]],
          'fill-opacity': 0, 'fill-antialias': false, 'fill-opacity-transition': { duration: 0 } } });
      m.addLayer({ id: 'uline' + id, type: 'line', source: 't' + id, filter: UNDER, minzoom: Z_PEOPLES - 0.4,
        paint: { 'line-color': c.uline, 'line-opacity': 0, 'line-width': 0.6, 'line-opacity-transition': { duration: 0 } } });
      for (let s = 0; s < SLOTS; s++) {
        m.addLayer({ id: `fill${s}${id}`, type: 'fill', source: 't' + id, filter: ['all', STATE, ['==', ['get', 's'], s]],
          paint: { 'fill-color': fillColor, 'fill-opacity': 0, 'fill-opacity-transition': { duration: 0 } } });
      }
    }

    // flag fill: one canvas per stack (js/flagfill.js), drawn over the plain fills, with black borders on top
    // (two neighbours under the same flag stay apart); a fourth canvas holds the leaving land during a change
    this._fc = {};
    // how the flags reach the map: 'canvas' (above), or 'pattern', the fallback where a canvas source fails (some
    // phones): each state tiled with its flag by MapLibre's fill-pattern, which every WebGL device draws.
    // ?fill=pattern starts with the fallback; ?fill=fail makes the canvas check fail (for tests).
    const q = new URLSearchParams(location.search);
    this.fillImpl = q.get('fill') === 'pattern' ? 'pattern' : 'canvas';
    this.fillWhy = this.fillImpl === 'pattern' ? tx('asked for in the address') : '';
    this._forceFail = q.get('fill') === 'fail';
    try {
      const gl = m.painter.context.gl;
      this.maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE);
      const ri = gl.getExtension('WEBGL_debug_renderer_info');
      this.renderer = (ri && gl.getParameter(ri.UNMASKED_RENDERER_WEBGL)) || gl.getParameter(gl.RENDERER);
    } catch { this.maxTex = 4096; }
    setCanvasCap(this.maxTex);
    setFlagPaper(this.dark);
    const mkCanvas = (sid) => {
      const cv = document.createElement('canvas');
      cv.width = 16; cv.height = 16;
      m.addSource('fsrc' + sid, { type: 'canvas', canvas: cv, animate: false, coordinates: [[-180, 85], [180, 85], [180, -85], [-180, -85]] });
      m.addLayer({ id: 'flag' + sid, type: 'raster', source: 'fsrc' + sid,
        paint: { 'raster-opacity': 0, 'raster-resampling': 'linear', 'raster-fade-duration': 0, 'raster-opacity-transition': { duration: 0 },
          'raster-brightness-max': this.dark ? 0.8 : 1, 'raster-saturation': this.dark ? -0.15 : 0 } });   // evening reading: flags dimmed in dark mode
      if (sid !== 'X') {
        m.addLayer({ id: 'fpat' + sid, type: 'fill', source: 't' + sid, filter: NONE,
          paint: { 'fill-pattern': 'pf-none', 'fill-opacity': 0, 'fill-antialias': false, 'fill-opacity-transition': { duration: 0 } } });
      }
      this._fc[sid] = { cv, ext: null, key: null };
    };
    m.addImage('pf-none', new ImageData(2, 2), { pixelRatio: 2 });
    for (const id of STACKS) mkCanvas(id);
    for (const id of STACKS) {
      const ol = (e) => ['all', ['==', ['get', 'ol'], 1], ['==', ['get', 'e'], e]];
      m.addLayer({ id: 'open' + id, type: 'line', source: 't' + id, filter: ol('o'), layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: { 'line-color': c.line, 'line-opacity': 0, 'line-width': LINE_W, 'line-opacity-transition': { duration: 0 } } });
      m.addLayer({ id: 'inner' + id, type: 'line', source: 't' + id, filter: ol('i'), minzoom: Z_SPLIT - 0.6, layout: { 'line-join': 'round' },
        paint: { 'line-color': c.inner, 'line-opacity': 0, 'line-width': INNER_W, 'line-opacity-transition': { duration: 0 } } });
      m.addLayer({ id: 'bord' + id, type: 'line', source: 't' + id, filter: ol('b'), layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: { 'line-color': c.line, 'line-opacity': 0, 'line-width': LINE_W, 'line-opacity-transition': { duration: 0 } } });
    }

    // land of the map being left that has not changed hands yet, over the new map during a change (show())
    m.addSource('leave', { type: 'geojson', data: EMPTY, tolerance: TOLERANCE, buffer: 8 });
    // per-feature opacity 'o' (1 until its moment, then easing to 0), stepped by show()
    const gone = ['coalesce', ['feature-state', 'o'], 1];
    // (drawn as the stacks draw them: a people's land under the states, without a rim, then the states, a layer
    // for each slot. A fill layer draws the soft rim of its land after all of its land, and over it: in one layer,
    // the rim of a people's land and of a state of a lower slot lay over the states drawn over them, a pale line
    // across the Golden Horde and Mali for half a second as the map of 1281 came on)
    const below = (f) => ['all', f, ['!=', ['get', 'top'], 1]], above = (f) => ['all', f, ['==', ['get', 'top'], 1]];   // ('top': leave-top, below)
    const LAND = ['!=', ['get', 'ol'], 1];   // (a fill layer fills lines too)
    const inSlot = (s) => ['all', LAND, ['!=', ['get', 'u'], 1], [s === SLOTS - 1 ? '>=' : '==', ['coalesce', ['get', 's'], 0], s]];
    m.addLayer({ id: 'leave-fill', type: 'fill', source: 'leave', filter: below(['all', LAND, ['==', ['get', 'u'], 1]]),
      paint: { 'fill-color': fillColor, 'fill-opacity': ['*', gone, this.dark ? 0.85 : 0.9], 'fill-antialias': false } });
    for (let s = 0; s < SLOTS; s++) m.addLayer({ id: 'leave-fill' + s, type: 'fill', source: 'leave', filter: below(inSlot(s)), paint: { 'fill-color': fillColor, 'fill-opacity': gone } });
    // over it, the old map's own lines of that land (its outlines from js/outline.js, under the same feature id, so
    // the same state 'o'), drawn as the stacks draw them. They stay at full strength until the land is two thirds
    // gone and then fade with it. (The land covered the new map's lines with it, and a state that changed anywhere
    // leaves as a whole: in every change of the Mongol Empire its coasts, lake shores and inner borders went from
    // the map and came back as its land faded, a blink of white lines across Asia; the lines of land that is the
    // same on both maps are the same lines, and the new map's are under these. Fading with the land, a line on
    // both maps dimmed to three quarters halfway through; this way it dims by at most a twelfth.)
    const olGone = ['case', ['==', ['get', 'w'], 1], 0, ['min', 1, ['*', 3, gone]]];   // w: _warmUp's line, never seen
    const olOf = (inner) => ['all', ['==', ['get', 'ol'], 1], [inner ? '==' : '!=', ['get', 'e'], 'i']];
    m.addLayer({ id: 'leave-line', type: 'line', source: 'leave', filter: below(olOf(false)), layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': c.line, 'line-opacity': olGone, 'line-width': LINE_W } });
    m.addLayer({ id: 'leave-inner', type: 'line', source: 'leave', filter: below(olOf(true)), minzoom: Z_SPLIT - 0.6, layout: { 'line-join': 'round' },
      paint: { 'line-color': c.inner, 'line-opacity': ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, 0, Z_SPLIT + 0.4, ['*', 0.7, olGone]], 'line-width': INNER_W } });
    const leaveTop = () => {
      // the states drawn over the leaving land on the old map, along where they meet it, with their lines (show()):
      // over the leaving land and the sweep, by slot as the stacks draw them
      for (let s = 0; s < SLOTS; s++) m.addLayer({ id: 'leave-top-fill' + s, type: 'fill', source: 'leave', filter: above(inSlot(s)), paint: { 'fill-color': fillColor, 'fill-opacity': gone } });
      m.addLayer({ id: 'leave-top-line', type: 'line', source: 'leave', filter: above(olOf(false)), layout: { 'line-join': 'round', 'line-cap': 'round' },
        paint: { 'line-color': c.line, 'line-opacity': olGone, 'line-width': LINE_W } });
      m.addLayer({ id: 'leave-top-inner', type: 'line', source: 'leave', filter: above(olOf(true)), minzoom: Z_SPLIT - 0.6, layout: { 'line-join': 'round' },
        paint: { 'line-color': c.inner, 'line-opacity': ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, 0, Z_SPLIT + 0.4, ['*', 0.7, olGone]], 'line-width': INNER_W } });
    };

    // a state taking land from another (js/advance.js; setAdvance() before the change, show() during it): the land
    // taken, cut into thin slices across the direction of advance, each with the feature state 'n' (0 not taken
    // yet, 1 taken). Before the change, over the old map: the slices taken so far in the taker's colour
    // ('sw-new'), the old border towards the taker covered in its colour where it has been overrun ('sw-cover'),
    // and the piece's other edges drawn again over the new colour ('sw-keep'). During the change, over the new
    // map: the slices not taken yet in their old colour ('sw-old') with their old outline ('sw-edge'). Either way
    // a border line runs along the front ('sw-front', state 'f'). The animation only changes feature states.
    // The six are on from the moment a change's advance is loaded until the change is over, and the feature states
    // choose what shows: 'n' (the part taken, before the change) for sw-new, sw-cover and sw-keep, 'o' (the part not
    // taken yet, while it runs) for sw-old and sw-edge; with no state set nothing shows. (A layer switched on has
    // nothing to draw until MapLibre has cut its tiles again: sw-old, switched on in the frame the new map came on,
    // let the new colour show for a frame or two, then the old colour came back before the sweep went across it,
    // the Kimek-Kipchak steppe taken by the Mongols in 1227.)
    // (not simplified: slices simplified one by one would no longer meet, and the new map would show through)
    m.addSource('sw', { type: 'geojson', data: EMPTY, tolerance: 0, buffer: 8 });
    const sn = ['coalesce', ['feature-state', 'n'], 0], so = ['coalesce', ['feature-state', 'o'], 0];
    const oldColor = ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, ['to-color', ['get', 'oc']], Z_SPLIT + 0.3, ['to-color', ['get', 'oc2']]];
    const swT = (t) => ['==', ['get', 't'], t];
    const swLine = () => ({ 'line-join': 'round', 'line-cap': 'round', visibility: 'none' });
    m.addLayer({ id: 'sw-new', type: 'fill', source: 'sw', filter: swT('s'), layout: { visibility: 'none' }, paint: { 'fill-color': fillColor, 'fill-opacity': sn, 'fill-antialias': false } });
    m.addLayer({ id: 'sw-old', type: 'fill', source: 'sw', filter: swT('s'), layout: { visibility: 'none' }, paint: { 'fill-color': oldColor, 'fill-opacity': so, 'fill-antialias': false } });
    m.addLayer({ id: 'sw-cover', type: 'line', source: 'sw', filter: swT('ct'), layout: swLine(), paint: { 'line-color': fillColor, 'line-width': COVER_W, 'line-opacity': sn } });
    m.addLayer({ id: 'sw-keep', type: 'line', source: 'sw', filter: swT('ck'), layout: swLine(), paint: { 'line-color': c.line, 'line-width': BORDER_W, 'line-opacity': sn } });
    m.addLayer({ id: 'sw-edge', type: 'line', source: 'sw', filter: ['in', ['get', 't'], ['literal', ['ct', 'ck']]], layout: swLine(), paint: { 'line-color': c.line, 'line-width': BORDER_W, 'line-opacity': so } });
    m.addLayer({ id: 'sw-front', type: 'line', source: 'sw', filter: swT('f'), layout: swLine(), paint: { 'line-color': c.line, 'line-width': BORDER_W, 'line-opacity': ['coalesce', ['feature-state', 'f'], 0] } });
    leaveTop();

    // US states (filled 1783 to 1912) and colonial counties, below the sea. us-vis draws the fills; us-old, under it,
    // holds the date before while a new one eases in (setUSDate); us-fill is the invisible layer clicks are tested on.
    m.addSource('us', { type: 'geojson', data: EMPTY });
    for (const id of ['us-old', 'us-vis']) m.addLayer({ id, type: 'fill', source: 'us', filter: NONE, paint: { 'fill-color': '#000', 'fill-opacity': 0, 'fill-antialias': false, 'fill-opacity-transition': { duration: 0 } } });
    m.addLayer({ id: 'us-fill', type: 'fill', source: 'us', filter: NONE, paint: { 'fill-color': '#000', 'fill-opacity': 0.001, 'fill-antialias': false } });
    m.addSource('col', { type: 'geojson', data: EMPTY });
    m.addSource('col-lbl', { type: 'geojson', data: EMPTY });
    m.addLayer({ id: 'col-fill', type: 'fill', source: 'col', filter: NONE,
      paint: { 'fill-color': ['get', 'c'], 'fill-opacity': 0.85, 'fill-outline-color': this.dark ? 'rgba(0,0,0,0.3)' : 'rgba(60,50,40,0.22)' } });

    // the leaving land in flag fill (its old flags), over the new map during a change
    mkCanvas('X');
    // land that has just changed hands (show()): drawn a little lighter in its new colour (or over its new
    // flag), settling to the final look, with a thin outline in the new owner's colour that eases in and out.
    // Per-feature values stepped by show(); no white, no blinking.
    // (cut as the stacks are: the cover and its lines lie where the new map's fill and lines of that land do)
    m.addSource('fx', { type: 'geojson', data: EMPTY, tolerance: TOLERANCE, buffer: 8 });
    const fv = (k) => ['coalesce', ['feature-state', k], 0];
    // land that a change gives a new owner, held in its old colour until its moment: under the old map's leaving
    // land and the sweep, which show that land as the old map drew it, colour and lines, until their own moments;
    // the cover holds it on from then until its own (over them, it hid the old map's lines round and inside it,
    // which came back when it went and the leaving land was still there). Over the cover, the new map's own lines
    // round that land (js/outline.js, under the same feature id, so the same state 'c'), drawn as the stacks draw
    // them: the cover, which has no smoothing at its edge, lay over the inner half of the border round it (1518: a
    // border thinned for 1.3 s). They stay at full strength until the cover is two thirds gone, as the leaving
    // land's lines do, so that where the cover and the stacks' line meet it dims by at most a twelfth.
    const cvGone = ['min', 1, ['*', 3, fv('c')]];
    const olE = (inner) => ['all', ['==', ['get', 'ol'], 1], [inner ? '==' : '!=', ['get', 'e'], 'i']];
    m.addLayer({ id: 'fx-cover', type: 'fill', source: 'fx', filter: ['!=', ['get', 'ol'], 1], paint: { 'fill-color': ['get', 'oc'], 'fill-opacity': fv('c'), 'fill-antialias': false } }, 'leave-fill');
    m.addLayer({ id: 'fx-cover-line', type: 'line', source: 'fx', filter: olE(false), layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': c.line, 'line-opacity': cvGone, 'line-width': LINE_W } }, 'leave-fill');
    m.addLayer({ id: 'fx-cover-inner', type: 'line', source: 'fx', filter: olE(true), minzoom: Z_SPLIT - 0.6, layout: { 'line-join': 'round' },
      paint: { 'line-color': c.inner, 'line-opacity': ['interpolate', ['linear'], ['zoom'], Z_SPLIT - 0.5, 0, Z_SPLIT + 0.4, ['*', 0.7, cvGone]], 'line-width': INNER_W } }, 'leave-fill');
    m.addLayer({ id: 'fx-tint', type: 'fill', source: 'fx', filter: ['!=', ['get', 'ol'], 1], paint: { 'fill-color': ['get', 'lc'], 'fill-opacity': fv('a'), 'fill-antialias': false } });
    m.addLayer({ id: 'fx-edge', type: 'line', source: 'fx', filter: ['!=', ['get', 'ol'], 1], layout: { 'line-join': 'round' },
      paint: { 'line-color': ['get', 'ce'], 'line-width': zoomIn(1, 6, 1.4, 2.4), 'line-opacity': fv('e') } });

    // war: the land where this year's shown battles were fought, edged in red. Its own source, a copy of those
    // pieces of the map shown (_warLayers): a layer moved to a stack's source, or a filter changed on it, makes
    // MapLibre cut that whole stack again, and that happened at the start of every change and every year played.
    this._warCol = this.dark ? '#ff6b57' : '#d9261c';
    m.addSource('warland', { type: 'geojson', data: EMPTY, tolerance: TOLERANCE, buffer: 8 });
    // (faded out while the years run: _warLayers)
    m.addLayer({ id: 'war-glow', type: 'line', source: 'warland', layout: { 'line-join': 'round', visibility: 'none' },
      paint: { 'line-color': this._warCol, 'line-width': zoomIn(1, 6, 3, 7), 'line-blur': zoomIn(1, 6, 2, 4), 'line-opacity': 0.25,
        'line-opacity-transition': { duration: 400 } } });
    m.addLayer({ id: 'war-edge', type: 'line', source: 'warland', layout: { 'line-join': 'round', visibility: 'none' },
      paint: { 'line-color': this._warCol, 'line-width': zoomIn(1, 6, 1.6, 2.6), 'line-dasharray': [2, 1.2], 'line-opacity': 1,
        'line-opacity-transition': { duration: 400 } } });

    // selected territory (or every member of the selected empire), under the sea layer; a copy of its pieces too
    m.addSource('selland', { type: 'geojson', data: EMPTY, tolerance: TOLERANCE, buffer: 8 });
    m.addLayer({ id: 'sel', type: 'line', source: 'selland', layout: { 'line-join': 'round' },
      paint: { 'line-color': c.sel, 'line-width': 2.8 } });

    // occupied territories: the own fill made faint by a wash of the land colour, then lines in the occupier's colour
    // (feature state 'o': an occupation that begins or ends during a change eases in or out; 'w', 'h' and 'l': the
    // wash's, the hatching's and the line's own opacities while one that goes on changes its shape, setOccupied)
    m.addSource('occ', { type: 'geojson', data: EMPTY });
    const occO = ['coalesce', ['feature-state', 'o'], 1];
    const occW = ['coalesce', ['feature-state', 'w'], ['*', OCC_WASH, occO]];
    const occH = ['coalesce', ['feature-state', 'h'], occO];
    const occL = ['coalesce', ['feature-state', 'l'], ['*', OCC_LINE, occO]];
    m.addLayer({ id: 'occ-wash', type: 'fill', source: 'occ', paint: { 'fill-color': c.land, 'fill-opacity': occW, 'fill-antialias': false } });
    m.addLayer({ id: 'occ', type: 'fill', source: 'occ', paint: { 'fill-pattern': ['get', 'pat'], 'fill-opacity': occH } });
    m.addLayer({ id: 'occ-line', type: 'line', source: 'occ', filter: ['!=', ['get', 'a'], 1], paint: { 'line-color': ['get', 'ce'], 'line-width': 1.1, 'line-dasharray': [2, 1.5], 'line-opacity': occL } });
    // the same three layers over a source that is empty but for a moment in _warmUp, and never seen (opacity 0 times
    // the same feature state): drawn once then, the GL programs of the hatching are ready before the first occupation
    // comes on in a change (four programs, compiled in that change's first frame otherwise)
    m.addSource('occwarm', { type: 'geojson', data: EMPTY });
    const occ0 = (x) => ['*', 0, x];
    m.addLayer({ id: 'occwarm-wash', type: 'fill', source: 'occwarm', paint: { 'fill-color': c.land, 'fill-opacity': occ0(occW), 'fill-antialias': false } });
    m.addLayer({ id: 'occwarm', type: 'fill', source: 'occwarm', paint: { 'fill-pattern': ['get', 'pat'], 'fill-opacity': occ0(occH) } });
    m.addLayer({ id: 'occwarm-line', type: 'line', source: 'occwarm', paint: { 'line-color': ['get', 'ce'], 'line-width': 1.1, 'line-dasharray': [2, 1.5], 'line-opacity': occ0(occL) } });

    // the sea, above everything that is filled: one coastline for all sources
    m.addSource('sea', { type: 'geojson', data: EMPTY, tolerance: 0.02 });   // nearly unsimplified: the cells the sea is stored in must meet without gaps
    m.addLayer({ id: 'sea', type: 'fill', source: 'sea', paint: { 'fill-color': c.sea, 'fill-antialias': false } });
    m.addSource('coast', { type: 'geojson', data: EMPTY, tolerance: 1 });
    m.addLayer({ id: 'coast-glow', type: 'line', source: 'coast', layout: { 'line-join': 'round' },
      paint: { 'line-color': c.seaLine, 'line-width': zoomIn(1, 6, 3, 9), 'line-blur': zoomIn(1, 6, 2.5, 7), 'line-opacity': this.dark ? 0.5 : 0.4 } });
    m.addLayer({ id: 'coast', type: 'line', source: 'coast', layout: { 'line-join': 'round', 'line-cap': 'round' },
      paint: { 'line-color': c.edge, 'line-width': EDGE_W, 'line-opacity': EDGE_OP } });   // the same line as a state's edge towards no state
    m.addSource('lakes', { type: 'geojson', data: EMPTY });
    m.addLayer({ id: 'lakes', type: 'fill', source: 'lakes', paint: { 'fill-color': c.lake, 'fill-outline-color': this.dark ? '#4b5d66' : '#7f979f' } });

    m.addSource('modern', { type: 'geojson', data: EMPTY });
    m.addLayer({ id: 'modern', type: 'line', source: 'modern', layout: { visibility: 'none' },
      paint: { 'line-color': c.modern, 'line-width': 1, 'line-dasharray': [3, 2], 'line-opacity': 0.8 } });


    m.addLayer({ id: 'us-line', type: 'line', source: 'us', filter: NONE,
      paint: { 'line-color': c.us, 'line-opacity': 0.6, 'line-width': zoomIn(2, 6, 0.5, 1.2), 'line-dasharray': [2, 1.5] } });
    m.addLayer({ id: 'us-sel', type: 'line', source: 'us', filter: NONE, paint: { 'line-color': c.sel, 'line-width': 2.4 } });
    m.addLayer({ id: 'col-sel', type: 'line', source: 'col', filter: NONE, paint: { 'line-color': c.sel, 'line-width': 2.2 } });

    // arrows: where a state is advancing into another's land (from three years before, and while it happens)
    // (several lengths of each arrow; one at a time has the state 'a' above 0, so it grows with the front). Two
    // sources, used in turn: the arrows of an advance replaced or cleared while they still show fade out in theirs
    // while the next advance's come in the other (_arrRetire).
    const aa = ['coalesce', ['feature-state', 'a'], 0];
    for (const s of ARR) {
      m.addSource(s, { type: 'geojson', data: EMPTY, tolerance: 0.2 });
      m.addLayer({ id: s + tx('-fill'), type: 'fill', source: s, paint: { 'fill-color': ['get', 'c'], 'fill-opacity': ['*', 0.96, aa] } });
      m.addLayer({ id: s + tx('-line'), type: 'line', source: s, layout: { 'line-join': 'round' },
        paint: { 'line-color': this.dark ? '#0d131a' : '#ffffff', 'line-width': zoomIn(1, 6, 1.3, 2.2), 'line-opacity': aa } });
    }

    // ---- labels. Added from least to most important: MapLibre places the upper layers first.
    m.addSource('seas', { type: 'geojson', data: { type: 'FeatureCollection', features: SEAS.map(([n, x, y, z]) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [x, y] }, properties: { n, z } })) } });
    m.addLayer({ id: 'sea-lbl', type: 'symbol', source: 'seas', filter: ['<=', ['get', 'z'], ['zoom']],
      layout: { 'text-field': ['get', 'n'], 'text-font': SEA_F, 'text-size': ['interpolate', ['linear'], ['zoom'], 1, ['case', ['==', ['get', 'z'], 0], 12.5, 10.5], 6, ['case', ['==', ['get', 'z'], 0], 18, 14]],
        'text-letter-spacing': ['case', ['==', ['get', 'z'], 0], 0.22, 0.08], 'text-max-width': 6, 'text-padding': 6 },
      paint: { 'text-color': c.textSea, 'text-opacity': 0.9 } });

    m.addSource('labels', { type: 'geojson', data: EMPTY });
    m.addSource('label-lines', { type: 'geojson', data: EMPTY, tolerance: 0, maxzoom: 0 });   // one tile: a line is never cut, so its name is placed once
    const kind = (k) => ['==', ['get', 't'], k];
    // a name, and after it the small flag of today's country where the land is another country now ('mf', set
    // by js/prepare.js: the Soviet Union's name is followed by Russia's flag)
    // (a plain space: a thin one would load another 100 KB range of glyphs)
    const NAME = ['case', ['has', 'mf'], ['format', ['get', 'n'], {}, ' ', {}, ['image', ['get', 'mf']], { 'vertical-align': 'center' }], ['format', ['get', 'n'], {}]];
    const sym = (id, filter, layout, paint, extra = {}) => m.addLayer({ id, type: 'symbol', source: extra.source || 'labels', filter, ...(extra.minzoom != null ? { minzoom: extra.minzoom } : {}), ...(extra.maxzoom != null ? { maxzoom: extra.maxzoom } : {}),
      layout: { 'text-field': NAME, 'text-max-width': 7.5, 'symbol-sort-key': ['-', 0, ['get', 'a']], ...layout },
      paint: { 'text-halo-width': 0, ...paint } });   // (a paint given by the caller sets its own halo)
    // flag badges (js/flags.js): the state's flag at the time, large, under its name; placed after the names
    // (lower in the stack), so a badge never covers a name, and after the event markers and the war markers'
    // blocks, so it never sits under a marker. A badge shows once its state covers about 50 by 50 pixels; at
    // world zoom only the largest powers have one.
    // The flag is an image in a text, not an icon: a text may try several places. Where the place under the
    // name is taken (a marker of events filed at the state's own point sits there in most recent years), the
    // flag goes beside that place or above the name instead of being left out.
    m.addSource('badges', { type: 'geojson', data: EMPTY });
    const flagAt = (k) => ['format', ['image', ['get', 'id']], { 'font-scale': k }];
    const spots = (dn, up) => ['literal', ['top', [0, dn], 'top-left', [0.8, dn], 'top-right', [-0.8, dn], 'bottom', [0, -up], 'bottom-left', [0.8, -up], 'bottom-right', [-0.8, -up], 'left', [2.8, 0], 'right', [-2.8, 0]]];
    const badge = (id, kinds, extra) => m.addLayer({ id, type: 'symbol', source: 'badges', filter: ['in', ['get', 'k'], ['literal', kinds]], ...extra,
      layout: { 'text-field': ['step', ['zoom'], flagAt(0.85), 2.5, flagAt(0.95), 4, flagAt(1.05), 5.5, flagAt(1.15), 7, flagAt(1.25)],
        'text-font': SANS, 'text-size': BADGE_EM, 'text-variable-anchor-offset': ['match', ['get', 'o'], 2, spots(1.5, 1.7), spots(0.95, 1.15)],
        'text-padding': 2, 'symbol-sort-key': ['-', 0, ['get', 'a']], visibility: 'visible' },
      paint: { 'text-opacity': 1 } });
    badge('badge-lo', ['s', 'e'], { maxzoom: Z_SPLIT });
    badge('badge-hi', ['s', 'p'], { minzoom: Z_SPLIT });
    // which badges may show depends on the zoom (the state's size on screen, and at world zoom a cap on the
    // count): the source is given those when a zoom ends
    m.on('zoomend', () => { this._badgeData(); this._toneSoon(); });
    // war markers are HTML markers: an invisible symbol at each keeps badges off them
    m.addSource('warblk', { type: 'geojson', data: EMPTY });
    const blk = new ImageData(16, 16);
    m.addImage('blk', blk, { pixelRatio: 1 });
    m.addLayer({ id: 'warblk', type: 'symbol', source: 'warblk', layout: { 'icon-image': 'blk', 'icon-allow-overlap': true, 'icon-ignore-placement': false } });
    const under = { 'text-color': c.textUnder, 'text-halo-width': 0 };   // no halos anywhere: plain ink on the map
    // peoples: one by one when zoomed in ...
    sym('lbl-people-s', ['all', kind('u'), ['<', ['get', 'a'], 60000]], { 'text-font': ITALIC, 'text-size': 11, 'text-padding': 4 }, under, { minzoom: 3.8 });
    sym('lbl-people', ['all', kind('u'), ['>=', ['get', 'a'], 60000]], { 'text-font': ITALIC, 'text-size': zoomIn(3, 6, 11, 13), 'text-padding': 5 }, under, { minzoom: Z_PEOPLES });
    // ... and one name per region at world zoom
    sym('lbl-region', kind('r'), { 'text-font': ITALIC, 'text-size': zoomIn(1, 3.4, 11, 13.5), 'text-letter-spacing': 0.04, 'text-padding': 8 }, under, { maxzoom: Z_PEOPLES });
    // black names on light land, white on dark land (flag or plain colour under the name: 'lc', set by _labelTones)
    const tone = ['match', ['get', 'lc'], 'dark', '#ffffff', 'light', '#111111', c.text];
    // a soft halo in the opposite tone, so a name that runs over a border or out to sea stays readable
    const halo = { 'text-halo-color': ['match', ['get', 'lc'], 'dark', 'rgba(8, 12, 18, 0.45)', 'light', 'rgba(255, 255, 255, 0.6)', this.dark ? 'rgba(8, 12, 18, 0.45)' : 'rgba(255, 255, 255, 0.6)'], 'text-halo-width': 1.1, 'text-halo-blur': 0.6 };
    const st = { 'text-color': tone, ...halo };
    const big = { 'text-color': tone, ...halo };
    const AREA = { s: 30000, m: 250000, l: 1300000 };
    const ar = (lo, hi) => [...(lo != null ? [['>=', ['get', 'a'], lo]] : []), ...(hi != null ? [['<', ['get', 'a'], hi]] : [])];
    const stOrPart = ['any', kind('s'), kind('p')];
    // minor states and the parts of empires: upright, smaller
    sym('lbl-xs', ['all', stOrPart, ...ar(null, AREA.s)], { 'text-font': STATE_F, 'text-size': 10, 'text-padding': 2 }, st, { minzoom: 4.4 });
    sym('lbl-s', ['all', stOrPart, ...ar(AREA.s, AREA.m)], { 'text-font': STATE_F, 'text-size': zoomIn(3, 6, 10, 12), 'text-padding': 2 }, st, { minzoom: 3.2 });
    // where a name may move aside from a marker, at each tile zoom: the moves that keep its middle over its own land or
    // the sea, worked out with the map (js/prepare.js nameMoves, round 46); above zoom 5 every move is short
    const moves = (bands, full) => ['step', ['zoom'], ['get', 'v' + bands[0]], ...bands.slice(1).flatMap((z) => [z, ['get', 'v' + z]]), bands[bands.length - 1] + 1, ['literal', full]];
    sym('lbl-part', ['all', kind('p'), ...ar(AREA.m, null)], { 'text-font': STATE_F, 'text-size': zoomIn(3, 6, 11.5, 14), 'text-letter-spacing': 0, 'text-padding': 3,
      'text-variable-anchor-offset': moves([3, 4], MOVE_FULL.part) }, st, { minzoom: Z_SPLIT });
    sym('lbl-m', ['all', kind('s'), ...ar(AREA.m, AREA.l)], { 'text-font': STATE_F, 'text-size': zoomIn(1.5, 5, 10.5, 13.5), 'text-letter-spacing': 0, 'text-padding': 3,
      'text-variable-anchor-offset': moves([1, 2, 3, 4], MOVE_FULL.mid), 'text-justify': 'center' }, st, { minzoom: 1.6 });
    // major powers and empires: semibold capitals with modest letter-spacing, sized by area; along a line across the state when it fits
    const bigSize = ['interpolate', ['linear'], ['zoom'], 1, ['interpolate', ['linear'], ['get', 'a'], 1300000, 9.8, 12000000, 12], 5, ['interpolate', ['linear'], ['get', 'a'], 1300000, 12.5, 12000000, 15.5]];   // Inter runs wider than the earlier face
    const fits = ['>=', ['zoom'], ['get', 'zf']];
    // (a name that must move goes above or beside its point, never below it, where its flag badge hangs: an anchor
    // names the side of the text that is at the point, so 'bottom' puts the name above it)
    const bigPt = { 'text-font': POWER, 'text-transform': 'uppercase', 'text-size': bigSize, 'text-letter-spacing': 0.04, 'text-padding': 2, 'text-max-width': 7, 'text-line-height': 1.1,
      'text-variable-anchor-offset': moves([0, 1, 2, 3, 4], MOVE_FULL.big), 'text-justify': 'center' };
    const bigLine = { 'text-font': POWER, 'text-transform': 'uppercase', 'text-size': bigSize, 'symbol-placement': 'line-center', 'text-max-angle': 28, 'text-padding': 2, 'text-max-width': 100,
      'text-letter-spacing': ['interpolate', ['linear'], ['zoom'], 1, ['get', 's1'], 2, ['get', 's2'], 3, ['get', 's3'], 4, ['get', 's4'], 5, ['get', 's5'], 6, ['get', 's6'], 7, ['get', 's7'], 8, ['get', 's8']] };
    // the point label stays as a fallback: where the spaced name along the line is blocked (an event marker on
    // its path) the compact name is placed instead; where the line name is placed, the point name collides with it.
    // Where the line is not drawn (zoomed out further than it fits) the point name moves aside from a marker like
    // any other name: fixed there, an event on the label point hid the Russian Empire's name from 1903 on.
    const bigFixed = { ...bigPt }; delete bigFixed['text-variable-anchor-offset'];
    const lineOn = ['all', ['<', ['get', 'zf'], 90], fits];
    sym('lbl-l', ['all', kind('s'), ...ar(AREA.l, null), ['!', lineOn]], bigPt, big);
    sym('lbl-l-fb', ['all', kind('s'), ...ar(AREA.l, null), lineOn], bigFixed, big);
    sym('lbl-l-line', ['all', kind('s'), fits], bigLine, big, { source: 'label-lines' });
    sym('lbl-emp', ['all', kind('e'), ['!', lineOn]], bigPt, big, { maxzoom: Z_SPLIT });
    sym('lbl-emp-fb', ['all', kind('e'), lineOn], bigFixed, big, { maxzoom: Z_SPLIT });
    sym('lbl-emp-line', ['all', kind('e'), fits], bigLine, big, { source: 'label-lines', maxzoom: Z_SPLIT });

    m.addSource('us-lbl', { type: 'geojson', data: EMPTY });
    m.addLayer({ id: 'us-label', type: 'symbol', source: 'us-lbl', minzoom: 3.4, filter: NONE,
      layout: { 'text-field': ['get', 'n'], 'text-font': ITALIC, 'text-size': 11.5, 'text-max-width': 7, 'text-padding': 2 },
      paint: { 'text-color': c.textUnder, 'text-halo-width': 0 } });
    m.addLayer({ id: 'col-label', type: 'symbol', source: 'col-lbl', minzoom: 3,
      layout: { 'text-field': ['get', 'n'], 'text-font': ITALIC, 'text-size': 12, 'text-max-width': 7 },
      paint: { 'text-color': c.textUnder, 'text-halo-width': 0 } });

    // events
    m.addSource('ev', { type: 'geojson', data: EMPTY, cluster: true, clusterRadius: 34, clusterMaxZoom: 5 });
    m.addLayer({ id: 'ev-shadow', type: 'circle', source: 'ev',
      paint: { 'circle-color': '#000', 'circle-opacity': this.dark ? 0.35 : 0.16, 'circle-blur': 0.9, 'circle-translate': [0, 1.5],
        'circle-radius': ['case', ['has', 'point_count'], ['step', ['get', 'point_count'], 13, 10, 16, 40, 20], ['interpolate', ['linear'], ['get', 's'], 0, 7, 40, 9.5, 150, 11.5]] } });
    m.addLayer({ id: 'ev-cluster', type: 'circle', source: 'ev', filter: ['has', 'point_count'],
      paint: { 'circle-color': c.cluster, 'circle-opacity': 0.92,
        'circle-radius': ['step', ['get', 'point_count'], 10, 10, 13, 40, 17],
        'circle-stroke-color': c.marker, 'circle-stroke-width': 1.5 } });
    m.addLayer({ id: 'ev-count', type: 'symbol', source: 'ev', filter: ['has', 'point_count'],
      layout: { 'text-field': ['get', 'point_count_abbreviated'], 'text-font': SANS, 'text-size': 11, 'text-allow-overlap': true, 'text-padding': 7 },
      paint: { 'text-color': c.clusterText } });
    m.addLayer({ id: 'ev-point', type: 'circle', source: 'ev', filter: ['!', ['has', 'point_count']],
      paint: { 'circle-color': ['get', 'c'], 'circle-radius': ['interpolate', ['linear'], ['get', 's'], 0, 4, 40, 6, 150, 8],
        'circle-opacity': ['case', ['==', ['get', 'near'], 1], 0.45, 1],
        'circle-stroke-color': ['case', ['==', ['get', 'inv'], 1], ['get', 'c'], c.marker],
        'circle-stroke-width': ['case', ['==', ['get', 'inv'], 1], 3.5, 1.6], 'circle-stroke-opacity': ['case', ['==', ['get', 'inv'], 1], 0.45, 1] } });
    // inventions and discoveries: a ring round the dot (their own mark in the key)
    // an invisible letter on every single marker: territory labels move away from markers instead of hiding them
    m.addLayer({ id: 'ev-pad', type: 'symbol', source: 'ev', filter: ['!', ['has', 'point_count']],
      layout: { 'text-field': 'O', 'text-font': SANS, 'text-size': 13, 'text-allow-overlap': true, 'text-padding': 3 }, paint: { 'text-opacity': 0 } });
    m.addLayer({ id: 'ev-sel', type: 'circle', source: 'ev', filter: ['==', ['get', 'i'], '__none'],
      paint: { 'circle-color': 'rgba(0,0,0,0)', 'circle-radius': 13, 'circle-stroke-color': c.sel, 'circle-stroke-width': 2.5 } });

    // interaction
    const hover = ['ev-point', 'ev-cluster', 'us-fill', 'col-fill', ...STACKS.map((id) => 'ufill' + id)];
    for (const id of STACKS) for (let s = 0; s < SLOTS; s++) hover.push(`fill${s}${id}`);
    m.on('mousemove', (e) => {
      const hit = m.queryRenderedFeatures(e.point, { layers: hover.filter((l) => m.getLayer(l)) }).length > 0;
      m.getCanvas().style.cursor = hit ? 'pointer' : '';
    });
    m.on('click', (e) => this._click(e));
    m.on('moveend', () => this._flagsAfter());
  }

  /** setData that never overlaps another setData on the same source: when a second update arrives while the
   *  first is still being tiled, MapLibre can keep the older one. The latest data waits its turn instead. */
  _setData(id, data, onIn) {
    const st = ((this._sd ||= {})[id] ||= { busy: false, next: null, wait: [] });
    // (onIn: called once this data, or newer data given while it waited its turn, is in the map)
    if (st.busy) { st.next = data; if (onIn) st.wait.push(onIn); return; }
    st.busy = true;
    const cbs = (st.cbs = st.wait);
    st.wait = [];
    if (onIn) cbs.push(onIn);
    const finish = () => {
      if (!st.busy) return;
      clearTimeout(timer);
      st.busy = false;
      if (st.next) { const d = st.next; st.next = null; this._setData(id, d); } else this.map.triggerRepaint();
      for (const f of cbs) f();
    };
    const timer = setTimeout(finish, 6000);
    // the next update may follow once the worker has taken this one and its tiles are in
    const poll = () => { if (!st.busy) return; if (this.map.isSourceLoaded(id)) finish(); else setTimeout(poll, 80); };
    Promise.resolve(this.map.getSource(id).setData(data, true)).catch(() => {}).then(() => setTimeout(poll, 80));
  }

  /** cb once the newest data given to source id (_setData) is in the map: at once if it is. */
  _whenIn(id, cb) {
    const st = this._sd?.[id];
    if (!st?.busy) cb();
    else (st.next ? st.wait : st.cbs).push(cb);
  }

  _stateLayers(id) { return Array.from({ length: SLOTS }, (_, s) => `fill${s}${id}`); }

  _click(e) {
    const m = this.map;
    const pad = 6;
    const box = [[e.point.x - pad, e.point.y - pad], [e.point.x + pad, e.point.y + pad]];
    const ev = m.queryRenderedFeatures(box, { layers: ['ev-point'] });
    if (ev.length) {
      this.dispatchEvent(new CustomEvent('event', { detail: ev[0].properties.i }));
      return;
    }
    const cl = m.queryRenderedFeatures(box, { layers: ['ev-cluster'] });
    if (cl.length) {
      const src = m.getSource('ev');
      const id = cl[0].properties.cluster_id;
      Promise.resolve(src.getClusterExpansionZoom(id)).then((z) => {
        m.easeTo({ center: cl[0].geometry.coordinates, zoom: Math.min(z + 0.2, 8), duration: reduceMotion() ? 0 : 600 });
      }).catch(() => {});
      return;
    }
    // open sea (a lake counts as land: the territory around it is meant)
    if (m.queryRenderedFeatures(e.point, { layers: ['sea'] }).length) { this.dispatchEvent(new CustomEvent('empty')); return; }
    const us = m.getLayoutProperty('us-fill', 'visibility') !== 'none'
      ? m.queryRenderedFeatures(e.point, { layers: ['us-fill'] }) : [];
    if (us.length && m.getZoom() >= 3) {
      this.dispatchEvent(new CustomEvent('usstate', { detail: us[0].properties }));
      return;
    }
    const col = m.queryRenderedFeatures(e.point, { layers: ['col-fill'] });
    if (col.length && m.getZoom() >= 2.5) {
      this.dispatchEvent(new CustomEvent('colony', { detail: col[0].properties.st }));
      return;
    }
    let t = m.queryRenderedFeatures(e.point, { layers: this._stateLayers(this.active) });
    if (!t.length) t = m.queryRenderedFeatures(e.point, { layers: ['ufill' + this.active] });
    if (t.length) {
      // at world zoom a click on any part of an empire means the empire
      this.dispatchEvent(new CustomEvent('polity', { detail: { k: t[0].properties.k, whole: m.getZoom() < Z_SPLIT } }));
      return;
    }
    this.dispatchEvent(new CustomEvent('empty'));
  }

  /** Seas, coastlines and lakes (decoded data/base/sea.json). */
  setSea({ sea, lakes }) {
    this.map.getSource('sea').setData({ type: 'Feature', geometry: sea, properties: {} });
    // coastlines: the rings of the sea without the edges of the 30-degree cells it is stored in
    const onGrid = (v) => Math.abs(v / 30 - Math.round(v / 30)) < 1e-9;
    const lines = [];
    for (const poly of sea.coordinates) for (const ring of poly) {
      let cur = [ring[0]];
      for (let i = 1; i < ring.length; i++) {
        const a = ring[i - 1], b = ring[i];
        const cellEdge = (a[0] === b[0] && onGrid(a[0])) || (a[1] === b[1] && onGrid(a[1])) || Math.abs(b[1]) >= 85;
        if (cellEdge) { if (cur.length > 1) lines.push(cur); cur = [b]; } else cur.push(b);
      }
      if (cur.length > 1) lines.push(cur);
    }
    this.map.getSource('coast').setData({ type: 'Feature', geometry: { type: 'MultiLineString', coordinates: lines }, properties: {} });
    this.map.getSource('lakes').setData({ type: 'Feature', geometry: lakes, properties: {} });
  }

  /** Show a border snapshot (prepared by prepareDoc in main.js); the land that changed hands is animated. */
  async setSnapshot(doc, { fade = true } = {}) {
    const tok = (this._snapTok = (this._snapTok || 0) + 1);
    const id = await this.stage(doc);
    if (tok !== this._snapTok) { this.release(id); return; }   // a later call took over
    await this.show(id, doc, { dur: reduceMotion() || this.snapshotYear == null || !fade ? 0 : 1400 * (this.durScale || 1) });
  }

  /** Load a document into a hidden stack and wait until its tiles are in. Resolves with the stack id, which is
   *  held for show() (or release()). */
  async stage(doc) {
    const free = () => STACKS.find((s) => s !== this.active && s !== this._out && !(this._held ||= new Set()).has(s));
    // every stack busy (calls in quick succession): wait for one; a running change ends within a second
    for (let i = 0; !free() && i < 300; i++) await new Promise((r) => setTimeout(r, 30));
    const id = free() || STACKS.find((s) => s !== this.active);
    this._held.add(id);
    const src = this.map.getSource('t' + id);
    if (doc) doc.features.forEach((f, i) => { f.id = i; });   // feature ids: the changed land is marked by feature state
    const n0 = doc ? doc.features.length : 0;
    if (doc?.outlines) doc.outlines.forEach((f, j) => { f.id = n0 + j; });   // the lines of the states (js/outline.js)
    this.map.removeFeatureState({ source: 't' + id });
    // only the features go to the worker (the document also holds polities, groups and label places)
    try { await setFeatures(src, doc ? (doc.outlines ? doc.features.concat(doc.outlines) : doc.features) : [], true); } catch { /* the source reports errors itself */ }
    const t0 = performance.now();
    await new Promise((res) => {
      const poll = () => (this.map.isSourceLoaded('t' + id) || performance.now() - t0 > 8000 ? res() : setTimeout(poll, 16));
      setTimeout(poll, 0);
    });
    if (!this._flagHold && this._wantFlags()) await this._drawFlags(id, doc);
    else Object.assign(this._fc[id], { doc, ok: false });
    this._warmSoon(2500);
    return id;
  }

  release(id) { this._held?.delete(id); }

  /** How a stack is drawn: 'on' (the map shown) or 'off'. Opacity only ever switches; nothing is faded. */
  _mode(sid, mode) {
    const m = this.map;
    const on = mode === 'on';
    for (let s = 0; s < SLOTS; s++) m.setPaintProperty(`fill${s}${sid}`, 'fill-opacity', on ? 1 : 0);
    m.setPaintProperty('ufill' + sid, 'fill-opacity', on ? (this.dark ? 0.85 : 0.9) : 0);
    // (constant or by zoom only: switching them does not make MapLibre cut the stack again, see unlessSpeck)
    m.setPaintProperty('bord' + sid, 'line-opacity', on ? 1 : 0);
    m.setPaintProperty('open' + sid, 'line-opacity', on ? 1 : 0);
    m.setPaintProperty('inner' + sid, 'line-opacity', on ? INNER_OP : 0);
    const fl = on && this._flagOn(sid);
    const pat = on && this._patOn(sid);
    m.setPaintProperty('flag' + sid, 'raster-opacity-transition', { duration: 0 });
    m.setPaintProperty('flag' + sid, 'raster-opacity', fl ? 1 : 0);
    m.setPaintProperty('fpat' + sid, 'fill-opacity', pat ? (this.dark ? 0.85 : 1) : 0);
    if (fl) this._upload(sid);
    m.setPaintProperty('uline' + sid, 'line-opacity', on ? ['interpolate', ['linear'], ['zoom'], Z_PEOPLES - 0.4, 0, Z_PEOPLES + 0.4, 0.5] : 0);
  }

  /** What changed between two prepared documents. A feature is unchanged when the other map has the same
   *  outline in the same colours; everything else is changed land. Returns {lost: [old feature ids], gained:
   *  [new feature ids], t: Map('o'+id | 'n'+id -> start time in 0..1)}. Times sweep outwards from the part of
   *  the new owner that it already held, so a conquest spreads from the conqueror's side; new states stamp in
   *  one after another. */
  diff(oldDoc, newDoc) { return runSync(this._diffSteps(oldDoc, newDoc)); }

  /** diff() as a generator that yields now and then (js/steps.js): a change is worked out in slices before it is
   *  shown (prepareChange), with frames drawn in between. */
  *_diffSteps(oldDoc, newDoc) {
    const out = { lost: [], gained: [], t: new Map() };
    if (!oldDoc || !newDoc) return out;
    const key = (f) => `${gk(f.geometry)}|${f.properties.c}|${f.properties.c2}|${f.properties.u}`;
    // (the fingerprints of a newly loaded map's outlines take a while: they are made a few at a time)
    let work = 0;
    const keysOf = function* (doc) {
      const ks = new Set();
      for (const f of doc.features) { ks.add(key(f)); if (++work % 40 === 0) yield; }
      return ks;
    };
    const oldKeys = yield* keysOf(oldDoc);
    const newKeys = yield* keysOf(newDoc);
    oldDoc.features.forEach((f, i) => { if (!newKeys.has(key(f))) out.lost.push(i); });
    newDoc.features.forEach((f, i) => { if (!oldKeys.has(key(f))) out.gained.push(i); });
    const lp = (doc, f) => doc.polities[f.properties.k]?.l;
    // the anchor of each new group: the label point of its largest member that it already held
    const gainedSet = new Set(out.gained);
    const unchanged = new Set();
    newDoc.features.forEach((f, i) => { if (!gainedSet.has(i)) unchanged.add(f.properties.k); });
    const anchor = new Map();
    const anchorOf = (g) => {
      if (anchor.has(g)) return anchor.get(g);
      const ks = (newDoc.groups?.[g]?.members || []).filter((k) => newDoc.polities[k]?.l);
      const held = ks.filter((k) => unchanged.has(k));
      const best = (held.length ? held : ks).reduce((a, b) => (a == null || (newDoc.polities[b].a || 0) > (newDoc.polities[a].a || 0) ? b : a), null);
      anchor.set(g, best == null ? null : newDoc.polities[best].l);
      return anchor.get(g);
    };
    const many = out.gained.length + out.lost.length > 700;
    const raw = new Map();
    out.adv = [];
    let dMax = 12;
    const gainTests = many ? [] : out.gained.map((i) => ({ i, f: newDoc.features[i], test: null }));
    const ownerAt = (x, y) => {
      for (const gt of gainTests) {
        gt.test ||= makeAreaTest([gt.f.geometry]);
        if (gt.test(x, y)) return gt;
      }
      return null;
    };
    for (const i of out.gained) {
      const f = newDoc.features[i];
      const l = lp(newDoc, f);
      const a = anchorOf(f.properties.g);
      const d = l && a ? Math.hypot(l[0] - a[0], l[1] - a[1]) : 0;
      // a state that is new as a whole stamps in after a short stagger of its own
      const own = a && l && a[0] === l[0] && a[1] === l[1];
      raw.set('n' + i, own ? -1 - hash01(String(newDoc.polities[f.properties.k]?.n)) : d);
      if (!own) dMax = Math.max(dMax, d);
    }
    for (const i of out.lost) {
      yield;
      const f = oldDoc.features[i];
      const l = lp(oldDoc, f);
      const gt = l && !many ? ownerAt(l[0], l[1]) : null;
      raw.set('o' + i, gt ? raw.get('n' + gt.i) : -1.5);
      // one state taking this land from another: the direction it comes from (its own land towards this
      // piece). Not when the taker's own middle lies in this land (a state renamed or succeeded on the spot).
      if (gt && f.properties.u !== 1) {
        const ng = gt.f.properties.g, a = anchorOf(ng);
        const og = oldDoc.groups?.[f.properties.g], nw = newDoc.groups?.[ng];
        if (a && og && nw && nw.kind !== 'region' && og.name !== nw.name && Math.abs(a[0] - l[0]) < 170 && !testOf(f.geometry)(a[0], a[1])) {
          const { u, len } = direction(a, l);
          if (len > 0.8) out.adv.push({ i, gi: gt.i, a, l, u, len, pk: nw.pk });
        }
      }
    }
    for (const [k, d] of raw) out.t.set(k, d < 0 ? 0.15 + 0.6 * (-1 - d) : Math.min(1, d / dMax) * 0.85);
    // the colour each gained feature had on the old map (at its label point): it is shown in that colour until
    // its moment comes, so that a large state breaking up does not change all at once. Only where the old map
    // had that colour all over the feature's land, read on a grid of points in it: held in the colour of its
    // label point, a feature whose land was partly another state's or no state's painted that land too, and land
    // of one colour before and after the change took the other for a moment (from -324: the land of one state
    // went green for 0.15 s; 1721: orange land blue for 0.3 s)
    out.oc = new Map();
    if (!many) {
      const olds = [];
      for (const o of oldDoc.features) { const bb = o.properties.u !== 1 && bbOf(o.geometry); if (bb) olds.push({ o, bb }); }
      // (the state drawn at a point: where two overlap, the one in the higher slot, as the stacks draw them)
      const oldAt = (x, y) => {
        let best = null;
        for (const { o, bb } of olds) {
          if (x < bb[0] || x > bb[2] || y < bb[1] || y > bb[3] || (best && (best.properties.s || 0) >= (o.properties.s || 0))) continue;
          if (testOf(o.geometry)(x, y)) best = o;
        }
        return best;
      };
      const G = 8;
      for (const i of out.gained) {
        yield;
        const f = newDoc.features[i];
        const l = lp(newDoc, f);
        const o = l && oldAt(l[0], l[1]);
        if (!o || o.properties.c === f.properties.c) continue;
        const c = o.properties.c, bb = bbOf(f.geometry), inF = testOf(f.geometry);
        let same = !!bb;
        for (let gx = 0; same && gx < G; gx++) {
          for (let gy = 0; gy < G; gy++) {
            const x = bb[0] + ((bb[2] - bb[0]) * (gx + 0.5)) / G, y = bb[1] + ((bb[3] - bb[1]) * (gy + 0.5)) / G;
            if (inF(x, y) && oldAt(x, y)?.properties.c !== c) { same = false; break; }
          }
        }
        if (same) out.oc.set(i, c);
      }
    }
    return out;
  }

  /** Show a staged stack. Without `dur`, at once. With it, only the land that changed hands moves: the old map's
   *  changed parts, with their lines, go into the 'leave' layers (land taken by a neighbour into the sweep's);
   *  in the frame they are in, the new map comes on under them and the old one goes (the two are identical
   *  everywhere else), and each changed part eases away at its own moment, sweeping out from the new owner.
   *  Each piece takes about 55% of `dur` (400-700 ms for a single change at Normal speed). `lite` (a slow
   *  device): the old land just eases away. Resolves when the change is over. */
  show(id, doc, { dur = 0, lite = false } = {}) {
    const m = this.map;
    if (dur > 0 && !lite) wantFrames(dur + 150);   // (lite: a slow device, where keeping pace comes first)
    this._held?.delete(id);
    // (a map setSnapshot is still putting in is older than this one, and must not come on over it: a jump made while
    // the opening map was loading ended, on a slow device, with the opening map and its names on screen)
    this._snapTok = (this._snapTok || 0) + 1;
    this._finish();
    const prev = this.active;
    const oldDoc = this._docs?.[prev];
    (this._docs ||= {})[id] = doc;
    const stats = { lost: 0, gained: 0, eases: new Set(), fades: new Set() };   // eases/fades: in-between values stepped through (checks)
    if (prev !== id) {
      // the new map goes directly under the old one
      const order = ['ufill', 'uline'];
      for (let s = 0; s < SLOTS; s++) order.push('fill' + s);
      for (const l of order) m.moveLayer(l + id, 'ufill' + prev);
      m.moveLayer('flag' + id, 'flag' + prev);
      for (const l of ['open', 'inner', 'bord']) m.moveLayer(l + id, 'open' + prev);
      // (it comes on in the frame the old one goes, below: until then the old map is all there is to see. On at
      // once, under the old map while the leaving land was put in, it drew every line of land unchanged a second
      // time, bolder for a few frames, and its new borders over the old land, gone again when that land came in)
      const al = dur ? this.advanceList(oldDoc, doc) : null;
      const d = al ? al.d : null;
      const flagged = this._flagOn(id) && this._flagOn(prev);
      // land taken by a state is swept across from the taker's side (js/advance.js); the preview of this very
      // change may be on screen (setAdvance), and the sweep then goes on from where it stands
      const sweepOn = !!(al && al.items.length && !flagged && !lite && dur >= 300);
      // (a preview of the change after this one, from the map now coming on, stays: it was set while this map loaded)
      if (this._sw && !(sweepOn && this._sw.al.key === al.key) && this._sw.al.fromKey !== docKey(doc)) this._swClear();
      if (d && (d.lost.length || d.gained.length)) {
        stats.lost = d.lost.length; stats.gained = d.gained.length;
        // flags on both maps: the leaving land is drawn with its old flags into the 'X' canvas; else the old
        // map's changed land is copied to the 'leave' layers. Either is drawn over the new map, and the old
        // stack goes once they are in, so no frame shows the new map there early.
        const ffx = flagged ? this._fc[prev] : null;
        const W = Math.round(Math.max(90, Math.min(1100 * (this.durScale || 1), dur * 0.7)));
        const span = Math.max(0, dur - W);
        // items: [start, kind, j]; kinds: 'o' a leaving piece, 'n' a gained piece
        const items = [];
        // the leaving land. Land that another state takes is swept ('sw' layers, below); the rest (a state that is
        // new as a whole, land of no state) eases away in one piece.
        const leave = [];
        let nleave = 0;      // (its pieces; their lines take the same ids)
        if (flagged) d.lost.forEach((i, j) => items.push([d.t.get('o' + i) * span, 'o', j, i]));
        else {
          const swept = sweepOn ? new Set(this._sweepOf(al).pieces.map((pc) => pc.i)) : new Set();
          const jOf = new Map();
          for (const i of d.lost) {
            if (swept.has(i)) continue;
            const f = oldDoc.features[i];
            jOf.set(i, leave.length);
            items.push([d.t.get('o' + i) * span, 'o', leave.length, i]);
            leave.push({ type: 'Feature', id: leave.length, geometry: f.geometry, properties: { ...f.properties } });
          }
          // a people's land ('u', drawn under the states) that leaves goes with the states drawn over it on the old
          // map, though they stay: laid over the new map alone, it covered them for a moment in its pale colour
          // (-298, 1281: a state's land went pale for 0.15 to 0.2 s). They are the same on both maps, so they go
          // unseen, once that land is gone (the leave layers draw them over it).
          const ub = [];
          for (const i of jOf.keys()) {
            const f = oldDoc.features[i], b = f.properties.u === 1 && bbOf(f.geometry);
            if (!b) continue;
            // (points of that land, on a grid: a state is taken along when one of them lies in it, or when its box
            // meets the land's where the land is too small for the grid)
            const inU = testOf(f.geometry), pts = [];
            for (let gx = 0; gx < 8; gx++) for (let gy = 0; gy < 8; gy++) {
              const x = b[0] + ((b[2] - b[0]) * (gx + 0.5)) / 8, y = b[1] + ((b[3] - b[1]) * (gy + 0.5)) / 8;
              if (inU(x, y)) pts.push([x, y]);
            }
            ub.push({ i, b, pts });
          }
          if (ub.length) {
            oldDoc.features.forEach((f, k) => {
              if (jOf.has(k) || swept.has(k) || f.properties.u === 1 || !(f.properties.k >= 0)) return;
              const b = bbOf(f.geometry);
              if (!b) return;
              const hit = ub.find((u) => b[0] < u.b[2] && b[2] > u.b[0] && b[1] < u.b[3] && b[3] > u.b[1]
                && (!u.pts.length || u.pts.some(([x, y]) => x >= b[0] && x <= b[2] && y >= b[1] && y <= b[3] && testOf(f.geometry)(x, y))));
              if (!hit) return;
              jOf.set(k, leave.length);
              items.push([d.t.get('o' + hit.i) * span + W * 0.4, 'o', leave.length, k]);
              leave.push({ type: 'Feature', id: leave.length, geometry: f.geometry, properties: { ...f.properties } });
            });
          }
          // the states drawn over the leaving land on the old map, along where they meet it ('leave-top' layers, over
          // the sweep too). Each state's land is simplified for the screen on its own, so neighbours overlap by a
          // pixel or two along their borders, and the one drawn on top covers that strip; laid over the new map
          // alone, the leaving land (or the sweep's slices of it) covered its neighbour's side of the border in its
          // own colour until it was gone (Moghulistan's border with the Kazakh Khanate went from yellow to blue for
          // 0.3 s in each change of the khanate from 1483 to 1490), and an enclave in its shape whole (the Comtat
          // Venaissin in each change of France from 1600 to 1769, Tver in Moscow's of 1475 and 1482). That land is
          // drawn again over it, with its lines, and goes once the land under it has gone; a state over it in turn
          // the same (by slot, from the lowest).
          const gone = new Map();   // the land that goes: feature -> the moment it has gone
          for (const it of items) if (it[1] === 'o') gone.set(it[3], Math.max(gone.get(it[3]) ?? 0, it[0] + W * 0.4));
          if (sweepOn) {
            const Wsw = Math.max(240, dur * 0.78), lag = Math.max(0, dur * 0.9 - Wsw);   // (as the sweep goes, below)
            for (const i of swept) gone.set(i, (d.t.get('o' + i) || 0) * lag + Wsw);
          }
          // (6 pixels out from each stretch of border: what the two simplified outlines can differ by at this zoom)
          const pad = (6 * 360) / (512 * 2 ** m.getZoom());
          const tops = overLeaving(oldDoc, gone, new Set([...d.lost, ...jOf.keys()]), pad, W * 0.4);
          const topJ = new Map();   // state -> the id of its land drawn again
          for (const tp of tops) {
            const f = oldDoc.features[tp.k], g = partsInBoxes(f.geometry, tp.boxes);
            if (!g) continue;
            tp.parts = (g.type === 'Polygon' ? [g.coordinates] : g.coordinates).map((poly) => boxOf(poly[0]));
            topJ.set(tp.k, leave.length);
            items.push([tp.t, 'o', leave.length, tp.k]);
            leave.push({ type: 'Feature', id: leave.length, geometry: g, properties: { ...f.properties, top: 1 } });
          }
          stats.top = topJ.size;
          // and its lines on the old map, with the id of their land ('leave-line'). A border between two pieces that
          // both leave is drawn by each of them, the two copies apart by up to a pixel or two where the map is cut
          // for the screen: each copy takes the id of the piece that goes last (js/outline.js gives the piece
          // across, 'nb'). (Each copy went with its own piece: when the first went, its copy went with it, and the
          // line stepped to the other copy, or under the edge of the land still there, until that went too, the
          // border of Western Moghulistan and the Kazakh Khanate in 1519.)
          const tl = new Map();
          for (const it of items) if (it[1] === 'o') tl.set(it[2], it[0]);
          for (const ol of oldDoc.outlines || []) {
            let j = jOf.get(ol.properties.fi);
            if (j == null) continue;
            const jn = ol.properties.nb >= 0 ? jOf.get(ol.properties.nb) : null;
            if (jn != null && tl.get(jn) > tl.get(j)) j = jn;
            leave.push({ type: 'Feature', id: j, geometry: ol.geometry, properties: ol.properties });
          }
          // the lines of the land drawn again over it: its own round the parts drawn, and the leaving land's along
          // their border (round an enclave whose larger neighbour has no hole for it, only the enclave has a line)
          if (topJ.size) {
            const { own, across } = bordersOf(oldDoc);
            const put = (ol, j) => {
              const jn = ol.properties.nb >= 0 ? topJ.get(ol.properties.nb) : null;
              if (jn != null && tl.get(jn) > tl.get(j)) j = jn;
              leave.push({ type: 'Feature', id: j, geometry: ol.geometry, properties: { ...ol.properties, top: 1 } });
            };
            const inside = (b, r) => b[0] >= r[0] - 1e-9 && b[1] >= r[1] - 1e-9 && b[2] <= r[2] + 1e-9 && b[3] <= r[3] + 1e-9;
            for (const tp of tops) {
              const j = topJ.get(tp.k);
              if (j == null) continue;
              // (each line lies along one part, within its box)
              for (const ol of own.get(tp.k) || []) { const b = boxOf(ol.geometry.coordinates.flat()); if (tp.parts.some((r) => inside(b, r))) put(ol, j); }
              for (const lo of new Set(tp.lows)) {
                const jl = topJ.get(lo) ?? jOf.get(lo);   // (swept land: its edges are the sweep's)
                if (jl != null) for (const ol of across.get(lo)?.get(tp.k) || []) if (ol.properties.fi === lo) put(ol, jl);
              }
              // and the other states' copies of its borders with them: each border is drawn from both sides, and
              // the land drawn again covered the copy of a state that stays on its own side (Persia's border with
              // Russia went thin for 0.3 s in each change of Persia's neighbours from 1890 to 1895), and of leaving
              // land drawn over it on the old map (it is drawn whole: in 1517 -> 1519 a state over the leaving land
              // to its north lay over the copy of the land leaving to its south, and that border went thin and
              // green for 1.5 s). Such a copy goes with its land, or with the land drawn again if that goes later
              for (const [z, ls] of across.get(tp.k) || []) {
                if (topJ.has(z) || swept.has(z) || tp.lows.includes(z)) continue;
                const jz = jOf.get(z) ?? j;
                for (const ol of ls) {
                  if (ol.properties.fi !== z) continue;
                  const b = boxOf(ol.geometry.coordinates.flat());
                  if (tp.parts.some((r) => inside(b, [r[0] - pad, r[1] - pad, r[2] + pad, r[3] + pad]))) put(ol, jz);
                }
              }
            }
          }
          nleave = jOf.size + topJ.size;
        }
        const light = (hex) => { try { const [L, C, H] = hexToLch(hex); return lchToHex([Math.min(0.97, L + (1 - L) * 0.45), C * 0.7, H]); } catch { return hex; } };
        const paper = this.dark ? '#3a352c' : '#f6f1e4';
        const fx = d.gained.map((i, j) => {
          const p = doc.features[i].properties;
          return { type: 'Feature', id: j, geometry: doc.features[i].geometry,
            properties: { ce: p.ce, oc: d.oc.get(i) || p.c, lc: flagged && this._fc[id].fills?.has(i) ? paper : light(p.c) } };
        });
        const nfx = fx.length;
        // and the new map's lines of the land held in its old colour, with the id of their land ('fx-cover-line')
        if (!flagged) {
          const held = new Map();
          d.gained.forEach((i, j) => { if (d.oc.has(i) && d.t.get('n' + i) > 0) held.set(i, j); });
          // (a border between two pieces of it goes with the cover that goes last, as the leaving land's lines do)
          if (held.size) {
            for (const ol of doc.outlines || []) {
              let i = ol.properties.fi;
              if (!held.has(i)) continue;
              const n = ol.properties.nb;
              if (n >= 0 && held.has(n) && d.t.get('n' + n) > d.t.get('n' + i)) i = n;
              fx.push({ type: 'Feature', id: held.get(i), geometry: ol.geometry, properties: ol.properties });
            }
          }
        }
        // (the leaving land's states are cleared only when its new data is in, below: until the source has cut its
        // tiles again it still draws the last change's land, which its states hold faded out; cleared here, that
        // land came back at full strength, in its colours of two maps ago, for a frame or more of each change
        // that followed another closely: from 1990 and from 1992 in the test browser)
        m.removeFeatureState({ source: 'fx' });
        // (with flags the leaving land is already in the 'X' canvas in its old flags: no plain-colour cover)
        d.gained.forEach((i, j) => items.push([d.t.get('n' + i) * span, 'n', j, i, !flagged && d.oc.has(i) && d.t.get('n' + i) > 0]));
        items.sort((a, b) => a[0] - b[0]);
        const run = this._run = { items, i: 0, act: [], t0: null, id, on: false, prev, nfx, nleave, W, lite: lite || dur < 200, ffx, alpha: new Map(), dirty: false };
        const tLoad = performance.now();
        stats.leaveN = leave.length;
        const loads = [this._load('leave', leave), this._load('fx', fx)];
        if (sweepOn) loads.push(this._swLoad(al));
        if (ffx) {
          // the leaving land, in its old flags (or its plain colour where it had none), at full strength
          const X = this._fc.X;
          X.ext = ffx.ext;
          run.lostIdx = d.lost;
          run.plain = new Map(d.lost.map((i) => [i, oldDoc.features[i].properties.c]));
          run.paintX = () => { try { paint(X.cv, oldDoc, ffx.fills, ffx.imgs, ffx.ext, { which: d.lost, alpha: run.alpha, plain: run.plain }); } catch { /* no canvas: the change shows without the old flags */ } };
          run.paintX();
          m.getSource('fsrcX').setCoordinates(ffx.ext.coords);
          m.getSource('fsrcX').play();
          m.setPaintProperty('flagX', 'raster-opacity', 1);
          loads.push(new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
        }
        Promise.all(loads).then(() => {
          if (this._run !== run) return;
          stats.loadMs = Math.round(performance.now() - tLoad);   // (how long the change waited for its layers: checks)
          m.removeFeatureState({ source: 'leave' });   // (its data is in: the land of this change, all of it drawn)
          if (!flagged) d.gained.forEach((i, j) => { if (d.oc.has(i) && d.t.get('n' + i) > 0) m.setFeatureState({ source: 'fx', id: j }, { c: 1 }); });
          run.on = true;
          this._mode(id, 'on');
          this._mode(prev, 'off');
          run.t0 = performance.now();
          // in the same frame: the slices not taken yet keep the old colour over the new map, and the front moves
          // on across them (each piece in turn, by its distance from the taker's side), the arrows growing with it
          if (sweepOn && this._sw?.al.key === al.key) {
            const st = this._sw, Wsw = Math.max(240, dur * 0.78), lag = Math.max(0, dur * 0.9 - Wsw);
            st.leaving = false; st.done = null;       // (a preview easing away is taken over by the change)
            this._swMode('run');
            this._swGo(1, Wsw, { delay: (p) => (d.t.get('o' + st.sw.pieces[p].i) || 0) * lag, alpha: 1, adur: 260 });
            this._swApply();                          // the states now, not in the next frame: this one shows the new map
          }
          const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
          const q = (v) => Math.round(v * 32) / 32;      // stepped: a feature state is set only when its step changes
          const tick = () => {
            if (this._run !== run) return;
            const now = performance.now() - run.t0;
            while (run.i < run.items.length && run.items[run.i][0] <= now) run.act.push({ it: run.items[run.i++], last: {} });
            run.act = run.act.filter((a) => {
              const [t0, kind, j, i, covered] = a.it;
              const u = Math.min(1, (now - t0) / run.W);
              const out = q(1 - ease(u / 0.4));
              let st;
              if (kind === 'o') {
                if (run.ffx) { if (run.alpha.get(i) !== out) { run.alpha.set(i, out); run.dirty = true; } }
                else st = { o: out };
                if (st && st.o !== a.last.o) m.setFeatureState({ source: 'leave', id: j }, st);
                if (out > 0 && out < 1) stats.fades.add(out);
                a.last = st || a.last;
              } else {
                // (no lighter tint and no outline blinking in and out any more: the land just changes hands)
                const s2 = { c: covered ? out : 0, a: 0, e: 0 };
                if (s2.c !== a.last.c || s2.a !== a.last.a || s2.e !== a.last.e) { m.setFeatureState({ source: 'fx', id: j }, s2); a.last = s2; if (s2.e > 0 && s2.e < 0.85) stats.eases.add(s2.e); }
              }
              return u < 1;
            });
            if (run.dirty) { run.dirty = false; run.paintX(); }
            if (run.i < run.items.length || run.act.length) run.raf = requestAnimationFrame(tick);
            else if (run.ffx) m.getSource('fsrcX').pause();
          };
          tick();
        });
      } else { this._mode(id, 'on'); this._mode(prev, 'off'); }
      this._out = prev;
    } else this._mode(id, 'on');
    this.active = id;
    this.lastChange = stats;
    this.snapshotYear = doc ? doc.year : null;
    // names change when about a third of the land has moved
    clearTimeout(this._lblT);
    const names = () => { this._labelTones(true); this._setData('labels', doc?.labels || EMPTY); this._setData('label-lines', doc?.labelLines || EMPTY); };
    if (dur) this._lblT = setTimeout(names, dur * 0.3); else names();
    this._sel();
    this._warLayers();
    if (!this._run && prev !== id) { this._out = null; this._flagsAfter(); return Promise.resolve(); }
    // the change lasts `dur` from the moment the leaving land is drawn (at most 400 ms after this call)
    const run = this._run;
    return new Promise((res) => {
      const t0 = performance.now();
      const wait = () => {
        if (this._run !== run) return res();
        if (run.t0 == null && performance.now() - t0 < 400) { this._endT = setTimeout(wait, 16); return; }
        this._endT = setTimeout(() => { if (this._run === run) this._finish(); res(); }, Math.max(0, dur - (performance.now() - (run.t0 ?? performance.now()))));
      };
      wait();
    });
  }

  /** setData and wait until the source's tiles are in (at most 400 ms). */
  async _load(id, features) {
    const gen = this._gen ||= {};
    gen[id] = (gen[id] || 0) + 1;     // (_warmUp: whether someone else has put data in since)
    try { await setFeatures(this.map.getSource(id), features); } catch { /* reported by the source */ }
    const t0 = performance.now();
    while (!this.map.isSourceLoaded(id) && performance.now() - t0 < 400) await new Promise((r) => setTimeout(r, 8));
  }

  _warmSoon(ms) {
    if (this._warmed || this._warmT || reduceMotion()) return;
    this._warmT = setTimeout(() => { this._warmT = null; this._warmUp(); }, ms);
  }

  /** A GL program is compiled the first time something is drawn with it, and the overlays of a change (the
   *  sweep, the new land's tint, the arrows) use six programs nothing else uses, and the occupation hatching four
   *  more: compiled in the first change played (or the first with an occupation), they held up its first frames
   *  (100 ms and more on some machines). Here, while nothing moves, a
   *  square of each overlay is drawn for a frame and taken away again. It is never seen: the opacity of each of
   *  these layers is a feature state that is 0 until a change sets it (the leaving land, at 1 unless a change
   *  sets it, has the programs of the sweep, but for its lines: a line with 'w' set, which they draw at 0). What a
   *  change puts in meanwhile stays (_load's count). */
  async _warmUp() {
    const m = this.map;
    if (this._warmed) return;
    if (this._run || this._sw || this._ret || !m.isStyleLoaded()) { this._warmSoon(1000); return; }
    this._warmed = true;
    const b = m.getBounds(), c = m.getCenter();
    const r = Math.max(0.05, Math.min(5, (b.getEast() - b.getWest()) * 0.02));
    const sq = { type: 'Polygon', coordinates: [[[c.lng - r, c.lat - r], [c.lng + r, c.lat - r], [c.lng + r, c.lat + r], [c.lng - r, c.lat + r], [c.lng - r, c.lat - r]]] };
    const g = '#808080';
    const f = (id, properties) => ({ type: 'Feature', id, geometry: sq, properties });
    // the sweep: a slice (sw-new) and a piece of edge (sw-cover), both at n = 0
    // the occupation hatching's twin layers (in 'occwarm', at opacity 0 whatever the data)
    if (!m.hasImage('hatch-' + g)) m.addImage('hatch-' + g, hatch(g, this.dark), { pixelRatio: 2 });
    const data = { fx: [f(0, { oc: g, lc: g, ce: g })], arr: [f(0, { c: g })], sw: [f(0, { t: 's', c: g, c2: g, oc: g, oc2: g }), f(1, { t: 'ct', c: g, c2: g })],
      occwarm: [f(0, { pat: 'hatch-' + g, ce: g })],
      leave: [{ type: 'Feature', id: 0, geometry: { type: 'LineString', coordinates: [[c.lng - r, c.lat], [c.lng + r, c.lat]] }, properties: { ol: 1, e: 'b', pa: 1e9, w: 1 } }] };
    // (the sweep's layers are off while no advance is loaded: these two go on first, so that their tiles are cut with them)
    const on = this._sw ? [] : ['sw-new', 'sw-cover'];
    for (const l of on) m.setLayoutProperty(l, 'visibility', 'visible');
    // (_load counts at once, before its first await: the count read right after the call is this load's)
    const mine = {};
    await Promise.all(Object.entries(data).map(([id, fs]) => { const p = this._load(id, fs); mine[id] = this._gen[id]; return p; }));
    // two frames drawn (or half a second: a tab in the background draws none)
    for (let i = 0; i < 2; i++) await new Promise((res) => { m.once('render', res); m.triggerRepaint(); setTimeout(res, 500); });
    for (const id of Object.keys(data)) if (this._gen[id] === mine[id]) this._load(id, []);
    if (on.length) this._swMode(this._sw?.mode || 'off');
  }

  /** End the change on screen at once: the old map goes, the overlays switch off. */
  _finish() {
    const r = this._run;
    if (r) {
      cancelAnimationFrame(r.raf);
      this._run = null;
      if (!r.on) { r.on = true; this._mode(r.id, 'on'); }   // (ended before its leaving land was in)
      this._mode(r.prev, 'off');
      for (let j = 0; j < r.nfx; j++) this.map.setFeatureState({ source: 'fx', id: j }, { c: 0, a: 0, e: 0 });
      // (the leaving land goes now: emptying the source takes effect only when its tiles are cut again)
      for (let j = 0; j < r.nleave; j++) this.map.setFeatureState({ source: 'leave', id: j }, { o: 0 });
      this.map.getSource('leave').setData(EMPTY);
      this.map.getSource('fx').setData(EMPTY);
      if (r.ffx) {
        this.map.setPaintProperty('flagX', 'raster-opacity', 0);
        this.map.getSource('fsrcX').pause();
        this._fc.X.cv.width = this._fc.X.cv.height = 1;   // the leaving land's canvas is not needed until the next change
      }
      this._flagsAfter();
      // the change is over: the new map holds all the land taken; the arrows fade out, then a preview that
      // arrived meanwhile (of the next change) comes on
      const nx = this._advNext, st = this._sw;
      this._advNext = null;
      if (st && st.mode === 'run') {
        st.P.fill(1); st.tw = []; st.fin = true;
        this._swMode('off');
        this._swGo(1, 1, { alpha: 0, adur: 380 });
        st.done = () => { if (this._sw === st) this._swClear(); if (nx && !this._run) this.setAdvance(nx.al, nx.frac); };
      } else if (nx) this.setAdvance(nx.al, nx.frac);
    }
    clearTimeout(this._endT);
    this._out = null;
  }

  // ---------------------------------------------------------------- one state advancing into another's land
  /** What the change from one prepared map to the next takes from whom: {to, d (the diff), dir: Map(old feature
   *  index -> {u}), items: the largest pieces taken, [{i, u, geom, B (where the taker's line of advance enters
   *  the piece), l, c, c2, ce (the taker's colours)}]}. Remembered per pair of maps. */
  advanceList(oldDoc, newDoc) { return runSync(this._advSteps(oldDoc, newDoc)); }

  /** Work a change out ahead of showing it, in slices with frames drawn in between: what changes hands, who takes
   *  what, and the pieces of its sweep. show(), sweepPx() and setAdvance() then find it done. Travel calls this
   *  for each map it loads (js/travel.js), the preview for the next change (main.js updateAdvance). */
  async prepareChange(oldDoc, newDoc, { sweep = true } = {}) {
    if (!oldDoc || !newDoc || oldDoc === newDoc) return null;
    const al = await runSliced(this._advSteps(oldDoc, newDoc));
    if (sweep && al?.items.length && !al.sw) await runSliced(this._sweepSteps(al));
    return al;
  }

  /** The map shown (the old map of the next change). */
  shownDoc() { return this._docs?.[this.active] || null; }

  *_advSteps(oldDoc, newDoc) {
    if (!oldDoc || !newDoc || oldDoc === newDoc) return null;
    // (a stored map can be loaded as a new object each time: the pair is known by what it holds)
    const key = docKey(oldDoc) + '>' + docKey(newDoc);
    const known = ADV.get(key);
    if (known) return known;
    const d = yield* this._diffSteps(oldDoc, newDoc);
    yield;
    const items = [];
    for (const v of d.adv) {
      yield;
      const f = oldDoc.features[v.i], nf = newDoc.features[v.gi].properties;
      const test = testOf(f.geometry);
      let B = v.l;
      for (let t = 1; t < 40; t++) {
        const x = v.a[0] + ((v.l[0] - v.a[0]) * t) / 40, y = v.a[1] + ((v.l[1] - v.a[1]) * t) / 40;
        if (test(x, y)) { B = [x, y]; break; }
      }
      // the arrow in a deep shade of the taker's colour (a light one at night)
      let ac = nf.ce;
      try { const [L, C, H] = hexToLch(nf.c); ac = lchToHex(this.dark ? [Math.max(L, 0.74) + 0.06, Math.min(0.2, C * 0.95), H] : [Math.min(L, 0.56) - 0.1, Math.min(0.2, C * 1.15), H]); } catch { /* keep the edge colour */ }
      items.push({ ...v, geom: f.geometry, B, area: oldDoc.polities[f.properties.k]?.a || 0, c: nf.c, c2: nf.c2, ce: ac, oc: f.properties.c, oc2: f.properties.c2 });
    }
    items.sort((a, b) => b.area - a.area);
    // a piece that lies on a larger piece of this list (sketch maps can overlap) is not swept separately; and
    // where two arrows would start close together pointing the same way, only the larger piece's is drawn
    const items0 = items.splice(0);
    for (const v of items0) {
      if (items.length >= ADV_MAX) break;
      if (items.some((o) => testOf(o.geom)(v.l[0], v.l[1]))) continue;
      v.noArrow = items.some((o) => !o.noArrow && Math.hypot(o.B[0] - v.B[0], amercY(o.B[1]) - amercY(v.B[1])) < 1.6 && o.u[0] * v.u[0] + o.u[1] * v.u[1] > 0.9);
      items.push(v);
    }
    // the taker's own land on the old map near each piece (its border with the piece is overrun as it advances)
    for (const v of items) {
      yield;
      const bb = bbOf(v.geom);
      if (!bb || v.pk == null) continue;
      const polys = [];
      for (const f of oldDoc.features) {
        if (f.properties.u === 1 || oldDoc.groups?.[f.properties.g]?.pk !== v.pk) continue;
        const b2 = bbOf(f.geometry);
        if (!b2 || b2[0] > bb[2] + 0.5 || b2[2] < bb[0] - 0.5 || b2[1] > bb[3] + 0.5 || b2[3] < bb[1] - 0.5) continue;
        for (const poly of f.geometry.type === 'Polygon' ? [f.geometry.coordinates] : f.geometry.coordinates) polys.push(poly);
      }
      if (polys.length) v.tk = { type: 'MultiPolygon', coordinates: polys };
    }
    const out = { fromKey: docKey(oldDoc), key, d, items, dir: new Map(d.adv.map((v) => [v.i, v])) };
    // (worked out meanwhile by another call: that one is kept, its features may be on the map already)
    if (ADV.has(key)) return ADV.get(key);
    if (ADV.size > 6) ADV.delete(ADV.keys().next().value);
    ADV.set(key, out);
    return out;
  }

  /** The features of a change's advance, built once per change (js/advance.js sweepParts): {fs (for 'sw'), ar
   *  (for an arrow source), pieces: [{i (old feature), band: [[ids] per slice], front: [id | null], arrows: [id | null],
   *  lo, hi, minTip, maxTip}]}. */
  _sweepOf(al) { return al.sw || runSync(this._sweepSteps(al)); }

  *_sweepSteps(al) {
    if (al.sw) return al.sw;
    const fs = [], ar = [], pieces = [];
    let id = 0, aid = 0;
    for (const v of al.items) {
      yield;
      const inside = areaIndex(v.geom);
      yield;
      const tk = v.tk ? areaIndex(v.tk) : () => false;
      yield;
      const parts = yield* sweepSteps(v.geom, v.u, N_SL, inside, tk);
      if (!parts.slices.some(Boolean)) continue;
      const pc = { i: v.i, band: [], front: [], arrows: [], lo: parts.lo, hi: parts.hi };
      const add = (geometry, properties) => { fs.push({ type: 'Feature', id, geometry, properties }); return id++; };
      for (let j = 0; j < N_SL; j++) {
        const ids = [];
        if (parts.slices[j]) ids.push(add(parts.slices[j], { t: 's', c: v.c, c2: v.c2, oc: v.oc, oc2: v.oc2 }));
        if (parts.take[j]) ids.push(add(parts.take[j], { t: 'ct', c: v.c, c2: v.c2 }));
        if (parts.keep[j]) ids.push(add(parts.keep[j], { t: 'ck' }));
        pc.band.push(ids);
      }
      for (let j = 0; j < N_SL - 1; j++) pc.front.push(parts.fronts[j] ? add(parts.fronts[j], { t: 'f' }) : null);
      // the arrow, in K_AR lengths: from a little inside the taker's land, across the border, to just ahead of
      // the front (from a fifth of the way in to near the far side)
      const span = parts.hi - parts.lo, bx = v.B[0], by = amercY(v.B[1]);
      const sB = bx * v.u[0] + by * v.u[1];
      pc.minTip = sB + Math.max(0.35, span * 0.2);
      pc.maxTip = Math.max(pc.minTip, parts.hi - span * 0.08);
      const back = Math.min(2.5, Math.max(0.6, (pc.maxTip - sB) * 0.3));
      const w = Math.min(1, Math.max(0.14, (pc.maxTip - sB + back) * 0.05));
      const pt = (t) => [bx + v.u[0] * t, unmercY(by + v.u[1] * t)];
      for (let k = 0; k < K_AR; k++) {
        if (v.noArrow) { pc.arrows.push(null); continue; }
        const g = arrow(pt(-back), pt(pc.minTip + ((pc.maxTip - pc.minTip) * k) / (K_AR - 1) - sB), w);
        if (g) { ar.push({ type: 'Feature', id: aid, geometry: g, properties: { c: v.ce } }); pc.arrows.push(aid++); } else pc.arrows.push(null);
      }
      pieces.push(pc);
    }
    // (done meanwhile by another call: that one is kept, its ids may be on the map already)
    al.sw ||= { fs, ar, pieces };
    return al.sw;
  }

  /** Put a change's advance into the 'sw' source and an arrow source (once per change, one load at a time); resolves when
   *  its tiles are in. */
  _swLoad(al) {
    if (this._sw?.al.key === al.key) return this._sw.ready;
    const sw = this._sweepOf(al), n = sw.pieces.length;
    // (the advance replaced: its arrows fade out in their source, and this one takes the other)
    if (this._sw) this._arrRetire(this._sw);
    const as = this._ret?.st.as === ARR[0] ? ARR[1] : ARR[0];
    const st = this._sw = { al, sw, as, mode: 'off', P: new Float64Array(n), tw: [], k: new Int16Array(n).fill(-1), alpha: 0, atw: null, nS: new Map(), fS: new Map(), aS: new Map(), target: null };
    // (the layers go on now, before the data, so that its tiles are cut with them; the states of what the sources
    // still hold are cleared first: with none, nothing shows)
    this.map.removeFeatureState({ source: 'sw' });
    this.map.removeFeatureState({ source: as });
    this._swMode('off');
    st.ready = this._swChain = (this._swChain || Promise.resolve()).catch(() => {}).then(async () => {
      if (this._sw !== st) return;
      this.map.removeFeatureState({ source: 'sw' });
      this.map.removeFeatureState({ source: as });
      st.nS.clear(); st.fS.clear(); st.aS.clear(); st.k.fill(-1);
      await Promise.all([this._load('sw', sw.fs), this._load(as, sw.ar)]);
      // (a preview set again while this loaded may have moved already: its states go in with the data)
      if (this._sw === st && st.mode !== 'off') this._swApply();
    });
    return st.ready;
  }

  _swClear() {
    const st = this._sw;
    this._sw = null;
    this._swMode('off');
    this.advanceShown = { arrows: 0, bites: 0, mode: 'off' };
    if (!st) return;
    this._arrRetire(st);               // its arrows fade out if they still show
    this._swChain = (this._swChain || Promise.resolve()).catch(() => {}).then(async () => {
      if (this._sw) return;            // another advance was loaded meanwhile: it replaced the data
      await this._load('sw', []);
    });
  }

  /** An advance replaced or cleared: its arrows, if they still show, fade out over 300 ms in their source (one
   *  advance at a time; an older one still fading goes at once), and the source is emptied. The next change's
   *  arrows come in the other source meanwhile, so the arrows of two changes a year apart cross-fade: they used
   *  to vanish in one frame when the next change began. */
  _arrRetire(st) {
    const m = this.map, old = this._ret;
    if (old) { cancelAnimationFrame(old.raf); this._ret = null; this._load(old.st.as, []); }
    const ids = st.sw.pieces.map((pc, p) => (st.k[p] >= 0 ? pc.arrows[st.k[p]] : null)).filter((id) => id != null);
    if (!(st.alpha > 0.02) || !ids.length || reduceMotion()) { this._load(st.as, []); return; }
    const r = this._ret = { st, raf: 0 }, a0 = st.alpha, t0 = performance.now(), dur = 300;
    wantFrames(dur + 100);
    let last = -1;
    const step = () => {
      if (this._ret !== r) return;
      const u = Math.min(1, (performance.now() - t0) / dur), a = Math.round(a0 * (1 - easeOutCubic(u)) * 48) / 48;
      if (a !== last) { last = a; for (const id of ids) m.setFeatureState({ source: st.as, id }, { a }); }
      if (u < 1) r.raf = requestAnimationFrame(step);
      else { this._ret = null; this._load(st.as, []); }
    };
    r.raf = requestAnimationFrame(step);
  }

  /** The advance's mode: 'pre' (over the old map), 'run' (over the new map) or 'off'. Its layers are on while an
   *  advance is loaded and its change is not over, whatever the mode; the feature states set by _swApply for the
   *  mode choose what they show (see the layers). */
  _swMode(mode) {
    if (this._sw) this._sw.mode = mode;
    const m = this.map;
    if (!m.getLayer('sw-new')) return;
    const v = this._sw && !this._sw.fin ? 'visible' : 'none';
    for (const l of SW_LAYERS) if (m.getLayoutProperty(l, 'visibility') !== v) m.setLayoutProperty(l, 'visibility', v);
  }

  /** Move each piece's front (0: nothing taken, 1: all of it) to `to` over `dur` ms (from `delay(p)` ms on for
   *  piece p), and the arrows' opacity to `alpha` over `adur` ms. Runs frames only while something moves. */
  _swGo(to, dur, { delay = null, alpha = null, adur = 350, ease = easeInOutSine } = {}) {
    const st = this._sw;
    if (!st) return;
    const now = performance.now(), still = reduceMotion();   // reduced motion: every move ends at once
    st.sw.pieces.forEach((pc, p) => { st.tw[p] = { from: st.P[p], to, t0: still ? now : now + (delay ? delay(p) : 0), dur: still ? 1 : Math.max(1, dur), ease }; });
    if (alpha != null) st.atw = { from: st.alpha, to: alpha, t0: now, dur: still ? 1 : Math.max(1, adur) };
    if (!still) wantFrames(Math.max(dur, alpha != null ? adur : 0) + 150);
    if (!this._swRaf) this._swRaf = requestAnimationFrame(() => this._swStep());
  }

  _swStep() {
    this._swRaf = null;
    const st = this._sw;
    if (!st) return;
    const now = performance.now();
    let busy = false;
    st.sw.pieces.forEach((pc, p) => {
      const tw = st.tw[p];
      if (!tw) return;
      const u = (now - tw.t0) / tw.dur;
      st.P[p] = u <= 0 ? tw.from : u >= 1 ? tw.to : tw.from + (tw.to - tw.from) * tw.ease(u);
      if (u >= 1) st.tw[p] = null; else busy = true;
    });
    if (st.atw) {
      const u = (now - st.atw.t0) / st.atw.dur;
      st.alpha = u >= 1 ? st.atw.to : st.atw.from + (st.atw.to - st.atw.from) * easeOutCubic(Math.max(0, u));
      if (u >= 1) st.atw = null; else busy = true;
    }
    this._swApply();
    if (busy) this._swRaf = requestAnimationFrame(() => this._swStep());
    else if (st.done) { const done = st.done; st.done = null; done(); }
  }

  /** The feature states for where each front stands: the slice at the front between its two colours, the
   *  front line crossfading from one cut to the next, and the arrow of the right length. */
  _swApply() {
    const st = this._sw, m = this.map, Q = 48;
    const set = (src, cache, key, id, v) => {
      if (id == null) return;
      const q = Math.round(v * Q) / Q;
      if (cache.get(id) === q) return;
      cache.set(id, q);
      m.setFeatureState({ source: src, id }, { [key]: q });
    };
    // a slice and its edges: before the change 'n', the part taken (in the taker's colour over the old map); while
    // it runs 'o', the part not taken yet (in its old colour over the new map), with 'n' at 0. Once the change is
    // over ('off') only the arrows move.
    const run = st.mode === 'run', on = st.mode !== 'off';
    const band = (id, v) => {
      const q = Math.round(v * Q) / Q, c = run ? 2 + q : q;
      if (st.nS.get(id) === c) return;
      st.nS.set(id, c);
      m.setFeatureState({ source: 'sw', id }, run ? { n: 0, o: 1 - q } : { n: q });
    };
    let arrows = 0, bites = 0;
    st.sw.pieces.forEach((pc, p) => {
      const x = st.P[p] * N_SL;
      if (on) {
        pc.band.forEach((ids, j) => { const v = Math.max(0, Math.min(1, x - j)); for (const id of ids) band(id, v); });
        pc.front.forEach((id, j) => set('sw', st.fS, 'f', id, Math.max(0, Math.min(1, 1 - Math.abs(x - (j + 1))))));
      }
      const span = pc.hi - pc.lo, tip = pc.lo + st.P[p] * span + span * 0.12;
      const k = Math.round(Math.max(0, Math.min(1, (tip - pc.minTip) / ((pc.maxTip - pc.minTip) || 1))) * (K_AR - 1));
      if (st.k[p] !== k && st.k[p] >= 0) set(st.as, st.aS, 'a', pc.arrows[st.k[p]], 0);
      st.k[p] = k;
      set(st.as, st.aS, 'a', pc.arrows[k], st.alpha);
      if (st.alpha > 0.02 && pc.arrows[k] != null) arrows++;
      if (st.P[p] > 0.001) bites++;
    });
    this.advanceShown = { arrows, bites, mode: st.mode };   // for the checks
  }

  /** The preview of the next change (main.js, from three years before it): arrows from each state that is
   *  about to take land, and the first `frac` of that land already in its colour, the border moved forward. It
   *  eases from where it stood; null eases it away. While a change runs the preview waits for its end. */
  setAdvance(al, frac = 0) {
    if (this._run) { this._advNext = { al, frac }; return; }
    this._advNext = null;
    const st = this._sw;
    if (!al || !al.items.length) {
      if (st && !st.leaving) {
        st.leaving = true;
        this._swGo(0, 380, { alpha: 0, adur: 320 });
        st.done = () => { if (this._sw === st) this._swClear(); };
      }
      return;
    }
    const target = Math.round(frac * N_SL) / N_SL;
    const go = () => {
      const cur = this._sw;
      if (this._run || cur?.al.key !== al.key) return;
      cur.leaving = false; cur.done = null; cur.target = target;
      this._swMode('pre');
      this._swGo(target, cur.alpha > 0.5 ? 520 : 700, { alpha: 1, adur: 450 });
    };
    if (st?.al.key === al.key) { if (st.target !== target || st.mode !== 'pre' || st.leaving) go(); return; }
    this._swLoad(al).then(go);
  }

  /** For play (js/travel.js): how large the largest piece of land that a state takes on the change from the map
   *  shown to `doc` is drawn now, in pixels (the shorter side of its box; 0 when no state takes land on screen).
   *  A change that can be seen gets the time its sweep needs. */
  sweepPx(doc) {
    const old = this._docs?.[this.active];
    const al = old && doc && old !== doc ? this.advanceList(old, doc) : null;
    if (!al?.items.length) return 0;
    const m = this.map, cv = m.getCanvas(), W = cv.clientWidth, H = cv.clientHeight;
    let best = 0;
    for (const v of al.items) {
      const bb = bbOf(v.geom);
      if (!bb) continue;
      const c = m.project([(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2]);
      if (!(c.x >= 0 && c.y >= 0 && c.x <= W && c.y <= H)) continue;   // not on screen
      const a = m.project([bb[0], bb[1]]), b = m.project([bb[2], bb[3]]);
      best = Math.max(best, Math.min(Math.abs(b.x - a.x), Math.abs(b.y - a.y)));
    }
    return best;
  }

  /** For the checks: the advance on screen, {key, target, mode, pieces: [old feature index]}, or null. */
  advanceState() {
    const st = this._sw;
    return st ? { key: st.al.key, target: st.target, mode: st.mode, P: [...st.P], pieces: st.sw.pieces.map((pc) => pc.i), alpha: st.alpha } : null;
  }

  // ---------------------------------------------------------------- flag fill
  /** 'flag' (default) or 'plain' (round 9's colours). */
  setFillMode(mode) {
    this.fillMode = mode;
    if (mode === 'flag') loadFills().then(() => this._redrawActive(true)).catch((e) => console.warn('flag fill', e));
    this._fillStyle();
    for (const s of STACKS) this._mode(s, s === this.active || s === this._out ? 'on' : 'off');
    this._toneSoon();
  }

  /** Flags held while the years play: names follow the plain colours shown meanwhile. */
  _toneSoon() { clearTimeout(this._toneT); this._toneT = setTimeout(() => this._labelTones(), 60); }

  /** Each state, part and empire name is black on light land and white on dark land: 'lc' = 'light' | 'dark'
   *  from the luma of what is drawn under the name: the flag canvas (sampled across the name), the flag
   *  tile's average (the pattern fallback), or the plain colour. `quiet`: only set the properties. */
  _labelTones(quiet = false) {
    const sid = this.active, doc = this._docs?.[sid];
    if (!doc?.labels || !this.map) return;
    const m = this.map, f = this._fc?.[sid], z = m.getZoom();
    const flag = this._flagOn(sid) && f.ext && f.cv.width > 1 && !this._flagHold;
    const pat = !flag && this._patOn(sid) && f.fills;
    const luma = (r, g, b) => (0.299 * r + 0.587 * g + 0.114 * b) / 255;
    const hex = (h) => { const n = parseInt(String(h || '#888888').slice(1, 7), 16); return luma(n >> 16 & 255, n >> 8 & 255, n & 255); };
    const byK = new Map();
    doc.features.forEach((ft, i) => { const p = ft.properties; if (p.u !== 1 && p.k >= 0 && !byK.has(p.k)) byK.set(p.k, i); });
    const plain = (k) => { const i = byK.get(k); if (i == null) return null; const p = doc.features[i].properties; return hex(z < Z_SPLIT ? p.c : p.c2); };
    let cx = null, sx = 0, sy = 0;
    if (flag) {
      try { cx = f.cv.getContext('2d'); } catch { cx = null; }
      sx = f.ext.W / (f.ext.x1 - f.ext.x0); sy = f.ext.H / (f.ext.y1 - f.ext.y0);
    }
    const perPx = 1 / (512 * 2 ** z);   // one screen pixel in mercator units
    // mean luma of the drawn flag in a box of (w x h) screen pixels round a point; null where nothing is drawn
    const sample = (lon, lat, w, h) => {
      const hw = Math.max(1, Math.round(w / 2 * perPx * sx)), hh = Math.max(1, Math.round(h / 2 * perPx * sy));
      const x = Math.round((mx(lon) - f.ext.x0) * sx), y = Math.round((my(lat) - f.ext.y0) * sy);
      const x0 = Math.max(0, x - hw), y0 = Math.max(0, y - hh), x1 = Math.min(f.ext.W, x + hw), y1 = Math.min(f.ext.H, y + hh);
      if (x1 <= x0 || y1 <= y0) return null;
      const step = Math.max(1, Math.floor(Math.sqrt(((x1 - x0) * (y1 - y0)) / 400)));
      let d;
      try { d = cx.getImageData(x0, y0, x1 - x0, y1 - y0).data; } catch { return null; }
      const W = x1 - x0, H = y1 - y0;
      let sum = 0, n = 0, all = 0;
      for (let yy = 0; yy < H; yy += step) for (let xx = 0; xx < W; xx += step) {
        const o = (yy * W + xx) * 4; all++;
        if (d[o + 3] < 128) continue;
        sum += luma(d[o], d[o + 1], d[o + 2]); n++;
      }
      return n >= all / 2 && n ? sum / n : null;
    };
    const patTone = new Map();
    const patLuma = (k) => {
      const i = byK.get(k), fl = i != null ? f.fills.get(i) : null;
      if (!fl) return null;
      if (!patTone.has(fl.key)) {
        let v = null;
        try { const t = flagTile(fl, f.imgs, 12, 8); if (t) { let s2 = 0; for (let o = 0; o < t.data.length; o += 4) s2 += luma(t.data[o], t.data[o + 1], t.data[o + 2]); v = s2 / (t.data.length / 4); } } catch { v = null; }
        patTone.set(fl.key, v);
      }
      return patTone.get(fl.key);
    };
    const size = (p) => (p.t === 'e' || p.a >= 1300000 ? 14 : 12);
    const toneOf = (p, pts) => {
      if (p.t === 'u' || p.t === 'r' || p.k == null || p.k < 0) return null;
      let v = null;
      if (cx) {
        const w = Math.min(260, (p.n || '').length * size(p) * (p.t === 'e' || p.a >= 1300000 ? 0.9 : 0.6));
        const vs = pts.map(([lon, lat]) => sample(lon, lat, pts.length > 1 ? w / pts.length : w, size(p))).filter((x) => x != null);
        if (vs.length) v = vs.reduce((a, b) => a + b, 0) / vs.length;
      } else if (pat) v = patLuma(p.k);
      if (v == null) v = plain(p.k);
      if (v == null) return null;
      if (this.dark && cx) v *= 0.8;   // dark mode dims the flags
      return v < (this.dark ? 0.6 : 0.45) ? 'dark' : 'light';   // at night the fills are deeper: white names on all but the palest
    };
    let changed = false;
    const set = (ft, lc) => { if (ft.properties.lc !== lc) { if (lc == null) delete ft.properties.lc; else ft.properties.lc = lc; changed = true; } };
    for (const ft of doc.labels.features) set(ft, toneOf(ft.properties, [ft.geometry.coordinates]));
    for (const ft of doc.labelLines?.features || []) {
      const cs = ft.geometry.coordinates, n = Math.min(5, cs.length);
      const pts = Array.from({ length: n }, (_, i) => cs[Math.round((i * (cs.length - 1)) / Math.max(1, n - 1))]);
      set(ft, toneOf(ft.properties, pts));
    }
    if (changed && !quiet) { this._setData('labels', doc.labels); this._setData('label-lines', doc.labelLines || EMPTY); }
  }

  /** While the years play the names keep their places: the event markers, which change every few seconds, do not
   *  push them aside (each change of markers moved some names and hid others); they do again when the map rests. */
  setNameHold(on) {
    if (this._nameHold === on) return;
    this._nameHold = on;
    for (const l of ['ev-pad', 'ev-count']) if (this.map.getLayer(l)) this.map.setLayoutProperty(l, 'text-ignore-placement', on);
  }

  /** While the years play, flags are not drawn (each map would take a canvas redraw): plain colours, then flags
   *  again when the map rests. */
  setFlagHold(on) {
    this._flagHold = on && !this.flagsInPlay;
    if (!on) this._flagsAfter();
  }

  _wantFlags() { return this.fillMode !== 'plain' && fillsReady(); }

  _flagOn(sid) {
    const f = this._fc?.[sid];
    return !!(f && this.fillImpl === 'canvas' && this._wantFlags() && f.doc && f.doc === this._docs?.[sid] && f.ok);
  }

  /** The fallback fill is drawn for a stack's map. */
  _patOn(sid) {
    const f = this._fc?.[sid];
    return !!(f && this.fillImpl === 'pattern' && this._wantFlags() && f.pat && f.pat.doc === this._docs?.[sid]);
  }

  /** The canvas path failed on this device: switch to the fallback for good (this page), free the canvases. */
  _flagFail(why) {
    if (this.fillImpl === 'pattern') return;
    console.warn('flag fill: canvas path failed (' + why + tx('); using the pattern fill'));
    this.fillImpl = 'pattern';
    this.fillWhy = why;
    for (const sid of [...STACKS, 'X']) {
      const f = this._fc[sid];
      if (f.onRender) { this.map.off('render', f.onRender); f.onRender = null; }
      this.map.setPaintProperty('flag' + sid, 'raster-opacity', 0);
      this.map.getSource('fsrc' + sid)?.pause();
      f.cv.width = f.cv.height = 1;
      Object.assign(f, { ok: false, ext: null, probe: null });
    }
    this._redrawActive(true);
  }

  /** The fallback: each state of a stack's map tiled with its flag (fill-pattern). */
  _drawPattern(sid, doc, fills, imgs, year) {
    const m = this.map;
    const byK = new Map();
    for (const [i, fl] of fills) {
      const id = 'pf:' + fl.key;
      if (!m.hasImage(id)) { const t = flagTile(fl, imgs); if (!t) continue; m.addImage(id, t, { pixelRatio: 2 }); }
      byK.set(doc.features[i].properties.k, id);
    }
    const f = this._fc[sid];
    if (!byK.size) { m.setFilter('fpat' + sid, NONE, NV); f.pat = { doc, fy: year }; return; }
    const ks = [...byK.keys()];
    const match = ['match', ['get', 'k']];
    for (const [k, id] of byK) match.push(k, id);
    match.push('pf-none');
    m.setFilter('fpat' + sid, ['all', ['!=', ['get', 'u'], 1], ['in', ['get', 'k'], ['literal', ks]]], NV);
    m.setPaintProperty('fpat' + sid, 'fill-pattern', match);
    f.pat = { doc, fy: year, n: byK.size };
  }

  /** For ?debug=1 and the checks: how the flags are drawn on this device. */
  fillDiag() {
    const cvs = Object.values(this._fc || {}).map((f) => f.cv);
    const px = cvs.reduce((a, c) => a + c.width * c.height, 0);
    return { mode: this.fillMode, impl: this.fillImpl, why: this.fillWhy || '', renderer: this.renderer || '?', maxTex: this.maxTex, cap: canvasCap(),
      canvases: cvs.length, canvasMB: Math.round((px * 4) / 1e5) / 10, sizes: cvs.map((c) => c.width + 'x' + c.height).join(' '),
      check: this._checkLog || '', dpr: window.devicePixelRatio, on: this._flagOn(this.active) || this._patOn(this.active) };
  }

  /** Did the GPU get the canvas? Reads, from the source's texture itself, the pixel that paint() found opaque.
   *  true / false, or null when it cannot tell yet (no texture, or no probe pixel). */
  _texOk(sid) {
    const f = this._fc[sid], src = this.map.getSource('fsrc' + sid), tex = src?.texture;
    if (this._forceFail) return false;
    if (!f.probe) return true;   // nothing large enough was drawn to check
    if (!tex || !tex.texture) return null;
    if (tex.size && (tex.size[0] !== f.cv.width || tex.size[1] !== f.cv.height)) return false;
    try {
      const gl = this.map.painter.context.gl;
      const prev = gl.getParameter(gl.FRAMEBUFFER_BINDING);
      const fb = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, fb);
      gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tex.texture, 0);
      let px = null;
      if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE) {
        px = new Uint8Array(4);
        gl.readPixels(f.probe.x, f.probe.y, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, prev);
      gl.deleteFramebuffer(fb);
      if (!px) { this._unreadable = true; return true; }   // cannot read this texture back here: no verdict
      const want = f.probe.rgba;
      return px[3] > 200 && Math.abs(px[0] - want[0]) < 48 && Math.abs(px[1] - want[1]) < 48 && Math.abs(px[2] - want[2]) < 48;
    } catch { this._unreadable = true; return true; }
  }

  /** US state and colony fills give way to the flags (names keep no halo either way). */
  _fillStyle() {
    const m = this.map;
    const on = this.fillMode !== 'plain';
    m.setPaintProperty('col-fill', 'fill-opacity', on ? 0 : 0.85);
    this._usFlagHide = on;
  }

  /** A canvas source uploads its pixels only while it plays and its layer is drawn: play it for a few frames
   *  from the moment its layer shows. */
  _upload(sid) {
    const src = this.map.getSource('fsrc' + sid);
    if (!src || this.fillImpl !== 'canvas') return;
    src.play();
    this.map.triggerRepaint();
    // count drawn frames, not time: a slow device may take longer than a timer to draw one. Then check that the
    // texture holds the new picture (MapLibre skips the upload while the source has no tile yet, and a resize
    // seen in that frame is lost); keep uploading until it does, and fall back to the pattern fill if it never
    // does.
    const f = this._fc[sid];
    f.left = 3;
    f.tries = 0;
    f.t0 = performance.now();
    if (f.onRender) return;
    f.onRender = () => {
      if (--f.left > 0) return;
      const check = STACKS.includes(sid) && f.ok;
      const v = check ? this._texOk(sid) : true;
      if (v !== true) {
        f.tries++;
        this._checkLog = `${sid}: try ${f.tries} ${v === null ? 'no texture yet' : 'texture differs'}`;
        // give up after 2 s and a few frames (a slow GPU draws a frame a second), or 120 frames
        if (f.tries < 120 && !(f.tries >= 5 && performance.now() - f.t0 > 2000)) { f.left = 1; this.map.triggerRepaint(); return; }
        this.map.off('render', f.onRender);
        f.onRender = null;
        this._flagFail(v === null ? 'no texture' : 'texture check');
        return;
      }
      if (check) this._checkLog = `${sid}: ${this._unreadable ? 'texture not readable' : 'texture ok'} after ${f.tries} retries`;
      this.map.off('render', f.onRender);
      f.onRender = null;
      if (!(this._run?.ffx && sid === 'X')) src.pause();
    };
    this.map.on('render', f.onRender);
  }

  /** Draw a stack's flag canvas for its document (at the current view). */
  async _drawFlags(sid, doc) {
    const f = this._fc[sid];
    if (!doc || !this._wantFlags()) { f.ok = false; f.doc = doc; return false; }
    const year = doc.fy ?? doc.year;
    const fills = fillsOf(doc, year, this.flagEmp);
    const imgs = await ensureImages(fills);
    if (this.fillImpl === 'pattern') {
      try { this._drawPattern(sid, doc, fills, imgs, year); } catch (e) { console.warn('pattern fill', e); }
      Object.assign(f, { doc, fills, imgs, ok: false, fy: year });
      if (sid === this.active) this._toneSoon();
      return false;
    }
    const ext = extentFor(this.map);
    const t0 = performance.now();
    let probe;
    try {
      probe = paint(f.cv, doc, fills, imgs, ext, { probe: true });
    } catch (e) {
      Object.assign(f, { doc, ok: false });
      this._flagFail('canvas: ' + (e?.message || e));
      return false;
    }
    (this.flagStats ||= []).push(Math.round(performance.now() - t0));
    Object.assign(f, { doc, ext, fills, imgs, ok: true, fy: year, probe });
    this.map.getSource('fsrc' + sid).setCoordinates(ext.coords);
    if (sid === this.active || sid === this._out) this._upload(sid);
    if (sid === this.active) this._toneSoon();
    return true;
  }

  /** After a change or a pan: the shown stack gets flags drawn for its map and view if it lacks them. */
  async _redrawActive(fade = false) {
    const sid = this.active;
    const doc = this._docs?.[sid];
    if (!doc || !this._wantFlags() || this._flagHold || this._run) return;
    const f = this._fc[sid];
    const m = this.map;
    if (this.fillImpl === 'pattern') {
      if (!(f.pat?.doc === doc && f.fy === (doc.fy ?? doc.year))) {
        const tok = (this._flagTok = (this._flagTok || 0) + 1);
        await this._drawFlags(sid, doc);
        if (tok !== this._flagTok || this.active !== sid || this._run) return;
      }
      m.setPaintProperty('fpat' + sid, 'fill-opacity', this._patOn(sid) ? (this.dark ? 0.85 : 1) : 0);
      return;
    }
    if (f.doc === doc && f.ok && f.fy === (doc.fy ?? doc.year) && extentOk(f.ext, this.map)) return;
    const tok = (this._flagTok = (this._flagTok || 0) + 1);
    const had = this._flagOn(sid);
    if (!(await this._drawFlags(sid, doc))) return;
    if (tok !== this._flagTok || this.active !== sid || this._run || this.fillImpl !== 'canvas') return;
    m.setPaintProperty('flag' + sid, 'raster-opacity-transition', { duration: fade && !had && !reduceMotion() ? 350 : 0 });
    m.setPaintProperty('flag' + sid, 'raster-opacity', 1);
    this._upload(sid);
  }

  /** For checks: the flag fill drawn at a point of the shown map: {on, key ('m:RU' today's flag, 'h:<id>' the
   *  state's own flag, null none), name}. */
  fillAt(lon, lat) {
    const sid = this.active, f = this._fc?.[sid], doc = this._docs?.[sid];
    if (!doc) return null;
    const i = doc.features.findIndex((ft) => ft.properties.u !== 1 && ft.properties.k >= 0 && makeAreaTest([ft.geometry])(lon, lat));
    const on = this.fillImpl === 'pattern' ? this._patOn(sid) && this.map.getPaintProperty('fpat' + sid, 'fill-opacity') > 0
      : this._flagOn(sid) && this.map.getPaintProperty('flag' + sid, 'raster-opacity') === 1;
    return { on, impl: this.fillImpl, key: f?.fills?.get(i)?.key || null,
      name: i >= 0 ? doc.polities[doc.features[i].properties.k]?.n : null };
  }

  /** The year moved on over the same map (an own flag can change without a border change). */
  refreshFlags() { this._flagsAfter(); }

  _flagsAfter() {
    if (this._wantFlags() && !this._flagHold) this._redrawActive(true);
  }

  /** While the years run (play, a step, the timeline being dragged): the names of small states and peoples
   *  fade out, so that only the major powers' names stay, in steady places. */
  setTravel(on) {
    if (this._travel === on) return;
    this._travel = on;
    this.el.classList.toggle('travel', on);   // marker pings pause while the years run
    for (const l of ['lbl-xs', 'lbl-s', 'lbl-people-s', 'lbl-people', 'us-label', 'col-label']) {
      if (!this.map.getLayer(l)) continue;
      this.map.setPaintProperty(l, 'text-opacity-transition', { duration: 300 });
      this.map.setPaintProperty(l, 'text-opacity', on ? 0 : 1);
    }
    this._warLayers();
    if (!on) this._occTrim();
  }

  /** War on the map: markers [{id, kind: 'battle'|'war', lo, la, label, minor}] and the polity indices (of the
   *  shown map) where shown battles were fought. Markers are buttons (a click opens the event). */
  setWar({ markers = [], groups = [], doc = null } = {}) {
    this._warGroups = groups;
    this._warFor = doc || this._docs?.[this.active];
    const m = this.map;
    this._wm ||= new Map();
    const keep = new Set();
    for (const mk of markers) {
      keep.add(mk.id);
      let w = this._wm.get(mk.id) || this._warBack(mk.id);
      if (!w) {
        // the marker's own element is positioned by MapLibre (with a transform); the button inside it animates
        const wrap = document.createElement('div');
        wrap.className = 'warwrap';
        const el = document.createElement('button');
        el.type = 'button';
        el.className = `warmk ${mk.kind}`;
        el.innerHTML = mk.kind === 'war' ? WAR_SVG : BATTLE_SVG;
        el.addEventListener('click', (e) => { e.stopPropagation(); this.dispatchEvent(new CustomEvent('event', { detail: mk.id })); });
        wrap.append(el);
        w = new maplibregl.Marker({ element: wrap, anchor: 'center' }).setLngLat([mk.lo, mk.la]).addTo(m);
        // MapLibre makes a marker's element a button named "Map marker"; here it only positions the real button,
        // and a button inside a button is announced twice and confuses screen readers
        wrap.removeAttribute('role');
        wrap.removeAttribute('aria-label');
        this._wm.set(mk.id, w);
        if (!this._zoomHook) {
          this._zoomHook = () => this.el.classList.toggle('zlow', m.getZoom() < 3.2);
          m.on('zoom', this._zoomHook);
          this._zoomHook();
        }
      }
      const wrap = w.getElement();
      const el = wrap.firstChild;
      wrap.classList.toggle('minor', !!mk.minor);
      el.setAttribute('aria-label', mk.label);
      el.title = mk.label;
    }
    const gone = [];
    for (const [id, w] of this._wm) if (!keep.has(id)) { this._wm.delete(id); gone.push([id, w]); }
    if (gone.length) this._warGone(gone);
    this._warOrder = markers.map((mk) => mk.id);
    if (!this._declutterHook) {
      this._declutterHook = () => this._declutterWar();
      m.on('zoomend', this._declutterHook);
      m.on('moveend', this._declutterHook);
    }
    this._declutterWar();
    this._setData('warblk', { type: 'FeatureCollection', features: this._warOn === false ? [] : markers.map((mk) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: [mk.lo, mk.la] }, properties: { w: 1 } })) });
    this._warLayers();
  }

  /** Markers no longer listed fade out from where they are (0.3 s at most), then go; one listed again meanwhile
   *  comes back (_warBack). (They used to go in one frame while the new ones faded in: in play the battles of a
   *  year blinked out.) */
  _warGone(gone) {
    if (reduceMotion()) { for (const [, w] of gone) w.remove(); return; }
    this._wgone ||= new Map();
    const os = gone.map(([, w]) => Number(getComputedStyle(w.getElement().firstChild).opacity) || 0);
    gone.forEach(([id, w], i) => {
      const wrap = w.getElement(), el = wrap.firstChild;
      wrap.classList.add('gone');
      el.style.animation = 'none';
      const a = el.animate([{ opacity: os[i] }, { opacity: 0 }], { duration: Math.round(300 * os[i]), easing: 'ease-in', fill: 'forwards' });
      const g = { w, a };
      a.onfinish = () => { if (this._wgone.get(id) === g) { this._wgone.delete(id); w.remove(); } };
      this._wgone.set(id, g);
    });
  }

  /** A marker listed again while it fades out: it comes back from where it is. */
  _warBack(id) {
    const g = this._wgone?.get(id);
    if (!g) return null;
    this._wgone.delete(id);
    const wrap = g.w.getElement(), el = wrap.firstChild, o = Number(getComputedStyle(el).opacity) || 0;
    g.a.cancel();
    wrap.classList.remove('gone');
    el.animate([{ opacity: o }, { opacity: 1 }], { duration: Math.round(250 * (1 - o)), easing: 'ease-out' });
    this._wm.set(id, g.w);
    return g.w;
  }

  /** War markers never overlap: one that would come within 26 px of a more important one (earlier in the list)
   *  is hidden at this zoom. Keeps every marker a clear touch target. */
  _declutterWar() {
    const m = this.map;
    if (!this._wm) return;
    const shown = [];
    for (const id of this._warOrder || []) {
      const w = this._wm.get(id);
      if (!w) continue;
      const el = w.getElement();
      if (el.classList.contains('minor') && m.getZoom() < 3.2) { el.classList.remove('crowd'); continue; }
      const p = m.project(w.getLngLat());
      const crowd = shown.some((q) => Math.hypot(q.x - p.x, q.y - p.y) < 26);
      el.classList.toggle('crowd', crowd);
      if (!crowd) shown.push(p);
    }
  }

  setWarVisible(on) {
    this._warOn = on;
    this.el.classList.toggle('war-off', !on);
    this._warLayers();
  }

  _warLayers() {
    const m = this.map;
    if (!m.getLayer('war-edge')) return;
    const gs = this._warOn === false ? [] : this._warGroups || [];
    // (the groups are polities of the map they were worked out for, drawn from that map: on another map the same
    // numbers mean other land)
    const doc = this._warFor;
    const ok = gs.length && doc;
    const key = ok ? docKey(doc) + '|' + gs.join(',') : '';
    const vis = this._warOn === false ? 'none' : 'visible';
    for (const id of ['war-glow', 'war-edge']) if (m.getLayoutProperty(id, 'visibility') !== vis) m.setLayoutProperty(id, 'visibility', vis);
    // While the years run the edge is not drawn: with each year's battles it jumped from state to state, up to five
    // times a second in play. It fades out as they begin, its land is emptied once it is out, and it fades in again,
    // for the year the map rests on, when they stop. (The red glow is steady: a pulse kept the whole map redrawing.)
    const run = !!this._travel;
    if (run !== this._warRun) {
      this._warRun = run;
      m.setPaintProperty('war-edge', 'line-opacity', run ? 0 : 1);
      m.setPaintProperty('war-glow', 'line-opacity', run ? 0 : 0.25);
      clearTimeout(this._warT);
      if (run) this._warT = setTimeout(() => { if (this._warRun) { this._warKey = ''; this._feats('warland', []); } }, 450);
    }
    if (run || key === this._warKey) return;
    this._warKey = key;
    const set = new Set(gs);
    this._feats('warland', ok ? doc.features.filter((f) => f.properties.u !== 1 && set.has(f.properties.k)).map((f) => ({ type: 'Feature', geometry: f.geometry, properties: {} })) : []);
  }

  /** The selected polity k (or group g) of the map `doc` (by default the map shown), outlined. */
  selectPolity(k, doc = null) { this.selK = k; this.selG = null; this._selFor = doc; this._sel(); }
  selectGroup(g, doc = null) { this.selG = g; this.selK = null; this._selFor = doc; this._sel(); }

  _sel() {
    const m = this.map;
    if (!m.getLayer('sel')) return;
    const doc = this._selFor || this._docs?.[this.active], g = this.selG, k = this.selK;
    const key = doc && (g != null || k != null) ? `${docKey(doc)}|${g}|${k}` : '';
    if (key === this._selKey) return;
    this._selKey = key;
    m.setPaintProperty('sel', 'line-width', g != null ? 2 : 2.8);
    this._feats('selland', key ? doc.features.filter((f) => f.properties.k >= 0 && (g != null ? f.properties.g === g : f.properties.k === k))
      .map((f) => ({ type: 'Feature', geometry: f.geometry, properties: {} })) : []);
  }

  /** setFeatures (large collections through the worker's own file) one at a time per source: a call made while
   *  another runs replaces any call still waiting. */
  _feats(id, features) {
    const st = ((this._fq ||= {})[id] ||= { busy: false, next: null });
    if (st.busy) { st.next = features; return; }
    st.busy = true;
    setFeatures(this.map.getSource(id), features).catch(() => {}).finally(() => {
      st.busy = false;
      if (st.next) { const f = st.next; st.next = null; this._feats(id, f); } else this.map.triggerRepaint();
    });
  }

  /** Occupied territories: features with {by, c (occupier colour)}; drawn hatched. With `dur` (a change on
   *  screen, ms) an occupation that begins eases in and one that ends eases out over the change, instead of the
   *  hatching standing over the old map from the change's first frame; one that goes on is left alone, and one
   *  that goes on with another shape (`l`, its row, the same) keeps its wash and hatching where both shapes lie.
   *  The same occupations as those asked for last change nothing (this is called for every year played).
   *  The fade starts when every new outline is in the map: at once when it was loaded ahead (stageOccupied, while
   *  the years run), else once it is in (the source can be busy, and while the map changes its worker is too: a
   *  second while playing). Started before, an occupation that goes on with another shape lost its hatching until
   *  its new shape came in (the occupied west of Russia, 1916 to 1918). Until then what is drawn stays as it is;
   *  a change asked for in the meantime takes the waiting one's place. */
  setOccupied(features, { dur = 0 } = {}) {
    const m = this.map;
    const o = this._occInit();
    const want = this._occKeyed(features);
    const last = o.target || o.shown;
    if (want.size === last.size && [...want.keys()].every((k) => last.has(k))) return;
    this._occSnap(false);   // a fade on screen ends at once; one still waiting for its outlines is dropped
    o.target = want;
    o.staged = null;
    const fresh = [...want.keys()].filter((k) => !o.shown.has(k));
    const gone = [...o.shown.keys()].filter((k) => !want.has(k));
    const st = (k, v) => m.setFeatureState({ source: 'occ', id: o.ids.get(k) }, v);
    if (!(dur > 0 && !reduceMotion() && (fresh.length || gone.length))) {
      // at once: a new one is drawn as soon as it is in (at once if it was loaded ahead), the old ones go with the
      // old data
      for (const k of fresh) st(k, OCC_ON);
      o.shown = want;
      this._occLoad();
      return;
    }
    // an occupation that goes on with another shape (some are drawn with an outline of their own for each year:
    // the occupied north of France, 1915 to 1918): its old and new shapes change places in step (occPair), where
    // both lie the wash and the hatching stay as they are. Faded out and in one over the other, they thinned
    // halfway and came back, every year. Others ease in or out on their own ('o').
    const row = (k) => k.slice(0, k.lastIndexOf('|'));
    const goneRows = new Set(gone.map(row)), freshRows = new Set(fresh.map(row));
    const inIds = [], outIds = [], pairIn = [], pairOut = [];
    for (const k of fresh) (goneRows.has(row(k)) ? pairIn : inIds).push(o.ids.get(k));
    for (const k of gone) (freshRows.has(row(k)) ? pairOut : outIds).push(o.ids.get(k));
    // the new ones go in hidden (a state set before its feature is in the map applies when it comes in)
    for (const id of inIds) m.setFeatureState({ source: 'occ', id }, OCC_HID);
    for (const id of pairIn) m.setFeatureState({ source: 'occ', id }, { o: 1, ...occPair(0).in });
    // over the middle of the change, when most of its land changes hands
    const a = dur * 0.1, w = Math.max(200, dur * 0.6);
    const ease = (x) => (x <= 0 ? 0 : x >= 1 ? 1 : x * x * (3 - 2 * x));
    const q = (v) => Math.round(v * 32) / 32;
    const t1 = performance.now();
    const fd = (o.fade = { started: false, t0: t1, want, inIds, outIds, pairIn, pairOut, last: -1, raf: 0 });
    const tick = () => {
      if (o.fade !== fd) return;
      const u = q(ease((performance.now() - fd.t0 - a) / w));
      if (u !== fd.last) {
        fd.last = u;
        for (const id of inIds) m.setFeatureState({ source: 'occ', id }, { o: u });
        for (const id of outIds) m.setFeatureState({ source: 'occ', id }, { o: 1 - u });
        const p = (pairIn.length || pairOut.length) && occPair(u);
        if (p) for (const id of pairIn) m.setFeatureState({ source: 'occ', id }, p.in);
        if (p) for (const id of pairOut) m.setFeatureState({ source: 'occ', id }, p.out);
      }
      if (u < 1) fd.raf = requestAnimationFrame(tick);
      else this._occSnap();
    };
    const go = () => {
      if (o.fade !== fd) return;
      fd.started = true;
      fd.t0 = Math.max(t1, performance.now() - a);   // (the time waited counts toward the fade's delay)
      wantFrames(a + w + 150);
      fd.raf = requestAnimationFrame(tick);
    };
    // in the map already, and staying (no newer data on its way without them): at once; on their way: once in
    if (fresh.every((k) => o.req.has(k))) {
      if (fresh.every((k) => o.inMap.has(k))) go();
      else this._whenIn('occ', go);
    } else this._occLoad(go);
  }

  /** The occupations of the changes that come next (lists of features as for setOccupied, one for each), loaded
   *  into the map now and hidden, while the years run: when such a change comes its fade starts at once. */
  stageOccupied(...lists) {
    if (!this._travel) return;
    const o = this._occInit();
    const st = new Map();
    for (const l of lists) for (const [k, f] of this._occKeyed(l)) if (!st.has(k)) st.set(k, f);
    for (const k of st.keys()) {
      if (!o.shown.has(k) && !o.target?.has(k)) this.map.setFeatureState({ source: 'occ', id: o.ids.get(k) }, OCC_HID);
    }
    o.staged = st;
    if (![...st.keys()].every((k) => o.req.has(k))) this._occLoad();
  }

  _occInit() {
    // ids: key -> feature id, for good (a key keeps its id, and its feature state, while the page is open)
    // shown: the occupations drawn (key -> feature); target: the last asked for (setOccupied); staged: the next
    // change's, loaded ahead (stageOccupied); req: the keys of the newest data given to the source, inMap: of the
    // data in it
    return (this._occ ||= { ids: new Map(), next: 1, shown: new Map(), target: null, staged: null, req: new Set(), inMap: new Set(), fade: null });
  }

  /** Occupation features by key (occupier, colour, kind, dark, row, outline), each given its id and hatching. */
  _occKeyed(features) {
    const o = this._occ, m = this.map;
    const out = new Map();
    for (const f of features) {
      let k = `${f.properties.by}|${f.properties.c}|${f.properties.a}|${this.dark ? 1 : 0}|${f.properties.l ?? ''}|${geomKey(f.geometry)}`;
      while (out.has(k)) k += '+';
      const pat = 'hatch-' + f.properties.c;
      if (!m.hasImage(pat)) m.addImage(pat, hatch(f.properties.c, this.dark), { pixelRatio: 2 });
      f.properties.pat = pat;
      f.properties.ce = hatchColor(f.properties.c, this.dark);
      if (!o.ids.has(k)) o.ids.set(k, o.next++);
      f.id = o.ids.get(k);
      out.set(k, f);
    }
    return out;
  }

  /** Gives the occupation source what is drawn, asked for and loaded ahead (then: onIn). */
  _occLoad(onIn) {
    const o = this._occ;
    const all = new Map([...o.shown, ...(o.target || []), ...(o.staged || [])]);
    const keys = new Set(all.keys());
    o.req = keys;
    this._setData('occ', { type: 'FeatureCollection', features: [...all.values()] }, () => { o.inMap = keys; onIn?.(); });
  }

  /** The occupations' fade (setOccupied) ends at once: what was coming in is in, what was going is hidden. One
   *  still waiting for its outlines is dropped: what is drawn stays as it is. (trim: see _occTrim) */
  _occSnap(trim = true) {
    const o = this._occ, fd = o?.fade;
    if (!fd) return;
    o.fade = null;
    cancelAnimationFrame(fd.raf);
    if (!fd.started) return;
    const m = this.map;
    for (const id of fd.inIds) m.setFeatureState({ source: 'occ', id }, { o: 1 });
    // (a shape that came in for another is then drawn as any other: by 'o', for when its occupation ends)
    for (const id of fd.pairIn) m.setFeatureState({ source: 'occ', id }, { w: null, h: null, l: null });
    for (const id of fd.outIds) m.setFeatureState({ source: 'occ', id }, { o: 0 });
    for (const id of fd.pairOut) m.setFeatureState({ source: 'occ', id }, { w: 0, h: 0, l: 0 });
    o.shown = fd.want;
    // (what went out stays in the source, hidden, while the years run: loading the source again to take it away
    // kept it busy when the next change came; after, the source keeps only what is drawn)
    if (trim && !this._travel) this._occTrim();
  }

  /** The occupation source keeps only what is drawn (the years stopped: nothing is loaded ahead any more). */
  _occTrim() {
    const o = this._occ;
    if (!o || o.fade) return;
    o.staged = null;
    const keys = new Set([...o.shown.keys(), ...(o.target || new Map()).keys()]);
    if (keys.size !== o.req.size || [...keys].some((k) => !o.req.has(k))) this._occLoad();
  }

  setUS(fc) {
    this._usFC = fc;
    this._usSteps = null;
    this.map.getSource('us').setData(fc || EMPTY);
    this.map.getSource('us-lbl').setData({ type: 'FeatureCollection', features: (fc?.features || []).filter((f) => f.properties.l).map((f) => ({
      type: 'Feature', geometry: { type: 'Point', coordinates: f.properties.l }, properties: { n: f.properties.n, s: f.properties.s, e: f.properties.e, id: f.properties.id },
    })) });
  }

  /** Fill US states and territories by status (1783 to 1912, when the interior was still being organized):
   *  states in the US colour, organized territories lighter, unorganized territory lightest. null: outlines only. */
  setUSFill(color, { seceded = [], csaColor = null } = {}) {
    const m = this.map;
    const key = color + '|' + seceded.join(',');
    if (this._usFill === key) return;
    this._usFill = key;
    if (!color) {
      this._usSnap();
      m.setPaintProperty('us-fill', 'fill-color', '#000');
      for (const l of ['us-old', 'us-vis']) { m.setPaintProperty(l, 'fill-opacity-transition', { duration: 0 }); m.setPaintProperty(l, 'fill-opacity', 0); }
      m.setPaintProperty('us-line', 'line-dasharray', [2, 1.5]);
      return;
    }
    const base = tones(color, 'usa', this.dark).fill;
    const [L, C, H] = hexToLch(base);
    const mix = (t) => lchToHex(this.dark ? [L - t * 0.1, C * (1 - t * 0.6), H] : [L + (0.93 - L) * t, C * (1 - t * 0.6), H]);
    const byStatus = ['match', ['get', 't'], 'State', base, 'District of Columbia', base,
      'Territory', mix(0.5), 'Unorganized Territory', mix(0.85), '#000'];
    // 1861 to 1865: the states that had seceded take the colour of the Confederacy
    const fc = seceded.length && csaColor
      ? ['case', ['in', ['get', 'id'], ['literal', seceded]], tones(csaColor, 'csa', this.dark).fill, byStatus] : byStatus;
    // the colour on the visible layers; us-old keeps the previous colours until it has faded
    m.setPaintProperty('us-fill', 'fill-color', fc);
    m.setPaintProperty('us-vis', 'fill-color', fc);
    clearTimeout(this._usColT);
    this._usColT = setTimeout(() => m.setPaintProperty('us-old', 'fill-color', fc), 700);
    if (m.getPaintProperty('us-vis', 'fill-opacity') === 0) { m.setPaintProperty('us-vis', 'fill-opacity-transition', { duration: 0 }); m.setPaintProperty('us-vis', 'fill-opacity', 1); }
    m.setPaintProperty('us-line', 'line-dasharray', [1, 0]);
  }

  /** Show US states/colonies valid on a date (yyyymmdd), or hide them (null). With `dur` (a change on screen, ms)
   *  the fills of the new date ease in over those of the old one in the middle of the change, and the lines and
   *  names change halfway through: a territory organized or admitted grows in instead of popping. (An outline
   *  used to ease in and out round the new ones as well, dark over the light fills: a border that blinked.) */
  setUSDate(d, selId = null, { dur = 0 } = {}) {
    const m = this.map;
    // a date on which the same states and territories are drawn as on the date shown changes nothing: the filters
    // stay (a changed filter makes MapLibre cut the whole layer again, which played every year from 1783 to 2000)
    const filled = this._usFill && !this._usFill.startsWith('null');
    const look = `${selId}|${filled}|${!!this._usFlagHide}`;
    if (d != null && this.usDate != null && this._usFC && look === this._usLook && sameStep(this._usSteps ||= dateSteps(this._usFC), d, this.usDate)) { this.usDate = d; return; }
    this._usLook = look;
    this._usSnap();   // (a fade still running ends at once: the date it brought in drawn whole)
    const prev = this.usDate, on = filled && !this._usFlagHide;
    // us-old is filtered to the date shown once each change is over, unseen, and is drawn only while a fade runs:
    // then it holds that date while the new one eases in over it. It must have been cut for it by then: a layer
    // whose filter has changed draws its old tiles until MapLibre has cut them again, and brought in before, it
    // would show an older date for a few frames. Otherwise the new date comes in at once.
    const old = this._usOld;
    const ready = old?.d === prev && old.drawn && m.isSourceLoaded('us');
    m.setFilter('us-vis', usVis(d), NV);
    if (!(on && dur > 0 && prev != null && d != null && prev !== d && ready && !reduceMotion())) {
      usOp(m, 'us-vis', on ? 1 : 0);
      this._usLines(d, selId);
      this._usOldTo(d);
      this.usDate = d;
      return;
    }
    // (us-vis draws its old tiles, the date before, until it is cut again: as us-old does, so nothing changes)
    usOp(m, 'us-old', 1);
    usOp(m, 'us-vis', 0);
    const t0 = dur * 0.15, w = dur * 0.5;
    const fd = (this._usFade = { d, selId, lines: false, raf: 0, mid: 0, end: 0 });
    // (set again in the next frame: a transition starts from the value last drawn)
    fd.raf = requestAnimationFrame(() => { if (this._usFade === fd) usOp(m, 'us-vis', 1, w, t0); });
    fd.mid = setTimeout(() => { fd.lines = true; this._usLines(d, selId); }, t0 + w / 2);
    fd.end = setTimeout(() => this._usSnap(), t0 + w + 40);
    wantFrames(t0 + w + 100);
    this.usDate = d;
  }

  /** The US layers but the fills (the click target, the lines, the names, a selected state's outline) on date d. */
  _usLines(d, selId) {
    const m = this.map, f = usAt(d);
    for (const l of ['us-fill', 'us-line', 'us-label']) m.setFilter(l, f, NV);
    m.setFilter('us-sel', d == null || !selId ? NONE : ['all', f, ['==', ['get', 'id'], selId]], NV);
  }

  /** us-old to date d, unseen (setUSDate); `drawn` once a frame has been drawn since, when its tiles are being cut. */
  _usOldTo(d) {
    usOp(this.map, 'us-old', 0);
    if (this._usOld?.d === d) return;
    this.map.setFilter('us-old', usVis(d), NV);
    const rec = (this._usOld = { d, drawn: false });
    this.map.once('render', () => { rec.drawn = true; });
  }

  /** The US fills' fade (setUSDate) ends at once: the new date drawn whole, its lines in, us-old put away. */
  _usSnap() {
    const fd = this._usFade;
    if (!fd) return;
    this._usFade = null;
    cancelAnimationFrame(fd.raf); clearTimeout(fd.mid); clearTimeout(fd.end);
    usOp(this.map, 'us-vis', 1);
    if (!fd.lines) this._usLines(fd.d, fd.selId);
    this._usOldTo(fd.d);
  }

  /** Colonial counties on a date (yyyymmdd), coloured by colony; null hides them. */
  setColonies(fc, d, labels, selSt = null) {
    if (fc && !this._colSet) { this.map.getSource('col').setData(fc); this._colSet = true; this._colFC = fc; this._colSteps = null; }
    // (the same counties as on the date shown: the filters stay, see setUSDate)
    const same = d != null && this._colDate != null && this._colFC && selSt === this._colSel && sameStep(this._colSteps ||= dateSteps(this._colFC), d, this._colDate);
    if (!same) {
      const f = d == null ? NONE : ['all', ['<=', ['get', 's'], d], ['>=', ['get', 'e'], d]];
      this.map.setFilter('col-fill', f, NV);
      this.map.setFilter('col-sel', d == null || !selSt ? NONE : ['all', f, ['==', ['get', 'st'], selSt]], NV);
      this._colDate = d; this._colSel = selSt;
    }
    const lk = JSON.stringify(labels?.features || []);
    if (lk !== this._colLbl) { this._colLbl = lk; this.map.getSource('col-lbl').setData(labels || EMPTY); }
  }

  /** The names of the map shown again, after their properties changed (main.js addPartChips). */
  refreshLabels(doc) {
    if (doc && doc === this._docs?.[this.active]) this._setData('labels', doc.labels);
  }

  /** Flag badges for the map shown (js/flags.js badgeFeatures). */
  setBadges(features) {
    this._badges = features || [];
    this._bz = null;
    this._badgeData();
    this.setBadgesVisible(true);
  }

  _badgeData() {
    const z = Math.round(this.map.getZoom() * 4) / 4;
    if (z === this._bz || !this._badges) return;
    this._bz = z;
    const cap = z < 2 ? 18 : z < 3 ? 45 : 90;     // at world zoom the larger states
    const fs = this._badges.filter((f) => f.properties.zm <= z && (z >= Z_SPLIT || f.properties.re < cap));
    this.badgeCount = fs.length;
    const tok = (this._badgeTok = (this._badgeTok || 0) + 1);
    // the large flag images first (js/flags.js ensureBadgeImages), so no badge is laid out without its image
    Promise.resolve(this.badgeImages ? this.badgeImages(fs) : null).catch(() => {}).then(() => {
      if (tok === this._badgeTok) this._setData('badges', { type: 'FeatureCollection', features: fs });
    });
  }

  /** Badges fade out while the years run and fade back in when the map rests (they never pop). */
  setBadgesVisible(on) {
    if (this._badgesOn === on) return;
    this._badgesOn = on;
    const fade = reduceMotion() ? 0 : on ? 420 : 160;
    for (const l of ['badge-lo', 'badge-hi']) {
      this.map.setPaintProperty(l, 'text-opacity-transition', { duration: fade, delay: 0 });
      this.map.setPaintProperty(l, 'text-opacity', on ? 1 : 0);
    }
  }

  setModern(fc, visible) {
    if (fc) this.map.getSource('modern').setData(fc);
    this.map.setLayoutProperty('modern', 'visibility', visible ? 'visible' : 'none');
  }

  setEvents(events, { near = new Set(), selected = null } = {}) {
    const fc = { type: 'FeatureCollection', features: [] };
    for (const e of events) {
      if (e.lo == null) continue;
      fc.features.push({ type: 'Feature', geometry: { type: 'Point', coordinates: [e.lo, e.la] },
        properties: { i: e.i, c: typeColor(e.t), s: e.s || 0, near: near.has(e.i) ? 1 : 0, inv: e.t === 'invention' ? 1 : 0 } });
    }
    this._setData('ev', fc);
    this.selectEvent(selected);
  }

  selectEvent(id) {
    this.map.setFilter('ev-sel', ['==', ['get', 'i'], id || '__none'], NV);
  }

  setProjection(type) { this.map.setProjection({ type }); this.fitMinZoom(); }

  /** The flat map cannot be zoomed out further than one world across the free width (`free`: the map's width
   *  not covered by the panel), so the world is never drawn twice side by side; the globe has no such limit. */
  fitMinZoom(free = this._free) {
    this._free = free;
    const m = this.map;
    const flat = m.getProjection?.()?.type !== 'globe';
    const w = free || m.getContainer().clientWidth || 512;
    m.setMinZoom(flat ? Math.max(0, Math.min(3, Math.log2(w / 512))) : 0);
  }

  setPadding(p) { this.map.setPadding(p); }

  fitBBox(bb, maxZoom = 5.5) {
    if (!bb) return;
    let [w, s, e, n] = bb;
    if (e - w > 300) { // crosses the date line or spans the world
      this.map.easeTo({ center: [(w + e) / 2, (s + n) / 2], zoom: 1.6, duration: reduceMotion() ? 0 : 900 });
      return;
    }
    const left = this.leftInset ? this.leftInset() : 0;   // an open map key over the left side (js/main.js keyInset)
    this.map.fitBounds([[w, s], [e, n]], { maxZoom, duration: reduceMotion() ? 0 : 900, padding: { top: 40, bottom: 40, right: 40, left: 40 + left } });
  }

  flyTo(lon, lat, zoom = 5) {
    this.map.easeTo({ center: [lon, lat], zoom: Math.max(this.map.getZoom(), zoom), duration: reduceMotion() ? 0 : 900 });
  }
}

/** A short fingerprint of a geometry (its number of points and their sums): the same outline gives the same key,
 *  whichever copy of it a map document holds. Remembered per geometry object. */
const GEOM_KEYS = new WeakMap();
function geomKey(g) {
  if (!g) return '-';
  let k = GEOM_KEYS.get(g);
  if (k) return k;
  let n = 0, sx = 0, sy = 0;
  const walk = (c) => {
    if (typeof c[0] === 'number') { n++; sx += c[0]; sy += c[1]; return; }
    for (const x of c) walk(x);
  };
  walk(g.coordinates || []);
  k = `${g.type}:${n}:${sx.toFixed(2)}:${sy.toFixed(2)}`;
  GEOM_KEYS.set(g, k);
  return k;
}

/** The colour of the hatch lines for an occupier: its map colour, darker (lighter on the dark theme) and stronger,
 * so that the lines read as that power's colour on any fill. The year panel's legend uses the same colour. */
export function hatchColor(hex, dark) {
  const [, C, H] = hexToLch(hex);
  return lchToHex([dark ? 0.8 : 0.47, C < 0.01 ? 0 : Math.min(0.16, Math.max(0.11, C * 1.5)), H]);
}

/** A diagonal hatch tile in one colour (for occupied territories). */
function hatch(hex, dark) {
  const n = 16;
  const cv = document.createElement('canvas');
  cv.width = cv.height = n;
  const g = cv.getContext('2d');
  g.strokeStyle = hatchColor(hex, dark);
  g.lineWidth = 3.4;
  g.lineCap = 'square';
  for (const o of [-n, 0, n]) { g.beginPath(); g.moveTo(o, n); g.lineTo(o + n, 0); g.stroke(); }
  const d = g.getImageData(0, 0, n, n);
  return { width: n, height: n, data: new Uint8Array(d.data.buffer) };
}

const ADV = new Map();       // 'old map > next map' -> the advance list of that change (the last few)
const docKey = (d) => `${d.key ?? d.year}@${d.fy}#${d.features.length}#${d.sig}`;
const ADV_MAX = 14;          // arrows (and swept pieces) per change: the largest pieces of land taken
const N_SL = 28;             // a piece of land taken is swept across in this many slices
const SW_LAYERS = ['sw-new', 'sw-old', 'sw-cover', 'sw-keep', 'sw-edge', 'sw-front'];
const ARR = ['arr', 'arr1'];   // the two arrow sources (_arrRetire)
const K_AR = 48;             // lengths of each arrow (it grows with the front, a step every frame or two)
const easeInOutSine = (u) => (1 - Math.cos(Math.PI * Math.max(0, Math.min(1, u)))) / 2;
const easeOutCubic = (u) => 1 - (1 - Math.max(0, Math.min(1, u))) ** 3;
// The dates (yyyymmdd) at which features with properties s and e (first and last day) come and go: two dates
// between the same two of them show the same features.
function dateSteps(fc) {
  const b = new Set();
  for (const f of fc?.features || []) { const p = f.properties; if (p.s != null) b.add(p.s); if (p.e != null) b.add(p.e + 1); }
  return Float64Array.from(b).sort();
}
const stepOf = (steps, d) => { let lo = 0, hi = steps.length; while (lo < hi) { const mid = (lo + hi) >> 1; if (steps[mid] <= d) lo = mid + 1; else hi = mid; } return lo; };
const sameStep = (steps, a, b) => stepOf(steps, a) === stepOf(steps, b);

// the US features on a date (yyyymmdd; null: none), and those of them filled (not 'Other')
const usAt = (x) => (x == null ? NONE : ['all', ['<=', ['get', 's'], x], ['>=', ['get', 'e'], x]]);
const usVis = (x) => (x == null ? NONE : ['all', usAt(x), ['!=', ['get', 't'], 'Other']]);
const usOp = (m, l, v, duration = 0, delay = 0) => { m.setPaintProperty(l, 'fill-opacity-transition', { duration, delay }); m.setPaintProperty(l, 'fill-opacity', v); };

// an occupation's wash (OCC_WASH of the land colour over the state's) and line (OCC_LINE)
const OCC_WASH = 0.6, OCC_LINE = 0.8;
// the feature states of an occupation drawn in full, and hidden ('w', 'h', 'l' null: by 'o')
const OCC_ON = { o: 1, w: null, h: null, l: null };
const OCC_HID = { o: 0, w: null, h: null, l: null };
/** The opacities of an occupation's old and new shapes at u (0 to 1) of their change (setOccupied). Drawn over each
 *  other at opacities a and b, the same colour covers 1 - (1 - a)(1 - b). The wash keeps its full value there all
 *  the way: the new shape's rises evenly, the old one's is whatever makes up the rest. The hatching's lines have
 *  soft edges, which no two opacities keep as they are: the two shapes' cross at 0.71 each, where the middle of a
 *  line loses 8 % and its edges gain about as much (faded across each other evenly, the middle lost a quarter);
 *  the dashed line, whose dashes need not meet, the same. Where only one shape lies, it eases in or out. */
function occPair(u) {
  const w = OCC_WASH * u, i = Math.min(1, Math.SQRT2 * u), o = Math.min(1, Math.SQRT2 * (1 - u));
  return {
    in: { w, h: i, l: OCC_LINE * i },
    out: { w: Math.max(0, 1 - (1 - OCC_WASH) / (1 - w)), h: o, l: OCC_LINE * o },
  };
}
const GK = new WeakMap();
/** A cheap fingerprint of an outline (point count and coordinate sums), cached per geometry object. */
function gk(g) {
  if (!g) return '';
  let v = GK.get(g);
  if (v) return v;
  let n = 0, sx = 0, sy = 0;
  for (const poly of g.type === 'Polygon' ? [g.coordinates] : g.coordinates || []) for (const ring of poly) for (const p of ring) { n++; sx += p[0]; sy += p[1]; }
  v = `${n}:${sx.toFixed(2)}:${sy.toFixed(2)}`;
  GK.set(g, v);
  return v;
}
// war markers: a red disc with one sword through it, corner to corner (a war: larger, with a dark red ring; a
// battle: smaller); the same drawings are the key's icons (css/style.css)
const SWORD = '<g transform="rotate(45 12 12)" fill="#141414"><path d="M12 .6l1.7 2.6V15.1h-3.4V3.2z"/><rect x="7.4" y="14.9" width="9.2" height="2.4" rx="1.2"/><rect x="10.9" y="17" width="2.2" height="4.2"/><circle cx="12" cy="22.3" r="1.45"/></g>';
const WAR_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.4" fill="#d9261c" stroke="#7a0f0a" stroke-width="1.4"/>' + SWORD + '</svg>';
const BATTLE_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="8.4" fill="#e0261b"/>' + SWORD + '</svg>';
const BB = new WeakMap(), TEST = new WeakMap();
function bbOf(g) {
  if (!BB.has(g)) {
    let w = Infinity, so = Infinity, e = -Infinity, n = -Infinity;
    for (const poly of g.type === 'Polygon' ? [g.coordinates] : g.coordinates || []) for (const [x, y] of poly[0]) { if (x < w) w = x; if (x > e) e = x; if (y < so) so = y; if (y > n) n = y; }
    BB.set(g, w === Infinity ? null : [w, so, e, n]);
  }
  return BB.get(g);
}
function testOf(g) { if (!TEST.has(g)) TEST.set(g, makeAreaTest([g])); return TEST.get(g); }

// The borders of a map's states with each other, from its outlines (js/outline.js): across, feature -> Map(the
// feature across -> the lines of their border, both copies); own, feature -> its lines. Kept with the outlines.
const BORDERS = new WeakMap();
function bordersOf(doc) {
  const ols = doc.outlines || [];
  let ix = BORDERS.get(ols);
  if (ix) return ix;
  ix = { across: new Map(), own: new Map() };
  const put = (m, a, v) => { let l = m.get(a); if (!l) m.set(a, (l = [])); l.push(v); };
  for (const ol of ols) {
    const p = ol.properties;
    put(ix.own, p.fi, ol);
    if (p.e !== 'b' || !(p.nb >= 0) || p.nb === p.fi) continue;
    for (const [a, b] of [[p.fi, p.nb], [p.nb, p.fi]]) {
      let m = ix.across.get(a);
      if (!m) ix.across.set(a, (m = new Map()));
      put(m, b, ol);
    }
  }
  BORDERS.set(ols, ix);
  return ix;
}

/** The states drawn over a change's leaving land on the old map (show()), and where: [{k, t, boxes, lows}]: k the
 *  state, boxes its land near its borders with the land under it ([w, s, e, n], `pad` degrees out from each
 *  stretch of border), t the moment the land under it there has gone, lows that land. `gone`: the leaving land,
 *  feature -> the moment it has gone; `skip`: the features that change (they keep their own moments); `fade`: how
 *  long the land taken along takes to go. A state taken along can lie under another in turn (from the lowest slot
 *  up: by the time a slot is reached, all that lies under it is known). */
function overLeaving(doc, gone, skip, pad, fade) {
  const fs = doc.features, { across } = bordersOf(doc);
  const isState = (k) => !!fs[k] && fs[k].properties.u !== 1 && fs[k].properties.k >= 0;
  const sl = (k) => Math.min(SLOTS - 1, fs[k].properties.s || 0);
  const meets = (b, r) => b[0] <= r[2] && b[2] >= r[0] && b[1] <= r[3] && b[3] >= r[1];
  const within = (b, r) => r[0] <= b[0] && r[1] <= b[1] && r[2] >= b[2] && r[3] >= b[3];
  const slots = Array.from({ length: SLOTS }, () => []);
  for (const [k, g] of gone) if (isState(k)) slots[sl(k)].push({ k, g, boxes: null });
  const out = new Map();
  for (let s = 0; s < SLOTS; s++) {
    for (const o of slots[s]) {
      if (!o.lows) continue;
      o.g = o.t + fade;
      o.boxes = o.boxes.filter((b, i) => !o.boxes.some((r, j) => j !== i && within(b, r) && (j < i || !within(r, b))));
    }
    for (const lo of slots[s]) {
      for (const [k, lines] of across.get(lo.k) || []) {
        if (skip.has(k) || !isState(k) || sl(k) <= s) continue;
        let bx = [];
        for (const ol of lines) {
          for (const part of ol.geometry.coordinates) {
            let w = Infinity, so = Infinity, e = -Infinity, n = -Infinity;
            for (const [x, y] of part) { if (x < w) w = x; if (x > e) e = x; if (y < so) so = y; if (y > n) n = y; }
            if (w <= e) bx.push([w - pad, so - pad, e + pad, n + pad]);
          }
        }
        if (lo.boxes) bx = bx.filter((b) => lo.boxes.some((r) => meets(b, r)));
        if (!bx.length) continue;
        let o = out.get(k);
        if (!o) { o = { k, t: 0, boxes: [], lows: [] }; out.set(k, o); slots[sl(k)].push(o); }
        o.t = Math.max(o.t, lo.g);
        o.lows.push(lo.k);
        for (const b of bx) o.boxes.push(b);
      }
    }
  }
  return [...out.values()];
}

/** The parts of a shape that reach into any of `boxes`, whole: the shape itself when they all do, else a
 *  MultiPolygon of them. (Whole, so that MapLibre simplifies them as it does on the map: it simplifies each ring on
 *  its own, and a ring cut to a box came out up to a pixel or two away from the map's own, its edge smoothing over
 *  the land beside it: at the border of Russia and Sweden in Lapland, a grey line in each change of Russia.) */
function partsInBoxes(g, boxes) {
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates || [];
  const meet = (bb) => boxes.some((b) => bb[0] <= b[2] && bb[2] >= b[0] && bb[1] <= b[3] && bb[3] >= b[1]);
  const out = polys.filter((poly) => {
    let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
    for (const [x, y] of poly[0]) { if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y; }
    return meet([w, s, e, n]);
  });
  if (!out.length) return null;
  return out.length === polys.length ? g : { type: 'MultiPolygon', coordinates: out };
}

// the box [w, s, e, n] of a list of points
function boxOf(pts) {
  let w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
  for (const [x, y] of pts) { if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y; }
  return [w, s, e, n];
}
const hash01 = (s) => { let h = 2166136261; for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619); return (h >>> 0) / 4294967296; };

export { TYPES };
