# GeoHistory

A world history map. Type a year (1776, 44 BC, 4 July 1776) and the map shows who ruled where, the
largest powers, and the wars, battles, treaties and other events of that year. Click or search a
territory to see what happened there that year and in the years around it, who ruled it, what it replaced
and what replaced it ("Before" and "After"), and which countries the land is today. Empires are drawn as
one power at world zoom and split into their parts when you zoom in; occupied countries are hatched.

Live: https://ngcoding10.github.io/geohistory/

## Run it locally

It is a static site (plain HTML, CSS and ES modules, no build step):

```sh
python3 -m http.server 8000
# open http://localhost:8000/
```

## Rebuild the data

All data is fetched at build time by the scripts in `tools/` (Python 3, standard library only) and
written to `data/`. Raw downloads are cached in `tools/cache/` (not committed), so reruns are quick and
do not hit the sources again.

```sh
tools/build_all.sh
```

Steps (see `tools/build_all.sh`): download the border sources; simplify borders; build the sea layer, US
states, colonial counties, the dated years (1886 to 2019) and the Cliopatria years; query Wikidata (events, rulers, the
deep pass, the famous-items pass, the per-region passes, places for events without coordinates: a few
thousand queries, one at a time, all cached); read Wikipedia's year articles; link territories to Wikidata;
limit sketch-map names to their Wikidata years and build the Cliopatria years a second time with those limits;
build the empires, the occupations and the before/after lists; check the curated files and ruler lists
against Wikidata; place every event and write the event files, search index and `data/meta.json`; build
timelines (after the context steps: per-state population, government, parties, religion, leaders, movements and
placed discoveries, which become map events of the type "invention", and the event write-ups; see "State
context and event write-ups"); run the audit; write `js/data-version.js` (a hash of `data/`, used to version data URLs).
That last step also runs `tools/build_assets.py`, which versions every script and stylesheet URL in `index.html`
by its content (an import map versions the ES modules) and stamps a build id; run it on its own after changing
anything in `js/` or `css/`, or the end-to-end check reports the stale URLs. The page compares its build id with
the live `index.html` when it comes back to the front and reloads once for a newer build, so phones (and
home-screen web apps) pick up a deploy. Add `?debug=1` to the address to see how the device draws the flag fill
(`?fill=pattern` forces the tiled-flag fallback).
The map label glyphs in `fonts/Atlas Sans */` are not part of that run: `tools/make_glyphs.cjs` draws them
from the Inter fonts in `fonts/src/` with headless Chromium. Nor is the small atlas of today's flags
(`data/flags/now.png`): run `tools/make_now_flags.cjs` after `tools/build_flag_fills.py` (it adds the flags of
`tools/curated/now_flags.json`). The site loads the flags
as WebP: run `tools/make_webp.py` after either (it writes `data/flags/w/*.webp` from `data/flags/b/*.png` and
`data/flags/now.webp`), then `tools/build_version.py`. Hand-written event write-ups go into the data with
`tools/context/writeup_patch.py` (no Wikipedia dump needed). A curated change of the yearly maps
(`tools/curated/clio_dates.json`, `clio_parts.json`, `ohm_patches.json`) goes into the data without the full run:
`tools/build_clio.py` (from its cache), `tools/build_ranks.mjs` (the order in which the powers choose their
colours: the largest each ever is), `tools/build_colors.mjs` (the colour each power keeps from one map to the
next), `tools/build_history.py` (who held each territory, map notes),
`tools/event_patch.py` (events move to the state drawn at their point, timelines follow) and `tools/map_patch.py`
(the search index: the years each name is drawn, a row for a name newly drawn, none for a name no longer
drawn); the flags, the state context, the empires and the before-and-after lists need Wikidata and the
population model in the full run. A change of the table behind the maps of 1886 to 2019
(`tools/dated_units.py`) goes in with `tools/build_dated.py` and `tools/build_dated_fill.py`, then `tools/link_dated.py`,
`tools/build_empires.py`, `tools/build_occupations.py --offline`, `tools/build_ranks.mjs`, `tools/build_colors.mjs`,
`tools/event_patch.py`, `tools/map_patch.py`, `tools/build_history.py` and `tools/slim_timelines.py`, and `tools/build_pages.cjs --force` with the
years of the era pages it touches; a change of the filled
land (`tools/curated/dated_fill.json`) with the same steps from `tools/build_dated_fill.py` on. `tools/context/excerpt_clean.py` cleans the
Wikipedia excerpts already in the data in place (no dump needed either) of what the dump's plain text runs on
into: reference lists, "See also" titles, sister-project and navigation boxes, map legends, coordinates and
"[citation needed]" marks, and the sentence an excerpt was cut off in after an abbreviation ("... Cardinal-Deacon
of St.") or that the dump's text left unfinished (" …" marks one kept); `tools/context/build_writeups.py` runs it on
every excerpt it builds, and no longer ends an excerpt after an abbreviation or an initial. The hand-written
write-ups' sources are fetched with
`tools/context/fetch_pages.py`, which reads each site's robots.txt first and refuses pages whose site declares
`ai-input=no`, blocks Claude's agents or refuses an honest User-Agent; `tools/context/writeup_sources.py` lists
entries that still cite such a page (rule 9 in `tools/curated/writeups/about.json`). The era and region pages (`pages/`, see "Era and
region pages") are made by `tools/build_pages.cjs`.

Curated text lives in `tools/curated/`: period supplements (`events/*.json`), decade summaries, state
descriptions, dated border changes and a few hand corrections. Every entry names the Wikipedia article it
is about and carries a `verified` flag set by `tools/build_curated.py` when Wikidata has the same year.
`tools/supplement_events.json` is a small hand-checked list of American Revolution events (1763 to 1789),
each with a source link. Sources and licences: [CREDITS.md](CREDITS.md).

A full run from an empty `data/` folder with the caches in place takes about 16 minutes and needs no network.
The intermediate files `tools/cache/*_raw.json` are kept between runs, and `fetch_extra.py` and
`fetch_famous.py` leave out items that later steps found on the previous run, so a second run in a row sends
new Wikidata queries and can differ in a few hundred events (which births and deaths are listed, how an event
without coordinates is placed). The border, ruler and year-article steps give identical output on every run. The committed data is such a
second state: after the run from scratch `fetch_extra.py` was refreshed from Wikidata, which added 240 births
that an old failed query had left out.

Test: `NODE_PATH=$(npm root -g) node tools/e2e.cjs` (297 checks; uses the globally installed Playwright; starts its
own `python3 -m http.server`).

## How it fits with the other apps

The house rules (storage key prefix `geohistory.`, the shared typo-tolerant search `js/fuzzy.js`, copied
unchanged) come from [ngcoding10/backend-combination](https://github.com/ngcoding10/backend-combination):
see `docs/STANDARD.md` and `HANDOFF.md` there. Version 1 has no backend, sign-in, ads or analytics. A
later "save bookmarks and notes" feature would add the shared `core.js` with the data prefix `geo_`.

## Time travel

The time bar has a year box (type 1914, 44 BC or 4 July 1776), "Previous change" and "Next change" (the
previous or next year in which the drawn borders change: a stored map with other shapes, or an empire gaining,
losing or renaming a part), play/pause, and one speed control in plain words (slow, normal, fast, fastest:
2, 5, 20 or 60 years a second). Under it the timeline has era bands and labelled ticks; its scale is uneven
(recent centuries get more room) and the tick interval is chosen piece by piece from the width available, so
labels never crowd. Keys: Left/Right one year, Shift+Left/Right the previous/next change, Space play/pause; on the
timeline Page Up/Down ten years.

When the year changes by the timeline, the change buttons, the arrow keys or play, the map passes through
every stored border map in between, in order (`js/travel.js`). Each change animates only the land that
changed hands (`js/map.js` `show()` and `diff()`): a shape is unchanged when the next map has the same outline in
the same colours, and everything else is changed land. The old map's changed shapes, with their own lines, are
put in a layer of their own; in the frame they are in, the new map comes on under them and the old one goes (the
two are identical everywhere else). The changed shapes then ease away one by one, sweeping out from the part of the
new owner that it already held (a conquest spreads from the conqueror's side; new states come in one after
another), and land taken by a neighbour is swept across from the taker's side behind arrows (rounds 17 to 28,
below). A whole map is never cross-faded, and unchanged land, with its lines, does not change at all. Feature
state steps the shapes, so a frame costs no rebuilt sources. At rest the map is always a stored map
for the year shown; nothing is interpolated or morphed. The stops are every year in which a stored map starts or an
empire membership or name changes; a year with the same rows as the one before only moves the year on. While
the years run, small states' and peoples' names hide, and a power's name stays where it was while that place is
still inside it. Play never skips a map: the year waits for the next map to be ready. Dragging the timeline far
may take larger steps (at most four). With `prefers-reduced-motion` there is no animation; when frames come
slowly (over 70 ms on average in two changes in a row) a jump goes to its end in one change and play skips the maps it
cannot keep up with. A change during which the page was hidden is not counted, and the slowest tenth of a change's
frames is left out, so one stall (a first load, a phone busy for a moment) does not switch the animation off; fast
frames in three changes in a row switch it back on (at most twice a visit).

**Round 17: no flashing, and a state is seen growing.** The lighter tint and the outline that eased in and out
over land that had just changed hands are gone. When one state takes land from another (`js/map.js` `diff()`
finds, for each old shape that changes, the new owner at its middle and the direction from that owner's own land),
the land taken is cut once per change into 28 thin slices across that direction (`js/advance.js` `sweepParts`),
and the taker's colour moves across it with a soft front one slice wide; a border line in the border colour moves
with the front, the old border towards the taker disappears where it has been overrun (its other edges, towards
third states and the sea, stay), and an arrow in a deep shade of the taker's colour grows with the front (48
lengths per arrow, one shown at a time). The same is announced beforehand: from three years before a change of
borders the arrows ease in and the first 7%, 14% and 21% of the land (three, two and one year ahead) is already
in the taker's colour (`setAdvance()`, `js/main.js` `updateAdvance()`, which loads the next map and prepares it
for its year), and the change then sweeps on from there. Everything is built once per change (4 to 8 ms for 14
pieces) and the animation only switches feature states, frame by frame while something moves and not at all at
rest. Up to 14 pieces per change are swept (the largest; a piece lying on a larger one of the list is not, and of
two arrows starting at nearly the same place the same way only the larger piece's is drawn); the rest of the land that
changes eases away in one. Limits: a shape is given to the one state that holds its middle afterwards, so land
split between two takers shows one arrow; the border sources give the recognised borders on 1 July, so a conquest
they do not record is not announced (Italy's conquest of Ethiopia in 1936 is one); a part joining an empire it
already belonged to in all but name can get an arrow. While playing, a year lasts 200 ms at Normal speed and 50 ms
at Fast, too short for a sweep: a change in which a state takes land drawn at least 40 pixels across (the shorter
side of its box, at the zoom shown) gets 640 ms (at Fast 340 ms) and the year waits meanwhile (`js/travel.js`
`HOLD`, `js/map.js` `sweepPx()`); other changes one year apart switch with a short fade, and at Fastest nothing
waits.

**Round 18: nothing else runs in one long piece while a change is on screen.** The next map is loaded and prepared
while the current change is still sweeping, and that work used to stall the animation: preparing a map took one
block of 50 to 90 ms on a laptop (twice per year: once for the preview's arrows and again for the change), and
handing it to MapLibre's worker as an object cost another 170 to 240 ms of deep copying on the main thread for a map
of the 20th century. Now a map is prepared once and shared by the preview and the change (`js/main.js`
`preparedFor()`), the preparation runs in slices of a few milliseconds with frames drawn in between
(`js/steps.js`; `prepareDocAsync`, and `outlineSteps` and `slotSteps` yield as they go), and a large collection
goes to the worker as JSON text in a blob: URL that the worker parses itself (`js/map.js` `setFeatures()`), the
text written a few features at a time. Measured during play from 1930 on a laptop: the longest stretch of this work
without a frame is now about 10 ms, and every hand-over to the worker under 2 ms.

**Round 19: one budget per task, programs ready, occupations that ease in.** Several pieces of sliced work started
in the same task (the next map's changes, the outlines sent to the map) each used to take a full slice before their
first pause; they now share one budget per task (`js/steps.js`). A GL program is compiled the first time something
is drawn with it, and the overlays of a change (the sweep, the arrows) and the occupation hatching use ten programs
nothing else uses: compiled in the first change played, or the first with an occupation, they held up its first
frames. While nothing moves, a square of each is drawn once at opacity 0 and taken away (`js/map.js` `_warmUp()`;
the hatching has empty twin layers for this, `occwarm`), so no program is compiled during play. Occupation hatching
used to be switched on in the first frame of a change, over the old map, and was sent to the map again for every
year played; an occupation that begins or ends now eases in or out over the middle of the change (feature state
`o`, `setOccupied()`), one that goes on is left alone, and the same occupations as those drawn are not sent again.
Measured in a software-rendered test browser while playing 1938 to 1950: no script run longer than about 15 ms,
and no GL program compiled after the page settled.

**Round 20: the next map's work leaves each frame its time.** A pause at a task boundary did not give the browser
its frame: Chrome lets queued tasks run ahead of a frame for up to about 100 ms, so the next map's preparation, in
slices of 6 ms, ran back to back into frames of 100 to 150 ms while a change was on screen. All sliced work now
rests until the next frame once it has used part of the time between two frames (55 %, 8 to 25 ms: 9 ms at 60
frames a second) while something moves on the map (a change, a sweep, a fade or a drag: `js/map.js` says when, with
`wantFrames()` and `holdFrames()`), and after 40 ms while nothing moves (`js/steps.js`). The time between frames is
measured while frames are wanted (the fourth shortest of the last 16, so that frames the work itself held up do not
count); where frames come more than 50 ms apart, or `js/travel.js` has judged the device slow, a rest would cost a
whole frame and the work could not keep pace, so there it pauses at task boundaries only, as before. Measured with
the test browser's software renderer in a 480 × 300 window, where it draws a frame about as fast as a graphics
chip, over 15 s of play at Normal speed from 1500, 1750, 1900 and 1985: frames longer than 100 ms went from 1, 2,
27 and 36 to none, and the slowest frame in a hundred from 83 to 150 ms to 67 to 83 ms; play got as far as before
from 500 BC, 1500 and 1750, and two thirds to three quarters as far from 1900 and 1985, where each next map takes
the most work. In a 1280 × 800 window (frames of about 230 ms) play keeps its pace. Not yet measured on real phones.

**Round 21: each next map prepared once, and what depends on the shapes alone kept with them.** While playing from
1985 the next map was prepared up to three times per change: the preview's arrows asked for it with the names of the
map on screen, the change with those of the map staged before it, and each replaced the other's copy (72
preparations for 17 changes in 20 s of play, 3.7 s of work in all). The preview now takes the prepared map whatever
names it followed (`js/main.js` `preparedFor()`, `anyPrev`). And what depends only on the shapes, which the maps of
many years share (`js/data.js`), is now worked out once and kept: which states lie near which, for the draw slots
(`js/groups.js` `nearSteps()`, kept per map rows, and the grid cells of each shape), each piece's edges sorted into
bands for the outlines (`js/outline.js`, for the shapes used last, up to 600,000 edges), each shape's box and point
test (`js/geo.js`), and the JSON text of each shape sent to the map (`js/map.js` `jsonParts()`, a large shape's as a
Blob, up to 12 million characters). A piece at the date line keeps its outline from year to year like any other (it
now looks across the line for its neighbours): before, Russia's outline was worked out again for every map. A
document prepared again for another year also no longer keeps an earlier year's empire chain (`attachGroups()`).
Measured in the test browser over 20 s of play at Normal speed from 1985: preparing went from 3.7 s to 0.7 s of work
and writing the maps out from 1.0 s to 0.5 s; the last map, prepared again for the present at the end of the run,
took one block of 53 ms and now takes 9 ms. In a 320 × 240 window (fast frames) frames whose scripts ran 50 ms or
more went from 3 to none, the slowest from 56 to 44 ms, and none at all from 500 BC, 1000, 1500, 1750, 1850 and 1900
(before: one of 77 ms from 1750 and one of 43 ms from 1000); play from 1900 got through 35 changes in 20 s instead
of 26. The prepared maps are the same as before (groups, slots, colours, outlines and names compared for twelve
years from 2000 BC to today, also after visiting other years first). One thing more is drawn again: the signature
that says when the map must be sent again (`doc.sig`) took in the groups but not what the names say, so an empire
renamed in a year that keeps the border map of the year before kept its old name on the map, and while the years ran
that year was skipped as the same map: Poland and Lithuania stayed "Poland and Lithuania (Jagiellon union)" from
1569 until Cliopatria's next map, of 1572. The signature now includes the names and the flags after them. (An empire
with a single drawn member shows that member's own name, the map row's, by design: the Habsburg Monarchy is named so
on the map of 1803 also in 1804.)

**Round 23: Play never steps back.** The time a frame is given (`requestAnimationFrame`) is when the frame began, which
can be a little before the press of Play, and the play clock counted from the press: its first frame moved the clock
back, and for that frame (a fifth of a second in the slow test browser) the map showed the year before the one
played from, with that year's badge, battles and occupations, then the year again. The clock now never goes back
(`js/travel.js` `_startClock()`); a test watches every year shown while playing from 1989.

**Round 25: land being taken keeps its old colour until the front reaches it.** When a change began, the layer that
keeps the slices not taken yet in their old colour over the new map was switched on in the frame the new map came
on, and MapLibre draws nothing for a layer just switched on until it has cut its tiles again: for a frame or two
the land showed the taker's colour, then its old colour came back before the front swept across it (the
Kimek-Kipchak steppe, which the Mongol Empire takes in 1227, in play from 1222). The six layers of the sweep now stay
on from the moment a change's advance is loaded until the change is over, and feature states alone say what they
show, 'n' before the change and 'o' while it runs (`js/map.js`, the 'sw' layers and `_swApply()`). Read in every
frame drawn, the colour at two points of that steppe now turns from the old colour to the taker's once, as the
front passes.

**Round 26: arrows and war markers fade out; they no longer vanish.** A change's arrows went in one frame when
its advance was replaced or cleared: at the end of a change, while they were still fading, and when a preview was
taken off because its change came too fast or too small to sweep. Playing 15 s from 1220, the arrows went from
showing to nothing in one frame six times. There are now two arrow sources, used in turn (`js/map.js` `_arrRetire()`).
The arrows of an advance replaced or cleared fade out over 0.3 s in their own source, and the next advance's
arrows come in through the other. In the same 15 s, and from 1500 at the fast speed and from 1938, each of the
eleven arrow fades now runs over two or three frames, with no single-frame drops. War and battle markers faded in
but were removed at once, so in play a year's battles blinked out. Now a marker no longer listed fades out from
the opacity it has (`_warGone()`), and one listed again while it fades comes back (`_warBack()`).

**Round 27: the red edge of the land with battles rests while the years run.** The edge follows the battles shown
for the year. In play it moved from state to state with each year: playing 12 s from 1500 in the test browser it
was redrawn 13 times over 9 years, and in a fast browser at the normal speed that is up to five times a second.
It now fades out over 0.4 s as the years begin to run, its land is emptied once it is out, and it fades in again,
for the year the map rests on, when they stop (`js/map.js` `_warLayers()`, `this._travel`). This is the same
rule as for the small names. The battle markers stay on. Over the same 12 s the edge is now put in once (emptied).

**Round 28: a change keeps the lines it does not move.** During a change the old map's changed land is laid over
the new map, and each piece fades out at its own moment. A state that changed anywhere leaves as a whole, and its
land covered the new map's lines. So in every change of a large state, its coasts, lake shores and inner borders
went from the map and came back as its land faded. Playing from 1234, a point by Lake Balkhash went from the light
of the shore line to the Mongol Empire's plain blue and back in each of its changes. The leaving land now carries
its own lines from the old map (`js/outline.js` gives each line the index of its land, `fi`). They are drawn over
it as the stacks draw theirs (`leave-line`, `leave-inner`), at full strength until the land is two thirds gone,
and then fade with it. Where both maps have the same line, the new map's is under it. The new map also comes on
in the frame the old one goes, not when the change is set up (`show()`). While the leaving land was put in (0.2
to 0.7 s), both maps were on: every unchanged line was drawn twice, a little bolder, and the new borders showed
over the old land and went again when that land came in. Playing ten eras for 12 to 15 s each in the test
browser, with a grid of points read in every frame drawn, colours that changed, went back and changed again fell
from 1,287 to 257, and colours that changed and went back from 2,038 to 689.

Time-sliced work could also stop for good. `js/steps.js` resumed it through a message sent to itself on a new
channel, and a channel that nothing held could be collected with its message on the way, so the work waiting on it
never went on. In the test browser this hit a sweep's data in two runs of three from 1234: the change it belonged
to stood still, with the old map over the new, until the next change, and then jumped. Each channel is now held
until its message has come.

On phones a tap on the sheet's handle or arrow acts when the finger lifts, because a busy page can drop the click
that follows. The click that does come was let through when it came more than 700 ms after the tap, and the
page can be busy that long while a map is prepared: in the test browser one tap in three opened the sheet and the
late click closed it again. The tap now marks its button, and its own click is left alone however late it comes
(`js/main.js`). The next press clears the mark, and a mark older than 3 s is ignored.

**Round 29: the last change's land stays gone.** The old map's changed land, laid over the new map during a change,
has its own source ('leave'), and each piece fades out through its feature state. When the next change was set up,
those states were cleared at once. But a source goes on drawing its old tiles until it has cut its new data, so for
a frame or more the last change's land came back at full strength, in the colours of the map before it: a point
turned to its new colour, back to the colour of two maps ago, and on again. This happened wherever changes came
close together, which at the normal speed is most eras. The states are now cleared only once the new land is in,
and when a change ends its land is hidden as its source is emptied (`js/map.js` `show()`, `_finish()`). Playing
the same ten eras as in round 28, colours that changed, went back and changed again fell from 257 to 26, and
colours that changed and went back from 689 to 173; from 1989 none of either are left. A test plays 1992 to 1993
slowly and checks that the land 1992's change took away stays hidden until 1993's own leaving land is in.

**Round 30: land keeps its colour while a change runs.** Read at the points where colours still went back and
forth, with the layers drawn there listed in every frame, two causes remained in the animation. A state that gains
land is held in the colour its land had on the old map until its moment comes, so that a large state breaking up
does not change all at once. That colour was read at its label point only, so where its land had been partly
another state's, that land took the colour too: from -328, land that was blue before and after a change went green
for 0.15 s. It is now held only where a grid of points in its land all had that colour (`js/map.js`
`_diffSteps()`). And a people's land, drawn under the states, that changed with a change was laid over the new map
whole, over states that had covered it and were still there: in 1281, -298 and 1717 a state's land went pale for
0.15 to 0.2 s. The states drawn over such land now go with it, drawn over it in the old map's order, and once it is
gone they go too, unseen, as they are the same on both maps (`show()`, 'leave-fill' sorted like the stacks).
Playing the same ten eras, colours that changed and went back fell from 173 to 106. Colours that changed, went back
and changed again went from 26 to 30: read one by one, what is left of both is mostly land that changes hands and
back in the data, occupation hatching that comes and goes with the years, the outline drawn round new US states and
territories, and the one-pixel edge of a border, where the changing land is drawn without the stacks' smoothing. A
test plays -331 to -326 and 1718 to 1721 slowly and reads the colour in every frame at points of both kinds: with
the code before this round they took the wrong colour in 49 frames, now in none.

**Round 31: no outline blinking round new US states; occupations keep their hatching.** From 1783 to 1912 the US
states and territories are filled by status over the map: states in the US colour, organized territories lighter,
unorganized territory lightest. When a territory was organized or a state admitted, the new fills came in at once
as the change began, and an outline in the dark US line colour eased in round the new ones and out again within
half a second: a border that blinked, dark over the light fills (playing from 1790 and from 1800, the colour flicks
left in the US). That outline is gone. The new date's fills now ease in over the old date's in the middle of the
change, and the dashed lines and names change halfway through (`js/map.js` `setUSDate()`). The old date is held
meanwhile by a second fill layer, filtered to it once the change before was over; a layer whose filter has just
changed draws its old tiles until MapLibre has cut new ones, so when that layer is not ready yet, the new date
comes in at once, as before, rather than show an older one. Some occupations are drawn with an outline of their own
for each year: the occupied north of France and the occupied west of Russia from 1915 to 1918, the occupied zone of
France from 1940 to 1944, the occupied parts of China from 1938 to 1945. Each year the old outline's wash and
hatching faded out as the new one's faded in, so where both lay they thinned halfway and came back. The two now
change places in step (`setOccupied()`, `occPair()`). Where both lie, the wash keeps its full value all the way:
drawn over each other at opacities a and b, the same colour covers 1 - (1 - a)(1 - b), and the old shape's opacity
makes up what the new one's lacks. The hatching's lines have soft edges, which no pair of opacities keeps exactly,
so the two hatchings cross at 0.71 each: the middle of a line loses 8 % and its edges gain about as much. Faded
evenly, the middle lost a quarter. Playing the same ten eras, colours that changed, went back and changed again
went from 30 to 24, and colours that changed and went back from 106 to 79, most of it in the US (from 1790, 18 to
2; from 1800 at speed 20, 22 to 12). Two tests check this. Played slowly from 1802 to 1803, the borders of Ohio and
the Louisiana Purchase never get darker than before and after, and Ohio's tint eases from the territory's to the
state's: with the code before this round those borders darkened by up to 31 and the tint jumped. From 1917 to 1918,
where both years' outlines of an occupation lie, the colour moves by at most 5 (the test allows 8). Before this
round it moved by 16 to 18.

**Round 32: borders stay whole round land that changes hands.** When a change gives land to a new owner, that land
is held in its old colour until its moment comes (the cover). The cover lay over everything the old map still
showed of the change, and it has no smoothing at its edge: it covered the inner half of the border line round it,
so that border thinned for over a second (from 1517 to 1518, for 1.3 s), and it hid the old map's lines round and
inside it, which came back when it went while the old map's land beside it was still there. The cover now lies
under the old map's leaving land and the sweep, which show that land as the old map drew it until their own
moments, and over it come the new map's own lines round that land, the same lines the new map draws there (the
cover's source is cut for the screen as the maps are, so its lines lie exactly where theirs do; `js/map.js`
`show()`, layers `fx-cover-line` and `fx-cover-inner`). A border between two pieces that both change is drawn by
both of them, each as part of its own outline, and the two copies lie up to a pixel or two apart at world zoom,
where each outline is simplified on its own. Each copy went with its own piece: when the first piece went, its copy
went with it, and the line stepped to the other copy, or under the edge of the land still there, until that went
too (the border of Western Moghulistan and the Kazakh Khanate, 1517 to 1519). `js/outline.js` now cuts each piece's
border lines by the piece across them (`nb`), and each copy goes with whichever of the two pieces goes last, for
the old map's leaving land and for the cover alike. Cut at the same corners, the two copies of a border are also
simplified alike and lie on each other: on the still map, borders that looked doubled and uneven in width at world
zoom are one even line (in Central Asia in 1519, round Switzerland in 1914). The maps have more line
features (1914: 2,005 instead of 1,746; 1519: 857 instead of 512), the same lines cut into more pieces. Played
over the same ten eras on the same night, colours that changed, went back and changed again went from 22 to 18,
and colours that changed and went back from 73 to 67 (the rest are mostly land that changes owner back and forth
in the sources, year after year). A test plays 1718 to 1721 and 1517 to 1519 slowly and reads the colour at 67
points on the borders round land held in its old colour, away from land an advance sweeps: it stays within 18 of
its colour before or after the change (the test allows 20). With the code before this round it went up to 126,
and with the cover moved alone up to 47.

**Round 33: occupations keep their hatching while they change shape.** The occupations have a source of their own,
and while the years play it is loaded when the map's own change keeps its worker busy: an occupation's new outlines
came into the map 0.6 to 1.1 s after its change had begun. The fade did not wait for them. An occupation drawn with
an outline of its own for each year faded its old outline out from the change's first frame, before the new one was
in, so over Poland, in the occupied west of Russia, the wash and hatching went away and came back around the
changes of 1917 and 1918, for up to 0.54 s. Each fade also ended by loading the source again to take away what had
gone out, which kept it busy when the next change came. While the years run, the occupations of the next two years
(playing) or of the next map (a jump) are now worked out from those years' maps as stored and loaded into the map
ahead, hidden (`js/main.js` `stageNextYear()`, `js/map.js` `stageOccupied()`; a stored map holds the same outline
objects as its prepared copy, `js/data.js`). When the change comes its outlines are in, and its fade starts with
it. A fade whose outlines are not in yet (the first change after Play) waits for them, and what is drawn stays as it
is until then; a change asked for meanwhile takes the waiting one's place. What went out stays in the source,
hidden, until the years stop. The outlines of their own are loaded side by side and fetched a few years ahead (one
after another they took over a second while playing). Feature states are now always set with values, never
removed: in MapLibre 5.23 a feature's state removed and set again in the same frame throws if the source has no
state yet, and loses a value of 0 otherwise. Played from 1914 at Normal speed, with the colour read in every frame
at a point in occupied Poland, 7 of the 18 frames between the changes of 1916 and 1919 showed the land unhatched
before this round, and none do now. A test plays 1913 to 1919: the fades of 1917 and 1918 must start with their
changes, and over occupied Poland the hatching must keep an opacity of at least 0.7 in every frame of those years.

**Round 45: the land beside a change keeps its edge.** Each state's land is simplified for the screen on its own,
so neighbours overlap by a pixel or two along their borders, and the one drawn on top (the higher slot) covers that
strip. During a change the old map's leaving land is laid over the new map alone: it covered its neighbour's side of
the border in its own colour until it had gone (round Bishkek, Moghulistan's border with the Kazakh Khanate went
from yellow to blue for 0.3 s in each change from 1483 to 1490), and an enclave in its shape whole (the Comtat
Venaissin in each change of France from 1600 to 1769, Tver in Moscow's of 1475 and 1482). The states drawn over
the leaving land on the old map are now drawn again over it where they meet it, and go once the land under them has
gone; a state over one of them in turn the same, from the lowest slot up (`js/map.js` `overLeaving()`, layers
`leave-top-fill0` to `leave-top-fill6`, `leave-top-line`, `leave-top-inner`, over the sweep too). They are drawn
in whole parts: a part cut short at a box is simplified differently and its edge moved (cut that way, the coast of
Lapland turned grey in each change of Russia in the 1790s). They are drawn with all the lines the stacks draw over
that land: their own, the leaving land's copy of their border with it, and each other neighbour's copy of its
border with them, leaving land drawn over them included (each border is drawn from both sides; without the other
side's copy, Persia's border with Russia went thin for 0.3 s in each change of Persia's neighbours from 1890 to 1895,
and in the change from 1517 to 1519 a border in the Fergana valley went thin and green for 1.5 s where a state drawn
again met land leaving to its south that lay over it on the old map; such a copy goes with its land, or with the land
drawn again if that goes later). The leaving land itself had no soft
rim and the stacks' land has one, so along the coast of Lapland a grey edge came and went in the changes of Sweden
and Russia from 1703 to 1712; it has the rim now. A fill layer draws that rim after all of its land, over it, so the leaving
land is drawn as the stacks draw it, a layer for each slot, with a people's land under it in a layer without a rim
(in one layer, the rim of a people's land lay over the states drawn over it: a pale line across the Golden Horde
and Mali for half a second as the map of 1281 came on). Played over the same twelve eras at Normal and fast speed,
colours that changed, went back and changed again went from 12 and 14 (two runs of the code before this round,
which counts differently from run to run where tiles take long to load) to 6, and colours that changed and went
back from 55 and 77 to 53 (the rest are mostly land that changes owner back and forth in the sources). How long a
change waits for its layers is unchanged (14 changes from 1450: median 490 ms against 565 ms before, in software
rendering). Tests check the order and the rims of these layers, and that in the change from 1486 to 1487 the states
over the leaving land are drawn again over it, every line drawn again going with its land.

## Colours and flags

**The look since round 16: solid colours, one line, two flags.** Each state is one solid colour. Every outline of
a state is the same white line with round joins (1.5 px at world zoom to 3.2 px zoomed in, in both themes),
whatever lies beyond it; lines inside an empire are the same line, thinner, zoomed in only; the coast is drawn in
the same white, a little thinner. A state with no recorded flag shows none, on the map or in its panel. Under a state's name is its own flag in the year shown, large (26 px high at world zoom, up to
about 32 px zoomed in, with rounded corners and a white frame; images from `data/flags/b/`, loaded one by one for
the states that show one). After the name comes a small flag of the country that land is today, where that is
another country: the Soviet Union's name is followed by Russia's flag, the Belgian Congo's by the Democratic
Republic of the Congo's (`js/prepare.js` `nowChip`). For a state or an empire that is the country holding most of
its land (`data/flags/colors.json`). A part of an empire, or a dependency drawn as a state of its own in its
ruler's colour (Egypt under British occupation, Haiti under American occupation, the Soviet zone of Germany),
takes the country its own land lies in now (`nowIsoOf`): measured over all the land drawn for that name in the
yearly maps, each piece of each shape on its own grid and every year counted the same (`colors.json` `d`,
`tools/build_flags.py --land`, 288 names), else its label point tested against `data/base/modern.json`. So British
India is followed by India's flag, not the United Kingdom's, and Egypt in 1914 by none (the name says it), not the
Union Jack; a dependency that no one country holds half of (French West Africa, Rwanda-Urundi) gets none. Until
now a dependency drawn as a state took its ruler's flag (Egypt under British occupation and Libya in 1945 the
United Kingdom's, Haiti under American occupation the United States', the Congo Free State Belgium's, the Soviet
zone of Germany Russia's) and every colony's panel named its ruler ("Belgian Congo: today, mostly Belgium"). The small flag is left out when the name already says
it (Russia, West Germany) or the flag of the time is that country's own (the British Empire under the Union
Jack). Today's flags come from a small atlas, `data/flags/now.png` (48 px high, `tools/make_now_flags.cjs`): the
countries that some power's fill comes from, and 56 more from `tools/curated/now_flags.json` (Togo, New Zealand,
Afghanistan's flag since 2021, Vanuatu, Samoa, the small island states and territories), each with its Commons
file, licence and author. That file's `none` lists the places left without one, and why: Antarctica, the
territories whose official flag is France's or Australia's, New Caledonia with two, Western Sahara and other
disputed land. A territory panel opens with a pair: "In 1953: Soviet
Union" beside "Today, mostly: Russia" (a button that shows that country). There the country of today is measured
on the land drawn in the year shown (`landShares` in `js/main.js`, the same points as the panel's "Today this is"
line): the one country that holds half of it or more, else "Today, largely in" those that hold a sixth or more (or,
if they do not make half, a tenth or more; at most three) when together they hold half (the Ottoman Empire of 1914:
Turkey and Saudi Arabia; the Polish-Lithuanian Commonwealth of 1600: Ukraine, Belarus and Poland), else nothing
(the Ottoman Empire of 1600, a fifth of it in Turkey and the rest spread wide); a dependency by its own land over
the years, as its small flag ("Today, largely in: Algeria, Mali and Niger" for French West Africa); a state too
small for the grid by the country of its power. Until now the pair took the
country of the state's power, measured over all its years, and said "mostly" of it: the Spanish Empire of 1789
(its American lands) was "today, mostly Spain", the Ottoman Empire of 1600 Turkey (a fifth of its land),
Denmark-Norway Denmark. An empire's panel says where it was ruled from: "Ruled from today's United Kingdom" for
the British Empire, whose land is not mostly the United Kingdom's. The list of the largest territories in the year
panel carries both flags too. On the flat map the world cannot be zoomed out
further than once across the free width, so it is never drawn twice side by side. The interface and the map
labels are set in Inter. The flag fill described below (each state painted with a flag) is no longer shown; it is
kept behind `?fill=flag`, and the paragraphs on it describe that mode.

**Fill colour = today's country's flag.** Each power is filled with a colour of the flag of the present-day
country that holds most of its land (`data/flags/colors.json`, `tools/build_flags.py`): the Russian Empire, the
Soviet Union and Russia take Russia's flag, the Ottoman Empire Türkiye's, Rome Italy's. That country is measured
on the yearly maps (sample points in every shape the power draws as a state of its own, weighted by area and
years, not its colonies), except that a power named after one of today's countries that holds some of that
country is that country (Denmark, not Norway; Spain, not Argentina), and a few are set by hand
(`tools/curated/flags.json` `modern`: Rome, the Mongols, the Abbasids, the Umayyads, the Seljuks, the Timurids,
Macedon, the Holy Roman Empire, the Ottomans, the Mughals, the Byzantine Empire; and where the measure misled:
the German Confederation, the Confederation of the Rhine and Brandenburg-Prussia, drawn with land now in Poland,
are Germany, the Polish-Lithuanian Commonwealth, split three ways, Poland, the Serbian Empire and Serbia and
Montenegro Serbia, the Muhammad Ali dynasty Egypt, the Palmyrene Empire Syria, the Nabataeans Jordan, the Vandal
kingdom Tunisia, Ragusa Croatia, San Marino and Monaco themselves; the Duchy of Styria and New Netherland, which
Cliopatria draws in the wrong place (a small shape in Friuli; with Dutch Brazil), Austria and the United States;
French India and the Netherlands Antilles, drawn in the Comoros and over Suriname, none). The flag's colours come from
its current image on Wikimedia Commons: the most distinctive colour first (its share of the flag, counted for
less when many flags share that hue, as red, white and blue do; white, grey and black are never a fill), then
the next colour of another hue. Each is set into one of two lightness bands so that names stay readable.

**Clash rule.** A graph colouring on each map (neighbours from the outlines) lets larger powers choose first; a
power takes its first colour unless a neighbour that already chose is too close to it (under 0.085 in OKLab),
then its flag's second colour, then the same two in the other lightness band, and only then the nearest of the
24 colours of round 8 that is clear of every such neighbour. Neighbours always differ, and the result depends
only on the map, not on the year shown before. Powers with no country (none of the sample points fell on land
today's countries hold) keep their round-8 palette colour. Peoples and sketch-map regions stay pale with italic
names.

**Round 22: the same order of choosing in every year.** "Larger" was the size in the year shown, and two neighbours
of about the same size took turns to choose first from one map to the next, so both changed colour while the years
ran: the British Empire, counted by all its land (its ruling state is also listed as a member in Cliopatria,
1801-1885, and was not found), was now larger and now smaller than the Russian Empire, and the two traded red and
blue six times between 1846 and 1868; the United States, the Ottoman Empire and the Qing Empire did the same with
their neighbours. The powers now choose in the order of the largest each ever is (`data/ranks.json`, written by
`tools/build_ranks.mjs`, which groups every year of the yearly maps with the map's own code), so the order between
two powers never changes; an empire's size counts its ruling state also when the source lists it as a member
(`js/groups.js` `groupSize`). Only a power's largest group of the year has that rank: another of its groups, a
dependency drawn as a state in its ruler's colour (Egypt under British occupation, British Togoland, Eritrea and
Libya under British administration), chooses by its own size, or each would choose before France and the French
Empire change colour whenever one came or went. A power then changes colour only when a neighbour that chooses
before it comes or goes. Measured over the 234 maps from 1700 to today (a power on two maps in a row counted once
for each pair): colour changes went from 1,173 to 794 (by area from 2.8% to 1.1%), those of states of over a million
km² from 102 to 44; the British Empire changes colour 4 times instead of 16, France 14 instead of 27, the United
States 3 instead of 8, and the Russian Empire and the Soviet Union, the Ottoman Empire and China (the Qing Empire
and after) never (6, 9 and 4 times before). Over the 364 maps from 1000 BC to 1500: from 2,016 to 1,631 (by area
from 4.3% to 3.1%). What is left comes with the borders: a neighbour that appears (India and Pakistan in 1947), the
change of source in 1886, or a small piece that comes and goes (the American concession at Tianjin made the United
States a neighbour of the Qing Empire from 1868 to 1879; round 36 leaves such pieces out).

**Round 36: each power keeps its colour from one map to the next.** Choosing afresh for every year, a power whose
colour a neighbour that chooses before it had taken changed colour for as long as they bordered and changed back
when the border went, and the change could pass on to the next neighbour. Played from 1700 to today, 798 whole
countries changed colour from one map to the next, 158 of them back again within five years (Indonesia went from
red to salmon for 1949 only, France from blue to red from 1882 to 1885); before 1700, 1,918 (132 back). The colours
are now planned once for all of history by `tools/build_colors.mjs`, which walks every map from the first to today,
in order, with the map's own code (`js/data.js` and `js/prepare.js`, run in Node), as a viewer sees them one year
after another. A power keeps the colour it had on the map before as long as no neighbour that chooses before it
has one too close. One that must give up its colour, or a new one, takes the first of its own colours (then the
palette's, nearest its first) that no neighbour has or keeps, unless the neighbours it would push off theirs are
small beside it (together under a quarter of its size). One away from its own first colour goes back to it once
that has been free for 25 years (no neighbour that chooses before it has it, and those after it that do are small
beside it); a return that would be undone within five years is left out, and the walk is made again without it. A
kingdom or dependency drawn apart from its power (the West Franks of the Carolingian Empire, Egypt under British
occupation) keeps a colour of its own the same way. The plan, `data/colorplan.json` (43 KB: for each power, from
which year it tries which colour first), is read by `js/prepare.js` `plannedColor()`: the planned colour comes
before a power's own, and the map otherwise chooses exactly as before (`js/groups.js` `colorGroups`), so a year
still gets the same colours whatever year was shown before. The build checks that the map chooses the planned
colour for every group of its 682 maps; in the page, the 18,061 groups of the years 880 to 920, 1840 to 1960 and
1860 to 1890 had the build's colours. The map's signature now includes the colours, so a new planned colour in a
year that keeps its groups is drawn. The neighbours for the colours also leave out a part of a shape that is tiny
beside the whole (under 1,500 km² and a hundredth of the shape; `js/groups.js` `cellsOf`): the concession at
Tianjin is part of the United States' outline in Cliopatria (the draw slots still count such parts). Measured by
the build over the 682 maps: from 1700 to today 150 colour changes instead of 798 (2 back within five years instead
of 158; 32 instead of 193 million km² changing colour), before 1700 597 instead of 1,918 (4 back instead of 132);
22% of the coloured land since 1700 is away from its own first colour (20% before). What is left is a change a
neighbour forces, a new power, or a return to a power's own colour. A test plays 1860 to 1890 and 1945 to 1955 (the
United States, France and Indonesia keep one colour each) and checks that 1950 has the same colours reached from
1949 and from 1700.

**Lines: one rule for the whole map** (`js/outline.js`, rounds 15 and 16). Each edge of each state's outline is
classed by what lies just beyond it (a point a little outside the middle of the edge): another state, land of no
state (the sea, peoples, unclaimed land) or another part of the same empire. Since round 16 the first two are
drawn alike, as one white line with round joins, so a border never changes weight or colour along its way; the
sea layer lies above and covers the outer half of a line that runs along the coast, and the coast itself is the
same white, a little thinner. Lines between the parts of an empire are the same line,
thinner and a little fainter, and show only when zoomed in; peoples get a light hairline when zoomed in. (Round
15 drew borders between states as a heavy black line and a state's other edges as a thin grey one, which read as
two kinds of border.) The outlines are simplified by MapLibre per zoom to 1.4 screen pixels (0.9 in round 15), which takes the small
wobbles out of a border at world zoom; they are the same as the data from about zoom 5. Neighbours are
simplified one by one (MapLibre has no shared topology), so they can part by up to about a pixel, all of it under
the border line. Pieces under about one square pixel are left out at each zoom, and the outline of a piece under
20 square pixels is not drawn, so specks are not blots.

**Badge = the flag at the time.** A flag under each state's name, drawn from the panel images in
`data/flags/b/` into a rounded card with a white frame (`js/flags.js` `ensureBadgeImages`; the sprite sheets
`data/flags/s*.png` of earlier rounds are no longer loaded). A badge shows once its state covers about 30 by 30
pixels; at world zoom the larger states have one (at most 18, 45 and 90 below zoom 2, 3 and 3.2), and more as
you zoom in. Badges are placed by MapLibre's symbol collision after the names and after an invisible block at
each war marker, so a badge never covers a name or a marker; one that would is not drawn. An empire shows its
ruling state's flag at world zoom and its parts' own flags (colonies) when zoomed in. Badges hide while the years
run and come back when the map rests. The panel of a territory or empire shows the flag larger, with its name,
the years it is shown for, notes, its licence and links to Commons and Wikidata.

**Large names move aside (round 24).** A large state or empire whose name can run along a line across its land
(once the line fits) kept its compact name fixed on its label point at the zooms where the line does not fit yet,
which is the world view of most screens, and an event marker there (each carries an invisible block, so that names
keep off it) hid the name: the Russian Empire's from 1903, when the founding of the Mensheviks, placed by its
country, sits by the label point. In the world view of a 1280 × 800 window, 70 of the 203 large names of ten sample
years (1700 to 2000) were not drawn. Where the line is not drawn, the compact name now moves above or beside its
point when it must (`js/map.js` `lineOn`; never below it, where the state's flag badge hangs; the fixed name stays
where it backs up a line that a marker blocks): 30 are not drawn, where names and markers crowd (130 to 82 in a
960 × 540 window; from 500 BC to 1200, 21 of 26 to 16, the Achaemenid, Roman and Han empires now named). A name drawn
takes room that a badge had: in those world views 26 badges are drawn instead of 32 (at zoom 1.6 in 1850, 1914 and
1950, 12 as before); letting names move below their point as well drew 8 more names but 2 fewer badges, among them
the Russian Empire's in 1903. And while the years play, the names keep their places: the event markers, which change
every few seconds while playing, no longer push them aside (`js/map.js` `setNameHold()`, from `js/travel.js`); a
marker may lie over a name until the map rests, when the names move aside again. Counted in 15 s of play at
1280 × 800, large names that appeared or disappeared: from 1938, 30 before and 2 now (the borders' own changes);
from 1900, 20 and 10.

**Moved names stay over their land (round 46).** At world zoom a name's move is wide in degrees, and its middle
could land over a neighbour: in ten sample years (200 BC to 2000), 13 of the 74 large and medium names drawn on a
phone (390 × 844) and 20 of the 121 in a 1280 × 800 window stood over another state's land (in 1415 the Mamluk
Sultanate's over the Sahara and the Sayyid dynasty's over the Timurid Empire; in 1950 the French Empire's over Egypt).
Each name now carries, for each tile zoom from 0 to 4, the places it may take (`text-variable-anchor-offset`, worked
out in `js/prepare.js` `nameMoves`): only those that keep its middle over its own land (an empire's: any of its
parts) or over the sea, tried at three zooms across the step, the best first; besides above and beside its point it
may shift a little about it, and on its point it may always stand. To know where a name's middle falls, its lines
are laid out as MapLibre lays them out, from the widths of the font's glyphs (`js/glyphw.js`, written by
`tools/glyph_widths.py`) and of the flag after it: the boxes came within a pixel or two of MapLibre's (counted at an
average width per letter, the Holy Roman Empire's name of 1100, in four lines, came out as two). Now 79 names are
drawn on the phone, 6 of them over another's land, and 123 in the window, 4 of them. The places are worked out as
the map is prepared, a name at a time between frames, and kept while the shapes about a name stay the same: playing
from 1880, about 7 ms of work for each change (12 ms without keeping them; three in four are looked up), and the
longest single step of the preparation is as long as before (5 to 11 ms). A ring of many points is now tested by
the edges in its band of latitude only (`js/geo.js`; the same answers as over all its edges on 200,000 test points).

**Flag fill, faded** (`js/flagfill.js`, round 15). The flags drawn over the land are faded once per flag when it is
first needed, in pixel code (not `ctx.filter`, which older Safari lacks): each colour keeps 55% of its saturation
(45% less) and is then mixed 26% of the way towards the paper colour, so a flag reads as a tinted ground and the
black names over it stay readable (in 1776 nearly every state name is now black). The badges keep full colour
and have a thin dark frame; they are about a fifth larger than before. A piece much wider or taller than its flag,
or taller than a quarter of the world map, gets the flag several times side by side or one above the other, and a
piece that lies on a larger piece of the same empire under the same flag uses that piece's grid, so a viceroyalty
and its empire read as one flag (in 1776 the Spanish Empire's one outline from California to Chile showed only the
red bottom stripe of one huge flag over the Río de la Plata, which read as a plain dark-red patch).

Which flag: Wikidata's flag image (P41) with its start and end time, in force on 1 July of the year shown,
asked of a curated regime, then of the Wikidata era of the map's item that covers the year (Nazi Germany within
"Germany"), then of the item itself. A statement without dates counts from the adoption date of its flag item
(P163, inception) or within the years in the file name ("Flag of Germany (1867–1918)"), else not at all, unless the
state is listed as checked. Dropped: deprecated statements; files named fictitious, proposed, reconstructed,
alternative or variant, from a medieval atlas, or a civil, merchant, naval or war ensign; every flag before 1600
except six states read by hand; and the spans in `tools/curated/flags.json` `drop`, each with its reason.
Curated rows replace Wikidata where it is wrong or silent (the Russian Empire's black-yellow-white flag of 1858 to
1882, China's five flags from the Qing to the People's Republic, Iran's Pahlavi and Islamic Republic flags,
Austria-Hungary's civil ensign, the Bourbon Restoration's white flag), each with a source. A royal banner or
standard, and a flag that is not official or dated only by its file name, is marked in the panel. A state with
no flag shows none; a former state's coat of arms (P94, on its own item) is shown in the panel only, marked
"emblem, not a flag".

Coverage (`data/flags/index.json` `stats`; states drawn as a state of their own in some year of the era, and of
those the ones with a flag in it): before 1600, 6 of 924; 1600s 16 of 142; 1700s 21 of 173; 1800 to 1849 51 of
244; 1850 to 1885 69 of 178; 1886 to 1913 57 of 104; 1914 to 1938 80 of 132; 1939 to 1960 106 of 141; 1961 to 2019
185 of 196. In all 307 states have a dated flag (591 dated runs, 492 images; 80 runs marked uncertain, 17 a royal
banner or standard). What has none, and why: almost every state before 1600 and most outside Europe and the
Americas before 1800 (no national flag, or only a modern drawing on Wikidata: the Ottoman flags before 1844 are
filed as "fictitious", the Mughal Empire, the Qing before 1862, Tokugawa Japan, the Roman Empire have none);
colonies whose Wikidata item has no flag; and 29 runs whose image Wikimedia Commons refused to serve to the
build (`tools/cache/flags_refused.json`; rerun `tools/build_flags.py --retry`; `--add` fetches flags
only for names new on the maps from 1886). Three such images are replaced by
the same design (`same_design`: France 1976 to 2020 and Italy 1946 to 2003, which differ only in shade).

Spot check (round 9): 85 state-years were read against Wikipedia's flag articles and the Commons file pages,
among them the Soviet Union (1925, 1940, 1950, 1985), Germany (1925, 1934, 1940, 1946, 2000; Weimar, the 1933
to 1935 black-white-red, the swastika flag of 15 September 1935 to May 1945, none under occupation), the German
Empire, the Russian Empire (1800, 1870, 1900), the Ottoman Empire, the Qing and the Republic of China, Japan,
Great Britain and the United Kingdom, France (Kingdom, the Revolution, both Empires, Restoration, July
Monarchy, Vichy), Spain (Bourbon, Second Republic, both Franco flags, today), Italy, Austria-Hungary, the
Austrian Empire, the Mughal Empire, the Confederacy (1861, 1862, 1864), the United States (star counts) and Iran
(Qajar, Pahlavi, Islamic Republic). Found and fixed: Wikidata's "fictitious" Ottoman flags of 1299 to 1844;
the Russian black-yellow-white dated to 1896; the tricolour missing for Napoleon's France and the Consulate (its
flag item dates it from 1853) and the 1790 tricolour for 1792; the Holy Roman Empire's pre-1433 banner shown for
1620; no flag at all for China 1886 to 2019, Iran before 1964 and Austria-Hungary; the Habsburg Monarchy given
Austria's red-white-red; Taiwan given the Republic of China's flags under Japanese rule; gaps for the
Confederacy in 1862 and the United States in 1864 and 1865; a reconstructed Muscovite ship flag; undated
modern flags shown decades too early (Morocco, Guatemala, Burma, Sweden without the union mark, Monaco,
Andorra, Bolivia, Chile, Siam, Hawaii); wrong flags for Mozambique, Martinique, Puerto Rico, Cuba, Venezuela,
Jammu and Kashmir and Ghana.

