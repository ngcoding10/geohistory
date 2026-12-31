// Static, indexable pages of the map: one per region and year ("Europe in 1500"), each with a picture of the map,
// a close-up of one state, and text put together from the site's own data: the states drawn on the map in
// that region and year (with the flag they flew, from data/flags), the curated descriptions of data/polities.json
// or else Wikidata's short descriptions (data/entities.json), that year's events in the region (data/events), and
// the curated summary of the decade or century (data/decades.json, data/centuries.json). Each page also has
// a comment written for it (tools/curated/era_notes/*.md: "## <region>-<year> | headline" and paragraphs, and
// "## year-<year>" with a line for the index page); a page with no comment does not build. No figure is invented:
// areas are the map's own (rounded), and every list says where it comes from. Each page is written in two languages from the same data (see LANGS below): English in pages/ and Spanish
// in es/pages/, each with its <region>-<year>.html, index.html and pages.json (read by js/main.js, which fetches
// pages/pages.json next to the map: es/pages/pages.json on es/index.html), and the sitemap entries of both. The
// pictures are drawn once, in pages/img/*.webp; the Spanish pages show the same ones. The Spanish comments are in
// tools/curated/era_notes_es, and the Spanish of what comes from the data (names, descriptions, events, summaries) in
// tools/curated/es_era_texts.json; a text missing there stays English, marked lang="en", and is listed at the end.
//
// Usage: NODE_PATH=$(npm root -g) node tools/build_pages.cjs [--force] [year ...]   (no years: all of YEARS)
// Pictures that already exist are kept (the text is always made again); --force draws them again too.
// Needs Playwright with Chromium (it runs the site itself to draw the maps) and Python 3 with Pillow (WebP).
const { chromium } = require('playwright');
const { spawn, execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const ROOT = path.join(__dirname, '..');
const OUT = path.join(ROOT, 'pages');
const IMG = path.join(OUT, 'img');
const TMP = path.join(OUT, '.tmp-' + process.pid);   // one each: several years can be built at once (by year lists)
// the site's address, from its one place (tools/site_url.py SITE_URL)
const SITE = fs.readFileSync(path.join(ROOT, 'tools', 'site_url.py'), 'utf8').match(/^SITE_URL = '([^']+)'/m)[1];
// the Spanish site, its own repository (tools/build_es_repo.py copies es/pages/ there)
const ES_SITE = fs.readFileSync(path.join(ROOT, 'tools', 'site_url.py'), 'utf8').match(/^ES_SITE_URL = '([^']+)'/m)[1];
const PORT = 8600 + Math.floor(Math.random() * 300);

// Each region is an outline (lon, lat): its `in` rings less its `out` rings. Europe ends at the Urals, the Ural
// River, the Caspian, the main ridge of the Caucasus, the Black Sea, the Bosphorus and the Dardanelles, the eastern
// Aegean and the middle of the Mediterranean; Africa at Suez, the Red Sea and the Gulf of Aden. A state belongs to a
// region by the land the map draws for it there (see `regionShare` below), not by where its name is written: the
// Russian Empire, whose name stands in Siberia, holds most of the land of Europe in 1815.
const box = (w, s, e, n) => [[w, s], [w, n], [e, n], [e, s]];
const EUROPE = [[-25, 36.5], [-25, 72], [-11, 72], [-11, 76], [-5, 82], [70, 82], [66.5, 69], [65.5, 67.5], [60, 65], [59.5, 60],
  [59, 55], [58.5, 51.5], [55, 51.5], [51.4, 51.2], [51.5, 49], [51.9, 47.1], [49, 41.3], [47, 41.8], [45, 42.5], [43.5, 42.9],
  [42, 43.2], [40.5, 43.6], [39, 44.2], [37.4, 44.9], [36, 43.5], [29.12, 41.23], [29.02, 41], [28.9, 40.85], [27.5, 40.75],
  [26.75, 40.42], [26.2, 40.03], [26.6, 39.5], [26.8, 38.6], [27.1, 37.9], [27.3, 37.1], [27.9, 36.65], [28.4, 36.3],
  [28.5, 34.3], [23, 34.3], [15, 34.8], [12.2, 35], [11.4, 37.3], [10.3, 37.9], [8, 37.6], [3, 37.6], [-2, 36.2], [-6, 35.95]];
const AFRICA = [[-20, -36], [-20, 38], [11.5, 38], [32.3, 31.6], [32.55, 30], [33.9, 27.6], [35.4, 25.5], [36.7, 24], [38.6, 20],
  [40.5, 16], [42.7, 13.5], [43.4, 12.6], [45, 12], [51.6, 12.4], [52, 11], [52, -36]];
