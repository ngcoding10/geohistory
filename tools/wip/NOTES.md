# Unfinished work on this branch (24 December 2026)

Early history (mainly before 1600) and corrections of misplaced or misdated events. This folder can go once the
work below is done. Nothing in it is read by the site or by a tool.

## 25 December 2026: merged and built

Steps 1 to 4 below were done on branch claude/friendly-davinci-sn3wrs and released: 291 rows of the lists below went
into `one` (all of "Settled by the articles", the namesakes inside the USA up to Peoria, R5 (a)-(c) except FilmFair,
Payam-e-Mojahed, Daily Mail and General Trust, Komarpur, FlyQuest, Maconaquah and NY Dynamo, whose points could not be
checked here); points held against places_ne/places_us/places_tgn or our own data, not Wikidata. The region rule is in
`mend()` as `in_region()`; "Kingdom of England / English" was taken out of the table. What stays open below: the unread
US namesakes, the hand rows of region_places.json, and the faults in others' data.

## Where the branch stands

- Live on main: my batches up to build 46 (pull request 3, 23 December).
- Finished on this branch, not live: builds 47 to 56. The last complete build is commit 0ca1f0647 (1,584,386 events,
  browser check 297 of 297).
- 4095bcdd2 adds, without a data build: the Gulf coast 1500-1853 (382 events), about 1,700 rows for wrong town points,
  the rules for the country of today, and the US state of events just off a shore.
- The commit that adds this file merges main 51f873dd5 (Spanish site, new infobox records). **data/ is main's data here:
  none of builds 47 to 56 is in it until the build below is run.** The merged tree has not been built or browser-tested.

## To finish

Shortest way to put the finished batches live: go straight to step 4.

1. Mend the wrong places listed below: rows for `one` in tools/curated/place_fix.json
   (`[id, lon, lat, country, name, flag]`; flag 0 exact, 1 nearest place, 2 centre of a region). `put_fix.py ROWS.json`
   puts them in as text; never write that file out as a whole, it has one row a line. The points below are from memory:
   check them with `pts.py` (asks Wikidata) or take US towns from tools/curated/places_us.json.
2. The rule for events at a region's middle, in `mend()` of tools/place_fix.py (section "Centres of regions").
   Its table, tools/curated/region_places.json, is written (1,019 points, 2,753 towns); no tool reads it yet and the
   rows added by hand are not checked.
3. README and CREDITS: the Gulf coast, the town points, the countries of today, the shore rule, new counts. The Sources
   page has the Gulf coast in both languages; its Spanish is my own and no Spanish speaker has read it.
4. The build, in this order (dedupe must follow every event_patch):

       python3 tools/event_patch.py             # 11 to 15 minutes, up to 7.6 GB of memory
       python3 tools/dedupe_events.py --write
       python3 tools/slim_timelines.py
       python3 tools/topics.py
       python3 tools/build_version.py
       NODE_PATH=$(npm root -g) node tools/e2e.cjs   # 40 to 60 minutes, 297 checks

   The first log should say "the state whose shore they stand off" for about 6,000 events of the USA. Main's last
   rebuild dropped 22,171 infobox ids, so some of my corrections may have lost their event: not checked.

The four scripts here have the paths of my container in them. `recs.py` and `pk.py` list added records by place name.

## Wrong places found, not mended

### Settled by the articles today (newer than the longer list below)