## War on the map

For the year shown (`js/main.js` `updateWar()`), from the event data only: the major wars going on (those with
the highest notability score, at most six, named in the map key), and the battles fought that year at a recorded
place (not those only placed at a state's centre), battles of the major wars first. At most 8 battle markers at
world zoom and 24 when zoomed in, plus up to 3 war markers for major wars none of whose battles is shown. The
state (or part of an empire) where a shown battle was fought is edged in red (a dashed line with a soft glow). A click
on a marker opens the battle or war: its war ("Part of") and the participants Wikidata lists; Wikidata does not
record sides, and the panel says so. The key turns the layer off. The markers stay on while the years play; the
red edge fades out while they run and back in when the map rests (round 27).

## Map key

A collapsible card on the map (`js/key.js`), open on wide screens and closed on phones, with icons drawn in the
map's own colours for the year shown: states, empires and their parts, peoples and sketch borders, occupation
hatching, the arrows of a state taking land, battle and war markers and the red edge, event dots by type,
clusters, and what a click does.

## First load

What the first map needs is loaded first and the rest when it is used: a coarse sea and coast (273 KB,
about 3 km, below a pixel at world zoom) until the map is zoomed in past 2.4, then the full one (948 KB); today's
country names for the event lists from a 14 KB file (the 1 MB search index loads when the search box is used);
and the sketch-map outlines a Cliopatria year draws from an extract of its snapshot (`data/clio/o<year>.json`,
about half of the snapshot). Measured in headless Chromium on a local server (bodies, uncompressed), bytes
before the first map: 1776 6.37 to 4.39 MB, 1942 7.41 to 5.71 MB, 300 BC 5.47 to 3.66 MB. Round 9 (flags; measured up to the first map with its badges, a slightly later point):
1776 4.08 to 4.33 MB, 1942 5.53 to 5.79 MB, 300 BC 3.53 to 3.68 MB: the fill colours (36 KB), the flag index (80 KB,
28 KB compressed) and one era's badge sheet (17 to 251 KB). The panel's larger flag (about 10 KB) loads on click.
Round 17 (after a Lighthouse report of a main thread that never went idle): the map no longer redraws at rest
(the war glow's pulse kept it drawing every frame); the US states (1 MB), today's countries (373 KB) and the
preview of the next change load once the page is idle, and the panel no longer waits for the US layer; flags load
as WebP (the flags of the time 2.2 MB in all instead of 6.2 MB, today's flags 95 KB instead of 225 KB, only the
ones shown are loaded); MapLibre loads deferred and the app's modules are preloaded; on phones the map credits
start folded (their unfolded text was redrawn as each source loaded and counted as the page's largest paint). No
text is under 12 px, war markers have 24 px targets and never overlap, and accessible names match the labels.

## Era and region pages

`pages/` holds static pages for search engines and readers who want the map in words: the world, Europe, the
Middle East and North Africa, Africa, Asia and the Americas in 20 famous years from AD 1 to 2000
(`pages/europe-1500.html`), with an index (`pages/index.html`, also the "Eras" link of the top bar and the year
panel's "region by region" line). `tools/build_pages.cjs` makes them with the site itself (headless Chromium on a
local server): for each year and region it draws the map (1200 by 750, and a close-up of the largest state that has
a flag), and takes the states drawn there from the map's own data. A region is an outline (Europe ends at the Urals,
the Caspian, the ridge of the Caucasus, the Bosphorus, the eastern Aegean and the middle of the Mediterranean;
Africa at Suez and the Red Sea), and a state belongs to it by the land the map draws for it there (points in a
grid over each of its shapes); the first pages counted a state only where its name was written, so the Europe
and Asia pages left out the Russian Empire and the Soviet Union (named in Siberia) and Africa in 1945 listed Saudi
Arabia. The text is put together only from the site's data: the largest states by the area the map draws for them
in the region, with the flag they flew that year, the country of today of their land as in the panel (the one
that holds half of it or more, else "today largely in" those that together hold half; a dependency by its own land:
Egypt in 1914 is not the United Kingdom; an empire "ruled from today's" its seat), and the curated description (`data/polities.json`) or else Wikidata's; the year's events in
the region (births, deaths and foundings only to fill up; wars under way); and the decade's or century's curated
summary. Each English page also opens with a comment written for it (two paragraphs, AI-written and said so on the
page) from `tools/curated/era_notes/*.md`; a page without one does not build. The index has a line for each year from the
same files. The short event list leaves out what `skipped()` in the builder and `tools/curated/era_pages_skip.json` name:
scores, births, city-timeline fragments, and states "founded" or "ended" in a round year before 1800, which in
Wikidata nearly always means "in that century". Every page links into the live map (`?at=lon,lat,zoom` opens a view) and to the next and previous years,
and names its sources. There is room for one or two ads per page (`<div class="ad-slot">`, shown only with
`<body class="ads">`); no ad code is included. Pictures already made are kept unless `--force`; the text is always
made again (all 120 in about two minutes). Years can be given (`node tools/build_pages.cjs --force 1914 1945`),
and several such runs can go at once (with `--force` a year takes several minutes with software rendering; pages
are written when a run ends). The pages and
their pictures (120 pages, about 11 MB of WebP) are listed in `sitemap.xml`.

## Guides, text pages and the menu

`guides/` holds twelve articles and their index, made by `python3 tools/build_guides.py` from `tools/curated/guides/*.md`
(the format is at the top of the script). They were drafted with an AI model from the sources each one lists and say so at
the end; figures "on our map" were measured from `data/`. Their maps (`guides/img/`) are drawn by the site itself:
`NODE_PATH=$(npm root -g) node tools/guide_maps.cjs`. The script also writes the one menu and footer of `about.html`,
`contact.html`, `privacy.html`, `terms.html` and `sources.html`, adds the guides to `sitemap.xml`, and stops on a broken
link. `tools/build_pages.cjs` and `404.html` carry the same menu: change all three together.

The map page has its menu in the top bar (`#siteMenu`, on every screen size) and a short text about the site in its HTML
(`#siteIntro`), which the script moves to the end of the year panel. `sources.html` repeats the list of the map's
"Sources" window: change both when a source is added.

`E2E_ONLY=site node tools/e2e.cjs` checks titles, menus, links and layout of all the text pages, on a computer and on phones.

What about, privacy and terms say about ads lies between `<!--ADS:name-->` and `<!--/ADS-->`: "no ads" now, and the wording
for a site with ads in `tools/curated/ads_on.json`, which `tools/go_live.py --adsense` puts in. The guides are
made in both languages by `tools/build_guides.py`, with the menu and footer of every text page.

## Spanish (its own site)

The Spanish site is https://ngcoding10.github.io/geohistory-es/, the repository ngcoding10/geohistory-es, reached
by the ES / EN link at the top of every page. It is written from this repository by
`python3 -s tools/build_es_repo.py CLONE --keep` and holds no hand-made files: change things here and run it again.
The translation cache (`CACHE.db`, given in place of `--keep` when there is one) is not in the repository. `--keep` does without it:
it pairs the English texts of the commit named in the clone's README.md with the Spanish ones in the clone and keeps every
translation whose English has not changed. Texts that are new or changed stay English unless `tools/curated/es_texts.json` gives
their Spanish; the run lists them. After a large data build, make
a cache of what is still English with `tools/translate_es.py` (its head says how) and give it with `--keep --add CACHE.db`: it fills only
sentences that are still in English and leaves the rest alone. Commit `data/` before running it.

- Interface: every interface text in the modules is written `tx('…')` or ``tx`… ${x} …` `` (`js/i18n.js`). On a page
  with `<html lang="es">` tx looks the English up in `js/es.js` (keys use `{0}`, `{1}` for the values) and gives the
  Spanish; any text not there shows in English. The English page never loads `js/es.js`. A new interface text
  needs `tx` and a line in `js/es.js`. Dates, years and numbers follow the page ("4 de julio de 1776", "44 a. C.",
  "1.604.315"); the year box also reads Spanish dates.
- Pages: the Spanish pages are made here, in `es/` (which this site does not publish, `_config.yml`): `es/index.html`
  from `index.html` by `tools/build_es.py` (run by `tools/build_assets.py`), the era pages by `tools/build_pages.cjs`
  (`es/pages/`), the guides by `tools/build_guides.py` (`es/guides/`), and `es/about.html`, `sources.html`, `privacy.html`,
  `terms.html`, `contact.html`, `404.html` by hand next to the English ones: change both when one changes. build_es_repo.py puts them at the root of the Spanish site, with its links to the code pointing at
  its own copy and those to English pages at this site. An old address under /geohistory/es/ reaches `404.html`,
  which sends it to the same page there.
- Data: the Spanish site has its own `data/events/` and `data/writeups/`, and `centuries.json`, `decades.json`,
  `mapnotes.json`, `occupations.json` and `changes.json`, with their texts machine-translated: event names and descriptions,
  write-up paragraphs, the century and decade texts and the notes, sentence by sentence, with the OPUS-MT
  English-Spanish model (Helsinki-NLP, Apache-2.0) run on the CPU through CTranslate2. A sentence not in the cache
  stays English, as does one that fails the checks in build_es_repo.py (empty, repeating, numbers changed, a name
  in non-Latin letters lost: about 1 sentence in 80). Everything else (borders, flags, rulers, ...) it reads from this site: its page names
  `/geohistory/data/` in `<meta name="gh-shared-data">` and lists its own files in `data-own` (`js/data.js`), so the
  two sites together stay under GitHub Pages' 1 GB limit.
- Texts translated by hand (with an AI model, read through and compared with the English for numbers and links): the guides
  (`tools/curated/guides_es/`), the comments on the era pages (`tools/curated/era_notes_es/`) and what those pages take from
  the data: names of states, descriptions, summaries and events (`tools/curated/es_era_texts.json`). When a guide or comment changes
  in English, change its Spanish too: build_guides.py stops when the two are not built alike, but it cannot see a changed sentence.
  build_pages.cjs lists what has no Spanish yet.
- What stays in English: the names of states, rulers, people and places (on the map and in its panel, not on the era pages), the
  summaries of states, and the titles of the sources. Machine translation reads well for most sentences but can
  translate a name word by word ("Mount Bonaparte Lookout" became "Montaje Bonaparte Mirador").

## Page heads

`index.html` and `about.html` describe the site for search engines in schema.org JSON-LD (a `WebSite` and a free
`WebApplication`; an `AboutPage`). Keep their names, addresses and descriptions in step with the pages' meta tags.
`404.html` is served for a missing address at any depth, so its icons and links use absolute paths under
`/geohistory/`; its small script points them at `/` when the site is served from the root.
Every page at the top level has a Content-Security-Policy meta tag (the era and region pages under `pages/` get
the same line from `tools/build_pages.cjs` the next time they are built) that only forbids plugins (`object-src 'none'`) and changes of
the page's base address (`base-uri 'self'`), and lets forms submit only to the site (`form-action 'self'`; every
form here is handled by script). It deliberately limits no scripts, connections or images: the map tiles,
Firebase, reCAPTCHA and analytics must keep working.

## Empires and their parts

At world zoom an empire is drawn as one power: one colour, one name, no inner borders. Zoom in (past
zoom 3.2) and its parts appear, each with its own name and its own tone of the empire's colour. A click at
world zoom opens the empire with the list of its parts for that year; a click on a part when zoomed in opens
the part, which says "Part of ...". No outline is merged or changed: the edges between the parts are classed as
inner lines (`js/outline.js`) and drawn thin and grey only when zoomed in (`js/groups.js`, `js/map.js`).

A part belongs to an empire only in the years a source says so (`tools/build_empires.py`,
`data/empires.json`): 423 dated memberships, of which 232 are confirmed by Wikidata (the part's item names
an item of the empire as its country, as what it is part of, as its administrative parent, owner, jurisdiction
or what it is a member of, in a statement of any rank but deprecated, or one "part of" step further up).
- 142 come from Cliopatria's member-of field (the Holy Roman Empire and its states, the fiefs of the French
  crown, the Portuguese, Dutch and British possessions before 1886).
- 211 are the dependencies of 1886 to 2019 with the rulers in `tools/dated_units.py`, and 9 come from the sketch
  maps.
- 111 are written for GeoHistory in `tools/curated/empires.json`, each with a source article: the British
  dominions until the Statute of Westminster (1931), the Ottoman vassals, personal unions, and 70 parts that
  no source draws (New Spain and Peru, the two halves of Austria-Hungary, the Crown and Lithuania, the Soviet
  republics, the four Mongol khanates of 1260 to 1293). These are listed in the empire's panel and never drawn.
Not merged although the sources colour them alike: Egypt after the British occupation of 1882, the Congo Free
State (Leopold II's own, not Belgium's), occupied countries, Hanover (in personal union with Great Britain but
never part of its empire), and states only partly inside the Holy Roman Empire (the Habsburg Monarchy,
Brandenburg-Prussia) or France (the Angevin princes' lands, which include Provence).
In round 7 the check also accepts statements of any rank (a place's former country is often
kept beside its current one at a lower rank) and one "part of" step further up: 14 more confirmed (Angola,
Mozambique, Cape Verde and East Timor in the Portuguese Empire, Madagascar in the French, Malta, Brunei, the
Malay states, Australia, South Africa and others in the British); the 187 still unconfirmed were read again and
left as they are (most are colonies whose Wikidata item has no historical country; arguable rather than wrong: Gaza
in Egypt and the West Bank in Jordan in 1948 to 1966). In round 6 the unverified memberships were read one by one; 15 that were wrong were removed or re-dated
(`"exclude"` in `tools/curated/empires.json`, each with its reason): the Carolingian realms count as one
empire only until 887, not 987; the Kingdom of Arles is imperial from 1033, not French; Bahrain is British
from 1861, not 1783; three Silesian duchies were not in the Kingdom of Poland in 1305 to 1313.

## Before and after

Every territory panel has "Before" and "After" (`tools/build_succession.py`, `data/succession.json`), one
step only: what Wikidata lists as replaced and replacing (P1365/P1366, P155/P156), and who held the same
land on the yearly map just before the first year a state is drawn and just after the last (measured on
a grid of points weighted by area). The rules, rewritten in round 6 after the lists were read for 25
well-known states: a holder the maps alone name needs 10% of the land and must hand over within 25 years
of the state's beginning or end (an annexation a century later is not a predecessor); a break-away needs
80% of its own land from the earlier state, at least 5 years on the map, and a large share or a place in
the earlier state's last years; a Wikidata statement is shown only when the maps agree, or when it is on
the state's own item and the two states' Wikidata dates meet within 10 years. A state that first appears
on land another state keeps (a secession) is listed under that state's "After". Each entry says which of
the two it comes from; a click jumps to that state in its year. Round 7 rules: on Cliopatria a holder that did not hold the land two years before is passed over for the one
that did (Gran Colombia's army in Upper Peru in 1824 is not Bolivia's predecessor); an end that is only a
remnant's (under 5% of what the state held ten years before: the Holy Roman Empire's last minor states of 1806)
has no successor from the maps; a change of regime (one state takes 90% of the land) lists beside it only
Wikidata's successors and break-aways (not Saint-Domingue after the Kingdom of France); a state with a shape of
its own needs 8% of the land in its own shape, not only through its parts; when Wikidata names a predecessor
whose end meets the state's beginning, holders the maps name later than that are left out (the maps draw the
state late: the County of Lippe, not the Holy Roman Empire, preceded the Principality); when Wikidata confirms
the state going on across the change of map source in 1886, a colony the second source draws apart is not a
successor (Portugal, not Angola); a Wikidata target whose namesake on the maps was then a part of a third state
is not linked to it and is named by an English alias that names a state (the Republic of China of 1912, not
"Taiwan"); and a state that came out of another and went back into it says so (Pro-Swedish Poland). 1551 of
1579 territories have an entry (1451 links from Wikidata, 3642 from the maps). Known weak spots: a conquest
by a state that first appears on the conquered land reads as a break-away (the Turkish beyliks under the
Byzantine Empire); a name used by both map sources for different states (Vietnam of 1802 to 1885 and of 1976)
has one list; Egypt's predecessor in 1886 is Cliopatria's "British Africa". "Today this is" and, for one of today's countries, "In <year> this was" are measured in the
browser by overlap at sample points, and are approximate.

## State context and event write-ups

Round 9. A click on a state or empire adds collapsible sections under its description: At a glance,
Population, Government & parties, Religion, Leaders, Movements, Discoveries (`js/context.js`, loaded only on a
click from `data/context/<state>.json`, about 9.5 MB in all). Built by `tools/context/` from:

- Population: HYDE 3.2.1 (5 arc-minute grids summed over each state's shape in each year, interpolated between
  the HYDE steps) and the Maddison Project 2023 where a state is close to one of today's countries. Every
  figure is labelled an estimate with its range and source. Not shown: states under 2,500 km², HYDE-only
  figures before 1000 or for states under 100,000 km², very thin densities before 1800, and figures where two
  sources differ more than twofold.
- Government form, official and majority religion, ruling and major parties, leaders: Wikidata statements with
  dates (P122, P140, P3075, P102 and the offices of head of state and government), plus dated hand entries in
  `tools/curated/context/`. A ruling party is named only for a holder in office the whole year, and none during
  cohabitation or for directorial systems.
- Movements: only the hand-written list `tools/curated/context/movements.json` (Wikidata's were too loose).
- Discoveries and inventions: 99 hand-placed ones and Wikidata items with a dated place of discovery or a
  dated workplace of the one discoverer (`tools/context/build_discoveries.py`), shown on the map as the event
  type "Inventions and scientific discoveries" (a ringed dot). The telephone of 1876 is in the United States;
  Gutenberg's press of about 1450 in Mainz, in the Holy Roman Empire.

Spot checks of 50 random values per field, after the rules above, found 1 wrong value in 50 (2%) for
government, party, religion, population and discoveries and none for movements. Coverage per field and era
is in `tools/cache/context/coverage.json` when built; thin before 1000 (population and government) and for
parties before 1900.

Event write-ups (`data/writeups/*.json.gz`, gzipped per event block, about 20 MB, loaded when an event is
opened): 744 hand-written ones (`tools/curated/writeups/t1/`, 2 to 5 paragraphs from two or more fetched
sources each, marked "AI-written", with their sources and the points where sources disagree; an entry whose
sources are being fixed can be held back with `tools/curated/writeups/held.json`; none cites a site that refuses
AI use: the 29 entries of `t1/002`, `003` and `006` that did, EBSCO research starters among them, were re-sourced
from pages fetched again, or the claims that rested on them reworded or left out), and lead
excerpts of the event's English Wikipedia article for the rest (labelled "From Wikipedia", with a link and the
CC BY-SA licence; from the CirrusSearch dump of 22 November 2026; on 7 December 2026 7,690 of their paragraphs
were cleaned of reference lists, boxes and coordinates the dump's text had run on into, 118 sections that held
nothing else were dropped, and 9 excerpts whose lead held nothing else were taken out; then 3,482 more, of
campaign-map legends, captions given twice, labels of dropped pronunciations, maintenance tags such as "[update]",
and sentences cut off after an abbreviation or left without their full stop; and on 8 December 368 more, of
pronunciations left in slashes or square brackets, with their respellings, and full stops doubled inside a
paragraph; then 399 more, of the notice above an article in a script that may not render ("Without proper
rendering support, you may see question marks, boxes, or other symbols instead of Burmese script.", in 330 leads;
5 excerpts held nothing else and were taken out), a template's note that it may be merged, the legend of a
population chart, the dates a template writes before a date ("Henry II ((1133-March-05) (1189-July-06)5 March
1133"), labels of pronunciations left without them, an audio link's "listen" and a bracket doubled; then 268
more: 113 that stopped inside a bracket where the dump or the builder had cut them ("... at 4 a.m. local time (5
a.m.": cut before the bracket, with " …", or without that sentence when what was left of it had no verb; 7
excerpts were then only a name and were taken out, and the builder no longer ends a sentence inside a bracket),
151 that stopped inside a quotation cut after one of its sentences (141 closed: '... the general replied: "What
the hell's it look like happened, boy?"'; 10 cut after an abbreviation, as a bracket is), and 4 that ran on into a
citation ("archived from the original", "retrieved") or a list of links ("See: 2005 Hidalgo state election")).
Events with
neither say
"No detailed source found for this event." The work queue for more hand-written ones is `tools/curated/writeups/queue.json`.

## Known limits

- Borders: 1886 to 2019 have one map per year as on 1 July, drawn for GeoHistory (`tools/build_dated.py`, see below);
  later years show the map of 1 July 2019 (changes since then are not drawn). Events of 2020 and later had been filed under the states of an older
  sketch map of 2010 (without South Sudan, Kosovo or East Timor, and with the World Health Organization's seat in
  Geneva inside France): `tools/event_patch.py`
  gives one at its own point the state drawn there now where that state is in its modern country (41 events: the
  World Health Organization's announcements in Geneva, fighting in Kosovo, South Sudan, Humera and Qamishli, the
  Dili protests of 2025); the Armenia–Azerbaijan clashes of September 2022, whose border point falls in Turkey,
  are filed under Armenia by hand. 3400 BC to 1885 come from
  Cliopatria: a map is stored for each of the 527 years in which the map changes, and every other year
  uses the latest one before it. These are approximate (a state is redrawn every few years, in antiquity
  every few decades). Outlines keep the detail of the sources (simplified to about 1.3 km, coordinates to
  0.001 degrees); the sources themselves generalise inland borders to several kilometres, so a border looks
  angular, not blocky, when you zoom far in. Coasts are sharper than that: the sea is drawn above the
  territories from Natural Earth's 1:10m coastline.
- Today's countries on the map (`data/base/modern.json`: the overlay and "today, mostly") are
  Natural Earth's 1:50m outlines, simplified, with pieces under 600 km² left out unless they are a twentieth of
  their country's land or more (the Gaza Strip, Gozo, Lantau, Anjouan: until 7 December 2026 Palestine was drawn
  without Gaza, and a point there had no country today); the outline of Morocco takes in the west of Western
  Sahara, whose own outline is the land east of it. Natural Earth draws the line of control in two places where
  the yearly maps keep the recognised border and hatch the occupation, so today's map is redrawn there
  (`tools/curated/modern_fix.json`, applied by `tools/modern_patch.py`, which `tools/build_borders.py` calls):
  Crimea is joined to Ukraine along the border the two outlines share, and Israel is cut along the western
  edge of the hatched Golan Heights (Natural Earth's disputed areas), the Heights going to Syria.
  Until 8 December 2026 the 213 events in and off Crimea read "today Russia" (the Yalta Conference, the Battle of
  Kaffa) and 18 on the Golan Heights "today Israel" (Gamla, Banias, the Valley of Tears); the modern country of an
  event (`mc`) is now looked up on the redrawn map (`modern_patch.today`, used by `tools/build_events.py` and by
  `tools/event_patch.py` for the data as built), and five events placed by a war in Crimea follow it.
  The outlines are coarse at the borders and leave out small islands besides: until 22 December 2026 Basel's events
  read "today France", El Paso's "today Mexico", those of the Vatican "today Italy", and Orkney's and the Azores'
  had no country at all. `tools/curated/modern_towns.json` lists 1,511 points of our events near a border with the
  country each is in, and 105 boxes around islands. 943 of the points were found by comparing the map with Natural
  Earth's finer one, 1:10m, and settled by Wikidata's country of the place or by hand, as the finer map errs too;
  the other 568 by asking Wikidata for the items within 1.5 km of 15,140 points near a border, where their country
  was not ours, and read one by one. About 2,970 events have another country by it, about 1,260 have one at last, and
  some 590 at 31 points of a sea, which name no country (the English Channel, the Bay of Bengal), have none any more.
  Macau has a rule of its own beside Gibraltar's. Events at sea have none, nor have those on islands that several
  countries claim.
  The 1:50m map also leaves out Gibraltar, Ceuta, Melilla, the Peñón de Vélez de la Gomera and Alboran
  Island, so an event there was given the nearest country: until 8 December 2026 the 44 events at Gibraltar
  (the sieges, Operation Flavius, the referendum of 2002) read "today Spain" and the 39 at Ceuta,
  Melilla and the Peñón "today Morocco". An 'area' rule in the same file names each of them, with a box and
  its Wikidata item as the source, and the events inside take the territory's country (the United Kingdom,
  Spain). The Battle of Wolf Ravine of 1909, whose point is Melilla's but whose item places it near the city
  and calls it a battle in Morocco, keeps Morocco by hand.
