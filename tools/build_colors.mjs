// Step 4d (after data/ranks.json): write data/colorplan.json, the colour each power keeps from one map to the next.
//
//   node tools/build_colors.mjs            write data/colorplan.json
//   node tools/build_colors.mjs --dry      only measure (also: --none, the map without a plan; --k N, the years a
//                                          power waits before it goes back to its own colour)
//
// The map chooses the colours of each year afresh (js/groups.js colorGroups): the larger powers first, each its own
// first colour unless a neighbour that chose before it has one too close. Alone, that made a power whose colour a
// neighbour took change colour for as long as they bordered, and change back when the border went: between 1700 and
// today 762 whole countries changed colour from one year to the next, 143 of them back again within five years.
//
// This walks every map from the first to today, in order, with the map's own code (js/data.js, js/prepare.js), and
// plans the colours as a viewer sees them one year after another:
//   - a power keeps the colour it had on the map before as long as no neighbour that chooses before it has one too
//     close (or the same);
//   - a power that must give up its colour, or that is new, takes the first of its own colours (then the palette's,
//     nearest its first) that no neighbour has or keeps, so that it does not push a neighbour off its colour in turn;
//   - a power away from its own first colour goes back to it once that has been clear on all sides for K years
//     (no neighbour of any rank has it or one too close), so it never pushes a neighbour off.
// The plan records, for each power, from which year it tries which colour first. The map tries it before the power's
// own colours (js/prepare.js plannedColor) and otherwise chooses exactly as before, so a year always gets the same
// colours, whatever year was shown before, and a power only changes colour where this walk changed it.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DATA = path.join(ROOT, 'data');
const args = process.argv.slice(2);
const DRY = args.includes('--dry') || args.includes('--none');
const NONE = args.includes('--none');
const K = args.includes('--k') ? Number(args[args.indexOf('--k') + 1]) : 25;
const F = args.includes('--f') ? Number(args[args.indexOf('--f') + 1]) : 0.25;
// a power that is not on a map for a while (a gap in the data) comes back in its colour within this many years
const RECALL = 50;

// the map's loaders read data/ with fetch: here they read the files
globalThis.fetch = async (url) => {
  const t = fs.readFileSync(decodeURIComponent(new URL(url).pathname), 'utf8');
  return { ok: true, status: 200, json: async () => JSON.parse(t) };
};
const data = await import(path.join(ROOT, 'js', 'data.js'));
const prep = await import(path.join(ROOT, 'js', 'prepare.js'));
const { attachGroups, fillCandidates, colorOrder, chooseColor, clearOf, hexDist, PALETTE } = await import(path.join(ROOT, 'js', 'groups.js'));

await data.loadBordersIndex();
const [powers, emp, fc, rk] = await Promise.all([data.loadPowers(), data.loadEmpires(), data.getJSON('flags/colors.json'), data.loadRanks()]);
prep.setFlagColors(fc);
prep.setRanks(rk);
let plan = {};                   // power key -> [[from year, colour or null], ...]

const MAX_YEAR = new Date().getFullYear();
const [clioFrom] = data.clioRange();
// the years to look at: every stored map before the yearly maps, then every year (memberships are dated by year,
// so the groups can change in a year that keeps its map)
const years = [...data.storedYears().filter((y) => y < clioFrom)];
for (let y = clioFrom; y <= MAX_YEAR; y++) if (y !== 0) years.push(y);

const candsOf = (g) => fillCandidates(g.pk || g.name, powers[g.pk]?.color, g.iso ? fc.c[g.iso] : null);
// a power's colour is remembered by its key; each of its groups' by 'power key|group name' (a kingdom or dependency
// drawn apart, the West Franks of the Carolingian Empire, keeps its own colour where the power's is not clear for it)
const gkOf = (g) => g.pk + '|' + g.name;
let last;                        // key -> { c: colour on the last map it was on, y: that map's year }
let freeSince;                   // power key -> the year since which its own first colour is free (see below)
let mainName;                    // power key -> the name of its largest group on the last map it was on
let noHome = new Map();          // power key -> [[from, to], ...]: years in which it does not go back (see the end)
const keep = (k, y) => { const l = last.get(k); return l && y - l.y <= RECALL ? l.c : null; };
const homeHeld = (pk, y) => (noHome.get(pk) || []).some(([a, b]) => y >= a && y <= b);
// the other groups of a power whose name no other group of it has on the map: they keep colours of their own
// (groups of the same name, the pieces of an empire drawn apart, try the power's colour first, as the map does)
const ownKeys = (gs, mainOf) => {
  const n = new Map();
  gs.forEach((g, i) => {
    if (g.kind === 'region' || !g.pk || mainOf.get(g.pk) === i || g.name === gs[mainOf.get(g.pk)].name) return;
    n.set(gkOf(g), (n.get(gkOf(g)) || 0) + 1);
  });
  return new Set([...n].filter(([, c]) => c === 1).map(([k]) => k));
};
const current = (k) => { const r = plan[k]; return r ? r[r.length - 1][1] : null; };
const largest = (gs) => {        // power key -> its largest group (the one with the power's rank, js/prepare.js)
  const m = new Map();
  gs.forEach((g, i) => { if (g.kind !== 'region' && g.pk && !(m.has(g.pk) && gs[m.get(g.pk)].carea >= g.carea)) m.set(g.pk, i); });
  return m;
};

