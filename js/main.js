// GeoHistory: choose a year, see the world's borders, powers and events at that time.
import { tx, LANG, num } from './i18n.js';
import { HistoryMap, isDark, Z_SPLIT, hatchColor } from './map.js';
import { prepareDoc, prepareDocAsync, setFlagColors, setRanks, setColorPlan, setModernAt, modernOf, nowChip, ruledFrom, landOf, landSplit, nowIsoOf } from './prepare.js';
import { loadFlagColors, loadFlags, loadNow, addNowImages, ensureBadgeImages, nowFlag, nowName, badgeFeatures, flagBlock, flagFor, flagStats } from './flags.js';
import { Travel, SPEEDS, reducedMotion } from './travel.js';
import { membershipOf, empireName, listedParts, tones, vividColor, hexDist, lchToHex } from './groups.js';
import {
  loadBordersIndex, snapshotFor, nextSnapshotAfter, datedRange, clioRange, loadSnapshot, loadEventsIndex, eventsBetween, nearestYearsWithEvents,
  loadPowers, loadRanks, loadColorPlan, loadEntities, getJSON, loadUS, loadModern, loadSea, loadMeta, countFor, findEvent, loadEmpires, loadSuccession, loadOccupations, loadShape, decodeGeom,
  storedYears, dataUrl, loadTopics,
} from './data.js';
import { DATA_VERSION } from './data-version.js';
import { parseYear, formatYear, formatDate, addYears, yearToFrac, fracToYear, ERAS, MIN_YEAR, MAX_YEAR } from './year.js';
import { renderKey } from './key.js';
import { TYPES, TYPE_KEYS, TOPICS } from './types.js';
import { getPref, setPref } from './store.js';
import { makeAreaTest, bboxOf } from './geo.js';
import { Search } from './search.js';
import { h, eventList, filterChips, skeleton, fmtArea, wikiUrl, wikidataUrl, eventDate, placeLine, dayLabel } from './ui.js';
import { contextSections, writeupFor, writeupBlock } from './context.js';

const $ = (s) => document.querySelector(s);
const els = {
  year: $('#year'), form: $('#yearForm'), hint: $('#yearHint'), slider: $('#slider'), ticks: $('#ticks'), eras: $('#eras'),
  play: $('#playBtn'), speed: $('#speedSel'), prevCh: $('#prevChange'), nextCh: $('#nextChange'), thumbYear: $('#thumbYear'), timeline: $('#timeline'), key: $('#key'), panel: $('#panel'), body: $('#panelBody'), handle: $('#sheetHandle'), status: $('#mapStatus'),
  badge: $('#badge'), badgeInfo: $('#badgeInfo'), proj: $('#projBtn'), modernBtn: $('#modernBtn'), sourcesBtn: $('#sourcesBtn'),
  sources: $('#sources'), sourcesBody: $('#sourcesBody'),
};

const state = {
  year: 1776, month: 0, day: 0,
  snap: null, snapDoc: null,
  sel: null,            // {kind: 'polity'|'us'|'modern', ...}
  eventId: null,
  view: 'year',         // 'year' | 'sel' | 'event'
  disabled: new Set(getPref('hiddenTypes2', ['birth', 'death'])),   // births and deaths are off until turned on
  topic: null,          // 'Show only' one topic (js/types.js TOPICS): every kind of event about it, births and deaths included
  projection: getPref('projection', 'mercator'),
  modern: false,
  warOn: getPref('wars', true),
  wars: [],             // the wars shown on the map this year (for the key)
  warIds: new Set(),
  token: 0,
};
const SL = 4000;   // timeline slider resolution
let map = null;
let mapOk = false;
let travel = null;
let powers = {};
let entities = null;
let modernNames = {};
let modernFC = null;
let usFC = null;
let empires = { empires: {}, rows: {}, undrawn: {}, notes: [] };
let occupations = { rows: [] };
const US_FILL_UNTIL = 1912;   // Arizona, the last contiguous state, was admitted in 1912
// The eleven states of the Confederacy with the day each passed its ordinance of secession (yyyymmdd), and
// the surrender of the last large Confederate army (26 May 1865). Between those days the state is filled in
// the Confederacy's colour. Source: https://en.wikipedia.org/wiki/Confederate_States_of_America
const SECEDED = { sc_state: 18601220, ms_state: 18610109, fl_state: 18610110, al_state: 18610111, ga_state: 18610119, la_state: 18610126,
  tx_state: 18610201, va_state: 18610417, ar_state: 18610506, nc_state: 18610520, tn_state: 18610608 };
const CSA_END = 18650526;

/** A power's colour on the map shown (it can differ from its own colour where a neighbour holds that one). */
let eraIndex = null;
/** The era and region pages of a year: [[slug, region name]], from pages/pages.json (none if it is missing). */
async function eraPagesFor(y) {
  eraIndex ||= fetch('pages/pages.json').then((r) => (r.ok ? r.json() : {})).catch(() => ({}));
  const idx = await eraIndex;
  return Object.entries(idx).filter(([, m]) => m.y === y).map(([slug, m]) => [slug, String(m.title).replace(/ (?:in|en) [^ ]+( BC| a\. C\.)?$/, '')]);
}

/** Once today's countries are known (they load after the page): the flag of today after each part of an empire
 *  or dependency on the map shown that is not measured in colors.json, as js/prepare.js gives it to the maps
 *  prepared from then on. */
function addPartChips() {
  const doc = state.snapDoc;
  if (!doc?.labels || !mapOk) return;
  let n = 0;
  for (const f of doc.labels.features) {
    const pr = f.properties;
    if ((pr.t !== 'p' && pr.t !== 's') || pr.mf) continue;
    const p = doc.polities[pr.k];
    if (!p?.l || !ruledFrom(p)) continue;
    const mf = nowChip(landOf(p), pr.n, p.n, state.year);
    if (mf) { pr.mf = mf; n++; }
  }
  if (n) map.refreshLabels(doc);
}

/** In a list: a state's flag in the year shown (small), or nothing. */
function thenFlag(name) {
  const f = flagFor(name, state.year);
  return f ? h('img.lg-then', { src: dataUrl(`flags/w/${f.id}.webp`), alt: '', loading: 'lazy', decoding: 'async', width: 22, height: 14 }) : null;
}
/** In a list: "today [flag] Russia" after a name whose land is another country now, or nothing. */
function nowTag(pk, name) {
  const iso = modernOf(pk), mn = iso && nowName(iso);
  if (!mn || state.year >= 2010 || !nowChip(iso, name, name, state.year)) return null;
  return h('span.lg-now', { title: tx`Most of this land is in ${mn} today` }, '→', nowFlag(iso, 12), mn);
}
function pcolor(key) {
  return state.snapDoc?.powerColor?.get(key) || vividColor(key || '', powers[key]?.color);
}

// ---------------------------------------------------------------- start
init().catch((err) => {
  console.error(err);
  showStatus(tx('GeoHistory could not finish loading. Reload the page to try again.'), true);
});

async function init() {
  const p = new URLSearchParams(location.search);
  const parsed = parseYear(p.get('y') || '1776');
  if (!parsed.error) state.year = parsed.year;
  const d = (p.get('d') || '').match(/^(\d{1,2})(?:-(\d{1,2}))?$/);
  if (d) { state.month = +d[1]; state.day = +(d[2] || 0); }
  if (p.get('v') === 'flat') state.projection = 'mercator';
  if (p.get('v') === 'globe') state.projection = 'globe';
  state.modern = p.get('mb') === '1';
  if (TOPICS[p.get('topic')]) state.topic = p.get('topic');
  const want = { c: p.get('c'), s: p.get('s'), mc: p.get('mc'), e: p.get('e'), col: p.get('col'), em: p.get('em') };

  watchBuild();
  setupTimebar();
  setupPanel();
  setupTools();
  new Search($('#q'), $('#results'), chooseSearch);
  watchDoor($('#q'));
  document.addEventListener('keydown', globalKeys);
  showYearInput();
  updateSlider();

  map = new HistoryMap($('#map'));
  if (window.innerWidth < 600) $('#q').placeholder = tx('Search');
  // ?at=lon,lat,zoom opens the map on that view (the era and region pages link to it)
  const at = (p.get('at') || '').split(',').map(Number);
  const view = at.length === 3 && at.every(Number.isFinite) ? { center: [at[0], Math.max(-80, Math.min(80, at[1]))], zoom: Math.max(0, Math.min(8, at[2])) } : { zoom: startZoom() };
  const mapReady = map.init({ projection: state.projection, ...view }).then(() => {
    mapOk = true;
    map.leftInset = keyInset;
    showStatus('');
    map.addEventListener('polity', (e) => selectPolityByIndex(e.detail.k, { fly: false, whole: e.detail.whole }));
    map.addEventListener('usstate', (e) => selectUS(e.detail.id, { fly: false }));
    map.addEventListener('colony', (e) => selectColony(e.detail, { fly: false }));
    map.addEventListener('event', (e) => openEvent(e.detail, { fly: false, stay: state.warIds.has(e.detail) }));
    map.addEventListener('empty', () => { if (state.view !== 'year') { clearSelection(); } });
    // the coast: a coarse sea at world zoom (a fifth of the size), the full one once the map is zoomed in
    let fullSea = false;
    const seaFull = (force) => {
      if (fullSea || (map.map.getZoom() < 2.4 && force !== true)) return;
      fullSea = true;
      loadSea().then((d) => map.setSea(d)).catch((e) => console.warn(e));
    };
    if (map.map.getZoom() >= 2.4) seaFull();
    else {
      loadSea(true).then((d) => { if (!fullSea) map.setSea(d); }).catch(() => seaFull(true));
      map.map.on('zoomend', seaFull);
    }
    applyPadding();
  }).catch((err) => {
    console.warn('map failed', err);
    showStatus(tx('This browser cannot draw the map (it needs WebGL). You can still read each year in the panel.'), true);
  });

  const [, , pw, em, oc, fc, rk, cp] = await Promise.all([loadBordersIndex(), loadEventsIndex(), loadPowers(), loadEmpires(), loadOccupations(),
    loadFlagColors().catch(() => null), loadRanks().catch(() => null), loadColorPlan().catch(() => null),
    // the flags of the time and of today, before the first map is prepared: its names carry today's flags
    loadFlags().catch(() => null), loadNow().catch(() => null)]);
  setFlagColors(fc);
  setRanks(rk);
  setColorPlan(cp);
  powers = pw;
  empires = em;
  occupations = oc;
  drawTicks();
  await mapReady;
  if (mapOk) {
    setupTravel(); map.setWarVisible(state.warOn); map.flagEmp = empires; map.setFillMode(fillMode());
    map.badgeImages = (fs) => ensureBadgeImages(map.map, fs);
    await addNowImages(map.map).catch((e) => console.warn('flags of today', e));
  }
  if (p.get('debug') === '1') showDiag();
  drawKey();
  await goToYear(state.year, { month: state.month, day: state.day, keepSel: false });
  if (state.modern) toggleModern(true);
  // not while the page is still loading: the preview of the next change (it loads and prepares another map), and
  // today's countries (373 KB), which give the parts of empires their flag of today after the name
  whenIdle(() => {
    advReady = true;
    updateAdvance();
    modernIndex().then((idx) => {
      setModernAt((x, y) => idx.find((t) => x >= t.bb[0] && x <= t.bb[2] && y >= t.bb[1] && y <= t.bb[3] && t.test(x, y))?.iso || null);
      addPartChips();
    }).catch(() => null);
  });
  if (want.em) await selectEmpire(want.em, { fly: true });
  else if (want.c) await selectPolityByName(want.c, { fly: true });
  else if (want.s) await selectUS(want.s, { fly: true });
  else if (want.mc) await selectModern(want.mc, { fly: true });
  else if (want.col) await selectColony(want.col, { fly: true });
  if (want.e) await openEvent(want.e, { fly: !want.c });
}

function startZoom() {
  const w = window.innerWidth;
  const avail = w >= 900 ? w - 420 : w;
  if (state.projection === 'globe') return w < 600 ? 0.9 : 1.4;
  return Math.max(0, Math.log2(avail / 512) + 0.1);
}

function showStatus(text, isError = false) {
  els.status.textContent = text;
  els.status.classList.toggle('error', !!isError);
}

// ---------------------------------------------------------------- year changes
async function goToYear(year, { month = 0, day = 0, keepSel = true, fromSlider = false, keepEvent = false, fromTravel = false } = {}) {
  year = Math.max(MIN_YEAR, Math.min(MAX_YEAR, year));
  if (!fromTravel && travel?.running) { travel.cancel(); playUI(false); document.body.classList.remove('travelling'); }
  state.year = year;
  state.month = month;
  state.day = day;
  const token = ++state.token;
  showYearInput();
  if (!fromSlider) updateSlider();
  setHint('');
  writeUrl();

  // borders
  const snap = snapshotFor(year);
  // (occupations that begin or end ease in or out: with the new map as it comes on, else over 0.4 s)
  let occDur = mapOk && map.snapshotYear != null ? 400 : 0;
  if (snap?.y !== state.snap?.y) {
    state.snap = snap;
    if (snap) {
      try {
        const doc = await loadSnapshot(snap);
        if (token !== state.token && state.snap?.y !== snap.y) return;
        state.snapDoc = doc;
        state.sig = prepareDoc(doc, { emp: empires, powers, year: state.year, dark: isDark() });
        if (mapOk) { occDur = map.snapshotYear != null ? 1400 * (map.durScale || 1) : 0; map.setSnapshot(doc); }
      } catch (e) {
        console.warn(e);
        showStatus(tx('The borders for this year did not load. Check your connection and try again.'), true);
      }
    } else {
      state.snapDoc = null;
      if (mapOk) map.setSnapshot(null);
    }
  } else if (state.snapDoc) {
    // the same stored map, another year: memberships are dated by year, so the groups can still change
    const sig = prepareDoc(state.snapDoc, { emp: empires, powers, year: state.year, dark: isDark() });
    if (sig !== state.sig) { state.sig = sig; if (mapOk) map.setSnapshot(state.snapDoc, { fade: false }); }
  }
  updateBadge();
  updateOccupied(occDur);
  updateWar(state.year);
  updateFlags();
  updateAdvance();
  updateUS();      // (not awaited: the panel does not wait for the US layer)
  if (token !== state.token) return;

  // keep a selected territory across years (matched by name); close an open event that belongs to another year
  if (keepSel && state.sel?.kind === 'polity') remapPolity();
  if (keepSel && state.sel?.kind === 'us') remapUS();
  if (keepSel && state.sel?.kind === 'empire') remapEmpire();
  if (keepSel && state.sel?.kind === 'colony') {
    const u = colonyUnits(state.sel.st, colDate());
    if (u.length) Object.assign(state.sel, { name: colonyName(state.sel.st, colDate()), test: makeAreaTest(u.map((f) => f.geometry)), n: u.length, missing: false });
  }
  if (state.view === 'event' && !keepEvent) {
    state.view = state.sel ? 'sel' : 'year';
    state.eventId = null;
    if (mapOk) map.selectEvent(null);
    writeUrl();
  }
  await render();
}

function remapPolity() {
  const sel = state.sel;
  const doc = state.snapDoc;
  const k = doc ? doc.polities.findIndex((p) => p.n === sel.name) : -1;
  if (k >= 0) {
    sel.k = k;
    sel.p = doc.polities[k];
    sel.test = makeAreaTest(doc.features.filter((f) => f.properties.k === k).map((f) => f.geometry));
    sel.missing = false;
  } else {
    sel.missing = true;
    sel.k = null;
  }
  if (mapOk) map.selectPolity(sel.k, doc);
}

function remapUS() {
  const s = state.sel;
  if (!usFC) return;
  const d = usDateInt();
  const f = usFC.features.find((x) => x.properties.id === s.id && x.properties.s <= d && x.properties.e >= d);
  if (f) { s.props = f.properties; s.name = f.properties.n; s.test = makeAreaTest([f.geometry]); s.missing = false; }
  else s.missing = true;
}

// ---- the colonies before 1783 (Newberry county files) ----
const COL_COLORS = ['#d79c86', '#94b4cc', '#a9c08f', '#e3cf86', '#c7a8c9', '#86bdb8', '#e5b893', '#a9a7d6',
  '#dba8a8', '#c4cd8c', '#9fc6ad', '#d9b77e', '#b996b0', '#9cb0d2', '#cf9a9a'];
const COLONY_NAMES = { CT: tx('Connecticut Colony'), DE: tx('Delaware Colony'), GA: tx('Province of Georgia'), MD: tx('Province of Maryland'),
  MA: tx('Province of Massachusetts Bay'), NH: tx('Province of New Hampshire'), NJ: tx('Province of New Jersey'), NY: tx('Province of New York'),
  NC: tx('Province of North Carolina'), PA: tx('Province of Pennsylvania'), RI: tx('Colony of Rhode Island'), SC: tx('Province of South Carolina'),
  VA: tx('Colony of Virginia'), ME: tx('Province of Massachusetts Bay'), VT: tx('Vermont (disputed)') };
let colFC = null;
// counties in what are now other states belonged to these colonies (Maine to Massachusetts; the counties of
// today's West Virginia and Kentucky to Virginia; the Washington District, today's Tennessee, to North Carolina)
const COL_PARENT = { ME: 'MA', WV: 'VA', KY: 'VA', TN: 'NC' };
const colParent = (st) => COL_PARENT[st] || st;
const colDate = () => state.year * 10000 + (state.month || 12) * 100 + (state.day || (state.month ? 28 : 31));
function colonyName(st, date) {
  const states = colFC?.states || {};
  if (date >= 17760704) return st === 'ME' ? tx('Massachusetts') : st === 'VT' ? tx('Vermont') : `${states[st] || st} (state)`;
  return COLONY_NAMES[st] || states[st] || st;
}
function colonyUnits(st, date) {
  return (colFC?.features || []).filter((f) => f.properties.s <= date && f.properties.e >= date && colParent(f.properties.st) === st);
}
async function updateColonies() {
  const y = state.year;
  if (y < 1607 || y > 1783 || colDate() >= 17830903) { if (mapOk && map._colOn) { map.setColonies(null, null); map._colOn = false; } return; }
  try {
    if (!colFC) {
      colFC = await getJSON('us/colonies.json');
      for (const f of colFC.features) f.geometry = decodeGeom(f.geometry);   // rings come encoded (tools/build_colonies.py)
      const codes = Object.keys(colFC.states);
      for (const f of colFC.features) f.properties.c = COL_COLORS[Math.max(0, codes.indexOf(colParent(f.properties.st))) % COL_COLORS.length];
    }
    const d = colDate();
    const best = {};
    for (const f of colFC.features) {
      const p = f.properties;
      if (p.s > d || p.e < d) continue;
      const st = colParent(p.st);
      const a = (f._ba ??= bboxArea(f.geometry));
      if (!best[st] || a > best[st].a) best[st] = { a, l: p.l };
    }
    const labels = { type: 'FeatureCollection', features: Object.entries(best).map(([st, b]) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: b.l }, properties: { n: colonyName(st, d) } })) };
    if (mapOk) { map.setColonies(colFC, d, labels, state.sel?.kind === 'colony' ? state.sel.st : null); map._colOn = true; }
  } catch (e) { console.warn(e); }
}
function bboxArea(g) {
  const b = bboxOf([g]);
  return b ? (b[2] - b[0]) * (b[3] - b[1]) : 0;
}

async function selectColony(st, { fly }) {
  st = colParent(st);
  const d = colDate();
  const units = colonyUnits(st, d);
  if (!units.length) return;
  state.sel = { kind: 'colony', st, id: st.toLowerCase() + '_state', name: colonyName(st, d), test: makeAreaTest(units.map((f) => f.geometry)), n: units.length };
  state.view = 'sel';
  state.eventId = null;
  if (mapOk) { map.selectPolity(null); updateColonies(); if (fly) map.fitBBox(bboxOf(units.map((f) => f.geometry)), 6.5); }
  expandSheet();
  writeUrl();
  await render();
}

const whenIdle = (f, timeout = 4000) => (window.requestIdleCallback || ((g) => setTimeout(g, 1500)))(f, { timeout });
let usIdle = null;
async function updateUS({ dur = 0 } = {}) {
  await updateColonies();
  const y = state.year;
  if (y < 1783 || y > 2000) { if (mapOk && map.usDate != null) map.setUSDate(null); return; }
  try {
    // the US states (1 MB) load once the page has settled
    if (!usFC) {
      await (usIdle ||= new Promise((r) => whenIdle(r, 3000)));
      usFC ||= await loadUS();
      if (mapOk && !map._usFC) map.setUS(usFC);
    }
    if (mapOk) map.setUSDate(usDateInt(), state.sel?.kind === 'us' ? state.sel.id : null, { dur });
    // 1783 to 1912: fill states, organized territories and unorganized territory in three tints of the US colour
    if (mapOk) {
      const pw = await loadPowers();
      const d = usDateInt();
      const seceded = d <= CSA_END ? Object.keys(SECEDED).filter((id) => SECEDED[id] <= d) : [];
      map.setUSFill(y <= US_FILL_UNTIL ? pcolor('usa') : null,
        { seceded, csaColor: pcolor(tx('confederate states of america')) });
    }
  } catch (e) { console.warn(e); }
}

function usDateInt() {
  // whole year: show the situation at its end; with a typed date, on that day
  const m = state.month || 12, d = state.day || (state.month ? 28 : 31);
  return state.year * 10000 + m * 100 + d;
}

function updateBadge() {
  const s = state.snap;
  els.badge.hidden = false;
  els.badgeInfo.hidden = true;
  els.badge.setAttribute('aria-expanded', 'false');
  if (!s) {
    els.badge.textContent = tx('No border map this early');
    els.badge.classList.remove('exact');
    return;
  }
  const exact = s.y === state.year || s.src === 'clio';
  els.badge.textContent = s.src === 'clio' ? tx`Borders in ${formatYear(state.year)} (approximate)` : s.cs ? tx`Borders on 1 July ${s.y}` : tx`Borders as of ${formatYear(s.y)}`;
  els.badge.classList.toggle('exact', exact);
  // a note that concerns the whole map this year (wartime occupation and the like) is flagged on the badge
  const yy = state.year;
  worldNotes(yy).then((ns) => { if (ns.length && state.year === yy && !els.badge.textContent.includes(tx('see note'))) els.badge.textContent += tx(' · see note'); });
}

