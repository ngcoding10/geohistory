# Sources, licences and credits

GeoHistory ships only processed files under `data/`. They are rebuilt by the scripts in `tools/`
(`tools/build_all.sh`), which download the raw sources into `tools/cache/` (not committed).

## Data

### World borders by year: historical-basemaps
- **What:** 54 world snapshots, from 123,000 BC to AD 2010, with the properties NAME, SUBJECTO (ruling
  power), PARTOF and BORDERPRECISION.
- **Source:** André Ourednik and contributors, *Historical boundaries of world countries and cultural
  regions*, https://github.com/aourednik/historical-basemaps
- **Licence:** GNU General Public License v3.0. The full licence text is kept with the derived files in
  `data/borders/LICENSE.txt`.
- **Changes we made:** geometry simplified (Douglas-Peucker, 0.03 degrees) and rounded to 0.01 degrees,
  properties renamed, a polity table, rough areas, label points, largest powers and changes between
  snapshots added (`tools/build_borders.py`). Ruling-power spellings that mean the same power (for
  example "UK" and "United Kingdom") share one map colour; names are shown as the source gives them.
- **Caveat from the source:** "work in progress: verify the maps by comparison to other sources before
  using in academic work."

### US states and territories since 1783: Atlas of Historical County Boundaries
- **What:** US state and territory boundaries with start and end dates (generalised 0.01 degree file),
  1783 to 2000, and the text describing each change.
- **Source:** John H. Long et al., *Atlas of Historical County Boundaries*, Dr. William M. Scholl Center
  for American History and Culture, The Newberry Library, Chicago.
  https://publications.newberry.org/ahcb/
- **Licence:** the download page (checked 25 November 2026) says the data "is readily available to
  download to be consulted, reviewed, and reused for any lawful purpose, commercial or non-commercial,
  without licensing or permission fees to the library", and that the older Creative Commons notice inside
  some downloaded files "can be ignored".
- **Changes we made:** geometry simplified and rounded (`tools/build_us.py`). For 1763 to 1783, which
  the file does not cover, the app reuses each state's first (1783) outline for the thirteen colonies
  and marks those outlines as approximate.

### State borders, 3400 BC to 1885: Cliopatria
- **What:** polygons of about 1,600 political entities from 3400 BC to 2024, each valid for a range of years,
  with the empire a polity belongs to and its Wikipedia and Wikidata ids. GeoHistory uses the rows that
  overlap 3400 BC to 1885 (10,037 shapes).
- **Source:** Seshat Global History Databank, *Cliopatria: a geospatial database of world-wide political
  entities from 3400BCE to 2024CE*, https://github.com/Seshat-Global-History-Databank/cliopatria,
  Scientific Data (2025), https://doi.org/10.1038/s41597-025-04516-9 ; releases on Zenodo,
  https://zenodo.org/records/13363121
- **Licence:** Creative Commons Attribution 4.0 (CC BY 4.0), as stated on the Zenodo record (checked
  26 November 2026). Commercial use is allowed with attribution.
- **Changes we made:** geometry simplified (Douglas-Peucker, 0.012 degrees) and rounded to 0.001 degrees, rings stored as
  delta-encoded strings (`tools/geo.py`); one map for each year in which the list of valid rows changes;
  the aggregate rows in brackets, such as "(Spanish Empire)", are used only to name the ruling power of
  their members, and group labels such as "(Warring States China)" are not treated as a ruler; territories
  without a Cliopatria state are filled in from the nearest earlier historical-basemaps snapshot and labelled
  as such; a few names are respelled, and three rows that the source files under a wrong name for some years are renamed
  (`tools/curated/names.json`: "Assyrian Egypt", "Ptolemaic Kingdom" for 331 to 324 BC, "Western Jin" after 317);
  the member-of field is also used to group the parts of an empire (`tools/build_empires.py`) (`tools/build_clio.py`). The derived files are in `data/clio/`.
- **Caveat from the source:** "these maps reflect only one version of the territory held by past polities";
  a polity is redrawn only every few years (every few decades in antiquity), so a border change can show
  some years late or early. Errors we know of are in `tools/curated/map_notes.json`.

### State borders by date, 1886 to 2019: drawn for GeoHistory from Natural Earth and Cliopatria
- **What:** one map per year, as of 1 July, of the states and dependent territories.
- **Who held which land, from which day, and under which name and ruler:** `tools/dated_units.py`, written for GeoHistory
  from general history (independence days, the days treaties took effect or land changed hands).
- **Outlines:** the provinces and countries of Natural Earth at 1:10m (admin-1 states and provinces, and disputed areas;
  public domain) and, for borders that no longer exist, Cliopatria (CC BY 4.0, see above) and, for Czechoslovakia in the
  winter of 1938 and Romania in 1940, OpenHistoricalMap (relations 2857482 and 2693256, CC0, `tools/curated/ohm_borders.json`).
- **Changes we made:** the land is cut into 361 regions, joined into states by the table above and simplified together
  (about 0.02 degrees), so that neighbours share one edge (`tools/build_dated.py`, files in `data/dated/`).
- **Licence of the derived files:** CC BY 4.0, as they contain parts of Cliopatria.
- Until 22 December 2026 these years were drawn from CShapes 2.0 (Schvitz and others, 2022), whose licence, CC BY-NC-SA 4.0,
  does not allow commercial use. No file of it is used any more.

### Coastlines, lakes and today's countries: Natural Earth
- **What:** the 1:10m ocean polygon (drawn above the territories, so every state meets the sea along the same
  coastline), the larger 1:50m lakes, and 1:50m admin-0 countries. Simplified to about 300 m and cut into
  30-degree cells (`tools/build_sea.py`).
- **Source:** https://www.naturalearthdata.com/ (via https://github.com/nvkelso/natural-earth-vector)
- **Licence:** public domain. "Made with Natural Earth."