const why = new Map();           // key -> why its colour changes on this map (for --list)
/** The colours of one map as planned (see the top of this file), by group index. */
function planMap(doc, y) {
  const gs = doc.groups, adj = doc.adj;
  const cands = gs.map((g) => (g.kind === 'region' ? null : candsOf(g)));
  const mainOf = largest(gs), apart = ownKeys(gs, mainOf);
  // the colour a group had on the map before
  const mainKept = (h) => (mainName.get(h.pk) !== h.name ? keep(gkOf(h), y) : null) ?? keep(h.pk, y);
  const keptOf = (j) => { const h = gs[j]; return !h.pk ? null : mainOf.get(h.pk) === j ? mainKept(h) : apart.has(gkOf(h)) ? keep(gkOf(h), y) : null; };
  const pick = new Map();
  why.clear();
  for (const i of colorOrder(gs, cands)) {
    const g = gs[i], own = cands[i], pk = g.pk;
    const nb = [...(adj.get(i) || [])].filter((j) => cands[j] != null);
    const earlier = nb.filter((j) => pick.has(j)).map((j) => pick.get(j));
    // what the neighbours that choose later would keep
    const later = nb.filter((j) => !pick.has(j) && keptOf(j)).map((j) => [keptOf(j), gs[j].carea || 0]);
    const clearAll = (c) => clearOf(c, earlier) && clearOf(c, later.map((l) => l[0]));
    // a colour it may take although neighbours that choose later keep one too close: they are small beside it
    const pushes = (c) => later.reduce((s, [o, a]) => s + (clearOf(c, [o]) ? 0 : a), 0);
    const takes = (c) => clearOf(c, earlier) && pushes(c) <= F * (g.carea || 0);
    const rest = () => PALETTE.filter((x) => !own.includes(x)).sort((a, b) => hexDist(a, own[0]) - hexDist(b, own[0]));
    // a colour given up, or a first one: the first of its own (then the palette's) that no neighbour has or keeps
    const fresh = () => own.find((x) => clearAll(x) || takes(x)) ?? rest().find(clearAll) ?? chooseColor(own, earlier);
    const pushedBy = (pv) => 'pushed by ' + gs[nb.find((j) => pick.has(j) && !clearOf(pv, [pick.get(j)]))]?.name;
    let c;
    if (!pk) c = chooseColor(own, earlier);
    else if (mainOf.get(pk) !== i) {
      // another group of a power: the colour it had if that is still clear, else the power's (as the map tries it
      // first) if that is
      const m = pick.get(mainOf.get(pk)) ?? keep(pk, y) ?? own[0];
      const ps = keep(gkOf(g), y);
      if (!apart.has(gkOf(g))) c = chooseColor([m, ...own.filter((x) => x !== m)], earlier);
      else if (ps && clearOf(ps, earlier)) c = ps;
      else if (clearOf(m, earlier)) c = m;
      else { c = fresh(); why.set(gkOf(g), ps ? pushedBy(ps) : 'new'); }
    } else {
      const pv = mainKept(g);
      const fs0 = freeSince.get(pk);
      if (pv && pv !== own[0] && fs0 != null && y - fs0 >= K && !homeHeld(pk, y) && takes(own[0])) { c = own[0]; why.set(pk, 'home'); }
      else if (pv && clearOf(pv, earlier)) c = pv;
      else { c = fresh(); why.set(pk, pv ? pushedBy(pv) : 'new'); }
    }
    pick.set(i, c);
  }
  return { pick, mainOf, cands, apart };
}