// Central Asia, north of Iran (Turkmenistan): not the Middle East
const TURAN = [[53.5, 37.4], [53.5, 43], [63, 43], [63, 35.6], [61, 36.6], [59.5, 37.4], [57, 38.2], [55, 37.9]];
// (their names, in each language, are in LANGS below)
const REGIONS = [
  { slug: 'world', shape: { all: true, in: [], out: [] }, view: [15, 22, 1.15] },
  { slug: 'europe', shape: { in: [EUROPE], out: [] }, view: [15, 51, 2.95] },
  { slug: 'middle-east', shape: { in: [box(-18, 12, 63, 43)], out: [EUROPE, TURAN] }, view: [24, 29, 2.75] },
  { slug: 'africa', shape: { in: [AFRICA], out: [EUROPE] }, view: [17, 2, 2.2] },
  { slug: 'asia', shape: { in: [box(60, -11, 150, 56)], out: [EUROPE] }, view: [100, 27, 2.15] },
  { slug: 'americas', shape: { in: [box(-170, -56, -30, 72)], out: [] }, view: [-78, 12, 1.5] },
];
// a point in a ring (even-odd), and in a region's outline; the same two functions run in the page (below)
const inRing = (x, y, ring) => { let c = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
const inShape = (sh, x, y) => (sh.all || sh.in.some((r) => inRing(x, y, r))) && !sh.out.some((r) => inRing(x, y, r));
const YEARS = [1, 500, 800, 1000, 1200, 1300, 1400, 1453, 1500, 1600, 1648, 1700, 1789, 1815, 1871, 1914, 1939, 1945, 1989, 2000];

const read = (p) => JSON.parse(fs.readFileSync(path.join(ROOT, p), 'utf8'));
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const hash = (p) => crypto.createHash('sha256').update(fs.readFileSync(path.join(ROOT, p))).digest('hex').slice(0, 10);
const joinList = (and) => (xs) => (xs.length <= 1 ? xs.join('') : `${xs.slice(0, -1).join(', ')} ${and} ${xs[xs.length - 1]}`);
// an area rounded as the map's: about 1.2 million km², about 45,000 km² (`sep`: the thousands separator, `dec` the
// decimal one)
const roundArea = (a, sep, dec) => (a >= 1e6 ? { m: (a / 1e6).toFixed(a >= 1e7 ? 0 : 1).replace('.', dec) }
  : { n: (Math.round(a / (a >= 1e4 ? 1000 : 100)) * (a >= 1e4 ? 1000 : 100)).toLocaleString('en-GB').replace(/,/g, sep) });

// ---- the two languages: where each one's pages go, how it writes years, dates, areas and lists, and every phrase
// of the pages. `name`, `text` and `event` give the data's names, descriptions and events in the language (as is when
// there is no translation: `mark` then marks it lang="en"); `the` and `de` put a name in a sentence. Links between the pages, and to the map (../?y=…: the map of the
// page's own language), are the same in both; files of the site (`root`) and the pictures (`img`) are one level
// further up from es/pages/.
const ES_TEXT = read('tools/curated/es_era_texts.json');
const ES_EVENT = new Map(ES_TEXT.events.map(([l, d, el, ed]) => [l + '\n' + d, [el, ed]]));
const noSpanish = new Set();
const es1 = (table, s) => { if (s && !table[s]) noSpanish.add(s); return table[s] || s; };
// the article a Spanish name takes, by its first word; the words of the second list are written small in a sentence
const EL = /^(Imperio|Primer|Gran|Sacro|Reino|Principado|Protectorado|Califato|Sultanato|Kanato|Emirato|Zarato|Ilkanato|Antiguo|Tíbet|Bósforo|Río de la)\b/;
const LA = /^(Dinastía|Tercera|Confederación|Triple|Corona|Cultura|Horda|Liga|Unión|Monarquía|Ocupación|Casa|República|Mancomunidad|Rus|Civilización|RD)(?=\s|$)/;
const LAS = /^(Ciudades-Estado|Reducciones)\b/;
const LOS = /^(Emiratos|Mayas|Britanos|Heftalitas|Idrisíes|Indopartos|Indoescitas|Karajánidas|Kara-Kitai|Mongoles|Nabateos|Toltecas|Tibetanos|Tuyuhun|Yuezhi|Wusun|Xiongnu|Qasimíes|Reinos|Pequeños|Asentamientos|Nuevos|Cuatro|Song|Wei|Yuan|Ming|Qi|Aq|Qara|Haudenosaunee|Indios|Países Bajos)(?=\s|$)/;
const SMALL = /^(Dinastía|Cultura|Ocupación|Casa|Civilización|Califato|Sultanato|Kanato|Emiratos?|Zarato|Antiguo|Ciudades|Reducciones|Mayas|Britanos|Heftalitas|Idrisíes|Indopartos|Indoescitas|Karajánidas|Mongoles|Nabateos|Toltecas|Tibetanos|Tuyuhun|Yuezhi|Wusun|Xiongnu|Qasimíes|Pequeños|Asentamientos|Cuatro|Haudenosaunee|Indios)(?=[\s-]|$)/;
const esThe = (n) => {
  const art = EL.test(n) ? 'el ' : LA.test(n) ? 'la ' : LOS.test(n) ? 'los ' : LAS.test(n) ? 'las ' : '';
  return art + (SMALL.test(n) ? n.charAt(0).toLowerCase() + n.slice(1) : n);
};
const esDe = (n) => ('de ' + esThe(n)).replace(/^de el /, 'del ');
const ES_REGION = new Intl.DisplayNames('es', { type: 'region' });
const ES_LAND = { SOL: 'Somalilandia', CYN: 'el norte de Chipre', CI: 'Costa de Marfil', ML: 'Malí', TL: 'Timor Oriental', CD: 'la República Democrática del Congo',
  CF: 'la República Centroafricana', DO: 'la República Dominicana', CG: 'la República del Congo', GB: 'el Reino Unido', NL: 'los Países Bajos', AE: 'los Emiratos Árabes Unidos',
  IN: 'la India', LB: 'el Líbano', PS: 'los Territorios Palestinos', MM: 'Myanmar', HK: 'Hong Kong', MO: 'Macao', VA: 'la Ciudad del Vaticano', SA: 'Arabia Saudí' };
const EN = {
  code: 'en', dir: 'pages', url: `${SITE}pages/`, home: SITE, root: '../', img: 'img/', notes: 'tools/curated/era_notes',
  other: { code: 'es', href: `${ES_SITE}pages/`, label: 'ES', title: 'Versión en español' },
  name: (n) => n, text: (t) => t, event: (e) => [e.l, e.d], land: (iso, n) => n, mark: () => '',
  regions: {
    world: { name: 'The world', in: 'the world', of: 'the world', place: 'World' },
    europe: { name: 'Europe', in: 'Europe', of: 'Europe', place: 'Europe' },
    'middle-east': { name: 'The Middle East and North Africa', in: 'the Middle East and North Africa', of: 'the Middle East and North Africa', place: 'Middle East and North Africa' },
    africa: { name: 'Africa', in: 'Africa', of: 'Africa', place: 'Africa' },
    asia: { name: 'Asia', in: 'Asia', of: 'Asia', place: 'Asia' },
    americas: { name: 'The Americas', in: 'the Americas', of: 'the Americas', place: 'Americas' },
  },
  fy: (y) => (y < 0 ? `${-y} BC` : y < 1000 ? `AD ${y}` : String(y)),
  months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
  fdate(e) { return e.m ? `${e.dd ? e.dd + ' ' : ''}${this.months[e.m - 1]} ${this.fy(e.y)}` : this.fy(e.y); },
  area: (a) => { const r = roundArea(a, ',', '.'); return r.m ? `about ${r.m} million km²` : `about ${r.n} km²`; },
  list: joinList('and'),
  // "the British Empire", "the Kingdom of France", but "China" and "Brazil"
  the: (n) => (/^the /i.test(n) || !THE.test(n) ? n : 'the ' + n),
  types: { war: 'War', battle: 'Battle', revolt: 'Revolt', violence: 'Massacre or attack', treaty: 'Treaty', state: 'State change', ruler: 'Ruler',
    politics: 'Politics', economy: 'Economy', epidemic: 'Epidemic', disaster: 'Disaster', discovery: 'Discovery', invention: 'Invention', religion: 'Religion',
    founding: 'Founding', culture: 'Culture', birth: 'Birth', death: 'Death', other: 'Event' },
  t: {
    title: (name, y) => `${name} in ${y}`, headTitle: (t) => `${t}: map, powers and events · GeoHistory`,
    leadNone: (inR, y) => `No state on the map holds land in ${inR} in ${y}; the map shows the peoples and cultures of the region.`,
    withLand: (inR) => ` with land in ${inR}`,
    lead: (y, n, where, names, list) => `In ${y} the map shows ${n} state${n > 1 ? 's and empires' : ''}${where}. The largest ${names.length > 1 ? 'were' : 'was'} ${list(names)}.`,
    desc: (title, largest) => `${title}: who held which land on the map, the flags they flew, and what happened that year. ${largest ? 'The largest powers were ' + largest + '.' : ''}`.trim(),
    ruledFrom: (n) => `ruled from today's ${n}`, mostly: (n) => `today mostly ${n}`, largely: (ns) => `today largely in ${ns}`,
    flagOf: (n) => `Flag of ${n}`, flagIn: (n, y) => `Flag of ${n} in ${y}`,
    empireParts: (n) => `an empire, ${n} parts drawn here; `, inAll: (a) => `${a} in all`,
    onMap: (n) => `${n} on the map`, eventOnMap: 'On the map',
    borders: { clio: 'Borders approximate (Cliopatria, Seshat).', cs: (y) => `Borders as recognised on 1 July ${y} (GeoHistory, drawn from Natural Earth and Cliopatria).`,
      hb: (y) => `Borders as of ${y}, approximate (historical-basemaps).` },
    curated: 'curated', curatedPartly: 'curated, not every year confirmed in Wikidata', curatedUnverified: 'curated, unverified',
    site: 'Site', guides: 'Guides', sources: 'Sources and credits', erasRegions: 'Eras and regions', about: 'About', contact: 'Contact', openMap: 'Open the map', theMap: 'The map', privacy: 'Privacy policy', terms: 'Terms of service',
    breadcrumb: 'Breadcrumb', map: 'Map',
    openYear: (y) => `Open ${y} on the map`,
    mapAlt: (of, y, showing) => `Map of ${of} in ${y}${showing ? ', showing ' + showing : ''}`,
    clickMap: (y) => `Click the map to explore ${y}.`,
    powers: 'The powers',
    powersText: (where, y, mapY) => `The largest states and empires${where} on the ${mapY} map, by the area the map draws for them. Each is shown with the flag it flew in ${y} where one is recorded, and with the country most of its land belongs to today.`,
    peoples: 'Peoples and cultures',
    peoplesText: (of, ps) => `Much of ${of} is drawn from the world sketch maps as peoples and cultures rather than states: ${ps}.`,
    closeAlt: (n, y) => `Close-up of ${n} on the map in ${y}`, closeUp: (n) => `Close up: ${n}`,
    closeText: (n, y, flag, today, what) => `On the map each state is one solid colour. ${flag ? `Under the name of ${n} is the flag it flew in ${y}` : `No flag is recorded for ${n} in ${y}, so none is shown`}${today ? `; after the name, the small flag of today's ${today}${what}` : ''}.`,
    ruledFromHere: ', where it was ruled from', mostLandNow: ', the country most of that land is in now',
    openState: (n, y) => `Open ${n} in ${y}`, openStateFor: ' for its rulers, what came before and after it, and its events.',
    happened: (y) => `What happened in ${y}`, noEvent: (inR, y) => `The map's data has no event in ${inR} with a firm date in ${y}.`, ongoing: 'Still under way',
    eventsNote: 'Events from Wikidata and Wikipedia, placed on the map by their recorded place, ranked by how widely they are covered.',
    wider: (ctx, fy) => (ctx.decade != null ? `The wider world, the ${ctx.decade}s` : `The wider world, ${fy(ctx.from)} to ${fy(ctx.to)}`),
    more: 'More years and regions',
    pageNote: (y) => `The comment on the map was written for this page with the help of an AI model. The lists come from the map's own data: the borders of the ${y} map, flags from Wikimedia Commons by way of Wikidata, descriptions written for GeoHistory (marked curated) or Wikidata's own, and events from Wikidata and Wikipedia. Borders before 1886 are approximate.`,
    whereFrom: 'How these pages are made',
    indexDesc: 'The world, Europe, the Middle East, Africa, Asia and the Americas in famous years from AD 1 to 2000: maps of who ruled where, with the flags of the time and what happened that year.',
    indexTitle: 'World history maps by year and region, AD 1 to 2000 · GeoHistory',
    indexSub: (n) => `The map in ${n} famous years, region by region. Each page has a comment on what to look for, the main powers with their flags, and what happened that year.`,
  },
};
const ES = {
  code: 'es', dir: 'es/pages', url: `${ES_SITE}pages/`, home: ES_SITE, root: '../../', img: '../../pages/img/', notes: 'tools/curated/era_notes_es',
  other: { code: 'en', href: `${SITE}pages/`, label: 'EN', title: 'English version' },
  name: (n) => es1(ES_TEXT.names, n), text: (t) => es1(ES_TEXT.texts, t),
  event(e) { const x = ES_EVENT.get(e.l + '\n' + (e.d || '')); if (!x) noSpanish.add(`${e.l} · ${e.d || ''}`); return x || [e.l, e.d]; },
  land: (iso, n) => { if (ES_LAND[iso]) return ES_LAND[iso]; try { return ES_REGION.of(iso) || n; } catch { return n; } },
  mark: (a, b) => (a && a === b && noSpanish.has(a) ? ' lang="en"' : ''),
  regions: {
    world: { name: 'El mundo', in: 'el mundo', of: 'del mundo', place: 'Mundo' },
    europe: { name: 'Europa', in: 'Europa', of: 'de Europa', place: 'Europa' },
    'middle-east': { name: 'Oriente Medio y el Norte de África', in: 'Oriente Medio y el Norte de África', of: 'de Oriente Medio y el Norte de África', place: 'Oriente Medio y el Norte de África' },
    africa: { name: 'África', in: 'África', of: 'de África', place: 'África' },
    asia: { name: 'Asia', in: 'Asia', of: 'de Asia', place: 'Asia' },
    americas: { name: 'América', in: 'América', of: 'de América', place: 'América' },
  },
  // as the map (js/year.js): 44 a. C., 500, 4 de julio de 1776
  fy: (y) => (y < 0 ? `${(-y).toLocaleString('es-ES')} a. C.` : String(y)),
  months: ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre'],
  fdate(e) { return e.m ? `${e.dd ? e.dd + ' de ' : ''}${this.months[e.m - 1]} de ${this.fy(e.y)}` : this.fy(e.y); },
  area: (a) => { const r = roundArea(a, '.', ','); return r.m ? `unos ${r.m} millones de km²` : `unos ${r.n} km²`; },
  list: (a) => joinList('y')(a).replace(/ y (?=(?:(?:<[^>]*>|&nbsp;)\s*)*I(?![aeou]))/, ' e '),   // "Rusia e India"
  the: esThe,
  types: { war: 'Guerra', battle: 'Batalla', revolt: 'Revuelta', violence: 'Masacre o atentado', treaty: 'Tratado', state: 'Cambio de Estado', ruler: 'Gobernante',
    politics: 'Política', economy: 'Economía', epidemic: 'Epidemia', disaster: 'Desastre', discovery: 'Descubrimiento', invention: 'Invento', religion: 'Religión',
    founding: 'Fundación', culture: 'Cultura', birth: 'Nacimiento', death: 'Muerte', other: 'Acontecimiento' },
  t: {
    title: (name, y) => `${name} en ${y}`, headTitle: (t) => `${t} · GeoHistory`,
    leadNone: (inR, y) => `Ningún estado del mapa tiene tierras en ${inR} en ${y}; el mapa muestra los pueblos y culturas de la región.`,
    withLand: (inR) => ` con tierras en ${inR}`,
    lead: (y, n, where, names, list) => `En ${y} el mapa muestra ${n} ${n > 1 ? 'estados e imperios' : 'estado'}${where}. ${names.length > 1 ? 'Los mayores eran' : 'El mayor era'} ${list(names)}.`,
    desc: (title, largest) => `${title}: quién dominaba cada territorio en el mapa, las banderas que usaban y qué pasó ese año. ${largest ? 'Las mayores potencias eran ' + largest + '.' : ''}`.trim(),
    ruledFrom: (n) => `gobernado desde lo que hoy es ${n}`, mostly: (n) => `hoy sobre todo en ${n}`, largely: (ns) => `hoy en gran parte en ${ns}`,
    flagOf: (n) => `Bandera ${esDe(n)}`, flagIn: (n, y) => `Bandera ${esDe(n)} en ${y}`,
    empireParts: (n) => `un imperio, ${n} partes dibujadas aquí; `, inAll: (a) => `${a} en total`,
    onMap: (n) => `${n} en el mapa`, eventOnMap: 'En el mapa',
    borders: { clio: 'Fronteras aproximadas (Cliopatria, Seshat).', cs: (y) => `Fronteras reconocidas el 1 de julio de ${y} (GeoHistory, a partir de Natural Earth y Cliopatria).`,
      hb: (y) => `Fronteras de ${y}, aproximadas (historical-basemaps).` },
    curated: 'revisado', curatedPartly: 'revisado, no todos los años confirmados en Wikidata', curatedUnverified: 'revisado, sin verificar',
    site: 'Sitio', guides: 'Guías', sources: 'Fuentes y créditos', erasRegions: 'Épocas y regiones', about: 'Acerca de', contact: 'Contacto', openMap: 'Abrir el mapa', theMap: 'El mapa', privacy: 'Política de privacidad', terms: 'Condiciones de uso',
    breadcrumb: 'Ruta de navegación', map: 'Mapa',
    openYear: (y) => `Abrir ${y} en el mapa`,
    mapAlt: (of, y, showing) => `Mapa ${of} en ${y}${showing ? ', con ' + showing : ''}`,
    clickMap: (y) => `Haz clic en el mapa para explorar ${y}.`,
    powers: 'Las potencias',
    powersText: (where, y, mapY) => `Los mayores estados e imperios${where} en el mapa de ${mapY}, según la superficie que el mapa dibuja para cada uno. Cada uno aparece con la bandera que usaba en ${y}, si consta, y con el país al que hoy pertenece la mayor parte de su territorio.`,
    peoples: 'Pueblos y culturas',
    peoplesText: (of, ps) => `Gran parte ${of} aparece en los mapas generales del mundo como pueblos y culturas, no como estados: ${ps}.`,
    closeAlt: (n, y) => `Vista de cerca ${esDe(n)} en el mapa de ${y}`, closeUp: (n) => `De cerca: ${n}`,
    closeText: (n, y, flag, today, what) => `En el mapa cada estado tiene un solo color. ${flag ? `Bajo el nombre ${esDe(n)} está la bandera que usaba en ${y}` : `No consta ninguna bandera ${esDe(n)} en ${y}, así que no se muestra ninguna`}${today ? `; tras el nombre, la pequeña bandera actual ${`de ${today}`.replace(/^de el /, 'del ')}${what}` : ''}.`,
    ruledFromHere: ', desde donde se gobernaba', mostLandNow: ', el país donde hoy está la mayor parte de ese territorio',
    openState: (n, y) => `Abrir ${esThe(n)} en ${y}`, openStateFor: ' para ver sus gobernantes, lo que hubo antes y después y sus acontecimientos.',
    happened: (y) => `Qué pasó en ${y}`, noEvent: (inR, y) => `Los datos del mapa no tienen ningún acontecimiento en ${inR} con fecha segura en ${y}.`, ongoing: 'Todavía en curso',
    eventsNote: 'Acontecimientos de Wikidata y Wikipedia, situados en el mapa según el lugar registrado y ordenados según cuánto se habla de ellos.',
    wider: (ctx, fy) => (ctx.decade != null ? `El mundo en la década de ${ctx.decade}` : `El mundo entre ${fy(ctx.from)} y ${fy(ctx.to)}`),
    more: 'Más años y regiones',
    pageNote: (y) => `El comentario del mapa se escribió para esta página con ayuda de un modelo de IA y se tradujo del inglés, igual que los nombres, las descripciones y los acontecimientos. Las listas salen de los datos del propio mapa: las fronteras del mapa de ${y}, banderas de Wikimedia Commons a través de Wikidata, descripciones escritas para GeoHistory (marcadas «revisado») o las de Wikidata, y acontecimientos de Wikidata y Wikipedia. Las fronteras anteriores a 1886 son aproximadas.`,
    whereFrom: 'Cómo se hacen estas páginas',
    indexDesc: 'El mundo, Europa, Oriente Medio, África, Asia y América en años célebres del 1 al 2000: mapas de quién gobernaba dónde, con las banderas de la época y lo que pasó ese año.',
    indexTitle: 'Mapas de la historia mundial por año y región, del 1 al 2000 · GeoHistory',
    indexSub: (n) => `El mapa en ${n} años célebres, región por región. Cada página tiene un comentario sobre qué mirar, las principales potencias con sus banderas y lo que pasó ese año.`,
  },
};
const LANGS = [EN, ES];
const inLang = (html, mark) => (mark ? `<span${mark}>${html}</span>` : html);

// ---- the comments written for the pages: L.note = { 'europe-1648': { h, ps }, 'year-1648': { h: '', ps } }
for (const L of LANGS) {
  const NOTES = L.note = {};
  for (const f of fs.readdirSync(path.join(ROOT, L.notes)).filter((x) => x.endsWith('.md')).sort()) {
    for (const sec of fs.readFileSync(path.join(ROOT, L.notes, f), 'utf8').split(/^## /m).slice(1)) {
      const [top, ...rest] = sec.split('\n');
      const [key, h = ''] = top.split(' | ').map((x) => x.trim());
      if (NOTES[key]) throw new Error(`two comments for ${key}`);
      NOTES[key] = { h, ps: rest.join('\n').split(/\n\s*\n/).map((x) => x.replace(/\s+/g, ' ').trim()).filter(Boolean) };
    }
  }
}
const noteText = (t) => esc(t).replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, '<a href="$2">$1</a>');
// events of the data left out of the pages' short lists, with the reason (tools/curated/era_pages_skip.json)
const SKIP = read('tools/curated/era_pages_skip.json');
// Besides the ids listed there: scores, meteorites, births, deaths, weddings and buildings; the lines of Wikipedia's
// city and country timelines (many are cut short); most air accidents; and the states "founded" or "ended" in a
// round year before 1800, which in Wikidata nearly always stands for "in that century".
function skipped(e) {
  if (SKIP.keep.includes(e.i)) return false;
  if (e.i in SKIP.drop) return true;
  if (/^(Football:|Meteorite fall|Birth of|Death of|Marriage of)|solar eclipse/.test(e.l) || /^tpcy?\d/.test(e.i) || /\bFlight \d+/.test(e.l)) return true;
  if (/\b(built|rebuilt|completed|founded|established|incorporated|first occupied|first used|abandoned)\b/.test(e.l) && /^(tp|n)/.test(e.i)) return true;
  return /^[fxn]Q/.test(e.i) && (e.y === 1 || (e.y % 100 === 0 && e.y < 1800));
}

// ---- the site's data
const POL = read('data/polities.json').polities;
const ENT = read('data/entities.json');
const DEC = read('data/decades.json').decades;
const CEN = read('data/centuries.json').centuries;
const NOW = read('data/flags/now.json');
// names of today's countries (the flag atlas has only those some state of the map is given)
const MODERN = Object.fromEntries(read('data/base/modern.json').features.map((f) => [f.properties.iso, f.properties.n]));
const EVIDX = read('data/events/index.json').blocks;
const evCache = new Map();
function eventsOf(y) {
  const out = [], ongoing = [];
  for (const b of EVIDX) {
    if (!(b.a <= y && y <= b.b)) continue;
    if (!evCache.has(b.f)) evCache.set(b.f, read('data/events/' + b.f));
    const d = evCache.get(b.f);
    for (const e of d.events) if (e.y === y) out.push(e);
    for (const e of d.ongoing || []) if (e.y < y && (e.y2 ?? e.y) >= y) ongoing.push(e);
  }
  const seen = new Set();
  const uniq = (xs) => xs.filter((e) => !seen.has(e.i) && seen.add(e.i));
  return { events: uniq(out), ongoing: uniq(ongoing) };
}
// a description only for the years it is about (a name can stand for another regime before or after: Brazil in
// 1914 is not the Empire of Brazil of 1822 to 1889)
function about(name, y) {
  const fits = (x) => (x.from == null || x.from - 10 <= y) && (x.to == null || y <= x.to + 3);
  const gap = (x) => (x.from != null && y < x.from ? x.from - y : x.to != null && y > x.to ? y - x.to : 0);
  const p = POL.filter((x) => x.names.includes(name) && fits(x)).sort((a, b) => gap(a) - gap(b))[0];
  if (p) return { text: p.text, src: p.verified ? 'curated' : 'curatedPartly' };   // (src: a phrase of LANGS, or Wikidata)
  const e = ENT[name];
  if (e?.d && fits(e)) return { text: e.d.charAt(0).toUpperCase() + e.d.slice(1) + '.', src: 'Wikidata' };
  return null;
}
// what takes "the" in English (EN.the)
const THE = /\b(Empire|Kingdom|Union|Republic|Dynasty|Sultanate|Khanate|Caliphate|Confederation|Confederacy|States|Horde|Realm|Principality|Duchy|Emirate|Shogunate|Commonwealth|Federation|Provinces|Islands|Crown|House|Order|League|Raj|Conference|Protectorate|Mandate|Territory|Colony|Settlements|Imamate|Khaganate|Tsardom|Papal)\b/;
const norm = (t) => String(t || '').toLowerCase().replace(/^the /, '');
function today(iso, name) {
  const n = iso && (NOW.n[iso] || MODERN[iso]);
  if (!n) return null;
  if (norm(name).includes(norm(n)) || norm(n).includes(norm(name))) return null;
  return { iso, n };
}
// the today line of a listed state (see `now` above): an empire where it was ruled from; any other state the
// country that holds half of its land or more, else those that hold large parts of it; nothing when today's country
// has the state's own name (Sweden, Russia and the Russian Empire)
function todayText(s, L) {
  const n = s.now || {};
  if (n.seat || n.iso) {
    const t = today(n.seat || n.iso, s.name);
    return t ? L.t[n.seat ? 'ruledFrom' : 'mostly'](`${nowFlag(t.iso, L)} ${esc(L.land(t.iso, t.n))}`).replace(/ {2,}/g, ' ') : '';
  }
  const sp = (n.split || []).filter((i) => NOW.n[i] || MODERN[i]);
  return sp.length ? L.t.largely(L.list(sp.map((i) => `${nowFlag(i, L)} ${esc(L.land(i, NOW.n[i] || MODERN[i]))}`.trim()))) : '';
}
function nowFlag(iso, L, px = 14) {
  const r = NOW.a[iso];
  if (!r) return '';
  const k = px / r[3];
  return `<span class="nowflag" role="img" aria-label="${esc(L.t.flagOf(L.land(iso, NOW.n[iso])))}" style="width:${Math.round(r[2] * k)}px;height:${px}px;background-image:url('${L.root}data/flags/now.webp');background-size:${Math.round(1024 * k)}px auto;background-position:${-Math.round(r[0] * k)}px ${-Math.round(r[1] * k)}px"></span>`;
}
function context(y) {
  if (y >= 1500) {
    const d = DEC.find((x) => x.from <= y && y <= x.to);
    if (d) return { decade: Math.floor(y / 10) * 10, text: d.text, verified: d.verified };
  }
  const c = CEN.find((x) => x.from <= y && y <= x.to);
  if (c) return { from: c.from, to: c.to, text: c.text, verified: c.verified };
  return null;
}

// ---- drawing the maps with the site itself
function serve() {
  const srv = spawn('python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: ROOT, stdio: 'ignore' });
  return srv;
}
async function waitServer() {
  for (let i = 0; i < 100; i++) {
    try { const r = await fetch(`http://127.0.0.1:${PORT}/`); if (r.ok) return; } catch { /* not yet */ }
    await new Promise((r) => setTimeout(r, 200));
  }
  throw new Error('server did not start');
}

async function settle(page) {
  await page.evaluate(() => new Promise((res) => {
    const m = window.__geo.map.map;
    let done = false;
    const fin = () => { if (!done) { done = true; res(); } };
    m.once('idle', fin);
    m.triggerRepaint();
    setTimeout(fin, 9000);
  }));
  await page.waitForTimeout(1800);
}

async function main() {
  const force = process.argv.includes('--force');
  const years = process.argv.slice(2).filter((a) => !a.startsWith('--')).map(Number).filter(Number.isFinite);
  const todo = years.length ? years : YEARS;
  fs.mkdirSync(IMG, { recursive: true });
  fs.mkdirSync(TMP, { recursive: true });
  const srv = serve();
  const data = {};
  try {
    await waitServer();
    const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
    const ctx = await browser.newContext({ viewport: { width: 1200, height: 750 }, deviceScaleFactor: 1, colorScheme: 'light' });
    await ctx.addInitScript(() => { window.NOPAD = 1; try { localStorage.setItem('geohistory.keyOpen', 'false'); } catch {} });
    const page = await ctx.newPage();
    page.on('pageerror', (e) => console.warn('page error:', e.message));
    await page.goto(`http://127.0.0.1:${PORT}/?y=${todo[0]}&v=flat`);
    await page.waitForFunction(() => window.__geo?.map?.ready && window.__geo.state.snapDoc, null, { timeout: 120000 });
    // the map alone, edge to edge: no bars, panel, key, markers or controls
    await page.addStyleTag({ content: '.top,.timebar,.panel,.key,.badges,.map-status,.maplibregl-control-container,.warwrap,.skip{display:none!important} .stage{inset:0!important}' });
    await page.evaluate(() => { const M = window.__geo.map; M.setPadding({ top: 0, bottom: 0, left: 0, right: 0 }); M.map.resize(); M.map.setMinZoom(0); });
    for (const y of todo) {
      await page.evaluate(async (yy) => { await window.__geo.goToYear(yy); }, y);
      await page.evaluate(() => { const M = window.__geo.map; M.setEvents([]); M.setAdvance(null); M.setAdvance = () => {}; M.setWarVisible(false); });
      for (const r of REGIONS) {
        const slug = `${r.slug}-${y < 0 ? -y + 'bc' : y}`;
        const draw = force || !fs.existsSync(path.join(IMG, slug + '.webp'));
        if (draw) {
          await page.evaluate(([lo, la, z]) => { const M = window.__geo.map; M.map.setMinZoom(0); M.map.jumpTo({ center: [lo, la], zoom: z }); M.setEvents([]); }, r.view);
          await settle(page);
          await page.screenshot({ path: path.join(TMP, slug + '.png') });
        }
        const info = await page.evaluate(async ({ y: yy, shape }) => {
          const g = window.__geo, d = g.state.snapDoc;
          // today's country as the app gives it (the same module, through the page's import map)
          const { nowIsoOf, ruledFrom, landOf, landSplit } = await import('/js/prepare.js');
          // (as inRing above: the page cannot be handed a function)
          const inRing = (x, y, ring) => { let c = false; for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) { const xi = ring[i][0], yi = ring[i][1], xj = ring[j][0], yj = ring[j][1]; if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) c = !c; } return c; };
          const inShape = (x, y) => (shape.all || shape.in.some((r) => inRing(x, y, r))) && !shape.out.some((r) => inRing(x, y, r));
          // regionShare: the share of a polity's land inside the region, from points in a grid over each of its
          // polygons (about 160 a polygon, weighted by the cosine of the latitude), sampled once a year
          if (window.__sampled !== d) {
            const pts = new Map();
            for (const f of d.features) {
              const gm = f.geometry, k = f.properties.k;
              const polys = gm.type === 'Polygon' ? [gm.coordinates] : gm.type === 'MultiPolygon' ? gm.coordinates : [];
              if (!pts.has(k)) pts.set(k, []);
              const out = pts.get(k);
              for (const poly of polys) {
                let w = 180, s = 90, e = -180, n = -90;
                for (const [x, y] of poly[0]) { if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y; }
                if (!(e > w && n > s)) continue;
                const step = Math.max(0.01, Math.sqrt(((e - w) * (n - s)) / 160));
                for (let x = w + step / 2; x < e; x += step) {
                  for (let y = s + step / 2; y < n; y += step) {
                    if (inRing(x, y, poly[0]) && !poly.slice(1).some((h) => inRing(x, y, h))) out.push([x, y, step * step * Math.cos((y * Math.PI) / 180)]);
                  }
                }
              }
            }
            window.__samples = pts;
            window.__sampled = d;
          }
          const regionShare = (k, p) => {
            const ps = window.__samples.get(k) || [];
            let all = 0, inr = 0, cx = 0, cy = 0;
            for (const [x, y, w] of ps) { all += w; if (inShape(x, y)) { inr += w; cx += x * w; cy += y * w; } }
            const label = !!p.l && inShape(p.l[0], p.l[1]);
            const frac = all ? inr / all : label ? 1 : 0;
            return { frac, label, ar: (p.a || 0) * frac, at: label ? p.l : inr ? [cx / inr, cy / inr] : p.l };
          };
          const states = [], peoples = [];
          for (const gr of d.groups) {
            const ms = gr.members.map((k) => d.polities[k]);
            // a polity with its name in the region, or with half its land or 25,000 km² there
            const inside = gr.members.map((k) => ({ p: d.polities[k], ...regionShare(k, d.polities[k]) })).filter((x) => x.label || x.frac >= 0.5 || x.ar >= 25000);
            if (!inside.length) continue;
            const area = inside.reduce((a, x) => a + x.ar, 0);
            if (gr.kind === 'region') { for (const x of inside) peoples.push({ n: x.p.ln || x.p.n, a: x.ar }); continue; }
            const core = gr.kind === 'empire' ? (ms.find((p) => p.core) || ms[0]) : ms[0];
            const big = inside.reduce((a, x) => (x.ar > a.ar ? x : a));
            const f = g.flagFor(core.n, yy);
            // today: an empire where it was ruled from (its power's country); a state ruled from elsewhere by its own
            // land over the years (Egypt in 1914 is Egypt, not the United Kingdom); any other state by its land in
            // this year, measured below for the states the page lists
            const now = gr.kind === 'empire' ? { seat: gr.iso || null } : ruledFrom(ms[0]) ? { iso: landOf(ms[0]), split: landSplit(ms[0].n) } : null;
            states.push({ name: gr.kind === 'empire' && ms.length > 1 ? gr.name : (ms[0].ln || ms[0].n), key: ms[0].n, kind: gr.kind, flagName: core.n,
              flag: f ? f.id : null, flagFile: f ? f.file : null, area, total: gr.area,
              // the small flag after its name on the map (js/prepare.js chipOf)
              chip: (gr.kind === 'empire' ? gr.iso : nowIsoOf(ms[0], gr)) || null, now, k: now ? null : gr.members[0], parts: inside.length, at: big.at });
          }
          states.sort((a, b) => b.area - a.area);
          // a state's land in this year by today's countries (the grid points above, by area), as the panel's
          // (js/main.js nowOfLand): the country with half of it or more, else those with a sixth or more (or a
          // tenth, at most three) when together they hold half, else none; one too small for the grid keeps the
          // country of its power, as its small flag
          if (!window.__modern) {
            const fc = await (await fetch('/data/base/modern.json')).json();
            window.__modern = fc.features.map((f) => {
              const gm = f.geometry, polys = gm.type === 'Polygon' ? [gm.coordinates] : gm.type === 'MultiPolygon' ? gm.coordinates : [];
              let w = 180, s = 90, e = -180, n = -90;
              for (const poly of polys) for (const [x, y] of poly[0]) { if (x < w) w = x; if (x > e) e = x; if (y < s) s = y; if (y > n) n = y; }
              return { iso: f.properties.iso, bb: [w, s, e, n], polys };
            });
          }
          const modernAt = (x, y) => window.__modern.find((m) => x >= m.bb[0] && x <= m.bb[2] && y >= m.bb[1] && y <= m.bb[3]
            && m.polys.some((poly) => inRing(x, y, poly[0]) && !poly.slice(1).some((h) => inRing(x, y, h))))?.iso || null;
          for (const st of states.slice(0, 8)) {
            if (st.k == null) continue;
            const c = new Map();
            let tot = 0;
            for (const [x, y, w] of window.__samples.get(st.k) || []) { const iso = modernAt(x, y); if (iso) { c.set(iso, (c.get(iso) || 0) + w); tot += w; } }
            const sh = [...c.entries()].sort((a, b) => b[1] - a[1]);
            if (!tot) { st.now = { iso: st.chip }; continue; }
            if (sh[0][1] / tot >= 0.5) { st.now = { iso: sh[0][0] }; continue; }
            const take = (min) => sh.filter(([, v]) => v / tot >= min).slice(0, 3);
            let out = take(1 / 6);
            if (out.reduce((a, [, v]) => a + v, 0) / tot < 0.5) out = take(0.1);
            st.now = { split: out.reduce((a, [, v]) => a + v, 0) / tot >= 0.5 ? out.map(([i]) => i) : [] };
          }
          for (const st of states) delete st.k;
          peoples.sort((a, b) => b.a - a.a);
          const s = g.state.snap;
          return { snapYear: d.year, src: s?.src || '', cs: !!s?.cs, states, peoples: peoples.slice(0, 12) };
        }, { y, shape: r.shape });
        // the close-up: the largest state, nearer
        const top = info.states.slice(0, 15).find((s) => s.flag) || info.states[0];
        if (top?.at) {
          if (draw) {
            await page.evaluate(([c, z]) => window.__geo.map.map.jumpTo({ center: c, zoom: z }), [top.at, Math.min(6, r.view[2] + 1.7)]);
            await settle(page);
            await page.screenshot({ path: path.join(TMP, slug + '-detail.png'), clip: { x: 300, y: 175, width: 600, height: 400 } });
          }
          if (fs.existsSync(path.join(IMG, slug + '-detail.webp')) || draw) info.detail = top.key;
        }
        data[slug] = { y, region: r, info };
        console.log(slug, info.states.length, 'states', info.peoples.length, 'peoples');
      }
    }
    await browser.close();
  } finally {
    srv.kill();
  }
  // WebP: the map (1200 x 750), a thumbnail (480 x 300) and the close-up (600 x 400)
  execFileSync('python3', ['-c', `
import glob, os, sys
from PIL import Image
tmp, out = sys.argv[1], sys.argv[2]
for f in glob.glob(os.path.join(tmp, '*.png')):
    name = os.path.basename(f)[:-4]
    im = Image.open(f).convert('RGB')
    im.save(os.path.join(out, name + '.webp'), 'WEBP', quality=82, method=6)
    if not name.endswith('-detail'):
        im.resize((480, 300), Image.LANCZOS).save(os.path.join(out, name + '-thumb.webp'), 'WEBP', quality=78, method=6)
    os.remove(f)
`, TMP, IMG], { stdio: 'inherit' });
  fs.rmSync(TMP, { recursive: true, force: true });
  // the pages, in each language: those built now, and (for links, the index and the sitemap) all that exist
  const built = new Date().toISOString().slice(0, 10);
  const manifests = {};
  for (const L of LANGS) {
    const out = path.join(ROOT, L.dir);
    fs.mkdirSync(out, { recursive: true });
    const manifestPath = path.join(out, 'pages.json');
    const manifest = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, 'utf8')) : {};
    const was = Object.fromEntries(Object.entries(manifest).map(([k, m]) => [k, m.built]));
    for (const [slug, d] of Object.entries(data)) manifest[slug] = { y: d.y, region: d.region.slug, title: L.t.title(L.regions[d.region.slug].name, L.fy(d.y)), built, lead: lead(d, L) };
    // (a page that says what it said before keeps its date: only its stylesheet's version is new)
    const same = (t) => t.replace(/page\.css\?v=\w+/, '');
    for (const [slug, d] of Object.entries(data)) {
      const p = path.join(out, slug + '.html'), old = fs.existsSync(p) ? fs.readFileSync(p, 'utf8') : '';
      let html = '';
      if (was[slug]) { manifest[slug].built = was[slug]; html = pageHtml(slug, d, manifest, L); }
      if (same(html) !== same(old)) { manifest[slug].built = built; html = pageHtml(slug, d, manifest, L); }
      fs.writeFileSync(p, html);
    }
    fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 1));
    fs.writeFileSync(path.join(out, 'index.html'), indexHtml(manifest, L));
    manifests[L.code] = manifest;
    console.log(`${L.dir}: ${Object.keys(data).length} built, ${Object.keys(manifest).length} in all`);
  }
  sitemap(manifests);
  if (noSpanish.size) console.log(`no Spanish in es_era_texts.json for ${noSpanish.size}:`, [...noSpanish].slice(0, 40));
}