### Outlines of occupied areas: Cliopatria's yearly outlines and OpenHistoricalMap
- **Cliopatria** (see above, CC BY 4.0) also has, for the years of the two world wars, one outline per
  calendar year of everything a power held (German Empire 1915 to 1918, Nazi Germany 1940 to 1944, Empire of
  Japan 1938 to 1945). `tools/build_occupations.py` cuts that outline to the country concerned as the map
  draws it on 1 July (France, the Soviet Union, Russia, China) and stores the part in `data/occupations/`
  (24 parts). **Changes we made:** the cut is done along horizontal lines 0.04 degrees apart, so the part
  follows both sources to about 4 km; parts under 15,000 km² (slivers where the two sources' borders differ)
  are dropped. Cliopatria does not say which day of the year an outline stands for.
- **OpenHistoricalMap**: one dated boundary relation, Manchukuo (relation 2885965, 1932 to 1945), from
  https://www.openhistoricalmap.org/ through its Overpass API (fetched 26 November 2026). Public domain
  (CC0 1.0), the project's default for its data; the relation carries no other licence tag. Member ways are
  joined into a ring, simplified (0.015 degrees) and rounded to 0.01 degrees (`data/occupation_shapes.json`).
- **OpenHistoricalMap, states the border sources lack** (`tools/curated/ohm_patches.json`, fetched 26 November
  2026, same licence): the Malwa Sultanate (relation 2847908, drawn 1401 to 1561 where no source draws a state),
  the Dominion of Canada (relations 2831017, 2831027, 2831026, 2831033, 2831052; 1867 to 1885, as a part of the
  British Empire) and Portuguese Goa (relation 2965457, 1543 to 1763). Same processing as above; they are added to
  the Cliopatria years by `tools/build_clio.py` and their panel names the relation. Searched and not used: OHM's
  Viceroyalty of New Spain of 1697 to 1704 (it includes the Philippines and the far north, which would paint the
  Spanish colour over land Cliopatria leaves to its peoples) and Governorate General of Brazil (1549 to 1621, it
  overlaps Cliopatria's Spanish shape only in part). No OHM relation was found for the Gajapati kingdom, the Río de
  la Plata around 1700, the Germanic peoples around AD 100, the Maratha state of 1680, the Durrani empire, the
  Palmyrene empire, the kingdom of Dahomey or the Edetani.
- **Also searched** (26 November 2026, about 20 minutes) for a dataset of front lines or occupation zones:
  OpenHistoricalMap has the German civil administrations of 1941 to 1944 (Reichskommissariat Ostland and
  Ukraine, the Generalgouvernement, the military administration in Belgium and northern France), which
  Cliopatria's outlines make unnecessary, but no front line, no demarcation line in France (its "État
  français" relations cover all of France) and nothing for occupied China or for 1914 to 1918 in France.
  Zenodo and GitHub repository search gave no dataset; Wikimedia Commons map data did not answer
  (rate-limited); data.gouv.fr was not reachable from the build machine.

### Events, descriptions and links: Wikidata
- **What:** wars, battles, sieges, revolts, treaties, declarations of independence, states founded and
  dissolved, rulers taking office, documents, spaceflights, organisations, archaeological cultures, disasters, epidemics, discoveries and other notable events, with
  dates, coordinates, countries, locations, participants and English Wikipedia titles; descriptions,
  dates and capitals for linked territories.
- **Source:** Wikidata Query Service, https://query.wikidata.org/ (`tools/fetch_events.py`,
  `fetch_extra.py`, `fetch_rulers.py`, `fetch_famous.py`, `fetch_regions.py`, `fetch_places.py`,
  `tools/link_wikidata.py`; foundings, buildings, first written mentions and endings before 1600 by
  `tools/wd_early.py`, births and deaths before 1600 by `tools/wd_people_early.py`, era names of Japan, China and
  Korea by `tools/wd_eras.py`, events before 1600 on one or two Wikipedia editions by `tools/wd_early_events.py`,
  bishops, abbots and city offices before 1600 by `tools/wd_offices.py`, marriages before 1600 by
  `tools/wd_marriages.py`, coronations, fires, sieges and other significant events of places before 1600 by
  `tools/wd_place_events.py`; the same for 1600 to 1800 with `--modern`, and with it births and deaths of 1600 to
  1800 and church and city offices of 1600 to 1800 outside Europe by `tools/wd_people_early.py` and
  `tools/wd_offices.py`, and births and deaths of 1600 to 1800 in Europe by `tools/wd_people_early.py --europe`;
  the dates of the people checked by `tools/people_sanity.py`)
- **Licence:** CC0 1.0 (public domain dedication). Links in the app go to the English Wikipedia articles.

### Flags: Wikidata and Wikimedia Commons
- **What:** the flag of each state by date (Wikidata's flag image, P41, with its start and end time
  qualifiers; flag items, P163, for the adoption date of an undated image; coats of arms, P94, for former states
  without a flag), queried by `tools/build_flags.py`; and the flag images themselves from Wikimedia Commons.
  Wikidata is CC0. `tools/curated/flags.json` (written for GeoHistory, each row with a source article) replaces
  or drops Wikidata's flag where it is wrong or silent.
- **Images:** the Commons files named in `data/flags/index.json` (field `f`: file name and licence class, and
  the author for files that are not public domain), rendered to PNG (from the original SVG with headless
  Chromium where Commons served it, else Wikimedia's own 330-pixel rendering), scaled down and framed for the
  badges (`data/flags/s*.png`) and the panel (`data/flags/b/*.png`). The panel links every flag to its
  Commons page and names its licence and author.
- **Licences, by class** (from each file's Commons page, `LicenseShortName`): of the 492 flag images, 433 public
  domain, 55 CC BY-SA, 3 "Attribution", 1 OGL Oman; of the 202 emblems shown in panels, 74 public domain, 110
  CC BY-SA, 16 CC BY, 2 "Attribution". Most national flags are public domain (works of governments, or too
  simple for copyright); many historical reconstructions on Commons are the drawer's own work under CC BY-SA:
  those keep that licence, with the author named in the panel and in `data/flags/index.json`. Not cleared for
  reuse outside this site beyond what each licence allows. Flags are shown as historical facts; a flag shown is
  not an endorsement (the swastika flag of 1935 to 1945 is shown for Germany as its national flag of the time).
- **Fill colours:** today's flags (Wikidata P41 of each country with an ISO 3166 code, P297), from the same
  images; the colours are measured, not copied.
- **Today's flags of the other countries:** `tools/curated/now_flags.json` names, for the 56 countries and
  territories that no power's fill comes from (Togo, New Zealand, Afghanistan, Vanuatu, Samoa, the island
  territories...), the Commons file of today's flag (the one Commons calls "Flag of ..."; for Afghanistan,
  Wikidata's preferred flag image, P41, used from 15 August 2021, https://www.wikidata.org/wiki/Q889), with its
  licence and author as the file's Commons page gives them: 52 public domain, 3 CC0, and the flag of the Turkish
  Republic of Northern Cyprus, a public-domain design drawn under CC BY-SA 4.0 by Wikimedia Commons contributors
  (see the file history). The images are the flag of the time in `data/flags/b/` where that is the same file (7),
  else the Commons SVG rendered 240 pixels wide with headless Chromium (`tools/rasterize_flags.cjs`) into
  `tools/curated/now_flags/`; `tools/make_now_flags.cjs` scales them into `data/flags/now.png`.

### Curated American Revolution events
- `tools/supplement_events.json`: 76 events from 1763 to 1789, written for GeoHistory and checked against
  the Wikipedia article linked from each entry. They add day, approximate place and colony where
  Wikidata lacks them. Same licence as the app code.

### Wikipedia lists of antiquity (text under CC BY-SA 4.0)
- English Wikipedia's "List of ancient Olympic victors" (`tools/ancient_olympics.py`: the Games of each Olympiad,
  776 BC to AD 385) and "List of Roman consuls" (`tools/roman_consuls.py`: the consuls of each year, 509 BC to
  AD 541), fetched as REST HTML with `tools/context/fetch_pages.py`. The names, events and cities in these records
  come from the lists' tables, © Wikipedia contributors,
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); every record names its article, whose history
  lists the authors, and is marked unverified.

### Wikipedia year articles (text under CC BY-SA 4.0)
- The "Events" sections of English Wikipedia's year articles ("1776", "44 BC") are read by
  `tools/fetch_yearpages.py` (the plain wikitext endpoint, one page every 1.5 seconds, resumable) and turned
  into events by `tools/build_yearpages.py`.
- **Text that is copied:** the first sentence of a bullet, with wiki markup, links and references removed
  and long sentences cut for list labels. This text is © Wikipedia contributors and licensed
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/); the authors are listed in the history of
  the year article, which every such event links to ("Text from Wikipedia's article for this year"). The
  sentences in `data/events/*.json` (fields `d` and `l` of events marked `wx`) and in `data/timelines/`
  stay under CC BY-SA 4.0: anyone reusing them must credit Wikipedia and keep that licence.
- **Verified entries:** a bullet becomes a verified event only when one of its first three linked articles
  is dated to that year (within one) on Wikidata; the event is named by that article.
- **Unverified entries:** other bullets are kept only when the cleaned text is a complete sentence and is
  not about sport or entertainment (`tools/build_yearpages.py`). They are tagged "unverified" in the app
  and ranked below everything else. Their place on the map is the first linked article with coordinates.
- Event types for both kinds come from keyword rules (`tools/classify.py`).
- **"YEAR in" topic articles from the dump:** "YEAR in music", "YEAR in film", "YEAR in literature", "YEAR in
  baseball", "YEAR in aviation" and like articles (`tools/topic_years.py`), read from the same dump; each record
  links the revision it was read from (CC BY-SA 4.0).