const t0 = Date.now();
const opt = { emp, powers, dark: false };
// the sketch maps before the yearly maps keep their groups within a map (checked here every 250 years)
for (let i = 0; i < years.length; i++) {
  const y = years[i];
  if (y >= clioFrom) break;
  const s = data.snapshotFor(y);
  const d = await data.loadSnapshot(s);
  const sig0 = attachGroups(d, emp, y).sig;
  for (let z = y + 250; z < (years[i + 1] ?? clioFrom); z += 250) {
    if (attachGroups(d, emp, z).sig !== sig0) console.warn(`groups change within the sketch map of ${y} (at ${z}): not planned there`);
  }
}
let timeline, points, mismatch;
async function walk() {
plan = {};
prep.setColorPlan({ p: plan });  // the map reads the plan as it grows
last = new Map(); freeSince = new Map(); mainName = new Map();
timeline = [];                   // [year, Map(key -> [colour, own first, size, other group]), why] at every change
points = 0; mismatch = 0;
let doc = null, snapY = null, groupSig = null;
for (const y of years) {
  const snap = data.snapshotFor(y);
  if (!snap) continue;
  if (snap.y !== snapY) { doc = await data.loadSnapshot(snap); snapY = snap.y; }
  else if (attachGroups(doc, emp, y).sig === groupSig) continue;
  points++;
  let pick = null;
  if (!NONE) {
    prep.prepareDoc(doc, { ...opt, year: y });            // the groups, their neighbours and ranks
    const r = planMap(doc, y);
    pick = r.pick;
    // what the map is to try first: a power its colour unless that is its own first; another group of it its own
    // unless that is the power's
    const put = (k, want) => { if (want !== current(k)) (plan[k] ||= []).push([y, want]); };
    for (const [pk, i] of r.mainOf) put(pk, pick.get(i) === r.cands[i][0] ? null : pick.get(i));
    doc.groups.forEach((g, i) => {
      if (g.kind === 'region' || !g.pk || r.mainOf.get(g.pk) === i) return;
      put(gkOf(g), !r.apart.has(gkOf(g)) || pick.get(i) === pick.get(r.mainOf.get(g.pk)) ? null : pick.get(i));
    });
  }
  prep.prepareDoc(doc, { ...opt, year: y });              // as the map draws it, with the plan
  groupSig = doc._olSig;
  const gs = doc.groups;
  const pos = new Map(colorOrder(gs, gs.map((g) => (g.kind === 'region' ? null : 1))).map((i, k) => [i, k]));
  const shown = new Map();
  const mainOf = largest(gs), apart = ownKeys(gs, mainOf);
  gs.forEach((g, i) => {
    if (g.kind === 'region') return;
    if (pick && pick.get(i) !== g.color) mismatch++;
    if (g.pk && apart.has(gkOf(g))) last.set(gkOf(g), { c: g.color, y });
  });
  for (const [pk, i] of mainOf) {
    const g = gs[i];
    const o = candsOf(g)[0];
    shown.set(pk, [g.color, o, g.carea || 0]);
    last.set(pk, { c: g.color, y });
    last.set(gkOf(g), { c: g.color, y });
    mainName.set(pk, g.name);
    // its own first colour free: no neighbour that chooses before it has it (or one too close), and those that choose
    // after it and have it are small beside it
    const nbs = [...(doc.adj.get(i) || [])].filter((j) => gs[j].kind !== 'region');
    const before = nbs.filter((j) => (pos.get(j) ?? -1) < pos.get(i)).map((j) => gs[j].color);
    const after = nbs.filter((j) => (pos.get(j) ?? -1) > pos.get(i) && !clearOf(o, [gs[j].color])).reduce((s, j) => s + (gs[j].carea || 0), 0);
    if (g.color !== o && clearOf(o, before) && after <= F * (g.carea || 0)) { if (!freeSince.has(pk)) freeSince.set(pk, y); } else freeSince.delete(pk);
  }
  for (const pk of [...freeSince.keys()]) if (!mainOf.has(pk)) freeSince.delete(pk);
  // the other groups of a power (its kingdoms and dependencies drawn apart), and groups without a power key
  gs.forEach((g, i) => {
    if (g.kind === 'region' || (g.pk && mainOf.get(g.pk) === i)) return;
    const key = g.pk ? gkOf(g) : '|' + g.name;
    if (!shown.has(key)) shown.set(key, [g.color, g.color, g.carea || 0, 1]);
  });
  timeline.push([y, shown, new Map(why)]);
}
}
// A power that goes back to its own colour and has to give it up again within five years (a neighbour comes or
// changes) does not go back then: the walk is made again without those returns, until there are none.
for (let round = 0; round < 6; round++) {
  await walk();
  let n = 0;
  for (let k = 1; k < timeline.length; k++) {
    const [y, cur, w] = timeline[k], [, prev] = timeline[k - 1];
    for (const [pk, [c]] of cur) {
      if (w.get(pk) !== 'home') continue;
      for (let m = k + 1; m < timeline.length && timeline[m][0] <= y + 5; m++) {
        const q = timeline[m][1].get(pk);
        if (q && q[0] !== c) { if (!noHome.has(pk)) noHome.set(pk, []); noHome.get(pk).push([y, timeline[m][0]]); n++; break; }
      }
    }
  }
  if (!n || NONE) break;
}