- To Clifton, New York: NY Dynamo. To Cambridge, England: Harlequin. To Falls Church, Virginia: Naval Enlisted Reserve
  Association (the article's own coordinates, in London, are wrong). To New York City: Bell Records. To Batavia,
  Illinois: Procrastinate! Music Traitors. To Norwich, Connecticut: Sentry Siren. To London: Osborne & Little, Young.
  To Valencia, California: Slumber Party Girls. To Upton, Massachusetts: Upton Tea Imports. To Monmouth County, New
  Jersey: New Jersey Meteors. To Cornwall, Vermont: Vermont Frost Heaves. To Perth, Scotland: death of Robin Gloag.
- To Luby near Cheb (Czech Republic), not Erlangen: Framus.
- Right as they stand: Alpin Thomson and Syd Hynes (Perth, Australia), Richard Quinn (Hamilton, Ontario).
- Still open: FilmFair, Payam-e-Mojahed, Daily Mail and General Trust (no place in the infobox), Komarpur station
  (the article's own coordinates lie in Bangladesh), FlyQuest (the infobox looks spoiled), Rahimafrooz.

### Namesakes inside the USA (read up to "Philadelphia"; the rest is in unread_us_namesakes.txt)

- Amherst NY to Massachusetts: Massachusetts Agricultural Experiment Station 1882. Brookfield MA to Wisconsin: Wisconsin
  Windigo 2010. Charleston SC to Illinois: Eastern Illinois Panthers 1912 and 1963. Columbus OH to Indiana: Indiana
  Sentinels 2025. Jamestown NY to Virginia: Fort Algernon 1609 (tpcy1609-3ea7c1e3). Lawrence MA to Kansas: Kansas
  Geological Survey 1889, Kansas Jayhawks softball 1969. Lewistown IL to Pennsylvania: Mifflin-Juniata Career and
  Technology Center 1968. Manhattan NY to Kansas: Kansas State University Marching Band 1887. Manhattan KS to New York:
  Alice Huyler Ramsey 1909. Marion OH to Indiana: Maconaquah High School 1962. Minneapolis KS to Minnesota: Minnesota
  Supercomputing Institute 1984. Peoria AZ to Illinois: Children's Hospital of Illinois 1876.
- To look at: Unitarian Church of Barnstable 1907 (at Bristol RI), LSG 1996 (at New London CT).

### The longer list (my working notes, copied as they were)

Names such as merge57/twin.py are scratch scripts that are not in the repo. "pf96" means the rows of step 1.

**R5. Wrong places found, NOT yet mended → rows for pf96.json** (written with `put_fix.py ROWS.json`, form `{full
id: [lon, lat, cc, name, flag]}`; flag 1 for a town where only the town is known, 2 for a region's middle, 0 exact).
The points below are from memory unless said otherwise: check them all with two/pts.py. **Ids: `python3
merge57/pk.py WIDTH 'LOC|CC|regex' …` (from the scratchpad) prints id, file, country, point, year, mark, label,
text, article of the records with that place name, country (CC or `*`) and text;** the ids of the region namesakes
are in merge57/other.json (keys `name|cc|lon|lat` → [[id, [countries named]], …]), all texts in merge57/recs.pickle.
- *(a) Perth −3.433 56.396 GB:* the 136 **infobox (tpw) records** that name Australia → Perth 115.838 −31.953 AU
  (`python3 merge57/show.py Perth GB 170` lists them; also in merge57/ti2.txt, all "Perth GB>AU" lines read: right)
  and one cricket record (open_cricket: 2020 ICC Women's T20 World Cup at Perth). **Not to be moved: four
  Australians born in the Scottish Perth (James Brodie 1820, John Stevenson 1843, Matthew Battersby 1841, William
  McNaughton Galloway 1840)**; the others there are Scottish, so no group row.
- *(b) Namesakes and misreadings at region points (found before):* "Paraná" BR −51.62 −24.67, all four (Juventud
  Sionista, Atlético Echagüe, Estadio Presbítero Bartolomé Grella, Canal 9 Litoral) → Paraná, Entre Ríos −60.523
  −31.732 AR; "Styria" SI 15.483 46.367, three (Burg Alt-Teuffenbach, Napalm Records, Luttenberger*Klug) → Austria
  (Teufenbach about 14.36 47.13; Eisenerz; Feldbach/Graz, or Styria's middle with flag 2); "Sonora" MX: Black Irish
  Band → Sonora, California −120.382 37.984 US; "Sutherland" GB: Dutch Reformed Church, Sutherland → Sutherland,
  Northern Cape 20.66 −32.39 ZA; "Santa Catarina" BR: Recording Vol. IV (Cartel de Santa) → Santa Catarina, Nuevo
  León −100.458 25.673 MX; "Zhejiang" CN: Chekiang First Bank founded/dissolved → Hong Kong 114.158 22.28 HK; "Goa"
  IN: DZRP-FM → Goa, Camarines Sur 123.4894 13.6975 PH; "Cornwall" GB: Vermont Frost Heaves → Cornwall, Vermont
  about −73.21 43.96 US (or Barre, where they played); "Limburg" NL: Evil Invaders → Belgian Limburg, Hasselt 5.338
  50.93 BE (flag 2); "Macedonia" GR 22.9 40.75: the fights of 2001 (Tanuševci 21.397 42.242 is in the table; Gajre
  near Tetovo about 20.95 42.03; the Brest attack: Brest in North Macedonia about 21.396 42.236; look at all five) →
  MK; "Grand Duchy of Lithuania" LT: Jesuit College in Navahrudak founded/closes → Navahrudak 25.8167 53.6 BY; "East
  Bengal" IN: Rahimafrooz → Chittagong 91.815 22.325 BD; "Czechoslovakia": Framus founded/dissolved → Erlangen
  11.004 49.59 DE (check the article), 1990 Dubenec Tupolev crash → Dubenec 15.795 50.376 CZ, Polonia Karwina →
  Karviná 18.54 49.85 CZ (perhaps by the table), the parties of Subcarpathian Rus' → Uzhhorod 22.3 48.62 UA
  (optional); "Kingdom of Galicia and Lodomeria": Polmin → Drohobych 23.505 49.35 UA; "West Germany": 1988 European
  Cup final → Stuttgart 9.232 48.792 DE; "Île-de-France": 1938 FIFA World Cup final → Colombes 2.248 48.929 FR;
  "Southeastern Europe" RO: 2022 EU–Western Balkans summit → Tirana 19.818 41.328 AL; "Yugoslavia": Slavic-Italian
  Anti-Fascist Union → Trieste 13.77 45.65 IT, KB Drita → Gjilan 21.469 42.464 XK; "Tibet" CN: National Democratic
  Party of Tibet → Dharamshala 76.323 32.22 IN; "Punjab" PK: Kitchlu Public School → Moga 75.17 30.82 IN; "Ontario"
  CA: Ontario Jr. Reign → Ontario, California −117.65 34.06 US, Hamilton Bulldogs → Hamilton −79.87 43.26 CA;
  "Ottoman Empire" TR: Epiphone → İzmir 27.14 38.42 TR; "Louisiana" −100.0 40.0: Samba Rebellion and the death of
  Ignace François Broutin → New Orleans −90.07 29.95 US; "Sardinia" IT: FlyQuest founded (an American esports
  company): read the article first. Left as right: recordings in studios of a region, visiting cricket teams,
  colonial powers, emigrants, Tibet Justice Center, ES Tibet, MagniX, Extasy Records, Voere, Isdera, Stille Hilfe,
  Global Sweeteners.
- *(c) Namesakes of towns found in this stretch (new check merge57/twin.py; all lines read):*
  - **Infobox records:** Andover US: tpw1964-3f114ec8fc The Troggs → Andover, Hampshire −1.4775 51.208 GB; Bharatpur
    IN: College of Medical Sciences → Bharatpur 84.433 27.683 NP; Cambridge US: tpw1987-23abd3e3c7 Harlequin
    (software company, "based in Cambridge, UK and Cambridge, Massachusetts") → Cambridge 0.119 52.205 GB (read the
    article); Clifton GB: tpw2019-a6a33d6595 NY Dynamo (junior hockey, USA) → read the article (Clifton Park, New
    York?); Geneva CH: Chicago Freeze → Geneva, Illinois −88.305 41.888 US; East London ZA: Young (record label,
    formerly Young Turks) → East London in London GB; Guadalajara MX: CB Guadalajara founded/dissolved → Guadalajara
    −3.167 40.633 ES; Halifax CA: Mackintosh's founded/dissolved → Halifax, West Yorkshire −1.863 53.725 GB;
    Melbourne AU: Bodysnatcher, The Learning Station → Melbourne, Florida −80.608 28.083 US; Monmouth GB: New Jersey
    Meteors → Monmouth, New Jersey about −74.005 40.28 US; Olbia UA: Mater Olbia Hospital → Olbia, Sardinia 9.498
    40.923 IT; Plymouth GB: Detroit Compuware Ambassadors → Plymouth, Michigan −83.47 42.371 US; San Jose US: DXPH →
    San Jose, Dinagat Islands about 125.57 10.0 PH, DZYM-FM → San Jose, Occidental Mindoro 121.07 12.35 PH; San Juan
    PR: Banco San Juan, Serenitea → San Juan, Metro Manila 121.03 14.6 PH; St. Petersburg US: Lenta → Saint
    Petersburg 30.317 59.95 RU; Stamford US: tpw1922-5a151525d7 Daily Mail and General Trust, tpw1968-b6f2a259fe
    Osborne & Little → London GB (read the articles); Tamworth AU: Bolehall Swifts F.C. → Tamworth, Staffordshire
    −1.695 52.633 GB; Taunton GB: All About Records → Taunton, Massachusetts −71.09 41.9 US; Toledo ES: Miss
    Philippines Earth 2023 → Toledo, Cebu 123.64 10.38 PH; Tripoli LY: Bahjat Ghanem military base → Tripoli 35.85
    34.437 LB; Tyre: tpw1129-ae29787d24 Cathedral of the Holy Cross stands right (35.1951 33.2704) but with country
    IL → LB; Upton GB: Upton Tea Imports → Upton, Massachusetts −71.6 42.17 US (text: based in Holliston); Valencia
    ES: Slumber Party Girls → Valencia, California? (read the article); Verdun FR: Metro Inc. → Verdun, Quebec
    −73.567 45.458 CA; Verona IT: Tourmaline → Verona, New Jersey −74.24 40.83 US; Wallingford GB: Dick's Drive-In →
    Wallingford, Seattle −122.334 47.661 US; Warsaw PL: Olivia Rodrigo at the venue Warsaw → Brooklyn, New York
    about −73.95 40.724 US; Zamora ES: XHZN-FM → Zamora, Michoacán −102.283 19.985 MX; London GB: tpw1952-f29580357e
    Bell Records → New York City (its text) −74.006 40.713 US, tpw1957-fb4063037a and tpw2026-ba6beba446 Naval
    Enlisted Reserve Association founded/dissolved → USA (read the article: Falls Church?); Batavia ID:
    tpw2004-eaabff7a3b Procrastinate! Music Traitors → USA (read the article); Norwich GB: tpw1902-e6520a6e48 Sentry
    Siren → USA (read the article); Paris FR: tpw1970-c3052b8f6f Lafayette Afro Rock Band → Roosevelt, Long Island
    (its text) −73.589 40.679 US, tpw1959-999522b820 FilmFair and tpw1972-df11f6b073 Payam-e-Mojahed (read the
    articles); West Bengal BD: tpw1917-1b3e67e193 and tpw2013-e59903c6e9 Komarpur railway station (88.997 23.7344 in
    Bangladesh) → on the Ahmadpur–Katwa line in India (look up the point); Macau MO: tpw1999-2e72e42bb7 QSI
    International School of Zhuhai (113.5266 22.177), tpw2015-ced4788d61 Hengqin International Tennis Center (113.53
    22.1286), tpw2020-295f3aca0b Hengqin International Finance Center (113.5336 22.1627), tpw2020-da78469b1a Hengqin
    Port (113.5444 22.1406): right points, but country and name should be CN/Zhuhai (the area rules "Zhuhai" and
    "Hengqin" do not reach them); Monaco MC: tpw1928-afe84b8e39 Monte Carlo Country Club (7.4407 43.7517),
    tpw1929-5be0945170 Monte-Carlo Beach (7.4438 43.7517) → same points, FR, Roquebrune-Cap-Martin.
  - **Timeline lines:** Belovo BG: 2012 bus station → Belovo 86.297 54.417 RU; Concord CA: 1775 the war begins at
    Concord and Lexington → Concord, Massachusetts −71.349 42.46 US; Epsom NZ: 1779 The Oaks and 1922 skywriting →
    Epsom −0.268 51.336 GB; Newcastle GB −1.612 54.99: tpcy1944-77df79f8 Eisenhower in Northern Ireland → Newcastle,
    County Down −5.891 54.218 GB; Paris CA: 2011 Stephen Harper → Paris 2.352 48.857 FR; Renfrew GB: 1871 and 1875
    Canada Central Railway → Renfrew, Ontario −76.683 45.467 CA; Santa Maria BR: 2014 Philippine Arena → Santa
    Maria/Bocaue, Bulacan about 120.95 14.8 PH; St. Petersburg US: 1917 October Revolution, 2018 closing of the US
    consulate → Saint Petersburg RU; Thebes GR: 1824 tombs of Thebes → Thebes (Luxor) 32.6 25.72 EG; Valencia ES:
    2011 Wilson Ramos kidnapped → Valencia −68.0 10.18 VE; Vincennes US: 1859 railway from Paris → Vincennes 2.4386
    48.8478 FR; Windsor GB: 1956 Trans-Canada Viscount → Windsor, Ontario −83.02 42.3 CA.
  - **Other passes:** Langenburg CA: the marriage of 1691 of Frederick Christian, Count of Schaumburg-Lippe (my own
    wd_marriages) → Langenburg 9.848 49.254 DE.
  - **Births and deaths (Getty, Metropolitan Museum, people files):** Altenburg AT: Daniel Friedrich Loos 1735 →
    Altenburg 12.433 50.985 DE; Amsterdam ZA: deaths of Coba Ritsema 1961 and J. L. M. Lauweriks 1932 → Amsterdam
    4.89 52.373 NL; Ardwick US: Annie Feray Mutrie 1826 → Ardwick −2.22 53.47 GB; Battersea US: John Gardnor † 1808
    → Battersea −0.16 51.47 GB; Berne DE: Balthasar Anton Dunker † 1807 → Bern 7.447 46.948 CH; Burlington CA: Shane
    Lavalette 1987 → Burlington, Vermont −73.212 44.476 US; Cambridge GB: Susan Rankaitis 1949 → Cambridge,
    Massachusetts −71.106 42.375 US; Chicago MX: Lloyd Schwan 1956 → Chicago −87.65 41.85 US; Dunkirk GB:
    Jean-Baptiste Descamps 1715 → Dunkirk 2.377 51.035 FR; Eindhoven BE: tp4b500105578 Servie Janssen 1949 →
    Eindhoven 5.478 51.439 NL; Exeter US: Bill Gittings † 2019 → Exeter −3.533 50.722 GB; Finchley US: Oliver Madox
    Brown 1855 → Finchley −0.2 51.6 GB; Havana US: Servando Cabrera Moreno † 1981 → Havana −82.36 23.14 CU; Hendon
    US: George Carter † 1795 → Hendon −0.227 51.589 GB; Hulst BE: Lidwien van de Ven 1963 → Hulst 4.05 51.28 NL;
    Isle of Wight US: deaths of F. R. Pickersgill 1900 and J. M. Swan 1910 → Isle of Wight −1.3 50.67 GB (flag 2);
    Kochi IN: Kozaburo Hirai 1910 → Kōchi 133.531 33.559 JP; Kortrijk NL: Matthieu Ronsse 1981 → Kortrijk 3.265
    50.828 BE; Krakow DE: Jan Stanisławski † 1907 → Kraków 19.938 50.061 PL; Leuven NL: F. X. J. Jacquin † 1826 →
    Leuven 4.701 50.879 BE; Mosul AZ: Ibn 'Adlan 1187 → Mosul 43.13 36.34 IQ; Munich US: N. G. Stuber † 1749 →
    Munich 11.575 48.137 DE; Norwich US: Henry Ladbrooke 1800 and † 1870 → Norwich 1.293 52.628 GB; Plaistow US:
    George Edwards † 1773 → Plaistow 0.03 51.53 GB; Romford US: Graham Crowley 1950, Trevor Sutton 1948 → Romford
    0.18 51.575 GB; Sevilla CO: Juan de Zurbarán † 1649 → Seville −5.99 37.39 ES; Shkodër ME: Adrian Paci 1969 →
    Shkodër 19.513 42.068 AL; Sverdlovsk UA: Ernst Neizvestny 1925 → Yekaterinburg 60.605 56.838 RU; Syracuse IT:
    Marianne Janack 1964, Arnold P. Goldstein † 2002, Edward Noyes Westcott † 1898 → Syracuse, New York −76.147
    43.048 US; Valencia PH: Pedro Bas 1675 → Valencia −0.376 39.47 ES; Wuppertal ZA: Edgar Gutbub † 2017 → Wuppertal
    7.18 51.257 DE; Zittau PL: Albert Zimmermann 1808 → Zittau 14.807 50.896 DE; Zurich NL: Oswald Nüscheler † 1635
    → Zürich 8.54 47.375 CH. **To be checked in their articles first:** tpp1893-3098e1f72e Alpin Thomson and
    tpp2007-51b914a8bb death of Robin Gloag (both at Perth AU, probably Perth in Scotland), tpp2024-33eca078f7 Syd
    Hynes (Perth AU), tpp1925-43a4f8b4f9 death of Richard Quinn (Hamilton CA, perhaps Hamilton in Scotland −4.039
    55.777).
  - *Read and left as right:* Camden Battlefield (stands in South Carolina), Karlsruhe UA, Melton Mowbray in
    Tasmania, Nazareth, Alekseyevka KZ, Tonk PK, Bayonne FR, Kells, Louth, Falmouth AG, Wellington IN, Saint John
    CA, Heart Aerospace, Yogi Tea at Hamburg, Chubb at Hamilton, That Petrol Emotion at Derry, Lindal Homes at
    Toronto, Expro at Reading, Chai AI, earthquakes near a border (Ardabil, Edirne, Elbasan, Simao, Chaman,
    Frankfurt 1619, "Switzerland", "northern Chile"), tpw2026-9f35286286 (the English Channel, country FR), Ledra
    Palace. All border towns of the list (Basel, Mexicali, El Paso, Tourcoing, Venlo, Samos, Corfu, Cieszyn, Laredo,
    Narva, Malacca, Ceuta, Nicosia) get their right country by `today()` in the build.
  - *How the check works and what it misses:* merge57/twin.py lists added records whose text names another country
    (not their own) in which a town of the same name is known (places_ne.json, places_us.json, or at least 3 records
    of the data there): 1,172 groups, 4,355 records (twin.json, twin.txt). Read: infobox 537 lines
    (twin_inf.txt/ti2.txt; album recordings and regions left out), timeline lines 366 (twin_tl.txt), other passes
    (twin_ot.txt; the 44 or so GNIS lines not printed), births/deaths 854 records at 285 smaller towns (up to 4–6
    examples a town) and all Getty/Met/Library of Congress ones at big towns. Not read: 996 births/deaths of the
    people files at big towns (tested in #81 by people_check.py) and most examples beyond the first four to six at a
    town. Namesakes inside one country (Portland, Columbia …) are not found by it.
- *(d)* **"Yugoslavia" (407) and "Czechoslovakia" (241):** records that name a town or only a republic are settled
  by the table of R6 (rows of kind 2 put a republic's name at its capital with the centre mark); parties and
  newspapers without either stay at Belgrade/Prague with the centre mark.
- *(e)* `python3 merge57/abroad.py N`: new infobox records whose text names another country than the one they stand
  in: 1,354 records at 348 points; most harmless; now largely covered by twin.py (which takes all added records).

## Centres of regions shown as places (working notes)

**R6. Centres of regions shown as places (the reading is done; the table file exists in a first form; the rule is
NOT written yet):**
- *Data:* `merge57/reg4.json` = first list of 1,806 groups (20,889 records, 1,123 names): rows `[n, [name, cc, lon,
  lat], classes, files, ids]`, all without the mark `mi` (built by reg.py → reg2.py → towns.py (`NOT` = towns and
  small islands kept out, `BIG` = large islands added) → towns2.py (`ADD`)). **`merge57/solid.py` →
  `merge57/reg5.json` = the points that are really the gazetteer's point of a region: 1,025 groups, 19,976 records,
  rows `[n, [name, cc, lon, lat], [ids]]`.** Left out by it: 599 groups (638 records) with only one or two infobox
  articles (their exact coordinates, with a county's or state's name as `loc`: Wakefield High School "(Arlington
  County)", Quarr Abbey "(Isle of Wight)" …) and the records of passes with points of their own (`OWNPT` without
  `ap`: wd_early_built, wd_modern_built, wd_early_ends, wd_modern_ends, wd_early_mentions, wd_early_events,
  wd_modern_events, country_years*, open_ror; and always open_ncei_quakes, cfti_quakes, open_museums_uk,
  open_music). A group stays if a record that cannot have coordinates of its own stands there or at least three
  different infobox articles share the point. By file in reg5: country_years 3,552, _2 2,686, topic_pages 2,486,
  dump_places_6 1,271, topic_pages_2 1,105, country_years_3 1,071, dump_places_7 952, _5 939, people_3 893,
  dump_places_4 738 … Records without any mark that DO stand at a region's middle and need `mi`: open_lc 193,
  wd_offices 119, wd_witch_trials 54, open_ulan 21 (Quebec), reaches_china 21, wd_people_early 17, wd_modern_offices
  14, wd_people_modern 8, open_maths 7 …; wd_daimyo 318, wd_early_events 115 and wd_modern_events 37 have `ap`
  there.
- *Outlines:* Natural Earth 1:10m provinces (public domain;
  https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_1_states_provinces.zip) in scratchpad/ne10a;
  `merge57/adm.py`: `adm()`, `norm()`, `countries()`, `MANY` (historic states → today's countries), `ALIAS`
  (Andalusia, Catalonia, Canary Islands, Balearics, Valencian Community, Normandy, Sussex, Luzon, Visayas, Mindanao,
  Central Luzon, ARMM, Trinidad, Sardinia, Scottish Highlands, East Anglia, Siberia, Donbas, Crimea …),
  `region(name, cc)` → (kind, geometry) or (None, None); a region without an outline accepts towns within 150 km of
  its point.
- *Towns named in the texts:* patterns A `TOWN, REGION`, B `based/located/founded/… in|near|at|from TOWN`, "the city
  of TOWN", "club from TOWN", C plain `in|near|at TOWN` (not followed by
  Province|County|District|Governorate|Prefecture|Oblast|Region|State|Strait|Bay|River|Domain|Valley|Mountains|Island|Township|Sea|Party|Movement|Accords|Agreement|Declaration).
  `merge57/cand.json` (12,501 records with names; find its script with `grep -ln cand.json merge57/*.py`),
  `merge57/wd.json`, **`merge57/res2.py`** (with `NOT2` (region|name pairs that are junk), `WORDS`, `LANG` (Wikidata
  classes such as language, triangulation station, tram stop), "Jammu" only in pattern A) → **last run: 5,926
  records, 3,434 rows** (`merge57/table.json`, rows `[town, region, region's cc, lon, lat, cc, source, n, patterns,
  [ids]]`; sources data 1,398, wd 1,235, us 795, ne 6; records by source/pattern: data A 1,825, us A 1,588, wd A
  1,195, data B 539, wd B 307, data C 294, us C 104, wd C 46, us B 21, ne 7) and `merge57/res2.json` (id → [town,
  lon, lat, cc, source, pattern]). All wd rows, the 673 data/ne rows with loose patterns or without outline, the 127
  US records with patterns B/C and the new Andalusia/Normandy/… rows were read. These numbers still include records
  with exact coordinates; the rule only touches records at a region's point, so the real number of moved records
  will be smaller.
- *`merge57/mkregion.py` → `tools/curated/region_places.json`* (keys `about`, `regions` = `[[name, lon, lat], …]`,
  `towns` = `[[region, town, lon, lat, cc, how], …]`; one row a line, two spaces before it; how 0 = the name counts
  only with the region beside it ("Golden, British Columbia"), 1 = also alone ("based in Sitges"), 2 = itself only a
  part of the region, at its capital (Yugoslavia's republics, Kosovo, Slovakia)); first run: 1,726 region points,
  1,111 names, 2,753 towns (1,740 of kind 0, 1,006 of kind 1, 7 of kind 2), 220,713 characters. It leaves out
  US-state rows that only have pattern A (places_us.json has them), `NOREG` = Arlington County, `OFF` =
  Mindanao|Central and San Juan, and has hand rows `HAND` (Jerez, Morón, Alhaurín de la Torre, Torre del Mar, Los
  Palacios y Villafranca, Vera, Banja Luka, the republics' capitals, Muroc/Rogers/Rosamond Dry Lake, San Pedro and
  Long Beach harbors, Bad Ems, San Juan de los Caballeros, San Fernando (Pampanga), Langkawi, Warner Park,
  Basseterre, Żebbuġ, Corregidor, Point Barrow, Markopoulo Mesogeas, Gernika, Bushmills Distillery, Al-Asad Airbase,
  Walt Disney World, Langley Field/Air Force Base/Research Center, Bandar-e Emam Khomeyni, Kuala Rompin, Caledonia,
  Daytona 500, Uviéu): **their points are from memory and not yet checked with two/pts.py**. **To do: change
  `reg4.json` to `reg5.json` in its line that loads `o` (t[1] has the same form), say in `about` that exact points
  of buildings are left out, run it again.** (Tepatitlán was found at −102.8 20.7833, fine; Nogales in Sonora must
  not be the one at −97.163 18.823.)
- *Rule to write in `mend()` of tools/place_fix.py:* load region_places.json in load() (points as a set of (name,
  lon, lat); towns by region); after `one`/`right_place`, for a record without `mi` whose `(loc, lo, la)` is a
  region point (also in OWN files and under no `stay`, but not for the passes with points of their own when the
  record has no `ap`): text = label without the bracket + description up to " The article gives it"; a town of the
  table (or, for US states, `TOWN, STATE` of places_us.json) in pattern A first, then kind 1 in patterns B and C,
  then kind 2 → `put(e, lon, lat, cc, town, 1)` (kind 2: flag 2); else `mi: 1` and no `ap`. Then the docstring,
  `python3 tools/place_fix.py` (a second look must be 0), read a sample of the list (`place_fix.py FILE` with FILE
  in the scratchpad), README line, report. **Caution to check (my inference, not verified): an override that moves
  such a record's point but does not set `"mi": null` would leave the file's new `mi` mark on the event; count these
  overrides and add `"mi": null` (and mind `ap`).** If it takes too long, only the mark could be done.
- *Checks of the points (merge57/outside.py, outside.txt):* 9 region points lie outside their outline, only
  Louisiana −100/40 matters (R5; the others are Anatolia, Kingdom of Egypt, Red Sea, Zamboanga Peninsula, Riau
  Islands, Philippines, Fujian, County Londonderry: outline too coarse or a namesake province); 405 have no outline;
  2,557 records at 501 points name another country, most rightly. The 306 infobox records of these
  (merge57/other_inf.txt) and **now also the 472 lines of merge57/other_rest.txt (births, deaths, offices, battles
  of the other passes) are read: nearly all are emigrants, colonial officers, foreign bishops or "West Indian"
  cricketers; nothing new to correct except Broutin († in Louisiana, already in R5 b); Rosa Crean (British
  Paralympian "born in Macedonia") left.** Not read: the timeline lines among them (country_years 485, topic_pages
  208, country_years_2 201, open_cricket 173, country_years_3 84, topic_pages_2 75; their list countries were
  checked in #97).
- Not covered: the base set's events (Q…, nQ…, yp…) at region points and at namesake towns (not measured).
- Scripts in merge57/: sources.py, recs.py (→ recs.pickle: id → (0 file, 1 loc, 2 lo, 3 la, 4 mc, 5 'mi'|'ap'|'', 6
  srcn, 7 y, 8 l, 9 d) of all 1,493,301 added records after place_fix.mend), abroad.py (has `R`, `RX` = country code
  → regex of its names), show.py (`show.py NAME CC|- WIDTH [all|ID-PREFIX]`), kl2.py (kl.json: labels of all
  classes), res1.py, ask1.py, new_tpw.json, gone_tpw.json, found.json/unknown.json (first try, superseded); **new:
  twin.py, twin.json/.txt, twl.py (`twl.py FILEPREFIX,… WIDTH`), twin_inf.txt, ti2.txt, twin_tl.txt, twin_ot.txt,
  twin_pp.txt, pp2.py, pp_rest.txt, pp_big.txt, pk.py.**

## Faults seen in other data, not mended (working notes)

**Found in others' data, reported, not mended** (complete lists of older finds stand in an earlier summary in the
transcript: search "Found in others' data, reported, not mended"): **the import tools take a namesake in the wrong
country or state for a town: main's new category rule and the infobox/people/Getty passes (a country, a former
country or a region taken for a town: Yugoslavia, Czechoslovakia, West Germany, North Rhine-Westphalia, West
Yorkshire …; Perth in Scotland for Perth in Australia, Paraná in Brazil for Paraná in Argentina, Sonora in Mexico
for Sonora in California, Andover in Massachusetts for Andover in Hampshire, San Juan in Puerto Rico for San Juan in
Manila, "Munich" in the USA, "Chicago" in Mexico …; the cause is in tools/dump_places.py `cat_town()`/people_places
`town()` and tools/open_more.py's Towns: worth naming in the report)**; yp1679-3fa08cd3 (4 October 1679 for Sultan
bin Saif's death: by the tables 19 December 1679); tp2pd16859653 and yp1724-95141a86 keep days of the old calendar;
tp2pd1572582 (Hamad bin Said's death 2 March 1792; the chronicle says 18 Rajab, 12–13 March); the reign records
(rQ…) of small kingdoms of north China about 396–417, Huang Chao (rQ714113-881) and Kublai (rQ7523-1271) are called
"becomes Emperor of China" and stand at 110.0, 40.0; the Kaidu–Kublai War (Q20987759) at the middle of Gansu;
tpcy2019-82009f0f joins several lines; tpc1700-04f44f37 and tpcy1700-ccccd6b6 double; Q4028067's text "16th century
BC" for 1522; theatre of Aspendos twice (tp1b16697381, tpw161-596d77d04…); Hospital de la Santa Creu twice
(tp1b683875, tpr059n1d175); tpcy1501-d9d605…; Palace of Yashbak twice; tpc1351-bcb357… typed as a founding; Emirate
of Abu Dhabi founded 1540 (tpw1540-6da2f498dc, doubtful); Dubai founded twice on 9 June 1833 (nQ612, and Deira
tpw1833-58e16d7b5f); Riyadh's walled town founded twice for 1746 (tpc1746-28e713af, tpw1746-12ed893099), Ajyad
Fortress twice (tp2b3078407 1777, tpw1780-fd0cbe34a3 1780), Battle of Jeddah 1813 twice (Q3656242,
tpc1813-4c179077), Jeddah Massacre of 1858 twice; Q136659392 Tanumah massacre 1786 without a place; Tusun Pasha's
birth etc. not checked; tpc1852-0a93d134 calls the new ruler of Dubai "Saeed bin Shakhbut Al Maktoum" (he was Saeed
bin Butti); tpc1818-2a133a09 makes Shakhbut and Tahnun rulers together in 1818; Kuwait founded three times for 1752;
Muscat's fall 1649/1650 told four times; about 300 institutions of open_ror.json twice; 15 Californian places at 0,
0 in places_us.json; the import tools still take a town's point from our own events (the reason for many faults of
O), the nearest town of a neighbouring country as a bracket name (P) and ordinary words for towns, the infobox pass
still misreads such towns and years ("Studio 1" for albums at a Kyoto studio); doubles seen in the Nicosia list
(walls, siege and fall of 1570, Hadjigeorgakis mansion, airport 1939, Olympiakos/Omonia/APOEL clubs told twice);
some 460 texts that lost a flag or year; `Q4871893` has the country MM; people who died at sea stand at the middle
of an ocean; tp1798-5811416d says Drury Lane (it was Covent Garden); tpcy1950-2b8171f7 says MacArthur (it was
Truman); many doubled lines told in other words (e.g. Amazon's first book tp1995-2842e986/tp1995-7e902db1, the
Vergulde Draeck tp1963-2e17c54b/tp1972-2e17c54b; in 1886 the Statue of Liberty's dedication is told four times at
New York Harbor; the Battle of Delaware Bay 1782 twice; Fort Worth's Kimbell museum 1972 twice); tpp1920-97c10423d0
dated 2011 (a double Tuskegee death?); tpcy1964-67d67bf6 writes "James Cobern" (James Coburn); a line of "1980 in
Poland" at Moscow is only labelled "December 3"; timeline lines with leading seasons ("Summer – …") or unparsed
forms (e.g. "3 MayThe Republic Complex …", "1–4 MayTeknofest …" tpcy2025-281f8370, tpcy2025-c60c9a41); the "Timeline
of Artsakh history" lines that are only rows of dynasty names (e.g. tpcy1797-8c8bb61c);
tpcy1889-caec69bd/tpcy1880-caec69bd/tpcy1888-caec69bd one repeated line of County Durham; the University of Bombay's
founding at India's middle (tpcy1857-2d2442c8); Q2890498's text "battle between juatemalaa anDD el sAlvador" (Battle
of La Arada 1851; could take a new text by override); Q4677357's text "1657 kejatuhan kerajaan islam" (Action of 3
May 1657); Chesapeake Bay skipjacks and bugeyes built elsewhere stand at their present berths; a carousel of
Philadelphia at Sandusky. Left where they stand: 74 events of the whole Balkans, 19 of the whole of Korea, 8 of the
South China Sea at Manila, 1 in Paktika (Q112666390), Q110425662 and tpcy2021-bad22662 at Kuwait.

## Sources I would read next

- Lorimer, Gazetteer of the Persian Gulf, vol. I (1915, public domain): Nejd and the Hijaz 1742-1819, Turkish Iraq,
  Khuzestan, the Persian coast. archive.org item gazetteer-of-the-persian-gulf-oman-and-central-arabia-vol-i-part-i.
- El-Khazraji, The Pearl-Strings (Redhouse, 1906-08, public domain): Yemen 1173-1400. archive.org item
  ThePearlStringsAHistoryOfTheResuliyyDynastyOfYemenVolI.
- Then Heeres on the Dutch in Australia 1606-1765, Mungo Park, Bruce's Travels. tools/annals.py turns hand-picked
  passages of such books into events (see tools/curated/annals/).