- **City timelines and "YEAR in COUNTRY" articles:** the dated lines of English Wikipedia's "Timeline of
  <city>" articles (`tools/city_timelines.py`), "YEAR in COUNTRY" articles (also of one topic: "1985 in British
  television"), and the countries' own "Timeline of …" articles (`tools/country_years.py`), read
  from the article pages or from the
  [Wikipedia dump of 1 December 2026](https://dumps.wikimedia.org/enwiki/20261201/) (`tools/wiki_dump.py`;
  the dumps' [legal page](https://dumps.wikimedia.org/legal.html) gives the CC BY-SA 4.0 licence). Each such
  record links the revision of the article it was read from; its text stays under CC BY-SA 4.0.
- **Infoboxes of articles on places, buildings, groups and events:** the dates English Wikipedia's infoboxes give
  for when a theatre, stadium, museum, station, university or club opened or closed, a band was formed, a record
  was made, a town was founded, or a battle, attack or accident happened, at the article's coordinates, with the
  article's first sentence (`tools/dump_scan.py`, `tools/dump_places.py`), read from the same
  [dump of 1 December 2026](https://dumps.wikimedia.org/enwiki/20261201/). Each record links the revision it was
  read from; its text stays under CC BY-SA 4.0.
- **Births and deaths of people with Wikipedia articles:** the birth and death dates and places their articles'
  infoboxes give, with each article's short description (`tools/dump_people.py`, `tools/people_places.py`), from
  the same dump. Each record links the revision it was read from; its text stays under CC BY-SA 4.0.

### Curated files (written for GeoHistory, `tools/curated/`)
Written from general knowledge, conservatively, and checked by `tools/build_curated.py` and
`tools/build_changes.py` against the Wikidata item of the article each entry names. The app tags them
"curated", or "curated, unverified" when Wikidata has no matching date.
- `events/*.json`: 498 events in 19 files: 17 periods from the fall of the Roman Republic to the fall of the
  USSR, early history of thinly recorded regions and Central Asia, and three well-known events that have no
  date on Wikidata; 445 match Wikidata by year (approximate entries within 50 years). `decades.json`: one
  summary per decade from 1500 (53; 50 fully verified). `polities.json`: 264 short descriptions of
  historical states (259 with every year verified; 227 have a name that is on the maps).
- `rulers.json`: 321 ruler terms in 41 lists for major states whose rulers Wikidata does not file under the
  state on the map (Qin, Han, Sui, Tang, Song, Yuan, Ming and Qing emperors, Rashidun and Umayyad caliphs,
  Tokugawa shoguns, Qajar shahs, Achaemenid kings, Mongol great khans, the first Capetian kings, the kings and
  emperors of the Holy Roman Empire, the Ilkhans, the khans of the Golden Horde, the Durrani shahs, the main
  Parthian kings, the Maratha Chhatrapatis, and the party leaders of the Soviet Union, Poland and East
  Germany, labelled as such). `tools/build_rulers.py` compares both years of each term with the offices and
  the year of death on the Wikidata item of the linked article: 291 are confirmed and tagged "curated", 30 are
  tagged "curated, unverified".
  `ruler_map.json`: which Wikidata jurisdictions and offices belong to which territories on the map (content
  comes from Wikidata). `names.json`: display names and aliases of territories. `map_notes.json`: 30 notes on
  known errors of the border sources, shown in the territory panel. `headlines.json`: the defining event of
  24 famous years, used only for ranking.
- `famous_include.json`: titles of well-known Wikidata items that the class filters miss (content comes
  from Wikidata). `aliases.json`: extra search names for 11 events.
- `territory_changes.json`: 81 dated border changes before 1886 (70 match). `event_overrides.json`: 394 hand
  corrections to single Wikidata events (dates, names, places), each with a source and a note shown in the
  app. `centuries.json`: a short "state of the world" per century (narrative, unverified).
  Plus `tools/supplement_events.json` (American Revolution, hand-checked against the linked articles).

### Empires, occupations, before and after (written for GeoHistory, checked against Wikidata)
- `tools/curated/empires.json`: the sovereign powers and 106 dated memberships (dominions, vassals, personal
  unions, and parts that no source draws), each with the Wikipedia article that supports it. Further memberships
  are read from Cliopatria's member-of field and from the rulers in `tools/dated_units.py`. `tools/build_empires.py` marks a
  membership verified when the Wikidata item of the part names an item of the empire as its country (P17), as
  what it is part of (P361), as its administrative parent (P131), owner (P127) or jurisdiction (P1001).
- `tools/curated/occupations.json`: 51 dated occupations and wartime annexations of whole countries (17 with
  both years confirmed by Wikidata; the rest re-tint an outline of the map, Manchukuo is OpenHistoricalMap's),
  and three "areas" that give 24 occupied parts of countries from Cliopatria (see above). The dates are the
  commonly cited ones from the Wikipedia article in each row, and a row is verified when the Wikidata item of
  that article has the same start and end years.
- `data/succession.json` ("Before" and "After"): Wikidata's replaces / replaced by and follows / followed by
  statements (CC0), and a comparison of the yearly maps (`tools/build_succession.py`).
- `tools/curated/underlay.json` now also lists regions borrowed from one sketch map for the years another lacks
  them, each with the article that documents the years; `tools/curated/underlay_auto.json` is generated from
  Wikidata dates (`tools/build_underlay_spans.py`).

### Open datasets (records in `tools/curated/added/`, each event's panel names its dataset and licence)
- **International football results** by Mart Jürisoo: men's from 1872
  (https://raw.githubusercontent.com/martj42/international_results/master/results.csv, CC0 1.0) and women's
  (https://raw.githubusercontent.com/martj42/womens-international-results/master/results.csv, the Unlicense, public domain);
  `tools/open_football.py`.
- **USGS Earthquake Catalog** (https://earthquake.usgs.gov/fdsnws/event/1/, U.S. Geological Survey, public
  domain): earthquakes of magnitude 6.5 and over from 1900; `tools/open_data.py`.
- **GCAT**, Jonathan McDowell's General Catalog of Artificial Space Objects
  (https://planet4589.org/space/gcat/index.html, CC BY 4.0): orbital launch attempts and their sites;
  `tools/open_data.py`.
- **Nobel Prize API** (https://api.nobelprize.org/2.1/laureates, CC0): prizes and the laureates' affiliations;
  `tools/open_data.py`.
- **Research Organization Registry (ROR)** data dump v2.17
  (https://zenodo.org/records/25205091, CC0; "Location data in ROR comes from GeoNames and is licensed under a
  Creative Commons Attribution 4.0 license"): the years universities, institutes, hospitals, libraries, museums
  and other organisations were established, at their towns; `tools/open_ror.py`. Also the towns of the
  institutions of OpenAlex's papers.
- **OpenAlex** works API (https://api.openalex.org/works; "Our complete dataset is free under the CC0 license",
  https://github.com/ourresearch/openalex-docs): the most-cited papers and books of each year, overall and for
  each of 135 countries, with their authors' institutions; `tools/open_openalex.py`.
- **UCDP Georeferenced Event Dataset (GED) Global, version 26.1**, Uppsala Conflict Data Program, Uppsala
  University (https://ucdp.uu.se/downloads/ged/ged261-csv.zip, CC BY 4.0). Cited as the programme asks: Davies,
  Shawn, Therése Pettersson and Magnus Öberg (2026), "Organized violence 1989–2025, and violent political
  protests", Journal of Peace Research, https://doi.org/10.1093/jopres/xjag046; Sundberg, Ralph and Erik Melander
  (2013), "Introducing the UCDP Georeferenced Event Dataset", Journal of Peace Research 50(4). Events with a best
  estimate of 25 deaths or more at a known town; `tools/open_ucdp.py`.
- **New York Philharmonic Performance History**, New York Philharmonic Shelby White & Leon Levy Digital Archives
  (https://raw.githubusercontent.com/nyphilarchive/PerformanceHistory/master/Programs/json/complete.json, CC0):
  the orchestra's concerts outside New York City; `tools/open_nyphil.py`.
- **roman-amphitheaters**, Sebastian Heath
  (https://raw.githubusercontent.com/roman-amphitheaters/roman-amphitheaters/main/roman-amphitheaters.geojson,
  public domain under the Unlicense): the amphitheatres it gives a year of building; `tools/open_amph.py`.
- **London West End Theatres**, Aled Williams, 2026 (https://doi.org/10.5281/zenodo.19913511, CC BY 4.0): the
  years the theatres opened; `tools/open_venues.py`.
- **Lahman Baseball Database**, copyright 1996-2025 SABR, via donation from Sean Lahman
  (https://sabr.org/lahman-database/; Creative Commons Attribution-ShareAlike 3.0 Unported), read from the
  tables of the R package Lahman 14.0 (https://raw.githubusercontent.com/cdalzell/Lahman/master/data/): club
  seasons 1871-2025 and World Series and League Championship Series (`tools/open_baseball.py`); births and deaths
  of Hall of Fame members, award winners and All-Stars, and the Hall of Fame's yearly classes
  (`tools/open_baseball_people.py`). The Negro leagues' tables are not used.
- **Film Locations in San Francisco**, San Francisco Film Commission, DataSF
  (https://data.sfgov.org/resource/yitu-d5am.csv, Open Data Commons Public Domain Dedication and License):
  films and series shot in the city; `tools/open_film.py`.
- **football.csv** league files (https://footballcsv.github.io/, public domain) and the **openfootball** club
  list (https://raw.githubusercontent.com/openfootball/clubs/master/, public domain): club seasons in the
  English, German and Spanish leagues; `tools/open_clubs.py`.
- **Five Millennium Catalog of Solar Eclipses** (https://eclipse.gsfc.nasa.gov/SEcat5/SEcatalog.html): total,
  annular and hybrid solar eclipses whose point of greatest eclipse is on land; `tools/open_eclipse.py`.
  Eclipse Predictions by Fred Espenak (NASA's GSFC).
- **HURDAT2** best-track database of the U.S. National Hurricane Center
  (https://www.nhc.noaa.gov/data/hurdat/, public domain): landfalls of hurricanes and tropical storms from
  1851; `tools/open_hurricanes.py`.
- **NCEI/WDS Global Historical Hazards databases**, NOAA National Centers for Environmental Information
  (https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/, U.S. Government work, public domain): National
  Geophysical Data Center / World Data Service (NGDC/WDS): NCEI/WDS Global Significant Earthquake Database
  (doi:10.7289/V5TD9V7K), NCEI/WDS Global Historical Tsunami Database (doi:10.7289/V5PN93H7) and NCEI/WDS Global
  Significant Volcanic Eruptions Database (doi:10.7289/V5JW8BSH), NOAA National Centers for Environmental
  Information: earthquakes from 2150 BC, tsunamis and volcanic eruptions from 4360 BC; `tools/open_ncei.py`.
- **EPICA**, European PreInstrumental earthquake CAtalogue, version 1.1: Rovida A., Antonucci A. (2021),
  Istituto Nazionale di Geofisica e Vulcanologia (INGV), https://doi.org/10.13127/epica.1.1 (Creative Commons
  Attribution 4.0); described in Rovida A., Antonucci A., Locati M. (2022), Earth System Science Data 14,
  5213-5231, https://doi.org/10.5194/essd-14-5213-2022: damaging European earthquakes of 1000 to 1899;
  `tools/epica_quakes.py`.
- **CFTI5Med**, Catalogue of Strong Earthquakes in Italy (461 BC-1997) and Mediterranean Area (760 BC-1500):
  Guidoboni E., Ferrari G., Mariotti D., Comastri A., Tarabusi G., Sgattoni G., Valensise G. (2018), Istituto
  Nazionale di Geofisica e Vulcanologia (INGV), https://doi.org/10.6092/ingv.it-cfti5; its table of epicentres as
  deposited at PANGAEA, https://doi.org/10.1594/PANGAEA.896750 (Creative Commons Attribution 4.0); described in
  Guidoboni E. and others (2019), Scientific Data 6, 80, https://doi.org/10.1038/s41597-019-0091-9: earthquakes
  before 1000 and those of 1000 to 1500 in North Africa and the Near East; `tools/cfti_quakes.py`.
- **Epigraphic Database Heidelberg (EDH)**, https://edh.ub.uni-heidelberg.de: the inscriptions table of its open
  data (https://edh.ub.uni-heidelberg.de/data/download, edh_data_text.csv, read on 21 December 2026), under
  Creative Commons Attribution-ShareAlike 4.0 (https://creativecommons.org/licenses/by-sa/4.0/): Latin and Greek
  inscriptions of the Roman Empire dated to a year; `tools/edh_inscriptions.py`. The records made from it
  (`edh_inscriptions.json`) stay under CC BY-SA 4.0: each quotes the start of EDH's edited text and links the
  inscription's page there.
- **Survey of Scottish Witchcraft**: Julian Goodare, Lauren Martin, Joyce Miller and Louise Yeoman, The Survey of
  Scottish Witchcraft, http://www.shca.ed.ac.uk/witches/ (archived January 2003; now https://witches.hca.ed.ac.uk/),
  University of Edinburgh; its accused as the University of Edinburgh put them on Wikidata (CC0) in 2019 for its map
  of Scotland's accused witches (https://witches.is.ed.ac.uk/): witchcraft accusations in Scotland, 1563-1736;
  `tools/wd_witch_trials.py`.
- **REACHES Chinese Historical Climate Database**: Pao K. Wang, Kuan-Hui Elaine Lin and others, "Construction of the
  REACHES climate database based on historical documents of China", Scientific Data 5, 180288 (2018),
  doi:10.1038/sdata.2018.288; the database at NOAA's World Data Service for Paleoclimatology,
  https://www.ncei.noaa.gov/access/paleo-search/study/23410 (noaa-reaches-vol234.xlsx, read on 21 December 2026;
  "Users may access and download these data free of charge; please cite the original references"), coded from Zhang
  De'er (ed.), A Compendium of Chinese Meteorological Records of the Last 3,000 Years (2004; 2nd ed. 2013): famines,
  epidemics, locusts, great floods and droughts in China, 1368-1911; `tools/reaches_china.py`, with today's county
  names in English from Wikidata (CC0).
- **Spring and Autumn Annals (Chunqiu, 春秋經)**, the text on Chinese Wikisource,
  https://zh.wikisource.org/wiki/春秋經 (public domain; read on 21 December 2026): events of 722-481 BC in the
  chronicle's own entries, with English labels made by `tools/chunqiu.py` from their formulas and names in pinyin
  by pypinyin (https://github.com/mozillazg/python-pinyin, MIT License).
- **Shiji (史記) of Sima Qian, the year tables** (卷十四 十二諸侯年表 and 卷十五 六國年表), Wikisource's punctuated edition,
  https://zh.wikisource.org/wiki/史記_(維基文庫點校本)/卷014 and https://zh.wikisource.org/wiki/史記_(維基文庫點校本)/卷015
  (public domain; read on 21 December 2026): first years of rulers and events of 841-207 BC, with English labels made
  by `tools/shiji_tables.py` from the formulas of the cells or translated by hand, names in pinyin by pypinyin.
- **Samguk sagi (三國史記) of Kim Busik, the annals and the year tables** (本紀 卷三–二十八, 年表 卷二十九–三十一), the text
  on Chinese Wikisource, https://zh.wikisource.org/wiki/三國史記 (public domain; read on 21 December 2026; 卷二十八 from
  the proofread pages of the scan of the Oksan Seowon print, https://zh.wikisource.org/wiki/Page:三國史記(玉山書院本)_卷第二十八.pdf/1):
  events of AD 300-935 in Korea, with English labels made by `tools/samguk_sagi.py` from the formulas of the entries
  or translated by hand, Chinese places in pinyin by pypinyin.
- **Goryeo-sa (高麗史), the annals, the biographies of U and Chang and the treatise of the Five Elements** (世家 卷一–四十六,
  列傳 卷一百三十三–一百三十七, 五行志 卷五十三–五十五), the text on Chinese Wikisource, https://zh.wikisource.org/wiki/高麗史 (public domain;
  read on 21 December 2026): events and disasters of 918-1392 in Korea, with English labels made by
  `tools/goryeosa.py` and `tools/goryeosa_ohaeng.py` from the formulas of the sentences or translated by hand.
- **The National Histories of Japan (六國史): Shoku Nihongi, Nihon Kōki, Shoku Nihon Kōki, Nihon Montoku Tennō Jitsuroku
  and Nihon Sandai Jitsuroku**, the texts on Chinese Wikisource, https://zh.wikisource.org/wiki/六國史 (public domain;
  read on 21 December 2026): disasters, epidemics and some events of 697-887 in Japan, with English labels made by
  `tools/rikkokushi.py` from the formulas of the entries or translated by hand.
- **The Veritable Records of the Joseon Dynasty (朝鮮王朝實錄)**, the records of Taejo to Jeongjo on Chinese Wikisource,
  https://zh.wikisource.org/wiki/朝鮮王朝實錄 (public domain; read on 21 December 2026): disasters of 1392-1800 in Korea,
  with English labels made by `tools/joseon_sillok.py` from the formulas of the entries; the seats of the former
  counties of Joseon and the places of today's cities, counties and townships of Korea from Wikidata (CC0).
- **The Song History (宋史), the treatise of the Five Elements and the treatise of geography** (五行志 卷六十一–六十七,
  地理志 卷八十五–九十), the punctuated text on Chinese Wikisource, https://zh.wikisource.org/wiki/宋史_(維基文庫點校本) (public
  domain; read on 21 December 2026): disasters of 960-1279 in China, with English labels made by
  `tools/songshi_wuxing.py` from the formulas of the sentences, and the counties of each prefecture from the treatise
  of geography; the places of today's provinces, prefectures, cities, counties and districts of China, with their
  names in English, from Wikidata (CC0).
- **The New Tang History (新唐書), the treatise of the Five Elements and the treatise of geography** (五行志
  卷三十四–三十六, 地理志 卷三十七–四十三上), the punctuated text on Chinese Wikisource,
  https://zh.wikisource.org/wiki/新唐書_(維基文庫點校本) (public domain; read on 21 December 2026): disasters of 618-907 in
  China, with English labels made by `tools/xintangshu_wuxing.py` as for the Song History, and the prefectures,
  commanderies and counties of the treatise of geography, put at the Song History's seats or at today's units of
  China from Wikidata (CC0).
- **The Yuan History (元史), the treatise of the Five Elements and the treatise of geography** (五行志 卷五十–五十一,
  地理志 卷五十八–六十三), the punctuated text on Chinese Wikisource,
  https://zh.wikisource.org/wiki/元史_(維基文庫點校本) (public domain; read on 21 December 2026): disasters of 1260-1368
  in China, with English labels made by `tools/yuanshi_wuxing.py` as for the Song History, and the routes,
  prefectures and counties of the treatise of geography, put at the Song History's seats or at today's units of
  China from Wikidata (CC0).
- **The Book of Jin (晉書), the treatise of the Five Elements and the treatise of geography** (五行志 卷二十七–二十九,
  地理志 卷十四–十五), the punctuated text on Chinese Wikisource,
  https://zh.wikisource.org/wiki/晉書_(維基文庫點校本) (public domain; read on 21 December 2026): disasters of 220-420
  in China, with English labels made by `tools/jinshu_wuxing.py` as for the Song History, and the commanderies and
  counties of the treatise of geography, put at seats set by hand or at today's units of China from Wikidata (CC0).
- **The Book of the Later Han (後漢書), the treatise of the Five Elements and the treatise of the commanderies** (五行志
  志十三–十七, 郡國志 志十九–二十三, Wikisource's 卷103–107 and 卷109–113), the punctuated text on Chinese Wikisource,
  https://zh.wikisource.org/wiki/後漢書_(維基文庫點校本) (public domain; read on 21 and 22 December 2026): disasters of 25-220
  in China, with English labels made by `tools/houhanshu_wuxing.py` as for the Song History, and the commanderies and
  counties of the treatise of the commanderies, put at seats set by hand or at today's units of China from Wikidata
  (CC0).
- **The Book of Han (漢書), the treatise of the Five Elements and the treatise of geography** (五行志 卷二十七, 地理志 卷二十八), the
  punctuated text on Chinese Wikisource, https://zh.wikisource.org/wiki/漢書_(維基文庫點校本) (public domain; read on 22
  December 2026): disasters of 206 BC-AD 23 in China, with English labels made by `tools/hanshu_wuxing.py` as for the
  Song History, and the commanderies and kingdoms of the treatise of geography, put at seats set by hand or at today's
  units of China from Wikidata (CC0).
- **The Book of Wei (魏書), the treatise of omens and the treatise of geography** (靈徵志 卷一百一十二上, 地形志
  卷一百六上中下), the punctuated text on Chinese Wikisource, https://zh.wikisource.org/wiki/魏書_(維基文庫點校本) (public
  domain; read on 22 December 2026): disasters of 409-549 in north China, with English labels made by
  `tools/weishu_lingzheng.py` as for the Song History, and the provinces, garrisons, commanderies and counties it
  names, put at seats set by hand.
- **The Book of Song (宋書), the treatise of the Five Elements** (五行志 卷三十至三十四), the punctuated text on Chinese
  Wikisource, https://zh.wikisource.org/wiki/宋書_(維基文庫點校本) (public domain; read on 22 December 2026; Wikisource
  marks these volumes as not yet proofread): disasters of 420-479 in south China, with English labels made by
  `tools/songshu_wuxing.py` as for the Song History, put at seats set by hand.
- **The Book of Southern Qi (南齊書) and the Book of Sui (隋書), the treatises of the Five Elements** (五行志, 南齊書 卷十九, 隋書
  卷二十二、二十三), the punctuated texts on Chinese Wikisource, https://zh.wikisource.org/wiki/南齊書_(維基文庫點校本) and
  https://zh.wikisource.org/wiki/隋書_(維基文庫點校本) (public domain; read on 22 December 2026; Wikisource marks the Book of
  Sui's volumes as not yet proofread): disasters of 480-617 in China under the Southern Qi, the Liang, the Chen, the
  Eastern Wei, the Northern Qi, the Northern Zhou and the Sui, with English labels made by `tools/qi_sui_wuxing.py` as
  for the Song History, put at seats set by hand.
- **The History of Jin (金史), the treatise of the Five Elements** (五行志 卷二十三), the punctuated text on Chinese
  Wikisource, https://zh.wikisource.org/wiki/金史_(維基文庫點校本) (public domain; read on 22 December 2026; Wikisource does
  not mark it as proofread): disasters of 1124-1233 in north China under the Jin, with English labels made by
  `tools/jinshi_wuxing.py` as for the Song History, put at seats set by hand from today's units of China on Wikidata
  (CC0).
- **The Old History of the Five Dynasties (舊五代史), the treatise of the Five Elements** (五行志 卷一百四十一), the punctuated
  text on Chinese Wikisource, https://zh.wikisource.org/wiki/舊五代史_(維基文庫點校本) (public domain; read on 22 December 2026;
  Wikisource marks it as half proofread): disasters of 910-958 in China, read by hand into `tools/wudai_wuxing.py`,
  with English labels as for the Song History, put at seats set by hand from today's units of China on Wikidata (CC0);
  its annals (卷四十二, 卷七十八) and gazetteer (卷一百五十) were read to check two readings and a seat.
- **The Complete Annals of Đại Việt (大越史記全書)**, the basic annals (本紀, volumes 1-19 as Wikisource numbers them) and
  the continued annals (續編, volumes 1-5), the text on Chinese Wikisource, https://zh.wikisource.org/wiki/大越史記全書
  (public domain; read on 22 December 2026; Wikisource marks it as half proofread): disasters of 978-1785 in Vietnam,
  with English labels made by `tools/toanthu_viet.py`, put at the court of the time or at seats set by hand from
  today's units of Vietnam on Wikidata (CC0).
- **The Kyūyō (球陽記事)**, the chronicle of the Ryukyu kingdom (compiled from 1743, kept up to 1876), volumes 1-24, the
  text on Chinese Wikisource, https://zh.wikisource.org/wiki/球陽記事 (public domain; read on 22 December 2026): 244
  events of the Ryukyu Islands, Fuzhou and Amami of 1259-1874, chosen and labelled in English by hand in
  `tools/kyuyo.py`; places from Wikidata (CC0) or set by hand.
- **The Đại Nam thực lục (大南寔錄)**, the veritable records of the Nguyễn: the early annals (大南寔錄前編, volumes 1-12,
  compiled in 1844) and the principal annals of the first reign (大南寔錄正編第一紀, volumes 1-60, compiled in 1848), the text
  on Chinese Wikisource, https://zh.wikisource.org/wiki/大南寔錄 (public domain; read on 22 December 2026): 267 events of
  central and southern Vietnam, Cambodia, Siam and Luzon of 1558-1820, chosen and labelled in English by hand in
  `tools/dainam_thucluc.py`; places set by hand.
- **The Annals of Ulster**, otherwise Annála Senait, edited with a translation and notes by William M. Hennessy
  (volume 1, 431-1056, Dublin 1887) and B. Mac Carthy (volume 2, 1057-1378, 1893; volume 3, 1379-1541, 1895), printed
  for Her Majesty's Stationery Office (public domain), as scanned and read by the Internet Archive,
  https://archive.org/details/annalauladhannal01royauoft, https://archive.org/details/annalauladhannal02magu and
  https://archive.org/details/annalauladhannal03royauoft (read on 22 December 2026): 1,932 events of Ireland, western
  Scotland and Man of 458-1541, quoted from the translation, chosen and labelled by hand in `tools/ulster.py`; places
  set by hand and checked on Wikidata (CC0).
- **Royal chronicles of Ethiopia and two Portuguese eyewitnesses** (public domain), as scanned by the Internet Archive
  (read on 22 December 2026): the short chronicle of the kings, translated into French by René Basset, "Études sur
  l'histoire d'Éthiopie", Journal asiatique, 7th series, volume 18 (1881), pp. 93-183 and 285-389,
  https://archive.org/details/in.ernet.dli.2015.317244 (compared with https://archive.org/details/in.gov.ignca.26211);
  the chronicle of Fasilides, translated into French by Jules Perruchon, "Le règne de Fasiladas", Revue sémitique 6
  (1898), pp. 84-92, https://archive.org/details/in.ernet.dli.2015.533701; James Bruce, Travels to Discover the Source
  of the Nile, 2nd edition, volume 4 (Edinburgh 1804), https://archive.org/details/b22012254_0004; H. Weld Blundell,
  The Royal Chronicle of Abyssinia, 1769-1840 (Cambridge 1922),
  https://archive.org/details/royalchronicleof00welduoft; Francisco Álvares, Narrative of the Portuguese Embassy to
  Abyssinia during the Years 1520-1527, translated by Lord Stanley of Alderley (Hakluyt Society, London 1881),
  https://archive.org/details/narrativeofportu00alvarich; and R. S. Whiteway, The Portuguese Expedition to Abyssinia
  in 1541-1543 as Narrated by Castanhoso (Hakluyt Society, London 1902),
  https://archive.org/details/portugueseexpedi00whitrich: 344 events of Ethiopia and Eritrea of 1413-1840 (four of
  them in Portugal, Egypt, Sudan and France), chosen, put into English where they were not, and labelled by hand in
  `tools/ethiopia.py`; places set by hand and checked on Wikidata (CC0).
- **Tarikh es-Sudan** (public domain): Abderrahman ben Abdallah ben Imran ben 'Amir es-Sa'di, Tarikh es-Soudan,
  translated from the Arabic into French by O. Houdas (Publications de l'École des langues orientales vivantes, 4th
  series, volume XIII, Paris 1900), as scanned by the Internet Archive (read on 22 December 2026),
  https://archive.org/details/tarikhessoudanpa00sadauoft: 223 events of 1010-1656 in Songhay, Mali, Morocco and their
  neighbours, chosen, put into English and labelled by hand in `tools/timbuktu.py`; places set by hand and checked on
  Wikidata (CC0).
- **Annals of Chimalpahin** (public domain): Annales de Domingo Francisco de San Anton Muñon Chimalpahin
  Quauhtlehuanitzin, sixième et septième relations (1258-1612), published and translated from the Nahuatl into French
  by Rémi Siméon (Bibliothèque linguistique américaine, volume XII, Paris 1889), as scanned by the Internet Archive
  (read on 22 December 2026), https://archive.org/details/bibliothquelin12adamuoft: 199 events of 1261-1612 in Chalco,
  Mexico and their neighbours, chosen, put into English and labelled by hand in `tools/mexico.py`; places set by hand
  and checked on Wikidata (CC0).
- **Annals of the Cakchiquels** (public domain): D. G. Brinton, The Annals of the Cakchiquels: the original text, with
  a translation, notes and introduction (Library of Aboriginal American Literature, number VI, Philadelphia 1885), as
  scanned by the Internet Archive (read on 22 December 2026), https://archive.org/details/annalsofcakchiqu00darich: 95
  events of about 1450-1560 in Guatemala and Honduras, chosen and labelled by hand in `tools/cakchiquels.py`; places
  set by hand and checked on Wikidata (CC0).
- **The Chronicle of Novgorod** (public domain): The Chronicle of Novgorod 1016-1471, translated from the Russian by
  Robert Michell and Nevill Forbes, with an introduction by C. Raymond Beazley and an account of the text by A. A.
  Shakhmatov (Camden Third Series, volume XXV, London 1914), as scanned by the Internet Archive (read on 22 December
  2026), https://archive.org/details/chronicleofnovgo00michrich: 313 events of 1015-1471 in Novgorod, Pskov and their
  neighbours, chosen and labelled by hand in `tools/novgorod.py`; places set by hand and checked on Wikidata (CC0).
- **Annals of Siam and Burma** (public domain): O. Frankfurter, Events in Ayuddhya from Chulasakaraj 686-966 (Journal
  of the Siam Society 6, 1909), https://archive.org/details/in.ernet.dli.2015.530664; Nai Thien, Burmese Invasions of
  Siam, translated from the Hmannan Yazawin Dawgyi (the same journal 5, 1908),
  https://archive.org/details/in.ernet.dli.2015.530662, and Intercourse between Burma and Siam as recorded in Hmannan
  Yazawindawgyi (8, 1911), https://archive.org/details/in.ernet.dli.2015.530665; all as scanned by the Internet
  Archive (read on 22 December 2026): 230 events of 1324-1754 in Siam, Burma, Laos and Cambodia, chosen and labelled
  by hand in `tools/siam.py`; places set by hand and checked on Wikidata (CC0).
- **Crawfurd's chronological table** (public domain): John Crawfurd, History of the Indian Archipelago, volume 2
  (Edinburgh 1820), pages 481-561, as scanned by the Internet Archive (read on 22 and 23 December 2026),
  https://archive.org/details/b29350839_0002: 174 events of 1304-1785 in Indonesia, Malaysia, Brunei and the southern
  Philippines, chosen and labelled by hand in `tools/curated/annals/indonesia.txt` (read by `tools/annals.py`);
  places set by hand and checked on Wikidata (CC0).
- **Battell and Ravenstein on Kongo and Angola** (public domain): The Strange Adventures of Andrew Battell of Leigh,
  in Angola and the adjoining regions, edited, with notes and a concise history of Kongo and Angola, by E. G.
  Ravenstein (Hakluyt Society, second series, VI, London 1901), as scanned by the Internet Archive (read on 22 and 23
  December 2026), https://archive.org/details/strangeadventure00battrich: 169 events of 1482-1764, chosen and
  labelled by hand in `tools/curated/annals/kongo.txt` (read by `tools/annals.py`); places set by hand and checked on
  Wikidata (CC0).
- **Voyages in the Pacific** (public domain), as scanned by the Internet Archive (read on 23 December 2026): James
  Burney, A Chronological History of the Voyages and Discoveries in the South Sea or Pacific Ocean, 5 volumes (London
  1803-1817), https://archive.org/details/chronologicalhis001burn, chronologicalhis02burn, chronologicalhis03burn,
  chronologicalhis04burn and chronologicalhis05burn; Lord Amherst of Hackney and Basil Thomson, The Discovery of the
  Solomon Islands by Alvaro de Mendaña in 1568, 2 volumes (Hakluyt Society, 1901),
  https://archive.org/details/discoverysolomo01thomgoog and discoverysolomo00thomgoog; Sir Clements Markham, The
  Voyages of Pedro Fernandez de Quiros, 1595 to 1606, volume 1 (Hakluyt Society, 1904),
  https://archive.org/details/b31359395_0001; J. A. J. de Villiers, The East and West Indian Mirror (Hakluyt Society,
  1906), https://archive.org/details/eastwestindianmi00spiluoft; B. G. Corney, The Voyage of Captain Don Felipe
  González to Easter Island in 1770-1 (Hakluyt Society, 1908), https://archive.org/details/voyagecaptaindo00unkngoog,
  and The Quest and Occupation of Tahiti by Emissaries of Spain, volumes 1 and 2 (Hakluyt Society, 1913-1915),
  https://archive.org/details/the-quest-and-occupation-of-tahiti-volume-1 and
  the-quest-and-occupation-of-tahiti-volume-2: 632 events of 1526-1777, chosen and labelled by hand in
  `tools/curated/annals/pacific.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata (CC0).
- **The great voyages of 1764 to 1780** (public domain): Captain Cook's Journal during his First Voyage round the
  World, edited by W. J. L. Wharton (London, 1893), https://archive.org/details/captaincooksjour08106gut; James
  Cook, A Voyage towards the South Pole and round the World (2 volumes, London, 1777),
  https://archive.org/details/avoyagetowardsth15777gut and avoyagetowardsth15869gut; Robert Kerr, A General History
  and Collection of Voyages and Travels, volumes 12, 13, 15, 16 and 17 (Edinburgh, 1814-1816), with the voyages of
  Byron, Wallis and Carteret, an abstract of Bougainville's and Cook's last voyage by Cook and James King,
  https://archive.org/details/ageneralhistorya14423gut, ageneralhistorya14464gut, ageneralhistorya14611gut,
  ageneralhistorya16471gut and ageneralhistorya15425gut; transcribed by Project Gutenberg, copies kept by the
  Internet Archive (read on 23 December 2026): 788 events of 1648-1780, chosen and labelled by hand in
  `tools/curated/annals/voyages.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata (CC0).
- **The first voyages to Africa, Arabia and India** (public domain): Robert Kerr, A General History and Collection of
  Voyages and Travels, volumes 2 and 6 (Edinburgh, 1811 and 1812), with the travels of Ambrogio Contarini and Alvise
  Cadamosto, extracts from Fernão Lopes de Castanheda, Manuel de Faria e Sousa's Portuguese Asia, the diary of a
  Venetian officer in the Ottoman fleet and the log of João de Castro,
  https://archive.org/details/ageneralhistorya10803gut and ageneralhistorya13225gut; A Journal of the First Voyage of
  Vasco da Gama, 1497-1499, translated by E. G. Ravenstein (Hakluyt Society, 1898),
  https://archive.org/details/ajournalofthefir46440gut; transcribed by Project Gutenberg, copies kept by the Internet
  Archive (read on 23 December 2026): 637 events of 1419-1617, chosen and labelled by hand in
  `tools/curated/annals/kerr.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata (CC0).
- **The Portuguese in West Africa** (public domain): Gomes Eanes de Azurara (Zurara), The Chronicle of the Discovery
  and Conquest of Guinea, translated by Charles Raymond Beazley and Edgar Prestage (Hakluyt Society, 2 volumes,
  London, 1896 and 1899), https://archive.org/details/thechronicleofth35738gut and thechronicleofth35764gut;
  transcribed by Project Gutenberg, copies kept by the Internet Archive (read on 23 December 2026): 192 events, 160 of
  them from the chronicle (1415-1453) and 32 from the editors' introduction and notes (1291-1721), chosen and labelled
  by hand in `tools/curated/annals/azurara.txt` (read by `tools/annals.py`); places set by hand and checked on
  Wikidata (CC0).
- **Travellers to Africa, Arabia and the East** (public domain): Robert Kerr, A General History and Collection of
  Voyages and Travels, volumes 7, 8 and 9 (Edinburgh, 1812 and 1813), with Ludovico di Varthema, Cesare Federici,
  Ralph Fitch, Jan Huygen van Linschoten, the English voyages to Guinea and the first voyages of the English East
  India Company, after Hakluyt, Purchas and Astley, https://archive.org/details/ageneralhistorya13287gut,
  ageneralhistorya13366gut and ageneralhistorya13055gut; transcribed by Project Gutenberg, copies kept by the
  Internet Archive (read on 23 December 2026): 1,366 events of 1502-1712, chosen and labelled by hand in
  `tools/curated/annals/kerr79.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata (CC0).
- **The Guianas** (public domain): James Rodway and Thomas Watt, Chronological History of the Discovery and Settlement
  of Guiana, 1493-1668 (Georgetown, 1888), as scanned by the Internet Archive (read on 23 December 2026),
  https://archive.org/details/chronologicalhi00wattgoog: 148 events of 1530-1668, chosen and labelled by hand in
  `tools/curated/annals/guianas.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata (CC0).
- **The West Indies** (public domain): Captain Thomas Southey, Chronological History of the West Indies (3 volumes,
  London: Longman, 1827), as scanned by the Internet Archive (read on 23 December 2026),
  https://archive.org/details/chronologicalhis01soutuoft, https://archive.org/details/chronologicalhis02sout,
  https://archive.org/details/chronologicalhis02soutuoft and https://archive.org/details/chronologicalhis03soutuoft:
  393 events of 1610-1800, chosen and labelled by hand in `tools/curated/annals/west_indies.txt` (read by
  `tools/annals.py`), 73 of them retold in our own words; places set by hand and checked on Wikidata (CC0).
- **The River Plate** (public domain): The Conquest of the River Plate (1535-1555), I. Voyage of Ulrich Schmidt to the
  Rivers La Plata and Paraguai, II. The Commentaries of Alvar Nuñez Cabeza de Vaca, translated with notes and an
  introduction by Luis L. Dominguez (London: Hakluyt Society, 1891), transcribed by Project Gutenberg, copy kept by
  the Internet Archive: https://archive.org/details/theconquestofthe48058gut (read on 24 December 2026): 211 events of
  1535-1554, chosen and labelled by hand in `tools/curated/annals/riverplate.txt` (read by `tools/annals.py`); places
  set by hand and checked on Wikidata (CC0).
- **Oman, Zanzibar and the Gulf** (public domain): History of the Imâms and Seyyids of 'Omân, by Salîl-ibn-Razîk, from
  A.D. 661-1856, translated from the Arabic and edited, with notes, appendices and an introduction, by George Percy
  Badger (London: Hakluyt Society, 1871), https://archive.org/details/historyofimmss44ibnr; S. B. Miles, The Countries
  and Tribes of the Persian Gulf, 2 volumes (London: Harrison and Sons, 1919),
  https://archive.org/details/countriestribeso01mileuoft and https://archive.org/details/countriestribeso02mileuoft;
  scans of the Internet Archive (read on 24 December 2026): 730 events of 630-1857, chosen and labelled by hand in
  `tools/curated/annals/oman.txt` (read by `tools/annals.py`); some dates corrected after J. G. Lorimer, Gazetteer of
  the Persian Gulf, 'Omān, and Central Arabia, volume 1 (Calcutta, 1915),
  https://archive.org/details/in.ernet.dli.2015.206962, and Selections from the Records of the Bombay Government, New
  Series, no. XXIV (Bombay, 1856), https://archive.org/details/india.history.resource.70440; places set by hand and
  checked on Wikidata (CC0).
- **The Gulf coast** (public domain): Selections from the Records of the Bombay Government, New Series, no. XXIV:
  Historical and other Information, connected with the Province of Oman, Muskat, Bahrein, and other Places in the
  Persian Gulf, compiled and edited by R. Hughes Thomas (Bombay, 1856), scans of the Internet Archive:
  https://archive.org/details/india.history.resource.70440 and https://archive.org/details/in.ernet.dli.2015.35765
  (read in December 2026): 382 events of 1500-1853, chosen and labelled by hand in `tools/curated/annals/gulf.txt`
  (read by `tools/annals.py`); places set by hand.
- **Regions and their towns**: `tools/curated/region_places.json`, compared with Wikidata (CC0) and the Natural Earth
  1:10m states and provinces (public domain), https://www.naturalearthdata.com/.
- **Pilgrims and travellers to the East** (public domain): Early Travels in Palestine, edited by Thomas Wright
  (London, 1848), with the travels of Arculf, Willibald, Bernard, Sæwulf, Sigurd, Bertrandon de la Brocquière and
  Henry Maundrell, https://archive.org/details/earlytravelsinpa40131gut; Robert Kerr, A General History and Collection
  of Voyages and Travels, volume 1 (Edinburgh, 1811), with Odoric of Pordenone, Pegolotti, the embassy of Shah Rukh,
  Pietro Querini and Giosafat Barbaro, https://archive.org/details/ageneralhistorya10600gut; The Bondage and Travels
  of Johann Schiltberger, a Native of Bavaria, in Europe, Asia, and Africa, 1396-1427, translated by J. Buchan Telfer
  with notes by P. Bruun (London: Hakluyt Society, 1879), https://archive.org/details/thebondageandtra52569gut;
  transcribed by Project Gutenberg, copies kept by the Internet Archive (read on 24 December 2026): 525 events of
  680-1699, chosen and labelled by hand in `tools/curated/annals/pilgrims.txt` (read by `tools/annals.py`); places set
  by hand and checked on Wikidata (CC0).
- **Travellers through Asia** (public domain): A Record of Buddhistic Kingdoms, being an account by the Chinese monk
  Fâ-Hien of his travels in India and Ceylon, translated by James Legge (Oxford, 1886),
  https://archive.org/details/arecordofbuddhis02124gut; Robert Kerr, A General History and Collection of Voyages and
  Travels, volume 1 (Edinburgh, 1811), with the Arab accounts after Eusebius Renaudot, John of Plano Carpini and
  William of Rubruck after Richard Hakluyt, https://archive.org/details/ageneralhistorya10600gut; The Itinerary of
  Benjamin of Tudela, translated by Marcus Nathan Adler (London, 1907),
  https://archive.org/details/theitineraryofbe14981gut; The Book of Ser Marco Polo the Venetian, translated by Henry
  Yule, third edition revised by Henri Cordier (2 volumes, London, 1903),
  https://archive.org/details/thetravelsofmarc10636gut and thetravelsofmarc12410gut; transcribed by Project Gutenberg,
  copies kept by the Internet Archive (read on 24 December 2026): 808 events of 350-1307, chosen and labelled by hand
  in `tools/curated/annals/travellers.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata
  (CC0).
- **Babur's memoirs** (public domain): The Bābur-nāma in English (Memoirs of Bābur), translated from the original
  Turki text by Annette Susannah Beveridge (London, 1922), https://archive.org/details/thebburnmainengl44608gut;
  transcribed by Project Gutenberg, copy kept by the Internet Archive (read on 23 and 24 December 2026): 570 events of
  1429-1646, 515 of them from the memoirs and 55 from the translator's notes and appendices, chosen and labelled by
  hand in `tools/curated/annals/babur.txt` (read by `tools/annals.py`); places set by hand and checked on Wikidata
  (CC0).
- **India** (public domain): James Burgess, The Chronology of Modern India for Four Hundred Years from the Close of
  the Fifteenth Century, A.D. 1494-1894 (Edinburgh: John Grant, 1913), as scanned by the Internet Archive (read on 23
  December 2026), https://archive.org/details/chronologyofmode00burguoft: 1,909 events of 1492-1800, corrected and
  labelled by hand in `tools/curated/india_chronology.txt` (read by `tools/india_chronology.py`); places from Wikidata
  (CC0) or set by hand and checked there.
- **Unicode Han Database (Unihan)**, https://www.unicode.org/Public/UCD/latest/ucd/Unihan.zip, Copyright © 1991-2026
  Unicode, Inc., under the Unicode License V3 (https://www.unicode.org/license.txt): the Korean readings (kHangul) of
  the characters, from which `tools/korean_rr.py` romanizes the Korean names of the Samguk sagi, the Goryeo-sa and the
  Veritable Records of the Joseon Dynasty; and the Mandarin readings (kMandarin) and traditional forms
  (kTraditionalVariant), from which `tools/songshi_wuxing.py` gives the names of the Song History in pinyin (and
  `tools/hanshu_wuxing.py`, `tools/houhanshu_wuxing.py`, `tools/jinshu_wuxing.py`, `tools/xintangshu_wuxing.py` and
  `tools/yuanshi_wuxing.py` those of the Book of Han, the Book of the Later Han, the Book of Jin, the New Tang History
  and the Yuan History) and reads the volumes of its treatise (and of the Book of the Later Han's) that Wikisource
  gives in simplified characters; `tools/weishu_lingzheng.py`, `tools/songshu_wuxing.py`, `tools/qi_sui_wuxing.py`,
  `tools/jinshi_wuxing.py` and `tools/wudai_wuxing.py` read the Book of Wei, the Book of Song, the Book of Southern
  Qi, the Book of Sui, the History of Jin and the Old History of the Five Dynasties through the same traditional forms
  (恒 as 恆).
- **Cricsheet** match files (https://cricsheet.org/downloads/, Open Data Commons Attribution License 1.0):
  Test matches, one-day internationals and Twenty20 internationals; `tools/open_cricket.py`.
- **MacTutor History of Mathematics Archive**, J. J. O'Connor and E. F. Robertson, University of St Andrews
  (https://mathshistory.st-andrews.ac.uk/, text under Creative Commons Attribution-ShareAlike 4.0): births and
  deaths of mathematicians, with the archive's one-sentence summaries quoted; `tools/open_maths.py`.
- **The Metropolitan Museum of Art Open Access** (https://github.com/metmuseum/openaccess, CC0): births and
  deaths of artists, from the one-line biographies of the makers of the Museum's objects; `tools/open_met.py`.
  Works dated to one year, at the city the Museum's record gives; `tools/open_met_works.py`.
- **Getty Union List of Artist Names** (https://data.getty.edu/vocabularies/docs/, CC0): births and deaths of
  artists and architects, with the entry's own line quoted; `tools/open_ulan.py`. Contains information from the
  Union List of Artist Names (ULAN), which is made available under CC0, consulted December 2026.
- **Library of Congress Name Authority File** (https://id.loc.gov/download/, public domain): births and deaths
  of actors, film and theatre people, writers, musicians, artists, scientists and athletes; named meetings and
  foundings; and, from the **Library of Congress Subject Headings** (same page, public domain), dated events with
  their town; `tools/open_lc.py`.
- **Global Dam Tracker** (Alice Tianbo Zhang and Vincent Xinyi Gu, Scientific Data 10, 111 (2023),
  https://zenodo.org/records/7616852, CC BY 4.0): the completion years of large dams; `tools/open_dams.py`.
- **Global Power Plant Database** (World Resources Institute and partners,
  https://github.com/wri/global-power-plant-database, CC BY 4.0): the commissioning years of large power
  stations; `tools/open_power.py`.
- **MusicBrainz** JSON data export (https://data.metabrainz.org/pub/musicbrainz/data/json-dumps/, CC0): venues,
  festivals and concerts (`tools/open_music.py`); births and deaths of musicians and the starts of groups
  (`tools/open_musicians.py`); first performances of works and where they were composed (`tools/open_premieres.py`);
  first releases of albums, placed at the artist's town (`tools/open_albums.py`). Only the core data is read.
- **U.S. Geographic Names Information System** (U.S. Geological Survey, public domain), populated places and
  their history notes, as https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2023/2023-06-27/ has them: town foundings
  and incorporations; `tools/open_more.py`.
- **United States Historical City Populations, 1790-2010**: U.S. Census Bureau and Erik Steiner, Spatial History
  Project, Center for Spatial and Textual Analysis, Stanford University
  (https://github.com/cestastanford/historical-us-city-populations, "public domain"); `tools/open_more.py`.
- **Mapping Museums** database of UK museums (Birkbeck, University of London; Creative Commons BY): data
  downloaded from the Mapping Museums website at www.mappingmuseums.org, accessed on 2022-11-22, as
  https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/data/2022/2022-11-22/museums.csv has it; `tools/open_more.py`.
- **Tate collection metadata** (https://github.com/tategallery/collection, CC0): artists' births and deaths.
  **The Museum of Modern Art exhibition index 1929-1989**
  (https://github.com/MuseumofModernArt/exhibitions, CC0); `tools/open_more.py`.
- From the **TidyTuesday** repository (https://github.com/rfordatascience/tidytuesday, CC0): SIPRI's list of
  nuclear explosions 1945-1998 (`tools/open_data.py`), the Meteoritical Society's meteorite landings as NASA
  publishes them, the tornado records of NOAA's Storm Prediction Center 1950-2022, and a table of world's
  fairs taken from Wikipedia's list of world expositions (CC BY-SA 4.0) (`tools/open_more.py`).
- **Biraben's inventory of plague outbreaks**, 1347 to 1900: Jean-Noël Biraben, *Les hommes et la peste en
  France et dans les pays européens et méditerranéens* (1975 to 1976), as digitised by Büntgen et al., *Digitizing
  historical plague*, Clinical Infectious Diseases (2012), data by Ulf Büntgen and Christian Ginzler on EnviDat
  (doi:10.16904/envidat.181, Open Database License with the Database Contents License), and as repaired by
  Tristan Hotham, *The Plague Years* (Zenodo, 2026, https://doi.org/10.5281/zenodo.24136717, data tables under the
  Open Database License 1.0): one record per outbreak episode in each town; `tools/biraben_plague.py`. Contains
  information from the Digitizing historical plague database, which is made available under the Open Database
  License (https://opendatacommons.org/licenses/odbl/1-0/). The records we derived from it
  (`tools/curated/added/biraben_plague.json`, ids 'tpbp…' in `data/events/`) are shared under the same licence.
- **Natural Earth** populated places (public domain) give the points of towns the datasets only name
  (`tools/places_ne.py`).

### Population grids: HYDE 3.2.1
- **What:** gridded population counts (5 arc-minutes) for 4000 BC to 2017 (`popc` grids of the baseline
  scenario, 54 time steps). GeoHistory sums them over the map's own outlines for every state and year
  (`tools/context/build_population.py`), interpolating between time steps at a constant growth rate.
- **Source:** Klein Goldewijk, K., Beusen, A., Doelman, J. and Stehfest, E. (2017), *Anthropogenic land use
  estimates for the Holocene – HYDE 3.2*, Earth System Science Data 9, 927–953; data: DANS Data Station
  Archaeology, https://doi.org/10.17026/DANS-25G-GEZ3
- **Licence:** the repository lists CC0 1.0; the release notes say CC BY 3.0. Credited here either way.
  The newer HYDE 3.3 (Utrecht University, CC BY 4.0) sits behind a bot challenge and was not used.
- **Caveat:** a model estimate. Before 1800 it can differ from published estimates by tens of percent
  (HYDE puts China at 97 million in 1600 where Maddison has 160 million); the app shows every figure it has
  and the range between them, and never one number as exact.

### Population series: Maddison Project Database 2023
- **What:** population by country (in today's borders) from AD 1. Used only where a state on the map holds
  nearly the same people as one of today's countries (HYDE totals within 15%).
- **Source:** Bolt, J. and van Zanden, J. L. (2024), *Maddison style estimates of the evolution of the world
  economy: A new 2023 update*, Journal of Economic Surveys; https://doi.org/10.34894/INZBF2
- **Licence:** Creative Commons Attribution 4.0 (CC BY 4.0).

### State facts: Wikidata
- Forms of government (P122), official religion (P3075), religion (P140), population (P1082 with point in
  time), political parties (P31 political party, P17 country, inception and dissolution), party membership of
  heads of state and government (P102 with dates), movements (social, political, religious, cultural and
  artistic movements with P17 or P495 and a start date), discoveries and inventions (P575, P61, P189, P495,
  P27, P937). CC0.

### Curated context (written for GeoHistory, AI-written and labelled so in the app)
- `tools/curated/context/regimes.json` (which Wikidata item stands for a territory in which years),
  `government.json`, `religion.json`, `parties.json`, `population.json`, `movements.json`,
  `discoveries.json`: written from general knowledge; every entry names the English Wikipedia article it
  follows and is checked against Wikidata where Wikidata has the fact (`verified`).

### Guides and comments on the era pages (written for GeoHistory, AI-written and said so on the pages)
- `tools/curated/guides/*.md` (each lists its sources) and `tools/curated/era_notes/*.md`. Their maps are pictures of the
  site's own map, so the credits of the borders above apply; each picture names them.

### Event write-ups
- **Wikipedia excerpts:** the lead (and for the 33,000 most notable events, the opening of the background
  and aftermath sections) of each event's English Wikipedia article, quoted unchanged with a link and the
  revision, from Wikimedia's CirrusSearch dump of 22 November 2026
  (https://dumps.wikimedia.org/other/cirrus_search_index/). Licence: CC BY-SA 4.0; the excerpts are shared
  under the same licence.
- **Written write-ups** (`tools/curated/writeups/t1/`): written for GeoHistory from at least two sources each
  and labelled AI-written in the app. Every source is listed with a link: Wikipedia (CC BY-SA 4.0, summarised
  with attribution), and for facts only (cited, linked, never copied): HISTORY.com (A&E Television
  Networks), The National Archives (UK), Historic Environment Scotland, Historic UK, the Avalon Project
  (Yale Law School), the Internet History Sourcebooks (Fordham University), LacusCurtius (University of
  Chicago; public-domain Loeb translations), the Dictionary of National Biography 1885-1900 on Wikisource
  (public domain).
- Not used because they refuse automated requests from the build's network (HTTP 403): Encyclopaedia
  Britannica, the Oxford Dictionary of National Biography, the Imperial War Museums, the British Museum,
  Royal Museums Greenwich, Smithsonian Magazine, World History Encyclopedia.

## Software and fonts
- **MapLibre GL JS** 5.23.0, BSD 3-Clause licence, `vendor/maplibre/LICENSE.txt`. https://maplibre.org/
- **Noto Sans** (Regular, Italic) glyphs for the small map numbers and marks, SIL Open Font License 1.1, `fonts/LICENSE-OFL.txt`.
  https://notofonts.github.io/
- **Alegreya** and **Alegreya SC** by Juan Pablo del Peral (Huerta Tipográfica), SIL Open Font License 1.1,
  `fonts/LICENSE-Alegreya-OFL.txt`; files from the `@fontsource/alegreya` and `@fontsource/alegreya-sc` packages.
  Used for the interface headings (`fonts/web/`). https://github.com/huertatipografica/Alegreya
- **Inter** by Rasmus Andersson and The Inter Project Authors, SIL Open Font License 1.1,
  `fonts/LICENSE-Inter-OFL.txt`; files from the `@fontsource/inter` package (`fonts/web/` for the interface,
  `fonts/src/` for the map). Drawn into MapLibre's glyph format by `tools/make_glyphs.cjs` for the map labels:
  "Atlas Sans Bold" (states, empires and their parts), "Atlas Sans Italic" (peoples, regions) and "Atlas Sans
  Light Italic" (seas). https://github.com/rsms/inter
- **fuzzy.js**, the shared typo-tolerant search from `ngcoding10/backend-combination`, copied unchanged.

## Not used, and why
- **Wikipedia article summaries**: the API is heavily rate-limited from the build machine. Only single
  sentences from year articles are used (see above); the app links to Wikipedia for everything else.

## Non-commercial licences
No source with a non-commercial licence is used for the maps, the events or the texts. If one is ever added, **clear it with its authors or
replace it before the site shows ads.** The licences that ask for something in return are Cliopatria (CC BY 4.0) and HYDE (credit), Wikipedia
(CC BY-SA 4.0: credit and the same licence for the sentences) and historical-basemaps (GPL-3.0: its licence travels with `data/borders/`).