function usNote() {
  const y = state.year;
  if (y < 1607 || y > 2000) return null;
  return h('p', null, y < 1783
    ? tx('In North America the colonies are drawn from their organized counties on this date (exact dates, Newberry Library).')
    : y <= US_FILL_UNTIL
      ? tx('Inside the United States the map shows states (full colour), organized territories (lighter) and unorganized territory (lightest) with their borders on this date (Newberry Library atlas). Click one for its history.')
        + (y >= 1860 && y <= 1865 ? tx(' The states that had seceded are drawn in the colour of the Confederacy, from the day each seceded until May 1865.') : '')
      : tx('Dashed lines in the United States show state borders on this date.'));
}

function badgeText() {
  const s = state.snap;
  if (!s) return [h('p', null, tx`The border maps start in ${formatYear(MIN_YEAR)}.`)];
  const next = nextSnapshotAfter(s.y);
  const out = [];
  for (const nt of (mapNotesDoc?.notes || [])) {
    if (nt.world && state.year >= nt.from && state.year <= nt.to) out.push(h('p', null, h('b', null, tx('Note. ')), nt.note));
  }
  if (s.src === 'clio') {
    out.push(h('p', null, tx`From ${formatYear(clioRange()[0])} to ${clioRange()[1]} the map uses Cliopatria (Seshat Global History Databank), which gives each state a shape for a range of years. You see the shapes it lists for ${formatYear(state.year)}${s.y !== state.year ? tx` (nothing changes in its data between ${formatYear(s.y)} and ${formatYear(state.year)})` : ''}. They are approximate: the source redraws a state only every few years (every few decades in antiquity), and border dates can be a few years off. Borders before about 1500 are rough: many places had no fixed borders.`));
    out.push(h('p', null, tx('Cliopatria only draws states. Peoples and regions without a state are filled in from the nearest earlier world sketch map (historical-basemaps); click one to see which map it comes from.')));
    if (usNote()) out.push(usNote());
    out.push(h('p', null, h('button.more', { type: 'button', onclick: openSources }, tx('Sources and accuracy'))));
    return out;
  }
  if (s.cs) {
    out.push(h('p', null, tx`From ${datedRange()[0]} to ${datedRange()[1]} the map follows a dated table written for GeoHistory: who held which land, and from which day. You see the borders as they stood on 1 July ${s.y}.`
      + (state.year > datedRange()[1] ? tx(' The table ends there, so later years show that map: changes since then are not drawn.') : '')));
    out.push(h('p', null, tx('The outlines come from Natural Earth (coasts, today\'s borders and provinces) and, for borders that no longer exist, from Cliopatria, which can be some kilometres off. In Africa before about 1911 a colony covers only the land its ruler held at the time.')));
    if (usNote()) out.push(usNote());
    out.push(h('p', null, h('button.more', { type: 'button', onclick: openSources }, tx('Sources and accuracy'))));
    return out;
  }
  if (s.y === state.year) out.push(h('p', null, tx`This is one of the years with its own border map.`));
  else out.push(h('p', null, tx`There is no border map for ${formatYear(state.year)}. You are seeing the nearest earlier one, from ${formatYear(s.y)}.`));
  out.push(h('p', null, next ? tx`The next border map is ${formatYear(next.y)}.` : tx('This is the latest border map.')));
  out.push(h('p', null, s.y < 1500
    ? tx('Borders this early are rough sketches. Many regions had no fixed borders at all.')
    : tx('Borders are simplified for speed and may be off by a few kilometres or more.')));
  if (state.year >= 1607 && state.year <= 2000) {
    out.push(h('p', null, state.year < 1783
      ? tx('In North America the colonies are drawn from their organized counties on this date (exact dates, Newberry Library).')
      : state.year <= US_FILL_UNTIL
        ? tx('Inside the United States the map shows states (full colour), organized territories (lighter) and unorganized territory (lightest) with their borders on this date (Newberry Library atlas). Click one for its history.')
        : tx('Dashed lines in the United States show state borders on this date.')));
  }
  out.push(h('p', null, h('button.more', { type: 'button', onclick: openSources }, tx('Sources and accuracy'))));
  return out;
}

// ---------------------------------------------------------------- rendering the panel
async function render() {
  if (state.view === 'event' && state.eventId) return renderEvent();
  if (state.sel) return renderSelection();
  return renderYear();
}

function setBody(...nodes) {
  els.body.replaceChildren(...nodes.flat());
}

function filtered(events) {
  if (state.topic) return events.filter((e) => e.g?.includes(state.topic));
  return events.filter((e) => !state.disabled.has(e.t));
}

function setTopic(k) {
  state.topic = state.topic === k ? null : k;
  writeUrl();
  render();
}

/** "Show only": one button per topic, and "Everything". */
function topicBar() {
  const b = (k, label, icon) => h('button', { type: 'button', 'aria-pressed': (state.topic || null) === k ? 'true' : 'false',
    onclick: () => setTopic(k ?? state.topic) }, icon ? h('span.ti', { 'aria-hidden': 'true' }, icon) : null, label);
  return h('div.topic-bar', { role: 'group', 'aria-label': tx('Show only one topic') },
    h('span.topic-h', null, tx('Show only')), b(null, tx('Everything')),
    Object.entries(TOPICS).map(([k, t]) => b(k, t.label, t.icon)));
}

/** With a topic on and nothing about it this year: the nearest years that have some. */
async function topicNearby(y, label = tx('Nearest years with some: ')) {
  const idx = await loadTopics();
  const ys = (idx[state.topic]?.years || []).filter(([x]) => x !== y)
    .sort((a, b) => Math.abs(a[0] - y) - Math.abs(b[0] - y)).slice(0, 6).sort((a, b) => a[0] - b[0]);
  if (!ys.length) return null;
  return [h('p.note', null, label),
    h('ul.pill-list', null, ys.map(([x, n]) => h('li', null, h('button', { type: 'button', onclick: () => goToYear(x) }, `${formatYear(x)} (${n})`))))];
}

function isToday(e) {
  return state.month && e.y === state.year && e.m === state.month && (!state.day || e.dd === state.day);
}

function rank(events) {
  return [...events].sort((a, b) => (isToday(b) - isToday(a)) || (b.s - a.s) || ((a.m || 13) - (b.m || 13)));
}

function counts(events) {
  const c = {};
  for (const e of events) c[e.t] = (c[e.t] || 0) + 1;
  return c;
}

const listOpts = () => ({ onOpen: (e) => openEvent(e.i, { fly: true }), isToday, modernNames });

// ---------------------------------------------------------------- reader suggestions
// A closed "Suggest something we missed" box at the bottom of every panel. Opening it loads js/suggest.js, which
// loads the Firebase code (js/cloud.js) only then: the map itself never downloads any of it.
function subjectOf(s) {
  const id = { polity: s.name, empire: s.id, us: s.id, colony: s.st, modern: s.iso }[s.kind];
  return id ? { kind: s.kind, id: String(id), name: s.name || '' } : null;
}
function suggestBox(ctx) {
  const slot = h('div.sg-slot');
  return h('details.suggest', { ontoggle: (ev) => {
    if (!ev.target.open || slot.firstChild) return;
    slot.append(h('p.note', null, tx('Loading the form…')));
    import('./suggest.js').then((m) => m.mountSuggest(slot, ctx))
      .catch(() => slot.replaceChildren(h('p.empty', null, tx('The form did not load. Check your connection, close this and try again.'))));
  } }, h('summary', null, tx('Suggest something we missed')), slot);
}

// The owner's way in to admin.html: with the map on the year 2008, search "lavafoundry" and press Enter. This is
// only a door, not a lock: anyone can read it here. What protects the suggestions is the admin page's Google
// sign-in and the server's allow-list of account ids (geoAdminSuggestions in the backend).
const DOOR = 'lavafoundry', DOOR_YEAR = 2008;
function watchDoor(input) {
  input.addEventListener('keydown', (ev) => {
    if (ev.key !== 'Enter') return;
    if (input.value.trim().toLowerCase() !== DOOR || state.year !== DOOR_YEAR) return;
    ev.preventDefault(); ev.stopImmediatePropagation();
    location.assign('admin.html');
  }, true);
}
function yearH1(y) {
  return h('h1', null, h('span.the', null, tx('The')), tx` world in ${formatYear(y)}`);
}

/** The opening of the year panel: the year's own headline (the curated defining event of a famous year, else its
 *  best-ranked event that is not a birth, death or long period) and the next few events dated in that same year.
 *  A year with no event of its own says so; the overview below is never passed off as the year. */
function yearHead(y, ranked) {
  const own = ranked.filter((e) => e.y === y);
  if (!own.length) return h('p.lead.yearhead.none', null, tx`No major recorded events for ${formatYear(y)} in this dataset.`);
  const minor = (e) => e.t === 'birth' || e.t === 'death' || e.t === 'culture' || !!e.ya;   // (ya: an approximate date)
  const top = own.find((e) => e.hl && (!state.month || isToday(e))) || own.find((e) => !minor(e) && (!state.month || isToday(e)))
    || own.find((e) => !minor(e)) || own[0];
  const rest = own.filter((e) => e !== top).sort((a, b) => minor(a) - minor(b)).slice(0, 3);
  const open = (e) => () => openEvent(e.i, { fly: true });
  return h('div.yearhead', null,
    h('p.lead.century', null, h('button.link.yh-top', { type: 'button', onclick: open(top), 'data-y': top.y }, top.l), ' ', h('span.yh-date', null, eventDate(top)),
      top.d && !['ruler', 'birth', 'death'].includes(top.t) ? h('span.yh-d', null, stop(cap(top.d))) : null),
    rest.length ? h('p.lead.yh-also-h', null, tx`Also in ${formatYear(y)}`) : null,
    rest.length ? h('ul.yh-also', null, rest.map((e) => h('li', null, h('button.link', { type: 'button', onclick: open(e) }, e.l),
      e.m ? h('span.yh-date', null, ' ' + formatDate(null, e.m, e.dd).trim()) : null))) : null);
}

// what the site is, its guides and its other pages: in the HTML itself (index.html), kept at the end of the year panel
const siteIntro = $('#siteIntro');

async function renderYear() {
  const token = state.token;
  const y = state.year;
  setBody(h('p.kicker', null, tx('Year')), yearH1(y), skeleton());
  let data;
  try {
    data = await eventsBetween(y, y);
  } catch (e) {
    console.warn(e);
    if (token !== state.token) return;
    setBody(yearH1(y),
      h('p.empty', null, tx('The events for this year did not load.')),
      h('button.more', { type: 'button', onclick: () => render() }, tx('Try again')));
    return;
  }
  if (token !== state.token || state.view !== 'year' || state.sel) return;
  const all = data.events;
  const shown = rank(filtered(all));
  await updateWar(y, data);
  if (token !== state.token || state.view !== 'year' || state.sel) return;
  if (mapOk) map.setEvents(shown.filter((e) => !state.warIds.has(e.i)));
  const nodes = [h('p.kicker', null, tx('Year')), yearH1(y)];
  if (state.month) nodes.push(h('p.lead', null, tx`Highlighting ${dayLabel(state.month, state.day)}.`));
  nodes.push(h('p.note', null, (all.length === 1 ? tx('1 event recorded') : tx`${num(all.length)} events recorded`) + ' · ',
    state.snap ? (state.snap.src === 'clio' ? tx`map borders in ${formatYear(state.year)}, approximate` : state.snap.cs ? tx`map borders on 1 July ${state.snap.y}` : tx`map borders as of ${formatYear(state.snap.y)}`) : tx('no border map this early')));

  nodes.push(topicBar());
  // first what happened in this very year; the decade or century overview only after it, under its own heading
  nodes.push(yearHead(y, shown.length ? shown : rank(all)));
  const cen = await getJSON('centuries.json').then((d) => d.centuries.find((c) => c.from <= y && c.to >= y)).catch(() => null);
  const dec = y >= 1500 ? await getJSON('decades.json').then((d) => d.decades.find((c) => c.from <= y && c.to >= y)).catch(() => null) : null;
  if (dec) nodes.push(h('h2.context', null, tx`Context: the ${dec.from}s`), h('p.lead.century', null, dec.text, h('span.unver', { title: dec.verified
    ? tx('Written for GeoHistory; every event it names is dated to this decade by Wikidata') : tx('Written for GeoHistory; not every statement could be confirmed in Wikidata') },
  dec.verified ? tx('curated') : tx('curated, unverified'))));
  else if (cen) nodes.push(h('h2.context', null, tx`Context: ${cen.from >= 100 ? tx`the ${cen.from}s` : cen.to < 0 ? tx`${-cen.from} to ${-cen.to} BC` : tx`AD ${cen.from} to ${cen.to}`}`),
    h('p.lead.century', null, cen.text, h('span.unver', { title: tx('Curated summary, not checked against a dataset') }, tx('curated'))));
  // the era and region pages of this very year, if there are any (pages/pages.json, tools/build_pages.cjs)
  const eras = await eraPagesFor(y);
  if (eras.length) nodes.push(h('p.note.era-links', null, tx`${formatYear(y)} region by region: `, eras.map(([slug, label], i) => [i ? ' · ' : '', h('a', { href: `pages/${slug}.html` }, label)])));
  for (const nt of await worldNotes(y)) {
    nodes.push(h('p.note.worldnote', null, h('span.unver', { title: tx('A known limit of the border source, written for GeoHistory') }, tx('map note')), ' ', nt.note, ' ',
      sourceLinks(nt.source, nt.sources)));
  }
  const occ = occupiedNow();
  if (occ.length) {
    // one group per occupier, each led by a swatch of its hatch colour: this is the legend of the hatching
    const by = new Map();
    // a part that covers its own country's row and is not quiet stands in for that row (Poland 1939-1941, in two parts)
    const parted = new Set(occ.filter((o) => !o.quiet).flatMap((o) => (o.covers || []).filter((c) => (o.in || []).includes(c))));
    for (const o of occ) { if (o.quiet || parted.has(o.label)) continue; if (!by.has(o.by)) by.set(o.by, []); by.get(o.by).push(o); }
    const onMap = (o) => state.snapDoc?.polities.find((p) => o.n.includes(p.n) || (o.in || []).includes(p.n));
    const occCol = occColors(occ);   // the colours of the lines on the map (occFeatures)
    nodes.push(h('div.note.worldnote', null, h('span.unver', { title: tx('From GeoHistory\'s dated list of occupations; drawn hatched on the map') }, tx('occupied')), ' ',
      [...by.entries()].map(([who, lst], i) => {
        // one swatch for an occupier, or one for each of its rows when their lines are not all of one colour
        const cs = lst.map((o) => hatchColor(occCol.get(o), isDark()));
        const one = cs.every((c) => c === cs[0]);
        const sw = (c, o) => h('span.hatchsw', { style: `--hc:${c}`, title: tx`Lines of this colour on the map: ${o.kind === 'Annexed' ? tx('annexed') : tx('occupied or controlled')} by ${who}` });
        return [i ? '; ' : '', one ? sw(cs[0], lst[0]) : null, h('b', null, tx`by ${who}: `), lst.map((o, j) => [j ? ', ' : '', one ? null : sw(cs[j], o),
          onMap(o) ? h('button.link', { type: 'button', onclick: () => selectPolityByName(onMap(o).n, { fly: true }) }, o.label) : o.label])];
      }),
      tx('. On the map each keeps its own colour, made faint, under lines in the occupier\'s colour; the borders are still the recognised ones.')));
  }
  const strip = await changeStrip(y);
  if (token !== state.token || state.view !== 'year' || state.sel) return;
  if (strip) nodes.push(strip);
  nodes.push(h('h2', null, state.topic ? tx`${TOPICS[state.topic].label} in ${formatYear(y)}` : tx('Events')));
  if (state.topic) {
    if (shown.length) nodes.push(eventList(shown, listOpts(), 20));
    else {
      nodes.push(h('p.empty', null, tx`Nothing about ${TOPICS[state.topic].label.toLowerCase()} is recorded for ${formatYear(y)}.`));
      const near = await topicNearby(y);
      if (token !== state.token || state.view !== 'year' || state.sel) return;
      if (near) nodes.push(...near);
    }
    nodes.push(h('p.note', null, tx('Topics are read from each event\'s own name and description; births and deaths are included here.')));
  } else if (all.length) {
    const hidden = TYPE_KEYS.filter((k) => state.disabled.has(k) && counts(all)[k]).length;
    const box = h('details.filter-box', { open: state.filtersOpen ? '' : null, ontoggle: (ev) => { state.filtersOpen = ev.target.open; } },
      h('summary', null, hidden ? tx`Event types (${hidden} hidden)` : tx('Event types')),
      filterChips(counts(all), state.disabled, toggleType));
    nodes.push(box);
    if (shown.length) nodes.push(eventList(shown, listOpts(), 12));
    else nodes.push(h('p.empty', null, tx('Every event type is switched off. Turn one back on above.')));
  } else {
    const near = nearestYearsWithEvents(y, 4).filter((x) => x !== y);
    nodes.push(h('p.empty', null, tx`No events recorded for ${formatYear(y)} yet.`));
    if (near.length) nodes.push(h('p.note', null, tx('Nearby years with events: ')),
      h('ul.pill-list', null, near.map((ny) => h('li', null, h('button', { type: 'button', onclick: () => goToYear(ny) }, formatYear(ny))))));
  }
  const ongoing = rank(filtered(data.ongoing)).slice(0, 8);
  if (ongoing.length) {
    nodes.push(h('h2', null, tx('Still under way')));
    nodes.push(eventList(ongoing, { ...listOpts(), isToday: () => false }, 6));
  }

  const doc = state.snapDoc;
  if (doc) {
    nodes.push(h('h2', null, tx`Largest territories on the ${formatYear(doc.year)} map`));
    const ul = h('ul.legend');
    for (const p of doc.largest.slice(0, 10)) {
      const col = tones(pcolor(p.p), p.name, isDark()).fill;
      const name = p.name;
      ul.append(h('li', null, h('button', { type: 'button', onclick: () => selectPower(p.p) },
        h('span.sw', { style: `background:${col}`, 'aria-hidden': 'true' }),
        h('span.lg-name', null, thenFlag(name), h('span', null, name, p.n > 1 ? h('span.muted', null, tx` (${p.n} areas)`) : null), nowTag(p.p, name)),
        h('span.a', null, fmtArea(p.a)))));
    }
    nodes.push(ul, h('p.note', null, tx('Areas are rough, measured from the simplified map. Some entries are peoples or cultures rather than states.')));
    if (doc.changes) {
      const ch = doc.changes;
      nodes.push(h('h2', null, tx`Changes since the ${formatYear(ch.since)} map`));
      nodes.push(h('p.changes', null, h('b', null, `${ch.nAppeared}`), tx(' names appear and '), h('b', null, `${ch.nGone}`), tx(' disappear. Largest:')));
      if (ch.appeared.length) nodes.push(h('h3', null, tx('New on the map')), pills(ch.appeared, (n) => selectPolityByName(n, { fly: true })));
      if (ch.gone.length) nodes.push(h('h3', null, tx('Gone from the map')), pills(ch.gone, (n) => selectGone(n, ch.since)));
    }
  }
  nodes.push(suggestBox({ year: y, dateLabel: state.month ? formatDate(y, state.month, state.day) : formatYear(y), about: tx`The world in ${formatYear(y)}`, subject: null }));
  if (siteIntro) nodes.push(siteIntro);
  setBody(nodes);
}


// ---------------------------------------------------------------- war on the map
// For the year shown: the major wars going on (by how notable they are) and the battles fought that year at a
// recorded place, battles of those wars first. At most 8 battles at world zoom (24 when zoomed in) and 3 war
// markers (only for wars none of whose battles is shown). The land where a shown battle was fought gets a red
// edge. Nothing here is inferred: names, years, places and participants are the event data's own.
const WAR_MAX = 24, WAR_WORLD = 8, WAR_WARS = 6;
let warTok = 0;
async function updateWar(y, data = null) {
  if (!mapOk) return;
  const tok = ++warTok;
  if (!state.warOn || state.topic) { state.wars = []; state.warIds = new Set(); map.setWar({}); drawKey(); return; }
  try { data = data || await eventsBetween(y, y); } catch { return; }
  if (tok !== warTok || y !== state.year) return;
  const wars = [...data.events, ...data.ongoing].filter((e) => e.t === 'war' && e.y <= y && (e.y2 || e.y) >= y)
    .sort((a, b) => b.s - a.s).slice(0, WAR_WARS);
  const major = new Set(wars.map((e) => e.i));
  const battles = data.events.filter((e) => e.t === 'battle' && e.y === y && e.lo != null && !e.mi)
    .sort((a, b) => (b.s + (major.has(b.pq) ? 40 : 0)) - (a.s + (major.has(a.pq) ? 40 : 0)))
    .slice(0, WAR_MAX);
  // at world zoom: at most WAR_WORLD battles, none within 6 degrees of another (a front's many battles would
  // stack up); the others show once zoomed in
  const world = [];
  for (const e of battles) {
    if (world.length >= WAR_WORLD) break;
    if (world.every((o) => Math.hypot(o.lo - e.lo, o.la - e.la) > 6)) world.push(e);
  }
  const worldSet = new Set(world);
  battles.sort((a, b) => worldSet.has(b) - worldSet.has(a));
  const shownWar = new Set(world.map((e) => e.pq).filter(Boolean));
  const warMk = wars.filter((e) => e.lo != null && !e.mi && !shownWar.has(e.i)).slice(0, 3);
  const markers = [
    ...battles.map((e) => ({ id: e.i, kind: 'battle', lo: e.lo, la: e.la, minor: !worldSet.has(e), label: `${e.l}, ${formatYear(e.y)}${e.po ? ` (${e.po})` : ''}` })),
    ...warMk.map((e) => ({ id: e.i, kind: 'war', lo: e.lo, la: e.la, label: `${e.l}, ${eventDate(e)}` })),
  ];
  // the territories (single states or parts of empires, not whole empires) under the battles shown at world zoom
  const doc = state.snapDoc;
  const groups = new Set();
  if (doc) {
    for (const e of world) {
      for (const f of doc.features) {
        if (f.properties.u === 1) continue;
        f._bb ||= bboxOf([f.geometry]);
        const bb = f._bb;
        if (!bb || e.lo < bb[0] || e.lo > bb[2] || e.la < bb[1] || e.la > bb[3]) continue;
        f._test ||= makeAreaTest([f.geometry]);
        if (f._test(e.lo, e.la)) { groups.add(f.properties.k); break; }
      }
    }
  }
  state.wars = wars;
  state.warIds = new Set(markers.map((m) => m.id));
  map.setWar({ markers, groups: [...groups], doc });
  drawKey();
}