// ---- what it does: colour changes from one map to the next, of the same power on both
function measure(from, to) {
  let n = 0, back = 0, area = 0, offA = 0, allA = 0, other = 0;
  for (let k = 1; k < timeline.length; k++) {
    const [y, cur] = timeline[k], [, prev] = timeline[k - 1];
    const span = (timeline[k + 1]?.[0] ?? MAX_YEAR + 1) - y;
    if (y >= from && y <= to) {
      for (const [pk, [c, o, a, sub]] of cur) {
        if (!sub) { allA += a * span; if (c !== o) offA += a * span; }
        const p = prev.get(pk);
        if (!p || p[0] === c) continue;
        if (sub) { other++; continue; }
        n++; area += a;
        // back to the colour before within five years
        for (let m = k + 1; m < timeline.length && timeline[m][0] <= y + 5; m++) {
          const q = timeline[m][1].get(pk);
          if (q && q[0] === p[0]) { back++; break; }
        }
      }
    }
  }
  return `${n} changes (${back} back within 5 years; ${(area / 1e6).toFixed(0)} M km² changing; ${other} of other groups), ` +
    `${(100 * offA / allA).toFixed(1)}% of the coloured land away from its own first colour`;
}
console.log(`${points} maps in ${((Date.now() - t0) / 1000).toFixed(0)} s` + (NONE ? ' (no plan)' : `, K ${K}; ${mismatch} groups the map colours otherwise than planned`));
console.log('  before 1700:', measure(-200000, 1699));
console.log('  1700–today: ', measure(1700, MAX_YEAR));

if (args.includes('--list')) {
  const from = Number(args[args.indexOf('--list') + 1]);
  const rows = [];
  for (let k = 1; k < timeline.length; k++) {
    const [y, cur, w] = timeline[k], [, prev] = timeline[k - 1];
    if (y < from) continue;
    for (const [pk, [c, o, a]] of cur) { const p = prev.get(pk); if (p && p[0] !== c) rows.push([a, y, pk, p[0], c, c === o ? 'own' : '', w.get(pk) || '']); }
  }
  rows.sort((a, b) => b[0] - a[0]);
  for (const r of rows.filter((r) => r[2].includes('|'))) console.log(`other: ${r[1]} ${r[2]} ${r[3]} -> ${r[4]} ${Math.round(r[0] / 1000)}k km²`);
  for (const r of rows.slice(0, 60)) console.log(`${r[1]} ${r[2]} ${r[3]} -> ${r[4]} ${r[5]} ${Math.round(r[0] / 1000)}k km² ${r[6]}`);
  // the changes undone within five years
  for (let k = 1; k < timeline.length; k++) {
    const [y, cur, w] = timeline[k], [, prev] = timeline[k - 1];
    for (const [pk, [c, , a]] of cur) {
      const p = prev.get(pk);
      if (!p || p[0] === c) continue;
      for (let m = k + 1; m < timeline.length && timeline[m][0] <= y + 5; m++) {
        const q = timeline[m][1].get(pk);
        if (q && q[0] === p[0]) { console.log(`back: ${y}–${timeline[m][0]} ${pk} ${p[0]} -> ${c} -> ${q[0]} ${Math.round(a / 1000)}k km² (${w.get(pk) || ''}; then ${timeline[m][2].get(pk) || ''})`); break; }
      }
    }
  }
}
if (!DRY) {
  let entries = 0;
  const out = {};
  for (const pk of Object.keys(plan).sort()) {
    const runs = plan[pk];
    while (runs.length && runs[0][1] == null) runs.shift();     // the power's own colour from the start: no entry
    if (!runs.length) continue;
    out[pk] = runs;
    entries += runs.length;
  }
  const doc = {
    _about: 'The colour each power tries first from a year on (until its next entry; null: its own first colour), '
      + `planned by walking every map in order (K = ${K} years). Written by tools/build_colors.mjs; read by js/prepare.js.`,
    k: K,
    p: out,
  };
  fs.writeFileSync(path.join(DATA, 'colorplan.json'), JSON.stringify(doc) + '\n');
  console.log(`data/colorplan.json: ${Object.keys(out).length} powers, ${entries} entries, ` +
    `${Math.round(fs.statSync(path.join(DATA, 'colorplan.json')).size / 1024)} KB`);
}