function lead(d, L) {
  const st = d.info.states;
  const rg = L.regions[d.region.slug];
  const names = st.slice(0, 3).map((s) => L.the(L.name(s.name)));
  if (!st.length) return L.t.leadNone(rg.in, L.fy(d.y));
  const where = d.region.slug === 'world' ? '' : L.t.withLand(rg.in);
  return L.t.lead(L.fy(d.y), st.length, where, names, L.list);
}

// `file`: the page's file name, the same in pages/ and es/pages/ (for the links between the two languages)
function head({ title, desc, canonical, image, css, ld = null, L, file }) {
  return `<!doctype html>
<html lang="${L.code}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="object-src 'none'; base-uri 'self'; form-action 'self'">
  <title>${esc(title)}</title>
  <meta name="description" content="${esc(desc)}">
  <link rel="canonical" href="${canonical}">
${LANGS.map((x) => `  <link rel="alternate" hreflang="${x.code}" href="${x.url}${file}">`).join('\n')}
  <meta property="og:type" content="article">
  <meta property="og:site_name" content="GeoHistory">
  <meta property="og:title" content="${esc(title)}">
  <meta property="og:description" content="${esc(desc)}">
  <meta property="og:url" content="${canonical}">
  <meta property="og:image" content="${image}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:image" content="${image}">
  <link rel="icon" type="image/png" sizes="32x32" href="${L.root}assets/favicon-32.png">
  <link rel="icon" type="image/svg+xml" href="${L.root}assets/icon.svg">
  <link rel="apple-touch-icon" href="${L.root}assets/apple-touch-icon.png">
  <link rel="stylesheet" href="${L.root}css/page.css?v=${css}">${ld ? `
  <script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>` : ''}
  <script defer src="${L.root}analytics.js"></script>
</head>`;
}
// the map (../), the guides, about.html and the rest are the same links from pages/ and es/pages/: each language's own
const topBar = (cur, L, file) => `<header class="top"><div class="in"><a class="logo" href="../"><img src="${L.root}assets/icon.svg" alt="" width="28" height="28">GeoHistory</a><nav aria-label="${L.t.site}"><a href="../guides/index.html">${L.t.guides}</a><a href="index.html"${cur === 'index' ? ' aria-current="page"' : ''}>${L.t.erasRegions}</a><a href="../about.html">${L.t.about}</a><a href="../contact.html">${L.t.contact}</a><a class="lang" href="${L.other.href}${file}" hreflang="${L.other.code}" lang="${L.other.code}" title="${L.other.title}">${L.other.label}</a><a class="cta" href="../">${L.t.openMap}</a></nav></div></header>`;
const footer = (L) => `<footer><a href="../">${L.t.theMap}</a><a href="../guides/index.html">${L.t.guides}</a><a href="index.html">${L.t.erasRegions}</a><a href="../sources.html">${L.t.sources}</a><a href="../about.html">${L.t.about}</a><a href="../contact.html">${L.t.contact}</a><a href="../privacy.html">${L.t.privacy}</a><a href="../terms.html">${L.t.terms}</a></footer>`;
// room for an ad, shown only when ads are switched on (analytics.js fills it and adds body class "ads")
const adSlot = (id) => `<div class="ad-slot" data-slot="${id}" aria-hidden="true"></div>`;