// The next map, loaded and prepared for its year once: for the arrows of the preview (updateAdvance) and again
// for the change itself (travel's docFor) the same document serves. It is prepared in slices (prepareDocAsync), so
// a change running on screen keeps its frames. A document re-prepared since for another year (the same stored
// map shown for a later year) is not reused. The change places its names after those of the map before it
// (`prev`); the preview does not show the names and takes the document whatever they followed (anyPrev): asking
// with the names of the map on screen while the change had asked with those of the map staged before it, the
// two prepared the same map again and again, three times a change while playing from 1985.
const prepped = new Map();
function preparedFor(snap, year, prev, { anyPrev = false } = {}) {
  const dark = isDark();
  const key = `${snap.src || ''}|${snap.y}|${snap.f || ''}|${year}|${dark}`;
  const hit = prepped.get(key);
  if (hit && (anyPrev || hit.prev === prev)) {
    return hit.p.then((r) => (r.doc.fy === year && r.doc.sig === r.full ? r : (prepped.get(key) === hit && prepped.delete(key), preparedFor(snap, year, prev, { anyPrev }))));
  }
  const p = (async () => {
    const doc = await loadSnapshot(snap);
    const sig = await prepareDocAsync(doc, { emp: empires, powers, year, dark, prev });
    return { doc, sig, full: doc.sig };
  })();
  const entry = { p, prev };
  prepped.set(key, entry);
  if (prepped.size > 4) prepped.delete(prepped.keys().next().value);
  p.catch(() => { if (prepped.get(key) === entry) prepped.delete(key); });
  return p;
}

// A state about to take land: from three years before a change of borders the map shows arrows from each state
// that will take land from another, and the edge of that land already in its colour, a little more each year
// (js/map.js setAdvance). The next map is loaded and prepared for its year to find out who takes what.
const ADV_YEARS = 3, ADV_FRAC = [0, 0.2, 0.13, 0.07];
let advTok = 0, advReady = false;
async function updateAdvance() {
  if (!mapOk || !advReady) return;
  const tok = ++advTok;
  const y = state.year, doc = state.snapDoc;
  const none = () => { if (tok === advTok) map.setAdvance(null); };
  if (travel?.mode === 'to') return;     // a jump is running: the map shows the arrows of each change itself
  if (!doc || reducedMotion()) return none();
  try {
    // the first change within three years in which a state takes land from another
    for (const next of changeYears().filter((c) => c > y).slice(0, ADV_YEARS)) {
      const dy = next - y - (y < 0 && next > 0 ? 1 : 0);
      if (dy > ADV_YEARS) break;
      const snap = snapshotFor(next);
      if (!snap) continue;
      const nd = (await preparedFor(snap, next, doc._lbl, { anyPrev: true })).doc;
      if (tok !== advTok || y !== state.year || doc !== state.snapDoc) return;
      if (!nd || nd === doc) continue;         // the same stored map: only memberships change that year
      // (worked out in slices: the clock and any change on screen keep their frames)
      const al = await map.prepareChange(doc, nd);
      if (tok !== advTok || y !== state.year || doc !== state.snapDoc) return;
      if (al?.items.length) { map.setAdvance(al, ADV_FRAC[dy] || 0.07); return; }
      break;                                   // borders change before that with no land taken: nothing to announce yet
    }
    none();
  } catch (e) { console.warn('advance', e); none(); }
}

// flag badges: the flag of each state at the time, large, under its name (js/flags.js). Set when the map rests; hidden
// while the years run.
let flagTok = 0;
async function updateFlags() {
  if (!mapOk) return;
  const tok = ++flagTok;
  const y = state.year, doc = state.snapDoc;
  try {
    await loadFlags();
  } catch (e) { console.warn('flags', e); return; }
  if (tok !== flagTok || y !== state.year || doc !== state.snapDoc) return;
  map.setBadges(badgeFeatures(doc, y, empires));
  map.refreshFlags();
}

// Land is one solid colour per state (round 16). The older flag fill (each state painted with a flag) is kept
// behind ?fill=flag only.
const fillMode = () => (/^(flag|pattern|fail)$/.test(new URLSearchParams(location.search).get('fill') || '') ? 'flag' : 'plain');

function drawKey() {
  renderKey(els.key, {
    doc: state.snapDoc, year: state.year, dark: isDark(), wars: state.wars, warOn: state.warOn,
    onWar: (on) => { state.warOn = on; setPref('wars', on); if (mapOk) map.setWarVisible(on); updateWar(state.year); if (state.view === 'year' && !state.sel) render(); },
    onOpenWar: (id) => openEvent(id, { fly: true, stay: true }),
  });
}

/** Map notes that concern the whole map in a year (wartime occupation, a region the sources leave blank). */
let mapNotesDoc = null;
async function worldNotes(y) {
  try {
    const mn = mapNotesDoc = await getJSON('mapnotes.json');
    return mn.notes.filter((nt) => nt.world && y >= nt.from && y <= nt.to);
  } catch { return []; }
}

function pills(names, onClick) {
  return h('ul.pill-list', null, names.map((n) => h('li', null, h('button', { type: 'button', onclick: () => onClick(n) }, n))));
}

function toggleType(k) {
  if (state.disabled.has(k)) state.disabled.delete(k); else state.disabled.add(k);
  setPref('hiddenTypes2', [...state.disabled]);
  render();
}

// ---------------------------------------------------------------- selections
async function selectPolityByIndex(k, { fly, whole = false }) {
  const doc = state.snapDoc;
  if (!doc || k == null || k < 0) return;
  const p = doc.polities[k];
  if (whole && p.e && doc.groups[p.g]?.members.length > 1) return selectEmpire(p.e, { fly });
  state.sel = { kind: 'polity', name: p.n };
  state.view = 'sel';
  state.eventId = null;
  remapPolity();
  if (fly && mapOk) map.fitBBox(p.bb);
  expandSheet();
  writeUrl();
  await render();
}

async function selectPolityByName(name, { fly, tried = 0 }) {
  const doc = state.snapDoc;
  const k = doc ? doc.polities.findIndex((p) => p.n === name) : -1;
  if (k >= 0) return selectPolityByIndex(k, { fly });
  // not on this map: jump to the nearest map that has it (once: the index of names can be a little wider
  // than what is drawn)
  if (tried) return;
  const ys = await yearsOf(name);
  if (ys.length) {
    const best = ys.reduce((a, b) => (Math.abs(b - state.year) < Math.abs(a - state.year) ? b : a));
    await goToYear(best, { keepSel: false });
    return selectPolityByName(name, { fly, tried: 1 });
  }
}

/** Select an empire: all of its parts on this year's map. */
async function selectEmpire(id, { fly }) {
  state.sel = { kind: 'empire', id, name: empireName(empires, id, state.year) };
  state.view = 'sel';
  state.eventId = null;
  remapEmpire();
  if (state.sel.missing && !listedParts(empires, id, state.year).length) {
    // not an empire in this year: fall back to its ruling state
    const core = (empires.empires[id]?.core || []).find((n) => state.snapDoc?.polities.some((p) => p.n === n));
    if (core) return selectPolityByName(core, { fly });
  }
  if (fly && mapOk && state.sel.bb) map.fitBBox(state.sel.bb, 4);
  expandSheet();
  writeUrl();
  await render();
}

function remapEmpire() {
  const sel = state.sel;
  const doc = state.snapDoc;
  sel.name = empireName(empires, sel.id, state.year);
  const gi = doc ? doc.groups.findIndex((g) => g.key === 'e:' + sel.id) : -1;
  if (gi < 0) {
    sel.missing = true; sel.members = []; sel.g = null; sel.test = null;
    if (mapOk) map.selectGroup(-99);
    return;
  }
  const g = doc.groups[gi];
  sel.missing = false;
  sel.g = gi;
  sel.members = g.members;
  sel.area = g.area;
  const set = new Set(g.members);
  const geoms = doc.features.filter((f) => set.has(f.properties.k)).map((f) => f.geometry);
  sel.test = makeAreaTest(geoms);
  sel.names = new Set(g.members.map((k) => doc.polities[k].n));
  let w = 180, s0 = 90, e = -180, n = -90;
  for (const k of g.members) { const bb = doc.polities[k].bb; if (!bb) continue; w = Math.min(w, bb[0]); s0 = Math.min(s0, bb[1]); e = Math.max(e, bb[2]); n = Math.max(n, bb[3]); }
  sel.bb = [w, s0, e, n];
  if (mapOk) map.selectGroup(gi, doc);
}

async function selectGone(name, since) {
  await goToYear(since, { keepSel: false });
  return selectPolityByName(name, { fly: true });
}

async function selectPower(key) {
  const doc = state.snapDoc;
  if (!doc) return;
  // the ruling state of that power if it is on the map, else its largest territory; an empire opens as a whole
  let k = doc.polities.findIndex((p) => p.p === key && p.core);
  if (k < 0) k = doc.polities.findIndex((p) => p.p === key);
  if (k >= 0) return selectPolityByIndex(k, { fly: true, whole: true });
}

let searchIndex = null;
async function yearsOf(name) {
  if (!searchIndex) {
    const { loadSearch } = await import('./data.js');
    searchIndex = await loadSearch();
  }
  const p = searchIndex.polities.find((x) => x[0] === name);
  if (!p) return [];
  const out = [];
  for (const r of p[1]) {
    if (!Array.isArray(r)) out.push(r);
    else for (let y = r[0]; y <= r[1]; y++) out.push(y);
  }
  return out;
}

async function selectUS(id, { fly }) {
  if (!usFC) usFC = await loadUS();
  const d = usDateInt();
  let f = usFC.features.find((x) => x.properties.id === id && x.properties.s <= d && x.properties.e >= d);
  if (!f) {
    // outside its years: go to the first year it exists
    const all = usFC.features.filter((x) => x.properties.id === id).sort((a, b) => a.properties.s - b.properties.s);
    if (!all.length) return;
    await goToYear(Math.floor(all[0].properties.s / 10000), { keepSel: false });
    f = all[0];
  }
  state.sel = { kind: 'us', id, name: f.properties.n, test: makeAreaTest([f.geometry]), props: f.properties };
  state.view = 'sel';
  state.eventId = null;
  if (mapOk) { map.selectPolity(null); map.setUSDate(usDateInt(), id); if (fly) map.fitBBox(bboxOf([f.geometry]), 6.5); }
  expandSheet();
  writeUrl();
  await render();
}

async function selectModern(iso, { fly }) {
  if (!modernFC) modernFC = await loadModern();
  const f = modernFC.features.find((x) => x.properties.iso === iso);
  if (!f) return;
  state.sel = { kind: 'modern', iso, name: f.properties.n, test: makeAreaTest([f.geometry]) };
  state.view = 'sel';
  state.eventId = null;
  toggleModern(true);
  if (mapOk) { map.selectPolity(null); if (fly) map.fitBBox(f.properties.bb, 5); }
  expandSheet();
  writeUrl();
  await render();
}

function clearSelection() {
  state.sel = null;
  state.view = 'year';
  state.eventId = null;
  if (mapOk) { map.selectPolity(null); map.selectEvent(null); if (state.year >= 1783 && state.year <= 2000) map.setUSDate(usDateInt()); }
  updateColonies();
  writeUrl();
  render();
}

/** Is this event in the selected area? */
function inSelection(e) {
  const s = state.sel;
  if (!s) return false;
  if (s.kind === 'modern') return e.mc === s.iso || (e.lo != null && !e.mc && s.test(e.lo, e.la));
  if (s.kind === 'us' || s.kind === 'colony') return e.ci === s.id || (e.lo != null && s.test(e.lo, e.la));
  if (s.kind === 'empire') return !!(s.names?.has(e.p) || (s.test && e.lo != null && s.test(e.lo, e.la)));
  if (e.p === s.name) return true;
  return !!(s.test && e.lo != null && s.test(e.lo, e.la));
}

async function renderSelection() {
  const token = state.token;
  const s = state.sel;
  const y = state.year;
  const head = await selectionHeader(s);
  if (token !== state.token || state.sel !== s) return;
  setBody(head, skeleton(3));
  let data;
  const y0 = addYears(y, -5), y1 = addYears(y, 5);
  try {
    data = await eventsBetween(y0, y1);
  } catch (e) {
    console.warn(e);
    if (token !== state.token) return;
    setBody(head, h('p.empty', null, tx('The events did not load.')), h('button.more', { type: 'button', onclick: () => render() }, tx('Try again')));
    return;
  }
  if (token !== state.token || state.sel !== s || state.view !== 'sel') return;
  const mine = filtered(data.events.filter(inSelection));
  const thisYear = rank(mine.filter((e) => e.y === y));
  const near = mine.filter((e) => e.y !== y);
  if (mapOk) map.setEvents([...thisYear, ...near], { near: new Set(near.map((e) => e.i)) });

  const [tl, ctx] = await Promise.all([loadTimeline(s),
    // the state's context for this year (loaded only now, one small file per state)
    s.kind === 'polity' && !s.missing ? contextSections(s.name, y) : s.kind === 'empire' ? contextSections('e:' + s.id, y) : []]);
  if (token !== state.token || state.sel !== s) return;
  const nodes = [head];
  if (ctx.length) nodes.push(h('div.ctx-wrap', null, ctx));
  if (tl?.rulers?.length) {
    // in office this year: sovereigns first, then heads of government; one line per person and office
    const rankOf = (t) => (/emperor|empress|king|queen|monarch|sultan|caliph|shah|tsar|pope|pharaoh|khan|khagan|president(?! of the council)|shogun|doge|emir|prince|duke|consul|dictator|inca|tlatoani|ruler|stadtholder|general secretary|head of state|f\u00fchrer/i.test(t)
      && !/prime minister|vizier|chancellor|premier|council of ministers|head of government/i.test(t) ? 0 : 1);
    const seenNow = new Map();
    for (const r of tl.rulers) {
      const [n, a, b, t] = r;
      if (!(a <= y && (b != null ? b >= y : a === y))) continue;
      const key = n + '|' + t;
      const prev = seenNow.get(key);
      if (prev) { prev[1] = Math.min(prev[1], a); if (prev[2] != null) prev[2] = b == null ? prev[2] : Math.max(prev[2], b); } else seenNow.set(key, [...r]);
    }
    const now = [...seenNow.values()].sort((p, q) => rankOf(p[3]) - rankOf(q[3]) || p[1] - q[1]);
    nodes.push(h('h2', null, tx`In office in ${formatYear(y)}`));
    // flags: c = from GeoHistory's curated list and confirmed by Wikidata, u = curated and not confirmed,
    // a = approximate dates, i = the end year is the start of the next holder of the office
    const span = (a, b, f = '') => `${f.includes('a') ? 'c. ' : ''}${formatYear(a)}${b != null && b !== a ? '–' + (f.includes('i') ? 'c. ' : '') + formatYear(b) : ''}`;
    const tag = (f = '') => (f.includes('u') ? h('span.unver', { title: tx('Written for GeoHistory; Wikidata does not confirm both years') }, tx('curated, unverified'))
      : f.includes('c') ? h('span.unver', { title: tx('Written for GeoHistory; both years match Wikidata') }, tx('curated')) : null);
    if (now.length) nodes.push(h('ul.changes-list', null, now.slice(0, 8).map(([n, a, b, t, , f]) =>
      h('li', null, h('b', null, n), `, ${t} (${span(a, b, f)})`, tag(f)))));
    else nodes.push(h('p.empty', null, tx('No head of state or government is recorded for this year.')));
    const all = h('details.ruled-hist', null, h('summary', null, tx`All ${tl.rulers.length} recorded terms (${tl.rulersOf})`),
      h('ol', null, tl.rulers.map(([n, a, b, t, , f]) => h('li', null, `${span(a, b, f)}: ${n}, ${t}`, tag(f)))),
      tl.rulers.some((r) => (r[5] || '').includes('i')) ? h('p.note', null, tx('An end year marked "c." is not recorded on Wikidata: it is the year the next holder of the same office began.')) : null);
    nodes.push(all);
  }
  nodes.push(topicBar());
  nodes.push(h('h2', null, state.topic ? tx`${TOPICS[state.topic].label} in ${formatYear(y)}` : tx`In ${formatYear(y)}`));
  if (thisYear.length) nodes.push(eventList(thisYear, listOpts(), 15));
  else if (state.topic) {
    // the state's own year list counts every kind of event, so with a topic on use the topic's years instead
    nodes.push(h('p.empty', null, tx`Nothing about ${TOPICS[state.topic].label.toLowerCase()} is recorded here for ${formatYear(y)}.`));
    const nearT = await topicNearby(y, tx('Nearest years with some anywhere in the world: '));
    if (token !== state.token || state.sel !== s) return;
    if (nearT) nodes.push(...nearT);
  } else {
    nodes.push(h('p.empty', null, tx`No events recorded here for ${formatYear(y)}.`));
    const ys = (tl?.years || []).filter((x) => x !== y)
      .sort((a, b) => Math.abs(a - y) - Math.abs(b - y)).slice(0, 4).sort((a, b) => a - b);
    if (ys.length) nodes.push(h('p.note', null, tx('Nearest years with entries here: ')),
      h('ul.pill-list', null, ys.map((ny) => h('li', null, h('button', { type: 'button', onclick: () => goToYear(ny) }, formatYear(ny))))));
  }
  nodes.push(h('h2', null, tx('Nearby years')));
  const byYear = new Map();
  for (const e of near) { if (!byYear.has(e.y)) byYear.set(e.y, []); byYear.get(e.y).push(e); }
  const years = [...byYear.keys()].sort((a, b) => a - b);
  if (!years.length) nodes.push(h('p.empty', null, tx`Nothing recorded here between ${formatYear(y0)} and ${formatYear(y1)}.`));
  for (const yy of years) {
    nodes.push(h('div.year-group', null, h('span', null, formatYear(yy)),
      h('button', { type: 'button', onclick: () => goToYear(yy) }, tx`Go to ${formatYear(yy)}`)));
    nodes.push(eventList(rank(byYear.get(yy)), { ...listOpts(), isToday: () => false }, 4));
  }
  const ongoing = filtered(data.ongoing.filter(inSelection)).slice(0, 5);
  if (ongoing.length) nodes.push(h('h2', null, tx('Still under way')), eventList(ongoing, { ...listOpts(), isToday: () => false }, 5));
  const chg = (await loadChanges()).filter((c) => Math.abs(c.y - y) <= 30 && s.test && s.test(c.lon, c.lat));
  if (token !== state.token || state.sel !== s) return;
  if (chg.length) {
    nodes.push(h('h2', null, tx('Border changes here')),
      h('p.note', null, state.snap && !state.snap.cs ? tx`The map shows ${formatYear(state.snap.y)} borders; these dated changes happened within 30 years of ${formatYear(y)}.` : tx`Within 30 years of ${formatYear(y)}.`),
      h('ul.changes-list', null, chg.map(changeRow)));
  }
  nodes.push(suggestBox({ year: y, dateLabel: state.month ? formatDate(y, state.month, state.day) : formatYear(y), about: s.name, subject: subjectOf(s) }));
  setBody(nodes);
}

/** Then and today, at the top of a territory or empire panel: the state's own flag in the year shown beside its
 *  name, and today's country of that land: `iso` when one country holds at least half of it ("Today, mostly"),
 *  else `split`, the countries that hold large parts of it ("Today, largely in"). For an empire `seat` is set: `iso`
 *  is then where its ruling state is ("Ruled from today's": the British Empire's land is not mostly the United
 *  Kingdom). `flagName`: the map state whose flag it is. See nowOfLand for how a territory's are chosen; the full
 *  list by overlap is the "Today this is" line further down. */
function thenNow(name, flagName, iso, split = null, seat = false) {
  const f = flagName ? flagFor(flagName, state.year) : null;
  const then = h('div.tn', null,
    f ? h('img.tn-flag', { src: dataUrl(`flags/w/${f.id}.webp`), alt: tx`Flag of ${flagName} in ${formatYear(state.year)}`, decoding: 'async', width: 47, height: 30 }) : null,   // no flag recorded: none shown
    h('span.tn-text', null, h('span.tn-lbl', null, tx`In ${formatYear(state.year)}`), h('span.tn-name', null, name)));
  const mn = iso && isoName(iso);
  const many = !mn && split ? split.filter((i) => isoName(i)) : [];
  if (state.year < 2010 && many.length) {
    const names = many.map((i, j) => [j ? (j === many.length - 1 ? tx(' and ') : ', ') : '',
      h('button.link', { type: 'button', title: tx`Show ${isoName(i)}`, onclick: () => selectModern(i, { fly: true }) }, isoName(i))]);
    return h('div.thennow', null, then, h('span.tn-arrow', { 'aria-hidden': 'true' }, '→'),
      h('div.tn', null, h('span.tn-text', null, h('span.tn-lbl', null, tx('Today, largely in')), h('span.tn-name', null, names))));
  }
  if (!mn || state.year >= 2010) return h('div.thennow.solo', null, then);
  const now = h('button.tn', { type: 'button', title: seat ? tx`Ruled from what is today ${mn}. Show ${mn}.` : tx`Most of this land is in ${mn} today. Show ${mn}.`, onclick: () => selectModern(iso, { fly: true }) },
    nowFlag(iso, 30),
    h('span.tn-text', null, h('span.tn-lbl', null, seat ? tx('Ruled from today\'s') : tx('Today, mostly')), h('span.tn-name', null, mn)));
  return h('div.thennow', null, then, h('span.tn-arrow', { 'aria-hidden': 'true' }, '→'), now);
}

/** Today's country of a territory, for thenNow: a dependency or a part of an empire by its own land over the years
 *  (data/flags/colors.json 'd', some set by hand: see nowIsoOf in js/prepare.js); any other state by its land as
 *  drawn in the year shown: the country that holds half of it or more, else those that hold a sixth or more (or, if
 *  they do not make half, a tenth or more; at most three) when together they hold half, else none (the Ottoman
 *  Empire of 1600: a fifth in Turkey, the rest spread wide). A
 *  state too small to measure keeps the country of its power, as its small flag on the map. */
async function nowOfLand(s, p) {
  const g = state.snapDoc?.groups?.[p.g];
  if (ruledFrom(p)) return [nowIsoOf(p, g), landSplit(p.n)];
  const sh = await landShares(s);
  const tot = sh.reduce((a, x) => a + x.c, 0);
  if (!tot) return [nowIsoOf(p, g), null];
  if (sh[0].c / tot >= 0.5) return [sh[0].iso, null];
  const take = (min) => sh.filter((x) => x.c / tot >= min).slice(0, 3);
  let out = take(1 / 6);
  if (out.reduce((a, x) => a + x.c, 0) / tot < 0.5) out = take(0.1);
  return [null, out.reduce((a, x) => a + x.c, 0) / tot >= 0.5 ? out.map((x) => x.iso) : null];
}