- Peoples without a state, and states Cliopatria lacks, are filled in from the nearest earlier
  historical-basemaps sketch map, drawn pale and without outlines, with italic names. At world zoom they are
  merged into 41 named regions ("Great Plains", "Amazonia and the Guianas"); the peoples themselves appear
  from zoom 3.4. The sketch maps reuse outlines across centuries. `tools/curated/underlay.json` dates or
  renames 40 of the 2,180 names by hand, and `tools/build_underlay_spans.py` limits a name to its Wikidata
  years where the linked item has dates: 484 names are linked to an item, 108 of those have a date, and
  18 were drawn outside those dates and are now cut to them. For most peoples Wikidata has no dates, so
  anachronisms remain. 33 regions that the nearest sketch map lacks are borrowed from another sketch map
  for a documented span of years (Celtic and Germanic peoples, Irish kingdoms, Picts, Sarmatians, Arab
  tribes, Saharan peoples, Rajput states, Gujarat, Spanish Louisiana, Rupert's Land, Quebec, New South Wales,
  the Greek cities of 480 to 405 BC, the Dacians, the Muisca, Travancore):
  the outline is that map's, nothing is drawn by hand, and the panel says which map it comes from. Still blank
  because no source has an outline: most of Germania between the Elbe and the Vistula, Khandesh around 1450,
  Odisha around 1450, the Río de la Plata coast around 1700. (A borrowed region
  whose name equals a Cliopatria state's name of that year is skipped as already drawn: that is why Athens
  stayed blank in 440 BC, with Cliopatria's "Greek City-States" elsewhere; it is now borrowed under another
  name.) Three states that no source draws, or that Cliopatria merges into another, are drawn from OpenHistoricalMap
  (public domain, `tools/curated/ohm_patches.json`): the Malwa Sultanate (1401 to 1561, only where no source draws
  a state), the Dominion of Canada (1867 to 1885, as a part of the British Empire) and Portuguese Goa (1543 to
  1763). `tools/curated/clio_dates.json` re-dates or renames 20 single Cliopatria shapes that outlive their
  state or carry a later name (Khwarezm after 1221, France and Germany in 1870 to 1872, Tang in 907 to 910,
  Mitanni, Great Moravia before 833, Hoysala after 1346, Congress Poland, the Commonwealth of England after the
  Restoration of 1660, England in 1707 and 1708, Great Britain in 1801 and 1802), and draws the Kingdom of
  Scotland again where Cliopatria merges it into England. Scotland kept its own crown, parliament and laws after
  its king became King of England in 1603 (the Union of the Crowns) until the Acts of Union of 1707, but for the
  Commonwealth of the 1650s; Cliopatria draws it inside the Kingdom of England from 1609 to 1639 and from 1660 to
  1706, and leaves it out from 1640 to 1652 (an older sketch map's Scotland, without the islands, showed there).
  Its own outline of 1595 to 1608 is now drawn over England's in 1609 to 1652 and 1660 to 1706, without the part
  of Ulster it takes in ('over' and 'omit' in `clio_dates.json`; the panel says which years of Cliopatria the
  outline comes from); the Commonwealth ends in 1660, Great Britain begins in 1707 and the United Kingdom in 1801
  (Cliopatria: 1662, 1709, 1803). 88 events in Scotland in those years now belong to Scotland (55 had been filed
  under England), and 51 of 1660 to 1661, 1707 to 1708 and 1801 to 1802 to the state of the new name; the flags,
  the state context, the personal union with England (1603 to 1648 and 1660 to 1707, `tools/curated/empires.json`)
  and the before-and-after lists follow. England's population estimate for those years still counts Scotland's
  land, which the source's outline of England takes in. `tools/curated/clio_parts.json` splits 11 Cliopatria rows
  that hold the land of more than one state, or whose label point falls in a far colony; every polygon is still the
  source's own, drawn under the name of the state it belongs to, or left out. Cliopatria's "Duchy of Styria" of
  1260 to 1501 lies in Tyrol and on the Isonzo, not in Styria: it is now the County of Tyrol (to 1271) and the
  County of Gorizia. Its "New Netherland" takes in Pernambuco from 1632 to 1658 and had its label on the Essequibo
  or in Pernambuco: Dutch Brazil is drawn under its own name until 1653 (Recife surrendered in January 1654), and
  New Netherland's label is on the Hudson. Its "Netherlands Antilles" of 1820 to 1885 takes in Suriname (now
  Surinam); its "New Caledonia" of 1856 to 1859 and "French Indochina" of 1860 to 1885 put New Caledonia, Réunion,
  the French settlements in India and Cochinchina under one name (each is now drawn under its own); and it draws
  the Comoros inside French India before 1842 and all four islands as French from 1842, while France took Mayotte
  in 1841 and the other three only from 1886 (they are left out until the source's row that runs into 1886). The
  Dutch Republic's and the Batavian Republic's labels move from Suriname to the Netherlands, French India's from
  Réunion to India. `tools/event_patch.py` gives the 22 events on a split-off part the state drawn there now (six
  in Dutch Brazil, two of 1654 to the Portuguese Empire, three in Gorizia, three in Suriname, one each in
  Cochinchina, New Caledonia and India) or none (five in the Comoros). Known source errors are listed in
  `tools/curated/map_notes.json` (73 notes, one of them that Cliopatria draws Ireland, a kingdom of its own under
  the English crown from 1542, inside England until 1800, and one that both sources draw the princely states, 565
  in 1947 and ruled by their own princes under British paramountcy, inside the East India Company, the British Raj
  and, from 1886, India) and shown in the panel of the territory concerned (round 17's spot
  check of 1500, 1815, 1914 and 1945 added three: the Kazakh Khanate drawn over Samarkand before 1502, the German
  Confederation drawn as one state over Prussia's land and kept in 1867, and one Republic of Haiti over all of
  western Hispaniola in 1807 to 1820; 1914 and 1945 needed none; a fourth followed: the Kabul region that Cliopatria names "Kapisa" in 1475 to 1502); three rows
  that Cliopatria files under a wrong name are renamed (`tools/curated/names.json`: "Assyrian Egypt" for the
  whole Assyrian Empire of 650 to 616 BC, "Ptolemaic Kingdom" for Alexander's conquests of 331 to 324 BC,
  "Western Jin" for the Eastern Jin after 317).
- 1886 to 2019 shows recognised borders. Wartime occupation is an overlay (`tools/curated/occupations.json`,
  `tools/build_occupations.py`): the occupied country keeps its own colour, made faint, under diagonal lines in
  the occupier's colour, and the year panel lists the occupiers, each with a swatch of its lines. Most map colours
  are blue or red, from the flags, and the lines keep only the hue: where two occupiers' lines would look alike in
  one country at the same time, the occupation with less land takes another hue for all its years (`occColors` in
  `js/main.js`), so that in Anatolia in 1919 to 1922 the United Kingdom's lines are blue, Greece's green and
  France's purple. 40 dated rows
  are whole countries or territories (17 with both years confirmed by Wikidata): Poland, Norway, Denmark, the Low
  Countries, Greece, Yugoslavia, the Baltic states, the Philippines, the Dutch East Indies, Malaya, Burma and
  others in 1939 to 1945; Belgium, Serbia, Romania in 1914 to 1918; the West Bank and the Gaza Strip since 1967,
  East Timor in 1975 to 1999. Where only a part was occupied, the part is cut from
  Cliopatria, which has one outline per calendar year of everything a power held: the occupied zone of France
  (1940 to 1942; all of France after), the German and the Soviet parts of Poland (September 1939 to June 1941;
  all of Poland after, as no source found has an outline of what Germany still held in 1944 and 1945), the
  occupied west of the Soviet Union (1942 to 1944), the occupied parts of China (1938 to 1945), northern France
  and western Russia in 1915 to 1918, and the parts of the Ottoman Empire, which the maps draw whole until the
  mandates of 1920, held by the United Kingdom (the land around Basra from November 1914, Mesopotamia from the fall
  of Baghdad in March 1917 and southern Palestine from the capture of Beersheba on 31 October 1917, Palestine, Syria
  and Mesopotamia from October 1918, with the
  Straits in 1919, then the Allied zone of Constantinople and the Straits in 1920 to 1923, in Turkey from the map
  of 1923 until the last Allied troops left on 4 October 1923: British, French and Italian troops held it
  together, and Cliopatria gives it to the British Empire), by France (the coast of Lebanon and Syria with Cilicia in 1919, Cilicia and Alexandretta in
  1920 and 1921), by Russia (the east of Anatolia in 1916 and 1917) and by Greece (the west of Anatolia and
  eastern Thrace in 1920 to 1922; Cliopatria gives Greece no land in Anatolia in 1919, the first year of the Zone of
  Smyrna), and the Allied zones of the Rhineland from 1 December 1918, each power's outline cut to Germany: the
  United Kingdom round Cologne until January 1926 (its outline of 1923 for 1924 to 1926, as the one of 1924 leaves
  out Cologne itself), the United States round Koblenz until it handed its zone to France on 27 January 1923,
  France round Mainz (and round Koblenz from 1923, until the Koblenz zone was evacuated in November 1929; its
  outline takes in the Saar) and Belgium round Aachen until 1929 (90 parts). The Italian-held coast of southern
  Anatolia is not drawn: Cliopatria gives Italy only small coastal pieces there (around Antalya, between Marmaris
  and Fethiye, and at Bodrum), and no source fetched dates them. Nor are the last months of the Rhineland
  occupation, when France held only the zone round Mainz (to 30 June 1930), and the Franco-Belgian occupation of the
  Ruhr (11 January 1923 to 25 August 1925): no source fetched has their outlines, and map notes say so. A part may use the outline of another year, and its panel names that year: 1940's for Poland
  in 1939 (Cliopatria's outlines of 1939 have the borders from before the invasion: cut to Poland they leave only
  slivers of 8 000 and 5 000 km² along the borders), 1915's for Basra in November and December 1914, 1917's for
  the Ottoman lands from January to September 1918 (the outline of 1918 has the land taken from October), 1921's
  for the Greek-held land in 1922 (the outline of 1922 keeps only a small area around Smyrna, while the Greek army
  held its lines until the Turkish offensive of 26 August 1922). Where two occupiers held a
  country in parts, the year's legend lists the parts instead of the country (`"quiet": false` in the curated
  file). Manchukuo is OpenHistoricalMap's outline. Limits: Cliopatria does not say which day of a year an outline
  stands for, and a front moved within a year (the 1942 outline is the front before the summer offensive towards
  Stalingrad; the 1941 outline predates the invasion of the Soviet Union, so 1941 shows only the Baltic states);
  its outlines are coarse (tens of kilometres), and boxes drop the pieces of a cut that do not belong to the part
  named (`omit` in the curated file: British Aden's hinterland, Cyprus and Kuwait, the island of Imbros, and the south of Palestine before
  31 October 1917, which the outline of 1917 has though Beersheba fell only that day); Romania in 1916 to 1918 and Italy in 1943 to 1945 are not cut
  to the occupied part; no source found has the front lines themselves.
- The maps of 1886 to 2019 are drawn for GeoHistory (since 22 December 2026; before that they were CShapes 2.0, whose
  licence, CC BY-NC-SA, forbids commercial use, so a site with ads could not show them). `tools/dated_units.py` is the
  table behind them: the land is cut once into 361 regions that never change shape, each with its holders and the day
  each began, and each state or territory with its name and its ruler, again by day. The dates are the commonly cited
  ones (independence days, the days treaties took effect or land changed hands), written from general history and checked
  by eye against the maps, not against a dataset. A state's outline is the union of its regions, so two neighbours share
  one edge and no gap or overlap can open between them (`tools/build_dated.py` counts the edges that do not match: 0).
  The outlines come from Natural Earth's provinces at 1:10m (public domain) and, for the borders that no longer exist,
  from Cliopatria (CC BY 4.0); the land Germany and Hungary took from Czechoslovakia in 1938 (the Sudetenland, the south
  of Slovakia) and Hungary from Romania in 1940 is cut along OpenHistoricalMap's lines (CC0, `tools/curated/ohm_borders.json`).
  Limits:
  - a line taken from Cliopatria is some kilometres from the true one: measured against today's borders, half of it lies
    within 4 km and nine tenths within 12 km. Pieces thinner than that along another border are not drawn;
  - a border that follows today's province where the old one ran a little beside it is off by as much (the Saar, South
    Tyrol, Alsace-Lorraine, the Kars region). Map notes say so where it matters;
  - outlines are simplified to about 2 km. Only the line of 1949 round the West Bank keeps its detail (about 200 m), as
    it runs through Jerusalem: East Jerusalem is drawn with the West Bank, occupied from June 1967;
  - in Africa and Arabia until about 1914 a colony is drawn with the land Cliopatria gives it that year, which is
    what its ruler held or claimed, and moves in steps of a few years.
- Land that no state or colony of the table covers is filled as the maps before 1886 are (`tools/build_dated_fill.py`): eight
  African states that Cliopatria draws (`tools/curated/dated_fill.json`: the Mahdist State, the Sokoto Caliphate, Wadai, Bornu,
  Ashanti, Hobyo, the Majeerteen Sultanate and the Kingdom of Lunda), with its outline of the year where no unit is, and the
  peoples and regions of the nearest earlier sketch map where neither covers more than 40% of them (240 rows in 19 years).
  The panel names the source and the years of the outline. Cliopatria draws the Mahdist State only from 1890, so its outline
  of 1890 stands in for 1886 to 1889 (it held the Sudan from the fall of Khartoum in January 1885).
  Svalbard belonged to no state until the Svalbard Treaty came into force on 14 August 1925 and is blank until then.
  Cliopatria starts Ibn Saud's state in 1905, so the maps of 1902 to 1904 show Riyadh in Jabal Shammar although he retook it
  in January 1902 (a map note says so).
- Changes that most states do not recognise are not drawn as borders; the land taken is an occupation overlay
  (`tools/curated/occupations.json`), cut from the same regions (`tools/curated/dated_parts.json`):
  - Crimea stays in Ukraine and is hatched in Russia's colour since 18 March 2014. The other land Russia has held since
    2014 (in the Donbas) and since its invasion of 2022 is not drawn, as its front lines move: a map note in Ukraine's
    panel says so.
  - Israel keeps the armistice lines of 1949; the West Bank with East Jerusalem and the Gaza Strip are drawn in outlines of
    their own, the Golan Heights in Syria and the Sinai in Egypt, and all four are hatched in Israel's colour, the Sinai
    until Israel's withdrawal was completed on 25 April 1982.
  - East Timor keeps its own outline and is hatched in Indonesia's colour from the invasion of 7 December 1975 to the end
    of October 1999, and its panel's status reads "Occupied by Indonesia".
  Northern Cyprus is an overlay row from Natural Earth's outline (`ne`), hatched in Turkey's colour since 20 July 1974.
  Western Sahara is drawn as a territory of its own from 1976, ruled by nobody; a map note says that its status is disputed.
  Events are filed under the state the map draws at their point (`tools/event_patch.py`, as the full build places them), so an
  event in Gaza in 1970 is filed under Gaza, not Israel. Jerusalem waits: the line of 1949 runs through the city too
  coarsely to tell its west from its east (a point at Zion Square falls in the West Bank), so events there keep their state.
- A territory changes hands on the day it did, also where the treaty that made it law came later: Austria-Hungary's lands
  go to Poland, the Kingdom of Serbs, Croats and Slovenes, Italy, Romania and Czechoslovakia in October and November 1918,
  so no map after 1918 draws a large Austria or Hungary that no longer existed (a note in Hungary's panel says that the
  Treaty of Trianon made it final only in June 1920). The League of Nations' and the Allies' territories are drawn under
  their own names: the Saar (1920 to 1935 and 1947 to 1956), Danzig, the Free Territory of Trieste (1947 to 1954), the zones
  of Germany and Korea. The Klaipėda Region is drawn in Germany until January 1923; Vilnius in Russia on the maps of 1919 and
  1920 and in Poland from 1921; both have notes. The ports in China leased to foreign powers from 1898 (Kiautschou Bay with
  Qingdao, Weihaiwei, Guangzhouwan, Port Arthur) are too small for the maps and stay in China: a note in its panel lists them.
  A note can name more articles than its own in `sources`; its panel then links each one by its title.
- Colonies carry the name they had at the time and their ruler comes from the same table (`tools/dated_units.py`),
  written from general knowledge; `tools/build_empires.py` marks those that Wikidata confirms.
- Inside the United States the eleven seceded states are filled in the Confederacy's colour from the day of
  each ordinance of secession until 26 May 1865; the border states and Union-held areas are not drawn apart.
- **Licences:** no source with a non-commercial licence is used for the maps (see CREDITS.md). Cliopatria is CC BY 4.0: its
  credit in the Sources window must stay.
- US state borders come from the Newberry atlas from 1783. For 1763 to 1783 the thirteen colonies are
  drawn from their 1783 outlines and marked approximate.
- Events come from Wikidata and follow Wikipedia's coverage: strong for Europe and North America, thin
  for much of Africa, Oceania, Central and Southeast Asia and the distant past. Dates and places can be
  wrong or missing. `data/meta.json` has the full region-by-era table and the share of events placed in a
  modern country.
- Events that Wikidata dates outside the war it files them under are detached from the war or marked
  "doubtful date" (`data/meta.json`, `consistency`).
- Some Wikidata dates are plain slips: the Battle of Calderón Bridge (1811) was dated 2000, the 2022
  Kherson counteroffensive 2020, the 2007 Bali climate conference 2017, and the Gaza war, dated only to
  its decade, was drawn in 2020 and in Iran. Every event whose name or description starts with a year
  ("1128 battle"), or whose name ends with one ("French Constitution of 1946"), more than one year from
  its date, and every event dated only to its decade whose name, description or Wikipedia text gives the
  year, was read by hand against its Wikipedia text (in most cases the excerpt in `data/writeups/`):
  about 210 events. 140 were wrong and are corrected (100 dates; the rest a wrong year or wrong words in
  the name or description, or a wrong place, the date being right). Later passes read the same way the
  events whose description gives a year one off from the date (often a year before Christ counted with a
  year 0: "88 BCE battle" for a battle of 89 BC) and those whose name or description gives one month and
  year that the date does not have (Pioneer 10's launch dated 1973, the Zhuhai car attack of 11 November
  2024 dated 27 December, an election dated by its overseas polling day), or one day (the action of 7 May
  1794 dated 5 May; the Lena massacre and three more dated in the Julian calendar, 13 or 11 days early);
  a day that differs only by time zone (an earthquake at night, UTC) is left. Events that the data has twice (a
  second Wikidata item for the same battle, siege or exhibition, often another language's article; a curated
  event that a Wikidata record repeats; or a flight's record and its shootdown's) are left out, nine in all,
  each checked against the items' pages; a tenth, a second "Holocaust" in 1933, is the Russian Wikipedia's
  article on the Nazi genocides and is named so.
  `tools/curated/event_overrides.json`
  holds them with the other hand corrections (5,541 in all), each with its source, and the app shows each
  with the event, marked "corrected by hand". `tools/event_patch.py` puts new corrections into the built
  data without the build's caches: a re-dated event moves to the event file of its new year with its
  write-up, its timeline rows and its search entry, and takes the state drawn at its place in the new
  year (and its US state or colony, `tools/us_place.py`); a full build applies the same file by the same
  rule. A move that takes a block of years over 900 events has the blocks cut anew as the build cuts them,
  with the write-ups and timeline rows of their events: 1948-1950 became 1948 and 1949 when "The Apartheid
  Regime in South Africa founded", dated by its item's inception of 31 May 1961 (the day South Africa became
  a republic, a record of its own), went to 1948, the item's start time. Where the other year is another stage of the same event (a treaty signed in one year and in force
  in another, a siege begun in one year and ended in another), the date was kept. Left as they are: the
  Battle of Haram (1125 or 1128), the siege of Thessalonica (614 or 616), the Battle of Covadonga (718 or
  722) and the Battle of the Crimissus (341 or 339 BC), which the sources date either way; the Battle of
  Nam Quan, which Wikidata dates 10 May 1855 and Wikipedia 1853; and seven minor events whose name and
  date disagree and for which no text was found to settle it (among them the Lwów pogrom of 1664, dated
  1644, and the 1959 Perlis state election, dated 1955).
- A second pass read the 183 events whose name or description gives a year exactly one off from their
  date. 114 are corrected: 40 dates had the wrong year (the Treaty of Jassy and the Ciurea rail disaster
  carried their Old Style dates, 29 December 1791 and 31 December 1916; the Unification Act of 22 January
  1919 was dated 1918, the Treaty of Corbeil of 1258 carried the date of the Treaty of Paris of 1259, and
  the 2018 Czech Senate election was dated 13 August 2019); 32 names and 54 descriptions were wrong (16
  short descriptions of battles of antiquity, such as "296 BCE battle" for one fought in 297 BC, were one
  year off from a date the Wikipedia article confirms); entries taken from Wikipedia's year pages that
  carried the name of the article they link to now say what happened that year ("Russia banned from the
  2018 Winter Olympics", dated 5 December 2017, was named "2018 Winter Olympics"); and an election to Hong
  Kong's Sanitary Board was placed in London and described as "hanbok (Korean Traditional Clothing)". The
  other 69 are kept for now: the year in the name is the year an event ended or the one the article is
  named for (the 2020 Summer Olympics, held in 2021), the sources give both years, or no text settling it
  has been read yet (most of them minor battles of antiquity whose only text is Wikidata's). Eleven of them
  were settled later from articles fetched since (English and German Wikipedia): three descriptions one year
  off (the Battle of Arrapha, 616 BC; the Second Battle of Beneventum, 212 BC; the Battle of Larissa, 1083),
  four names carrying the year of the article's title rather than of the vote (three New South Wales
  by-elections of 1856 and 1861, and the Queensland referendum of 23 March 1992), the Rif Dimashq clashes
  dated from November 2011 to March 2012, the Djibo massacres given their end in 2020, and two records left
  out (the Battle of Carmona, another name for Ilipa, and a by-election of 1973 that carried the date of the
  1972 general election).
- A third pass read the events whose text names a country other than the one they are filed under, and
  the year-page entries the geocoder put at a point its sentence only names in passing (the Atlantic,
  "the Southern Hemisphere", "40 degrees north"). 121 are corrected: the yellow vests movement was filed
  under Croatia, the Fronde under Belgium, the Mozambican Civil War drawn in Sudan (its point had lost the
  minus sign of its latitude), the 2020 abortion protests in Poland drawn in London, Tacky's War in
  Brazil, the Galle Trilingual Inscription in central China, the Graf Zeppelin at longitude 0 in France;
  27 events of the Netherlands Antilles drawn in the open Caribbean are at Willemstad; 13 Hong Kong
  events, 3 Danish and 15 French elections held in the colonies or overseas are filed under the place
  they were held; and the 2022 Querétaro–Atlas riot, which Wikidata dated AD 40 and put at Camp Nou, is
  at the Estadio Corregidora in Querétaro on 5 March 2022.
- An event's type comes from the classes Wikidata gives it, and some mislead: school shootings, hijackings
  and lynchings were filed as disasters or general events, movements in art, film and thought (Art
  Nouveau, Dada, the Pre-Raphaelites) as revolts, pogroms and murders as wars or battles, and air and
  missile strikes as strikes of workers. `tools/classify.py` (`retype`) files a Wikidata item by its own
  name and description where they say plainly what it was; `tools/build_events.py` and
  `tools/event_patch.py` both apply it. 629 events moved: 342 disasters, 80 general events, 32 revolts, 26
  battles, 8 wars and 2 foundings to massacres and attacks; 90 revolts to cultures and periods; 49 air or
  missile strikes from revolts to battles and sieges. A bombing or an air strike is an attack only where
  its name or description names civilians or a civilian place (the Qana airstrike of 2006); the Blitz and
  the bombing of Dresden stay battles, as do raids, sieges and operations that name no such place. The
  builder's rule that filed a battle with "strike" in its name as a revolt now leaves an air or missile
  strike alone. 41 more were read by hand: the Beslan school siege, the Nord-Ost hostage-taking, the
  Kashmir Princess bombing, the sabotage of the Nord Stream pipelines and 21 more to massacres and attacks
  (among them an attack in Bogotá on 30 January 1993, as its name says, dated 1222); the Grand Siècle, the
  Danish Golden Age, the Gilded Age, agitprop and the Modern Greek Enlightenment to cultures and periods;
  Operation Auca to religion, the Chollima Movement to the economy; the Burning of Edinburgh (1544), a
  Taliban attack on a military base and Operation Cactus-Lilly (1971) to battles and sieges; and year-page
  entries filed by a stray word ("naval" in the founding of Istanbul Technical University, "Allied-occupied
  Vienna" in the release of The Third Man, "mutiny" in the opening of the play The Caine Mutiny
  Court-Martial, a bomb in the Soviet break with Israel in 1953, "erupts" in the fighting between SWAPO
  and the police in South West Africa in 1989). Two descriptions that belonged to other things are left out: the Battle of
  Bothwell Bridge was "1679 musical work/composition", and Operation Cactus-Lilly carried that of the
  Maldives operation of 1988. Aircraft shot down stay disasters. The keyword rules for year-page sentences
  filed riots, wars and fights that "erupt" as volcanic eruptions and a gunman who "opens fire" as an
  opening; with the rules corrected (`classify.rule_type`, which `tools/event_patch.py` applies to the
  year-page entries no override sets), 31 sentences are re-filed: 19 "eruptions" (10 to revolts and
  protests, among them the Klågerup riots of 1811; 4 to massacres and attacks, among them the violence in
  Manipur in 2023; 2 to wars, 2 to battles and sieges, 1 to religion), 10 shootings by gunmen or into a
  crowd to massacres and attacks (the shooting of mourners at Sebokeng in 1991, the attack on a maternity
  hospital in Kabul in 2020) and 2 exchanges of fire to battles and sieges. Three are set by hand: a
  sentencing stays under politics, a demonstration in Bucharest in 1945 under revolts and protests, and a
  struggle between two kings of Essex in 665 goes to politics.
- Events that Wikidata's classes give no type for were filed under the general "Other events". 1,232 of
  them are now filed by the head of their own Wikidata description (`classify.other_type`): 622 to
  cultures and periods (editions of film festivals, the Paris Salons, world's fairs and exhibitions,
  literary and film awards, periods and eras such as the Edo period or the Victorian era), 283 to politics
  and law (trials, scandals, impeachments, diplomatic relations, the legal recognition of same-sex
  marriage, party congresses, political crises), 233 to disasters (plane and bus crashes, building
  collapses, hurricane and typhoon seasons, wildfires, mining disasters), 28 to religion (World Youth Days,
  Eucharistic miracles), 23 to the economy (gold rushes, hyperinflations, trade and price wars, economic
  miracles), 20 to battles and sieges (the Battle of Tsushima among them), 15 to massacres and attacks
  (executions and witch trials) and 8 to wars. A period of political violence or state terror goes to
  massacres and attacks (the Reign of Terror, the Dirty War), a period of politics to politics and law.
  Sports drafts and championships, eclipses, solar cycles, military exercises and cancelled events stay
  general. A creative work whose description says what it is (a novel, a comic, a film, a television
  series, a photograph) goes to cultures and periods: 37 light novels, graphic novels and game conventions
  were filed under politics and law, and a reality television series, the Battle of the Ex Besties, under
  battles. The builder's rule that files a "strike" as a strike of workers also leaves alone a strike on
  or against a country (the Iranian strikes on Israel of October 2024 go from revolts to battles). 22 more
  were read by hand against the lead of their Wikipedia article: the USS Liberty incident, the Crusade of
  1129 and six more to battles and sieges; the Milltown Cemetery attack, the Ningbo plague attack, two
  attacks on tankers in the Gulf of Oman and the missile that hit Donetsk on 14 March 2022 to massacres
  and attacks; the Age of Discovery and the Bone Wars to discovery and exploration; the Second Fitna to
  wars; the Emergency in India and the Egyptian crisis of 2011 to 2014 to politics and law; the Querelle
  des Bouffons, "a battle of musical philosophies", to cultures and periods; the coup of 9 Thermidor to
  revolts; Operation Felix, a campaign that did not take place, and the interception of an American drone
  over the Black Sea in 2023 stay general. Three records are left out: the Battle of Yesil Kol Nor, whose
  item is the war painting of it, and two editions of a music festival in Ouagadougou dated AD 16 and
  AD 22.
- Year-page sentences: a win or a defeat in an election or a match is not a battle. The keyword rules
  filed "Glafcos Clerides defeats incumbent George Vasiliou in the Cypriot presidential election", a
  boxer's knockout and an FA Cup final under battles, and a "landslide victory" in an election under
  disasters. Two rules ahead of the battle rule (`classify._ELECTION`, `classify._SPORT`, the second only
  where the sentence names no army, fleet or fortress) file 11 sentences under politics and law and 7
  under general events. 14 more are set by hand: the victories of Euripides and Sophocles at the drama
  festivals of Athens and the Charioteer of Delphi to cultures and periods; Boyle's law, Ohm's law and a
  conversation on the inverse-square law to discovery and exploration (the word "law" had filed them
  under politics and law); the Olympic marathon of 1908 to general events; Edward Balliol's surrender
  of his title as King of Scotland to rulers; four more to politics and law; a protest in São Paulo in
  1984 and the clash in London in 1979 in which Blair Peach was killed to revolts and protests.
- General events, second pass. One with no description of its own, or one that says no more than "event"
  or "historical event", is filed by its name where the name says what it was (`classify._OTHER_BARE`: an
  outbreak, a crash, an oil spill or a sinking, a declaration of war, an agreement or a treaty, a trial or
  an affair, an exhibition or a prize). More description keywords name space programmes and experiments,
  peace agreements, pandemics and lockdowns, transfers of sovereignty, Supreme Court cases and Security
  Council resolutions, border and territorial disputes, purges and policies, papal encyclicals, expulsions
  and deportations, riots and coups; an item whose name begins "Dissolution of", "Partition of" or "Breakup
  of" goes to new and ended states (the dissolution of a monastery, a parliament or a company excepted),
  and a dynasty of Egypt or a "history of" a country or a city to cultures and periods. 290 are
  re-filed: 98 to politics and law (Plessy v. Ferguson, Brown v. Board of Education, the Nuremberg trials,
  the Liancourt Rocks dispute, the Russification of Finland), 46 to cultures and periods, 33 to disasters,
  25 to discovery and exploration (the Mercury, Apollo, Soyuz and Artemis programmes; the Cavendish,
  Geiger–Marsden and pitch drop experiments), 17 to new and ended states (the dissolution of
  Austria-Hungary, the partition of India, the handover of Hong Kong), 17 to the economy (tulip mania, the
  Soviet five-year plans, Đổi Mới, the Japanese asset price bubble), 14 to revolts and protests, 12 to
  massacres and attacks (the expulsion of the Jews from Spain, the expulsion of the Moriscos, the Nakba),
  11 to religion (papal encyclicals, Our Lady of Fátima), 6 to treaties, 5 to foundings, 5 to epidemics
  and 1 to wars (Canada's declaration of war on Germany in 1939). 104 more were set by hand against the
  lead of their Wikipedia article or their description: 15 conflicts to wars (the Spanish–Moro conflict,
  the pacification of Algeria, the Fatah–Hamas conflict, the Korean DMZ Conflict); 30 to politics and law
  (the Moscow and Dachau trials, the Cod Wars, the fall of the Berlin Wall, the Marian reforms); the Galileo
  affair, the Investiture Controversy, the Miracle of the Sun and the Dissolution of the Monasteries to
  religion; the Revolutions of 1989 to revolts; the Salem witch trials, the Great Purge and the Inner
  Mongolia incident, in which tens of thousands were killed, to massacres and attacks; the January 28
  incident and the defence of Beijing to battles; the Michelson–Morley experiment and the Space Shuttle
  program to discovery; the Second Industrial Revolution and the Soviet sale of Hermitage paintings to the
  economy; the Degenerate Art Exhibition and the Muromachi period to cultures and periods. Seven
  year-page sentences of ships lost in storms (Mardonius's fleet off Mount Athos in 492 BC) go from battles
  to disasters, three crashes of markets and banks (the South Sea Bubble, the Creditanstalt, Long-Term
  Capital Management) from disasters to the economy, and what other governments said and did about the
  Russo-Georgian War, the two Gaza wars and the Russian invasion of Ukraine from revolts to politics and law.
  45 air accidents go to disasters, each by its article's lead: 26 ditchings, crash landings and crashes
  filed as battles (American Airlines Flight 28 of 1942, struck by an army bomber) and 19 filed as general
  events, discoveries (the R101 airship), revolts or politics. Pan Am Flight 281's hijacking goes to massacres and attacks, the grounding of Evo Morales's
  aircraft in Europe and the diversion of Ryanair Flight 4978 to politics and law, and Delta Air Lines
  Flight 89's fuel dump to general events; the Great Depression (filed under Afghanistan) and the financial
  crisis of 2007–2008 go to the economy, worldwide.
- 28 resolutions of the UN Security Council, numbers 1422 to 1747 (2002 to 2007), were dated by their
  number (Resolution 1546 in the year 1546); each is now dated by the lead of its Wikipedia article (as
  stored with the event), and General Assembly Resolution 1761 by its description (1962). 53 records are
  left out: 26 meetings, conferences, edit-a-thons and writing contests of Wikipedia's volunteers (five
  Wikimanias among them), a change to Wikipedia's page design and a page of Wikinews; 23 list pages (the
  candidates of 14 New South Wales elections, three lists of members of the Knesset, a list of the wars of
  Saudi Arabia dated 1747, results by department or region of three elections, the elections of Woodrow
  Wilson, the storms named Fernand); a disambiguation page; and a duplicate of the Siege of Leningrad,
  whose three operations (the Sinyavino and Mga offensives, Operation Nordlicht) are now filed under the
  siege. 14 descriptions that say only what kind of wiki page an item is ("Wikinews article", "Wikimedia
  list article", "jawiki") are left out.
- Plans, hoaxes and legends. A coup, a coup attempt, a conspiracy or a plot that Wikidata classes as a war,
  or an attempted coup classed as a battle, goes to revolts and protests, where some 400 coups already
  were (`classify.retype`), unless it is named a war or described as an armed conflict: 81 are re-filed
  (the Kapp and Beer Hall Putsches, the February 26 Incident, the Soviet coup attempt of 1991 and the
  Turkish one of 2016, the Catilinarian and Oster conspiracies, the Ladder Plot). 73 more are set by hand
  against the lead of their Wikipedia article or their description. Plans that were never carried out go
  from battles and sieges to other events, as Operation Felix already had (the French invasions of Britain
  planned in 1744 and 1759, Plan Rubber, Operations Tracer, Unthinkable and Nordlicht, and Operation
  Downfall, which moves from 1946 to 1945, the year it was cancelled). UFO stories and hoaxes go to other
  events (the Betty and Barney Hill and Travis Walton abductions from disasters; the Varginha UFO, the Mars
  hoax email, the Momo challenge and the sawing-off of Manhattan, now c. 1824, from politics and law). The
  Trojan War goes from battles to wars, its dates approximate; the Nativity, the crucifixion, miracle
  stories (Calanda, Lourdes, the cruse of oil) and the Great Disappointment to religion; the Bargain of
  Judas, dated c. 100 from its century, to c. 30, and the riot and the book burning at Ephesus to c. 55;
  proposals, missions and bills to politics and law (the Spanish match, the Albany Plan, the Hoare–Laval
  Pact, Roosevelt's court-packing bill, the Indiana pi bill, the Cripps Mission). The Royal African
  Company goes to the economy and to London; the Auld Alliance (John Balliol's refusal of Edward I's
  demands in 1294) to politics and law and from Oslo to Scotland; the Frunze Military Academy incident, an
  alleged plot against Kim Il Sung, from c. 1980–1994 to 1992. 9 records are left out: the reign of Pope
  Joan, a story most modern scholars regard as fictional; the Bombay cyclone of 1882, which its own
  sentence calls a hoax; Gustav III's coffee experiment, of questioned authenticity and dated only by its
  century; a theory of where the Battle of Catraeth was fought; a parable, a Gospel miracle dated only by
  its century and an apocryphal subject of art; conspiracy theories about a pope's death; and a planned
  invasion of Silla dated 600, 164 years before the rebellion that its planner led.
- Sentences filed under the wrong article. A sentence of a year article is named after the first of its first
  three links that Wikidata dates to that year; when that article is not the event, the sentence took its
  name, link and excerpt (Ravensburg for Augsburg's charter as a free imperial city in 1276, the House of
  Wisdom for Hulagu Khan entering Baghdad, the dodo for the wreck of the Arnhem, a Japanese era for what
  happened in it). About 140 such records were read by hand. 31 now go by their own sentence, without the
  article's link and excerpt, and are tagged "unverified" like the other sentences that only the year
  article dates (the panel gives them no Wikidata link); 21 that only repeat an event already in the data are
  left out (15 of them filed under Japanese eras: the battles of Anegawa, Miyajima and Nagara-gawa, regents
  and shōguns, the Kyōtoku earthquake, the Great Fire of Angen; also the Pokémon shock, the Phoenix Election
  Riot, the German Coast Uprising), and a second copy of the Koshebe massacre with them; six keep their
  article, an event of that year, and lose the unrelated sentence (the Charter of Liberties, the bull Rachel
  suum videns, the Ypiranga incident, the Motherland Party, and Uruguay's National Party, which moves to
  1836, its founding year). Eight Japanese eras go to cultures and periods, seven openings of railways to the
  economy, and 18 more types, days and places are set (the Cheonho Bridge bus crash from North Korea to
  Seoul, Lithuanian Radio from Vilnius to Kaunas, the bombing of Syria in 2018 from the United States to
  Syria, Caesar's dedication of the temple of Venus Genetrix from Pharsalus to Rome). Dates from the leads of
  the articles: Helvétius died in 1771 (not 1777), Mussorgsky was born on 21 March 1839 (not 1835), Quevedo
  in 1580 (not 1584), Liebknecht was killed in 1919 (not 1929), Couture died on 30 March 1879 (not 29
  March). `tools/event_patch.py`: a record that loses its Wikipedia link also loses that article's excerpt,
  as in a full build.
- Points given for a whole country or state. A sentence that names only China was placed at the point
  Wikidata gives for China as a whole, in Gansu, so it was filed under whatever the map of its year draws
  there: the Tuyuhun, the Tibetan Empire, the Former Liang, the Proto-Tibetan cultures ("Tea drinking gains
  popularity among the Chinese", 708, under the Tibetan Empire). 30 such records go by hand to the capital of
  the state they are about, each from that state's Wikidata item and the capital's: eight kings of the Zhou to
  Luoyang, filed under the Eastern Zhou, whose royal domain the maps do not draw; the Former Qin and the Sui
  to Chang'an; the Liu Song and the Liang to Jiankang; the Ran Wei-Later Zhao war to Ye; the Han-Zhao to
  Linfen; the Later Zhou and the Northern Song (Bi Sheng's movable type, the Jurchen campaigns) to Kaifeng;
  the An Lushan Rebellion to Luoyang, the rebels' capital; the capture of the Goryeo capital to Kaesong; and
  ten sentences about Japan (Empress Suiko, the embassies to the Tang, Tendai) to Japan's own point.
  Wikidata's item for the Umayyad Caliphate gives it a point at Baghdad, so its caliphs took office there:
  14 accessions and six sentences move to Damascus, its capital from 661 to 744 by the same item, and its
  end to Harran (744-750). The Abbasid caliphs all stood at Baghdad, the caliphate's own point: by the
  capitals and years its item gives, seven of 842-870 move to Samarra (836-892) and the 16 caliphs of
  1261-1517 to Cairo; those had been filed under whoever held Baghdad, the Ilkhanate, the Jalayirids, the
  Timurids, the Qara and Aq Qoyunlu. 106 Lords of Moldavia of 1565 to 1859 stood at Suceava, the
  principality's point and its capital until 1564: they move to Iași, its capital from 1564 to 1859 by its
  Wikidata item, filed under the principality (ten had been filed under the Austrian or the Russian Empire,
  which the maps of their years draw at Suceava). The eight Lords of Moldavia of 1347 to 1375 stood at
  Suceava too, which the same item gives as the capital only from 1388: Dragoș moves to Baia (its capital
  1343-1354) and the seven of 1359 to 1375 to Siret (1354-1388). The 22 accessions of Mamluk sultans of 1382
  to 1516 stood at Delhi: the map's Mamluk Sultanate was linked to Wikidata's item for the first dynasty of
  the Delhi Sultanate, which Wikidata also labels "Mamluk Sultanate". Wikidata's item for the office of
  Mamluk sultan gives the Mamluk Sultanate of Egypt as the state it heads, and that state's item gives Cairo
  as its capital: they move to Cairo, filed under the Mamluk Sultanate. `tools/curated/entity_links.json`
  corrects the link, and seven more that the name search of `tools/link_wikidata.py` got wrong (Kastamonu,
  Changshan, Liaodong, Cundinamarca and Thessaly to the right item; Hadhramaut and Kathmandu to none); the
  state's panel now takes its form of government and official religion from the Egyptian state's item, the
  Delhi dynasty's panel no longer lists the sultans of Egypt as its rulers, and the dynasty's founding and
  end are named after its Wikipedia article, "Mamluk dynasty (Delhi)". Seven more links point at the item for the state
  as the map shows it, so that its dates and capital fit: the Emirate of Diriyah at the First Saudi State
  (1744–1818, Diriyah), the Republic of Venezuela at the first republic (1810–1812), Galatia at the region
  (Ancyra), the Macedonian Empire at the ancient kingdom (Aigai, Pella), the Kingdom of Poland at the
  kingdom of 966–1795 (Kraków, Warsaw, Gniezno) the conquests of Alexander at their own item, and the Papua
  of 1907–1948 at the Australian Territory of Papua (1902–1949, Port Moresby) instead of the Indonesian province. Two Ilkhans' accessions that had no
  point, Abaqa's (1265) and Ghazan's (1295), go to Tabriz. The panel says of such a point that it is the
  centre or capital of a country or region the event names (it said "of the state it is filed under", which
  these were not).
- Events at another state's point. A year-article sentence that links no smaller place goes to the point
  of the first state it links, and a Wikidata record with no place of its own to the point of its country's
  item, so many stood where the event did not happen: the Berber and Yemeni revolts in al-Andalus at
  Baghdad, the Holy League's taking of Buda in Russia (the Tsardom of Russia was the first state the
  sentence names), the Hong Kong elections in the United Kingdom or with no point at all, records about
  Indonesia at sea between Borneo and Sulawesi, where Wikidata puts the country, and the Ming court in
  Sichuan. 194 records move by hand, each to the point Wikidata gives for the place the text names, or to
  the capital that the named state's item gives for that year: 63 about Hong Kong (the elections, the
  police force, the typhoons of 1906, 1908 and 1937, the riots of 1966, 1967 and 1981, the protests of 2019)
  to Hong Kong; 19 about Indonesia to Jakarta; eight sentences about Tang China (among them the tea
  drinking of 708) to Chang'an; 24 about the Ming court to Yingtian (Nanjing) for 1368-1402 and to Shuntian
  (Beijing) for 1441-1644 (Wikidata gives Shuntian for 1421-1424 and Yingtian again for 1424-1441, so the
  records of 1403-1440 are left where they were); the Ilkhans to Tabriz and Soltaniyeh by the Ilkhanate's
  Wikipedia article; Mother Teresa's arrival in Calcutta to Kolkata, British India's declaration of war on
  Japan to New Delhi, Finland's independence to Helsinki, the Zirids' break with the Fatimids to Kairouan;
  and 62 to the point of the country or state they name, from the Sasanian Empire in 241 to China in 2020.
  12 sentences that repeat an event already on the map as its own record (the Tumu Crisis, the battles of
  Sarhu, Pułtusk and Zhizhi, the Treaty of Åbo) are left out.
- Events at a state's own point. Wikidata's items give some states a point far from their capitals (the
  Russian Empire in western Siberia, the Soviet Union at 65°N, 90°E, India at 22°48′N, 83°E, the Dutch East
  Indies at 5°S, 120°E in Sulawesi), and records with no place of their own stood there. 145 records move by
  hand to the capital the same item gives for their date, or to the place they name: the emperors of Russia
  and the empire's central acts (the Table of Ranks, the overthrow of Biron and the coups of 1741 and 1762,
  the emancipation reform of 1861) to Saint Petersburg, its de facto capital from 1721 to 1728 and its
  capital from 1730 (those of 1728-1730 are left); the Soviet leaders and the Soviet government's acts (the
  five-year plans, the anthem, the recognition of the People's Republic of China) to Moscow, its capital from
  30 December 1922, 70 in all with the Moscow Trials and Sakharov's arrest, which name it; India's prime
  ministers, the presidential election of 2002 and the demonetisation of 2016 to New Delhi; the
  governors-general of the Dutch East Indies, the Volksraad elections and the founding of Nillmij to Batavia,
  the post-Suharto era to Jakarta; Stolypin's assassination to Kyiv, Warren Hastings' arrival as Governor of
  Bengal and the Hungry generation to Kolkata, Balban's accession and a sultan of Delhi to Delhi; and nine
  sentences to the point of the country they name or the capital of the state they name (Anton II's removal
  to Georgia, the wreck of the São João to South Africa, the Huns' advance into Scythia to Ukraine, the
  Sasanian conquest of Caucasian Albania, Harald Hardrada's return to Norway, the end of the Ostend Company to
  Belgium, a COVID-19 case in a French fishmonger to France, and the Abbasid Caliphate's two cessions of 800
  to the Aghlabids to Kairouan, their capital). Events those points hold that happened elsewhere (uprisings in
  the provinces, wars, launches into space, famines and epidemics) are left where they are. A second pass
  moved 27 more: to a place the sentence or the record's Wikidata item names (Kuibyshev, now Samara; Beijing;
  London; Resht, now Rasht; Cochin; Agra; Bombay; Kyiv, Golda Meir's birthplace; Petrozavodsk; the Lubyanka
  Building; Tbilisi's Philharmonic Hall; the United Nations Headquarters for Khrushchev's shoe-banging
  incident; the point Wikidata gives the Gujarat Sultanate for a sultan's enthronement), or, for an act of
  another state, to that state's capital as its item gives it (Washington for American presidents' acts and
  the Welles Declaration, New Delhi, London, Manila, Moscow for the Tsardom's silver rouble and Peter I's
  provincial reforms, Old Delhi for the Mughal deposition of 1719, Madurai for a Pandya king).
- Rulers need a start date on Wikidata ("position held" or "noble title" with a start); many early and
  minor rulers have none and are missing. For the 150 most significant states on the maps a ruler is known
  for 62.0% of their map years on average; `data/rulers/coverage.json` has the figure per state. Only heads
  of state and of government are listed, plus the party leaders of one-party states, labelled as such (the
  Soviet Union, China, Poland, East Germany, Vietnam, Cuba). The Holy Roman Empire lists its kings and
  emperors only, from a curated list of 43 reigns from 936 to 1806. Curated lists also cover the Ilkhans, the
  khans of the Golden Horde, the Durrani shahs, the main Parthian kings (approximate) and the Maratha
  Chhatrapatis; 291 of the 321 curated reigns have both years confirmed by Wikidata, the rest are tagged
  "curated, unverified". Still empty: the Maya and Sumerian city-states (Wikidata has dated holders only for
  single cities such as Tikal, which are not territories on the maps), Elam, Champa. Wikidata names an office
  in its masculine form whoever holds it, and it lists twelve empresses consort, the wives of Byzantine
  emperors from Aelia Eudoxia (Arcadius) to Anna of Moscow (John VIII), as Byzantine emperors themselves:
  `tools/curated/ruler_map.json` ("people") leaves the consorts out of the Byzantine Empire's rulers in
  office, and 46 women who held an office in their own right (Wilhelmina, Juliana and Beatrix, the four
  empresses of Russia, Victoria as Empress of India, Tamar of Georgia, Ranavalona I to III, Zoe and Theodora
  Porphyrogenita and Irene of Athens) take its title in the form they held it, Queen of the Netherlands
  for King of the Netherlands, each checked against the woman's Wikidata item. Their records of taking office
  follow (45 renamed); the consorts' records (13, with two consorts of Holy Roman Emperors whom Wikidata
  gives that title) and six titles of heirs (Prince of Orange-Nassau, borne from birth; Lord of Balaguer;
  and Hereditary Grand Duke of Luxembourg, under which Guillaume V also stood among Luxembourg's rulers in
  office beside his father from 2000) are left out, as the build leaves out queens consort.
- Year-article sentences are Wikipedia text (CC BY-SA 4.0), shown with a link to the year article. The
  27,601 entries whose date nothing but the year article confirms are tagged "unverified" and ranked last.
  Their type comes from keyword rules (`tools/classify.py`), rewritten in round 5. Judged strictly by one
  reader, a sample of 150 under the old rules had 18 wrong types and 30 left as the general "Event" although
  a specific type applies (48 in 150). Two fresh samples of 150 under the new rules had 15 wrong and 12
  general (27 in 150), and after one more round of rules 8 wrong and 13 general (21 in 150); the last small
  round of rules after that is unmeasured. In round 6 another reader judged a fresh sample of 150 (rules
  unchanged) more strictly: 17 wrong and 27 left general (44 in 150). In round 7 a fresh strict sample under
  the old rules had 21 wrong and 26 general (47 in 150); the rules were rewritten from it and from a second
  sample (a scientific paper is science, a coup is a revolt, a law or a ban is politics, a church office is
  religion, a fire or stampede with deaths is a disaster, a ruler's title must belong to the one who dies, a
  sentence about someone dying is a death, "Muslim" alone is not religious news), and a third fresh sample of
  150, not looked at before, had 15 wrong and 23 general (38 in 150). A sentence that only repeats a verified event of the same year (it
  links to that event, or it has the same day and names) is dropped: 920 were. A sentence that reports a
  ruler taking office on the day of that ruler's event (round 6: also when it is not worded as a succession,
  "Cleopatra declares her son co-ruler as Ptolemy XV Caesarion") only confirms the event: 1,911 were. Two events in one year about the same Wikipedia article are merged (59), and a death
  beside the killing it was ("Death of Julius Caesar", "assassination of Julius Caesar") is merged into it (40).