function sourceNote(info, L) {
  if (info.src === 'clio') return L.t.borders.clio;
  if (info.cs) return L.t.borders.cs(info.snapYear);
  return L.t.borders.hb(L.fy(info.snapYear));
}

function pageHtml(slug, d, manifest, L) {
  const { y, region: r, info } = d;
  const rg = L.regions[r.slug];
  const fy = (yy) => L.fy(yy);
  const file = slug + '.html';
  const title = L.t.title(rg.name, fy(y));
  const canonical = `${L.url}${file}`;
  const mapUrl = `../?y=${y}&v=flat&at=${r.view.join(',')}`;
  const st = info.states.slice(0, 8);
  const ev = eventsOf(y);
  const inBox = (e) => e.lo != null && !skipped(e) && inShape(r.shape, e.lo, e.la);
  const nt = L.note[slug];
  if (!nt) throw new Error(`no comment for ${slug} in ${L.notes}`);
  const minor = (e) => ['birth', 'death', 'founding', 'culture'].includes(e.t);
  const byS = (a, b) => (b.s || 0) - (a.s || 0);
  const here = ev.events.filter(inBox);
  const evs = [...here.filter((e) => !minor(e)).sort(byS), ...here.filter(minor).sort(byS).slice(0, 3)].slice(0, 8);
  const ong = ev.ongoing.filter(inBox).filter((e) => e.t === 'war').sort(byS).slice(0, 4);
  const ctx = context(y);
  const leadText = lead(d, L);
  const desc = L.t.desc(title, st.length ? L.list(st.slice(0, 3).map((s) => L.the(L.name(s.name)))) : '');
  const powers = st.map((s) => {
    const ab = about(s.name, y) || about(s.flagName, y) || (s.kind !== 'empire' ? about(s.key, y) : null);
    const td = todayText(s, L);
    return `<li class="power">
      <div class="ph">${s.flag ? `<img src="${L.root}data/flags/w/${s.flag}.webp" alt="${esc(L.t.flagIn(L.name(s.flagName), fy(y)))}" width="45" height="30" loading="lazy" decoding="async">` : ''}
        <div><h3${L.mark(L.name(s.name), s.name)}>${esc(L.name(s.name))}</h3><p class="meta">${s.kind === 'empire' && s.parts > 1 ? L.t.empireParts(s.parts) : ''}${L.t.inAll(L.area(s.total))}${td ? `; ${td}` : ''}</p></div></div>
      ${ab ? `<p>${inLang(esc(L.text(ab.text)), L.mark(L.text(ab.text), ab.text))} <span class="src">${esc(L.t[ab.src] || ab.src)}</span></p>` : ''}
      <p class="go"><a href="../?y=${y}&v=flat&c=${encodeURIComponent(s.key)}">${esc(L.t.onMap(L.name(s.name)))}</a></p>
    </li>`;
  }).join('\n');
  const peoples = !st.length || st.length < 3 ? info.peoples.slice(0, 10).map((p) => esc(p.n)) : [];
  const evText = (e) => { const x = { l: e.l, d: SKIP.text[e.i] || e.d }, [l, dd] = L.event(x); return inLang(`<b>${esc(l)}</b>${dd ? ` · ${esc(dd)}` : ''}`, L.code === 'es' && noSpanish.has(`${x.l} · ${x.d || ''}`) ? ' lang="en"' : ''); };
  const evList = (xs) => xs.map((e) => `<li><span class="when">${esc(L.fdate(e))}</span><span class="what">${evText(e)} <span class="kind">${esc(L.types[e.t] || L.types.other)}</span> <a href="../?y=${e.y}&v=flat&e=${encodeURIComponent(e.i)}">${L.t.eventOnMap}</a></span></li>`).join('\n');
  const top = info.states.find((s) => s.key === info.detail) || null;
  const topName = top ? L.name(top.name) : '';
  const others = (key, val) => Object.entries(manifest).filter(([, m]) => m[key] === val).sort((a, b) => (key === 'region' ? a[1].y - b[1].y : REGIONS.findIndex((x) => x.slug === a[1].region) - REGIONS.findIndex((x) => x.slug === b[1].region)));
  const sameRegion = others('region', r.slug);
  const idx = sameRegion.findIndex(([s]) => s === slug);
  const prev = sameRegion[idx - 1], next = sameRegion[idx + 1];
  const td = top ? today(top.chip, top.name) : null;
  // what the small flag after the name stands for: where an empire was ruled from; for a state, the country most
  // of its land is in now when it is that one
  const tdWhat = !td ? '' : top.kind === 'empire' ? L.t.ruledFromHere : top.now?.iso === td.iso ? L.t.mostLandNow : '';
  const built = manifest[slug]?.built || new Date().toISOString().slice(0, 10);
  const ld = [
    { '@context': 'https://schema.org', '@type': 'Article', headline: title, description: desc, image: [`${SITE}pages/img/${slug}.webp`], mainEntityOfPage: canonical,
      datePublished: built, dateModified: built, author: { '@type': 'Organization', name: 'GeoHistory', url: SITE }, publisher: { '@type': 'Organization', name: 'GeoHistory', url: SITE },
      about: { '@type': 'Place', name: rg.place }, temporalCoverage: String(y) },
    { '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'GeoHistory', item: L.home },
      { '@type': 'ListItem', position: 2, name: L.t.erasRegions, item: `${L.url}index.html` },
      { '@type': 'ListItem', position: 3, name: title, item: canonical }] },
  ];
  const regionName = (m) => esc(L.regions[m.region].name);
  return `${head({ title: L.t.headTitle(title), desc, canonical, image: `${SITE}pages/img/${slug}.webp`, css: hash('css/page.css'), ld, L, file })}
<body>
${topBar('page', L, file)}
<main class="wrap era">
  <nav class="crumbs" aria-label="${L.t.breadcrumb}"><a href="../">${L.t.map}</a><span aria-hidden="true">/</span><a href="index.html">${L.t.erasRegions}</a><span aria-hidden="true">/</span><span>${esc(title)}</span></nav>
  <h1>${esc(title)}</h1>
  <p class="sub">${esc(leadText)}</p>
  <p class="actions"><a class="button" href="${mapUrl}">${esc(L.t.openYear(fy(y)))}</a>${prev ? `<a class="button ghost" href="${prev[0]}.html">← ${esc(fy(prev[1].y))}</a>` : ''}${next ? `<a class="button ghost" href="${next[0]}.html">${esc(fy(next[1].y))} →</a>` : ''}</p>
  <figure class="mapfig"><a href="${mapUrl}"><img src="${L.img}${slug}.webp" width="1200" height="750" alt="${esc(L.t.mapAlt(rg.of, fy(y), st.length ? L.list(st.slice(0, 5).map((s) => L.the(L.name(s.name)))) : ''))}" fetchpriority="high"></a>
    <figcaption>${esc(sourceNote(info, L))} ${esc(L.t.clickMap(fy(y)))}</figcaption></figure>
  <section class="eranote"><h2>${esc(nt.h)}</h2>${nt.ps.map((p) => `<p>${noteText(p)}</p>`).join('')}</section>
  ${adSlot('era-top')}
  ${st.length ? `<section>
    <h2>${L.t.powers}</h2>
    <p>${esc(L.t.powersText(r.slug === 'world' ? '' : L.t.withLand(rg.in), fy(y), fy(info.snapYear)))}</p>
    <ol class="powers">