async function selectionHeader(s) {
  const box = h('div');
  box.append(h('button.back', { type: 'button', onclick: clearSelection }, tx`← The world in ${formatYear(state.year)}`));
  if (s.kind === 'polity') {
    const p = s.p;
    box.append(h('p.kicker', null, tx('Territory')), h('h1', null, s.name));
    if (!s.missing && (!p.under || p.s)) box.append(thenNow(s.name, s.name, ...(await nowOfLand(s, p))));
    box.append(historyLine(s.name));
    if (s.missing) {
      box.append(h('p.lead', null, tx`${s.name} is not on the ${state.snap ? formatYear(state.snap.y) : ''} map. Events below are inside its last outline.`));
      return box;
    }
    const facts = h('dl.facts');
    const mem = p.mem && empires.empires[p.mem.id] ? p.mem : null;
    if (mem) {
      const top = p.e && p.e !== mem.id ? p.e : mem.id;
      facts.append(h('dt', null, tx('Part of')), h('dd', null,
        h('button.link', { type: 'button', onclick: () => selectEmpire(top, { fly: true }) }, empireName(empires, top, state.year)),
        top !== mem.id ? tx` (through ${empireName(empires, mem.id, state.year)})` : '', ` · ${mem.kind}`, memTag(mem.flags)));
      if (mem.flags.includes('n')) box.append(h('p.note', null, tx('Listed with this power but not merged into it on the map.')));
      if (mem.note) box.append(h('p.note', null, mem.note));
      if (p.s && p.s !== p.n && !/^(United Kingdom|France|Spain|Portugal|Netherlands|Japan|Italy|Belgium|Denmark|United States|German Empire|Russian Empire|Australia|South Africa)$/.test(p.s) && p.s !== empireName(empires, mem.id, state.year))
        facts.append(h('dt', null, tx('Ruled by')), h('dd', null, p.s));
    } else if (p.core && p.e) {
      const en = empireName(empires, p.e, state.year);
      facts.append(h('dt', null, tx('Status')), h('dd', null, en === p.n ? 'Sovereign power; ' : tx('Ruling state of '),
        h('button.link', { type: 'button', onclick: () => selectEmpire(p.e, { fly: true }) }, en === p.n ? tx('see its parts') : en)));
    } else if (p.s && p.s !== p.n) {
      // a unit of the dated maps in its own colour whose text is its status, not a ruler (Kashmir 'Disputed between
      // India and Pakistan', the West Bank 'Occupied by Israel': tools/dated_units.py)
      const own = p.dated && p.p === p.n.trim().toLowerCase().replace(/\s+/g, ' ');
      facts.append(h('dt', null, own ? tx('Status') : tx('Ruled by')), h('dd', null, p.s));
    }
    else facts.append(h('dt', null, tx('Status')), h('dd', null, p.under ? tx('A people, culture or region without a state on this map') : tx('Independent or self-ruling on this map')));
    facts.append(h('dt', null, tx('Area')), h('dd', null, tx`about ${fmtArea(p.a)}`));
    if (p.dated) {
      const f = (d) => formatDate(Math.floor(d / 10000), Math.floor(d / 100) % 100, d % 100);
      const [d0, d1] = p.dated, since = d0 > 18000101, open = d1 >= 20191231;   // the table starts before 1886 and ends in 2019
      facts.append(h('dt', null, tx('Map')), h('dd', null, (since && open ? tx`Drawn with these borders since ${f(d0)}` : since ? tx`Drawn with these borders from ${f(d0)} to ${f(d1)}`
        : open ? tx('Drawn with these borders on every map since 1886') : tx`Drawn with these borders until ${f(d1)}`)
        + (p.ap ? tx(' (approximate: along a line from Cliopatria, which gives one shape for a range of years)') : '')));
    } else if (p.ohm) facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Not in Cliopatria for this year: outline from OpenHistoricalMap (public domain), drawn for ${formatYear(p.clio[0])} to ${formatYear(p.clio[1])} `,
      h('a', { href: `https://www.openhistoricalmap.org/relation/${p.ohm}`, target: '_blank', rel: 'noopener' }, 'relation ' + p.ohm), tx(' (approximate)')));
    else if (p.src && p.clio) facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Cliopatria's outline of ${formatYear(p.src[0])} to ${formatYear(p.src[1])}, drawn again for ${formatYear(p.clio[0])} to ${formatYear(p.clio[1])}, when Cliopatria leaves this land out or merges it into a larger state (approximate)`));
    else if (p.clio) facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Cliopatria gives this shape for ${formatYear(p.clio[0])} to ${formatYear(p.clio[1])} (approximate)`));
    else if (p.fill) {
      // land no row of the dated table covers (tools/build_dated_fill.py): a Cliopatria outline
      const f = p.fill;
      facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Cliopatria's outline of ${f.n} for ${formatYear(f.y[0])}${f.y[1] > f.y[0] ? tx` to ${formatYear(f.y[1])}` : ''}, drawn where no colony had reached (approximate)`));
    }
    else if (p.under) facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Not a state in ${state.snapDoc?.src === 'dated' ? tx('the dated maps') : tx('Cliopatria')}: outline from the ${formatYear(p.under)} world sketch map (approximate, may be out of date)`));
    else facts.append(h('dt', null, tx('Map')), h('dd', null, tx`Borders as of ${formatYear(state.snap.y)}${p.pr === 1 ? tx(', approximate') : ''}`));
    box.append(facts);
    if (!p.under || p.s) { const fb = await flagBlock(s.name, state.year); if (fb) box.append(fb.querySelector('.emblem') ? '' : h('h2', null, tx`Flag in ${formatYear(state.year)}`), fb); }
    for (const o of occupiedNow(s.name)) box.append(occupationNote(o));
    box.append(await successionBlock(s.name), todayBlock(s));
    try {
      const mn = await getJSON('mapnotes.json');
      const aka = mn.aliases[s.name];
      if (aka) facts.append(h('dt', null, tx('Also called')), h('dd', null, aka.join(', ')));
      for (const nt of mn.notes) {
        if (!(nt.names || []).includes(s.name) || state.year < nt.from || state.year > nt.to) continue;
        box.append(h('p.note', null, h('span.unver', { title: tx('A known problem of the border source, written for GeoHistory') }, tx('map note')), ' ', nt.note, ' ',
          sourceLinks(nt.source, nt.sources)));
      }
    } catch { /* optional */ }
    try {
      // several descriptions can share a name (Germany 1918 to 1933 and 1933 to 1945): the one whose years
      // contain this year wins, else the nearest one
      const pd = await getJSON('polities.json').then((d) => {
        const gap = (x) => (x.from != null && state.year < x.from ? x.from - state.year : x.to != null && state.year > x.to ? state.year - x.to : 0);
        return d.polities.filter((x) => x.names.includes(s.name)).sort((a, b) => gap(a) - gap(b))[0];
      }).catch(() => null);
      // (only for the years it is about: after its end a name can stand for another regime, as Brazil after 1889)
      if (pd && (pd.from == null || pd.from - 10 <= state.year) && (pd.to == null || pd.to + 3 >= state.year)) {
        box.insertBefore(h('p.about', null, pd.text, h('span.unver', { title: pd.verified
          ? tx('Written for GeoHistory; the years in it match Wikidata') : tx('Written for GeoHistory; not every year in it could be confirmed in Wikidata') },
        pd.verified ? tx('curated') : tx('curated, unverified'))), facts);
      }
    } catch { /* optional */ }
    try {
      entities = entities || await loadEntities();
      const info = entities[s.name];
      if (info) {
        // the same name can mean a different state in another era ("France" in 1000 is not the modern
        // republic): only show the description when Wikidata's dates fit the year on screen
        const y = state.year;
        // "mod": Wikidata dates today's state of this name from that year (independence, a new constitution);
        // "eras": the earlier states it replaced. Before "mod" show the era that fits, or say so plainly.
        const before = info.mod != null && y < info.mod;
        const eras = before ? (info.eras || []) : [];
        const era = eras.filter((c) => c.from <= y && (c.to ?? info.mod) >= y).pop()
          || eras.filter((c) => c.from - 25 <= y && (c.to ?? info.mod) + 25 >= y).pop() || null;
        const shown = era || info;
        const fits = era ? true : before ? false
          : (info.mod != null || info.from == null || info.from - 25 <= y) && (info.to == null || info.to + 25 >= y);
        if (fits) {
          if (era) box.insertBefore(h('p.lead', null, `${era.n}${era.d ? ': ' + era.d : ''}`), facts);
          else if (info.d) box.insertBefore(h('p.lead', null, cap(info.d)), facts);
          const from = era ? era.from : (info.mod ?? info.from);
          const to = era ? era.to : info.to;
          if (from != null || to != null) facts.append(h('dt', null, tx('Existed')), h('dd', null, tx`${from != null ? formatYear(from) : '?'} to ${to != null ? formatYear(to) : tx('today')}`));
          if (!era && info.cap?.length) facts.append(h('dt', null, tx('Capital')), h('dd', null, info.cap.join(', ')));
        } else if (before) {
          box.insertBefore(h('p.note', null, tx`Today's state of this name dates from ${formatYear(info.mod)}. On this map the name marks the land or an earlier realm.`), facts);
        }
        const links = h('p.note');
        if (shown.w) links.append(h('a.ext', { href: wikiUrl(shown.w), target: '_blank', rel: 'noopener' }, tx('Wikipedia')), '  ');
        links.append(h('a.ext', { href: wikidataUrl(shown.q), target: '_blank', rel: 'noopener' }, tx('Wikidata')));
        box.append(links);
      }
      const rulerInfo = p.s && p.s !== p.n ? entities[p.s] : null;
      if (rulerInfo?.d) box.append(h('p.note', null, stop(`${p.s}: ${rulerInfo.d}`)));
    } catch { /* descriptions are optional */ }
    return box;
  }
  if (s.kind === 'empire') {
    const e = empires.empires[s.id] || { n: s.name };
    const doc = state.snapDoc;
    box.append(h('p.kicker', null, state.year >= 1700 && !/Empire|Monarchy|Realm/.test(s.name) ? tx('State and its territories') : tx('Empire and its parts')), h('h1', null, s.name));
    const listed = listedParts(empires, s.id, state.year);
    if (s.missing && !listed.length) {
      box.append(h('p.lead', null, tx`No parts of ${s.name} are recorded for ${formatYear(state.year)}.`));
      return box;
    }
    const drawn = (s.members || []).map((k) => ({ k, p: doc.polities[k] })).sort((a, b) => (b.p.core ? 1 : 0) - (a.p.core ? 1 : 0) || b.p.a - a.p.a);
    const facts = h('dl.facts');
    if (s.area) facts.append(h('dt', null, tx('Area')), h('dd', null, tx`about ${fmtArea(s.area)} drawn on the map`));
    facts.append(h('dt', null, tx('Parts')), h('dd', null, tx`${drawn.length} drawn${listed.length ? tx`, ${listed.length} more listed` : ''} in ${formatYear(state.year)}`));
    box.append(facts);
    const coreP = drawn.find(({ p }) => p.core)?.p;
    const coreName = coreP?.n || (e.core || [])[0];
    const grp = doc?.groups?.[(coreP || drawn[0]?.p)?.g];
    if (grp?.pk) box.insertBefore(thenNow(s.name, coreName, grp.iso ?? modernOf(grp.pk), null, true), facts);
    if (coreName) { const fb = await flagBlock(coreName, state.year, { label: coreName }); if (fb) box.append(fb.querySelector('.emblem') ? '' : h('h2', null, tx`Flag in ${formatYear(state.year)}`), fb); }
    box.append(h('p.note', null, tx('At world zoom the parts are drawn as one power. Zoom in to see each part, or choose one below.')));
    if (drawn.length) {
      box.append(h('h2', null, tx`Parts on the map in ${formatYear(state.year)}`));
      box.append(h('ul.parts', null, drawn.map(({ k, p }) => h('li', null,
        h('button.link', { type: 'button', onclick: () => selectPolityByIndex(k, { fly: true }) }, p.n),
        h('span.muted', null, p.core ? tx(' · ruling state') : p.mem ? ` · ${p.mem.kind}${p.via ? `, through ${empireName(empires, p.via, state.year)}` : ''}` : ''),
        p.mem ? memTag(p.mem.flags) : null))));
    }
    if (listed.length) {
      box.append(h('h2', null, tx('Parts without a shape of their own')),
        h('p.note', null, tx('The border sources draw these inside the empire, so they are listed but cannot be shown apart.')));
      box.append(h('ul.parts', null, listed.map((u) => h('li', null, h('b', null, u.n), h('span.muted', null, tx` · ${u.kind} · ${formatYear(u.from)} to ${formatYear(u.to)}`), memTag(u.flags),
        u.w ? [' ', h('a.ext', { href: wikiUrl(u.w), target: '_blank', rel: 'noopener' }, tx('Wikipedia'))] : null))));
      const notes = [...new Set(listed.map((u) => u.note).filter(Boolean))];
      for (const nt of notes) box.append(h('p.note', null, nt));
    }
    const core = drawn.find((d) => d.p.core)?.p.n || (e.core || [])[0];
    if (core) box.append(await successionBlock(core, `${core}: `));
    if (e.w) box.append(h('p.note', null, h('a.ext', { href: wikiUrl(e.w), target: '_blank', rel: 'noopener' }, tx('Wikipedia'))));
    return box;
  }
  if (s.kind === 'colony') {
    box.append(h('p.kicker', null, colDate() >= 17760704 ? tx('State') : tx('British colony')), h('h1', null, s.name));
    box.append(h('dl.facts', null, h('dt', null, tx('On the map')), h('dd', null, tx`${s.n} organized counties or parishes on ${formatDate(state.year, state.month || 12, state.day || 31)}`)));
    box.append(h('p.note', null, tx('Colonies are drawn as their organized counties, with the exact dates in the Newberry Library\'s Atlas of Historical County Boundaries. Land not yet organized into counties, and colonial charter claims to the west, are not shown.')));
    return box;
  }
  if (s.kind === 'us') {
    const pr = s.props;
    if (s.missing) {
      box.append(h('p.kicker', null, tx('US state or colony')), h('h1', null, s.name),
        h('p.lead', null, tx`No borders for ${s.name} on this date. Events below are inside its last outline.`));
      return box;
    }
    const t = pr.t === 'Colony' ? tx('British colony') : pr.t === 'Other' ? tx('Self-declared republic') : pr.t;
    box.append(h('p.kicker', null, t), h('h1', null, s.name));
    const from = String(pr.s), to = String(pr.e);
    const f = (x) => formatDate(+x.slice(0, 4), +x.slice(4, 6), +x.slice(6, 8));
    box.append(h('dl.facts', null, h('dt', null, tx('These borders')), h('dd', null, tx`${f(from)} to ${to.startsWith('2000') ? tx('today') : f(to)}`)));
    if (pr.approx) box.append(h('p.note', null, tx('Approximate: drawn from the 1783 state borders. Colonial borders and western land claims were different and often disputed.')));
    if (pr.ch) box.append(h('p.lead', null, pr.ch), h('p.note', null, tx('Text: Newberry Library, Atlas of Historical County Boundaries.')));
    return box;
  }
  box.append(h('p.kicker', null, tx("Today's country")), h('h1', null, s.name),
    h('p.lead', null, tx`Events that happened on the land that is ${s.name} today, whoever ruled it at the time.`));
  box.append(thenBlock(s));
  return box;
}