- Archaeological cultures and early sites carry approximate dates ("c."), sometimes only a century.
- Curated text (decades, state descriptions, period events) is written from general knowledge and tagged
  "curated"; entries whose year Wikidata does not confirm are tagged "curated, unverified".
- The flat map is the default because borders are easier to read; the globe is one tap away. Both were
  checked only in headless Chromium with software rendering, not yet on real phones. No relief or paper
  texture is drawn (no hillshade source was evaluated); the map has a faint vignette only.
- Births and deaths (the 12 most notable per year) are off by default; turn them on under "Event types".
- "Show only" keeps one topic on the map and in the lists: sports, music, theatre and dance, film/TV/radio,
  books and the press, art and architecture, science and technology. `tools/topics.py` reads the topic from the
  event's own name, description and Wikipedia title (for a birth or death, the person's occupation as Wikidata
  describes it: "German pianist and composer" is music), by the word lists in that file, and writes it to the
  events ("g") and `data/topics.json` (the years that have each topic, for "nearest years with some"). Wars,
  battles, rulers, states, treaties and revolts are never tagged; an attack only as sport when it struck a
  stadium or the Olympics. An actor born before 1880 is filed under theatre, not film. With a topic on, births
  and deaths of that topic are shown and the war layer is off. Run it after `tools/event_patch.py`.