${powers}
    </ol>
  </section>` : ''}
  ${peoples.length ? `<section><h2>${L.t.peoples}</h2><p>${L.t.peoplesText(esc(rg.of), L.list(peoples))}</p></section>` : ''}
  ${top && info.detail ? `<section class="closeup">
    <figure><img src="${L.img}${slug}-detail.webp" width="600" height="400" alt="${esc(L.t.closeAlt(topName, fy(y)))}" loading="lazy" decoding="async"></figure>
    <div><h2>${esc(L.t.closeUp(topName))}</h2>
      <p>${esc(L.t.closeText(topName, fy(y), !!top.flag, td ? L.land(td.iso, td.n) : '', tdWhat))}</p>
      <p><a href="../?y=${y}&v=flat&c=${encodeURIComponent(top.key)}">${esc(L.t.openState(topName, fy(y)))}</a>${L.t.openStateFor}</p></div>
  </section>` : ''}
  <section>
    <h2>${esc(L.t.happened(fy(y)))}</h2>
    ${evs.length ? `<ul class="evs">\n${evList(evs)}\n</ul>` : `<p>${esc(L.t.noEvent(rg.in, fy(y)))}</p>`}
    ${ong.length ? `<h3>${L.t.ongoing}</h3><ul class="evs">\n${evList(ong)}\n</ul>` : ''}
    <p class="note">${L.t.eventsNote}</p>
  </section>
  ${ctx ? `<section><h2>${esc(L.t.wider(ctx, fy))}</h2><p>${inLang(esc(L.text(ctx.text)), L.mark(L.text(ctx.text), ctx.text))} <span class="src">${ctx.verified ? L.t.curated : L.t.curatedUnverified}</span></p></section>` : ''}
  <section class="more">
    <h2>${L.t.more}</h2>
    <p class="chips">${sameRegion.map(([s, m]) => (s === slug ? `<span aria-current="page">${esc(fy(m.y))}</span>` : `<a href="${s}.html">${esc(fy(m.y))}</a>`)).join('')}</p>
    <p class="chips">${others('y', y).map(([s, m]) => (s === slug ? `<span aria-current="page">${regionName(m)}</span>` : `<a href="${s}.html">${regionName(m)}</a>`)).join('')}</p>
  </section>
  ${adSlot('era-bottom')}
  <p class="note">${esc(L.t.pageNote(fy(info.snapYear)))} <a href="../about.html">${L.t.whereFrom}</a>.</p>
  ${footer(L)}
</main>
</body>
</html>
`;
}