const cap = (t) => t.charAt(0).toUpperCase() + t.slice(1);
/** A text as a sentence: its own full stop kept, one added when it has none (many descriptions end with one). */
const stop = (t) => (/[.!?…]["'”’)\]]*$/.test(t) ? t : t + '.');

/** The small tag after a membership: where it comes from and whether Wikidata confirms it. */
function memTag(flags = '') {
  const src = flags.includes('c') ? tx('Cliopatria') : flags.includes('x') ? tx('curated') : flags.includes('d') ? tx('curated list of colonial rulers') : tx('sketch map');
  return flags.includes('v')
    ? h('span.unver', { title: tx`Source: ${src}. Wikidata names this power as its country or parent.` }, tx('verified'))
    : h('span.unver', { title: tx`Source: ${src}. Not confirmed by Wikidata.` }, flags.includes('c') ? tx('Cliopatria') : 'unverified');
}

// ---- before and after: what a state replaced and what replaced it (data/succession.json)
let successionP = null;
async function successionBlock(name, prefix = '') {
  successionP = successionP || loadSuccession();
  const box = h('div.succ');
  let rec;
  try { rec = (await successionP)[name]; } catch { rec = null; }
  if (!rec) return box;
  const row = (e, side) => {
    const [label, mapYear, flags, mapName, w, wdFrom, wdTo] = e;
    const fromMap = flags.includes('m'), fromWd = flags.includes('w');
    const years = wdFrom != null || wdTo != null
      ? tx`${wdFrom != null ? formatYear(wdFrom) : '?'} to ${wdTo != null ? formatYear(wdTo) : tx('today')}`
      : mapYear != null ? (side === 'b' ? tx`on the map until ${formatYear(mapYear)}` : tx`on the map from ${formatYear(mapYear)}`) : '';
    const jump = fromMap ? mapYear : side === 'b' ? (wdTo != null ? wdTo - 1 : wdFrom) : (wdFrom != null ? wdFrom + 1 : wdTo);
    // a state that came out of another and went back into it (a rival government, an occupation): said so
    const back = side === 'a' && fromMap && (rec.b || []).some((x) => x[0] === label && x[2].includes('m'));
    const what = flags.includes('u') ? tx('peoples, from the sketch map') : flags.includes('r') ? tx('the same land on the other map source')
      : flags.includes('s') ? tx('broke away; the earlier state went on') : back ? tx('the land went back to the state it came from') : null;
    const src = fromWd && fromMap ? tx('Wikidata and the maps') : fromWd ? tx('Wikidata') : tx('the maps');
    return h('li', null,
      mapName ? h('button.link' + (flags.includes('u') ? '.people' : ''), { type: 'button', onclick: () => jumpTo(mapName, jump) }, label) : h('b', null, label),
      years ? h('span.muted', null, ` · ${years}`) : null, what ? h('span.muted', null, ` · ${what}`) : null,
      h('span.unver', { title: fromWd ? tx('Wikidata: replaces / replaced by, follows / followed by') : tx('Who held this land on the map just before or just after') }, src),
      !mapName && w ? [' ', h('a.ext', { href: wikiUrl(w), target: '_blank', rel: 'noopener' }, tx('Wikipedia'))] : null);
  };
  if (rec.b?.length) box.append(h('h2', null, `${prefix}Before`), h('ul.parts', null, rec.b.map((e) => row(e, 'b'))));
  if (rec.a?.length) box.append(h('h2', null, `${prefix}After`), h('ul.parts', null, rec.a.map((e) => row(e, 'a'))));
  if (rec.b?.length || rec.a?.length) box.append(h('p.note', null, tx('One step back and one step forward only. Click a name to jump to it on the map.')));
  return box;
}

async function jumpTo(name, year) {
  if (year != null) await goToYear(year, { keepSel: false });
  return selectPolityByName(name, { fly: true });
}

// ---- overlap with today's countries, measured at sample points
let modernTests = null;
async function modernIndex() {
  if (!modernFC) modernFC = await loadModern();
  if (!modernTests) modernTests = modernFC.features.map((f) => ({ n: f.properties.n, iso: f.properties.iso, bb: bboxOf([f.geometry]), test: makeAreaTest([f.geometry]) }));
  return modernTests;
}
function samplePoints(bb, test, n = 26) {
  const pts = [];
  if (!bb || !test) return pts;
  let [w, s0, e, nn] = bb;
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
    const x = w + ((e - w) * (i + 0.5)) / n, y = s0 + ((nn - s0) * (j + 0.5)) / n;
    if (test(x, y)) pts.push([x, y]);
  }
  return pts;
}
/** How much of a territory's (or an empire's) land, as drawn in the year shown, each of today's countries holds,
 *  counted at points on a grid over it (approximate): [{ iso, n, c, f }] (c: points, f: share of the points inside
 *  it), largest first; [] when the shape is too small for the grid. One measure for "Today this is" and for
 *  "Today, mostly" at the top of the panel. */
const sharesMemo = new Map();
function landShares(s) {
  const key = `${state.year}|${state.snap?.y}|${s.kind}|${s.kind === 'empire' ? s.id : s.k}`;
  if (!sharesMemo.has(key)) {
    if (sharesMemo.size > 40) sharesMemo.clear();
    sharesMemo.set(key, (async () => {
      if (!s.test) return [];
      const idx = await modernIndex();
      const bb = s.kind === 'empire' ? s.bb : s.p?.bb || (state.snapDoc ? bboxOf(state.snapDoc.features.filter((f) => f.properties.k === s.k).map((f) => f.geometry)) : null);
      const pts = samplePoints(bb, s.test);
      if (pts.length < 3) return [];
      const c = new Map();
      for (const [x, y] of pts) {
        const m = idx.find((t) => x >= t.bb[0] && x <= t.bb[2] && y >= t.bb[1] && y <= t.bb[3] && t.test(x, y));
        if (m) c.set(m, (c.get(m) || 0) + 1);
      }
      return [...c.entries()].sort((a, b) => b[1] - a[1]).map(([m, v]) => ({ iso: m.iso, n: m.n, c: v, f: v / pts.length }));
    })().catch(() => []));
  }
  return sharesMemo.get(key);
}
/** A name for one of today's countries: from the flag atlas, else from today's map once it is loaded. */
const isoName = (iso) => nowName(iso) || modernTests?.find((t) => t.iso === iso)?.n || null;
/** "Today this is: ..." for a territory or an empire. */
function todayBlock(s) {
  const box = h('p.note.today');
  if (state.year >= 2010 || !s.test) return box;
  landShares(s).then((sh) => {
    const list = sh.filter((x) => x.f >= 0.03);
    if (!list.length) return;
    box.append(h('b', null, tx('Today this is: ')));
    list.slice(0, 10).forEach((m, i) => box.append(i ? ', ' : '', h('button.link', { type: 'button', onclick: () => selectModern(m.iso, { fly: true }) }, m.n)));
    if (list.length > 10) box.append(tx` and ${list.length - 10} more`);
    box.append(h('span.muted', null, tx(' (by overlap with today\'s borders, approximate)')));
  }).catch(() => {});
  return box;
}
/** "In <year> this was: ..." for one of today's countries. */
function thenBlock(s) {
  const box = h('p.note.today');
  const doc = state.snapDoc;
  if (!doc || !s.test || !modernFC) return box;
  const f = modernFC.features.find((x) => x.properties.iso === s.iso);
  const pts = samplePoints(bboxOf([f.geometry]), s.test, 22);
  if (!pts.length) return box;
  const feats = doc.features.map((ft) => ({ k: ft.properties.k, bb: bboxOf([ft.geometry]), test: makeAreaTest([ft.geometry]), u: ft.properties.u }));
  const c = new Map();
  for (const [x, y] of pts) {
    const hit = feats.filter((t) => t.bb && x >= t.bb[0] && x <= t.bb[2] && y >= t.bb[1] && y <= t.bb[3] && t.test(x, y)).sort((a, b) => a.u - b.u)[0];
    if (hit) c.set(hit.k, (c.get(hit.k) || 0) + 1);
  }
  const list = [...c.entries()].sort((a, b) => b[1] - a[1]).filter(([, v]) => v / pts.length >= 0.04);
  if (!list.length) { box.append(tx`No state or people is drawn here on the ${formatYear(state.year)} map.`); return box; }
  box.append(h('b', null, tx`In ${formatYear(state.year)} this was: `));
  list.slice(0, 8).forEach(([k], i) => box.append(i ? ', ' : '', h('button.link' + (doc.polities[k].under ? '.people' : ''), { type: 'button', onclick: () => selectPolityByIndex(k, { fly: true }) }, doc.polities[k].n)));
  box.append(h('span.muted', null, tx(' (by overlap with the map of that year, approximate)')));
  return box;
}

// ---- wartime occupation (data/occupations.json): existing outlines, hatched in the occupier's colour
const occDate = () => state.year * 10000 + (state.month || 7) * 100 + (state.day || 1);
function occupiedNow(name) {
  const d = occDate();
  return (occupations.rows || []).filter((o) => o.from <= d && d <= o.to && (!name || o.n.includes(name) || (o.in || []).includes(name)));
}
const OCC_OPEN = 99991231;   // the "to" of a row that has not ended (Crimea)
// Hues the lines of an occupation can take when its occupier's own would look like another's in the same country
// (occColors), tried in this order
// (green, a purple halfway between the blues and the reds of most map colours, teal, olive, brown)
const OCC_ALT_HUES = [145, 320, 195, 100, 60];
const OCC_MIN_DIST = 0.12;   // two occupiers' lines this close (OKLab) look alike
const dayNo = (d) => Date.UTC(Math.floor(d / 10000), (Math.floor(d / 100) % 100) - 1, d % 100) / 864e5;
let occEps = null, occEpsOf = null;   // the episodes, and the rows they were made from
/** The rows of the occupations as episodes: an occupier's rows in one country, each starting at most a day after
 *  the one before ends (Britain in the Ottoman Empire from 1919 to 1922, a row a year), with the most land of any
 *  of them (an outline of its own is measured; a whole country outweighs any part). Row -> episode. */
function occEpisodes() {
  if (occEps && occEpsOf === occupations.rows) return occEps;
  occEps = new Map();
  occEpsOf = occupations.rows;
  const groups = new Map();
  for (const o of occupations.rows || []) {
    const id = o.key + '|' + [...o.n, ...(o.in || [])].sort().join('|');
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(o);
  }
  for (const rows of groups.values()) {
    let ep = null;
    for (const o of rows.sort((x, y) => x.from - y.from)) {
      if (!ep || dayNo(o.from) - dayNo(ep.to) > 1) ep = { key: o.key, vict: new Set([...o.n, ...(o.in || [])]), from: o.from, to: o.to, land: 0 };
      ep.to = Math.max(ep.to, o.to);
      ep.land = Math.max(ep.land, o.km2 ?? (o.shape?.src === 'area' ? 0 : Infinity));
      occEps.set(o, ep);
    }
  }
  return occEps;
}
/** The colours of the lines of occupation rows, as map colours (the lines are hatchColor of these): each its
 *  occupier's own map colour (pcolor), unless those lines would look like the lines of an occupation in the same
 *  country at the same time with more land (Britain's, France's and Greece's in Anatolia in 1919 to 1922, all blue:
 *  most map colours are blue or red, from the flags, and the lines keep only the hue); then the first of a few set
 *  hues that stands apart from theirs and from the occupied country's own colour. Decided for the whole episode, so
 *  that the lines of an occupation keep one colour from year to year. The map and the year panel's legend use the
 *  same colours. Row -> colour. */
function occColors(rows) {
  const eps = occEpisodes();
  const all = [...new Set(eps.values())];
  const before = (a, b) => (b.land - a.land) || (a.key < b.key ? -1 : a.key > b.key ? 1 : a.from - b.from);   // < 0: a first
  const meets = (a, b) => a.key !== b.key && a.from <= b.to && b.from <= a.to && [...a.vict].some((n) => b.vict.has(n));
  const line = (c) => hatchColor(c, false);
  const memo = new Map();
  const colorOf = (ep) => {
    if (memo.has(ep)) return memo.get(ep);
    const rivals = all.filter((r) => meets(ep, r) && before(r, ep) < 0).map((r) => line(colorOf(r)));
    let c = pcolor(ep.key);
    if (rivals.some((r) => hexDist(line(c), r) < OCC_MIN_DIST)) {
      const under = [...ep.vict].map((n) => state.snapDoc?.polities.find((p) => p.n === n)?.color).filter(Boolean).map(line);
      const score = (cc) => Math.min(...[...rivals, ...under].map((r) => hexDist(line(cc), r)));
      const cands = OCC_ALT_HUES.map((hh) => lchToHex([0.62, 0.1, hh]));
      c = cands.find((cc) => score(cc) >= OCC_MIN_DIST) || cands.reduce((x, y) => (score(y) > score(x) ? y : x));
    }
    memo.set(ep, c);
    return c;
  };
  return new Map(rows.map((o) => [o, eps.has(o) ? colorOf(eps.get(o)) : pcolor(o.key)]));
}
// the title of a Wikipedia article from its /wiki/ link ('' for any other link)
const wikiTitleOf = (u) => { try { return decodeURIComponent((String(u).split('/wiki/')[1] || '').split('#')[0]).replace(/_/g, ' '); } catch { return ''; } };
// a note's source, or, when it draws on more articles, all of them, each linked by its title
const sourceLinks = (src, more) => {
  const all = [src, ...(more || [])].filter(Boolean);
  const link = (u, t) => h('a', { href: u, target: '_blank', rel: 'noopener' }, t);
  return all.length > 1 ? [tx('Sources: '), all.map((u, i) => [i ? ', ' : '', link(u, wikiTitleOf(u) || tx('Source'))])] : link(all[0], tx('Source'));
};
function occupationNote(o) {
  const f = (d) => formatDate(Math.floor(d / 10000), Math.floor(d / 100) % 100, d % 100);
  const what = o.kind === 'Annexed' ? 'annexation' : 'occupation';
  const when = o.to >= OCC_OPEN ? tx` since ${f(o.from)}. ` : tx` from ${f(o.from)} to ${f(o.to)}. `;
  return h('p.note.occ', null, h('span.unver', { title: o.ds ? tx`The outline is Cliopatria's for ${o.oy ? o.oy : tx('this calendar year')}, cut to the country; the dates are from GeoHistory's list` : tx('From GeoHistory\'s dated list of occupations') }, o.ds ? tx('occupied part, ') + o.ds : o.v ? what : what + ', unverified'), ' ',
    h('b', null, o.ds ? tx`${o.label[0].toUpperCase()}${o.label.slice(1)}: held by ${o.by}` : o.n.length ? tx`${o.kind || tx('Occupied')} by ${o.by}` : tx`${o.label}: ${(o.kind || tx('Occupied')).toLowerCase()} by ${o.by}`), o.ds ? tx`, outline of ${o.oy || Math.floor(o.from / 10000)}. ` : when, o.note || '', ' ',
    // a part whose note also draws on a second article: both linked, each by its title
    sourceLinks(o.src, o.src2 ? [o.src2] : null));
}
let occToken = 0;
let occShapesP = null;
let occCur = Promise.resolve();
/** The occupations on a date drawn on a map document: the occupied states' outlines on it, or an outline of the
 *  occupation's own; each feature {by, c (occupier colour), a (1: an outline of its own), l (its row's label)}. */
async function occFeatures(date, doc) {
  const now = (occupations.rows || []).filter((o) => o.from <= date && date <= o.to);
  const covered = new Set(now.flatMap((o) => o.covers || []));   // drawn by a wider row's own outline instead
  const cols = occColors(now);
  // (the outlines of their own are loaded side by side: one after another they took a second while playing)
  const parts = await Promise.all(now.filter((o) => !covered.has(o.label)).map(async (o) => {
    const c = cols.get(o);
    const ks = new Set((doc?.polities || []).map((p, k) => (o.n.includes(p.n) ? k : -1)).filter((k) => k >= 0));
    let geoms = ks.size ? doc.features.filter((f) => ks.has(f.properties.k)).map((f) => f.geometry) : [];
    if (!geoms.length && o.shape) {
      try {
        geoms = o.shape.src === 'ohm' ? [(await (occShapesP ||= getJSON('occupation_shapes.json')))[o.shape.id].g]
          : o.shape.src === 'area' ? [(await getJSON(`occupations/${o.shape.id}.json`)).g]
            : [(await loadShape('dated', o.shape.f, o.shape.id)).g];
      } catch { geoms = []; }
    }
    return geoms.map((g) => ({ type: 'Feature', geometry: g, properties: { by: o.by, c, a: o.shape?.src === 'area' ? 1 : 0, l: o.label } }));
  }));
  return parts.flat();
}
function updateOccupied(dur = 0) {
  if (!mapOk) return;
  const token = ++occToken;
  occCur = occFeatures(occDate(), state.snapDoc).then((feats) => { if (token === occToken) map.setOccupied(feats, { dur }); })
    .catch((e) => console.warn(e));
}
let stageTok = 0;
/** While the years run, a year shown: the occupations of the years shown next (playing: the next two; a jump: its
 *  next map), on those years' maps as stored, are loaded into the map ahead and hidden (js/map.js stageOccupied),
 *  so that their change starts with the map's. Loaded at the change, they came in up to a second late while
 *  playing; loaded a year ahead, now and then still after the change. (A stored map has the outlines its prepared
 *  copy draws: the same objects, js/data.js.) */
function stageNextYear(y) {
  if (!mapOk || reducedMotion() || !travel.running || (travel.playing && travel.speed > 20)) return;
  const ys = (travel.playing ? [addYears(y, 1), addYears(y, 2)] : [travel.nextStop()]).filter((v) => v != null && v <= MAX_YEAR);
  if (!ys.length) return;
  const tok = ++stageTok;
  const cur = occCur;
  // the small files of the occupations' own outlines a few years on: fetched now, ready when their turn comes
  const a = ys[0] * 10000, b = addYears(ys[ys.length - 1], 3) * 10000 + 1231;
  for (const o of occupations.rows || []) if (o.shape?.src === 'area' && o.from <= b && a <= o.to) getJSON(`occupations/${o.shape.id}.json`).catch(() => {});
  (async () => {
    const lists = await Promise.all(ys.map(async (y1) => {
      const snap = snapshotFor(y1);
      const doc = !snap ? null : snap === state.snap ? state.snapDoc : await loadSnapshot(snap);
      return occFeatures(y1 * 10000 + 701, doc);
    }));
    await cur;   // (after the year shown has asked for its own occupations)
    if (tok === stageTok && travel.running) map.stageOccupied(...lists);
  })().catch(() => {});
}

let changesP = null;
const loadChanges = () => (changesP = changesP || getJSON('changes.json').then((d) => d.changes).catch(() => []));

function changeRow(c) {
  return h('li', null, h('span.ch-date', null, formatDate(c.y, c.m, c.d)), ' ', c.text,
    c.verified ? null : h('span.unver', { title: c.check || tx('Not confirmed by Wikidata') }, tx('unverified')), ' ',
    h('a.ext', { href: c.source, target: '_blank', rel: 'noopener' }, tx('source')));
}

/** "What changed this year": dated border changes (curated before 1886, the dated maps after) and map changes. */
async function changeStrip(y) {
  const items = [];
  const doc = state.snapDoc;
  const curated = (await loadChanges()).filter((c) => c.y === y);
  for (const c of curated) items.push(changeRow(c));
  if (doc?.cs && doc.changes && doc.year === y) {
    const ch = doc.changes;
    for (const n of ch.appeared) items.push(h('li', null, h('b', null, n), tx(' appears on the map')));
    for (const n of ch.gone) items.push(h('li', null, h('b', null, n), tx(' leaves the map')));
    for (const r of ch.ruler || []) items.push(h('li', null, r));
  }
  if (!items.length) return null;
  return h('section.strip', { 'aria-label': tx('What changed this year') }, h('h2', null, tx('What changed this year')), h('ul.changes-list', null, items));
}

async function loadTimeline(s) {
  try {
    const idx = await getJSON('tl/index.json');   // data/tl/: rulers and years only (tools/slim_timelines.py)
    let key = s.kind === 'modern' ? tx('iso:') + s.iso : s.name;
    if (s.kind === 'empire') {
      // an empire's rulers are those of its ruling state
      const doc = state.snapDoc;
      const core = (s.members || []).map((k) => doc.polities[k]).find((p) => p.core) || (empires.empires[s.id]?.core || []).map((n) => ({ n })).find((p) => idx[p.n]);
      key = core?.n;
    }
    const f = idx[key];
    return f ? await getJSON('tl/' + f) : null;
  } catch { return null; }
}

/** "Who held it over time": runs of maps with the same ruler, loaded on demand. */
function historyLine(name) {
  const box = h('details.ruled-hist', null, h('summary', null, tx('Who held it over time')));
  box.addEventListener('toggle', async () => {
    if (!box.open || box.dataset.done) return;
    box.dataset.done = '1';
    let d;
    try { d = await getJSON('history/ruledby.json'); } catch { box.append(h('p.empty', null, tx('This did not load.'))); return; }
    const runs = d[name] || [];
    if (!runs.length) { box.append(h('p.empty', null, tx('Nothing recorded.'))); return; }
    box.append(h('ol', null, runs.map(([a, b, r, src]) => {
      const span = a === b ? (src === 'm' ? `${formatYear(a)} map` : `${a}`) : (src === 'm' ? tx`maps of ${formatYear(a)} to ${formatYear(b)}` : tx`${a} to ${b}`);
      return h('li', null, `${span}: `, r ? tx`ruled by ${r}` : 'self-ruling');
    })));
    box.append(h('p.note', null, tx('From the border maps only: a run means the same ruler on every map in that span, not that nothing changed between maps.')));
  });
  return box;
}

// ---------------------------------------------------------------- events
async function openEvent(id, { fly, stay = false }) {
  let e = await findEvent(id);
  if (!e) {
    // maybe the panel for its year is not loaded yet
    await eventsBetween(addYears(state.year, -5), addYears(state.year, 5)).catch(() => {});
    e = await findEvent(id);
  }
  if (!e) return;
  if (e.y !== state.year && state.view !== 'sel' && !(stay && e.y <= state.year && (e.y2 || e.y) >= state.year)) {
    await goToYear(e.y, { month: e.m || 0, day: e.dd || 0, keepEvent: true });
  }
  state.prevView = state.view === 'event' ? state.prevView : state.view;
  state.view = 'event';
  state.eventId = id;
  if (mapOk) {
    map.selectEvent(id);
    if (fly && e.lo != null) map.flyTo(e.lo, e.la, 5);
  }
  expandSheet();
  writeUrl();
  renderEvent();
}

// a source kept as '@' + a revision id (tools/event_patch.py compact_src): that revision of the article srcn names
function srcUrl(e) {
  if (!e.src || e.src[0] !== '@' || !e.srcn) return e.src;
  const t = encodeURIComponent(e.srcn.replace(/ /g, '_')).replace(/[!'()*]/g, (c) => '%' + c.charCodeAt(0).toString(16).toUpperCase());
  return `https://en.wikipedia.org/w/index.php?title=${t}&oldid=${e.src.slice(1)}`;
}

async function renderEvent() {
  const e = await findEvent(state.eventId);
  if (!e) { state.view = state.sel ? 'sel' : 'year'; return render(); }
  const t = TYPES[e.t] || TYPES.other;
  const back = state.sel ? `← ${state.sel.name}` : tx`← The world in ${formatYear(state.year)}`;
  const nodes = [h('button.back', { type: 'button', onclick: closeEvent }, back),
    h('p.kicker', null, t.one), h('h1', null, e.l), h('p.lead', null, eventDate(e))];
  if (e.d) nodes.push(h('p', null, cap(e.d)));
  const facts = h('dl.facts');
  const place = placeLine(e, modernNames);
  if (place) facts.append(h('dt', null, tx('Where')), h('dd', null, place));
  if (e.pa?.length) facts.append(h('dt', null, tx('Took part')), h('dd', null, e.pa.join(', '), h('span.muted', null, tx(' (as listed by Wikidata, which does not record who fought on which side)'))));
  if (e.po) facts.append(h('dt', null, tx('Part of')), h('dd', null, e.po));
  if (e.al?.length) facts.append(h('dt', null, tx('Also called')), h('dd', null, e.al.join(', ')));
  if (e.dn) facts.append(h('dt', null, tx('Dated')), h('dd', null, `${e.dn} (approximate)`));
  if (e.lo == null) facts.append(h('dt', null, tx('On the map')), h('dd', null, e.mi ? tx('No location recorded; listed under the country of the event it belongs to') : tx('No location recorded')));
  else if (e.mi) facts.append(h('dt', null, tx('On the map')), h('dd', null, tx('Placed at the centre or capital of a country or region it names (the exact place is not recorded)')));
  else if (e.ap) facts.append(h('dt', null, tx('On the map')), h('dd', null, tx('Placed at the nearest known location')));
  nodes.push(facts);
  const links = h('p.note');
  if (e.w) links.append(h('a.ext', { href: wikiUrl(e.w), target: '_blank', rel: 'noopener' }, tx('Read on Wikipedia')), '  ');
  // a year-article sentence that was filed under an article it is not about keeps that article's id, but none of its
  // dates, link or text (tools/curated/event_overrides.json): no Wikidata link for it
  if (/^Q\d+$/.test(e.i) && !(e.wx && e.uv)) links.append(h('a.ext', { href: wikidataUrl(e.i), target: '_blank', rel: 'noopener' }, tx('Wikidata')));
  nodes.push(links);
  if (e.vt) nodes.push(h('p', null, e.vt, ' ', h('span.unver', { title: tx('Written for GeoHistory from the source linked; checked against Wikidata where it has the date') }, tx('AI-written')), ' ',
    h('a.ext', { href: e.vs, target: '_blank', rel: 'noopener' }, tx('Source'))), e.vn ? h('p.note', null, e.vn) : null);
  if (e.iv) nodes.push(h('p.note', null, stop(tx`On the map: ${e.iv}`)));
  const wuSlot = h('div.wu-slot');
  nodes.push(wuSlot);
  const blk = (await loadEventsIndex().catch(() => null))?.blocks?.find((b) => b.a <= e.y && e.y < b.b);
  writeupFor(e, blk?.f).then((w) => { if (state.eventId === e.i) wuSlot.replaceWith(writeupBlock(w)); }).catch(() => wuSlot.remove());
  if (e.src && e.ds) nodes.push(h('p.note', null, tx('From the open dataset '), h('a', { href: srcUrl(e), target: '_blank', rel: 'noopener' }, e.srcn || 'source'), ` (${e.ds}).`));
  else if (e.src) nodes.push(h('p.note', null, e.wx ? tx('Text from ') : tx('Listed in '), h('a', { href: srcUrl(e), target: '_blank', rel: 'noopener' }, e.srcn ? tx`Wikipedia's article "${e.srcn}"` : tx("Wikipedia's article for this year")),
    e.wx ? tx(' (Wikipedia contributors, CC BY-SA 4.0), shortened to one sentence') : '',
    e.uv ? tx('. Its date could not be confirmed in Wikidata (unverified).') : e.wx && !/^Q\d+$/.test(e.i) ? '.' : tx(', and its date matches Wikidata.')));
  if (e.on) nodes.push(h('p.note', null, h('span.unver', null, tx('corrected by hand')), ' ', e.on));
  if (e.dq) nodes.push(h('p.note', null, h('span.unver', null, tx('doubtful date')), tx(' Wikidata dates this outside the war it is filed under. One of the two is wrong, so treat the date as unverified.')));
  if (e.cur === 1) nodes.push(h('p.note', null, tx('From GeoHistory\'s hand-checked list of American Revolution events. Day and place are checked against the linked article.')));
  if (e.cur === 2) nodes.push(h('p.note', null, h('span.unver', null, e.uv ? tx('curated, unverified') : tx('curated')), e.uv
    ? tx(' Written for GeoHistory from general knowledge. Its date could not be confirmed in Wikidata.')
    : tx(' Written for GeoHistory; its year matches the Wikidata item of the linked article.')));
  if (e.lo != null) nodes.push(h('p', null, h('button.more', { type: 'button', onclick: () => mapOk && map.flyTo(e.lo, e.la, 6) }, tx('Show on map'))));
  nodes.push(suggestBox({ year: e.y, dateLabel: formatDate(e.y, e.m, e.dd), about: e.l, subject: { kind: 'event', id: e.i, name: e.l } }));
  setBody(nodes);
  els.body.scrollTop = 0;
}

function closeEvent() {
  state.view = state.sel ? 'sel' : 'year';
  state.eventId = null;
  if (mapOk) map.selectEvent(null);
  writeUrl();
  render();
}

// ---------------------------------------------------------------- search choices
async function chooseSearch(it) {
  if (it.k === 'p') return selectPolityByName(it.n, { fly: true });
  if (it.k === 'c') return selectPolityByName(it.alt[0], { fly: true });
  if (it.k === 'm') return selectModern(it.iso, { fly: true });
  if (it.k === 'u') return selectUS(it.id, { fly: true });
  if (it.k === 'e') {
    state.sel = null;
    state.view = 'year';
    if (mapOk) map.selectPolity(null);
    await goToYear(it.y, { keepSel: false });
    return openEvent(it.i, { fly: true });
  }
}

// ---------------------------------------------------------------- time bar
function showYearInput() {
  if (document.activeElement === els.year) return;
  els.year.value = state.month ? formatDate(state.year, state.month, state.day) : formatYear(state.year);
  els.year.removeAttribute('aria-invalid');
  fitYear();
}

// The year box grows to hold a whole date ("4 July 1776", "27 de noviembre de 1095"), up to a share of the window,
// and past that its text gets smaller; its width in the style sheet is the least it takes.
function fitYear() {   // its state is kept on itself: init() calls it before a 'let' here would be set
  const i = els.year, key = i.value + '|' + window.innerWidth;
  if (key === fitYear.key) return;
  fitYear.key = key;
  i.style.width = ''; i.style.fontSize = '';
  const cs = getComputedStyle(i), least = i.offsetWidth;
  const pad = ['paddingLeft', 'paddingRight', 'borderLeftWidth', 'borderRightWidth'].reduce((n, k) => n + parseFloat(cs[k]), 0);
  const fitCtx = (fitYear.ctx ||= document.createElement('canvas').getContext('2d'));
  fitCtx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
  // the room the row leaves it: the play buttons and the speed take what they need, the hint gives way
  const row = i.closest('.timebar-row'), tr = row.querySelector('.transport'), go = i.form.querySelector('.go');
  const gaps = parseFloat(getComputedStyle(row).columnGap) + parseFloat(getComputedStyle(i.form).columnGap);
  const kids = [...tr.children].filter((c) => c.offsetWidth), trGap = parseFloat(getComputedStyle(tr).columnGap) || 0;
  const trNeed = kids.reduce((n, c) => n + c.offsetWidth, 0) + trGap * Math.max(0, kids.length - 1);
  const room = row.clientWidth - parseFloat(getComputedStyle(row).paddingLeft) - parseFloat(getComputedStyle(row).paddingRight) -
    trNeed - go.offsetWidth - gaps - 2;
  const text = fitCtx.measureText(i.value).width + 6, most = Math.max(least, Math.min(340, Math.floor(room)));
  if (text + pad <= least) return;
  i.style.width = Math.min(most, Math.ceil(text + pad)) + 'px';
  if (text + pad > most) i.style.fontSize = Math.max(11, parseFloat(cs.fontSize) * (most - pad) / text).toFixed(1) + 'px';
}

function setHint(text, err = false) {
  els.hint.textContent = text;
  els.hint.classList.toggle('err', err);
}

function updateSlider() {
  els.slider.value = Math.round(yearToFrac(state.year) * SL);
  els.slider.setAttribute('aria-valuetext', formatYear(state.year));
}

/** The year bubble over the timeline thumb, shown while it is dragged. */
let bubbleT = null;
function showBubble(y) {
  const f = els.slider.value / SL;
  els.thumbYear.textContent = formatYear(y);
  els.thumbYear.style.left = tx`calc(${(f * 100).toFixed(3)}% + ${(8 - 16 * f).toFixed(1)}px)`;
  els.thumbYear.classList.add('on');
  clearTimeout(bubbleT);
  bubbleT = setTimeout(() => els.thumbYear.classList.remove('on'), 900);
}

/** Tick marks with year labels under the timeline. The scale is uneven (recent centuries get more room), so the
 *  interval is chosen piece by piece: the smallest round interval whose labels stay at least ~64 px apart, and
 *  minor ticks at a smaller one where they stay ~7 px apart. Redrawn when the timeline changes width. */
function drawTicks() {
  const W = els.ticks.clientWidth || 800;
  const IV = [100000, 50000, 20000, 10000, 5000, 2000, 1000, 500, 200, 100, 50, 20, 10];
  const px = (y) => yearToFrac(y) * W;
  const ticks = [];
  const labels = new Map();
  const lab = (y) => (y < 0 ? `${(-y).toLocaleString(LANG === 'es' ? 'es-ES' : 'en-GB')} ${LANG === 'es' ? 'a. C.' : 'BC'}` : y < 1000 ? (LANG === 'es' ? `${y} d. C.` : `AD ${y}`) : String(y));
  // walk the range in pieces of the scale, so each piece can have its own interval
  const pieces = [[MIN_YEAR, -10000], [-10000, -3000], [-3000, -500], [-500, 500], [500, 1000], [1000, 1500], [1500, 1800], [1800, 1900], [1900, MAX_YEAR]];
  for (const [y0, y1] of pieces) {
    const perYear = (px(y1) - px(y0)) / (y1 - y0);
    const major = [...IV].reverse().find((iv) => iv * perYear >= 64) || IV[0];
    const minor = [...IV].reverse().find((iv) => iv * perYear >= 7 && major % iv === 0) || major;
    for (let y = Math.ceil(y0 / minor) * minor; y <= y1; y += minor) {
      const yy = y === 0 ? 1 : y;
      if (y % major === 0) labels.set(yy, lab(yy));
      ticks.push([yy, y % major === 0]);
    }
  }
  // labels: left to right, each centred on its tick and at least 12 px clear of the one before (widths estimated
  // for the 12 px labels)
  const out = [];
  let last = -1e9, lastW = 0;
  const wOf = (t) => t.length * 6.8;
  for (const [y, isMajor] of ticks.sort((a, b) => a[0] - b[0])) {
    const x = px(y);
    let t = isMajor ? labels.get(y) : null;
    if (t && x - last < lastW / 2 + wOf(t) / 2 + 12) t = null;
    if (t) { last = x; lastW = wOf(t); }
    out.push(h('i' + (isMajor ? '.mj' : ''), { style: `left:${x.toFixed(1)}px` }, t ? h('b', { style: x < 30 ? 'transform:none' : x > W - 30 ? 'transform:translateX(-100%)' : null }, t) : null));
  }
  els.ticks.replaceChildren(...out);
  // the 58 px rule counts from the ticks, but a long label can still run into the next one (100,000 BC at the
  // left end is drawn rightwards from its tick): drop a label that comes within 6 px of the one kept before it
  if (els.ticks.clientWidth) {
    let end = -1e9;
    for (const b of els.ticks.querySelectorAll('b')) {
      const r = b.getBoundingClientRect();
      if (r.left < end + 6) b.remove(); else end = r.right;
    }
  }
  els.eras.replaceChildren(...ERAS.map((e) => {
    const l = px(Math.max(MIN_YEAR, e.from)), r = px(Math.min(MAX_YEAR, e.to));
    return h('span', { style: `left:${l.toFixed(1)}px;width:${(r - l).toFixed(1)}px`, title: tx`${e.label}: ${formatYear(e.from)} to ${e.to >= MAX_YEAR ? tx('today') : formatYear(e.to)} (rough dates)` },
      r - l > e.label.length * 6.5 + 10 ? e.label : '');
  }));
}

/** The next (dir 1) or previous (dir -1) year in which the drawn borders change: a stored map whose shapes
 *  differ from the shown one, or a year in which an empire gains or loses a part or changes its name. */
async function changeYearFrom(y, dir) {
  const stops = stopsBetween(y, dir > 0 ? MAX_YEAR : MIN_YEAR);
  const memb = memberChangeYears();
  const keyOf = async (yy) => {
    const sn = snapshotFor(yy);
    if (!sn) return 'none';
    if (sn.src === 'dated') {
      const yr = await getJSON(`dated/years/${sn.y}.json`);
      return tx('cs:') + yr.rows.map((r) => r[0]).join(',');
    }
    return sn.src + ':' + sn.y;
  };
  let cur = await keyOf(y);
  for (let i = 0; i < stops.length && i < 60; i++) {
    const s = stops[i];
    // backwards, a stop is the last year of the earlier map: the change itself is the year after it
    const k = await keyOf(s);
    if (k !== cur || memb.has(dir > 0 ? s : addYears(s, 1))) return s;
    cur = k;
  }
  return stops.length ? stops[Math.min(stops.length, 60) - 1] : null;
}

let memberYearsCache = null;
function memberChangeYears() {
  if (memberYearsCache) return memberYearsCache;
  const ys = new Set();
  for (const ms of Object.values(empires.rows || {})) for (const m of ms) { ys.add(m[0]); ys.add(addYears(m[1], 1)); }
  for (const e of Object.values(empires.empires || {})) for (const [a, b] of e.names || []) { if (a != null) ys.add(a); if (b != null) ys.add(addYears(b, 1)); }
  return (memberYearsCache = ys);
}

async function jumpChange(dir) {
  const base = travel?.mode === 'to' ? travel.target : state.year;
  const y = await changeYearFrom(base, dir).catch(() => null);
  if (y == null) { setHint(dir > 0 ? tx('No later border change on record.') : tx('No earlier border change on record.')); return; }
  playUI(false);
  travelTo(y);
}

function setupTimebar() {
  els.form.addEventListener('submit', (ev) => {
    ev.preventDefault();
    const r = parseYear(els.year.value);
    if (r.error) {
      els.year.setAttribute('aria-invalid', 'true');
      setHint(r.error, true);
      return;
    }
    els.year.blur();
    goToYear(r.year, { month: r.month || 0, day: r.day || 0 });
  });
  els.year.addEventListener('input', () => { els.year.removeAttribute('aria-invalid'); setHint(''); fitYear(); });
  addEventListener('resize', () => fitYear());
  els.prevCh.addEventListener('click', () => jumpChange(-1));
  els.nextCh.addEventListener('click', () => jumpChange(1));
  let pending = null;
  els.slider.addEventListener('input', () => {
    const y = fracToYear(els.slider.value / SL);
    els.year.value = formatYear(y);
    fitYear();
    els.slider.setAttribute('aria-valuetext', formatYear(y));
    showBubble(y);
    // the map runs through the years towards the thumb (in fewer, larger steps when it is far behind)
    if (travelOn()) { playUI(false); travelTo(y, { scrub: true }); return; }
    clearTimeout(pending);
    pending = setTimeout(() => goToYear(y, { fromSlider: true }), 140);
  });
  els.slider.addEventListener('keydown', (e) => {
    const k = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -10, PageUp: 10 };
    if (e.key in k) {
      e.preventDefault();
      if (e.shiftKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { jumpChange(k[e.key]); return; }
      step(k[e.key] * (e.shiftKey ? 100 : 1));
    } else if (e.key === 'Home' || e.key === 'End') {
      e.preventDefault();
      travelTo(e.key === 'Home' ? -3000 : MAX_YEAR);
    }
  });
  els.play.addEventListener('click', () => (travel?.playing ? stopPlay() : startPlay()));
  let sp = +getPref('speed2', 5);
  if (!SPEEDS.includes(sp)) sp = 5;
  els.speed.value = String(sp);
  els.speed.addEventListener('change', () => { sp = +els.speed.value; setPref('speed2', sp); if (travel) travel.speed = sp; });
  els.speed._sp = () => sp;
  new ResizeObserver(() => drawTicks()).observe(els.timeline);
  // the labels' widths change when the web font arrives
  document.fonts?.addEventListener?.('loadingdone', () => drawTicks());
}

const travelOn = () => mapOk && travel && !reducedMotion();

function setupTravel() {
  travel = new Travel({
    map,
    stopsBetween,
    docFor: async (y, prevDoc) => {
      const snap = snapshotFor(y);
      if (!snap) return { snap: null, doc: null, sig: 'none' };
      const { doc, sig } = await preparedFor(snap, y, prevDoc?._lbl || state.snapDoc?._lbl);
      return { snap, doc, sig };
    },
    keyNow: () => `${state.snapDoc?.key ?? state.snap?.y}#${state.snap ? state.sig : tx('none')}`,
    yearNow: () => state.year,
    onStep: (y, st) => {
      state.year = y; state.month = 0; state.day = 0;
      // (an unchanged map, st.same: the drawn features are the same rows, so the new document fits them)
      state.snap = st.snap; state.snapDoc = st.doc; state.sig = st.sig;
      travelShow(st.dur);
      stageNextYear(y);
    },
    onTick: (y) => { state.year = y; state.month = 0; state.day = 0; travelShow(400); stageNextYear(y); },
    onRest: (y) => { playUI(travel.playing); document.body.classList.remove('travelling'); goToYear(y, { fromTravel: true }); },
  });
  travel.speed = els.speed._sp();
}

/** A year reached while the years run: the year box, the timeline, the badge, the overlays; the panel only
 *  now and then while playing (it loads that year's events), and at the end. */
let lastPanel = 0;
function travelShow(dur = 0) {
  // while a jump runs the panel still describes the year it started from: it is dimmed until the end
  document.body.classList.toggle('travelling', travel.mode === 'to');
  showYearInput();
  if (!(travel.mode === 'to' && travel.scrub)) updateSlider();
  updateBadge();
  updateOccupied(dur || 400);
  updateUS({ dur: Math.min(dur || 400, 1500) });
  updateWar(state.year);
  updateAdvance();
  ++flagTok;
  map.setBadgesVisible(false);
  if (state.sel?.kind === 'polity') remapPolity();
  if (state.sel?.kind === 'empire') remapEmpire();
  if (travel.playing && performance.now() - lastPanel > (travel.speed <= 1 ? 900 : 2500)) {
    lastPanel = performance.now();
    ++state.token;
    render();
  }
}

// The years in which the drawn map can change: a stored border map starts, or an empire gains or loses a
// part, or is renamed (the memberships are dated by year).
let changeYearsCache = null;
function changeYears() {
  if (changeYearsCache) return changeYearsCache;
  const ys = new Set(storedYears());
  for (const ms of Object.values(empires.rows || {})) for (const m of ms) { ys.add(m[0]); ys.add(addYears(m[1], 1)); }
  for (const us of Object.values(empires.undrawn || {})) for (const u of us) { ys.add(u[1]); ys.add(addYears(u[2], 1)); }
  for (const e of Object.values(empires.empires || {})) for (const [a, b] of e.names || []) { if (a != null) ys.add(a); if (b != null) ys.add(addYears(b, 1)); }
  changeYearsCache = [...ys].filter((y) => y >= MIN_YEAR && y <= MAX_YEAR).sort((a, b) => a - b);
  return changeYearsCache;
}

/** The years passed between a (exclusive) and b (inclusive) at which the map may change, in travel order.
 *  Forwards that is each change year; backwards the year before each (where the earlier map is in force). */
function stopsBetween(a, b) {
  const all = changeYears();
  if (a === b) return [];
  if (a < b) return all.filter((y) => y > a && y <= b);
  const out = [];
  for (let i = all.length - 1; i >= 0; i--) {
    const y = all[i];
    if (y > a) continue;
    if (y <= b) break;
    const p = addYears(y, -1);
    if (p >= b && out[out.length - 1] !== p) out.push(p);
  }
  return out;
}

function travelTo(y, { scrub = false } = {}) {
  y = Math.max(MIN_YEAR, Math.min(MAX_YEAR, y));
  if (!travelOn()) return goToYear(y, { month: 0, day: 0, fromSlider: scrub });
  // markers of the year left behind would stand on the wrong map
  if (!travel.running && stopsBetween(state.year, y).length > 1) map.setEvents([]);
  travel.to(y, { scrub });
}

function step(n) {
  const base = travel?.mode === 'to' ? travel.target : state.year;
  playUI(false);
  travelTo(addYears(base, n));
}

function playUI(on) {
  els.play.setAttribute('aria-pressed', on ? 'true' : 'false');
  els.play.setAttribute('aria-label', on ? tx('Pause') : tx('Play'));
}

function startPlay() {
  if (!mapOk || !travel) return;
  if (state.year >= MAX_YEAR) return;
  playUI(true);
  lastPanel = performance.now();
  travel.play();
}

function stopPlay() {
  playUI(false);
  if (travel?.playing) travel.pause();
}

function globalKeys(e) {
  const t = e.target;
  const typing = t.closest?.('input, textarea, select, [contenteditable]');
  if (e.key === '/' && !typing) { e.preventDefault(); $('#q').focus(); return; }
  if (typing || t.closest?.('.maplibregl-canvas-container, dialog') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    if (e.shiftKey) jumpChange(e.key === 'ArrowLeft' ? -1 : 1);
    else step(e.key === 'ArrowLeft' ? -1 : 1);
  } else if (e.key === ' ' && !t.closest?.('button, a, summary')) {
    e.preventDefault();
    if (travel?.playing) stopPlay(); else startPlay();
  } else if (e.key === 'Escape' && state.view !== 'year') {
    if (state.view === 'event') closeEvent(); else clearSelection();
  }
}

// ---------------------------------------------------------------- fresh code, diagnostics
/** After a deploy, phones get the new code: every script and stylesheet URL is versioned (tools/build_assets.py),
 *  and index.html carries a build id. A tab restored from memory, or a home-screen app reopened, never asks for
 *  the page again; so when the page comes back to the front (and once after loading) the live index.html is
 *  fetched past every cache, and if its build differs the page reloads, once per build. */
function watchBuild() {
  const mine = document.querySelector('meta[name="build"]')?.content;
  if (!mine || !/^https?:$/.test(location.protocol)) return;
  let last = 0;
  const check = async () => {
    if (Date.now() - last < 60000) return;
    last = Date.now();
    try {
      const r = await fetch(new URL('./?build=' + Date.now(), location.href), { cache: 'no-store' });
      if (!r.ok) return;
      const live = (await r.text()).match(/<meta name="build" content="([0-9a-f]+)">/)?.[1];
      if (!live || live === mine) return;
      const k = 'geohistory.reloadedFor';
      try { if (sessionStorage.getItem(k) === live) return; sessionStorage.setItem(k, live); } catch { return; }
      if (travel?.running) return;
      location.reload();
    } catch { /* offline: keep what we have */ }
  };
  setTimeout(check, 3000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
  window.addEventListener('pageshow', (e) => { if (e.persisted) { last = 0; check(); } });
}

/** ?debug=1: a small box with what the owner can screenshot if the flags do not show on a device. */
function showDiag() {
  const box = h('pre.diag', { 'aria-hidden': 'true' });
  document.body.append(box);
  const build = document.querySelector('meta[name="build"]')?.content || 'dev';
  const tick = () => {
    const d = mapOk ? map.fillDiag() : null;
    box.textContent = d ? [tx`build ${build} · data ${DATA_VERSION}`, tx`fill ${d.mode} via ${d.impl}${d.why ? ' (' + d.why + ')' : ''} · shown ${d.on ? tx('yes') : tx('no')}`,
      `GPU ${d.renderer}`, `max texture ${d.maxTex} · canvas cap ${d.cap} · dpr ${d.dpr}`, `${d.canvases} canvases, ${d.canvasMB} MB: ${d.sizes}`, `check ${d.check || '-'}`].join('\n')
      : tx`build ${build} · no WebGL map`;
  };
  tick();
  setInterval(tick, 1500);
}

// ---------------------------------------------------------------- panel, tools, url
// On phones the panel is a bottom sheet with three heights: 'collapsed' (the handle and a one-line title, so the
// map has nearly the whole screen), 'half' and 'full'. Drag the bar (or pull the panel down from the top of its
// text) to resize it; a quick swipe down collapses it, up goes one step; a tap on the bar switches between collapsed and half; the
// chevron button steps collapsed -> half -> full -> collapsed. The last height chosen is kept (full comes back as
// half). It starts collapsed.
function isPhone() { return window.innerWidth < 900; }
function setupPanel() {
  const SHEET = ['collapsed', 'half', 'full'];
  const bar = $('#sheetBar'), chev = $('#sheetChev'), title = $('#sheetTitle');
  // narrow screens: the play speeds in short (the select then fits the one row of controls)
  if (window.innerWidth < 600) for (const o of els.speed.options) o.textContent = tx`${o.value} yrs/s`;
  const saved = getPref('sheet', 'collapsed');
  setSheet(saved === 'half' || saved === 'full' ? 'half' : 'collapsed');
  // the one-line title: the panel's own heading
  const syncTitle = () => { const t = els.body.querySelector('h1')?.textContent?.trim(); if (t && title.textContent !== t) title.textContent = t; };
  new MutationObserver(syncTitle).observe(els.body, { childList: true, subtree: true, characterData: true });

  let drag = null, justDragged = false;
  const snapH = () => {
    const avail = els.panel.getBoundingClientRect().bottom - (document.querySelector('.top')?.getBoundingClientRect().bottom || 56) - 8;
    return { collapsed: bar.offsetHeight, half: Math.min(avail, Math.round(window.innerHeight * 0.46)), full: avail };
  };
  const start = (y, id, t) => {
    drag = { y0: y, h0: els.panel.offsetHeight, id, moved: false, snaps: snapH(), pts: [[t, y]] };
  };
  // the speed at release: over the last 100 ms of the gesture, from the events' own times (not when they were run)
  const speed = (d) => {
    const [t1, y1] = d.pts[d.pts.length - 1];
    const p0 = d.pts.find(([t]) => t >= t1 - 100) || d.pts[0];
    return t1 > p0[0] ? (y1 - p0[1]) / (t1 - p0[0]) : 0;
  };
  const move = (y, t) => {
    if (!drag) return false;
    const dy = y - drag.y0;
    if (!drag.moved && Math.abs(dy) < 6) return false;
    if (!drag.moved) { drag.moved = true; els.panel.classList.add('dragging'); }
    drag.pts.push([t, y]);
    if (drag.pts.length > 30) drag.pts.shift();
    const hgt = Math.max(drag.snaps.collapsed, Math.min(drag.snaps.full, drag.h0 - dy));
    els.panel.style.height = hgt + 'px';
    return true;
  };
  // a tap (touch or pen) on the handle or the chevron acts on pointerup: when the page is busy (a map being
  // prepared), the browser can drop the click that would follow. The click that does come is the tap's own and is
  // left alone however late it comes: the page can be busy for most of a second between the two, and a click let
  // through after 700 ms closed the sheet its tap had just opened. The tap's mark goes with its click, or with the
  // next press (a tap's click comes before the next press), and is no good after 3 s (so a dropped click's mark
  // cannot take a later press of a key)
  let tapped = null;
  const tap = (target) => {
    const el = target?.closest?.('#sheetChev, #sheetHandle');
    if (el === chev) setSheet(SHEET[(SHEET.indexOf(els.panel.dataset.size) + 1) % SHEET.length], true);
    else if (el === els.handle) setSheet(els.panel.dataset.size === 'collapsed' ? 'half' : 'collapsed', true);
    else return;
    tapped = { el, at: performance.now() };
  };
  const tapsClick = (el) => { const t = tapped; tapped = null; return t?.el === el && performance.now() - t.at < 3000; };
  const end = (e) => {
    if (!drag) return;
    const d = drag;
    drag = null;
    if (!d.moved) { if (e?.type === 'pointerup' && e.pointerType !== 'mouse') tap(e.target); return; }
    d.v = speed(d);   // px per ms, + is downwards
    justDragged = true;
    setTimeout(() => { justDragged = false; }, 0);
    const hgt = els.panel.offsetHeight;
    els.panel.classList.remove('dragging');
    els.panel.style.height = '';
    let size;
    const cur = SHEET.reduce((best, k) => (Math.abs(d.snaps[k] - hgt) < Math.abs(d.snaps[best] - hgt) ? k : best), 'collapsed');
    if (Math.abs(d.v) > 0.45) {
      // a swipe: down collapses the sheet; up goes one step (all the way when it was long)
      const from = SHEET.reduce((best, k) => (Math.abs(d.snaps[k] - d.h0) < Math.abs(d.snaps[best] - d.h0) ? k : best), 'collapsed');
      if (d.v > 0) size = 'collapsed';
      else size = hgt > (d.snaps.half + d.snaps.full) / 2 ? 'full' : SHEET[Math.min(2, SHEET.indexOf(from) + 1)];
    } else size = cur;
    setSheet(size, true);
  };
  // the bar: pointer events (mouse, pen and touch), with touch-action: none so the page never scrolls instead
  bar.addEventListener('pointerdown', (e) => {
    tapped = null;
    if (!isPhone() || (e.pointerType === 'mouse' && e.button !== 0)) return;
    start(e.clientY, e.pointerId, e.timeStamp);
  });
  // the pointer is captured only once it moves: a plain tap stays a click on the button under it
  bar.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const was = drag.moved;
    if (move(e.clientY, e.timeStamp) && !was) { try { bar.setPointerCapture(e.pointerId); } catch { /* not capturable */ } }
  });
  bar.addEventListener('pointerup', end);
  bar.addEventListener('pointercancel', end);
  // the text: pulled down from its top, the sheet follows (a swipe down collapses it); otherwise it scrolls
  let pull = null;
  els.body.addEventListener('touchstart', (e) => {
    pull = isPhone() && e.touches.length === 1 && els.body.scrollTop <= 0 ? { y: e.touches[0].clientY, t: e.timeStamp, on: false } : null;
  }, { passive: true });
  els.body.addEventListener('touchmove', (e) => {
    if (!pull) return;
    const y = e.touches[0].clientY;
    if (!pull.on) {
      if (y - pull.y > 8 && els.body.scrollTop <= 0) { pull.on = true; start(pull.y, 'touch', pull.t); } else if (y < pull.y - 4) { pull = null; return; } else return;
    }
    if (e.cancelable) e.preventDefault();
    move(y, e.timeStamp);
  }, { passive: false });
  const pullEnd = () => { if (pull?.on) end(); pull = null; };
  els.body.addEventListener('touchend', pullEnd);
  els.body.addEventListener('touchcancel', pullEnd);

  els.handle.addEventListener('click', () => {
    if (tapsClick(els.handle) || justDragged) return;
    setSheet(els.panel.dataset.size === 'collapsed' ? 'half' : 'collapsed', true);
  });
  chev.addEventListener('click', () => {
    if (tapsClick(chev)) return;
    const next = SHEET[(SHEET.indexOf(els.panel.dataset.size) + 1) % SHEET.length];
    setSheet(next, true);
  });
  new ResizeObserver(() => { if (!els.panel.classList.contains('dragging')) applyPadding(); }).observe(els.panel);
  window.addEventListener('resize', applyPadding);
}

/** `byUser`: chosen by the reader (remembered), not opened by the app. */
function setSheet(size, byUser = false) {
  const SHEET = ['collapsed', 'half', 'full'];
  if (!SHEET.includes(size)) size = 'collapsed';
  els.panel.dataset.size = size;
  els.handle.setAttribute('aria-expanded', size === 'collapsed' ? 'false' : 'true');
  // (the accessible name is the title shown on the handle and this hidden text)
  const act = $('#sheetAct');
  if (act) act.textContent = size === 'collapsed' ? tx(', show the panel') : tx(', hide the panel');
  const chev = $('#sheetChev');
  chev.setAttribute('aria-label', { collapsed: tx('Show more of the panel'), half: tx('Show the whole panel'), full: tx('Hide the panel') }[size]);
  chev.dataset.dir = size === 'full' ? 'down' : 'up';
  if (byUser) setPref('sheet', size);
}

function expandSheet() {
  if (isPhone() && els.panel.dataset.size === 'collapsed') setSheet('half');
}

/** How far the open map key reaches over the map's left side on a wide screen (0 when it is closed): a selection
 *  is framed beside it, not under it (js/map.js fitBBox). */
function keyInset() {
  if (window.innerWidth < 900 || !els.key || $('#keyBody')?.hidden !== false) return 0;
  return Math.max(0, Math.round(els.key.getBoundingClientRect().right) - 20);
}

function applyPadding() {
  if (!mapOk || window.NOPAD) return;
  const w = window.innerWidth;
  if (w >= 900) map.setPadding({ top: 40, bottom: 20, left: 20, right: els.panel.offsetWidth + 24 });
  else map.setPadding({ top: 40, bottom: Math.min(els.panel.offsetHeight, window.innerHeight * 0.5), left: 0, right: 0 });
  map.fitMinZoom(w >= 900 ? w - els.panel.offsetWidth - 28 : w);
}

function setupTools() {
  const setProjLabel = () => {
    els.proj.textContent = state.projection === 'globe' ? tx('Globe') : tx('Flat');
    els.proj.setAttribute('aria-label', state.projection === 'globe' ? tx('Globe view. Switch to flat map') : tx('Flat map. Switch to globe'));
  };
  setProjLabel();
  els.proj.addEventListener('click', () => {
    state.projection = state.projection === 'globe' ? 'mercator' : 'globe';
    setPref('projection', state.projection);
    setProjLabel();
    if (mapOk) map.setProjection(state.projection);
    writeUrl();
  });
  els.modernBtn.addEventListener('click', () => toggleModern(!state.modern));
  els.sourcesBtn.addEventListener('click', openSources);
  // the site's menu: it closes on a click outside it, on Escape and when one of its entries is used
  const menu = $('#siteMenu');
  $('#menuSources').addEventListener('click', () => { menu.open = false; openSources(); });
  document.addEventListener('pointerdown', (e) => { if (menu.open && !menu.contains(e.target)) menu.open = false; });
  menu.addEventListener('keydown', (e) => { if (e.key === 'Escape' && menu.open) { e.stopPropagation(); menu.open = false; menu.firstElementChild.focus(); } });
  // the other language's map opens at the same year, place and filters
  for (const link of [$('#langLink'), $('#menuLang')]) {
    link.addEventListener('click', () => { link.href = link.getAttribute('href').split('?')[0] + location.search + location.hash; });
  }
  els.sources.addEventListener('click', (e) => { if (e.target === els.sources || e.target.closest('[data-close]')) els.sources.close(); });
  els.badge.addEventListener('click', () => {
    const open = els.badgeInfo.hidden;
    if (open) els.badgeInfo.replaceChildren(...badgeText());
    els.badgeInfo.hidden = !open;
    els.badge.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  // modern country names for event place lines (small, from the search file)
  getJSON('modern_names.json').then((d) => {
    for (const m of d) modernNames[m[1]] = m[0];
  }).catch(() => {});
}

async function toggleModern(on) {
  state.modern = on;
  els.modernBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
  if (on && !modernFC) {
    try { modernFC = await loadModern(); } catch { return; }
  }
  if (mapOk) map.setModern(modernFC, on);
  writeUrl();
}

async function openSources() {
  const body = els.sourcesBody;
  if (!body.dataset.filled) {
    body.replaceChildren(h('p', null, tx('Loading…')));
    let meta = null, audit = null, wu = null;
    try { meta = await loadMeta(); } catch { /* still show the text */ }
    try { audit = await getJSON('audit.json'); } catch { /* optional */ }
    try { wu = await getJSON('writeups/count.json'); } catch { /* optional */ }
    try { await loadFlags(); } catch { /* optional */ }
    body.replaceChildren(...sourcesContent(meta, audit, wu));
    body.dataset.filled = '1';
  }
  els.sources.showModal();
}

function sourcesContent(meta, audit, wu) {
  const n = (x) => (x == null ? '?' : Number(x).toLocaleString(LANG === 'es' ? 'es-ES' : 'en-GB'));
  const c = meta?.counts || {};
  const fs = flagStats(), early = fs?.coverage?.['-3400-1599'];
  return [
    h('p', null, tx('GeoHistory is a way to explore the past, not an authority on it. Please check anything important against a good history book or the linked articles.')),
    h('h3', null, tx('Borders')),
    h('p', null, tx`From 1886 to 2019 the map follows a dated table written for GeoHistory (who held which land, and from which day), with outlines from Natural Earth and, for borders that no longer exist, from Cliopatria; later years show its last map, of 1 July 2019. From 3400 BC to 1885 it uses Cliopatria, which gives each state a shape for a range of years: every year has a map, but it is approximate (a state is redrawn every few years, in antiquity every few decades), and peoples without a state, and states Cliopatria does not have, are filled in from an older sketch map (historical-basemaps, ${n(c.snapshots)} world snapshots). Before 3400 BC only those snapshots exist, from ${formatYear(meta?.borders?.first ?? MIN_YEAR)} on: you see the nearest earlier one, and the badge on the map says which. Borders before about 1500 are rough sketches; many places had no fixed borders.`),
    h('p', null, tx('Every state is cut to one coastline (Natural Earth, 1:10 million), drawn above the borders, so coasts are sharper than the border sources themselves; inland borders are as detailed as the sources, which generalise them to a few kilometres.')),
    h('h3', null, tx('Colours, lines and flags')),
    h('p', null, tx('Each state is one solid colour, taken from the flag of the country that holds most of its land today (the Russian Empire and the Soviet Union take the colours of Russia\'s flag); neighbours never share a colour. Every border is the same white line, whatever lies beyond it.')),
    h('p', null, tx`The large flag under a name is the state's own flag in the year shown: the flag image Wikidata gives for it with its start and end dates, the image itself from Wikimedia Commons (each panel names its licence and author)${fs ? `. ${n(fs.states)} states have a dated flag (${n(fs.flags)} images)` : ''}${early ? `; before 1600 only ${n(early[0])} of the ${n(early[1])} states drawn have one, because most had no national flag` : ''}. A state with no recorded flag shows none. The small flag after a name is the country most of that land is in today (Natural Earth's countries; for a part of an empire, the country its own land is in).`),
    h('h3', null, tx('The arrows and the moving border')),
    h('p', null, tx('When a state takes land from another, the map draws an arrow from the taker\'s land and moves the border across the land taken, and from three years before the change it already shows the arrow and the first part of that land in the taker\'s colour. This is an animation between two border maps, to make the change easy to follow: it does not show where a front or a frontier actually stood in those years. On the map the land changes hands on the date of the border map that shows it: the day of the change from 1886 on, a year that can be a few years off for Cliopatria.')),
    h('h3', null, tx('Empires, occupations, before and after')),
    h('p', null, tx`At world zoom an empire is drawn as one power and splits into its parts when you zoom in. A part belongs to an empire only in the years a source says so: the border sources themselves (Cliopatria's member-of field, the dated table) and a dated list written for GeoHistory${meta?.empires ? tx` (${n(meta.empires.memberships)} memberships, ${n(meta.empires.verified)} confirmed by Wikidata)` : ''}. Parts that the sources do not draw (New Spain, the Soviet republics) are listed in the empire's panel, never drawn.`),
    h('p', null, tx('Wartime occupations are not in the border sources. An occupied country keeps its own colour, made faint, under diagonal lines in the occupier\'s colour (the year panel shows which colour is which occupier). The list of occupations is written for GeoHistory; most entries are whole countries, and each says so where only a part was occupied. Where only a part of a country was occupied (the Soviet Union, China, France in both world wars, Russia in 1915 to 1918) the part is Cliopatria\'s outline of what the occupier held in that calendar year, cut to the country; Manchukuo is OpenHistoricalMap\'s outline. Cliopatria has one outline per year and does not say which day it stands for, so a front line is approximate. Russia\'s annexation of Crimea in March 2014 is shown the same way: most states do not recognise it, so the map keeps Ukraine\'s border and hatches the peninsula in Russia\'s colour.')),
    h('p', null, tx('"Before" and "After" in a territory panel go one step only: what Wikidata lists as replaced and replacing, and who held the same land on the map just before and just after. "Today this is" is measured by overlap with today\'s borders and is approximate.')),
    h('h3', null, tx('Events come from Wikidata')),
    h('p', null, tx`${n(c.events)} events, most of them from Wikidata's free database, ranked by how many Wikipedia language editions cover them. Entries made from a city, a state or a person rather than from an event of their own ("X founded", "X becomes king") count for less, periods that run for decades count for less in their first year, and the curated landmark events of each period and the defining event of ${n(c.headlines || 0)} famous years are listed first. Dates, places and descriptions can be wrong or missing, and coverage is much thinner for Africa, Asia and the distant past than for Europe and North America. ${meta?.consistency?.handCorrections ? tx`${n(meta.consistency.handCorrections)} events whose date, name or place was plainly wrong (a battle of 1811 dated 2000, a 2022 offensive dated 2020) were corrected by hand, each from a cited source and marked "corrected by hand". ` : ''}${meta?.consistency?.leftOutByHand ? tx`${n(meta.consistency.leftOutByHand)} births and deaths of antiquity dated only by a round century year (a birth "in 300" of a king who died in 272) were left out. ` : ''}${n(c.placedInModernCountry || 0)} of them could be placed in one of today's countries.`),
    h('p', null, tx`English Wikipedia's year articles add ${n(c.yearArticleEvents || 0)} more whose linked article Wikidata dates to the same year, and ${n(c.yearArticleUnverified || 0)} further entries that are shown as "unverified": complete sentences from the year's own article whose date nothing else confirms (sport and entertainment are left out). For both kinds the one-sentence description is Wikipedia's text, shortened, © Wikipedia contributors, CC BY-SA 4.0; each such event links to the year article it comes from. Archaeological cultures and periods are listed with approximate dates.`),
    h('h3', null, tx('State context and event write-ups')),
    h('p', null, tx('A click on a state adds, where known, its population (HYDE 3.2.1 grids summed over the map\'s own outline, and the Maddison Project 2023 where a state is close to one of today\'s countries; always shown as estimates with their range and source), its government, religion, parties and leaders (Wikidata, with dated hand entries), and the movements and discoveries of its time.')),
    h('p', null, tx`An event opens with a write-up. ${wu?.t1 ? tx`${n(wu.t1)} are` : tx('Some are')} written for GeoHistory from two or more fetched sources each: they are AI-written and marked so, list their sources and the points where the sources disagree, and in every batch a share of the claims is checked again against a source not used for writing. The others quote the opening of the event's English Wikipedia article (CC BY-SA 4.0, from the dump of 22 November 2026), and are marked "From Wikipedia".`),
    h('h3', null, tx('Spot checks of famous years')),
    h('p', null, tx('The maps of 1500, 1815, 1914 and 1945 were read against general histories. 1914 and 1945 show the recognised borders on 1 July, with Outer Mongolia in China until 1921. 1500 and 1815 come from Cliopatria and are right in outline, with known slips, each marked with a "map note" in the panel of the state concerned: the Kazakh Khanate drawn over Samarkand before 1502, the German Confederation drawn as one state over most of its members (Prussia among them), and one Republic of Haiti drawn over the whole west of Hispaniola from 1807 to 1820.')),
    h('h3', null, tx('Era and region pages')),
    h('p', null, [tx('The pages under '), h('a', { href: 'pages/index.html' }, tx('Eras and regions')), tx(' are made from the same data by a script (tools/build_pages.cjs): the map of that year and region, the largest states drawn there with their flags and descriptions, that year\'s events, and the summary of the decade or century. The English pages open with a comment written for each page with the help of an AI model.')]),
    h('h3', null, tx('Curated text')),
    h('p', null, tx`Decade summaries from 1500, short descriptions of major states and ${n(c.curated)} events for major periods were written for GeoHistory. Each is checked against Wikidata by its year and tagged "curated", or "curated, unverified" when Wikidata has no matching date.`),
    h('p', null, tx`Rulers come from Wikidata's "position held" statements. Where Wikidata files an office under something other than the state on the map (Roman emperors under "Ancient Rome", popes under the Catholic Church), a hand-made table attaches them to the map's territories (${n(c.rulerTermsAttached || 0)} terms). ${n(c.curatedRulerTerms || 0)} more terms for major states (the Chinese dynasties, the caliphates, the Tokugawa shoguns and others) were written for GeoHistory and are tagged "curated" when Wikidata confirms both years, otherwise "curated, unverified". An end year shown with "c." is the year the next holder took office.`),
    h('h3', null, tx('Accuracy check')),
    h('p', null, audit ? tx`On ${audit.date} the data was checked against ${audit.facts} well-known facts (dates of events, reigns, who held a city in a given year): ${audit.passed} passed (${Math.round(audit.rate * 100)}%). Entries marked "unverified" or "curated" were written by hand or could not be confirmed in Wikidata.` : tx('The accuracy check has not been run for this build.')),
    h('h3', null, tx('Sources')),
    h('ul', null,
      h('li', null, h('a', { href: 'https://github.com/aourednik/historical-basemaps', target: '_blank', rel: 'noopener' }, tx('historical-basemaps')), tx(' by André Ourednik and contributors: world borders by year (GPL-3.0).')),
      h('li', null, h('a', { href: 'https://publications.newberry.org/ahcb/', target: '_blank', rel: 'noopener' }, tx('Atlas of Historical County Boundaries')), tx(', Newberry Library: US state and territory borders since 1783.')),
      h('li', null, h('a', { href: 'https://github.com/Seshat-Global-History-Databank/cliopatria', target: '_blank', rel: 'noopener' }, tx('Cliopatria')), tx(' (Seshat Global History Databank): state shapes from 3400 BC to 1885, and later borders that no longer exist (CC BY 4.0; adapted: simplified, cut, and joined with Natural Earth\'s).')),
      h('li', null, h('a', { href: 'https://www.naturalearthdata.com/', target: '_blank', rel: 'noopener' }, tx('Natural Earth')), tx(': coastlines, today\'s countries and provinces, and with them most borders from 1886 on (public domain).')),
      h('li', null, h('a', { href: 'https://www.wikidata.org/', target: '_blank', rel: 'noopener' }, tx('Wikidata')), tx(': events and descriptions (CC0). Links go to Wikipedia.')),
      h('li', null, h('a', { href: 'https://commons.wikimedia.org/', target: '_blank', rel: 'noopener' }, tx('Wikimedia Commons')), tx(': the flag images (public domain or free licences; each flag\'s panel names its own).')),
      h('li', null, h('a', { href: 'https://doi.org/10.17026/DANS-25G-GEZ3', target: '_blank', rel: 'noopener' }, tx('HYDE 3.2.1')), tx(' (Klein Goldewijk et al., 2017): population grids, and the '), h('a', { href: 'https://doi.org/10.34894/INZBF2', target: '_blank', rel: 'noopener' }, tx('Maddison Project Database 2023')), tx(' (CC BY 4.0): population by country.')),
      h('li', null, h('a', { href: 'https://www.openhistoricalmap.org/', target: '_blank', rel: 'noopener' }, 'OpenHistoricalMap'), tx(' (CC0): a few dated outlines the other sources lack.')),
      h('li', null, h('a', { href: 'https://en.wikipedia.org/wiki/List_of_years', target: '_blank', rel: 'noopener' }, tx('English Wikipedia year articles')), tx(': one-sentence descriptions of events, © Wikipedia contributors, '), h('a', { href: 'https://creativecommons.org/licenses/by-sa/4.0/', target: '_blank', rel: 'noopener' }, tx('CC BY-SA 4.0')), '. The sentences are shortened and stripped of links; the same licence applies to them here. Also the dated lines of its "Timeline of" city and country articles and "YEAR in COUNTRY" articles, and the dates its articles\' infoboxes give for places, groups, records and events, with each article\'s first sentence, and for people\'s births and deaths and where they were, with each article\'s short description, some read from the ', h('a', { href: 'https://dumps.wikimedia.org/enwiki/20261201/', target: '_blank', rel: 'noopener' }, tx('dump of 1 December 2026')), tx(', each linking the revision it was read from.')),
      h('li', null, tx('Earlier history: earthquakes, tsunamis and volcanic eruptions since antiquity from the '), h('a', { href: 'https://www.ngdc.noaa.gov/hazard/hazards.shtml', target: '_blank', rel: 'noopener' }, tx('NCEI/WDS Global Historical Hazards databases')), tx(' of NOAA (public domain), European earthquakes of 1000 to 1899 from '), h('a', { href: 'https://doi.org/10.13127/epica.1.1', target: '_blank', rel: 'noopener' }, 'EPICA'), tx(', the European PreInstrumental earthquake CAtalogue (Rovida and Antonucci, INGV, 2021; CC BY 4.0), earthquakes of antiquity and of the medieval Mediterranean from '), h('a', { href: 'https://doi.org/10.6092/ingv.it-cfti5', target: '_blank', rel: 'noopener' }, tx('CFTI5Med')), tx(' (Guidoboni and others, INGV, 2018; CC BY 4.0), Roman inscriptions dated to a year from the '), h('a', { href: 'https://edh.ub.uni-heidelberg.de/', target: '_blank', rel: 'noopener' }, tx('Epigraphic Database Heidelberg')), tx(' (CC BY-SA 4.0), witchcraft accusations in Scotland of 1563 to 1736 from the '), h('a', { href: 'https://witches.is.ed.ac.uk/', target: '_blank', rel: 'noopener' }, tx('Survey of Scottish Witchcraft')), tx(' (Goodare, Martin, Miller and Yeoman, University of Edinburgh, 2003) as the University put it on Wikidata (CC0), famines, epidemics, locusts and great floods and droughts in China of 1368 to 1911 from the '), h('a', { href: 'https://www.ncei.noaa.gov/access/paleo-search/study/23410', target: '_blank', rel: 'noopener' }, tx('REACHES Chinese Historical Climate Database')), tx(' (Wang and others, Scientific Data, 2018; kept by NOAA\'s World Data Service for Paleoclimatology), events of 722 to 481 BC from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E6%98%A5%E7%A7%8B%E7%B6%93', target: '_blank', rel: 'noopener' }, tx('Spring and Autumn Annals')), tx(' (Chunqiu) as Wikisource gives its text (public domain), rulers and events of 841 to 207 BC from the year tables of the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%8F%B2%E8%A8%98_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)/%E5%8D%B7015', target: '_blank', rel: 'noopener' }, tx('Shiji')), tx(' (likewise from Wikisource), events of AD 300 to 935 in Korea from the annals of the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E4%B8%89%E5%9C%8B%E5%8F%B2%E8%A8%98', target: '_blank', rel: 'noopener' }, tx('Samguk sagi')), tx(' and of 918 to 1392 from the annals and the treatise of the Five Elements of the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E9%AB%98%E9%BA%97%E5%8F%B2', target: '_blank', rel: 'noopener' }, tx('Goryeo-sa')), tx(' (likewise, with the Korean readings of the '), h('a', { href: 'https://www.unicode.org/license.txt', target: '_blank', rel: 'noopener' }, tx('Unicode Han Database')), tx('), disasters and events of 697 to 887 in Japan from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%85%AD%E5%9C%8B%E5%8F%B2', target: '_blank', rel: 'noopener' }, tx('National Histories of Japan')), tx(' (likewise), disasters of 1392 to 1800 in Korea from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E6%9C%9D%E9%AE%AE%E7%8E%8B%E6%9C%9D%E5%AF%A6%E9%8C%84', target: '_blank', rel: 'noopener' }, tx('Veritable Records of the Joseon Dynasty')), tx(' (likewise), disasters of 978 to 1785 in Vietnam from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%A4%A7%E8%B6%8A%E5%8F%B2%E8%A8%98%E5%85%A8%E6%9B%B8', target: '_blank', rel: 'noopener' }, tx('Complete Annals of Đại Việt')), tx(' (likewise), events of 1558 to 1820 in central and southern Vietnam from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%A4%A7%E5%8D%97%E5%AF%94%E9%8C%84', target: '_blank', rel: 'noopener' }, tx('Đại Nam thực lục')), tx(' (likewise), events of 1259 to 1874 in the Ryukyu Islands from the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E7%90%83%E9%99%BD%E8%A8%98%E4%BA%8B', target: '_blank', rel: 'noopener' }, tx('Kyūyō')), tx(' (likewise), events of 458 to 1541 in Ireland and western Scotland from the '), h('a', { href: 'https://archive.org/details/annalauladhannal01royauoft', target: '_blank', rel: 'noopener' }, tx('Annals of Ulster')), tx(' (translated by W. M. Hennessy and B. Mac Carthy, 1887 to 1895, public domain), events of 1413 to 1840 in Ethiopia from the '), h('a', { href: 'https://archive.org/details/in.ernet.dli.2015.317244', target: '_blank', rel: 'noopener' }, tx('short chronicle of its kings')), tx(' (translated by R. Basset, 1881, public domain), the '), h('a', { href: 'https://archive.org/details/in.ernet.dli.2015.533701', target: '_blank', rel: 'noopener' }, tx('chronicle of Fasilides')), tx(' (translated by J. Perruchon, 1898, public domain), James Bruce’s '), h('a', { href: 'https://archive.org/details/b22012254_0004', target: '_blank', rel: 'noopener' }, tx('Travels')), tx(' (1804, public domain), the '), h('a', { href: 'https://archive.org/details/royalchronicleof00welduoft', target: '_blank', rel: 'noopener' }, tx('royal chronicle of 1769 to 1840')), tx(' (translated by H. Weld Blundell, 1922, public domain) and two Portuguese eyewitnesses, '), h('a', { href: 'https://archive.org/details/narrativeofportu00alvarich', target: '_blank', rel: 'noopener' }, tx('Francisco Álvares')), tx(' (translated by Lord Stanley of Alderley, 1881, public domain) and '), h('a', { href: 'https://archive.org/details/portugueseexpedi00whitrich', target: '_blank', rel: 'noopener' }, tx('Miguel de Castanhoso')), tx(' (translated by R. S. Whiteway, 1902, public domain), events of 1010 to 1656 at Timbuktu and in Songhay from the '), h('a', { href: 'https://archive.org/details/tarikhessoudanpa00sadauoft', target: '_blank', rel: 'noopener' }, tx('Tarikh es-Sudan')), tx(' (translated by O. Houdas, 1900, public domain), events of 1261 to 1612 in Mexico from the '), h('a', { href: 'https://archive.org/details/bibliothquelin12adamuoft', target: '_blank', rel: 'noopener' }, tx('annals of Chimalpahin')), tx(' (translated by R. Siméon, 1889, public domain), events of about 1450 to 1560 in Guatemala from the '), h('a', { href: 'https://archive.org/details/annalsofcakchiqu00darich', target: '_blank', rel: 'noopener' }, tx('Annals of the Cakchiquels')), tx(' (translated by D. G. Brinton, 1885, public domain), events of 1015 to 1471 in Novgorod and its neighbours from the '), h('a', { href: 'https://archive.org/details/chronicleofnovgo00michrich', target: '_blank', rel: 'noopener' }, tx('Chronicle of Novgorod')), tx(' (translated by R. Michell and N. Forbes, 1914, public domain), events of 1324 to 1754 in Siam and its neighbours from the '), h('a', { href: 'https://archive.org/details/in.ernet.dli.2015.530664', target: '_blank', rel: 'noopener' }, tx('annals of Ayutthaya')), tx(' (translated by O. Frankfurter, 1909) and the '), h('a', { href: 'https://archive.org/details/in.ernet.dli.2015.530665', target: '_blank', rel: 'noopener' }, tx('chronicle of the Burmese kings')), tx(' (retold by Nai Thien, 1908 and 1911, both public domain), events of 1304 to 1785 in Indonesia and its neighbours from '), h('a', { href: 'https://archive.org/details/b29350839_0002', target: '_blank', rel: 'noopener' }, tx('J. Crawfurd\'s chronological table')), tx(' (1820, public domain), events of 1482 to 1764 in Kongo and Angola from '), h('a', { href: 'https://archive.org/details/strangeadventure00battrich', target: '_blank', rel: 'noopener' }, tx('Andrew Battell and E. G. Ravenstein')), tx(' (1901, public domain), events of 1526 to 1777 in the Pacific from '), h('a', { href: 'https://archive.org/details/chronologicalhis001burn', target: '_blank', rel: 'noopener' }, tx('J. Burney\'s Chronological History of the Voyages in the South Sea')), tx(' (1803 to 1817) and the '), h('a', { href: 'https://archive.org/details/discoverysolomo01thomgoog', target: '_blank', rel: 'noopener' }, tx('Hakluyt Society\'s volumes')), tx(' on the Solomon Islands, Quirós, Easter Island and Tahiti (1901 to 1915, all public domain), events of 1764 to 1780 from the voyages of Byron, Wallis, Carteret, Bougainville and Cook in '), h('a', { href: 'https://archive.org/details/captaincooksjour08106gut', target: '_blank', rel: 'noopener' }, tx('Cook\'s Journal')), tx(' (1893), '), h('a', { href: 'https://archive.org/details/avoyagetowardsth15777gut', target: '_blank', rel: 'noopener' }, 'A Voyage towards the South Pole'), tx(' (1777) and '), h('a', { href: 'https://archive.org/details/ageneralhistorya16471gut', target: '_blank', rel: 'noopener' }, tx('R. Kerr\'s Collection of Voyages')), tx(' (1814 to 1816, all public domain), events of 1419 to 1712 from the European voyages to Africa, Arabia, India and Japan in '), h('a', { href: 'https://archive.org/details/ageneralhistorya10803gut', target: '_blank', rel: 'noopener' }, tx('the same collection')), tx(' (1811 to 1813) and the '), h('a', { href: 'https://archive.org/details/ajournalofthefir46440gut', target: '_blank', rel: 'noopener' }, tx('Journal of the First Voyage of Vasco da Gama')), tx(' (translated by E. G. Ravenstein, 1898, both public domain), events of 1291 to 1721 in West Africa and on the Atlantic islands from '), h('a', { href: 'https://archive.org/details/thechronicleofth35738gut', target: '_blank', rel: 'noopener' }, tx('Zurara\'s Chronicle of the Discovery and Conquest of Guinea')), tx(' (translated by C. R. Beazley and E. Prestage, 1896 and 1899, public domain), events of 1530 to 1668 in the Guianas from '), h('a', { href: 'https://archive.org/details/chronologicalhi00wattgoog', target: '_blank', rel: 'noopener' }, tx('J. Rodway and T. Watt\'s Chronological History of Guiana')), tx(' (1888, public domain), events of 1610 to 1800 in the West Indies from '), h('a', { href: 'https://archive.org/details/chronologicalhis02sout', target: '_blank', rel: 'noopener' }, tx('T. Southey\'s Chronological History of the West Indies')), tx(' (1827, public domain), events of 630 to 1857 in Oman, the Gulf and Zanzibar from Salil ibn Razik\'s '), h('a', { href: 'https://archive.org/details/historyofimmss44ibnr', target: '_blank', rel: 'noopener' }, tx('History of the Imâms and Seyyids of Oman')), tx(' (translated by G. P. Badger, 1871) and S. B. Miles\'s '), h('a', { href: 'https://archive.org/details/countriestribeso01mileuoft', target: '_blank', rel: 'noopener' }, 'The Countries and Tribes of the Persian Gulf'), tx(' (1919), of 1500 to 1853 on the coasts of the Gulf from the '), h('a', { href: 'https://archive.org/details/india.history.resource.70440', target: '_blank', rel: 'noopener' }, 'Selections from the Records of the Bombay Government'), tx(' (no. XXIV, 1856), of 1535 to 1554 on the River Plate from '), h('a', { href: 'https://archive.org/details/theconquestofthe48058gut', target: '_blank', rel: 'noopener' }, tx('Ulrich Schmidt and Cabeza de Vaca')), tx(' (translated by L. L. Dominguez, 1891; all public domain), events of 680 to 1699 on the roads of pilgrims, envoys and prisoners to the East, from '), h('a', { href: 'https://archive.org/details/earlytravelsinpa40131gut', target: '_blank', rel: 'noopener' }, 'Early Travels in Palestine'), tx(' (edited by T. Wright, 1848), '), h('a', { href: 'https://archive.org/details/thebondageandtra52569gut', target: '_blank', rel: 'noopener' }, 'The Bondage and Travels of Johann Schiltberger'), tx(' (translated by J. B. Telfer, 1879) and Kerr\'s first volume (all public domain), events of 350 to 1307 along the roads of Asia as the travellers told them, from '), h('a', { href: 'https://archive.org/details/arecordofbuddhis02124gut', target: '_blank', rel: 'noopener' }, 'Faxian'), tx(' (translated by J. Legge, 1886), the first volume of '), h('a', { href: 'https://archive.org/details/ageneralhistorya10600gut', target: '_blank', rel: 'noopener' }, tx('R. Kerr\'s Collection of Voyages')), tx(' (1811: the Arab accounts of China, John of Plano Carpini, William of Rubruck), '), h('a', { href: 'https://archive.org/details/theitineraryofbe14981gut', target: '_blank', rel: 'noopener' }, tx('Benjamin of Tudela')), tx(' (translated by M. N. Adler, 1907) and '), h('a', { href: 'https://archive.org/details/thetravelsofmarc10636gut', target: '_blank', rel: 'noopener' }, 'Marco Polo'), tx(' (translated by H. Yule, 1903, all public domain), events of 1429 to 1646 in Central Asia, Afghanistan and north India from '), h('a', { href: 'https://archive.org/details/thebburnmainengl44608gut', target: '_blank', rel: 'noopener' }, tx('the memoirs of Babur')), tx(' (translated by A. S. Beveridge, 1922, public domain), events of 1492 to 1800 in India and around it from '), h('a', { href: 'https://archive.org/details/chronologyofmode00burguoft', target: '_blank', rel: 'noopener' }, tx('J. Burgess\'s Chronology of Modern India')), tx(' (1913, public domain), disasters of 206 BC to AD 23, 25 to 220, 220 to 420, 420 to 479, 479 to 618, 618 to 907, 907 to 960, 960 to 1279, 1115 to 1234 and 1260 to 1368 in China from the treatises of the Five Elements of the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E6%BC%A2%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Han')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%BE%8C%E6%BC%A2%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of the Later Han')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E6%99%89%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Jin')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%AE%8B%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Song')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%8D%97%E9%BD%8A%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Southern Qi')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E9%9A%8B%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Sui')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E6%96%B0%E5%94%90%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('New Tang History')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E8%88%8A%E4%BA%94%E4%BB%A3%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Old History of the Five Dynasties')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%AE%8B%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Song History')), tx(', the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E9%87%91%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('History of Jin')), tx(' and the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E5%85%83%E5%8F%B2_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Yuan History')), tx(' (likewise, with the Mandarin readings of the Unicode Han Database), disasters of 409 to 549 in north China from the treatise of omens of the '), h('a', { href: 'https://zh.wikisource.org/wiki/%E9%AD%8F%E6%9B%B8_(%E7%B6%AD%E5%9F%BA%E6%96%87%E5%BA%AB%E9%BB%9E%E6%A0%A1%E6%9C%AC)', target: '_blank', rel: 'noopener' }, tx('Book of Wei')), tx(' (likewise), and the ancient Olympic Games and the Roman consuls from English Wikipedia\'s '), h('a', { href: 'https://en.wikipedia.org/wiki/List_of_ancient_Olympic_victors', target: '_blank', rel: 'noopener' }, tx('List of ancient Olympic victors')), tx(' and '), h('a', { href: 'https://en.wikipedia.org/wiki/List_of_Roman_consuls', target: '_blank', rel: 'noopener' }, tx('List of Roman consuls')), tx(' (CC BY-SA 4.0); and plague outbreaks of 1347 to 1900 from Biraben\'s inventory as digitised by Büntgen et al. (2012) and repaired by '), h('a', { href: 'https://doi.org/10.5281/zenodo.24136717', target: '_blank', rel: 'noopener' }, tx('Hotham (2026)')), tx(' (contains information from the Digitizing historical plague database, which is made available under the '), h('a', { href: 'https://opendatacommons.org/licenses/odbl/1-0/', target: '_blank', rel: 'noopener' }, tx('Open Database License')), ').'),
      h('li', null, tx('Open datasets, each named in the panel of the events it gives: '), h('a', { href: 'https://musicbrainz.org/', target: '_blank', rel: 'noopener' }, 'MusicBrainz'), tx(' (venues, festivals, concerts, premieres, albums, and musicians\' births and deaths; CC0), international football results by '), h('a', { href: 'https://github.com/martj42/international_results', target: '_blank', rel: 'noopener' }, tx('Mart Jürisoo')), tx(' (CC0 and public domain), the '), h('a', { href: 'https://earthquake.usgs.gov/', target: '_blank', rel: 'noopener' }, tx('USGS earthquake catalog')), tx(' and the '), h('a', { href: 'https://www.usgs.gov/', target: '_blank', rel: 'noopener' }, tx('Geographic Names Information System')), tx(' (U.S. Geological Survey, public domain), '), h('a', { href: 'https://planet4589.org/space/gcat/index.html', target: '_blank', rel: 'noopener' }, 'GCAT'), tx(' by Jonathan McDowell (space launches; CC BY 4.0), the '), h('a', { href: 'https://www.nobelprize.org/about/developer-zone-2/', target: '_blank', rel: 'noopener' }, tx('Nobel Prize API')), tx(' (CC0), the '), h('a', { href: 'https://zenodo.org/records/25205091', target: '_blank', rel: 'noopener' }, tx('Research Organization Registry')), tx(' (foundings of universities, institutes, hospitals, libraries and museums; CC0, with places from GeoNames, CC BY 4.0), '), h('a', { href: 'https://openalex.org/', target: '_blank', rel: 'noopener' }, 'OpenAlex'), tx(' (much-cited papers and books, CC0), '), h('a', { href: 'https://github.com/cestastanford/historical-us-city-populations', target: '_blank', rel: 'noopener' }, tx('United States Historical City Populations')), tx(' (U.S. Census Bureau and Erik Steiner, Spatial History Project, Stanford University), the '), h('a', { href: 'https://museweb.dcs.bbk.ac.uk/data', target: '_blank', rel: 'noopener' }, tx('Mapping Museums')), tx(' database of UK museums (Birkbeck, University of London; CC BY), the collection data of '), h('a', { href: 'https://github.com/tategallery/collection', target: '_blank', rel: 'noopener' }, tx('Tate')), tx(' and the exhibition index of '), h('a', { href: 'https://github.com/MuseumofModernArt/exhibitions', target: '_blank', rel: 'noopener' }, tx('The Museum of Modern Art')), tx(' (both CC0), and, from the '), h('a', { href: 'https://github.com/rfordatascience/tidytuesday', target: '_blank', rel: 'noopener' }, 'TidyTuesday'), tx(' repository (CC0), SIPRI\'s list of nuclear tests, the Meteoritical Society\'s meteorite falls and the tornado records of NOAA\'s Storm Prediction Center.')),
      h('li', null, tx('More open datasets: the '), h('a', { href: 'https://ucdp.uu.se/downloads/index.html', target: '_blank', rel: 'noopener' }, tx('UCDP Georeferenced Event Dataset')), tx(' of the Uppsala Conflict Data Program (fighting and violence against civilians, 1989–2025; CC BY 4.0; Davies, Pettersson and Öberg, Journal of Peace Research, 2026; Sundberg and Melander, Journal of Peace Research, 2013), the '), h('a', { href: 'https://github.com/nyphilarchive/PerformanceHistory', target: '_blank', rel: 'noopener' }, tx('New York Philharmonic Performance History')), tx(' (concerts away from New York; CC0), Sebastian Heath\'s '), h('a', { href: 'https://github.com/roman-amphitheaters/roman-amphitheaters', target: '_blank', rel: 'noopener' }, tx('roman-amphitheaters')), tx(' (public domain), '), h('a', { href: 'https://doi.org/10.5281/zenodo.19913511', target: '_blank', rel: 'noopener' }, tx('London West End Theatres')), tx(' by Aled Williams (CC BY 4.0), the '), h('a', { href: 'https://sabr.org/lahman-database/', target: '_blank', rel: 'noopener' }, tx('Lahman Baseball Database')), tx(' (copyright SABR; CC BY-SA 3.0; club seasons and championship series), the San Francisco Film Commission\'s '), h('a', { href: 'https://data.sfgov.org/Culture-and-Recreation/Film-Locations-in-San-Francisco/yitu-d5am', target: '_blank', rel: 'noopener' }, tx('Film Locations in San Francisco')), tx(' (public domain), the '), h('a', { href: 'https://footballcsv.github.io/', target: '_blank', rel: 'noopener' }, 'football.csv'), tx(' league files with the '), h('a', { href: 'https://github.com/openfootball/clubs', target: '_blank', rel: 'noopener' }, tx('openfootball club list')), tx(' (public domain), and solar eclipses from NASA\'s '), h('a', { href: 'https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html', target: '_blank', rel: 'noopener' }, tx('Five Millennium Catalog of Solar Eclipses')), tx(' (Eclipse Predictions by Fred Espenak (NASA\'s GSFC)), and storm landfalls from the U.S. National Hurricane Center\'s '), h('a', { href: 'https://www.nhc.noaa.gov/data/#hurdat', target: '_blank', rel: 'noopener' }, tx('HURDAT2 best-track database')), tx(' (public domain), and international cricket matches from '), h('a', { href: 'https://cricsheet.org/', target: '_blank', rel: 'noopener' }, tx('Cricsheet')), tx(' (Open Data Commons Attribution License 1.0), and large power stations from the '), h('a', { href: 'https://github.com/wri/global-power-plant-database', target: '_blank', rel: 'noopener' }, tx('Global Power Plant Database')), tx(' of the World Resources Institute and its partners (CC BY 4.0), and mathematicians\' births and deaths from the '), h('a', { href: 'https://mathshistory.st-andrews.ac.uk/', target: '_blank', rel: 'noopener' }, tx('MacTutor History of Mathematics Archive')), tx(' (J. J. O\'Connor and E. F. Robertson, University of St Andrews; CC BY-SA 4.0); artists\' births and deaths from '), h('a', { href: 'https://github.com/metmuseum/openaccess', target: '_blank', rel: 'noopener' }, tx('The Metropolitan Museum of Art Open Access')), tx(' (CC0; also works dated to one year, at the city its records give) and the '), h('a', { href: 'https://data.getty.edu/vocabularies/docs/', target: '_blank', rel: 'noopener' }, tx('Getty Union List of Artist Names')), tx(' (contains information from the Union List of Artist Names, which is made available under CC0); and births and deaths of actors, film and theatre people, writers and athletes from the '), h('a', { href: 'https://id.loc.gov/authorities/names.html', target: '_blank', rel: 'noopener' }, tx('Library of Congress Name Authority File')), tx(' (public domain; also named meetings and foundings, and events from the '), h('a', { href: 'https://id.loc.gov/authorities/subjects.html', target: '_blank', rel: 'noopener' }, tx('Library of Congress Subject Headings')), tx('); and the completion of large dams from the '), h('a', { href: 'https://zenodo.org/records/7616852', target: '_blank', rel: 'noopener' }, tx('Global Dam Tracker')), tx(' (Zhang and Gu, Scientific Data, 2023; CC BY 4.0).')),
      h('li', null, h('a', { href: 'https://maplibre.org/', target: '_blank', rel: 'noopener' }, tx('MapLibre GL JS')), ' (BSD licence) draws the map; map labels and the interface use Inter, with Noto Sans (both SIL Open Font License).')),
    h('p', null, tx('Full credits and licences: '), h('a', { href: 'https://github.com/ngcoding10/geohistory/blob/main/CREDITS.md', target: '_blank', rel: 'noopener' }, 'CREDITS.md'),
      tx('. Data built on '), meta?.built || '?', '.'),
    h('p', null, h('a', { href: 'about.html' }, tx('About')), ' · ', h('a', { href: 'contact.html' }, tx('Contact')), ' · ',
      h('a', { href: 'privacy.html' }, tx('Privacy')), ' · ', h('a', { href: 'terms.html' }, tx('Terms')), ' · ',
      h('a', { href: 'https://github.com/ngcoding10/geohistory/issues', target: '_blank', rel: 'noopener' }, tx('Report a mistake'))),
  ];
}

function writeUrl() {
  const p = new URLSearchParams();
  p.set('y', String(state.year));
  if (state.month) p.set('d', state.day ? `${state.month}-${state.day}` : String(state.month));
  const s = state.sel;
  if (s?.kind === 'polity') p.set('c', s.name);
  if (s?.kind === 'empire') p.set('em', s.id);
  if (s?.kind === 'us') p.set('s', s.id);
  if (s?.kind === 'colony') p.set('col', s.st);
  if (s?.kind === 'modern') p.set('mc', s.iso);
  if (state.view === 'event' && state.eventId) p.set('e', state.eventId);
  if (state.projection === 'mercator') p.set('v', 'flat');
  if (state.modern) p.set('mb', '1');
  if (state.topic) p.set('topic', state.topic);
  const url = '?' + p.toString();
  if (url !== location.search) history.replaceState(null, '', url);
  document.title = `${formatYear(state.year)}${s ? ' · ' + s.name : ''} · GeoHistory`;
}

// exposed for the end-to-end test only
window.__geo = { state, modernOf, flagFor, hexDist, goToYear: (y) => goToYear(y), get travel() { return travel; }, stopsBetween, travelTo, step, get map() { return map; }, selectEmpire, selectPolityByName, Z_SPLIT };