- More events per topic come from Wikipedia's "YEAR in sports", "YEAR in music", "YEAR in film", "YEAR in
  theatre", "YEAR in literature", "YEAR in art", "YEAR in science" and "YEAR in television" articles (fetched as
  REST HTML with `tools/context/fetch_pages.py`; Wikipedia limits the rate, so they come in a few at a time),
  and since December 2026 from the Wikipedia dump (`tools/wiki_dump.py`, see below): 5,944 articles of "YEAR
  in" music, film, sports, literature, art, science and television and of their kin (jazz, rock, classical and
  country music, poetry, comics, animation, radio, architecture, baseball, football, golf, chess, aviation,
  rail transport, archaeology, paleontology: `DUMP_KIND` in the tool names each and the kind it is read as).
  A year takes at most 1,000 of these records (the articles in turn, those on the map first), and a crash or a
  hijacking in an aviation or rail article is a disaster or an attack, not science. A line of a baseball
  article that names no place goes at the town of the first club it names ("the Louisville Colonels").
  `tools/topic_years.py` (run with `python3 -I`) keeps the dated lines of their lists, not those under births,
  deaths, anniversaries or references, nor lines under another dated line, nor lines that link no article, and writes them to
  `tools/curated/added/topic_pages.json` (past 30 MB on to `topic_pages_2.json`; 99,590 records);
  `tools/event_patch.py` puts each one in the data with the state on the
  map at its place. The text is the line itself (CC BY-SA), its date is the article's (marked unverified), and
  the panel names the article it came from. A line is placed at the first town our own events already have
  coordinates for (a US town only with its state, a town name only where our events give it one place), else at
  the centre of the country it names, else not on the map; a place it names as where something came from
  ("relocated from Seattle") is not taken. The sports articles before 1880 are short lists in which every
  line counts: a sentence without a date ("Tom Johnson retained his English championship") and a result under
  its sport and a bold country label ("Horse racing (England): The Derby – Rhadamanthus", placed in that
  country) go in as well. A calendar line of 2020 or 2021 ("2020 Boston
  Marathon in Boston") goes in only when it says what happened, as many events of those years were called off,
  and a line that names a cancellation or a postponement never does. A line whose article or text is already
  among the events of that year is left out. Their lists of works go in as well, each with the year alone
  unless the line gives a day: the films released, albums, compositions, operas, musicals, musical films and
  published songs (a line goes in only where it links the work's own article; "Film: All About Eve, directed
  by …"), and the rows of the music articles' "Premieres" tables (composer, work, date and town). A work is
  placed only by the country its line names ("– (Italy)"), a Broadway or London production, or a premiere's
  town; the others are in the lists but not on the map. Dated tables go in too (award ceremonies, film
  festivals, races: the date, the name, the town and the winner where given), and the year's highest-grossing
  films with their rank, distributor and gross. From the literature articles come the year's new books, plays
  and poetry (each with its author), from every article its Awards section (the prize and who won it), and from
  the science articles the lines of each subject section, dated or not. A record added before takes the place its file gives
  when the script places it better (`tools/event_patch.py` moves it).
- International football: `tools/open_football.py` (run with `python3 -I`) reads the CC0 dataset
  international_results (https://github.com/martj42/international_results: `results.csv`, `shootouts.csv`, fetched
  with `tools/context/fetch_pages.py`) and writes `tools/curated/added/football_intl.json` (ids 'tpf…'): every
  men's international to 1949, and from 1950 the matches of the final tournaments (World Cup, European
  Championship, Copa América, Africa Cup of Nations, Asian Cup, Gold Cup and CONCACAF Championship, Oceania Nations
  Cup, Confederations Cup, British Home Championship). A team has the name of its time where the dataset's country
  column gives it ("Soviet Union", "Zaïre"). A match is at its town: Natural Earth's point
  (`tools/curated/places_ne.json`, public domain, written by `tools/places_ne.py`), else our own events' point;
  a US town only where both agree (the dataset gives no state); a town neither has is left out. Records from an
  open dataset carry `ds` (its licence): the panel then says "From the open dataset …" instead of naming Wikipedia.
- Open datasets: `tools/open_data.py` (run with `python3 -I`) reads four datasets fetched with
  `tools/context/fetch_pages.py` and writes `tools/curated/added/open_*.json`: the USGS earthquake catalog
  (public domain; magnitude 7 and over, and 6.5 and over on land, from 1900; ids 'tpq…'), GCAT's orbital launch
  log (J. McDowell, CC BY 4.0; every orbital launch attempt at its launch site; 'tpl…'), the Nobel Prize API (CC0;
  each prize at the town of the laureate's affiliation; 'tpn…') and the SIPRI list of nuclear explosions 1945–1998
  from the CC0 repository rfordatascience/tidytuesday ('tpx…'). A record says only what its row gives and is left
  out where our events already have the same thing on that day near that point.
- More open datasets: `tools/open_more.py` (run with `python3 -I`) reads eight files fetched from
  raw.githubusercontent.com with `tools/context/fetch_pages.py` and writes, into `tools/curated/added/`:
  `open_places_us.json` ('tpg…', town foundings and incorporations quoted from the history notes of the
  U.S. Geographic Names Information System), `open_census_us.json` ('tpk…', the hundred largest places of each
  US census 1790-2010 and each place's first figure, from Stanford's United States Historical City Populations),
  `open_museums_uk.json` ('tpu…', museum openings from the Mapping Museums database), `open_meteorites.json`
  ('tpt…', witnessed meteorite falls), `open_tornadoes.json` ('tpo…', US tornadoes rated 4 or 5 or with five
  deaths or more, 1950-2022), `open_artists.json` ('tpa…', births and deaths of artists in the Tate collection),
  `open_moma.json` ('tpe…', MoMA exhibitions 1929-1989) and `open_fairs.json` ('tpi…', world's fairs).
  `tools/open_football.py --women` writes `football_women.json` ('tpw…') from the same author's women's
  results. Each record says only what its row gives and carries `ds`, the licence. See CREDITS.md.
- Foundings from ROR: `tools/open_ror.py` (run with `python3 -I`) reads the Research Organization Registry's data
  dump (a zip from zenodo.org, CC0, fetched with `tools/context/fetch_pages.py`; read in place, not unpacked) and
  writes `tools/curated/added/open_ror.json` ('tpr…'): the founding of each organisation with a year and a town
  that was established before 1900, or is a school, university, library or museum from before 1950, or links an
  English Wikipedia article (which the panel then links). Companies' branches are left out.
- Much-cited papers from OpenAlex: `tools/open_openalex.py` (run with `python3 -I`) reads answers of the OpenAlex
  works API (CC0; the 100 most-cited articles, books and chapters of each year since 1900, and the 6 most-cited
  of each year since 1950 with an author in each of 135 countries) and the ROR dump, and writes
  `open_openalex.json` ('tpoa…', topic science): 40 works a year overall at the first author's institution, and
  3 a year for each country at the first institution there, with 25 citations or more and at most 3 a year in
  one town.
- Conflict events, concerts and venues: `tools/open_ucdp.py` reads the UCDP Georeferenced Event Dataset zip
  (CC BY 4.0) and writes `open_ucdp.json` ('tpv…'): events of 1989–2025 with a best estimate of 25 deaths or
  more, a known town and days inside one month, worded as the programme's record and estimate.
  `tools/open_nyphil.py` reads the New York Philharmonic's Performance History (CC0) and writes
  `open_nyphil.json` ('tpy…'): one record for each day the orchestra played outside New York City.
  `tools/open_amph.py` writes `open_amph.json` ('tph…') from the public-domain roman-amphitheaters dataset, and
  `tools/open_venues.py --westend` writes `open_westend.json` ('tps…') from the London West End Theatres list
  (CC BY 4.0). All run with `python3 -I` on files fetched with `tools/context/fetch_pages.py`.
- Club seasons and film locations: `tools/open_baseball.py` reads the Lahman Baseball Database's tables
  (CC BY-SA 3.0; R data files, read with the `rdata` package given by `--lib`) and writes `open_baseball.json`
  ('tpb…'): each club's season with wins, losses, park and attendance at the park's town, and the World Series
  and League Championship Series. `tools/open_clubs.py` reads the public-domain football.csv season files and
  the openfootball club list and writes `open_clubs.json` ('tpj…'): each club's league season (wins, draws,
  losses, goals) at the club's town, dated by its last match. `tools/open_film.py --sf` writes
  `open_film_sf.json` ('tpz…') from San Francisco's public-domain list of filming locations.
- Solar eclipses: `tools/open_eclipse.py` reads the century pages of NASA's Five Millennium Catalog of Solar
  Eclipses and writes `open_eclipses.json` ('tpd…'): each total, annular or hybrid eclipse up to today whose
  point of greatest eclipse lies on land, with its duration and path width. The catalogue asks for the
  acknowledgment "Eclipse Predictions by Fred Espenak (NASA's GSFC)", which each record carries.
- Storm landfalls: `tools/open_hurricanes.py` reads HURDAT2 (public domain) and writes `open_hurricanes.json`
  ('tp9…'): each row marked as a landfall of a hurricane or tropical storm, with its wind and pressure; storms
  our events already name are left out.
- Historical earthquakes, tsunamis and eruptions: `tools/open_ncei.py` (run with `python3 -I`) reads the answers of
  NOAA NCEI's Hazard Service API (the Global Significant Earthquake Database from 2150 BC, the Global Historical
  Tsunami Database and the Significant Volcanic Eruptions Database from 4360 BC; U.S. Government work, public domain;
  fetched with `tools/context/fetch_pages.py`) and writes `open_ncei_quakes.json` ('tp2q…'), `open_ncei_tsunamis.json`
  ('tp2t…') and `open_ncei_eruptions.json` ('tp2v…'): each event with a point, worded from its row (the place as the
  database names it, magnitude or Volcanic Explosivity Index, deaths, injuries, houses destroyed, or the database's
  coded estimate where it gives no figure: "many deaths (about 101 to 1,000)"). A tsunami raised by an earthquake or
  an eruption of these files is told in that record; only definite and probable tsunamis are taken. One is left out
  where our events already have an earthquake (tsunami, eruption) of that year, and day where both give one, within
  about 300 km (150 km for an eruption), and so are three rows whose point lies on land far outside the country they
  name (Rome and Lake Vico placed on Crete). Dates before AD 1 without a month are shown as approximate. The third
  database also lists what a volcano did without erupting, and marks it so: 61 records are named for what happened
  ("Volcanic gas at Hakkodasan", "Mudflow at Merapi"), and 12 that another record tells are left out (until
  22 December 2026 all 73 read "Eruption of …").
- European earthquakes of 1000 to 1899: `tools/epica_quakes.py` (run with `python3 -I`) reads the spreadsheet of
  EPICA, the European PreInstrumental earthquake CAtalogue (Rovida and Antonucci, INGV, version 1.1, CC BY 4.0;
  5,703 earthquakes of Mw 4 or more in Europe, western Turkey and the seas around them), takes the 706 that were
  heavily damaging or worse at the epicentre (intensity 8 or more) or reached Mw 6.0, and writes `epica_quakes.json`
  ('tp2k…'): 371 records at the epicentre, with the date, Mw, the epicentral intensity in the scale's words and the
  number of places the estimate rests on, linking the earthquake's page on the AHEAD portal. The catalogue's area
  names are put into English ("Calabria meridionale": southern Calabria; "Reatino": the country around Rieti;
  "V af Heklu": west of Hekla; "Redestos": Rodosto (Tekirdağ)), the name it gives quoted in the text. The deep earthquakes under the bend of the
  Carpathians, which EPICA leaves unnamed, are put at Vrancea (25), and 25 others with no name, or only a region's
  code, are named by their country. The country is the one the place lies in where the point falls in another's
  outline (Corfu off Albania, Kos off Turkey). Left out: 333 our events already have (an earthquake of that year,
  and day where both give one, within 300 km; nearly all are NOAA's) and two second shocks of one day within 50 km.
- Earthquakes of antiquity and of the medieval Mediterranean: `tools/cfti_quakes.py` (run with `python3 -I`) reads
  the table of epicentres of CFTI5Med, the Catalogue of Strong Earthquakes in Italy (461 BC to 1997) and in the
  Mediterranean area (760 BC to 1500) (Guidoboni and others, INGV, 2018; CC BY 4.0), as its authors deposited it at
  PANGAEA. It takes the earthquakes before 1000, and those of 1000 to 1500 outside the area EPICA covers from 1000
  (North Africa, Cyprus, the Levant, eastern Anatolia and the Caucasus), that were heavily damaging or worse at the
  epicentre (intensity 8 or more) or reached magnitude 6.0, and writes `cfti_quakes.json` ('tp1k…'): 119 records
  with the date, the magnitude and intensity the catalogue estimates from the effects and the number of places they
  rest on, linking the earthquake's page in the catalogue. The area names are put into English, with the ancient
  name where the place had one ("Geyre": Aphrodisias, "Izmit": Nicomedia, "Tudmur": Palmyra; Istanbul is
  Constantinople), and an epicentre put at the middle of a region is marked as an approximate place (77).
  Left out: those the catalogue marks false or doubtful (3), and 97 that our events already have (an earthquake or
  tsunami within 300 km of the same date; before 1000, whose sources often differ on the year and the day, of a
  year either side), and the Sparta earthquake, which it dates to 469 BC and our events to 464 BC.
- Roman inscriptions dated to a year: `tools/edh_inscriptions.py` (run with `python3 -I`) reads the inscriptions
  table of the Epigraphic Database Heidelberg (EDH; open data, CC BY-SA 4.0, edh_data_text.csv) and writes
  `edh_inscriptions.json` ('tp1h…'): of its 82,450 inscriptions, the 3,529 it dates to one year (by the consuls of
  the year or an emperor's titles; 529 to the day) and the 1,127 it dates to one of two years (an emperor's year of
  tribunician power began on 10 December; those are shown at the first year, as approximate), at the place where
  each was found. 3,905 records, mostly of AD 100 to 300 (2,764), in the provinces from Britain to Syria and Africa:
  741 milestones, 162 building works ("Baths restored at Micia under Septimius Severus", "Road cut through the
  mountains at Golubac under Claudius"; the building and the verb found in the Latin text, "built" or "restored"
  as the first verb has it: the Colosseum's text of 79 or 80, recut when it was restored in the 5th century, says
  "built"), 358 other building inscriptions, 623 dedications to named gods ("Altar to Jupiter Optimus Maximus and
  Juno Regina at Aquincum") and 370 votive inscriptions whose god the rules do not find, 325 honours to emperors
  and 411 to others, 144 military diplomas (with the province's army where the text names it), 82 laws, decrees,
  letters and pacts of hospitality or patronage ("Letter of Titus found at Munigua"), 57 boundary stones, 304 dated
  epitaphs, 78 lists and 250 others. An emperor is named only when the text names him and he reigned that year (a
  table of the emperors to 476 with the Gallic ones: a milestone of 262 in Spain is of Postumus); two named in one
  text only when they ruled together all that year (1,426 labels name one). The description quotes the start of
  the text as EDH edits it and links its page. Several of one kind, place and year are one record (276 merged).
  Left out: owners' and makers' marks, labels and acclamations (197), those without a point (264) or a place name
  (11), and three others. They are minor records (s 1); our events had no inscriptions before. A few repeat a
  Wikidata building ("Building inscription of Vespasian at Brixia" and "Capitolium built", 73).
- Ancient Olympic Games: `tools/ancient_olympics.py` (run with `python3 -I`) reads Wikipedia's "List of ancient
  Olympic victors" (REST HTML, fetched with `tools/context/fetch_pages.py`) and writes `ancient_olympics.json`
  ('tp1o…'): one record for each Olympiad the list names a victor of, 776 BC to AD 385 (271 Games, 1,004 victors),
  at Olympia under sport. The label names the winner of the stadion, after whom the Greeks named the Olympiad; the
  text lists every victor the table gives, with the event, the victor's city and the ancient sources it names. Our
  events had no ancient Games before.
- Roman consuls: `tools/roman_consuls.py` (run with `python3 -I`) reads Wikipedia's "List of Roman consuls" the same
  way and writes `roman_consuls.json` ('tp1c…'): one record a year at Rome under politics, 509 BC to AD 541, with the
  ordinary consuls (or the consular tribunes, the decemvirs, or the dictator of one of the four "dictator years") in
  the label and the suffect consuls in the text, the names as the list writes them ("L. Junius Brutus"). Years in
  which our events already have a consul taking office (887 consuls, from Wikidata's "position held") are left out,
  so it fills the other 520 years. An annulled election stays in the text, and the label names the consuls who
  replaced them. The lines of both lists are marked unverified, like the other lines taken from Wikipedia's lists,
  and the panel names the article.
- Towns, buildings and religious houses before 1600: `tools/wd_early.py` asks Wikidata (CC0) for items with a point
  on 2 or more Wikipedia editions whose inception (P571) or earliest written record (P1249) falls before 1600, walks
  their classes up to a few roots (monastery, place of worship, fortification, settlement, organisation, structure,
  administrative unit, archaeological site) and writes `wd_early_built.json` ('tp1b…': "Rouen Cathedral built",
  "Kloster Ihlow founded", "Alpes Maritimae established") and `wd_early_mentions.json` ('tp1m…': "Diefenbach first
  mentioned in writing"). The earlier passes took such items only when very well known or in the thin regions, so
  Europe, the Middle East and Asia had almost none of them. An item of another class (an object, a pottery type, a
  cave, a mine) is left out. An item with both dates within ten years gets one record: a town its first mention, a
  building its date. In Romania, Moldova, Ukraine, Belarus, Russia and Slovakia a village's inception on Wikidata is
  mostly the year a document first names it (the Romanian items cite lists of first attestations; of the items with
  both dates, 96% of the Slovak ones, 63% of the Ukrainian and half of the Russian give the same year for both), so a
  settlement there dated from 1000 on is "first recorded", and its text says why. Left out: a date before 800 in the
  north and east for a place on fewer than 10 editions (Wikidata has Russian villages "founded" in AD 2 to 70,
  centuries typed as years), items our events already have (by Wikidata item, by English Wikipedia title within ten
  years, or by name within five), and a second item of one name and year. At most 50 inceptions a year (12 in one of
  today's countries, 6 of them towns) and 30 first mentions (8 in one country) are kept, the best known first; but
  the cap of a year is the world's, and Europe's best-known items filled it (a temple in Japan on 2 or 3 editions
  lost its place to a church in Germany on 5), so outside Europe an item past the cap of the year is kept too, the
  cap of its country still holding: 18,741 and 8,809 records (271 of them past the cap, 222 in East Asia, most of
  them temples and castles of Japan in the 1500s). A building whose name many towns share (a church named for its saint, "Stadtkirche",
  "Kloster") gets its town in brackets: "Marienkirche (Lödla) first mentioned in writing". The text is the item's English description and the date Wikidata gives. A building
  scores as the other foundings do (0.4 a Wikipedia edition); a settlement counts only its editions beyond 20, as
  bots wrote stubs of most villages of Central and Eastern Europe in a score of wikis (a Slovak village on 25
  editions scores 2, Funchal on 110 scores 36). The same pass reads the end (P576, "dissolved, abolished or
  demolished") of such items before 1600 and writes `wd_early_ends.json` ('tp1x…', at most 30 a year and 8 in one
  country): a religious house "dissolved" (338, most of them in the Reformation: Sorø Abbey 1538, Basingwerk Abbey
  1536), a district, county or Roman province "abolished" (178, under politics), a castle, a fort or an
  archaeological site "abandoned" (233), an organisation "dissolved" (the House of Wisdom 1258, King's Hall,
  Cambridge 1546) and a noble family that "dies out". A church, a building or a town gets an end only when its
  description says it is gone ("former", "ruined", "destroyed", "ancient"), and is then said to "end" unless the
  description says how: Wikidata gives the dissolution of a cathedral's priory as the end of the cathedral, so
  Norwich Cathedral, Bath Abbey and St Albans would be "destroyed" in the 1530s while they stand (128 left out).
  Muslim Granada, Saragossa and Madrid, items for a city under one rule, "end" rather than being abandoned: 812
  records.
- People before 1600: `tools/wd_people_early.py` asks Wikidata (CC0), slice by slice of time, for people on 8 or
  more Wikipedia editions born or dead before 1600 whose place of birth or death has a point, and writes
  `wd_people_early.json`: births ('tp1pb…') and deaths ('tp1pd…') at that place, dated as the build dates people
  (a preferred statement first; a date known only to the century is left out, one known to the decade is shown as
  "c."). The people pass of `tools/fetch_extra.py` takes people on 40 editions or more, which left one or two
  births a year before 1400 (185 in the whole 13th century). People our events already have (by Wikidata item, or
  the same name within a year) are left out, and so are those without an English name; at most 40 births and 40
  deaths a year are kept, the best known first, and 12 of them in one of today's countries: 11,549 births and
  12,857 deaths, from Hasdrubal the Fair and Zhao Yun to the bishops, scholars, poets and nobles of the Middle Ages.
  People whose description calls them legendary, mythical or fictional are left out (37: the mythical kings of
  Sparta and Alba Longa, a "legendary first king" of the Shang), as their dates are tradition, not record. The text
  is Wikidata's description, without the database numbers some carry ("Cao Wei Empress Dowager; CBDB ID=135004");
  the score is a third of the editions, as for the other people. `--thin` does the same for the thinnest
  centuries, before 1000, with the people on 4 to 7 editions, filling each year's caps only as far as the first pass
  left room, and writes `wd_people_thin.json`: 736 births and 1,361 deaths more (Maya kings of Copán, Tang monks,
  Merovingian saints, Abbasid scholars). `--world` takes the people of 1000 to 1600 on 4 to 7 editions whose place
  is outside Europe, as 79% of the first pass's records of those centuries are European (China had 364 for six
  centuries): at most 24 births and 24 deaths a year and 8 in one country, written to `wd_people_world.json`
  (1,058 births and 1,175 deaths: samurai and daimyo, Ottoman poets, Song and Ming officials, Mamluk scholars,
  kings of Pinya and Ava, an Inca queen at Quito). `--far` goes down to the people on 2 or 3 editions before 1600
  whose place is in the regions our early events have least of (Africa, South, Southeast and Central Asia, the
  Americas and Oceania; not Europe, the Middle East or East Asia): at most 12 births and 12 deaths a year and 4 in
  one country, written to `wd_people_far.json` (350 births and 533 deaths: princes and queens of Ava and Pegu,
  scholars of Cairo, a Zapotec king of Zaachila, bishops and conquistadors of the Spanish Indies). `--east` does the
  same for the Middle East and East Asia (with Iran), with the same caps, written to `wd_people_east.json` (696
  births and 859 deaths: 934 in the Middle East, 530 in East Asia and 91 in Iran; Abbasid and Mamluk scholars,
  Byzantine princes, Ming officials, Japanese monks and samurai, Joseon scholars). The names of these lesser-known
  people are less often in English: 235 with none are left out, and some kept are in another language or a rough
  transliteration ("Aḥmad ibn ʻUmar almzjd"), and some places are a province or country. `--unplaced`
  lists the people of the first pass whose place of birth or death has no point, or who have none, without a place
  ('tp1ub…', 'tp1ud…'), when the date is known to the year: at most 12 births and 12 deaths a year, the best known
  first, unless another event of ours of that year or the next or last tells of the birth or death ("King
  Phriapatius of Parthia dies", 98). Births before AD 1 are left out, as the birth years of the rulers of antiquity
  are mostly reckoned back from a reign, and deaths before 500 BC are shown as "c.": 2,793 births and 5,492 deaths
  in `wd_people_unplaced.json`. People whose description calls them longevity claimants ("Old Tom Parr") are left
  out with the legendary ones, and so is the stock description "person represented in or related to a manuscript".
  As the passes ask for dates slice by slice, a wrong year makes a person of that year (an Australian Army Reserve
  officer born in AD 3, "Iranian footballer (born 1998)" under 200, a South Korean actor born in 1991 under 1492):
  `tools/people_sanity.py` checks each person against every date of birth and death Wikidata has for them and the
  years, centuries and words of the description, read as AD or as of the Hijra, and leaves out a person with
  another date of the same kind more than 30 years away, a life longer than 110 years or shorter than nothing, a
  year three centuries from every year the description names, or the words of a later world (226 records of these
  files and the two of 1600 to 1800: saints given 120 years, centenarian claims, Wikidata's conflations, and the
  television writers and ice hockey players). The places of the people in the Americas and Oceania were checked
  against the places' own start: a later namesake across the ocean is put right where the place meant is known
  (Thomas of Woodstock "born in Woodstock, Ontario", Margaret Fell "dead in Swarthmore, Pennsylvania", Ibn Hamza
  al-Maghribi in Mecca, California: 12), or the record left out (5). Each slice sees only its own dates, so a person
  with two dates of death, 1576 and 1600, was in two passes: the passes of 1600 to 1800 leave a birth or death of
  the earlier passes to them.
  A place of birth or death that is a whole country ("Japan", "Egypt": 799 records of these files) is marked as an
  approximate place, as its point is the country's.
- Era names: `tools/wd_eras.py` asks Wikidata (CC0) for the Japanese eras (Q24706) and the other era names of
  China, Korea and their neighbours (Q256408, Q845538, Q698350, Q2420465) that have a start time, and writes
  `wd_eras.json` ('tp1j…'): "Meiō era begins in Japan" (July 1492), "Jingtai era begins in Ming China", under
  politics, at the seat of the court that used it: Asuka, Naniwa, Nara, Kyoto and Tokyo for Japan, with the eras of
  the Southern Court of 1336 to 1392 at Yoshino; for China the capital of the dynasty its Wikidata country or its
  description names ("era name of the Eastern Han dynasty": Luoyang; the Tang at Chang'an, at Luoyang under Wu
  Zetian; the Ming at Nanjing until 1421, then Beijing), and Gyeongju, Kaesong, Seoul and the capitals of Balhae and
  Taebong for Korea. An era whose dynasty is named nowhere is left out (54, and "era name of Yuan Shikai" is not the
  Yuan dynasty's), and so are those our events already have: 207 Japanese eras and 285 others. Our events had one
  Japanese era before (Kyōroku). The text is Wikidata's description and the dates it gives; the score is a third of
  the item's Wikipedia editions.
- Events before 1600 on one or two Wikipedia editions: `tools/wd_early_events.py` asks Wikidata (CC0) for items
  with a point in time or start time before 1600 on 1 or 2 editions that have a point or a located place (the event
  pass, `tools/fetch_events.py`, starts at 3), classes them with the event pass's own roots and keeps battles, wars,
  revolts, massacres, treaties, councils and synods, diets and other political events, epidemics and disasters, with
  the details the event pass gives (participants, the war it is part of, the place). Of 4,678 candidates, 2,849
  were already in our events; 799 are written to `wd_early_events.json` ('tp1e…'): 259 battles and sieges, 211
  political events (the Cortes of Aragon and Catalonia, the Polish Sejm, Swedish Riksdag and imperial diets), 90
  councils and synods, 56 treaties, 58 wars, 50 massacres. A name in another language has its head word put in
  English where the rest is a plain proper name ("Bataille de Montlhéry" -> "Battle of Montlhéry", "Premier concile
  de Mâcon" -> "First Council of Mâcon", "Riksdagen 1544" -> "Riksdag of 1544", "Sejm piotrkowski 1548" -> "Sejm of
  1548 at Piotrków Trybunalski", "Sejm d'exécution 1562-1563" -> "Execution Sejm of 1562-1563", "Memminger
  Vertrag" -> "Treaty of Memmingen"); about 20 stay as they are. Left out: a date that its own description or name
  contradicts (an 1895 colliery disaster dated 189), earthquakes, tsunamis and eruptions (NOAA's catalogues
  have them; the storm floods of the North Sea, which they do not have, are kept: "Storm flood of 1220"), the ancient Olympiads (`ancient_olympics.json` has them), works and objects that Wikidata files under a
  political class (a legend, a cult image), an event of every year with no year in its name ("Holy Week in
  Ateca"), events whose name our events of that year already give, and the second of two items of one event in a
  year.
- Bishops, abbots and city offices before 1600: `tools/wd_offices.py` asks Wikidata (CC0) for the positions held
  (P39) with a start before 1600 that are an office of the church (bishop, archbishop, patriarch, abbot or abbess,
  at any depth of "instance of" or "subclass of") or of a city or province (mayor, governor, the Sheriffs of
  London, the Captains Regent of San Marino), and every such term of a person on one or more Wikipedia editions.
  The rulers pass takes heads of state and government only, so our events had 22 church offices and 3 Lord
  Mayors of London before 1600. Titular, auxiliary and coadjutor bishops, bishops-elect and administrators are left
  out. A term becomes "Anselm of Canterbury becomes Archbishop of Canterbury" (religion) or "William Walworth
  becomes Lord Mayor of London" (politics) in the year it starts, with the person's description and the year the term ended. The title is the
  office's own ("Roman Catholic Bishop of Verdun" -> "Bishop of Verdun") or, for a general office ("diocesan
  bishop"), made from the diocese the statement names ("Roman Catholic Archdiocese of Toledo" -> "Archbishop of
  Toledo"). The place is the one whose name the title gives: Wikidata's headquarters of a diocese is often its
  seat of today (the bishops of Basel at Solothurn, of Gurk at Klagenfurt, of Langres at Chaumont, and some at
  Vatican City), so a headquarters that is not the place in the title gives way to the best known item of that
  name (on 10 editions or more) within 250 km of it; a city office is never placed at its town hall. Sees that
  moved are placed by year (the Coptic popes at Alexandria until 1047, then Cairo; the Greek patriarchs of Antioch
  at Antioch until 1342), the Latin patriarchs only while the crusader states stood, and offices without a see or
  placed at an empire's capital (a Governor of the Río de la Plata at Toledo) or at a capital not yet founded
  (Quebec) are left out, as are khans that
  Wikidata files as governors, a person's second term in one office and terms our events already have (the same
  person or name becoming something within a year); one term that Wikidata gives under two titles ("Patriarch of
  Aquileia" and "Patriarch of Patriarchate of Aquileia") is told once, under the office's own. A name's
  disambiguation ("Rudolph, Count of Montfort-Feldkirch (d.1334)", "Vicente (obispo de Huesca)") is left off, and
  French ordinals are put in English ("Jean Ier" -> "Jean I"). At most 30 a year, the best known first, and 10 in one of
  today's countries; but the cap of a year is the world's and Europe's bishops filled it, so outside Europe and North
  America an office past the cap of the year is kept, the cap of its country still holding (31, all of the 1500s:
  the bishops of Cartagena de Indias, Coro, Goa, Cochin, Macau and São Tomé, the governors of Venezuela and
  Guatemala). A title that Wikidata gives in a later form is put in the form of the time ("Archbishop of Singapore"
  -> "Bishop of Malacca", "Governor of Bukhara" -> "Khan of Bukhara", "Archbishop of Sucre" -> "Bishop of La Plata o
  Charcas", Manila a bishopric until 1595), and a place that is the see itself is named as the title names it
  ("Roman Catholic Diocese of Reval" -> "Reval"): 10,609 records (9,895 church offices, 714 civic), mostly of the
  13th to 16th centuries, from
  Ambrose at Milan in 374 and Bernard at Clairvaux to the Lord Mayors of London and York. The score is a fifth of
  the person's Wikipedia editions (a birth or death scores a third): the office is less news than the person, and
  a pope's earlier sees ("Julius II becomes Bishop of Mende") should not lead a year. A term that starts before the
  holder's birth or after their death, by every date Wikidata has for them, is a wrong year and left out (20, and
  one of 1600 to 1800; "Miklós Csáky becomes Bishop of Nitra" was dated 1501, for a man born in 1698).
- Marriages before 1600: `tools/wd_marriages.py` asks Wikidata (CC0) for the spouse statements (P26) with a start
  before 1600 and a place of marriage (P2842), about one in fourteen of the 15,000 such statements, and writes
  `wd_marriages.json` ('tp1w…'): "Marriage of Augustus and Livia" (Rome, 38 BC), "Marriage of Albrecht Dürer and
  Agnes Dürer" (Nuremberg, 1494), "Marriage of James VI and I and Anne of Denmark" (the Old Bishop's Palace in Oslo,
  1589), under other events, at the place of the marriage (or the place it lies in), the better known spouse
  first, with both descriptions. A marriage stated from both sides gives one record, the fuller date first; one
  dated only to the decade, one of a person without a name ("first wife of Ibn Battuta") or an English name, and
  one our events already have (both first names in a marriage of the same year or the next) are left out, and so
  is one made before a spouse was 2 or after one died, by every date Wikidata has for them (6: "Marriage of Samuel
  Koechlin and Élisabeth Hofer" was dated 175, for a couple of the 1750s): 527
  records, mostly of the 15th and 16th centuries and half of them German nobility, as Wikidata has them. The score
  is a quarter of the better known spouse's Wikipedia editions.
- Significant events of places before 1600: `tools/wd_place_events.py` asks Wikidata (CC0) for the significant
  events (P793) with a point in time before 1600 of a few kinds, which sit on an item (a castle, an abbey, a church,
  a town, a king) rather than being items of their own, so the event passes never saw them, and writes
  `wd_place_events.json` ('tp1s…'): "Coronation of Henry III of England" (at Gloucester, the location the statement
  gives; 35), "Fire at Clonmacnoise" and the burnings, plunderings and lightning strikes of the Irish church sites
  from the annals (99 in Ireland), castles "slighted" (68) or licensed to be crenellated, sieges (22), churches consecrated
  (51) or rebuilt (44), towns given their town rights (11), at the item's point, with its description and the date
  Wikidata gives. A date known only to the century, an item without an English name or a point, and the 138 houses
  of Pompeii and Herculaneum "destroyed" in AD 79 (the eruption is NOAA's) are left out, as are events of an item
  our events already have within a year, coronations of a king our events already crown, and a "coronation" on
  the day of an accession our events have, or with no day in its year (the kings of Joseon, whose enthronement
  Wikidata gives as both; one on another day, as Richard I's at Westminster, stays): 459 records. The score is 0.4
  a Wikipedia edition of the item, as for the foundings.
- Plague, 1347 to 1900: `tools/biraben_plague.py` reads Biraben's inventory of plague outbreaks (1975 to 1976) as
  Büntgen and colleagues digitised it (2012) and Tristan Hotham repaired it (Zenodo, 2026, ODbL 1.0): 6,848
  town-years in 1,172 towns. It writes `biraben_plague.json` ('tpbp…'), one record per episode (a run of
  consecutive years with plague in a town, as Hotham counts them): "Plague at Lyon" under epidemics, from the
  episode's first year to its last, at the town, and "Black Death at Genoa" for a town's first episode when it
  starts in 1347 to 1353 (185). The geocoding was done by name, so each town is checked against Wikidata: 37 towns
  (64 episodes) whose name has a better known namesake far from the point ("Newcastle" put at Newcastle on Clun,
  "Reggio" put in Piedmont) or that are regions or parishes read as villages ("Thüringen" in Vorarlberg) are left
  out, Sarlat is moved to Sarlat-la-Canéda, and names get their accents back from the place at the point
  ("Poznań"). Episodes our events have already (the Great Plague of London, the Black Death in Paris, and those the
  city timelines tell) are left out (49): 4,261 records in 1,132 towns. The inventory records surviving documents: France holds 40% of it,
  eastern Europe is thin and Moscow and Constantinople are absent, so the map shows where plague was written down,
  not all of where it was. The score is 1, 2 for the Black Death.
- Famines, epidemics, locusts, great floods and droughts in China, 1368 to 1911: `tools/reaches_china.py` (run with
  `python3 -I`) reads the REACHES Chinese Historical Climate Database (Wang and others, Scientific Data, 2018),
  which codes the 148,132 records of weather and its effects that Zhang De'er's Compendium of Chinese Meteorological
  Records of the Last 3,000 Years quotes from local gazetteers, official histories and private notes, each at a
  county of 1987 or, for a report about a whole province, at its capital. NOAA's World Data Service for
  Paleoclimatology keeps it, free to download and use, citing the study. The tool writes `reaches_china.json`
  ('tp2c…'): one disaster record per province and year with famine, locusts in 2 counties or more, great floods or a
  great drought (the heavy degree of the codes: 大水, 大旱 …) in 3 or more, or a flood from the sea, and one epidemic
  record per province and year with an epidemic. 8,832 records: 6,669 disasters ("Great famine and locusts in
  Henan", 1640) and 2,163 epidemics (58 of them smallpox, 27 plague, 23 cholera, 22 malaria and 19 dysentery by the
  words of the texts, where one disease is the most reported); 1,582 are of the 1700s, when our events had about 400
  for East Asia. 2,086 are of one county (with the title of the source in Chinese and, for 774, the day) and 6,746
  of several (at the county nearest their middle, as approximate places). The description gives each kind with its
  counties by today's names (from Wikidata's county items, matched by name in traditional or simplified characters
  at the county's point: 96% of the counties) and what the same records add: people eating one another (in 453
  records; Henan in 1640 has famine in 73 counties and cannibalism in 63), deaths, flight, the sale of people,
  relief and remitted taxes. A record that a hazard did not happen is not counted. The great famines stand out
  (1528, 1615, 1640 to 1641, 1786, 1877), but the database follows the surviving texts, thin before 1500 and in the
  west: the number of counties measures the records as much as the disaster. Our events had 27 records of such
  disasters in China in these years.
- The Spring and Autumn Annals, 722 to 481 BC: `tools/chunqiu.py` reads the twelve sections of the Chunqiu
  (春秋經), the chronicle of the state of Lu, from Chinese Wikisource (the text is in the public domain; the pages
  are read as /wiki/TITLE?action=raw, which its robots.txt allows, twelve seconds apart) and turns the entries of its
  fixed formulas into events, in English of its own making: deaths of rulers (named by the burial the chronicle
  records after them, "葬宋穆公", or by their personal name from a table of the rulers of the period), of the kings
  of Zhou and of the great officers of Lu, murders of rulers, attacks, invasions, sieges, conquests and battles,
  covenants and the meetings of three states or more, rulers and officers fleeing their state or seized, capitals
  moved, towns walled, floods, droughts, locusts, earthquakes, landslides, fires, comets, the meteor shower of 687
  BC, the five meteorites that fell on Song in 644 BC, and the reforms of Lu (the tax on land of 594 BC, the three
  armies of 562 BC). 863 records ('tp1a…') of the 1,883 entries: 323 attacks and other wars, 21 battles, 140
  deaths, 58 murders and killings, 73 covenants, 86 meetings, flights and seizures, 41 conquests and moved capitals,
  60 disasters, 27 walled towns and 34 others. Left out: what our events of the year or the next or last already
  tell (42: the battles of Chengpu, Bi, Yanling and Boju, the deaths of the kings of Zhou), entries of other formulas
  (972: visits, embassies, marriages, burials, sacrifices and rites, and eclipses, which come from a catalogue of
  all of them), and a label repeated in one year (6). Our events had about 40 of China for these 242 years. Each
  record is put at the capital of the state it concerns (705, with the capital of its time: Jin at Xintian from 585
  BC, Wey at Diqiu from 629 BC) or at a known battle or covenant site, and always marked approximate; names are in
  pinyin (pypinyin, with the readings of some characters set by hand), so some will not be the forms English
  histories use; an entry that names no subject is read as Lu's. The year is the conventional one (Duke Yin 1 = 722
  BC); the description gives the season and month of the Zhou calendar in words, with the entry in Chinese.
- The year tables of the Shiji, 841 to 207 BC: `tools/shiji_tables.py` reads the Table of the Twelve Feudal Lords
  (十二諸侯年表, 841 to 477 BC: Zhou and thirteen states) and the Table of the Six States (六國年表, 476 to 207 BC:
  Zhou, Qin, Wei, Han, Zhao, Chu, Yan and Qi) of Sima Qian's Shiji, from Wikisource's punctuated edition (public
  domain; read like the Chunqiu above). 713 records ('tp1t…'): 362 first years of rulers ("Duke Wu of Lu begins his
  reign", with the personal name in the description; 63 of them before 722 BC, when our events had a handful for
  China), 21 events of 841 to 723 BC translated by hand (the Gonghe regency, the earthquake of 780 BC, the fall of
  the Western Zhou in 771 BC and the move east, Qin made a state), 4 of 722 to 477 BC that the Annals do not have,
  and 326 of 476 to 207 BC: 139 attacks, sieges and towns taken, 38 battles, 26 conquests and moved capitals, 28
  meetings and treaties and 95 others, from the formulas of the cells (attacks, invasions, battles, sieges, towns
  taken, walls, deaths of rulers, comets, earthquakes, floods, droughts, locusts, epidemics, meetings) and from
  about 140 sentences translated by hand (the partition of Jin, Shang Yang's reforms, the battles of Maling,
  Changping and Huayang, the conquests of 230 to 221 BC). The same event in several columns is one record (60
  merged: "Zhao, Wei and Han attack Qi, reaching Sangqiu"; "Battle of Chongqiu: Qin, Han, Wei and Qi defeat Chu and
  its general Tang Mei"), and what our events of the year or the next or last already tell is left out (38). Also
  left out: 294 sentences of other formulas, and the first years of the rulers of Wei, Qi and Song from 450 to 280 BC
  (15), where the Shiji's reigns are known to be wrong by up to 22 years. The table's first year of Viscount Xiang of
  Zhao (457 BC) is moved to 475 BC, where the Shiji's own Hereditary House of Zhao and modern chronologies put it;
  other years are as the Shiji gives them, which modern reconstructions sometimes move by a year or two. In Qin's
  column "Jin" is read as Wei after 403 BC. A war is put at the capital of the state attacked, with the capital of
  its time (Qin at Yong, Yueyang and from 350 BC Xianyang; Chu at Ying, Chen, Juyang and Shouchun), a battle or a
  town taken at its place when it is known (84 records), everything marked approximate; names are in pinyin as for
  the Chunqiu, and the English is this tool's.
- The annals of the Samguk sagi, AD 300 to 935: `tools/samguk_sagi.py` reads the annals (本紀) of Silla, Goguryeo
  and Baekje in Kim Busik's Samguk sagi (三國史記, 1145) from Wikisource (public domain; read like the Chunqiu above,
  卷二十八 from the proofread pages of its scan), dates them with the book's own year tables (年表: the first year of
  every reign from 57 BC to AD 936, checked against the sixty-year cycle) and romanizes the Korean names from the
  Korean readings of the Unicode Han Database (`tools/korean_rr.py`: Revised Romanization, with the sound changes
  between syllables, so 近肖古 is Geunchogo and 武烈 Muyeol). 506 records ('tp1g…'): 42 first years of kings and
  queens ("King Geunchogo of Baekje begins his reign", with the opening words of the reign in the description); 98
  raids, attacks, sieges and fortresses taken and 10 battles from the formulas of the entries ("The Wa besiege
  Geumseong of Silla for 5 days", "King Uija of Baekje raids Silla and takes more than 40 fortresses (Mihu Fortress
  among them)"); 34 fortresses built, 4 capitals and 3 royal residences moved, 13 rebellions and 12 temples; 232 disasters,
  17 epidemics and 28 comets, one record for an entry ("Flood and landslides in Silla", "Drought and famine in
  Goguryeo; people eat one another"); and 26 events translated by hand (Buddhism reaching Goguryeo in 372, the fall
  of Hanseong in 475, the battle of Gwansan Fortress in 554, the battle of Gibeolpo in 676, Jang Bogo's Cheonghae
  garrison, Gyeon Hwon's sack of the Silla capital in 927; 22 more such events were on the map already). It begins
  in 300 for Goguryeo, 346 for Baekje and 356 for Silla, as the earlier centuries of the annals, with their long
  reigns, are not taken as history by most historians. The same raid or battle in the annals of two kingdoms is one
  record citing both (22), and what our events of the year or the next or last already tell is left out (59: 31
  accessions, the falls of Baekje and Goguryeo, the battles of Hwangsanbeol, Baekgang and Maeso, the earthquake of
  779). Left out on purpose: eclipses, embassies and tributes, appointments, amnesties, hunts and omens. Where the
  annals put a king's death in another year than the tables (2), the tables are followed and the description says
  so; months are those of the lunar calendar, given in words with the entry in Chinese. A fortress or town in the
  tool's gazetteer (about 120 names) is put at its site, anything else at the capital of the kingdom concerned (450
  of the 506 records, most of them the disasters "in Silla"), and everything is marked approximate. The names are the
  tool's romanization, which can differ from the usual spelling of a name, Chinese places are in pinyin, and the
  English is the tool's; the Wikisource text drops a character here and there, which the quoted entry keeps.
- The annals of the Goryeo-sa, 918 to 1392: our events had about 150 for Korea in these centuries besides births and
  deaths. `tools/goryeosa.py` reads the annals (世家, 卷一–四十六) of the Goryeo-sa (高麗史, compiled for the kings of Joseon
  by 1451) and, for the reigns of U and Chang, whom its compilers did not count as kings, their biographies
  (卷一百三十三–一百三十七), from Wikisource like the Samguk sagi; every year of a reign opens with its sexagenary year, so the
  year AD is certain. 593 records ('tp1n…'): 30 accessions ("Hyeonjong becomes king of Goryeo", with the sentence of
  the annals that tells it); 292 raids, sieges and towns taken and 6 battles from the formulas of the sentences, 222
  of them by the Japanese pirates (wokou) of 1350-1391 ("20 Japanese pirate ships raid Happo (Masan)", "Japanese
  pirates raid Ganghwa, killing more than 300 people, and are beaten off"), the rest by the Khitan, Jurchen,
  Dongzhen, Mongols, Sambyeolcho, Red Turbans, earlier pirates and bandits; 8 rebellions, 9 temples, the move of the
  capital to Hanyang in 1390; 174 disasters, 4 epidemics and 37 comets, one record for a sentence and one for a year
  where the annals tell the same thing at the same place again ("Drought and locusts in the capital province
  (Gyeonggi)", "Famine in Tamna (Jeju)"); and 32 events translated by hand (the capital at Gaegyeong in 919, the
  first civil service examination in 958, the Khitan sack of Gaegyeong in 1011 and the battle of Gwiju in 1019, the
  Nine Fortresses of Yun Gwan, Myocheong's rising, the court's flight to Ganghwa in 1232 and its return in 1270, the
  burning of Hwangnyongsa, the Sambyeolcho, Qadan's invasion, the recovery of Ssangseong in 1356, the Red Turban
  wars, Yi Seong-gye's taking of Liaoyang in 1370). What our events of the year or the next or last already tell is
  left out (10: three accessions, the battle of Hongsan, the killing of Jeong Mong-ju, Halley's comet of 989, some
  earthquakes). Left out on purpose: embassies and tributes (several a month), appointments, examinations, amnesties,
  royal visits and rites, deaths of officials, eclipses and omens. A place in the tool's gazetteer (318 old names of
  towns, counties, fortresses and islands, put at the towns that keep or took over the names, checked against
  Wikidata's coordinates) is put at its site, a province at its middle; a raid or battle anywhere else is left out
  (50), and disasters, rebellions and comets the annals give no place for are put at the capital (Gaegyeong; Ganghwa
  from 1232 to 1270), as the description says (170 records). Everything is marked approximate, the months are the
  lunar months of the annals, and the names are the tool's Revised Romanization of the Sino-Korean readings (as for
  the Samguk sagi), with the modern name of a place after it where it differs. The first version of these records put
  at the capital thirteen disasters whose sentences name their place in ways the tool did not read then (the
  frontiers, 西北界 and 東北路; lists of provinces, 慶尙、江陵、全羅道, and of counties, 金、慶二州; 是道, "this province", after the
  sentence that names it), and the famine of Goryeong in 1381 at its province (慶尙道高靈郡), and quoted the wrong sentence
  of the day for three records; these are corrected, and a name that two places share is now given with the modern
  name (Dongju Fortress (Sohung), Dongju Mountain Fortress (Cheorwon), Goseong (South Gyeongsang)).
- The treatise of the Five Elements of the Goryeo-sa, 918 to 1392: the annals tell few of the storms, floods, hail
  and frosts of Goryeo; the treatise of the Five Elements (五行志, 卷五十三–五十五), which lists the omens of the dynasty by
  kind, a paragraph to a reign, tells most of them. `tools/goryeosa_ohaeng.py` reads its sections of disasters from
  Wikisource like the annals; the year is that of the reign as the annals count it (a king's second reign, 後, counted
  anew), the month the lunar month. An entry is a record when its words tell the disaster of its section (a flood:
  大水, 水溢, 漂沒…; not the well of 1186 that boiled over), and its place is the name at its head (金、慶二州 → Geumju and
  Gyeongju; 慶尙道安東界 → Andong), after the weather it begins with (大雨，東京苻仁寺北山… → Gyeongju), where the hail or frost fell
  (雨雹于寧越縣) or where the king was, from the gazetteer of the annals; an entry that names no place is the capital's
  (Gaegyeong; Ganghwa in 1232-1270), as the treatise tells what the court saw. 372 entries, 327 after folding the
  same disaster of a year at a place ("The treatise tells of it 2 times more that year"); 141 of them our events
  already tell (138 in the annals, 83 of them earthquakes), so 186 records ('tp1f…'): storms that uprooted trees,
  unroofed houses or flattened the crops (56), floods (47), hail that did harm (24), droughts (14), famines (12),
  locusts and pests (11), epidemics (6), earthquakes (5), landslides (5), killing frosts (4), and the eruption off
  Jeju of 1002 and the island that rose from the sea there in 1007; 134 at the capital, 17 at the middle of a
  province, 35 at a town. Left out on purpose: the omens that are not disasters (colours, strange beasts and plants,
  rainbows, thunder, snow, fog, dust rains, fires); at the capital, the droughts told only by the prayers for rain
  (the dry springs of most years) and the rains, hail and frosts it tells no harm of; anywhere, the winds that did no
  harm and the rocks that fell from the hills by the capital, which it tells as omens; and 4 entries that name only a
  region (江南, the south) or a county the gazetteer lacks. Everything is marked approximate.
- The National Histories of Japan, 697 to 887: our events had about 270 for Japan in these two centuries besides
  foundings, births and deaths, and 31 disasters and epidemics. `tools/rikkokushi.py` reads the five later of the Six
  National Histories (六國史), the annals the court kept in classical Chinese: the Shoku Nihongi (續日本紀, 697-791), the
  Nihon Kōki (日本後紀, 792-833; ten of its forty volumes survive, and Wikisource gives the others as put together again
  from the Ruijū Kokushi and the Nihon Kiryaku), the Shoku Nihon Kōki (續日本後紀, 833-850), the Montoku Jitsuroku
  (日本文德天皇實錄, 850-858) and the Sandai Jitsuroku (日本三代實錄, 858-887), from Wikisource like the Samguk sagi; the years are
  those of the era names of the annals, so exact. 864 records ('tp1j…'): 849 disasters and epidemics read from the
  formulas of the entries, a record for each province an entry names (592 records in 68 provinces, 352 of them from
  lists, as in 843, when eighteen provinces were in famine and the court sent relief), for the Home Provinces, the
  Dazaifu, a circuit or "many provinces of Japan", and one record a year for each kind of disaster the annals give
  without a place, put at the capital of the time (247, at Heijō-kyō, Kuni-kyō, Nagaoka-kyō or Heian-kyō); the court
  kept count of the famines it relieved, so famine is in 421 of them, then epidemics (118, and 4 of smallpox),
  earthquakes (109), storms (102), droughts (55), locusts, long rains, crop failures, floods, hail, frost, downpours
  that did damage, storm surges and landslides. And 15 events translated by hand: the accessions of Genmei, Genshō
  and Kōken, the move to Heijō-kyō in 710, Shōmu's temple for a great Buddha at Shigaraki (743), the first gold of
  Mutsu (749), the oracle of Usa against Dōkyō (769), Iji no Azamaro's rising (780), the killing of Fujiwara no
  Tanetsugu (785), the goryō-e of 863, the pirates of Silla at Hakata (869), the eruptions of Chōkai (871) and Kaimon
  (874, 885) and the burning of the Daigokuden (876). The same disaster told again of a place in a year is one record
  ("The annals tell of it 8 times more that year"). What our events of the year or the next or last already tell is
  left out (19: the Nihon Shoki, the start of the Thirty-Eight Years' War, the smallpox of 735 and 853, the
  earthquakes of 701, 744, 745, 818, 863, 869 and 878, the epidemic of Iki in 763). Left out on purpose: omens and
  auspicious signs, eclipses and stars, appointments and rites, fires but the Daigokuden's, and disasters told only
  in edicts and prayers or as something past. A province is put at its provincial capital (kokufu), roughly, and a
  circuit at its middle; everything is marked approximate, the months are the lunar months of the annals, and the
  names are in Hepburn.
- The Veritable Records of the Joseon dynasty, 1392 to 1800: our events had about 950 for Korea in these four
  centuries, more than half of them births and deaths, and 17 disasters. `tools/joseon_sillok.py` reads the records
  of the kings from Taejo to Jeongjo (朝鮮王朝實錄; the records of each reign as first compiled, and the draft of
  Gwanghaegun's) from Wikisource like the Goryeo-sa, 427 pages of years with about 318,000 entries; the years are
  those of the reigns, checked against the sexagenary year each page opens with. 3,425 records ('tp1y…') of the
  disasters the provinces reported and the court saw: hail (860, 69 of them with a storm), earthquakes (815), storms
  (315), floods (297), famines (285), locusts (226), epidemics (225), killing frosts (206), droughts (162), storm
  surges (88), crop pests (82), cattle plague (62) and landslides (37). A record is made for each province an entry
  names with a disaster, with the counties it names (慶尙道大丘、永川、慶山等郡縣地震: an earthquake in Gyeongsang province, at
  Daegu, Yeongcheon and Gyeongsan), for a county named alone (without its province only where the name is one county
  of Joseon, or one city or county of today), for the relief sent to a province (賑豐海道飢), for what a governor reports
  (慶尙道觀察使馳啓：「龍宮、軍威…大水), and for the whole country (中外大疫); the same disaster told again of a place in a year is one
  record ("The records tell of it twice more that year, at …"). 2,100 records are put at the seat of a county (a
  former county of Joseon in Wikidata with the reading of its name in its province, else the gazetteer of the
  Goryeo-sa, else the one city, county or township of today with the reading in the province), 1,084 at the middle of
  their province, 215 at the capital (Hanseong; Kaesong in 1392-1394 and 1399-1405: the earthquakes, famines and
  epidemics told without a place, and the floods, hail, frosts, storms and cattle plague that did damage there), and
  26 of the whole country at the capital too. The records of some reigns give far fewer disasters as entries of their
  own than others (Seongjong's 25 years give 68 records, Hyeonjong's 15 give 377), so the counts by reign tell more
  of the records than of the disasters. What our events already tell is left out (26: seventeen records of eleven
  earthquakes of 1455-1727 in NOAA's catalogue, and nine of the famine of 1671, which our events tell as the Great
  Famine of 1670 and 1671). Left out on purpose: omens, fires, the weather of the capital without damage, its
  droughts (the records tell of prayers for rain most summers), and the disasters told in memorials, edicts, orders
  and speeches or only as the reason for something. A county merged into another often has its successor's site in
  Wikidata, and a few names the tool cannot place (寧遠, 鍾城) are put at their province's middle; everything is marked
  approximate, the months and days are lunar, and the names are the Revised Romanization of the Sino-Korean readings.
- The treatise of the Five Elements of the Song History, 960 to 1279: our events had about 950 for China in these three
  centuries, a third of them births and deaths, and 26 disasters. `tools/songshi_wuxing.py` reads the treatise of the
  Five Elements (五行志, 卷六十一–六十七) of the Song History (宋史, compiled under the Yuan in 1343-1345) from the punctuated
  text of Wikisource (維基文庫點校本), where the omens and disasters are listed by kind, a paragraph to a reign or so, by
  era name and year, so the years are exact. 1,758 records ('tp1q…') from 1,211 sentences: floods (574), droughts
  (359), famines (270, 16 of them failed harvests), locusts (123), earthquakes (88), storms (60), crop pests (57),
  great fires (52: a thousand houses or more, a town or market burned out, or deaths), hail (51), heavy rains that did
  harm (45), epidemics (33), heavy snow and cold (14), landslides (13), rats that ate the crops (11) and killing frosts
  (8). The places are the prefectures (州, 府, 軍, 監) a sentence names, under their names of the time or of later (杭州 and
  臨安府 are one), with its lists read out (江陵、常德、德安府、復、嶽、澧州 → six prefectures), and the counties it names, from
  the county lists of the treatise of geography (宋史 卷八十五–九十: 1,212 counties of 363 prefectures); places within 150
  km of each other make one record (an earthquake's within 400 km), and places farther apart records of their own, so
  one sentence can give several (the drought of 1182 in 39 prefectures and counties gives 14). 932 records are put at
  the seat of a prefecture (set by hand, at today's unit of the town the seat was in, Wikidata), 233 at a county
  (today's county of the same name near the seat, or the seat itself for 46), 409 at the middle of a circuit or
  region (兩浙, 江東, 淮南, 河北…; most of them famines and droughts), 145 at the capital (Kaifeng to 1126, then the court's
  seat: Yangzhou, Hangzhou, Shaoxing, and from 1132 Lin'an, today's Hangzhou), 24 earthquakes told without a place at
  the capital too, and 14 disasters told of the whole realm (天下, 諸路…: "across the realm") there as well. The same
  disaster told again of a place in a year is one record ("The treatise tells of it once more that year"). The
  records follow the treatise, which tells far more of some reigns than of others: 1020-1059 give 97 records and
  1220-1279 give 105, but 1160-1199 give 515. What our events already tell is left out (11 records: the earthquakes
  of 999, 1038, 1057, 1068 and 1125 and the fires of Hangzhou of 1132 and 1208). Left out on purpose: the omens that
  are not disasters (the Yellow River running clear, odd births, thunder, colours, strange beasts and plants), the
  prayers for rain that tell no drought, the locusts that did no harm (不爲災), the smaller fires, and the sentences
  with no place (274), with a place the tool does not know (about 20) or with no year (4). The prefectures are named
  in pinyin with today's town (Dizhou (Huimin)), the counties by today's county of that name, so a county moved or
  renamed since may be put a little off; everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the New Tang History, 618 to 907: our events had about 800 for China in these
  three centuries, two in five of them births and deaths, and 14 disasters. `tools/xintangshu_wuxing.py` reads the
  treatise of the Five Elements (五行志, 卷三十四–三十六) of the New Tang History (新唐書, by Ouyang Xiu and Song Qi, 1060) from
  the punctuated text of Wikisource as `tools/songshi_wuxing.py` reads the Song History's, with its words, rules and
  labels where nothing else is said here. 710 records ('tp1v…') from 423 sentences, 619 to 904: floods (315),
  droughts (91), earthquakes (60), locusts (60), famines (48), hail (29), storms (29), epidemics (28), great fires
  (13), killing frosts (10), crop pests (8), landslides (6), heavy snow and cold (5), rats that ate the crops (4)
  and heavy rains that did harm (4). The places are the prefectures and counties of the treatise of geography (地理志,
  卷三十七–四十三上, the realm of about 742 with later changes; the loose-rein prefectures of 卷四十三下 are not read), under
  their names, their commanderies' names (睢陽郡 is 宋州) and the earlier names the treatise gives them (本荊州: 江陵府; 唐州
  is its 泌州), and five more set by hand that were gone by then (鴻州, 穀州, 戴州, 觀州 and 仙州). The seats are the
  Song tool's seat of the prefecture of that name where it lies in the same circuit (217), today's unit of the seat
  county or of the name (14), or set by hand (65: the capitals, the frontier, Vietnam, the military governorships,
  and eight where the Song's prefecture of the name or today's unit is another place, such as 振州 on Hainan and 威州 on
  the Yellow River); 43 prefectures of the far south and west get none, and the treatise names none of them. Lists
  are read out as for the Song, and so are the names of the military
  governorships that join two prefectures (鄜坊, 淄青, 宣歙, 鄂岳 → two each; two characters are taken for two prefectures
  only if these lie within 300 km of each other, or 800 km inside a list that ends in 州, so 新豐 stays the county); a
  circuit or region written just before a list (河南陳、許、蔡等州) only says where the prefectures are. 385 records are put
  at the seat of a prefecture, 24 at a county (8 of them at the seat of its prefecture), 200 at the middle of a
  circuit or region (河南 36, 河北 22, 淮南 19, 關中 12, 關內, 河東 and 浙西 10 each…), 74 at a capital (Chang'an, Luoyang from
  904, or the eastern capital, Luoyang, when the sentence names it), 11 floods told only by a river at its city (伊,
  洛, 瀍, 澗 and 穀 at Luoyang, 灞, 滻 and 渭 at Chang'an, 澧 at Lizhou, 浙江 at Hangzhou), and 3 disasters of the whole realm
  and 1 earthquake told without a place at the capital. The treatise often says only "again" (又震): 12 such records
  follow the record before them under the same heading if it is at most five years older, and say so ("It names no
  place: it follows the treatise's record for …"). The records follow the treatise, which tells most of the years
  800-849 (253 records) and little after 850 (79). What our events already tell is left out (10 records: the famine
  of 682 in Guanzhong, the earthquakes of 734, 777, 788, 814 and 876, and the fire of Chang'an of 843). Left out on
  purpose, as for the Song: the omens that are not disasters, the sentences that tell no harm (160), the comments of
  the treatise (32: 占曰…), the sentences with no place (111) or no year (3), and the places the tool does not know
  (基州, 卿州, 北永州, the Yu pass, Mount Huo, Mount Dawei). The labels, the region middles and the hand seats are ours;
  everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the Yuan History, 1260 to 1368: our events had about 430 for China in these
  years, a third of them births and deaths, and 42 disasters (18 earthquakes, 16 records of the Song History's
  treatise to 1279, and 8 more). `tools/yuanshi_wuxing.py` reads the treatise of the Five Elements (五行志, 卷五十–五十一) of
  the Yuan History (元史, by Song Lian and others, 1370) from the punctuated text of Wikisource as
  `tools/songshi_wuxing.py` reads the Song History's, with its words, rules and labels where nothing else is said
  here. 1,677 records ('tp1z…') from 1,089 sentences, 1260 to 1368: floods (463), famines (363), locusts (205),
  droughts (178), hail (158), earthquakes (95), crop pests (46), killing frosts (44), heavy rains that did harm (42),
  landslides (39), epidemics (19), storms (13), great fires (4), heavy snow (4), rats that ate the crops (3) and a
  dust storm that killed (1). The places are the routes, superior prefectures, prefectures and counties of the
  treatise of geography (地理志, 卷五十八–六十三), under their names, the shorter forms the treatise writes (大都 for 大都路, 溧水縣 for
  溧水州) and the earlier names it uses (太原 for 冀寧路, 平陽 for 晉寧路, 南京 for 汴梁路, 開平 for 上都路, 中都 for 大都路…). A unit's seat is
  set by hand (69: the capitals, Karakorum, Liaodong and the steppe, and the units whose Song namesake or today's unit
  of the name is another place, such as 南康 at Xingzi, not Nankang, and 興化 at Putian, not Xinghua in Jiangsu), else the
  Song tool's seat of the prefecture of that name (206) or of its earlier name (31), else today's unit of the seat
  county or of the name near the unit's parent (161), else the seat of the route it is under (62, which the records
  say); 124 units get none, nearly all of them chieftaincies of the south-west or units of the steppe. A county is at
  today's county of the name near its unit, or else at its unit's seat, which the record says. Lists are read out as
  for the Song; a unit named before its counties (汴梁之祥符、原武…七縣; 東平須城; 鄭之滎陽、汜水) or a region named before a list
  (江西江、撫、袁、瑞) says where they are, the unit of a name nearest the list's others is taken (平江 among 杭州、鎮江: 平江路, not
  Hunan's 平江州), and a part far from all the others is left out (3, and 3 units far from the unit named before them,
  and 6 counties far from the sentence's first place); of two units of a name the higher is taken when nothing else
  tells (a route before a prefecture; 通州 is Dadu's, 太平路 Dangtu's, 開州 Daming's). 1,124 records are put at a unit's seat
  (6 of them at the seat of the route it was under), 470 at a county (85 at its unit's seat), 54 at the middle of a
  region (山東 6, 陝西 5, 河南 4…), 23 at the capital, Dadu (京師 16, 京畿 5, and 2 earthquakes told without a place), and 6 at
  landmarks (白茅口, where the Yellow River broke through in 1343, the Liupan mountains, the hunting palace of Liulin,
  Tianquan and Jiming mountain). The records follow the treatise, which tells most of the 1320s (395 records) and
  little before 1290 (180). What our events already tell is left out (19 records: the earthquakes of 1289, 1290, 1291,
  1303, 1305, 1314, 1327, 1337, 1347, 1351, 1352 and 1368). Left out on purpose: the omens that are not disasters and
  the sentences that tell no harm (119), the comments of the treatise (2), and the sentences with no place we can tell
  (28: the famines of the Mongol appanages, 塔察兒部, 水達達部…, the rivers told alone, 沁水溢, 漳水溢, 涇水溢, Goryeo's drought…).
  Slips of the text are kept as written and put at the unit the text names (東昌封丘: "Fengqiu county in Dongchang";
  輝州龍山縣, likely 大寧路's 惠州, is put at Huixian). The labels, the region middles and the hand seats are ours; everything
  is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the Book of Jin, 220 to 420: our events had about 570 for China in these years,
  half of them births and deaths, and 15 disasters (4 earthquakes, of 294, 319 and 344, and 11 of Goguryeo from the
  Samguk sagi). `tools/jinshu_wuxing.py` reads the treatise of the Five Elements (五行志, 卷二十七–二十九) of the Book of Jin
  (晉書, by Fang Xuanling and others, 648) from the punctuated text of Wikisource as `tools/songshi_wuxing.py` reads the
  Song History's, with its words, rules and labels where nothing else is said here. 390 records ('tp1l…') from 266
  sentences, 222 to 417: floods (103), earthquakes (86), hail (51), locusts (27), landslides (24), storms (23),
  droughts (22), crop pests (16), killing frosts (13), heavy rains that did harm (11), great fires (6), famines (5)
  and heavy snow (3). The treatise tells of Wei, Shu and Wu (25 records) and of the Jin (365, with one of Liu Cong's
  Han), most of all of the Western Jin (229 records in 265–316, 137 in 317–420). Its era names repeat (太和 is Wei's 227
  and the Jin's 366; 建興 is Shu's, Wu's and the Jin's): the ruler a sentence names (魏明帝, 孫皓, 海西公), or else the state of
  the sentence before, says which. The places are the commanderies and kingdoms of the treatise of geography (地理志,
  卷十四–十五) and a few of the Eastern Jin's (永嘉, 尋陽, 晉陵…), at their seats, set by hand from the historical atlases (about
  170, checked against today's places of the names of their counties); their counties, at a town set by hand or
  today's county of the name within 160 km of the seat, or else at the seat, which the record says; towns and
  landmarks set by hand (壽春, 江陵, 石頭, the Yi and the Luo…); the provinces and a few regions (江東, 淮北, 沔中…) at their
  middles; and the capital (Luoyang for Wei and the Western Jin, Chang'an in 313–316, Jiankang for the Eastern Jin,
  Jianye for Wu, or Wuchang in 221–228 and 265–266). 156 records are put at a commandery's seat, 101 at the middle of
  a province (荊州 14, 徐州 12, 冀州 11, 兗州 11…), 40 at a county or town (3 of them at their commandery's seat), 18 at
  landmarks (石頭 8, the Yi and the Luo 4, Mount Tai, Qishan…), 11 at the middle of a region, and 64 at the capital (23
  that name it, its arsenal, temple, altars or bridge; 31 earthquakes told without a place; 7 that count the
  commanderies, 郡國十三大旱; 3 famines of the whole realm). Each record says where the map puts it and why. What our events
  already tell is left out (3: the earthquakes of Shanggu and Shouchun in 294 and of Qishan in 319). Left out on
  purpose: the omens that are not disasters and the sentences that tell no harm (421), the comments of the treatise
  (402: 是時…之應也, the quotations of 京房…), the sentences an era's middle dates (11), and the sentences with no place we
  can tell (146, most of them droughts, floods and hail of the capital told alone: 旱 28, 大水 17, 雨雹 11…). A province is
  a wide place (荊州 ran from the Han river to the south of Hunan): a record at its middle marks the province, not a
  town. The labels, the seats and the middles are ours; everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the Book of the Later Han, 25 to 220: our events had about 440 for China in
  these years, most of them births and deaths, and 7 disasters (the earthquakes of 46, 128, 138, 143, 173 and 180, and
  Guan Yu's flooding of Fan in 219). `tools/houhanshu_wuxing.py` reads the treatise of the Five Elements (五行志, 志十三–十七,
  Wikisource's 卷103–107) of the Book of the Later Han (後漢書: the treatises are Sima Biao's, joined to Fan Ye's annals)
  from the punctuated text of Wikisource as `tools/jinshu_wuxing.py` reads the Book of Jin's, without Liu Zhao's notes
  (劉昭注), which quote other books. 152 records ('tp1d…') from 139 sentences, 26 to 197: earthquakes (50), the ground's
  splitting or sinking and landslides (24), floods (17), locusts (13), storms (13), heavy rains that did harm (11),
  hail (7), epidemics (5), fires (4), great cold (3), crop pests (3) and droughts (2). The places are the commanderies
  and kingdoms of the treatise of the commanderies (郡國志, 志十九–二十三), at their seats, the first county it lists
  (凡縣名先書者，郡所治也), set by hand from the historical atlases (about 100); a county named after its commandery (河東楊, 右扶風雍,
  漢陽阿陽) at a town set by hand; a few towns and landmarks (偃師, 緱氏, the Luo, the Han river at Xiangyang); the provinces
  and the Wei valley (三輔) at their middles; and the capital (Luoyang, Chang'an in 190–195). This treatise writes most
  of its disasters at the capital or as a count of commanderies and kingdoms (郡國十八地震) or of provinces (七州蝗): unlike
  the Book of Jin's tool, a count of any kind is put at the capital and says that it names no place. 36 records are
  put at a commandery's seat, 18 at a county or town, 7 at the middle of a province, 3 at rivers, 2 at the middle of
  the Wei valley, and 86 at the capital (33 that name it or a palace of it; 38 that only count, 郡國二十三地震, 九州蝗; 8 that
  name it and count more, 京都、郡國四十二地震; 6 earthquakes told without a place; 1 of the commanderies at large, 郡國蝗). Each
  record says where the map puts it and why. What our events already tell is left out (7: the earthquakes of Nanyang
  in 46, Hanyang in 128, Jincheng and Longxi in 138, Liang province in 143–144 and Biaoshi in 180, one of 173 told
  without a place, and the Han river's flood at Fan in 219). Left out on purpose: the omens that are not disasters and
  the sentences that tell no harm (322, among them the many palace fires of Luoyang that tell none), the comments of
  the treatise (304: 是時…, 京房《易傳》曰…), and the sentences with no place we can tell (53, most of them told alone: 旱 17,
  雨雹 7, 大疫 7, 大水 6, 蝗 5…). One fire the treatise dates only 建武中 is dated 26 from what it tells (Peng Chong's summons),
  and says so. The labels, the seats and the middles are ours; everything is marked approximate, and the months are
  lunar.
- The treatise of the Five Elements of the Book of Han, 206 BC to AD 23: our events had about 240 for China in these
  years and 8 disasters (the earthquakes of 193, 186, 70, 47 and 26 BC, and the Yellow River's floods of 132, 39 and
  29 BC). `tools/hanshu_wuxing.py` reads the treatise of the Five Elements (五行志, 卷二十七) of the Book of Han (漢書, by Ban
  Gu) from the punctuated text of Wikisource as `tools/houhanshu_wuxing.py` reads the Book of the Later Han's, and
  places it by the treatise of geography (地理志, 卷二十八), which Wikisource gives shortened to each commandery's census and
  counties. 31 records ('tp1i…', 'tp1im…' before Christ) from 25 sentences, 185 BC to AD 2: floods (11), storms (4),
  earthquakes (3), heavy snow and cold (3), landslides and mountains bursting with water (3), droughts (2), locusts
  (2), hail (2) and a killing frost (1). Each part of the treatise tells first of the Spring and Autumn Annals, which
  are left out (we have them from `tools/chunqiu.py`), and then of the Han, whose first emperors counted the years of
  their reigns (文帝後三年: the third year of Emperor Wen's later count) before the eras (from 建元, 140 BC). Until 104 BC
  the Han year began with the tenth month: a date in its tenth or eleventh month or in its winter is put in the year
  before (文帝五年十月 is in 176 BC), and the record says so. 12 records are put at the seat of a commandery or kingdom (the
  first county the treatise of geography lists), 4 at the capitals of the kingdoms of Qi and Chu (齊楚地), 5 at towns
  (Shouchun, Pengcheng and Ji, the capitals of the kingdoms of Huainan, Chu and Yan; Lantian; Guangling, the capital
  of Wu, set by hand), 1 at the Min mountains, 2 at the middles of the Wei valley and of the land east of the passes,
  and 7 at the capital, Chang'an (4 of the whole realm, 天下旱; 2 earthquakes told without a place; 1 that names it and
  counts more than 30 commanderies). What our events already tell is left out (4: the earthquakes of 193, 186, 70 and
  26 BC). Left out on purpose: the comments of the treatise (741), the sentences that tell no disaster or no harm
  (623, the many fires of palaces and temples among them), the Spring and Autumn's (35) and the sentences with no
  place we can tell (30: 大旱 8, 蝗 5…). The floods of 161 BC are put at Lantian; Wikisource's text goes on
  「燕，壞民室八千餘所，殺三百餘人」, with no word of water, and that clause is left out (other editions may read 漢水出, the Han river
  came out; we could not check one). The labels and the seats are ours; everything is marked approximate, and the
  months are lunar.
- The treatise of omens of the Book of Wei, 386 to 550: our events had about 355 for China in these years and 50
  disasters, all but two of them before 420 (the Book of Jin's, most of them in the south, and Goguryeo's from the
  Samguk sagi); after 420 only NOAA's earthquakes of 499 (Jiangsu) and 512 (Yingxian), and nothing for the north under
  the Northern Wei before 512. `tools/weishu_lingzheng.py` reads the first part of the treatise of omens (靈徵志上,
  卷一百一十二上) of the Book of Wei (魏書, by Wei Shou) from the punctuated text of Wikisource, heading by heading (地震,
  山崩, 大風, 大水, 雨雹, 雪, 霜, 火不炎上, 人痾, 蝗蟲螟), as `tools/houhanshu_wuxing.py` reads the Book of the Later Han's,
  and places it at the provinces (州), garrisons (鎮), commanderies and counties it names, at seats set by hand after the
  notes of the treatise of geography (地形志, 卷一百六) and as each province sat in the year of the record (洛州 at Luoyang
  until 493 and at Shangluo after; 汾州 at Puzi until 525 and at Xihe after; 朔州 at Shengle until 524 and at Huaishuo
  after; 司州, the capital's province, at the capital of the time: Pingcheng until 493, Luoyang until 534, Ye after).
  203 records ('tp1lw…') from 146 sentences, 409 to 549: earthquakes (57), floods (35), storms (26), locusts (26),
  killing frosts (16), hail (15), crop pests (15: armyworms, borers, and the inchworms that ate the jujube flowers),
  landslides and falls of mountains (6), fires (3), heavy snow and cold (2) and epidemics (2: Yu province in 468, where
  the treatise counts 140,000 or 150,000 dead, 民死十四五萬, and two counties of Pingyang in 510). A sentence that names
  places far apart makes a record for each group of them within 150 km (400 km for earthquakes), so the floods and the
  locusts of 482, in seven provinces and four garrisons, make eight records each. 138 records are put at a province's
  seat (3 of them at the capital, for 司州), 15 at a garrison, 13 at commanderies (3 of them at their province's seat:
  秀容, 廣業 and 仇池, which the map has no seat for), 4 at counties, 6 at three mountains (恒山, then the northern sacred
  mountain, at its peak above Quyang; 華山; 泰山) and at Yongning Temple, 1 at the middle of the northern garrisons (北鎮),
  and 26 at the capital (24 that name it; 1 earthquake told without a place; 1 that only counts twenty provinces and
  commanderies). What our events already tell is left out (4: the parts of the earthquake of 512 within 300 km of
  NOAA's Yingxian; its record at the capital and Bing and Xiang provinces stays). Left out on purpose: the comments of
  the treatise (34), the sentences that tell no disaster or no harm (87: the omens' sequels, most of the frosts, 霣霜
  with no harm told though many fell in summer, and the winds and snows with none) and the sentences with no place we
  can tell (4). Fires of single buildings and of burning ground are left out, but for the burning of Yongning Temple's
  nine-storey pagoda in Luoyang in 534, kept by hand. Provinces the map cannot place in their year (南豫州; 梁州 before
  505) are named in the record but not mapped. Five pairs of provinces read alike in English (冀 and 濟 Ji, 瀛 and 營
  Ying, 齊 and 岐 Qi, 涇 and 荊 Jing, 涼 and 梁 Liang): a label that names them without their seats adds the character.
  The treatise's second part (靈徵志下) tells of good omens and is not read, and the first has no part on droughts. The
  labels and the seats are ours; everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the Book of Song, 420 to 479: our events had no disaster in south China for
  these years (the Book of Jin's end in 419, and NOAA's next is the earthquake of 499 in Jiangsu).
  `tools/songshu_wuxing.py` reads the treatise of the Five Elements (五行志, 卷三十至三十四) of the Book of Song (宋書, by
  Shen Yue) from the punctuated text of Wikisource, which marks these volumes as not yet proofread, as
  `tools/houhanshu_wuxing.py` reads the Book of the Later Han's, but only the Liu Song's entries: under each heading the
  treatise first tells of Wei, Wu and the Jin, which are the Book of Jin's and are not read. 泰始 is both the Jin's era
  (265-274) and the Song's (465-471), and is read as the Song's only under the Song's 明帝 or after an entry of the
  Song under its heading (泰始七年十二月，大雪 is the Jin's 271); the text also writes it 太始. 49 records ('tp1ls…') from
  47 sentences, 427 to 479: floods (20), earthquakes (11), droughts (6), hail (4), epidemics (3), storms (3) and fires
  (2). The treatise tells mostly of the capital, Jiankang: 29 records are put there (20 that name it; 9 earthquakes
  told without a place, as felt there), 5 at provinces' seats as the Song had them (雍州 at Xiangyang, 南徐州 at
  Jingkou, 南兗州 at Guangling, 豫州 at Shouyang), 5 at commanderies' seats (淮南 at Yuhu, south of the Yangtze, where it
  had been moved), 5 at towns (Shouyang, Xuyi, Yuqian, Tonglu), 3 at the middle of the commanderies east of the capital
  (東諸郡) or of Yang province's, and 2 at Shitou and at the Chuning mausoleum. A date of two years (元嘉十九年、二十年) is
  put in the first, and the record says so. Left out on purpose: the comments (6), the sentences that tell no disaster
  or no harm (27: the omens' sequels, and the capital's great fires and great winds with no harm told) and the
  sentences with no place (7: two droughts, the Yangtze's flood of 441, a hail, a snow and two storms). The labels and
  the seats are ours; everything is marked approximate, and the months are lunar.
- The treatises of the Five Elements of the Book of Southern Qi and the Book of Sui, 479 to 618: between the Book of
  Song's last year and the New Tang History's first, our events had three earthquakes from NOAA (499, 512 and 600) and
  the Book of Wei's disasters of the north to 549, and nothing else. `tools/qi_sui_wuxing.py` reads the treatise of
  the Five Elements (五行志) of the Book of Southern Qi (南齊書 卷十九, by Xiao Zixian) and that of the Book of Sui (隋書
  卷二十二、二十三), which tells the omens of the Liang, the Chen, the Eastern Wei, the Northern Qi, the Northern Zhou and the
  Sui, from the punctuated text of Wikisource (which marks the Book of Sui's volumes as not yet proofread), as
  `tools/songshu_wuxing.py` reads the Book of Song's. The Book of Southern Qi's treatise has no headings: a table
  turns the sentence of the commentary each part begins with (貌傳曰…, 思心傳曰…) into the part's heading. A sentence is the
  state's whose era it names (no era name is shared by two of these states). 77 records: 15 for the Southern Qi
  ('tp1lq…', 480 to 501: floods (8), landslides (2), storms (2), fires (2) and an earthquake) and 62 from the Book of
  Sui ('tp1lu…', 503 to 617; 15 of the Liang, 4 of the Chen, 5 of the Eastern Wei, 16 of the Northern Qi, 2 of the
  Northern Zhou and 20 of the Sui: floods (15), earthquakes (14), droughts (10), locusts (6), fires (4), famines (4),
  storms (4), landslides (3), a snow and an epidemic). The seats are the states' own, set by hand: provinces' (18),
  commanderies' (10), counties' and landmarks' (7: Shangyu, Shiyang, Qujiang, Taimo, Shitou, Dizhu); the regions the
  Book of Sui names (山東, the plain east of the mountains; 河南; 河北; 關中; the commanderies of Yan, Dai, Qi and Lu; 三吳) are
  put at their middles (17), and the provinces we cannot place (the Liang's Xu, Yan and Yu; the Eastern Wei's 絳 and 秦)
  are named in the description and not put on the map. The capital is the state's at the time: 14 records name it, 5
  earthquakes told without a place are put there as felt there, 2 droughts of the whole realm are put there with a
  note, and 4 fires of palace halls are put at its palace. Three disasters told under the omens' headings are kept by
  hand: the floods of 485 in Shangyu and of 495 in Jian'an that followed the great birds, and the drought and epidemic
  of 547-548 in the Liang's provinces. A date of more than one year (建武二年、三年、四年) is put in the first, and the record
  says so; the storm the Book of Sui dates to the sixth month of 禎明三年 (589), after the Chen fell, is kept as the text
  has it, with a note. Left out on purpose: the comments (183), the sentences that tell no disaster or no harm (93:
  the observatory's winds, the will-o'-the-wisps, the palace gates' fires with no harm told), the sentences with no
  place (31: most of the snows, hail, frosts and droughts) and those we cannot date to a year (8: 至德中…); 3 more are
  already in our events (NOAA's earthquakes of 499 and 600, and the Book of Wei's of 522 in Xu province, within 300 km
  of Jiankang). The labels and the seats are ours; everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the History of Jin, 1115 to 1234: for north China under the Jin our events had
  five earthquakes from NOAA, the Yellow River's flood of 1168 from Wikipedia's year pages and half a dozen records of
  the Song History's treatise, and nothing else. `tools/jinshi_wuxing.py` reads the treatise of the Five Elements
  (五行志, 卷二十三) of the History of Jin (金史, by Toqto'a and others, 1344) from the punctuated text of Wikisource, which
  does not mark it as proofread; the tool corrects the errors we saw in it (髮屋 for 發屋, 日歲 for 是歲, 八月五月 for 八年五月, 七年辛丑
  for 七月辛丑, 十餘裏 for 十餘里). The treatise is one chronology of omens and disasters with no headings: a sentence is read
  as a disaster of every kind whose words it holds (its places' names left out: 扶風 is not a wind), with the words and
  the harm of `tools/songshu_wuxing.py`, and a record tells all the kinds of its sentence (drought and locusts); an
  earthquake's sentence is not also a storm's, and what was said or quoted (the court astronomers' answer on the
  earthquake of 1160, a censor's memorial) is not a record. 90 records ('tp1pj…', 1124 to 1233): droughts (25),
  earthquakes (14), floods (13), locusts (13), storms (11), great fires (4), hail (4), famines (3), heavy rains (2)
  and crop pests (1). The seats are set by hand from today's units of the old seats on Wikidata: 20 records are put at
  prefectures' seats, 2 at counties' (Yangwu, Yuanwu), 5 at rivers, passes and gates (the Anchuhu by Shangjing, the
  Hutuo at Zhending, the Lugou by Zhongdu, the Gubeikou pass, the Chengtian gate of Kaifeng), 3 at circuits' seats
  (the Xihe circuit at Lintao, the Helan circuit at Hamhung; the Yilan circuit is named and not placed) and 31 at the
  middles of the regions it names (Hedong, Shaanxi, Shandong, Hebei, Liaodong, Henan, the Zhongdu and Nanjing
  circuits, the eight circuits south of Zhongdu). The capital is Shangjing (Acheng, Harbin) until 1152, Zhongdu
  (Beijing) from 1153 to 1214 and Kaifeng from 1215: 14 records name it, 6 earthquakes told without a place are put
  there as felt there, and 9 fires and storms that name only a hall, a gate or a building of the capital (寢殿, 宣陽門,
  大悲閣) are put there. Three disasters told without their place are kept by hand: the storm of 1149 in Lizhou (told
  after the dragons that fought over the Yulin river), and the rains and the drought of 1233 on the emperor's flight
  from Guide to Caizhou. Left out on purpose: the omens; the sentences that tell no harm (the fires of halls and gates
  told without it, the snows, the frosts on the trees); the sentences with no place (28: most of the droughts, the
  hail and the rains); the locusts of 1182 in Qingdu, which a wind blew away the same night; 3 more are already in our
  events (NOAA's earthquakes of 1209 at Pingyang and of 1219 at Pingliang, and the flood of 1168 at Caozhou). The
  labels and the seats are ours; everything is marked approximate, and the months are lunar.
- The treatise of the Five Elements of the Old History of the Five Dynasties, 907 to 960: from 905 to 959 our events
  had no disaster in China but one fire in Hangzhou (941), between the New Tang History's last records and the Song
  History's first. `tools/wudai_wuxing.py` reads the treatise of the Five Elements (五行志, 卷一百四十一) of the Old History of
  the Five Dynasties (舊五代史, by Xue Juzheng and others, 974) from the punctuated text of Wikisource, which marks it as
  half proofread. The treatise is short (about 3,500 characters, in six sections), and its disasters are read by hand:
  the tool holds each one's date, kinds and places and the words it quotes, and stops if a quote is not in the text.
  Two errors are corrected: 三年四月 for 二年四月 in 931 (the annals, 卷四十二, put the flood of Yunzhou that the treatise tells
  next in 長興二年) and the 瀍 lost from 伊、洛、、澗 in 939. 38 disasters make 45 records ('tp1pw…', 910 to 958), as the places
  of one disaster more than 150 km (400 km for an earthquake) from the first make a record of their own: floods (20,
  among them the Yellow River's breaches at Boping in 939, at Huazhou in 941 and at Yuanwu in 944, the Luo's at
  Luoyang in 925, 931 and 939 and the Han's at Xiangyang in 931 and 953), locusts (9: those of 942 put at the middles
  of Shandong, Henan and Guanxi, and those of 948 in nine prefectures), earthquakes (8), fires (5), storms (2) and a
  landslide with floods (Mount Chijia at Kuizhou, 932). The famine of 943 west of the passes, where the treatise says
  seven or eight in ten died, is put at Chang'an and Huazhou, whose governors paid grain for the locusts. The seats
  are set by hand: the Song History's for the prefectures that had not moved, Taiyuan at the ruins of Jinyang (the
  city of the time, destroyed in 979), Huizhou at Shanfu (Shan county) as the history's gazetteer (卷一百五十) says, and 梁
  read as Daliang (Kaifeng). Left out on purpose: the omens; the disasters told without a place (the floods of the
  realm of 924, the rains of 925 and of 934, the epidemic of 953 told with the crows of Hebei, a flood of 946 told
  with the reeds of Taiyuan); the lightning that struck the temple of Confucius in Bianzhou in 931 (not one of our
  kinds); and the locusts that the treatise says went without harm (those of 907 eaten by birds, those of 948 in three
  counties of Kaifeng eaten by mynas, and those of 949 that turned to butterflies or died in a night). None was
  already in our events. The labels and the seats are ours; everything is marked approximate, and the months are
  lunar.
- The Complete Annals of Đại Việt, 968 to 1789: our events had 424 for Vietnam from 968 to 1599 and 183 from 1600 to
  1789, and not one disaster among them. `tools/toanthu_viet.py` reads the basic annals (本紀, 968 to 1675) and the
  continued annals (續編, 1676 to 1789) of the Complete Annals of Đại Việt (大越史記全書, by Ngô Sĩ Liên, 1479, carried on by
  Phạm Công Trứ, 1665, and Lê Hy, 1697) from the text of Wikisource, which marks it as half proofread. A year is the
  next with the sexagenary name its head gives; the ten times the name is a slip of the text (it would skip years) the
  era's year is taken instead, and the one bracketed year that disagrees with its name (1675) gives way to it (1676).
  The sentences are read for floods, drought, famine, epidemics, earthquakes, locusts, storms and rains that did harm
  (and every typhoon), hail, great fires and landslides, without the speeches and memorials they quote. The 443
  sentences this finds were read one by one: 47 are left out with the reason (a storm that sank a war fleet, soldiers'
  hunger, an omen, a law, a disaster told again, a mountain or region we cannot place), and 24 are given the year,
  kinds, places or label their words alone do not (a typhoon of 1775 told in 1776, a drought of 1466 told in 1467, a
  famine of 1740 told in 1748, a landslide in Thanh Hóa and an earthquake in Nghệ An told in one sentence of 1767).
  The sentences of a year that share a kind make one record for each group of places within 100 km (200 km for an
  earthquake): 361 records ('tp1pv…', 978 to 1785, 255 of them before 1600), of droughts (103), floods (83), famines
  (50), earthquakes (43), hail (18), locusts (13), rains (12), epidemics (11), storms (10), landslides (9) and fires
  (9). Most entries name no place, and these are put at the court: Hoa Lư until 1009; Thăng Long (Hanoi), called Đông
  Quan under the Ming (1407 to 1427) and Đông Kinh from 1428 to 1526; Tây Đô under the Hồ (1397 to 1406); and Vạn
  Lại–Yên Trường in Thọ Xuân, the base of the restored Lê in Thanh Hóa (1546 to 1592). So 267 of the records are at
  Hanoi: that is where the court heard of them, not always where they struck. In 1533 to 1545, when the Lê court was
  in exile in Laos, the three that name no place (a storm of 1537, a drought and an earthquake of 1539) are left out.
  The places named (Thanh Hóa, Nghệ An, Hải Dương, Sơn Tây, Sơn Nam, Kinh Bắc, the northern marches, Mount Tản Viên
  and others) are put by hand at today's units of their old seats on Wikidata; the marches of Gia Hưng and Đà Giang,
  whose seats we do not know, at Mộc Châu and Lai Châu. None was already in our events. The labels and the seats are
  ours; everything is marked approximate, and the months are lunar.
- The Ryukyu kingdom, 1259 to 1874: our events had 92 for its islands before 1880, more than half of them births,
  deaths and buildings, 8 of them disasters, and none of the missions of China that invested its kings.
  `tools/kyuyo.py` takes 244 records ('tp1ry…', 77 before 1600, 78 from 1600 to 1799, 89 after) from the Kyūyō (球陽記事),
  the Chinese chronicle that the kingdom kept at Shuri from 1743 to 1876, in the text of Wikisource. It tells the
  kingdom under the years of its kings, whose first years it gives in the eras of China; the one that disagrees with
  its sexagenary name (King Shō Nei's: 萬曆十七年 is 1589, not 乙丑) goes by the era. Most of its 2,356 entries are
  appointments, rites and praise of villagers, so these were read by hand and chosen: 27 accessions that we did not
  have; the 23 investitures by the envoys of China, 1404 to 1866; the wars, the tribute, the temples, gates and
  quarters, the sweet potato (1605), brown sugar (1623) and the first plays (kumi odori, 1718); the ships that called;
  and 110 disasters: the famines of 1709 (3,199 dead), 1825 (3,358) and 1832 (3,928 with the epidemic), the epidemics
  of 1772 (4,560) and 1851-1852 (8,224), typhoons, hail and even snow, earthquakes, and the droughts for which the
  king had prayers for rain said. The tool finds each entry by its year and a phrase that no other entry of the year
  has, and stops when it is not there. Where an entry gives a day, the Gregorian day is given with the lunar one, and
  a day that falls in the next Gregorian year takes its year. The chronicle never names the ships of the West, and we
  do from their own records: HMS Alceste and Lyra (1816), HMS Blossom (1827), the Lord Amherst (1832), the Indian Oak
  (1840), HMS Samarang (1843) and the Robert Bowne (1852). Two of its strange tides fall on the night after the great
  earthquake of Peru (21 October 1687) and two days after that of Arica (15 August 1868), and on 20 August 1831 it saw
  the blue sun that America and Europe saw that month; the notes say so, but the link is ours. The great tsunami of
  1771 and the earthquakes of 1667 and 1768 were already in our events. The labels are ours; the villages are put by
  hand near their places, and those are marked approximate.
- Central and southern Vietnam, 1558 to 1820: our events had 154 for the land from the Gianh River to Hà Tiên between
  1550 and 1820, and one disaster among them. `tools/dainam_thucluc.py` takes 267 records ('tp1pn…', 7 before 1600,
  165 from 1600 to 1799, 95 after) from the Đại Nam thực lục (大南寔錄), the veritable records of the Nguyễn, in the text
  of Wikisource: the early annals of the lords of the South (前編, 12 volumes, 1558 to 1777) and the reign of Nguyễn
  Ánh, the emperor Gia Long (正編第一紀, 60 volumes, 1777 to 1820). It is the other side of the Complete Annals, which are
  the North's. A year is the next with the sexagenary name at the head of its first entry; one head is a slip of the
  text (丙寅八月 for 丙寅八年, 1746) and is read as a year. Most entries are appointments, rites, taxes and orders, so these
  were read by hand and chosen: the eight successions of the lords and the moves of their court (Ái Tử in 1558, Trà
  Bát, Phước Yên, Kim Long, Phú Xuân in 1687, Bác Vọng); the walls of Đồng Hới (1630 and 1631) and the wars with the
  Trịnh from 1627 to 1672; the ends of Champa (1611, 1653, 1693 and 1794); the wars in Cambodia and with Siam; the
  towns, canals and post road of the South; the ships of the English at Côn Đảo (1702 and 1703) and Đà Nẵng; the Tây
  Sơn and the way back of Nguyễn Ánh; the citadels of Diên Khánh, Hanoi, Nam Định and Huế; and 127 disasters and
  epidemics (typhoons, floods, famines, landslides, droughts, earthquakes, fires, locusts, hail). The tool finds each
  entry by its year and a phrase that no other entry of the year has, and stops when it is not there; a disaster that
  our events already tell (the flood of 1559, in the Complete Annals) is dropped. The record speaks for the Nguyễn:
  its Tây Sơn are 'bandits', its numbers of dead and taken are the victor's, and it dates the end of the English fort
  to 1703 where English records have 1705. Its few entries on the islands of the sea east of Vietnam (from 1711 on)
  are left out, because states quarrel over them today. Most disasters name no place or only 'the inner districts'
  and are put at the court of the time. The labels, places and notes are ours; the places that only stand for a
  region are marked approximate, and the months are lunar.
- Ireland and western Scotland, 458 to 1541: our events had 984 for Ireland in these years, most of them church
  offices, buildings, births and deaths, with 68 battles and 79 disasters. `tools/ulster.py` takes 1,932 records
  ('tp1au…', 1,763 before 1500) from the Annals of Ulster, the chronicle that Cathal Mac Magnusa (died 1498) compiled
  on Belle Isle in Lough Erne from older ones and that others carried on to 1541, in the edition and translation of W.
  M. Hennessy and B. Mac Carthy (3 volumes, Dublin 1887 to 1895), scanned by the Internet Archive. The Irish text and
  the translation stand on facing pages with notes under both, so the tool reads the place and size of every word on
  the page and keeps the English without the notes. The year the annals print is not always the true one: it is one
  short from 487 to 1013 and two to five short between 1265 and 1373. The weekday that the edition prints for 1
  January fits the corrected year in 682 of the 690 years that have one, and the eclipses of 664, 865, 878, 885 and
  921 fit too; a record gives both years where they differ. Between 676 and 691 the entries stand a year too late, as
  a comet and two eclipses show, and the records of those years say that theirs may be one too high; before about 550
  the entries were written down long after, and their years are uncertain. Every year was read and the entries chosen
  by hand: 501 battles, 434 raids on churches and killings, 355 marches, sieges and harryings, 238 disasters (more
  than a hundred of them fires of churches and towns), 43 plagues, and synods, foundings, treaties, comets and
  eclipses, from the first Viking raids (795 to 807) and Brian Boru to the coming of the Anglo-Normans, the Black
  Death and the wars of the Ua Néill, Ua Domnaill and Mag Uidir. Plain deaths of abbots and kings, the largest part of
  the annals, are mostly left out. Each record quotes its entry from the translation: slips of the scan are mended by
  hand, words the edition supplies stand in brackets, and "…" marks what we left out. Two disasters that our events
  already tell are dropped (Armagh in 996 and Downpatrick in 1016). The labels, places and notes are ours. The places
  are set by hand, 506 of them, and checked against the places of the same or a neighbouring name on Wikidata; 1,242
  records are marked approximate, because the point stands for a kingdom, or for a place that is not known for
  certain. News of all Ireland that names no place is put at Tara, and in the last centuries at Belle Isle. The annals
  speak for the north, where they were written: the south and the towns of the English appear mostly when an army went
  there.
- Ethiopia, 1413 to 1840: our events had 190 for Ethiopia and Eritrea in these years, 57 of them accessions and 32
  battles. `tools/ethiopia.py` takes 344 records ('tp1et…', 104 before 1600) from royal chronicles and from
  eyewitnesses, in public-domain books scanned by the Internet Archive: 170 from the short chronicle of the kings,
  which René Basset put into French in 1881 (ten of these are told in his notes on it), 18 from the chronicle of
  Fasilides (Jules Perruchon, 1898), 21, for the years from 1730, from James Bruce, who lived at Gondar in 1770 and
  1771 and retold the royal annals in his Travels, 85, for 1766 to 1840, from the royal chronicle that H. Weld
  Blundell translated in 1922, 30 from Francisco Álvares, the priest of the Portuguese embassy of 1520 to 1526, and 20
  from Miguel de Castanhoso, who marched with the 400 men of Cristóvão da Gama in 1541 to 1543. The entries are chosen
  by hand: battles, raids and killings, coups, church quarrels, famines, epidemics, storms, comets and eclipses, from
  the kick of the horse that killed Dawit I to the hunger of Gondar in 1840. (Of the 290 pages of the chronicle of
  1766 to 1840 a good third were read through, mainly those on its first and last years; the rest were searched by key
  words, so more could be taken from it.) They are quoted in the words of the English books, or in our own English of
  the French. The tool looks for the words of every entry on the scanned page, takes the page number from there, and
  stops when a passage is not found. It turns the Ethiopian dates into ours (days before 15 October 1582 are Julian):
  159 records have a day, and of the 17 whose quotation has the weekday too, 16 fit (the other is a day off). The
  eclipses of 1553, 1727, 1783 and 1800 fit as well; the one that Bruce puts in 1736 must be that of 1738, and the
  eclipse “of the moon” of August 1803 was one of the sun. For the battle of Faggeta the day is the royal chronicle's
  (23 November 1769), not Bruce's (9 December). The other records have a year of a reign, which touches two of our
  years, and stand in the later one; the few that the chronicles leave undated stand at the end of their reign, or
  where the story puts them, and say so, as do the stories that Álvares tells of "a time" in his six years; the 23
  whose year is only a likely one show "c.". Bruce's years between 1743 and 1746 may be a year or two out. In the
  quotations, old names of peoples that are now felt as insults are replaced in square brackets ([Beta Israel],
  [Oromo], [people of the lowlands]). The labels, places and notes are ours. The places are set by hand and checked
  against Wikidata where it has them; 226 records are marked approximate, because the name stands for a province or a
  spot that is not known for certain, or because the source names no place: such news is mostly put at Gondar, the
  capital, and in the years before it, when the court lived in tents, in Shewa. The chronicles speak for the court and
  its Church, and the Portuguese for themselves: the Oromo, the Beta Israel, the Muslims and the Catholics appear in
  the one, and the Muslims in the other, as enemies.
- Timbuktu and Songhay, 1010 to 1656: between 13° west and 9° east, 9° and 25° north, our events had 100 in these
  years, 8 of them eclipses. `tools/timbuktu.py` takes 223 records ('tp1tb…', 146 before 1600) from the Tarikh
  es-Sudan, the history of his country that Abderrahman es-Sa'di of Timbuktu, imam at Jenne and later secretary to the
  pashas, wrote in Arabic about 1650, in the French translation of O. Houdas (1900, public domain), scanned by the
  Internet Archive. The entries are chosen by hand: the kings of Mali and Songhay and their wars, the scholars and
  saints of Timbuktu, the Moroccan conquest of 1591 and the pashas and mutinies after it, plagues, famines, comets and
  the floods of the Niger. They are quoted in our own English, and each quotation has been compared with the French.
  The tool looks for the words of every entry on the scanned page, takes the page number from there, and stops when a
  passage is not found. It turns the dates of the Hijra into ours by the tabular calendar (days before 15 October 1582
  are Julian): 66 records have a day. A month began when the new moon was seen, so such a day may be one or two out;
  of the 50 whose weekday the chronicle names, 29 fit as they are reckoned, 18 are one day off and 3 two, and there we
  take the day that bears the name. The chronicle's own solar dates for the floods agree to a day or two, and the
  eclipse it saw on a Tuesday was that of 2 July 1647, a Tuesday. For 1496 to 1530 the chronicle counts the years of
  the century, from 901 of the Hijra, as a weekday shows; the translator counted from 900, so 14 records stand a year
  later here than in his book. A note to one of them puts the fall of Askia Muhammad on 15 August 1529; an older
  record has it in 1528. Stories without a date stand in a year that we took from their context, and say so; the 35
  whose year is only a likely one show "c.". Labels, places and notes are ours, and some of the notes and a few years
  (the founding of Masina about 1400, the fall of Jenne about 1473) come from general knowledge, not from the
  chronicle. The places of 100 records are marked approximate: the name stands for a province, the town is on no map
  that we know, or the source names no place. The chronicle speaks for the scholars of Timbuktu. It hates Sonni Ali,
  reveres Askia Muhammad and has little good to say of the pashas, and what it tells of the time before 1500 is
  hearsay.
- Chalco and Mexico, 1261 to 1612: between 101.5° and 95° west, 17° and 21.5° north, our events had 110 for the years
  1250 to 1520. `tools/mexico.py` takes 199 records ('tp1mx…', 115 before the fall of Tenochtitlan, 194 before 1600)
  from the sixth and seventh relations of Domingo Chimalpahin Quauhtlehuanitzin, who was born at Amecameca in 1579 and
  wrote the history of his people in Nahuatl, in the French translation of Rémi Siméon (1889, public domain), scanned
  by the Internet Archive. The entries are chosen by hand: the wanderings and kings of the Mexica and their
  neighbours, the long war with Chalco, temples and sacrifices, famines, floods, epidemics, eclipses and comets, then
  Cortés, friars, viceroys and taxes. They are quoted in our own English from the French, not from the Nahuatl, and
  each quotation has been compared with the French. The tool looks for the words of every entry in the French column
  of the scanned page, takes the page number from there, and stops when a passage is not found. The years are those of
  the Mexican calendar, which the edition prints beside ours; that year did not begin with ours, so an event may
  belong to the next January or February. 22 records have a day. Two of them are eclipses of the sun whose days we
  reckoned (13 February 1477 and 8 August 1496); an eclipse that the book puts in 1478 could not be seen there and is
  left out. The weekdays that the chronicle names fit the Julian calendar up to 1583 and the Gregorian one after it,
  but for three, where the note says so. What is told of the time before about 1400 is half legend, and other sources
  count the years of the first kings differently. Chimalpahin writes as a Christian, who calls the old gods devils,
  and as a man of Chalco: 43 of the entries belong to Amecameca alone. Where his date differs from the usual one (the
  death of Tenoch and that of friar Martín de Valencia, the apparition at Tepeyac, which he puts in 1556), his stands
  and the note gives the other. Labels, places and notes are ours, and some of the notes come from general knowledge,
  not from the book. 48 records are marked approximate.
- Guatemala, about 1450 to 1560: between 92.3° and 90° west, 13.8° and 15.6° north, our events had 56 for the years
  1400 to 1560, most of them foundings. `tools/cakchiquels.py` takes 95 records ('tp1kq…', 44 before the Spaniards
  came in 1524) from the Annals of the Cakchiquels, which a lord of the Xahil family, a grandson of a king of Iximche,
  wrote in Kaqchikel in the 16th century, in the English translation of D. G. Brinton (1885, public domain), scanned
  by the Internet Archive. The entries are chosen by hand and quoted in Brinton's words: the wars with the K'iche' and
  the Tz'utujil, the rising of 1493, plague, fire and locusts, the coming of Alvarado, the war in the forest, tribute
  and gold washing, friars and judges. The tool looks for the words of every entry on the scanned page and stops when
  a passage is not found. The chronicle counts years of 400 days from the rising and names the days by the Maya count
  of 260; the tool turns the names into our dates by the usual correlation (584283). All 61 ends of years that the
  chronicle names agree with it, and so do Monday 14 October 1555, St James's day and St Francis's day in 1557, a
  Friday in 1552 and the flood of 10 September 1541, so that 53 records have a day. Older books stand two days
  earlier: they have the Spaniards enter Iximche on 12 April 1524, we on 14 April. Where a name comes twice in the
  chronicle's year and nothing decides, the record has only the year and the note gives both days. In places Brinton
  misread the counts, which go by scores of days; the notes say so where the Kaqchikel text beside his shows it. What
  happened before the rising of 1493 has no date in the chronicle; the years of those nine records are guesses and
  show "c.". The older part, on the wanderings from Tulan, is legend and left out. The chronicle speaks for one of the
  two ruling houses of one people. Labels, places and notes are ours, and some of the notes come from general
  knowledge; the places of 33 records are marked approximate.
- Novgorod and its neighbours, 1015 to 1471: between 28° and 35° east, 56.5° and 61.5° north, our events had 178 for
  these years, 116 of them foundings, and not one fire, flood, famine or plague. `tools/novgorod.py` takes 313 records
  ('tp1nv…', 234 of them in that box) from the Chronicle of Novgorod, kept year by year at the archbishop's court, in
  the English translation of Robert Michell and Nevill Forbes (1914, public domain), scanned by the Internet Archive.
  The entries are chosen by hand and quoted in the translators' words: fires, floods, famines, plagues and eclipses,
  the town assembly with its riots and its hired princes, wars with Swedes, Germans, Lithuanians and Karelians, the
  Mongols, and Moscow drawing near. The tool looks for the words of every entry on the scanned pages and stops when a
  passage is not found; all quotations were compared with the scan word by word. The years of the chronicle begin in
  March, and in places it runs a year ahead, once two: 34 records stand in another year than in the book, by weekdays,
  feasts, eclipses and other sources, and each says under which year the book has it. Of the twelve eclipses of the
  sun taken in, ten fall on the day that we reckon. 85 records have a day. The chronicle speaks for Novgorod, and its
  numbers of dead enemies are its own; the last part, on 1471, was written in Moscow and speaks for Ivan III. The
  translation is old and has slips; the notes name those we saw. Some events that we already had in a line from
  elsewhere (the Neva, the ice of Lake Peipus, Landskrona, Orekhov, Kulikovo, the Shelon) are told again as Novgorod
  told them. Labels, places and notes are ours, and some of the notes come from general knowledge; 64 records are
  marked approximate.
- Siam and its wars with Burma, 1324 to 1754: for these years our events had 202 in today's Thailand, 130 of them
  births, deaths, foundings and rulers, and not one fire, flood, earthquake or epidemic. `tools/siam.py` takes 230
  records ('tp1ay…') from two court chronicles in early translations of the Journal of the Siam Society (public
  domain), scanned by the Internet Archive: the annals of Ayutthaya drawn up in 1680 for King Narai, called the Luang
  Prasoet chronicle (O. Frankfurter, 1909; 128 records, and three from an inscription of 1681 printed with them), and
  what the Hmannan Yazawin, the chronicle of the kings of Burma, tells of Siam, Laos and Chiang Mai (Nai Thien, 1908
  and 1911; 98 records, and one from A. P. Phayre, whom he quotes). The Siamese annals are short and dry but good on
  dates; the Burmese chronicle tells stories, and Nai Thien retells more than he translates and puts in remarks of his
  own. The two often tell the same war, and not the same way (the fall of Ayutthaya in 1569, the elephant duel of
  1593): both are taken, and the notes say where they part. The entries are chosen by hand and quoted in the
  translators' words. The tool looks for the words of every entry on the scanned pages and stops when a passage is not
  found; all quotations were compared with the scans word by word. 50 records have a day. The chronicles give days by
  the moon; they are turned into ours with reckoned new moons, the beginning of the year by the rule of the Surya
  Siddhanta, and the day of the week. The method gives all fifteen days that Thailand's Fine Arts Department has
  worked out for the annals, and the eclipse of the sun of 1601 and the two places of Saturn that the annals name fit
  the sky. Nine stories to which the Burmese book gives no year stand under one that we worked out or guessed, and
  their texts say "about"; the seven that may be more than a year out show "c.". Some known events that we already had
  in a line from elsewhere (the founding of Ayutthaya, its fall, the duel) are told again as the chronicles have them.
  Labels, places and notes are ours, and some of the notes come from general knowledge; 45 records are marked
  approximate.
- Old books read for a thin region: `tools/annals.py NAME` turns a file of picks, `tools/curated/annals/NAME.txt`,
  into `tools/curated/added/NAME.json`. The head of the file names the books, the leaves of their scans on the
  Internet Archive, the running heads to leave out and the places with their points; a pick has the date, the type,
  the place, a label of ours and the first and last words of a passage. The tool takes the passage from the scan as
  it stands, joins broken words, leaps footnotes, mends broken figures ("163 1", "April nth") and stops when the
  words are not on the page; everything else that the scan or the book has wrong is corrected in the file, pick by
  pick, where it can be seen. Every text was then read through once, a few doubtful years were looked up on the
  picture of the page, and every pick was held against the events that we had within a year and 150 km, so that
  nothing is told twice without need. A date that the source gives only roughly shows "c.". Labels, places and notes
  are ours. So far:
- Indonesia and its neighbours, 1304 to 1785: for these years our events had 949 in today's Indonesia, Malaysia,
  Brunei, Singapore and East Timor, more than half of them births, deaths, foundings and rulers. `indonesia.txt`
  takes 174 records ('tp1ia…') from the chronological table that John Crawfurd, British resident at the court of
  Yogyakarta, put at the end of the second volume of his History of the Indian Archipelago (1820, public domain): the
  kings of Ternate and the clove trade, the Portuguese and Aceh before Malacca, Mataram and its wars, the Dutch in
  Banda, Ambon and Makassar, the Chinese war of 1740 to 1743, the partition of Java. The table is short and dry, sees
  the islands from the Dutch and British side, and is often a year or two out. Fourteen records stand in another year
  than in the table, by modern accounts, and each says under which year Crawfurd has it; notes tell where others
  differ. Accessions, governors and what we had already are left out, and so are entries that are plainly wrong
  (Borobudur built in 1338, Malacca founded in 1252). Before 1500 the table rests on the tradition of Ternate and
  Java.
- Kongo and Angola, 1482 to 1764: today's Angola had 112 events for these years, most of them kings, governors and
  foundings. `kongo.txt` takes 169 records ('tp1cg…') from E. G. Ravenstein's sketches of the history of Kongo and
  Angola and from the book that they go with, The Strange Adventures of Andrew Battell of Leigh (Hakluyt Society,
  1901, public domain); Battell was an English prisoner of the Portuguese in Angola from about 1590 to 1610, and six
  of the records are in his own words. They tell of the first ships and the Christian kings of Kongo, the Jagas, the
  conquest of Angola by war and by the trade in slaves, Queen Nzinga, the Dutch years, the Capuchins and the fall of
  Kongo and Ndongo. Ravenstein worked from Portuguese and Italian sources, and nearly all of it is seen through their
  eyes; his spelling of names is his own. Four years in the book are plainly slips (it prints 1496 for 1596, 1559 for
  1599, 1682 for 1692 and, for the first copper coins, 1624 for 1694); those four records and three more, whose year
  or day comes from later writers, say so. Battell gives hardly any years; those of his six records are worked out
  from his story and show "c.". 70 records are marked approximate, most of them because a district is known but not
  the village.
- The Pacific, 1526 to 1777: the islands of Polynesia, Melanesia and Micronesia had 53 events for these 250 years.
  `pacific.txt` takes 632 records ('tp1pa…') from six works in twelve volumes, all in the public domain: James
  Burney's Chronological History of the Voyages and Discoveries in the South Sea (5 volumes, 1803 to 1817), and with
  it the journals that he translates or quotes (Tasman, Dampier, Father Cantova on the Caroline Islands), gives about
  half; the rest comes from the Hakluyt Society's editions of the discovery of the Solomon Islands (Amherst and
  Thomson, 1901), the voyages of Quirós (Markham, volume 1, 1904), González at Easter Island and the Spaniards at
  Tahiti (Corney, 1908 and 1913 to 1915) and the East and West Indian Mirror (de Villiers, 1906). 422 records stand on
  the islands, 151 of them in today's French Polynesia, 79 in the Solomon Islands and 47 on Guam; the others follow
  the ships along the coasts of Chile, Mexico, the Philippines and Indonesia and over the open sea. 443 have a day;
  English days before 1752 are turned into ours, and the ships kept the day of the harbour they had come from, which
  west of the date line can be one off. Everything is told from the decks of European ships: what the islanders
  thought of it stands here only as the visitors heard it, in the words of their time ("natives", "Indians"), and many
  entries tell of islanders shot, robbed or carried off. Which island an old ship saw is often uncertain; the places
  follow the editors of the books or later studies, a note says where they differ, and 185 records are marked
  approximate.
- The great voyages, 1764 to 1780: Byron, Wallis, Carteret, Bougainville and Cook's three voyages. For the islands
  of the South Sea, Australia, New Zealand, Hawaii, Alaska and Kamchatka the site had 57 events with a place in
  these seventeen years (without the Pacific set above). `voyages.txt` takes 788 records ('tp1vg…') from the books
  of the voyages themselves, all in the public domain and read as Project Gutenberg's clean copies that the Internet
  Archive keeps: Cook's journal of the first voyage (edited by W. J. L. Wharton, 1893; 95 records), his Voyage
  towards the South Pole (1777; 160), and for the others the reprints in Robert Kerr's General History and
  Collection of Voyages (volumes 12, 13, 15, 16 and 17, 1814 to 1816): 108 of Byron, Wallis and Carteret, 22 from an
  abstract of Bougainville, 403 of Cook's last voyage, 188 of them told by James King, who goes on with the story
  from Hawaii. 136 stand in today's French Polynesia, 91 in Hawaii, 68 in Kamchatka and the Russian north, 62 in New
  Zealand, 48 in Tonga, 42 in Alaska, 33 in Australia, 31 in Chile, 68 on the open sea. They were chosen for what
  was seen and done and not only for landfalls: meals, tattoos, houses, canoes and prices, thefts and shootings,
  ice, scurvy, tame birds, the first iron and the first pigs; thirteen go back to what King was told in Kamchatka of
  the years 1648 to 1741. The words are those of the books, cut with "…" where something is left out; the labels,
  today's names of places and people (Tu, Mai, Kalaniʻōpuʻu, the Itelmens) and the notes are ours. 701 have a day,
  70 a month, three show "c.". Cook's first journal counts its days from noon to noon, so that an afternoon stands
  under the next day's date; the record keeps the date of the journal. 276 are marked approximate, among them all
  points at sea, which follow the ships' own bearings and reckoning. The places were set by hand and compared with
  Wikidata (CC0), which has nothing for most capes and stretches of sea. Left out are what the site tells already,
  the sexual trade between crews and islanders, except where Cook tries to keep disease ashore or King owns that it
  had come with them, insults on the looks and habits of the people, and the details of the mutilated dead. As in
  the item on the Pacific above, everything is told from the ships' decks; what those on the beach thought is only
  guessed at in these books, and about whom the muskets hit there is often no more than a line.
- The first European voyages to Africa, Arabia and India, 1419 to 1617. For the coast from Mozambique to Somalia, with
  Madagascar, the site had 61 events with a place in these two centuries, for Arabia's shores from Yemen to Kuwait
  110. `kerr.txt` takes 637 records ('tp1kv…') from two public-domain books, read as Project Gutenberg's clean copies
  that the Internet Archive keeps. 73 are from the diary of a man of Vasco da Gama's fleet, with five from letters of
  1499 and the notes, in E. G. Ravenstein's translation (Hakluyt Society, 1898). The rest are from volumes 2 and 6 of
  Robert Kerr's General History and Collection of Voyages (1811 and 1812): 58 of Ambrogio Contarini, whom Venice sent
  to Persia through Poland, Kaffa and Georgia in 1474 and who came home by Astrakhan and Moscow; 46 of Alvise
  Cadamosto, a merchant on the Senegal and the Gambia in 1455 and 1456; 28 of a Venetian officer pressed into the
  Ottoman fleet that sailed against Diu in 1538; 22 from João de Castro's log of the voyage to Suez in 1541; 22 from
  smaller reports of Sierra Leone, São Tomé and Lisbon; and 383 as Portuguese historians tell it, 299 of them Manuel
  de Faria e Sousa and 59 Fernão Lopes de Castanheda. 194 stand in India, 177 in Africa south of Morocco and Egypt, 70
  in Arabia, Iran and Iraq, 40 on the open sea. They were chosen for what was seen, said and traded as much as for the
  fighting: silent trade in salt, the price of a horse in slaves, a camel shown to envoys, a lock of a governor's
  beard as a pledge. The words are those of the books, cut with "…" where something is left out; what stands in
  brackets, the labels, today's names and the notes are ours. 198 have a day and 202 a month; 88, which the books give
  without a year, show "c."; 212 are marked approximate. The historians wrote long after, and Kerr shortened them: the
  siege of Diu of 1546 stands in the book under 1545. 32 such dates are corrected, from our own knowledge or
  Wikipedia: 30 say so in a note, two show the right year in brackets. Contarini's whole journey is moved on by a
  year, for Venice began the year in March. More of that kind surely remain. The places, too, were set by hand;
  Wikidata (CC0) knows 167 of the 286 by the same name within 6 km, the others are capes, stretches of coast and sea,
  lost ports and names it writes otherwise. Left out are what the site tells already, miracles and tall tales told as
  fact, the worst of the cruelties, and the insults on peoples and faiths, of which these books are full. Everything
  is told by those who came by sea with cannon, or by their admirers; that a town was burnt or its people carried off
  is there told as a success.
- The Portuguese on the coast of West Africa, 1415 to 1453. From Cape Bojador to Guinea-Bissau the site had 49 events
  with a place before 1461, without those of the item above. `azurara.txt` takes 192 records ('tp1az…') from Gomes
  Eanes de Zurara's Chronicle of the Discovery and Conquest of Guinea in the translation of C. R. Beazley and Edgar
  Prestage (Hakluyt Society, 1896 and 1899; public domain; Project Gutenberg's clean copies, kept by the Internet
  Archive). Zurara finished it in Lisbon in 1453 and had spoken with some of the men himself. 160 records are his; 26
  come from Beazley's introduction (the lost galleys of the Vivaldi, 1291; the first voyages to the Canaries, 1341 to
  1389; the charters for Madeira and the Azores) and six from the notes. 57 stand in today's Mauritania, 32 in
  Western Sahara, 22 in Senegal, 38 in Portugal with Madeira and the Azores, 22 in the Canaries. They take the place
  of 13 records of the item above, which told the same at second hand. Zurara seldom names a year: 98 records show
  "c.", most of them of 1444 to 1446, set by the order of his chapters; 22 have a day. 117 are marked approximate, for
  many of his capes and islands can only be guessed at; the names of today (Tidra, Nair and Arguin for his Tider, Naar
  and Gete), the labels and what stands in brackets are ours. He wrote to praise Prince Henry, and most of what he
  praises is the hunting of people: by his own count 927 were carried to Portugal by 1448. He also tells how they were
  shared out at Lagos on 8 August 1444, mothers torn from their children, and that it made him weep. The records keep
  both, in his words. Left out are his remarks on people's looks and faith and hearsay on marriage customs. That the
  captives are "Moors" or "Guineas" is his way of speaking; where the translation has an old word for Africans that
  is an insult today, the text has another in brackets.
- Travellers to Africa, Arabia and the East, 1502 to 1712. `kerr79.txt` takes 1,366 more records ('tp1kw…') from
  volumes 7, 8 and 9 of Kerr's collection (1812 and 1813), again in Project Gutenberg's clean copies. Volumes 2 and 6
  have mostly historians; these have people who were there: Ludovico di Varthema of Rome at Mecca, Aden and Calicut
  from 1503 (94 records), the Venetian merchant Cesare Federici in India and Pegu (62), Ralph Fitch and John Newbery,
  who went from London by Aleppo and Hormuz to Goa (63), William Towerson on the coast of Guinea (46), William
  Hawkins, William Finch, Sir Thomas Roe, Edward Terry and Thomas Coryat in the India of Jahangir (182), John Saris at
  Banten and in Japan (114), Richard Cocks at Hirado (37), Peter Floris at Pattani (36), and other captains, merchants
  and chaplains of the English company; 51 are Faria e Sousa's once more. 372 stand in India and the countries around
  it, 235 in Southeast Asia, 216 in Africa and on its islands, 177 in Arabia, Persia and the Levant, 106 in Japan and
  125 on the open sea. For these two centuries the site had 87 events with a place in today's Yemen, 32 in Madagascar,
  two in Sierra Leone, one in the Comoros and none in Liberia. They tell what was eaten, paid, feared and believed: a
  sale at Calicut without a word, by touching fingers under a cloth; hospitals for lame animals and birds at Cooch
  Behar; coffee in a china dish on Socotra in 1608; an eclipse over Hirado; Jahangir, who doubts that there is a West
  Indies until his guest says that he has been there. 704 have a day and 269 a month. The English kept the old
  calendar and began the year on 25 March: their days are turned into ours (the text gives the old one), and January
  to March stand in the year as we count it. 250, whose year had to be worked out, show "c."; 597 are marked
  approximate. Some thirty dates that the book has wrong, or by the English year, are corrected and say so in a note;
  the grounds are the calendar (Easter, weekdays, eclipses), the story itself or our own knowledge. More of them
  surely remain. The places were set by hand; Wikidata (CC0) knows 267 of the 505 by the same name within 6 km. Left
  out are what the site tells already, the insults on peoples and faiths, tales of sex, and torture and maiming in
  their details; old words of contempt inside a passage are changed in brackets or for a plain word. All this is told
  by people who had come to buy and who judged by the price and by their own faith; those they met speak only through
  them.
- The Guianas and Trinidad, 1530 to 1668: today's Guyana, Suriname and French Guiana and Trinidad had 25 events
  between Columbus and 1668. `guianas.txt` takes 148 records ('tp1wi…') from James Rodway and Thomas Watt's
  Chronological History of the Discovery and Settlement of Guiana (Georgetown, 1888, public domain), which strings
  together what the travellers and the colonial papers say: Ordás and Berrío on the Orinoco, Dudley, Raleigh and
  Keymis in 1595 and 1596, the Dutch on the Essequibo, the French at Cayenne, the English in Suriname until they
  gave it up in 1668. 80 records stand in the four countries, 33 on the Orinoco and the coast of Venezuela, the
  others where the ships were sent out (London, Zeeland) and on Barbados. 55 have a day (English days are turned into
  ours), 13 show "c.", and 86 are marked approximate: a river is known, the village not. The book quotes its sources
  at length but does not always say which, and it is not always right: left out as doubtful are a Dutch raid of 1579,
  Dutch posts on the Pomeroon in 1580 and a colony of 2,000 in 1585 (later writers doubt them or put them in other
  years), and with them what the site tells already. The slaves and the Indians of these stories speak only through
  planters and captains.
- The West Indies, 1610 to 1800: the islands from Puerto Rico's neighbours down to Grenada had 407 events for these
  years, 275 of them births, deaths and foundings and most of the rest battles between the fleets. `west_indies.txt`
  takes 393 records ('tp1sw…') from Captain Thomas Southey's Chronological History of the West Indies (3 volumes,
  London, 1827, public domain), which puts together, year by year, what Du Tertre, Labat, Ligon, Long, Edwards and
  the papers laid before Parliament tell. 296 stand on those islands, 28 on Haiti, Jamaica, Cuba and Puerto Rico, 24
  in the Bahamas, Bermuda and the Turks Islands, 16 on Trinidad and Tobago, the others on the coasts around and in
  Europe. They are about the first settlers and their hunger, the wars on the Caribs until the last of Saint Vincent
  were shipped off in 1796, sugar and the slaves who died of it or rose, buccaneers, hurricanes, missionaries, and
  islands that went from one crown to the other and back. 320 are in the words of the book; 73, where it is too long
  or the scan too bad, are retold in our own words, and say so. 141 have a day (English days before 1752 are turned
  into ours), six show "c.", 87 are marked approximate. Southey copies his sources without weighing them and often
  has a story in the wrong year; about twenty records stand in another year than in the book, and each says so, but
  others of that kind surely remain. Left out are what the site tells already, accessions and commissions, and what
  we could not trust (the Dutch on Tobago in 1632 and 1642, a wreck of 1801 told under 1800). He was a naval
  officer who wrote while slavery was still law, and his sources are governors, planters, priests and captains; when
  a slave or a Carib is heard in these records, one of those wrote it down.
- The River Plate, Paraguay and the coast of Brazil, 1535 to 1554. For 1500 to 1575 the site had some 90 events in
  this whole region, nearly all of them foundings, births, deaths and governors. `riverplate.txt` takes 211 records
  ('tp1pl…') from the men who were there, both in The Conquest of the River Plate, translated for the Hakluyt Society
  by Luis L. Dominguez (1891; Project Gutenberg's clean copy, kept by the Internet Archive): 83 from Ulrich Schmidt of
  Straubing, who came as a soldier with Pedro de Mendoza's fleet and went home after eighteen years; 122 from the
  Commentaries of Álvar Núñez Cabeza de Vaca, written by his secretary Pero Hernández, on the march from the coast by
  the Iguazu Falls to Asunción, his two years as governor and his voyage home in irons; and 6 from Hernando de
  Ribera's sworn account of his march of 1543 and 1544. 79 stand in Paraguay, 70 in Brazil, 24 in Argentina, 16 in
  Bolivia, 7 in Spain, 4 in Uruguay, 8 in four other countries and 3 at sea. 68 have a day and 125 a month; 151 show
  "c.", and 132 are marked approximate, for most of the peoples they met left no town, and their villages stand at the
  nearest place we know. Schmidt gives few years and gets several wrong (his fleet sails in 1534; it was 1535); the
  years are those of the Commentaries and of today's accounts, and the record says where the book differs. The two
  tell the quarrel over the governor's arrest from opposite sides, and the labels say whose word it is. Left out are
  tales of cannibals, women and girls given away, torture, and abuse of whole peoples.
- Oman, Zanzibar and the Gulf, 630 to 1857. Before 1800 the site had 54 events with a place in Oman that are not
  births or deaths. `oman.txt` takes 730 records ('tp1om…') from two histories, scanned by the Internet Archive: 398
  from the chronicle of the imams and sayyids by the Omani Salil ibn Razik, in George Percy Badger's translation with
  his introduction and notes (Hakluyt Society, 1871), and 332 from The Countries and Tribes of the Persian Gulf by
  Colonel S. B. Miles, long the British agent at Muscat (1919). They run from the coming of Islam through the first
  imams, the Portuguese at Muscat, the Ya'ariba who drove them out and took Mombasa, the Persian war and Ahmad bin
  Said, to Said bin Sultan, who ruled from Zanzibar and died in 1856. 522 stand in Oman, 44 in the Emirates, 42 in
  Iran, 20 in Kenya, 14 in India, 12 each in Bahrain, Saudi Arabia and Tanzania, 11 in Iraq, 21 in 10 other countries
  and 20 at sea; 82 are before 1000, 21 between 1000 and 1400, 41 between 1400 and 1600, 292 between 1600 and 1800,
  and 294 later. 87 have a day and 151 a month; 305 show "c.", and 167 are marked approximate. Many years are not the
  chronicle's own but Miles's or those of Badger's notes. The days of the Muslim calendar were worked out anew from
  its tables and held against the weekday, because the printed books often give the year in which the Muslim year
  began, and some days by the old calendar; dates of 1828 to 1850 were corrected after J. G. Lorimer's Gazetteer of
  the Persian Gulf (1915) and the records of the Bombay Government (Selections, New Series, no. XXIV, 1856). Every
  such change stands in a note. The most frequent towns have their name of today in the quoted text (Muscat, Nizwa,
  Sohar); other Arabic names are as printed, without the apostrophe of the letter ayin. The places were set by hand;
  Wikidata (CC0) knows 72 of 135 by the same name within 6 km, and the others are descriptions or names it lacks. The
  chronicle was written for the house that ruled then, and Miles sees the Gulf as a British officer: the labels say
  who tells a thing. Left out are what the site tells already, mutilations, cruelties in their details, dreams, gossip
  of the harem and abuse of whole peoples and faiths.
- The Gulf coast, 1500 to 1853. `gulf.txt` takes 382 records ('tp1gu…') from the Selections from the Records of the
  Bombay Government, New Series, no. XXIV (1856), the notes and reports of the British agents and surveyors on Oman,
  Bahrain, Qatar, Kuwait, the coast of today's Emirates and the Persian shore, read in two scans of the Internet
  Archive together (`tools/annals.py` takes the better reading of each word, and every passage was found word for word
  in the scans). 116 stand in the Emirates, 74 in Iran, 50 in Saudi Arabia, 42 in Bahrain, 32 in Oman, 31 in Qatar, 9
  in Kuwait and 22 elsewhere or at sea; 32 have a day and 150 a month, and 63 are marked approximate. The writers were
  officers of the East India Company who fought and policed the coast they describe: the labels say who tells a
  thing, and their word "pirates" is theirs.
- Pilgrims, envoys and prisoners on the roads to the East, 680 to 1433, and a ride from Aleppo to Jerusalem in 1697.
  `pilgrims.txt` takes 525 records ('tp1pg…') from what they told themselves, in public-domain translations (Project
  Gutenberg's clean copies, kept by the Internet Archive). From Thomas Wright's Early Travels in Palestine (1848):
  Bishop Arculf, who saw Jerusalem, Alexandria and Constantinople about 680 (26); Willibald, later bishop of
  Eichstätt, 723 to 729 (23); the monk Bernard about 867 (17); Saewulf in 1102 and 1103 (17); King Sigurd of Norway's
  voyage of 1107 to 1111, from his saga (18); Bertrandon de la Brocquière, who rode home from Syria to Burgundy
  through Anatolia, Constantinople and the Balkans in 1432 and 1433 (103); and Henry Maundrell, chaplain of the
  English merchants at Aleppo, 1697 and 1699 (79). From the first volume of Kerr's Voyages (1811): Friar Odoric, who
  saw India, Java and China between about 1318 and 1330 (49); Pegolotti's advice for merchants on the road to China
  (4); the envoys whom Shah Rukh sent from Herat to Beijing, 1419 to 1422 (41); Pietro Querini, whom the sea threw up
  on the Lofoten islands in 1432 (25); and Giosafat Barbaro at Tana on the Don (18). And Johann Schiltberger, who was
  taken prisoner at Nicopolis in 1396 and served Sultan Bayezid, Timur and Timur's heirs until 1427 (J. Buchan Telfer,
  1879; 105). 93 stand in Turkey, 65 in China, 80 in Israel and the Palestinian territories, 44 in Syria, 29 in
  Lebanon, 26 in Russia, 180 in 36 other countries and 8 at sea. For 1690 to 1700 the site had six events with a place
  in Syria, Lebanon, Israel and the Palestinian territories that are not births or deaths, and for 1400 to 1440 seven
  between Gansu and Kashgar. 123 records have a day and 148 a month (Maundrell's English days are converted); 253 show
  "c.", and 134 are marked approximate. The early years are worked out: Arculf's book names none, and Willibald's come
  from the Easters and the reigns he tells of, two years later than the editor's. Where a traveller has events in a
  wrong order (Schiltberger puts Timur's wars in Syria and India after the battle of Ankara) they stand at their right
  year, and the record says so. The places were set by hand; Wikidata (CC0) knows 190 of 273 by the same name within 6
  km. The labels say who tells a thing, not that it is true: lamps that angels light, a prophecy about a withered
  tree. Left out are what the site tells already, lists of holy places, tales of wonders without a place, abuse of
  whole peoples and faiths, and cruelties in their details.
- Travellers through Asia, 399 to 1295. Between 1240 and 1300 today's Mongolia had 23 events with a place and
  Kazakhstan 6; between 395 and 415 Pakistan had one and Sri Lanka none. `travellers.txt` takes 808 records ('tp1mt…')
  from what the travellers themselves told, in public-domain translations (Project Gutenberg's clean copies, kept by
  the Internet Archive): 84 from the monk Faxian, who walked from Chang'an to India for the books of his faith and
  came home by sea (James Legge, 1886); 66 from the Arab account of India and China of the year 851 and what Abu Zaid
  of Siraf added to it; 11 from Ottar, Wulfstan and others of the ninth century; 50 from Friar John of Plano Carpini
  and 116 from Friar William of Rubruck, who went to the Mongols in 1246 and 1253; 4 from the Armenian prince Hethum
  (all these in the first volume of Kerr's Voyages, 1811); 111 from Rabbi Benjamin of Tudela (M. N. Adler, 1907); and
  366 from Marco Polo (Henry Yule and Henri Cordier, 1903). 260 stand in China, 74 in Mongolia, 70 in India, 47 in
  Russia, 38 in Iran, 30 in Turkey, 26 in Ukraine, 22 in Iraq, 21 each in Sri Lanka and Kazakhstan, 189 in 42 other
  countries and 10 at sea. They tell of paper money, coal, tea and porcelain, hunger on the steppe, the price of
  pepper, a silver tree that pours wine at Karakorum, and the Jewish communities on the roads from Spain to Persia.
  Dates are what the travellers care for least: 52 records have a day and 104 a month, and for 563, which show "c.",
  the year is worked out from the order of the journey: Faxian's from the summer retreats he counts, Benjamin's
  between 1165 and 1173 from the rulers he names, Polo's from the few years he gives (1271, 1275, 1292, 1295). Battles
  and deaths that he puts in a wrong year stand in the one that Chinese and Persian histories give, and the record
  says so. 408 are marked approximate. The places were set by hand; Wikidata (CC0) knows 210 of 342 by the same name
  within 6 km, the others are steppes, camps, passes, seas and lost cities, and some of the old names can be read in
  more than one way (Faxian's "K'eeh-ch'a", Polo's "Caugigu"). The travellers wrote down what they saw and also what
  they were told, and some of it is legend: the label says who tells it, not that it is true, and whether Polo went
  everywhere he describes has been doubted. Left out are what the site tells already, abuse of whole peoples and
  faiths, tales of cannibals, dog-headed men and islands of women, marriage customs, the burning of widows, and
  cruelties in their details. Eighteen events of other sources that were found beside these are corrected, one of them
  left out: Faxian stood in the middle of China and Benjamin in the middle of Spain, and the revolt of the Zanj, which
  was fought round Basra, at Nairobi.
- Babur's memoirs: Central Asia, Afghanistan and north India, 1494 to 1530. Today's Afghanistan and the five countries
  north of it had 110 events with a place for these years. `babur.txt` takes 570 records ('tp1bn…') from Annette S.
  Beveridge's translation of the Babur-nama (London, 1922; public domain; Project Gutenberg's clean copy, kept by the
  Internet Archive). Babur became king of Fergana at eleven, won and lost Samarkand three times, took Kabul in 1504
  and Delhi in 1526, and wrote it all down himself in Turki: 515 records are in his words, 55 are from the
  translator's notes, which tell of the years whose pages are lost. 193 stand in today's Afghanistan, 153 in India,
  113 in Uzbekistan, 58 in Pakistan, 29 in Tajikistan, 12 in Kyrgyzstan and 12 in five other countries. They tell of
  melons, wine, verses, earthquakes, a thief in the garden and what a horse costs at Kabul as much as of the battles.
  166 have a day and 221 a month. Where he names the weekday, the day is the one that fits it, for the translator
  turned his Muslim dates by the tables, and hers are at times a day or two off (from December 1528 on nearly always
  one); the records that differ from the book say so. 327, for which he gives no date, show "c.": among them all that
  he writes of Fergana, Herat, Kabul and Hindustan as countries, which stands at a year when he knew them. 222 are
  marked approximate. The places were set by hand; Wikidata (CC0) knows 98 of the 166 by the same name within 6 km,
  the others are valleys, passes, camps and ruined forts. Left out are what the site tells already, tortures and
  towers of heads in their details, and abuse of whole peoples; that he found little to like in Hindustan is his
  opinion and stands as such. The inscription that dates the mosque at Ayodhya to 1528 or 1529 is in an appendix of
  the book; its age and the history of the place are disputed, and the record says so. He tells his defeats, his
  hangovers and the massacre at Bajaur with the same calm; those whom he beat speak only through him. 13 lines of the
  item below, which told the same in a few words, are out, and fourteen events of other sources are corrected by his
  diary, two of them left out: four battles stood hundreds of kilometres from their field, and his first wedding seven
  months too early.
- India, 1494 to 1800: 1,909 records ('tp1bi…') from James Burgess, The Chronology of Modern India (Edinburgh, 1913,
  public domain), a list of dated entries of two or three lines: the wars of Delhi, the Deccan and Vijayanagara, the
  Mughals and the Marathas, Portuguese Goa, the English, Dutch and French Companies with the days of their governors,
  and the neighbours (Ceylon, Burma, Afghanistan, Bantam) as India met them. 1,601 stand in India, 142 in the
  countries around it, 166 where the Companies and their ships were at home, traded or passed. The scan misreads names
  and figures in most entries, so the 3,024 entries of the years to 1800 were read one by one, cut where one tells of
  two days or places, corrected, and given a type, a place and a label by hand: `tools/curated/india_chronology.txt`
  holds the result, with the words of the book, and `tools/india_chronology.py` makes the records of it
  (`--check` compares the words with the scan). What stands in brackets is ours, and so is the label, which has
  today's names; the text has the names of 1913. About 1,280 entries, or parts of them, are left out: what the site
  tells already (compared by time, place and names, those near each other read side by side), entries without a place,
  and about a hundred that are wrong or doubtful: the book has some events twice in different years, and a few in a
  year that other histories correct (the Sikh rising of 1709 and 1710 in 1708, the death of Murshid Quli Khan in 1725,
  the siege of Kumher in 1748, the fall of Dharwar in 1790). Such judgements, and the identification of about eighty
  places the book spells in its own way or misplaces, rest on our knowledge and not on a source named here. 684
  records have a day and 312 a month. The days are the book's: those it takes from Muslim dates are of our calendar;
  those of the English before September 1752 are partly eleven days behind, and the book does not say which. The 491
  places are by Wikidata (CC0) or were looked for there; some thirty forts and fields it does not have were set by
  hand; 134 records are marked approximate and 108 stand for a region. It is a British scholar's list: battles and
  governors above all, and the people of India mostly as those who fight, rebel or pay.
- 1600 to 1800: after the passes before 1600, these were the thinnest years of our events (about 9,500 in each
  half-century, against 15,000 to 17,000 in the 1500s and far more after 1750; 600 foundings a half-century, against
  3,400 to 4,000), and three in four of their events were in Europe (China had 350 for the two centuries, Japan
  422). The Wikidata passes above take them with `--modern`, under the same rules and caps unless said here, and the
  records count the city timelines and "YEAR in COUNTRY" articles as ours (an event they already name is left out):
  `wd_early.py --modern` writes `wd_modern_built.json` ('tp2b…': 10,975 buildings, towns, districts and
  organisations, "Amalienborg built", "Piscataway founded", "Arkhangelsk Governorate established", and the villages
  of Ukraine, Russia and Romania "first recorded" as the steppe and Siberia were settled; outside Europe and North
  America an item past the cap of the year is kept, as before 1600, which added 1,244: 621 in East Asia, most of
  them temples and shrines of Japan and monasteries of Tibet, 274 in Latin America, 118 in South Asia, 102 in
  Southeast Asia and 76 in the Middle East), `wd_modern_mentions.json` ('tp2m…': 2,592 first written mentions, most
  of them villages of Russia and Bohemia) and `wd_modern_ends.json` ('tp2x…': 582: the abbeys of the Josephine and French revolutionary dissolutions, the voivodeships abolished in
  the partitions of Poland, Japanese domains, abandoned forts); an archaeological site "first used" after 1600 (a
  wreck) is left out. `wd_early_events.py --modern` writes `wd_modern_events.json` ('tp2e…': 517 events on one or
  two editions: 166 battles, the Swedish Riksdag and Polish Sejm sessions named by kind, "Extraordinary Sejm of 1654
  at Warsaw", treaties, town fires, revolts, witch trials). `wd_place_events.py --modern` writes
  `wd_modern_place_events.json` ('tp2s…': 567: churches rebuilt and consecrated, fires, castles slighted, wrecks).
  `wd_marriages.py --modern` writes `wd_modern_marriages.json` ('tp2w…'), keeping only the marriages of which one
  spouse is on 8 or more editions (541 of 1,583 with a place: the rest are burghers and minor nobles of Germany,
  Sweden and the Netherlands from parish registers). `wd_people_early.py --modern` takes the people of 1600 to 1800 on
  2 or more editions whose place is outside Europe, at most 24 births and 24 deaths a year and 8 in one country, the
  best known first; but the cap of a year is the world's, and the colonists of North America filled it (2,037 of the
  first 8,120), so outside North America a person past the cap of the year is kept, the cap of the country still
  holding (3,077 more: 1,486 in Latin America, most of them born in the late 1700s, 446 in East Asia, 406 in the
  Middle East, 366 in South Asia). It writes `wd_people_modern.json` ('tp2pb…', 'tp2pd…': 6,190 births and 5,007
  deaths: daimyo
  and scholars of Edo Japan, Qing officials and princes, Mughal commanders and poets, Ottoman and Safavid figures,
  the people of the Spanish and Portuguese Americas, New France and the English colonies). `--europe` takes those
  on 8 or more editions whose place is in Europe, as the first pass does before 1600, where our births of Europe had
  fallen from 53 a year in the late 16th century to 37 to 40 in the 17th: each year is filled up to 60 births and 60
  deaths in Europe and 15 in one of today's countries, counting those our events already have, the best known first,
  and written to `wd_people_europe.json` (1,919 births and 3,554 deaths: Turenne and Montecuccoli, Theodore Beza and
  Jacobus Arminius, Pierre Mignard and Luca Giordano, Anne Hathaway and Saskia van Uylenburgh, the man in the Iron
  Mask; most of them of the 17th century, as the 18th is fuller already). 1,201 whose name our events give within a
  year are left out; a person whom the pass outside Europe also has is kept here and left out there (Sir William
  Temple died at Moor Park, not at a Surrey in British Columbia). `wd_offices.py --modern`
  takes the terms of office that start in 1600 to 1799 at a see or seat outside Europe (Europe had 7,824 of the
  9,173 with a place; Istanbul is counted with Turkey, and Russia east of the Urals as Asia) and writes
  `wd_modern_offices.json` ('tp2r…': 1,191 records, 673 civic and 518 of the church): the Ottoman governors of Egypt
  at Cairo (99), the Mayors of New York City, the Governors of Bombay, Jamaica, New France and the Philippines, the
  colonial and state governors of the English colonies, the archbishops and bishops of the Spanish and Portuguese
  Indies, Goa and Manila, the Coptic popes and the patriarchs of the Eastern churches. Seats that moved are placed
  by year (the Governors of Virginia at Jamestown, at Williamsburg from 1699 and at Richmond from 1780; the
  Governors-General of India at Calcutta from 1773; the Maronite patriarchs at Qannoubine), titles that Wikidata
  gives in a later form are put in the form of the time ("Archbishop of Singapore" -> "Bishop of Malacca",
  "Bishop of Ayacucho" -> "Bishop of Huamanga"), and offices that were then only a title or that Wikidata files
  wrongly (the Latin patriarchs of Constantinople and Antioch, a viceroyalty of the Caucasus) are left out. Wikidata
  files the khans of Bukhara and the kings of Champasak as governors; they are told as khans and kings.
- 1800 to 1900 in Asia, Africa and Latin America (31 December 2026): the passes above stop at 1800, and the event passes take
  only what is on 3 editions or more. `--century` asks for the rest there, and for what the caps of the earlier passes left
  out: `wd_people_early.py --century` writes `wd_people_century.json` ('tp2nb…', 'tp2nd…': 22,625 births and 6,211 deaths
  before 1900 of people on 2 or more editions; a person known only to a country or province is left out),
  `wd_early.py --century` writes `wd_century_built.json` ('tp2y…': 6,587 towns, churches, mosques, temples, schools, stations
  and districts, from 1 edition on; without Japan, whose 11,900 items are mostly the municipalities of the laws of 1878 and
  1889) and `wd_century_mentions.json` ('tp2z…': 38), `wd_early_events.py --century` writes `wd_century_events.json`
  ('tp2h…': 157 battles, treaties, revolts and expeditions on 1 or 2 editions). Oceania and the deaths after 1900 are fetched
  too and kept out for the site's size.
- Witchcraft accusations in Scotland, 1563 to 1736: `tools/wd_witch_trials.py` reads from Wikidata (CC0) the 3,215
  people accused of witchcraft whom the Survey of Scottish Witchcraft (Goodare, Martin, Miller and Yeoman, University
  of Edinburgh, 2003) lists, as the University put them on Wikidata in 2019: the Survey's reference (P4478), the place
  each lived (P551) and the steps of the case (P793: the witchcraft investigation and its date; capital punishment as
  the manner of death where the Survey records an execution). It groups them by the place they lived and the year
  their case began and writes `wd_witch_trials.json` ('tp2j…', under violence, like the witch trials our events
  already had): 1,392 records, 919 of one person ("Witchcraft investigation of Malye Fynnie at Blair", 1 May 1597)
  and 473 of more ("52 people accused of witchcraft at Haddington", 1591, the trials that began at North Berwick),
  with the names (up to eight), how many were women, and the 231 the Survey records as executed (it has the outcome
  of only some cases, so the text says "recorded as executed"). Left out: 79 people with no place with a point,
  17 with no date, and one already in the people files. Our events named only a handful of Scottish witch trials
  before (the Witchcraft Act of 1563, North Berwick, the hunt of 1597, Forfar).
- Lords of the domains of Edo Japan, 1600 to 1871: `tools/wd_daimyo.py` asks Wikidata (CC0) for the terms
  (P39, with a start time) of the lordships of the domains of the Edo period, each an item that is a subclass of
  kinsei daimyō (Q24887524) and heads its domain (P2389): 4,055 terms of 521 lordships. A domain's lord is no bishop,
  mayor or governor in Wikidata's classes, and the offices passes found 13 offices in East Asia from 1600 to 1800. It
  writes `wd_daimyo.json` ('tp2d…', politics): "Maeda Tsunanori becomes lord of the Kaga Domain", at the domain's
  castle or jin'ya (P159) or seat (P36), or, for 348 terms of domains with no point of their own, in the town or province
  Wikidata puts the domain in, as an approximate place; with the lord's description, the ordinal, the lord replaced
  (P1365) and the year the term ended. 3,476 records (2,512 of 1600 to 1799). A person's second term in one domain is
  told once; a lord moved to another domain has a record for each. Left out: 280 terms whose lord has no English name
  and 69 whose domain has none, 108 of domains with no place, 93 that start before 1600 or after 1871, and one that
  starts after the lord's death. Wikidata dates almost all of them to the year only (one to the day). The score is 1,
  2 for a lord on 10 Wikipedia editions or more (90) and 3 on 25 (Date Masamune, the Tokugawa lords of Kishū who
  became shoguns).
- Ottoman court offices and the Peshwas, before 1800: `tools/wd_court_offices.py` asks Wikidata (CC0) for the terms of
  the offices of an empire's court that the rulers pass (heads of state) and the offices passes (the church, the
  cities and provinces) both miss, those with more than a handful of dated terms: the grand viziers of the Ottoman
  Empire (under the general "grand vizier" item only for a subject of the Ottoman Empire), the Kapudan Pashas (grand
  admirals), the Kizlar Aghas (chief black eunuchs of the harem, from 1574) and the Peshwas of the Marathas. It writes
  `wd_court_offices.json` ('tp2o…', politics) at the seat of the court that year (the grand viziers at Söğüt, Bursa
  from 1326, Edirne from 1365 and Constantinople from 1453; the admirals at Gallipoli and at Constantinople from 1515;
  the Peshwas at Satara and at Pune from 1728): 139 records (26 grand viziers, 61 admirals and 52 chief eunuchs). A
  grand vizier dismissed and recalled has a record for each term. 173 terms our events already tell (the person named
  in an event of the year or the next or last, other than a birth or death, or in the office that year among the
  rulers: the Peshwas and most grand viziers) are left out, and so are 2 that start after the holder's death and 22
  grand viziers of other states.
- Cricket: `tools/open_cricket.py` reads Cricsheet's match files (Open Data Commons Attribution License) and
  writes `open_cricket.json` ('tp8…'): each Test and one-day international at its town with the result, and the
  Twenty20 internationals told by series and town.
- Musicians: `tools/open_musicians.py` (run with `python3 -I`) reads `artist.tar.xz`, `area.tar.xz` and
  `place.tar.xz` of the MusicBrainz export (core data only, CC0) and writes `open_musicians.json`: births
  ('tpmb…') and deaths ('tpmd…') of people and the starts of groups ('tpmg…') that have a Wikidata link, a date
  and a town we can place; everyone born before 1900, later ones by the number of relationships MusicBrainz
  records, at most 120 of each kind a year. Births and deaths we already have (by the Wikidata item) are left out.
- Premieres: `tools/open_premieres.py` (run with `python3 -I`) reads `work.tar.xz` of the same export with its
  place, event and area files and writes `open_premieres.json`: a work's first performance ('tpmw…') at the
  place, event or town MusicBrainz links it to, and where a work was composed or written ('tpmc…'; from 1950 on
  only works of a named kind other than songs). A part of a work (one aria or movement) stands for the whole work.
  At most 80 premieres and 40 other records a year, 12 and 2 of one composer.
- Albums: `tools/open_albums.py` reads `release-group.tar.xz` and the musicians tool's artist cache and writes
  `open_albums.json` ('tpma…'): first releases of albums of one artist with a Wikidata link. MusicBrainz does not
  say where an album came out, so each record is placed at the artist's town (its area, or where a group was
  formed) and says so. At most 160 a year, 8 of one town and one of an artist.
- Baseball people: `tools/open_baseball_people.py` reads the Lahman tables People, HallOfFame, AllstarFull and
  AwardsPlayers (CC BY-SA 3.0) and writes `open_baseball_people.json`: births ('tpbb…') and deaths ('tpbd…') of
  Hall of Fame members, award winners and five-season All-Stars, and each year's Hall of Fame class ('tpbh…').
- Mathematicians: `tools/open_maths.py` reads the MacTutor archive's chronological index, its birthplace map
  data and as many biography pages as have been fetched (CC BY-SA 4.0) and writes `open_maths.json`: births
  ('tp6b…') at the map's points and deaths ('tp6d…') where the place can be found. Run again as more pages
  arrive: a page adds the exact date, the death and the archive's summary.
- Artists from the Met: `tools/open_met.py` reads The Metropolitan Museum of Art's Open Access object list (CC0)
  and writes `open_met.json`: births ('tp5b…') and deaths ('tp5d…') from the makers' one-line biographies.
- Works from the Met: `tools/open_met_works.py` reads the same list and writes `open_met_works.json` ('tp5o…'):
  objects dated to one plain year with a city the town lookup can place (instruments under music, books under
  books, the rest under art); at most 40 a year, 8 of one city and 3 of one maker, highlights first.
- Artists from the Getty: `tools/open_ulan.py` reads seven result files of the Getty Vocabularies' public query
  service (Union List of Artist Names, CC0; the queries are in the tool's heading) and writes `open_ulan.json`:
  births ('tp4b…') and deaths ('tp4d…'), only where the entry's own biography line states the year.
- People from the Library of Congress: `tools/open_lc.py --extract` reduces the Name Authority File's bulk
  download (public domain, 4.6 GB) to small files; the second step writes `open_lc.json`: births ('tp3b…') and
  deaths ('tp3d…') of people with an occupation the map has a topic for, whose record cites Wikipedia or the
  Internet Movie Database, at most 100 of each kind a year. From the same file: named events ('tp3m…'), festivals,
  fairs and games of a topic, every meeting whose record cites Wikipedia (a peace conference, a church council, a
  march) and up to 40 science congresses a year; and foundings ('tp3o…') of bodies of a topic, or of any kind when
  the record cites Wikipedia or has five sources. From the Library's subject headings (`--extract-events`):
  events ('tp3e…') whose heading names the year and the town ("Centralia Massacre, Centralia, Wash., 1919"),
  filed by the word that says what happened (a battle, a strike, a fire, a trial …), when we do not have them yet.
- One person, one birth: `tools/event_patch.py` drops a birth or death that two of these files both give (the
  same name within a year), keeping the one with the fuller date.
- One thing, one record: the passes that read Wikidata's items (`wd_*.json`) and those that read the infoboxes of
  Wikipedia's articles (`people*.json`, `dump_places*.json`) were made apart, and once they were together about 5,800
  things stood in the data twice, many of them under two names (Marsigli and Marsili; the "Dargah of Zafar Khan Gazi"
  and the "Zafar Khan Ghazi Mosque and Dargah"). Since 22 December 2026 the article decides (`drop_article_twins` in
  `tools/event_patch.py`): a record of an item and one from the infobox of the item's own article that tell the same
  of it (its birth, death, start or end, or the event itself) are one, for a birth or death whatever the two years,
  for all else when they are at most a year apart. The one with the fuller date stays; of two alike it is, for
  anything but a person, the one with an end year, with topics or exactly placed, else the one of the earlier file. It
  takes over who took part in a battle and the war it belongs to. What two sources tell in the same words, for the
  same year and place, is taken out afterwards by `tools/dedupe_events.py --write`: run it after every
  `tools/event_patch.py`, which puts back what is in the files.
- What a file mends reaches the data: for a record that the data already has, `tools/event_patch.py` takes the name,
  date, place, text and rank from its file as it is now, except what a hand correction sets. Until 22 December 2026 it
  took neither names nor dates, so some 1,850 names, most of them with a better town in brackets ("WZRC goes on the
  air (New York City)", not Ridgefield Park), and the exact days of 1,556 births and deaths of mathematicians had
  stayed behind in the files. It also corrected the modern country by the recognised border and then, in the same run,
  put the file's country back: 177 events stood under the wrong one (Gibraltar under Spain, Ceuta and Melilla under
  Morocco). A record that comes in anew has its hand correction at once; until then it had it only from the next
  run on, so that a corrected twin of another record came back every other time.
- Spoiled names and impossible lives: Wikidata can be edited by anyone, and some names, towns and descriptions were
  spoiled on the day we read it (a joke, an advertisement, a string of letters), and some lives are misdated there.
  `tools/wd_names.py` holds what we found, and the passes that read Wikidata mend their records with it: 98 records
  have their right name, town or description, and 61 are left out, 59 of them births and deaths in a year that cannot
  be or is not the person's (eleven living manga artists born in AD 7 to 28; the first year of a reign given as a
  birth), each checked against the person's article or what the item itself says. Found by odd signs in the names, by
  professions too modern for the year, by lives too short or too long and by reigns outside a life; what none of these
  show may still be there. The same file puts places right by hand: 132 records whose item linked a namesake, a
  language or a continent for a place (a monk of the abbey of Montserrat stood on the Caribbean island, the bishops
  of Sagone in Corsica at a village in Samoa, Marlborough's death at the wrong Munster), found by reading every birth
  and death outside the country its description names; 33 records it could not save or another record tells are left
  out as well, among them a birth in 2814 BC; and nine bishops from before 1072 stand at Dorchester on Thames, where
  the see of Lincoln was then. And 79 events that had a name only in Czech, Polish, French or another
  language have an English one (our own translation), the old name kept in the text.
- Births and deaths known by region: Wikidata often gives a region, an island or a country as the place, and the
  passes put such a person at its middle or capital as if it were the town. `tools/wd_regions.py` marks these records
  ('mi', "placed at the centre or capital of a country or region it names"): 6,699 births, deaths and marriages, of
  which 5,585 had looked exact until 22 December 2026.
- Events at a namesake of their town: the passes that place an event by the name of its town take the town's point
  from our own events, or the first town of that name in a list, and where that point was wrong, every event of the
  town went with it: 767 of Indianapolis stood in Kentucky (a slip in the latitude of one battle), San Antonio's in
  Colombia, those of Gloucester in Massachusetts in New Jersey, Harvard and the MIT in Cambridge in England.
  `tools/place_fix.py`, which `tools/event_patch.py` calls for every record of `tools/curated/added`, puts 4,866 of
  them right by `tools/curated/place_fix.json`: where the text names the state or country of one of 112 towns that
  others share their name with (1,104); 35 groups of events at one wrong point (2,482); and 1,280 single records,
  settled by the place Wikidata gives the event's article or by hand. 25 records found at exactly 0°, 0° have no
  point. Found by listing every town that our data has at two places, by the places in Wikidata of the articles, and
  by the states and countries the texts name. Not found by it: a record at a namesake whose text names no state or
  country and whose article has no place in Wikidata, unless it stood in one of the groups; groups of fewer than
  four events were not read. The passes themselves still take a town's point as they did.
- Events at the point of a whole region: a pass that knows only the state, province, island or former country of an
  event puts it at that region's point, and for some (New York, Washington, Yugoslavia) the gazetteer's point is the
  middle of the state, far from the city the text names. `tools/curated/region_places.json` lists 1,019 such points
  and 2,752 towns, bases and stadiums inside the regions that the records name, read by eye and compared with Wikidata
  (CC0) and the outlines of Natural Earth (public domain). `tools/place_fix.py` puts a record that stands at one of
  those points at the town its text names: first one named with the region ("Hamilton, Ontario", or a town of
  `places_us.json` with its state), then one listed as known alone ("based in Sitges"), then a republic at its capital,
  marked as a region's middle. About 6,500 records of `tools/curated/added` move so (1,075 from the middle of New York
  State to New York City, 466 events of Washington, D.C. from Washington State); about 14,900 that name no town there
  are marked as standing at a region's middle ('mi') instead of looking exact. The passes whose points are their own
  are left alone unless they mark a record as near. A hand override that gives such a record a point of its own takes
  the mark away. Some 290 more records found at a namesake were put right by hand in December 2026: 143 of Perth in
  Western Australia that stood in Scotland, clubs of Paraná in Argentina that stood in Brazil, births and deaths of
  Getty's list at Norwich, Syracuse or Munich in the wrong country; the new points were held against Natural Earth,
  the Census list of towns, the Getty names or our own data.
- US events just off the shore: an event that stands in the sea or a lake just outside a state's outline takes the
  state whose shore it is (`tools/us_place.py`), not none.
- People at a namesake of their town: `tools/people_check.py` compares the births and deaths that come from the
  infoboxes of Wikipedia with the person's place of birth or death in Wikidata (CC0), and where they lie 100 km or
  more apart, with the article the infobox links. 286,211 agree with Wikidata and 6,750 more with the link; 911
  stood at a namesake and go to the town that is meant (`tools/curated/people_fix.json`): people born at Epsom in
  England stood in New Zealand, some of Laredo in Spain in Texas. 29 of the tool's finds were wrong, because the
  infobox itself links the wrong town, and are held back; some 220 more people were set right by hand. Of 5,954
  nothing is known to compare them with, and 814 more differ in a way the tool does not settle: these stay as they
  are.
- Old timeline lines at the middle of their country: `tools/country_years.py` puts a line that names no town it
  knows at the centre or the capital of the country, 7,764 of them before 1800. `tools/timeline_places.py` reads the
  line again in the revision the record cites and takes the point of the article it links where the words before the
  link say that it happened there ("at", "near", "Siege of", "captures", "founds"): the battle, abbey, castle,
  island or village; the points are those of Wikidata (CC0), or of Wikipedia for a link that leads through a
  redirect. 1,099 lines found their place so (`tools/curated/timeline_places.json`, applied by
  `tools/place_fix.py`). All of them were read: 14 were wrong and stay where they stood, 88 got a better place by
  hand (a book written in a language had been put at the language's point). The other lines before 1801 were read one
  by one in December 2026, and about 6,400 more were placed by hand from their text (`tools/curated/place_fix.json`):
  at the town, abbey, castle or battlefield they name, at the capital of the ruler or the seat of the parliament,
  council or office they tell of (then marked approximate), at the place of its title for a peerage, or, for a
  county or a coast, at its middle (marked so). Which place is meant is our own reading. The points were compared
  with Wikidata: of 1,161 places looked up it knows 947 by that name within 4 km, and 26 were moved to its point; of
  748 others (some of them places of the next item) it knows 503, and 33 were moved; the rest are battlefields, seas
  and names it writes otherwise. About 300 lines before 1800 stay at the middle of their country, because they tell
  of the whole of it (its weather, a law, a census, a custom) or of a birth or a book without a place; so do the
  lines after 1800, which have not been read but for some of the timelines of Kenya and Tanzania: 53 of these were put
  at their town, or got its name, by hand correction.
- Timelines with a span of years. "1598–1600 – The Damned Crew is at large" had been read as a line of 1598 with a
  line of 1600 in it, and stood at 1600. In December 2026 the 66,594 records from Wikipedia's 663 "Timeline of …"
  articles were compared with their lines in the articles: 410 stood at the last year of their span, and 222 at the
  first without the last. `tools/curated/line_spans.json` lists them, and `tools/line_dates.py`, which
  `tools/event_patch.py` calls for every record of `tools/curated/added`, puts them at the first year, with the last
  as their end. The same tool reads the day or the month that 296 lines had kept in their text ("15 Dec – Battle of
  Tricamarum", "17 August to 22 September – Siege of Bouillon Castle"), and takes away what others had kept of the
  span or of an unknown day ("1041: Anushtakin …", "? – The White Tower of London is completed"). Seen beside them and
  put right by hand: twelve lines of the "Timeline of Nepalese politics" that stood at the years of the Nepali
  calendar (1873 for 1816), five of years BC that stood at years AD, and some 25 with a date in an unusual form.
  `tools/city_timelines.py` and `tools/country_years.py` now read spans, years BC and the Nepalese table rightly
  (`span_of()`); the files that they had made were not made again.
- Events at one point for a whole state or sea: in December 2026 the 42,056 events that came from Wikidata were
  compared with the country, the place and the point their item gives now (CC0), and the points near a border with
  the items around them (see the country of today, above). What differed was read, and with it every event at such a
  point. 411 events of the Soviet Union stood at one point in Siberia ("One Day in the Life of Ivan Denisovich", the
  launch of Sputnik 2), 117 of Korea at one in the North, 53 of the Cape Colony in the sea, 40 of Colorado Territory
  on the plains; others at a namesake, or at the seat of an organization that met elsewhere. 981 were given a place by
  hand, 639 in `tools/curated/place_fix.json` and 342 in `tools/curated/event_overrides.json`: the town, the field
  or the sea their text or article names, else the capital, marked approximate. Which place is meant is our own
  reading. Of the 539 places Wikidata knows 449 by that name within 6 km; the others are seas, regions, battlefields
  and names it writes otherwise. Left where they stand: 74 events of the whole of the Balkans, 19 of the whole of
  Korea, and 8 of the South China Sea at Manila.
- Centuries, other calendars and ages read as years. A monastery of the 15th century was founded in AD 15, a hospital
  of 1984 opened in 1405, and many cultures began a hundred years too soon: Wikidata writes a date that it knows only
  to the century as a round year; some of its editors type the number of the century as the year; and infoboxes give
  Muslim, Iranian, Indian, Nepali and Burmese years, ages ("500 years old") and years "800BC", which the infobox pass
  read as years of our era. In December 2026 the early dates were read through for this. An event that Wikidata knows
  only by its century or millennium now stands in the middle of it, with "c." and a note ("Dated: 5th century BC"),
  where it had stood at the round year (500 BC) or, before Christ, a century too early: 379 events of the base set by
  override and 347 records of the Wikidata passes in their files, where 122 more, known to a decade BC, had come out
  one year early. 53 more of the base set keep the round year, which is the usual one (Babylonia from 1900 BC) or
  stands for a millennium, and take the note; 24 were left as they are. `century_note()` in `tools/build_events.py`
  does this now for the build and for the early passes, and `tools/wd_early.py` leaves out a year from 1 to 21 on
  fewer than 25 Wikipedia editions, which is nearly always the number of a century. Read one by one were all the exact
  years before 500 of the passes on towns and buildings, the foundings of the Muslim world to 1450, the 264 entries of
  the Research Organization Registry before 1600, and those of 5,596 infobox records before 1600 and 2,894 later ones
  whose infobox has another calendar, an age, BC or no such year: 54 of these had a wrong year. 187 events have the
  year that their article gives, or the middle of the dynasty it names; 70 are left out, 30 of them because the event
  stands at its right year already, the others mostly because their article knows no year; and 27 that were found
  beside them at a wrong place (the capture of Bari in Austria, a proconsul of Roman Africa in the Congo) stand at the
  right one. A year of another calendar falls in two of ours, so a converted one shows "c." unless the article itself
  gives the year or the day. Not looked at: registry entries after 1600 and births that the Library of Congress dates
  after 1420.
- Events at the point of a river: Wikidata gives a river one point, its source or its mouth, and an event whose only
  link was the river stood there: the Goths crossed the Danube in the Black Forest, Caesar fought on the Rhine high up
  in the Alps, and the Mongol victory on the Yangtze of 1275 was in Tibet. In December 2026 the 1,682 events at the
  points of 438 rivers and canals that have twelve Wikipedia articles or more were read one by one. Most are right, or
  belong to a town at the same point (508 at Kuala Lumpur, 184 at Maastricht); 382 were given the town, the field or
  the stretch of the river that their text names, else the nearest known place, marked approximate: 316 in
  `tools/curated/event_overrides.json` and 66 in `tools/curated/place_fix.json`. Which place is meant is our own
  reading; the coordinates were checked on Wikidata by name where it has the place. 13 bishops of Siret in Romania,
  who stood on the river Seret in Ukraine, and 54 events of the town of Fergana, which stood in the middle of its
  valley, went with them. Smaller rivers have not been looked at.
- Early events that stood on no map: 23,556 events before 1801 had no place and appeared only in the lists of their
  year: battles and treaties without a point in Wikidata, most lines of Wikipedia's year articles, births and deaths
  whose place Wikidata does not name. `tools/event_places.py` puts 9,010 of them on the map
  (`tools/curated/event_places.json`, applied by `tools/event_patch.py` and `tools/place_fix.py`). 7,504 were placed
  by hand (`tools/curated/event_places_hand.txt`): every line of the year articles before 1801 was read in December
  2026. 1,506 were placed by rules: the point or the place line in the infobox of the event's English article,
  Wikidata's own statements of place (CC0), or the link that stands after "at", "near" or "Battle of" in the line or
  in the first paragraphs. Every place the rules found was read, and the wrong ones (about a third of those from the
  first paragraphs) are among those set by hand. Which place is meant is our own reading: an act of a ruler, a senate
  or a court that names no place stands at the capital or the residence of that time, marked approximate (3,626
  events in all), and what happened in a whole region at its middle, marked so (701). The points were compared with
  Wikidata: of 1,464 of the places set by hand it knows 1,186 by that name within 4 km, and 16 of the others were
  moved; the rest were compared together with those of the item before. 14,546 events before 1801 stay without a
  place: 8,853 births and deaths, 2,897 lines of topic lists (first performances, books, discoveries), which have not
  been read, 2,098 foundings and ends of states and beginnings of reigns, and comets, eclipses, ideas and lines too
  vague to place.
- Spans of years cut in two: 139 lines of the city and country timelines began with a span ("1642–1646: …"), and the
  second year had gone into the text or the text had lost its beginning; `tools/curated/event_overrides.json` gives
  them their text back. The tools that read the timelines still cut such lines.
- Years that were none: the pass over the infoboxes took the first number of a date for the year, and some were
  something else: 304 events stood in a wrong year, nearly all of them before 1400, until 22 December 2026. 145
  stations of the metros of Tehran, Mashhad, Isfahan and Tabriz opened in "1378" to "1399", years of the Iranian
  calendar; fires in California burnt in the years 1 to 31, the days of the month; and albums were recorded in 301,
  the number of a studio in Sydney. `tools/curated/event_overrides.json` gives them their year, each with a note
  (where a station's Iranian day and ours contradict each other, the Iranian one; for a recording without a date,
  the year of its release); 35 more are left out, because another record tells the event or the article has no
  year. Read were all infobox events of the years 1 to 999, and of 1000 to 1700 those with a modern word or in Iran,
  Iraq, Afghanistan and Azerbaijan; years of other calendars that look like ours (the Vikram era, say) would not
  show. The pass itself still reads a date as it did.
- Dams: `tools/open_dams.py` reads the Global Dam Tracker (CC BY 4.0) and writes `open_dams.json` ('tp0…'): the
  completion of dams 60 m high or more (or 200 MW, or 1,000 million cubic metres); before 1900 of every dam of
  15 m; at most 25 a year.
- Power stations: `tools/open_power.py` reads the Global Power Plant Database (CC BY 4.0) and writes
  `open_power.json` ('tp7…'): the commissioning year of each large station that has a whole year in the database
  (300 MW and over to 1989, 500 MW in the 1990s, 1,000 MW since 2000, every nuclear station of 100 MW and over).
- Music from MusicBrainz: `tools/open_music.py` (run with `python3 -I`) reads the CC0 JSON data export
  (`place.tar.xz`, `event.tar.xz` of https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/, fetched with
  `tools/context/fetch_pages.py`) and writes `tools/curated/added/open_music.json`: the start of venues, concert
  halls, clubs, arenas, stadiums and studios ('tpmp…'), and festivals, award ceremonies, competitions and concerts
  ('tpme…') at the place's coordinates. At most 200 festivals and 300 concerts a year (concerts taken performer by
  performer in turn), so a year's file stays small; parts of a festival and cancelled events are left out.
- City timelines: `tools/city_timelines.py` (run with `python3 -I`) reads Wikipedia's "Timeline of <city>"
  articles (New York City, Chicago, London, …) and keeps each line whose year it tells ("1955 – The Village Voice
  newspaper begins publication", or a line under a year), with its day where given, at the city's own point (the
  point our events already give the city; a US town only with its state). Population counts, decades, "c." years
  and lines already among our events or the year-page records are left out; each record is typed from its words
  and takes the topics tools/topics.py reads in it. Output: `tools/curated/added/city_timelines.json` (ids 'tpc…').
- The Wikipedia dump: `tools/wiki_dump.py` reads chosen articles out of the English Wikipedia
  "pages-articles-multistream" dump of 1 December 2026 (https://dumps.wikimedia.org/enwiki/20261201/; the text is
  under CC BY-SA 4.0, as the dumps' legal page says). It looks the titles up in the dump's index files ("Timeline
  of …", "YEAR in …"), takes the bz2 streams that hold them out of the data files, and writes each article as plain
  HTML (headings, lists, links; with `--table-rows` each table row as a line of its cells; most templates and
the references left out) with the revision read, which is what
  a record cites (https://en.wikipedia.org/w/index.php?title=…&oldid=…). tools/city_timelines.py reads the city
  timelines it writes (only an article in a "Timelines of cities in …" category, with the city's point in that
  country), and `tools/country_years.py` the "YEAR in COUNTRY" articles ("1950 in India", "1890 in Chile"): each
  line of their lists that gives its month, outside births, deaths and office-holders, at the town it names in
  that country (our events' places, or the towns of tools/open_more.py) or else at the country's centre point
  ('mi'); a line that tells something abroad with no town is left out, and one already among our events too.
  It also reads the countries' own timelines ("Timeline of Sri Lankan history", "Timeline of Kenya": the list
  NATIONAL in the tool names each and its land): each line that begins with its year, as a city's timeline is
  read, placed the same way (the timelines of Korea, Ireland, Tibet, Catalonia and Yugoslavia only at a town).
  The timelines of a part of a country are read so too, a line with no town at the part's own point: the
  states of the United States ("Timeline of Colorado history", "Timeline of women's suffrage in Iowa") and
  the list REGIONAL (Quebec, Ontario, Kerala, Assam, Sussex, Cornwall, County Durham, Galicia, …); and the
  history of the United States by period, LGBTQ history by country and a few empires as the country's.
  And a country's year of one topic ("1985 in British television", "2003 in Japanese music", "1990 in Brazilian
  football"), its records tagged with that topic (a line of "Debuts" or "Albums released" told with its section:
  "Debuts, BBC1: Grange Hill (1978–2008)."), at most 600 a year besides the cap of the others:
  a year takes at most 1,500 of these (the articles of the year in turn, lines at a town first), so that a
  recent year's file of events stays quick to load. Output: `tools/curated/added/country_years.json` (ids
  'tpcy…', and past 30 MB `country_years_2.json`, `country_years_3.json`; 135,375 records from 11,618
  articles), and city_timelines.json
  now 49,547 records from 533 timelines (a table cell holding a whole list, "Roman Empire – * 6 CE: … * 86: …",
  read line by line; "1824 Oxley discovers …" with no dash read too; the timelines of Brussels, Surat and the
  boroughs of New York City, which no "Timelines of cities in …" category holds, by name; San Antonio, Kingston,
  Ontario, Lincoln, Nebraska and Kaliningrad at points of `tools/curated/city_points.json`, not at the towns of the same
  name elsewhere).
- Infobox places from the whole Wikipedia dump: `tools/dump_scan.py` reads every article of each of the dump's 71
  data files (fetched one at a time with `tools/context/fetch_pages.py`, scanned, then deleted) and keeps those
  whose infobox gives a date and a place (coordinates, a town, a band's origin, a record's studio), and
  `tools/dump_places.py` makes a record of each: a theatre, a stadium, a museum, a library, a station, a
  university, a school, a radio station or a club opening (or being founded, built, completed) and closing; a band formed
  in its town; an album or a song recorded at its studio's town; a town founded, settled or incorporated (an
  infobox's "established_title1 = Incorporated (city)"); and an event of one day or a few with its own infobox (a
  battle, an attack, a crash, a fire, a football final, a horse race, a tennis tournament, a Grand Prix, a NASCAR or
  IndyCar race, a wrestling or mixed martial arts card, a draft, an all-star game, an award ceremony, a film or
  theatre festival, a convention, a leadership election, a speech, a referendum or an election, a beauty pageant,
  a train or bus crash, one year's golf tournament, cycling race or marathon (the race of every year, "Riga
  Marathon", left out); one event of a multi-sport games left out),
  placed where its infobox's city, venue or stadium is a town we know (as the births below are placed), dated as the infobox dates it (a "c.",
  a decade or a century left out; a war of several years left out). Placed at the article's coordinates (or the
  town its infobox names, as our events place it, else the one town its categories name: "Sports venues in
  Kano", "Companies based in Pune"), told with the article's first sentence and the date, citing
  the revision read; topics from the kind of place (a stadium sport, a theatre stage, a cinema or a television
  station screen, a museum art or science, a library books; an award by its name, a Grammy music, a Tony stage, an Academy Award or an Emmy screen, a
  Booker or a Hugo books) and the words that say what it is. An article our
  events or the other added records already tell in that year is left out, and a year takes at most 3,000 (one
  from each place of one degree in turn, the places with the fewest of our events in that decade first), so the
  thin places fill first. Output: `tools/curated/added/dump_places.json` (ids 'tpw…'; past 30 MB
  `dump_places_2.json`, …): 399,495 records from 396,670 articles. With them the repository is over the
  1 GB that GitHub Pages publishes, so `_config.yml` leaves `tools/` out of the published site (the site reads
  nothing there; the tools and their sources stay in the repository).
- The timelines the tools keep (`data/timelines/`, a row of each event of each state and modern country, about
  180 MB) are left out of the published site too: the site reads `data/tl/`, which `tools/slim_timelines.py` writes
  from them after `tools/event_patch.py` (a timeline's rulers in office and the years it has events in, 17 MB).
- To keep the published site under that 1 GB, `tools/event_patch.py` keeps a record's source that is a revision
  of the Wikipedia article the record names (`srcn`) as "@" and the revision's id, and `js/main.js` (`srcUrl`)
  puts the link together again (`https://en.wikipedia.org/w/index.php?title=…&oldid=…`, the title quoted as
  Python's `urllib.parse.quote` quotes it): about 50 MB less for the 750,000 records read from the dump.
- Births and deaths from the whole Wikipedia dump: `tools/dump_people.py` reads every article of the dump's 71
  data files again and keeps those whose infobox gives a birth or death date and a birth or death place, and
  `tools/people_places.py` makes a birth (a death) of each, from 1500 on: dated as the infobox dates it (a "c.",
  an "or", two years or a Julian date left out), placed at the town the field names first (a town our events
  place, else one of Natural Earth's or the US census's towns; checked against the country, US state or region
  the field names after it, so "[[Heidelberg, Victoria]]" is not put in Germany and "Yingcheng County, Hubei" is
  not put at Hubei; a US town named without its state that is in two states is left out; a link that is a
  Wikipedia redirect read as the article it leads to, "[[Bombay]]" as Mumbai, "[[Breslau]]" as Wrocław, from
  `tools/curated/place_redirects.json`, which `tools/place_redirects.py` writes from the same dump's redirect
  table and page index), and told with the article's short description ("Brazilian racing driver, born in São
  Paulo."; "Indian classical musician, born in Benares (Varanasi)." where the field gives a former name). An
  article in no births or deaths category (a chemical test with its discoverer's infobox) is left out. Topics from the infobox's kind
  (a football biography sport, a musical artist music, …) and the short description's words (actor screen,
  painter art, physicist science, …). A person our events or the other added records already have a birth
  (death) for is left out, and a year takes at most 1,500 (one from each town in turn, the towns with the fewest
  of our events in that decade first, the longest articles first in a town). Births and deaths stay off on the
  map until turned on, and are in the topic views. Output: `tools/curated/added/people.json` (ids 'tpp…'; past
  30 MB `people_2.json`, …): 301,178 records from 273,367 articles. Until 22 December 2026 a death written
  `{{death-date and age|21 February 1817|1746}}` was read in the second year, that of the birth. The 2,401 deaths of
  the file that have no day and no birth of another year beside them were compared with Wikidata's, and those three
  years apart or more read in the article's first lines: 205 were wrong. 200 are corrected by hand entries and five
  had a right twin; differences of a year or two were not looked at.
- Births and deaths were dated by the first date statement Wikidata returned for the person, deprecated ones
  included. Read against the first sentence of the person's Wikipedia article (the excerpt in `data/writeups/`;
  7,907 of the 11,641 excerpts give the dates there), 153 were in the wrong year and are corrected (the data had
  Rafael Nadal born in 1892, Muhammad dead in 634, Constantine the Great born in 300, Matthew Flinders dead in
  1840, Hermann Göring dead in 1945 and Tennessee Williams born in 1914 and dead in 1985); Johannes Brahms, whose
  lead gives no date, is born in 1833 as his article's infobox has it, not 1834, and so, read from the infobox
  or the lead, are nine more a year or more off (Gustave Doré born in 1832, Carl Jacobi in 1804, Samuel Pepys in
  1633, Jeremy Bentham in 1748, Andrea del Sarto in 1486 and Eugène Ionesco on 26 November 1909, not in 1912;
  Carlo Goldoni dead in 1793, Francesco Guardi on 1 January 1793 and Andrea Palladio on 19 August 1580), and
  Edward Young, baptised on 3 July 1683, is born c. 1683, not in 1681. Rulers whose accession fell before their
  own birth or after their death in the data were checked against the same leads: Artaxias I became King of
  Armenia in 189 BC, not AD 189, and Amenhotep II was born c. 1443 BC, not in 1402 BC, after he came to the throne;
  where the lead gives no year, the date that contradicts the reign is left out (the deaths of Ramesses IV, Nadab
  and Baasha, dated before their accessions, and the birth of Deioces, dated after his), and so is "Jesus becomes
  King of Poland" in 2016. The Amurru kingdom, a Bronze Age state, was founded in AD 1380 and ended in AD 1200 in
  the data (under the Mamluks and the Ayyubids); with no years in the lead, both records are left out. Records
  dated AD whose own description or lead gives the year BC, or the other way round, are moved: Artaxias II King
  of Armenia in 30 BC, not AD 30; the Illyrian Wars 229 to 168 BC, not from AD 229; the Gojoseon–Yan War c. 323 BC,
  not AD 400 under Later Yan; Anshan taken by the Persians c. 675 BC, not AD 675 under the Umayyads; Aulus
  Cornelius Celsus dead c. AD 50, not AD 25; Choquepuquio first occupied c. AD 400, not 400 BC; the Indo-Parthian
  kingdom founded in AD 19, not 19 BC. The Battle of the Teutoburg Forest was rightly dated AD 9, but its
  description said "9 BCE". The descriptions of 14
  people whose life years were off ("Italian operatic tenor (1935–2006)") are corrected with them. Five of the 153
  were Old Style dates at the turn of a year (Jacob Bernoulli, born 27 December 1654 Old Style, is 6 January 1655
  in the Gregorian calendar): they now carry the Gregorian date, as Wikipedia does, and so do six more people of
  Old Style countries whose year was wrong; an Old Style day within the same year is kept as Wikidata gives it.
  Where the sources differ (Kim Jong Il born in 1941 or 1942, García Márquez in 1927 or 1928, Joan Crawford
  between 1904 and 1908, most people of antiquity known only within a few years) the date was kept.
  `tools/fetch_extra.py` now leaves deprecated statements out and `tools/build_events.py` takes a preferred one
  first; `tools/fetch_events.py` leaves out deprecated dates of events too (`tools/fetch_famous.py` and
  `tools/fetch_regions.py` already did). A second pass read the day and month: 91 more births and deaths whose day
  or month differs from the lead are corrected where the lead agrees with the standard biographies (Franz Kafka
  dead on 3 June 1924, not 3 July; Ian Fleming born on 28 May 1908, not 28 December; Lavrentiy Beria shot on 23
  December 1953, not on the day of his arrest); where the sources differ (Elagabalus dead on 11 or 13 March 222,
  Daniel Bernoulli dead on 17 or 27 March 1782, Prokofiev born on 23 or 27 April 1891) the date was kept, and so
  it was where the stored lead itself looked wrong (Marcello Mastroianni born on 26 September, Joseph Black dead
  on 6 November). The build also dropped the precision of a person's dates: a date that Wikidata knows only to the
  decade or the century was shown as an exact year, so that Shapur I was born in 300 and died in 272, and Imhotep
  was born in 2801 BC. `tools/build_events.py` now leaves dates known only to the century or the millennium out of
  births and deaths and shows one known to the decade as "c. 1820". In the built data, 221 births and deaths of
  antiquity dated by a round century year with no month, which the lead of the article does not confirm, are left
  out (an override with "drop"; `tools/event_patch.py` takes the record out with its write-up, timeline rows,
  search entry and counts); 17 dated by such a year, or born after their death, are moved to the year the lead or
  Wikidata's own description gives (Galen dead c. 216, Tutankhamun c. 1342 – c. 1323 BC), and 509 whose lead (in
  two cases Wikidata's description) gives the same year as approximate are now shown with "c." (Cyrus the Great
  born c. 600 BC, Confucius dead c. 479 BC).
- Rough dates before Christ. A date BC that Wikidata knows only to the decade, century or millennium came out one
  year early (Sumer, which Wikidata dates from 5500 BC, was founded in 5501 BC; the Minoan eruption of c. 1600 BC
  was dated 1601 BC), and the 159 ancient states founded or ended on such a date were shown without "c.": the
  build's test for a round century missed every year BC (fixed in `tools/build_events.py`). 285 events are moved
  to the round year (279 by their start, 6 by their end only) and shown with "c." (the Pyramid of Menkaure built
  c. 2510 BC, the Clovis culture c. 9050 to c. 8850 BC); a year of that form that is
  exact (Roman consuls of 501 BC, the end of the Macedonian Empire at Ipsus in 301 BC) is left. Two cultures that
  end at the turn of the eras (Nok, Jastorf) were moved by that rule to "c. 0 BC", a year that does not exist; they
  end c. 1 BC. The century names
  of archaeological cultures ("31st century BC") came from the same kind of date, one century too early; they are put
  right, and events known only to the century have the middle of it, by the item on centuries, calendars and ages.
- Events still to come. `tools/build_events.py` leaves out a record dated after the day it runs (an election to
  come is not history yet), but the event data had been built before it had that rule: 15 such records, the
  elections of 2027 to 2030, the 77th FIFA Congress of 2027 and a "Chinese invasion of Taiwan" dated 2030 and
  filed as a battle, were in the event blocks, out of the timeline's reach only until those years came.
  `tools/event_patch.py` now leaves out every record dated after the day it runs, as the build does; one under
  way, with an end still to come (the Green Wall of China, planted from 1978 to 2050), stays.
- Fiction. Five records were events of fiction: a battle of a Narnia novel dated by the story's own calendar to
  the year 1000, the fourth voyage of Gulliver (1710), the "perhaps" birth of Sherlock Holmes (1854) and the
  founding and end of a "Free State of Chukotka" that Wikidata itself calls fictional and non-existent. They are
  left out ("drop" overrides); real events about fiction (a novel published, a hoax country sold to investors)
  stay.
- Descriptions cut short. `tools/build_events.py` kept the first 160 characters of a Wikidata description, so
  317 longer ones stopped in the middle of a word ("… and of María Teresa de Austria, Quee"). It now cuts a long
  one at its last whole word, with an ellipsis, and tidies stray spaces and marks: a space before a comma,
  "( 1167- )", a leading underscore, a doubled full stop, non-breaking spaces (`common.short_desc`).
  `tools/event_patch.py` does the same to the built data (471 descriptions). Five that belonged to other things
  or ran on now have a line from the event's own Wikipedia article. The Siege of Suncheon (1598) carried the attack
  on the Russian embassy in Tehran in 1829, the Battle of Depułtycze unrelated text about a person, and the Mexican
  legislative election of 1961 the title of a study. The Battle of Buxar had stray marks, and a date of 6 November
  1764 for 22–23 October. The Burmese invasions of Assam ran on with an opinion. 26 names had doubled or
  non-breaking spaces, a space inside a bracket, or wiki italics marks ("capsize of the ferry ''Pearl''"); the
  build tidies names too (`common.tidy_label`), and `tools/event_patch.py` tidies them in the built data along with
  their rows in the timelines. Four foundings and endings took a Wikidata date that belongs to another period of
  the state. The Principality of Transylvania was founded in 1570, not 1111, as the title of its article
  ("Principality of Transylvania (1570–1711)") has it. Portuguese Angola dates from 1575, not 1655. The Kingdom of
  the Two Sicilies dates from 1816, not 1738. The Kingdom of Sardinia of 1324–1720 ended in 1720, not 1848 (the
  kingdom under Savoy is a record of its own).
- Pieces of wiki markup: about 1,890 events, nearly all from Wikipedia's lists and infoboxes, carried in their name or
  text what a cut or a table had left of the page's code: "| Gruffydd ap Llywelyn sacks Hereford", "in 2010 at
  {{hlist|Chamán (Guadalajara, Mexico)|Ocean (Burbank)", "(1930{{ndash", "[[Help:IPA/Marathi", "<ref name=", a
  comma before the full stop where a flag or a year had stood. `common.strip_markup` takes them out of every name
  and text (`tidy_text` calls it): a link leaves its words, a list its entries with commas between them, a note
  nothing. Inscriptions keep their double brackets, which are signs of the edition. Not mended: some 460 texts that
  lost a flag or a year inside a sentence ("the 2012 African Cup of Nations in and").
- `tools/audit.py` checks 1,402 hand-written well-known facts (who held a city in a given year; dates of
  events and reigns; successions; empire memberships; occupations; who was in office; "top five of the year
  must include" checks; and, from round 9, 134 context facts: population ranges, forms of government, ruling
  parties, religions, movements and where discoveries were made); 1,390 pass. One context failure: HYDE gives
  the French Consulate of 1801 36.2 million against a checked range of 24 to 34 million. The other 11 failures are listed in `data/audit.json`: all are map points
  where the border source is wrong, late or blank (three of them blank in every source) (see the map notes); no check was removed or
  loosened, and the six checks that were themselves corrected say so in `tools/audit/facts.txt`.