function indexHtml(manifest, L) {
  const years = [...new Set(Object.values(manifest).map((m) => m.y))].sort((a, b) => a - b);
  const title = L.t.erasRegions;
  const file = 'index.html';
  const rows = years.map((y) => {
    const cards = REGIONS.map((r) => {
      const slug = `${r.slug}-${y < 0 ? -y + 'bc' : y}`;
      if (!manifest[slug]) return '';
      return `<li><a class="tile" href="${slug}.html"><img src="${L.img}${slug}-thumb.webp" width="480" height="300" alt="" loading="lazy" decoding="async"><span>${esc(L.regions[r.slug].name)}</span></a></li>`;
    }).join('');
    return `<section class="yr"><h2 id="y${y}">${esc(L.fy(y))}</h2>${L.note['year-' + y] ? `<p class="blurb">${noteText(L.note['year-' + y].ps[0])}</p>` : ''}<ul class="tiles">${cards}</ul></section>`;
  }).join('\n');
  return `${head({ title: L.t.indexTitle || `${title} · GeoHistory`, desc: L.t.indexDesc, canonical: `${L.url}${file}`, image: `${SITE}assets/share.png`, css: hash('css/page.css'), L, file })}
<body>
${topBar('index', L, file)}
<main class="wrap era">
  <h1>${title}</h1>
  <p class="sub">${L.t.indexSub(years.length)}</p>
  <p class="chips">${years.map((y) => `<a href="#y${y}">${esc(L.fy(y))}</a>`).join('')}</p>
  ${adSlot('index-top')}
${rows}
  ${footer(L)}
</main>
</body>
</html>
`;
}

// the English pages, in place of those listed before (the Spanish ones are in the Spanish site's own sitemap,
// tools/build_es_repo.py); the other pages of the site are kept as the sitemap lists them
function sitemap(manifests) {
  const p = path.join(ROOT, 'sitemap.xml');
  let s = fs.readFileSync(p, 'utf8').replace(/\n  <url><loc>[^<]*\/pages\/[^<]*<\/loc>(?:<lastmod>[^<]*<\/lastmod>)?<\/url>/g, '');
  const urls = LANGS.filter((L) => L.code === 'en').flatMap((L) => [`  <url><loc>${L.url}index.html</loc></url>`,
    ...Object.entries(manifests[L.code]).sort().map(([slug, m]) => `  <url><loc>${L.url}${slug}.html</loc><lastmod>${m.built}</lastmod></url>`)]);
  s = s.replace('</urlset>', urls.join('\n') + '\n</urlset>');
  fs.writeFileSync(p, s);
}

main().catch((e) => { console.error(e); process.exit(1); });
