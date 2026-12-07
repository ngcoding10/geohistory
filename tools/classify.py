"""Rules that put a sentence from a Wikipedia year article into one of the app's event types.

The first rule that matches wins, so the order is from the most specific kind of event to the most
general. A sentence that matches nothing stays "other"."""
import re

_R = lambda p: re.compile(p, re.I)
# a win or a defeat: in an election or a match these are not battles
_WIN = (r'(?:defeats?|defeated|defeating|defeat|victory|victorious|victories|wins?|won|winning|beats?|beaten|routs?|'
        r'unseats?|ousts?)')
_ELECTION = _R(r'\b' + _WIN + r'\b[^.;]{0,90}\b(?:(?:general|presidential|parliamentary|legislative|federal|state|local|'
               r'municipal|mayoral|gubernatorial|senate|congressional|national|regional|leadership|party|primary|run-?off|'
               r're-?)?elections?|by-elections?|primar(?:y|ies)|ballots?|run-?off|caucus(?:es)?|leadership (?:contest|'
               r'challenge|spill|vote)|party leadership|nomination|referendum|landslide|re-?election bid|bid for '
               r're-?election)\b|\b(?:elections?|electoral|parliamentary|presidential|landslide|by-election|primary|'
               r'leadership|re-?election) (?:victory|victories|defeat|win)\b|\belections?\b[^.;]{0,80}\b(?:defeats?|'
               r'defeated)\b')
# a match, a race or a title fight, in a sentence that names no army, fleet or fortress
_MIL = (r'(?:battle|siege|army|armies|troops|fleet|forces|wars?|navy|naval|soldiers|rebels?|invasion|invad\w*|besieg\w*|'
        r'cavalry|infantry|legions?|garrison|warships?|fortress|castle)')
_SPORT = _R(r'^(?!.*\b' + _MIL + r'\b)(?:.*\b' + _WIN + r'\b[^.;]{0,90}\b(?:(?:FA|World|Stanley|Davis|America.s|Ryder|'
            r'European|MLS|League|Asian|African|Gold|Copa|Super|Grey|Melbourne|Uber|Thomas|Fed|Heineken|Champions|UEFA|'
            r'Intercontinental|Libertadores|Challenge|Scottish|Irish|Welsh|DFB|Emperor.s) Cup|Coupe de France|cup final|'
            r'cup tie|world series|super bowl|grand prix|grand slam|title fight|world title|(?:heavyweight|middleweight|'
            r'lightweight|bantamweight|featherweight|welterweight|boxing|chess) (?:title|champion\w*|crown)|knockout|'
            r'world champion\w*|championships?|olympics?|olympic \w+|regatta|boat race|horse race|(?:Epsom|Kentucky|'
            r'English) Derby|tour de france|wimbledon|chess|tournament|(?:test|football|cricket|tennis|boxing|chess|rugby|'
            r'prize|title|championship) match|semi-?finals?|(?:cup|grand) final|(?<!arms )(?<!space )races?\b|innings|'
            r'wickets?|on penalties|play-?offs?|pennant|typing contest|stakes)\b|.*\b(?:FA Cup|World Cup|Super Bowl|'
            r'World Series|Stanley Cup)\b[^.;]{0,60}\b' + _WIN + r'\b)')
RULES = [
    # works of the mind and spaceflight first: their sentences borrow the words of war and disaster
    # ("writes a poem on the battle", "the lander crashes", "a solar flare erupts")
    ('revolt', _R(r'\bcoups?(?: d\W?[ée]tat)?\b|\bputsch\b')),
    ('war', _R(r'\b(?:launch(?:es|ed)?|starts?|begins?|wages?) (?:a |an )?(?:new )?war\b')),
    # a scientific study or paper is science, not literature
    ('discovery', _R(r'\b(?:study|studies|paper|findings|scientific report)\b[^.]{0,80}\b(?:is|are) published|\bpublish(?:es|ed)? (?:a |an |the |his |her |their )?(?:\w+ ){0,3}(?:study|paper|findings|observations)\b')),
    ('culture', _R(r'\b(?:encyclop\w+|dictionary|chronicle|anthology|treatise|novel|poem|opera|symphony|book|history of)\b[^.]{0,80}\b(?:is|are) (?:completed|finished|written|compiled|published)\b')),
    ('culture', _R(r'\b(?:writes?|publish(?:es)?|completes?|composes?|paints?|finishes|begins? (?:writing|work on)) (?:[\w\'",.()-]+ ){0,9}?[("\u201c\'\u2018]*(?:poems?|books?|novels?|treatise|articles?|essays?|histor(?:y|ies)|chronicle|opera|symphony|play|epic|dictionary|encyclop\w+|manuscript|memoirs?|pamphlet|his work|her work|masterpiece|fresco\w*|altarpiece|portrait)\b|(?:is|are) (?:first )?(?:published|performed|staged|printed)|premieres?\b|first performance')),
    ('discovery', _R(r'\bfirst ascen(?:t|ded)\b|\bis (?:first )?ascended\b|\bfirst (?:\w+ ){0,3}flight\b')),
    ('discovery', _R(r'\b(spacecraft|space probe|lunar (?:probe|orbit|lander|module)|lander|rover|space ?walk|space station|solar (?:flare|storm|eclipse)|aurora|sunspots?|astronauts?|cosmonauts?|clinical trial|nuclear (?:weapon|bomb|device|test)[^.]{0,40}(?:tested|detonated|exploded)|is tested at)\b')),
    # church offices: a patriarch or bishop deposed or elected is news of the church, not of a ruler
    ('religion', _R(r'\b(?:patriarch|archbishop|bishop|abbot|abbess|prior|metropolitan|antipope)\b[^.;]{0,40}\b(?:is |are )?(?:deposed|elected|appointed|consecrated|installed|restored|enthroned)\b|\b(?:patriarch|archbishop|bishop|abbot|abbess|metropolitan)\b[^.;]{0,40}\bsucceeds (?:\w+ ){0,2}(?:patriarch|archbishop|bishop|abbot|abbess|metropolitan)\b|\b(?:dalai|panchen) lama\b|\breligious order\b|\b(?:deposed|elected|appointed|consecrated|installed|restored|enthroned) (?:\w+ ){0,3}as (?:the )?(?:\w+ ){0,3}(?:patriarch|archbishop|bishop|abbot|abbess|metropolitan)\b')),
    # mass deaths that are not war: poisonings, stampedes, a fire in a building
    ('disaster', _R(r'\b(?:stampede|mass poisoning|(?:school|hospital|theatre|theater|factory|hotel|nightclub|church|circus) fire|(?:^|\b(?:a|the|great|huge|large|major|massive) )fires? (?:at|in) [^.]{0,60}\b(?:destroys?|kills?|burns?|devastates|claims)|claims the lives|(?:great|big) [A-Z][\w-]+ fire|fire of \d{3,4}|destroyed (?:in|by) (?:a|the) (?:\w+ ){0,3}fire|\d[\d,]* (?:people|persons|passengers|workers|miners|patients|guests) (?:die|drown|perish))\b')),
    # a ruler's death (the title not that of someone else: "the chancellor of the Emperor X dies" is not one)
    ('ruler', _R(r'(?<!\bof )(?<!\bof the )(?<!\bto )(?<!\bto the )(?<!\bfor )(?<!\bfor the )(?<!\bformer )\b(?:king|queen|emperor|empress|pope|caliph|sultan|shah|tsar|khan|khagan|duke|prince|count|ruler|pharaoh|emir|doge|shogun|regent|satrap)\b(?! consort)[^.;]{0,70}\bdies\b(?! (?:in|at|during) (?:the )?(?:battle|siege))|\b(?:is|are) recogni[sz]ed as (?:the )?(?:\w+ ){0,2}(?:king|queen|emperor|ruler|sultan|khan|prince|duke)\b|\bdriven from (?:office|power|the throne)|\bforced to abdicate|\bdies after (?:a|an) (?:[\w-]+ ){0,4}reign|\brestored to (?:the|his|her) throne|\b(?:seizes|gains|takes) (?:control of|power (?:in|over)) the (?:\w+ ){0,2}(?:state|throne|government)\b|\bseizes power\b|\bbecomes? (?:the )?(?:\w+ ){0,2}(?:earl|jarl) of\b')),
    ('ruler', _R(r'\bis succeeded (?:\w+ ){0,6}by\b(?! (?:in|at|during) (?:the )?(?:battle|siege))|\bdies (?:childless|without (?:an? )?(?:heirs?|issue)|after a(?:n)? [\w-]+ reign|and is succeeded)|is succeeded (?:\w+ ){0,6}by\b|succeeds (?:the |his |her |\w+ ){0,5}as\b|is installed [^.]{0,60}as (?:the )?new|becomes? the first (?:chieftain|king|emperor|sultan|khan|ruler|president|shogun)|returns to the throne|takes office as (?:the )?(?:new )?(?:doge|king|president|pope|emperor|sultan|governor)|returns? [^.]{0,40}to claim the [\w ]{0,20}throne|claims? the throne|elects? [^.]{2,60} as (?:the )?(?:new )?(?:general secretary|first secretary|pope|king|emperor|doge|president|chairman)|is elected [^.]{0,60}(?:as )?(?:the )?(?:new )?(?:chief executive|doge|general secretary)')),
    ('death', _R(r'^[^.;]{0,100}?\bdies (?:at the age|aged|of (?!(?:his |her )?wounds)|from|after (?!(?:a|the) (?:battle|siege))|peacefully|suddenly|childless|without|in (?:his|her) sleep)')),
    ('violence', _R(r'\b(bombings?|(?:car|van|truck|suicide|time|letter) bomb\w*|terrorist attacks?)\b')),
    # gunmen who kill or open fire, a shooting spree, troops or police firing into a crowd, communal violence
    ('violence', _R(r'\bgunm[ae]n (?:\w+ ){0,2}(?:open(?:s|ed)? fire|kill(?:s|ed)?|storm(?:s|ed)?|attack(?:s|ed)?|shoot(?:s)?|shot|massacre\w*|seize\w*)\b|'
                    r'\bshooting (?:incident|occurs|takes place|rampage|spree)\b|\b(?:killing|shooting) spree\b|\bspree kill\w*|\bmass shooting\b|'
                    r'\bopen(?:s|ed)? fire (?:on|at|into|against|in) (?:\w+ ){0,5}(?:crowds?|mourners|protest\w*|demonstrators|passers-by|students|'
                    r'worshippers|civilians|procession|congregation|villagers|shoppers|customers|pedestrians)\b|'
                    r'\b(?:communal|sectarian|ethnic|inter-?communal|religious|racial|street) violence (?:breaks out|flares|between)\b|'
                    r'\bviolence (?:breaks out|flares)\b')),
    ('death', _R(r'\b(?:poisons|kills|hangs|stabs|drowns) (?:himself|herself)\b|\bcommits? suicide\b')),
    ('epidemic', _R(r'\b(plague|epidemic|pandemic|cholera|smallpox|outbreak of (?:the )?(?:disease|influenza|yellow fever|typhus|measles|ebola)|black death|pestilence|influenza|yellow fever)\b')),
    ('disaster', _R(r'\b(earthquake|erupts?|eruption|tsunami|hurricane|cyclone|typhoon|tornado|floods?|flooding|famine|drought|avalanche|(?<!in a )(?<!by a )landslide(?! (?:victory|victories|win|wins|election|majority|defeat|vote))|burns? down|'
                    r'great fire|fire (?:destroys|breaks out|kills|sweeps|devastates|burns|begins|starts|rages)|destroyed by (?:a )?fire|shipwreck|is wrecked|runs aground|capsizes|sinks (?:in|off|after|during|with)|'
                    r'crash(?:es|ed)|derails?|train (?:wreck|collision|disaster)|explosion|explodes|mine disaster|hailstorm|(?:a|great|major|large|huge) fire (?:in|at)|strikes? an? (?:rock|reef|iceberg|sandbank)|glacier|dam (?:bursts|breaks|fails)|sinks (?:at|near|on)|collapses?,? (?:[^.]{0,60} )?killing|collapses? (?:in|into|onto|on|during|under)|meteorite|wildfires?|blizzard|heat wave|volcano)\b')),
    ('treaty', _R(r'\b(treaty|(?-i:Peace of [A-Z])|truces?\b|(?:sign|conclude|agree to|make)s? (?:a|an) (?:[\w-]+ )?truce|armistice|concordat|peace (?:is|was) (?:signed|concluded|made)|peace agreement|ceasefire|makes? peace with|signs? a peace|convention of|convention (?:comes|enters) into (?:effect|force)|agreement (?:is|was) signed|sign(?:s|ed)? an? (?:\w+ ){0,3}(?:agreement|convention|protocol)|defen[cs]e rights|accords?\b|pact\b|capitulations? of|peace treaty|(?:forms?|concludes?|signs?|makes?|enters? into|renews?) (?:an? |the )?(?:\w+ ){0,2}alliance|alliance (?:is|was) (?:formed|concluded|signed|made|renewed)|allies (?:himself|herself|itself|themselves) with|sign an? (?:alliance|agreement))')),
    ('ruler', _R(r'\b(becomes? (?:the )?(?:\w+ ){0,3}(?:king|queen|emperor|empress|pope|caliph|sultan|shah|tsar|czar|khan|president|prime minister|chancellor|duke|prince|regent|shogun|pharaoh|consul|dictator|doge|emir|governor|ruler|monarch|chief minister|premier|leader)|'
                 r'(?:is|are) crowned|coronation|succeeds? (?:him|her|his|as|to the throne)|is succeeded by|ascends? (?:to )?the throne|accedes|accession|abdicates?|is (?:again |once again |re-?)?(?:elected|proclaimed|acclaimed|declared|installed|enthroned|inaugurated|sworn in) (?:as )?(?:the )?(?:\w+ ){0,3}(?:king|queen|emperor|empress|pope|caliph|sultan|president|prime minister|chancellor|shogun|doge|prince|grand prince|duke|grand duke|voivode|khan|emir|shah|tsar)|'
                 r'becomes? (?:the )?(?:new|next) (?:king|queen|emperor|empress|ruler|sultan|caliph|shah|khan|pharaoh|monarch|pope|doge|president|prime minister|duke|prince|emir)\b|becomes? (?:the )?(?:\w+ ){0,3}(?:landgrave|margrave|count|tyrant|grand vizier|vizier|secretary[- ]general|archon|khagan|voivode|high king|elector|grand duke|grand prince|lord protector|imam|bey|dey|raja|maharaja|satrap|co-ruler|co-emperor|caesar|augustus|king|ruler)\b|surrenders (?:his|her|the) (?:crown|throne)|'
                 r'is elected pope|elected (?:as )?(?:the )?(?:\d+\w+ )?pope|pope \w+(?: \w+)? succeeds|is deposed|is overthrown|usurps|begins (?:his|her) (?:[\w-]+ ){0,3}(?:rule|reign|term)|proclaims (?:himself|herself)|interregnum|takes the throne|seizes the throne|begins (?:his|her) reign|start of the reign|inaugurated as|sworn in as)\b')),
    ('revolt', _R(r'\b(?:foils?|uncovers?|discovers?|suppresses?) (?:an? |the )?(?:\w+ ){0,3}(?:conspiracy|plot)\b|\bslave (?:revolt|rebellion|conspiracy|uprising)')),
    ('revolt', _R(r'\b(revolts?|rebellion|rebels?|uprising|insurrection|mutiny|mutinies|coup\b|coup d|riots?|rioting|insurgents?|rises? (?:up )?against|strike (?:begins|ends|by)|general strike|protests?|demonstrations?|demonstrators|peasants. war|secedes?)\b')),
    ('violence', _R(r'\b(massacres?|massacred|bloodbath|shoot-?outs?|gunfights?|^(?!.*\b(?:besieg\w*|siege|battle)\b).*\bis (?:fatally )?(?:shot|stabbed|poisoned|strangled)(?! down)|assassinat\w+|is murdered|are murdered|murders?|pogrom|bombing|bomb (?:explodes|kills)|terrorist|lynch\w+|is executed|are executed|executed|beheaded|burned at the stake|hanged|genocide|slaughter\w*|burn\w* (?:[\w,]+ ){0,5}alive|extermination camp|concentration camp|death camp|deport\w+|holocaust|shot dead|shoots|hijack\w+|kidnap\w+|(?:takes?|taken|seizes?) (?:\w+ ){0,3}hostages?|hostage crisis)\b')),
    ('politics', _R(r'\b(?:abolish(?:es|ed)|(?:is|are|was|were) banned|bans (?:the|a|an|all|\w+ing)|lifts the ban|ends (?:its|the) ban|outlaws (?:the|a|an|all)|legali[sz]es?|enacts?|passes (?:a |an |the )?(?:\w+ ){0,2}(?:law|act|bill))\b(?! (?:the )?(?:monarchy|sultanate|caliphate|empire|kingdom|republic))|\bgives? (?:a |an |his |her |the )?(?:\w+ ){0,3}(?:address|speech)\b|\b(?:is|are) (?:charged|indicted|convicted|acquitted)\b|\bsecurity council\b')),
    ('politics', _ELECTION),    # "defeats Vasiliou in the presidential election", "a landslide victory"
    ('other', _SPORT),          # "defeat Luton Town 2-1 in the FA Cup Final", a knockout, a yacht race
    ('battle', _R(r'\b(battle|siege|besieges?|besieged|defeats?|defeated|is routed|routs|victory|victorious|sacks?|sacked|captures?|captured|conquers?|conquered|invades?|invasion|raids?|army|armies|troops|forces (?:take|capture|enter|occupy|attack|defeat|land|cross)|'
                  r'fleet (?:defeats|attacks|destroys|captures|is destroyed|is defeated|sails against)|storms (?:the|a|an|into|[A-Z])|is stormed|campaign against|expedition against|sends? an expedition|military expedition|expedition under|skirmish|surrenders?|naval|(?<!heart )attack(?:s|ing|ed)?|force[sd]? [^.]{2,60} to (?:abandon|retreat|withdraw|surrender|flee|lift the siege|evacuate)|fights? (?:against|a battle)|fighting (?:breaks out|between|against)|retakes?|recaptures?|operations against|defeating|go(?:es)? to war|seizes?|seized|clash(?:es)?|is sunk|sunk by|sinks the|torpedoe?[sd]?|razes?|razed|overrun?s?|marche?s (?:on|towards?|against|into|north|south|east|west|up|down|along|through)|relief force|reconquer\w*|fights? (?:\w+ ){0,2}(?:against|with)\b|tries to land|land(?:s|ing)? (?:\w+ ){0,3}from (?:a|an|the) (?:\w+ ){0,2}fleet|expeditionary force|bombard\w*|offensive|counter-?attack|ambush\w*|occup(?:y|ies|ied)|falls to|is taken by|plunders?|pillages?|lays? siege|crush(?:es|ed)|destroys? (?:areas|the (?:town|city|fleet|castle|fortress|village))|burns? (?:down )?(?:the |\w+ )?(?:castle|town|city|fleet|village)|lands? (?:with|at [\w ]{2,30} with) (?:an? |his |her |the |some |about |over |\d[\d,]* )*(?:\w+ )?(?:army|forces?|men|soldiers|troops|expeditionary)|(?:destroyed|sunk|torpedoed) by a (?:\w+ )?(?:u-boat|submarine)|takes? [^.]{2,40} prisoner|u-boat)\b')),
    ('war', _R(r'\b(war (?:begins|ends|breaks out|is declared)|declares? war|outbreak of (?:the )?(?:\w+ )*war|end of the (?:\w+ )*war|start of the (?:\w+ )*war|civil war (?:begins|breaks out|ends))\b')),
    ('violence', _R(r'\b(is killed|are (?:\w+ )?killed|is slain|puts? .{0,60} to death|put to death|is stabbed|is (?:fatally )?(?:poisoned|wounded|shot)|is strangled|is blinded|is shot|is tortured)\b')),
    ('state', _R(r'\b(declares? (?:its |their |the |his |her )?independence|(?:gains?|achieves?|wins?|is granted|grants?|proclaims?|recogni[sz]es?|accepts?) (?:\w+ ){0,4}independence|independence (?:of [\w ]{2,40} )?(?:is|was) (?:declared|proclaimed|recogni[sz]ed|restored)|becomes? (?:fully )?independent|declaration of independence|annex\w+|comes? under the (?:rule|control|suzerainty) of|becomes? subject to|independence [^.]{0,40}(?:is|was) (?:officially |formally )?(?:recogni[sz]ed|declared|proclaimed)|dynasty (?:begins|is founded|is established|ends|falls)|becomes? (?:a |an )?(?:tributary|tribute|vassal)|border (?:markers|treaty|is)|is partitioned|partition of|unification|union of|is united with|personal union|becomes (?:a|an|the) (?:\w+ ){0,2}(?:colony|province|protectorate|republic|kingdom|state|territory|duchy|vassal|dependency|dominion|empire)|'
                 r'(?:kingdom|empire|republic|dynasty|caliphate|khanate|sultanate|state|duchy|principality) (?:is|was) (?:founded|established|proclaimed|created|dissolved|abolished)|republic of [\w ]{2,40} is proclaimed|(?:republic|kingdom|federation|union|commonwealth|confederation)(?: of [\w ]{2,40})? is (?:declared|proclaimed)|is admitted as|admitted to the union|cedes?|ceded|secession|(?<!since the )dissolution of|is incorporated into|is proclaimed (?:a|an|the) (?:republic|kingdom|empire)|collapse of the (?:\w+ ){0,3}(?:empire|kingdom|dynasty|state|republic|caliphate|regime|government|khanate|sultanate)|fall of the|submits? to\b|unites? (?:the )?(?:\w+ ){0,2}(?:kingdoms|realms|states|crowns)\b|overlordship|\bend(?:s|ed|ing)? (?:the )?(?:\w+ ){0,2}rule\b|(?:takes|took) (?:direct |full )?(?:control|possession) of|end of the (?:\w+ )?(?:dynasty|empire|kingdom|republic))\b')),
    ('death', _R(r'^[^.;]{0,150}\bdies\b(?! out)')),
    ('religion', _R(r'\b(pope|papal|bishops?|archbishop|patriarch|council of|synod|monastery|monks?|abbey|abbot|cathedral|church|canoni[sz]ed|excommunicat\w+|heresy|heretics?|crusade|buddhis\w+|mosque|patron saint|is (?:declared|made|proclaimed) a saint|sainthood|baptism|baptized|convert(?:s|ed) to|christianity|islam|muslims?(?! (?:sultan|emperor|ruler|caliphs?|forces|armies|army|tribes|chroniclers|commanders?|generals?|governors?|kingdoms?|states?|world|rulers?|dynast\w*)\b)|destruction of (?:all )?(?:\w+ ){0,2}temples|temple (?:is|was|of [\w ]{2,30} is) (?:built|dedicated|destroyed|consecrated|completed|rebuilt|founded)|builds? (?:a|the) (?:[\w-]+ ){0,3}temple|missionar\w+|jesuits?|inquisition|relics?|pilgrim\w*|diocese|quran|bible|encyclical|protestant\w*|catholic\w*|reformation|rabbi|synagogue|jews are)\b')),
    ('discovery', _R(r'\b(?:sets? (?:out|off|sail) on (?:an? |his |her |the )?(?:\w+ ){0,2}(?:expedition|voyage)|returns? (?:\w+ ){0,4}after (?:his|her|its|the) (?:\w+ ){0,2}voyage|(?:is|are) (?:first|for the first time) (?:used|demonstrated|described|observed|tested|produced|isolated|identified)|first described|landing of the first|(?-i:first [A-Z][a-z]+s (?:in|to reach|to arrive|land|arrive)))\b')),
    ('discovery', _R(r'\b(discovers?|discovered|discovery|expedition (?:reaches|discovers|sets out|returns|explores|leaves)|(?:scientific|exploring|exploration|polar|arctic|antarctic|surveying) expedition|explorers?|explores?|circumnavigat\w+|first (?:recorded )?(?:european|ascent|flight|crossing|voyage|to reach|to sail|sighting)|purif(?:y|ies)|transit of (?:venus|mercury)|aviators?|crosses the (?:atlantic|mediterranean|english channel|pacific)|sights?|invents?|invented|invention|patents?|patented|comet|eclipse|supernova|observes?|observed|astronomer|'
                     r'launch(?:es|ed)? (?:the |a |an )?(?:[\w-]+ ){0,3}(?:mission|satellite|probe|spacecraft|space station|shuttle)|(?:search|searches|searching) for (?:\w+ ){0,3}(?:expedition|explorers?|lost)|first flight|takes off|aeroplane|airplane|airship|balloon|spacecraft|satellite|orbit\w*|space shuttle|cosmonaut|astronaut|telescope|vaccine|isolates?|synthesi[sz]es?|element|theorem|theory of|demonstrates|first successful|lands on|sets sail|reaches the)\b')),
    ('economy', _R(r'\b((?<!southern )(?<!northern )(?<!eastern )(?<!western )(?<!left )(?<!right )(?<!river )bank\b|(?<!the )banks\b|banks\b(?! of)|stock (?:market|exchange)|currency|coins?|coinage|mint|tax(?:es|ation)?|tariffs?|trade (?:agreement|monopoly|route)|(?:commercial|trade|trading) (?:concessions|rights|privileges)|trading post|company is (?:founded|chartered|established|formed|incorporated)|east india company|bankrupt\w*|financial|inflation|debas\w+|'
                   r'gold rush|strike gold|\bcompany\b|work(?:ing)? week|wages?|railway|railroad|canal (?:opens|is)|factory|corporation|merger|market crash|recession|depression|price of|monopoly|guilds?|oil prices?|prices? (?:rise|fall|soar|collapse))\b')),
    ('politics', _R(r'\b(parliament|elections?|elected|referendum|constitution\w*|edict|decree|(?<!-)laws?|act of|acts?\b|bill|statute|charter|diet of|senate|consuls?|tribune|congress|assembly|estates[- ]general|legislat\w+|cabinet|minister|government|supreme court|verdict|trial|'
                    r'impeach\w+|resigns?|motion|deputies|state visit|code noir|code of|ratif\w+|appoints?|appointed|ambassador|embassy|envoys?|diplomatic|summit (?:meeting|conference|talks)|conference|polic(?:y|ies)|amend\w+|united nations|league of nations|vote[sd]?|veto\w*|census|reforms?|abolish\w+|proclamation|ultimatum|sanctions|governor|viceroy|exiled?|banish\w+|imprison\w+|arrests?|arrested|recogni[sz]es?|immunity|inspectors|is accused)\b')),
    ('founding', _R(r'\b(is founded|are founded|founded by|founds|foundation of|is established|establish(?:es|ed) (?:a|an|the)|opens(?! fire)|is opened|is inaugurated|is chartered|is built|is constructed|'
                    r'construction (?:of|begins|starts)|is completed|cornerstone|foundation stone|is consecrated|is dedicated|first (?:\w+ ){0,2}(?:university|college|school|hospital|library)|moves? (?:the|his|her|its) (?:\w+ )?capital)\b')),
    ('culture', _R(r'\b(publish\w*|writes?|written|wrote|poets?|poems?|novel|book|printed|printing|paints?|painting|sculpt\w+|compos\w+|opera|symphony|play\b|theatre|theater|newspaper|magazine|dictionary|encyclop\w+|manuscript|chronicle|historian|philosopher|architect|museum|exhibition|world.s fair|calendar|alphabet|script)\b')),
    ('culture', _R(r'\b(?:period|era)\b[^.;]{0,50}\b(?:ends|begins)\b')),
    ('treaty', _R(r'\bagreement (?:between|is (?:announced|reached|made))|\breach(?:es)? an? (?:\w+ ){0,2}agreement')),
    # ---- second pass: plainer wording, tried only when nothing above matched ----
    ('revolt', _R(r'\b(conspiracy against|conspires?|plots? (?:against|to (?:kill|overthrow|assassinate))|rising against|protesting|declares himself (?:ruler|king|emperor|president)|takes up arms|state of siege|defects?)\b')),
    ('violence', _R(r'\b(witch[- ]hunt|witch trials?|witchcraft|persecution|is arrested (?:for|after|on)|are arrested)\b')),
    ('discovery', _R(r'\b(first (?:known |recorded )?europeans?|(?:becomes?|is|are) the first (?:\w+ ){0,4}to (?:climb|reach|cross|fly|sail|land|orbit|see|sight|circumnavigate|observe|walk)|the first patient|lands? (?:his|her|an|the) aircraft|finds (?:what|a|an|the) |calculat\w+|measures?|aphelion|perihelion|prospecting|ores?)\b')),
    ('founding', _R(r'\bbegins? (?:building|to build|construction of)\b|\bfounds? (?:a|an|the) (?:\w+ )?(?:city|town|colony|settlement|monastery|school|university|dynasty)|commissions? (?:the|a|an)|builds? (?:a|an|the|his|her) (?:new |great |large )?(?:palace|mausoleum|castle|fortress|city|wall|bridge|temple|mosque|church|cathedral|capital|tomb|road|aqueduct|harbou?r|theat(?:er|re)|library)|forms? the [^.]{2,40} party|has (?:the|a|an) [^.]{2,50} built|work begins (?:to|on)|begins? construction|dry dock|is settled|settlers|settlement (?:is|at|of)|colonists|municipal privileges|town (?:rights|privileges|charter)|city rights\b')),
    ('economy', _R(r'\b(service (?:begins|opens|starts)|is sold to|sells?|acquires? (?:a |an |the )?(?:\w+ ){0,2}(?:company|firm|stake|shares|rights|business|railway|bank)|acquisition|manufacturer|merchants?|gold|silver|markets?|harvest|shipping|steamboat|steamship|exports?|imports?|trade|grants? to the compagnie|compagnie|commercial)\b')),
    ('politics', _R(r'\b(announces?|asks? (?:\w+ ){0,5}for (?:aid|help|assistance|support)|sends? (?:an? )?(?:envoy|embassy|delegation|ambassador)|(?:to|at|in) a meeting|denies (?:reports|rumou?rs|claims)|meets? with|meeting (?:of|between|with)|delegation|state of emergency|apolog\w+|accuses?|accused|privileges|is granted|grants?|revoked?|revokes|court (?:finds|rules|convicts)|guilty|convict\w+|sentenced|talks|negotiat\w+|summons|pardons?|advisers?|counsell?ors?|petition|deprives?|claims?|era (?:begins|ends)|comes? into (?:effect|force))\b')),
    ('religion', _R(r'\b(brothers travel|becomes? a (?:nun|monk)|shrine|priests?|nuns?|friars?|sermon|preach\w*|theolog\w+|is stoned)\b')),
    ('battle', _R(r'\b(armada|a fleet of \d+|regains?|recovers? (?:the )?(?:city|town|province|fortress)|loses? (?:ground|control of)|(?-i:Operation [A-Z]\w+)|launch(?:es)? (?:an? |the )?(?:\w+ ){0,2}(?:offensive|operation|assault|raid))\b')),
    ('battle', _R(r'\b(exchanges? (?:\w+ ){0,2}(?:gunfire|fire)|exchange of (?:gun)?fire|open(?:s|ed)? fire|flees?|fled|retreats?|warships?|flotilla|mercenar\w+|(?:is|are) burned by|burns? the (?:city|town)|sails? with a (?:large )?fleet|supreme commander|sent on an expedition)\b')),
    ('ruler', _R(r'\b(?:king|queen|emperor|empress|sultan|khan|duke|prince|count|ruler|emir|lord)\b[^.;]{0,80}\b(?:dies|death of)\b|\bdies\b[^.;]{0,40}\b(?:reign|throne)\b')),
]


# "riots erupt", "civil war erupts", "fighting erupts": these break out; only a volcano (or a fire) erupts
_ERUPT = _R(r'\b((?:riots?|rioting|violence|fighting|wars?|conflicts?|protests?|unrest|uprisings?|revolts?|clashes|'
            r'rebellions?|gunfights?|hostilities|tensions?|crisis|disputes?|demonstrations?|revolution|controversy|'
            r'scandal|feuds?|strikes?|mutiny|insurrection|battles?|skirmish\w*|quarrels?|schism|struggles?|disturbances?|'
            r'turmoil|panic|brawls?|fights?)\b[^.;:]{0,60}?\b)erupt(s|ed|ing)?\b')
_BREAK = {'': 'break out', 's': 'breaks out', 'ed': 'broke out', 'ing': 'breaking out'}
_VOLCANIC = _R(r'\b(?:volcan\w*|lava|ash|crater|caldera|geysers?|magma|mount|mt|eruptions?)\b')


def rule_type(text, title=''):
    """The type of the first rule that matches the sentence, or None (classify then falls back on the heading)."""
    s = f'{title}. {text}' if title else text
    if not _VOLCANIC.search(s):
        s = _ERUPT.sub(lambda m: m.group(1) + _BREAK[(m.group(2) or '').lower()], s)
    for t, rx in RULES:
        if rx.search(s):
            return t
    return None


def classify(text, title='', head=''):
    """Event type for a sentence (with the article title and section heading it came under)."""
    h = head.lower()
    t = rule_type(text, title)
    if t:
        return t
    if 'religion' in h:
        return 'religion'
    if re.search(r'science|technology|astronomy|exploration', h):
        return 'discovery'
    if re.search(r'\bart|literature|culture|education', h):
        return 'culture'
    if re.search(r'econom|commerce|trade', h):
        return 'economy'
    return 'other'


# ---- the type of a Wikidata item where its classes mislead ----------------------------------------------------------
# tools/build_events.py types a Wikidata item by its classes (fetch_events.py TYPE_ROOTS, fetch_extra.py DEEP,
# fetch_famous.py PERIODS), and some classes mislead: a school shooting, a hijacking or a murder is an "incident" or an
# "accident", so a disaster; an art, film or thought movement is a "social movement", so a revolt. retype() reads the
# item's own name and description instead; tools/event_patch.py applies it to the built data too.
_ATTACK_NAME = _R(r'\b(?:shootings?|shoot-?outs?|gunfights?|bombings?|car bomb\w*|suicide (?:attacks?|bomb\w*)|'
                  r'terror(?:ist)? attacks?|massacres?|murders?|murdered|assassinat\w+|hijack\w*|kidnap\w*|hostages?|'
                  r'lynch(?:ing|ings|ed)|pogroms?|stabbings?|stabbing attacks?|arson|spree|ramming attack|killings?|'
                  r'femicide|homicide|familicide)\b')
_ATTACK_DESC = _R(r'\b(?:shootings?|shoot-?outs?|gunfights?|bombings?|car bomb\w*|suicide (?:attacks?|bomb\w*)|'
                  r'terror(?:ist)? (?:attacks?|bombings?)|massacres?|murders?|murdered|murderers?|assassinat\w+|hijack\w*|'
                  r'kidnap\w*|hostage-taking|taken hostage|lynch(?:ing|ings|ed)|lynch mob|pogroms?|stabbings?|'
                  r'stabbing attacks?|arson attacks?|arson fire|killing spree|mass killings?|killing of|honou?r killing|'
                  r'femicide|homicide|familicide|filicide)\b')
# not an attack: a fire at a shooting range, a storm that is a "bomb cyclone", an accident, a trial or commission about
# a murder, a deal to free hostages, the sport of shooting, a hijacked account or broadcast signal
_NOT_ATTACK = _R(r'shooting range|bomb cyclone|accidental|\btrials?\b|\bexits? of\b|account hijacking|signal intrusion|'
                 r'exchange of|\bconvention\b|\btreaty\b|commission|scandal|suspected hijack|^shooting at the\b')
_ARTS = _R(r'\b(?:art|arts|artistic|artists?|painting|painters?|sculpture|sculptors?|architectur(?:e|al)|design|'
           r'literary|literature|poetry|poets?|film|films|filmmaking|cinema|cinematic|cinematograph\w*|music|musical|'
           r'philosoph\w*|fashion|rhetorical|cultural|manuscript illumination)\b')
_NOT_ARTS = _R(r'\b(?:political|military|nationalis\w*|independence|revolution\w*|protests?|uprisings?|revolts?|'
               r'riots?|strikes?|airstrikes?|rebel\w*|demonstrat\w*|labou?r|workers?|disputes?|attacks?|resistance|'
               r'guerrill\w*|coup|rights|campaign|boycott|insurrection|mutiny|unrest|march|activis\w*)\b')
_STRIKE = _R(r'\b(?:air)?strikes?\b')
_MILITARY = _R(r'\b(?:air ?strikes?|airstrikes?|missiles?|drones?|rockets?|bomb\w*|military|attacks?|operation|'
               r'offensive|retaliat\w*|shelling|navy|naval|armed forces|air force|warplanes?)\b')
# a strike on civilians or a civilian place (the ones classed as massacres are under massacres and attacks already)
_CIVILIAN = _R(r'\b(?:civilians?|villagers|war crimes?|hospitals?|schools?|refugee camps?|churche?s?|mosques?|residential|'
               r'apartments?|restaurants?|pizzeria|caf[eé]s?|theat(?:re|er)|migrant cent(?:er|re)|prison|markets?|'
               r'aid workers?|world central kitchen|shelter)\b')
# a war, battle or revolt whose own name or description makes it a pogrom, massacre, murder or terrorist attack (an air
# raid or a shoot-out between armed men stays where it is) ...
_ATTACK_STRICT = _R(r'\b(?:pogroms?|massacres?|murders?|murdered|night of murder|assassinat\w+|hijack\w*|kidnap\w*|'
                    r'hostage-taking|hostage crisis|taken hostage|lynch(?:ing|ings|ed)|lynch mob|terror(?:ist)? attacks?|'
                    r'terrorist action|suicide (?:attacks?|bombings?)|mass killings?|killings? of|mass murder|arson attacks?|'
                    r'mass shootings?|shootings? of)\b')
# ... unless there was fighting too: a battle, raid or siege in which people were also massacred stays a battle, a
# protest a protest
_FIGHT = _R(r'\b(?:battles?|sieges?|raids?|operation|capture|expedition|invasion|wars?|campaign|missions?|'
            r'fight(?:s|ing)?|assault|insurgen\w+|offensive|counter-?terror\w*|commando|rising|uprisings?|revolts?|'
            r'rebel\w*|conflict|rescue|contain|protests?|riots?|demonstrat\w*|rall(?:y|ies)|march(?:es)?|unrest|coup|'
            r'insurrection|mutiny|strikes?)\b')
_BOMBING = _R(r'\b(?:bombings?|bombardment|shelling)\b')
_LABOUR = _R(r'\b(?:general strike|hunger strike|strikers?|labou?r|workers?|unions?|wages?|miners?|employees|walkout|'
             r'lockout)\b')


# a coup or a plot classed as a war, an attempted coup classed as a battle (not one named a war, battle or operation,
# nor one described as an armed conflict)
_COUP = _R(r'\bcoups?\b(?! de main)|\bputsch\b|\bconspirac(?:y|ies)\b|\bplots?\b')
_COUP_TRY = _R(r'\bcoup(?: d\W?[ée]tat)? attempt|\battempted (?:military )?coup|\bputsch\b')
_NOT_COUP = _R(r'\bconflicts?\b|\bcivil war\b|\bwar between\b|\binsurgency\b')
_WAR_NAME = _R(r'\bwars?\b')
_FIGHT_NAME = _R(r'(?:battle|siege|operation|raid)\b')


def military_strike(name, desc=''):
    """A "strike" in an event's name that is an attack from the air or by missiles, not workers' strike."""
    s = f'{name} | {desc}'
    return bool(_STRIKE.search(name) and (_MILITARY.search(s) or re.search(r'\bstrikes? (?:on|against)\b', name, re.I))
                and not _LABOUR.search(s))


def retype(e):
    """The type a Wikidata item should have where its classes mislead, read from its own name and description, or
    None. Records made from year articles (yp...), people, rulers and states are typed otherwise."""
    if not re.match(r'Q\d+$', e['i']):
        return None
    t, name, desc = e['t'], e['l'], e.get('d') or ''
    s = f'{name} | {desc}'
    strike = t in ('revolt', 'battle') and military_strike(name, desc)
    if strike or t in ('war', 'battle') and _BOMBING.search(name):
        if _CIVILIAN.search(s):
            return 'violence'     # a strike on civilians or a civilian place, as those classed so
        if strike and t == 'revolt':
            return 'battle'       # an air or missile strike is not a strike of workers
    if t in ('disaster', 'other', 'founding') and (_ATTACK_NAME.search(name) or _ATTACK_DESC.search(desc)) \
            and not _NOT_ATTACK.search(s):
        return 'violence'         # a deliberate killing, attack or hijacking is not a disaster
    if t in ('war', 'battle', 'revolt') and _ATTACK_STRICT.search(s) and not _FIGHT.search(s) \
            and not _NOT_ATTACK.search(s):
        return 'violence'         # nor is a pogrom or a murder a war
    if t == 'war' and _COUP.search(s) and not _WAR_NAME.search(name) and not _NOT_COUP.search(desc) \
            or t == 'battle' and _COUP_TRY.search(s) and not _FIGHT_NAME.match(name) and not _NOT_COUP.search(desc):
        return 'revolt'           # a coup, a coup attempt or a plot is not a war (as the coups classed so)
    if t == 'revolt' and _ARTS.search(s) and not _NOT_ARTS.search(s):
        return 'culture'          # a movement in the arts or in thought, not a protest
    if t in ('politics', 'battle', 'war', 'revolt', 'other') and not e.get('wx') and _WORK.search(desc) \
            and not _NOT_WORK.search(desc):
        return 'culture'          # a novel, a comic book, a television series: the publication of a work
    if t == 'other':
        return other_type(e)      # a film festival, a plane crash, a trial: what its description says it is
    return None


# ---- a general event ("other") whose own description or name says what kind of event it was ------------------------
# Wikidata classes the build has no type for (a film festival edition, a plane crash, a trial, a hurricane season, a
# historical period) leave an item "other"; its description, which starts with what the item is, gives the type. Only
# the head of the description counts (its first few words), and only a description from Wikidata (wx: the sentence of a
# year article is not one).
_HEAD = (r'^(?:(?:an?|the) )?(?:\d{3,4}s?(?:[–-]\d{2,4})? |\d+(?:st|nd|rd|th)(?:-century| century)? |'
         r'(?:annual|annually|biennial|international|national|regional|world|european|asian|american|african|ancient|'
         r'former|major|large|deadly|fatal|historic(?:al)?|notable|first|second|third) )*(?:edition of (?:the |an? )?)?'
         r'(?:[\w’-]+ ){0,3}?')
_OTHER_DESC = [
    # (type, head of the description, words that rule it out)
    ('disaster', r'(?:hurricane|typhoon|cyclone|tropical cyclone|storm) season\b', None),
    ('economy', r'(?:trade|price|customs|economic|tariff|currency) war\b|hyperinflation\b|(?:food|adulterated food|meat adulteration|accounting) scandal\b|'
                r'economic bubble\b|economic plans?\b|economic (?:reforms?|liberali[sz]ation|boom|downturn|conflict)\b|'
                r'trade (?:dispute|conflict)\b|'
                r'short squeeze\b', None),
    ('treaty', r'(?:peace )?agreements? between\b|peace agreement\b', None),
    ('epidemic', r'(?:viral )?pandemic\b|lockdown\b', None),
    ('state', r'transfer of sovereignty\b', None),
    ('discovery', r'(?:american |nasa |soviet |russian |european |chinese |indian )?(?:uncrewed |unmanned |crewed |manned |'
                  r'robotic |human )?(?:space ?flight|space|spaceflight|lunar|planetary) (?:missions?|programs?|programmes?|'
                  r'probes?)\b|nasa program\b',
                  r'\b(?:weapons?|military|reconnaissance|spy|cancell?ed|proposed)\b'),
    ('discovery', r'(?:series of )?(?:scientific )?experiments?\b(?! (?:station|farm|theat\w+))',
                  r'\b(?:weapons?|nuclear|bomb\w*|military|thought|social|psycholog\w*|human|medical|prison|unethical|'
                  r'eugenic\w*|children|assimilation)\b'),
    ('founding', r'(?:city|town|village|municipality|borough|county seat) (?:in|and county seat of)\b',
                 r'\b(?:renam\w+|name change|merg\w+)\b'),
    ('war', None, None),        # _OTHER_WAR below: the description must start with the war itself
    ('battle', r'(?:military conflict|battle|naval battle|naval duel|siege|military operation|military campaign|'
               r'military engagement|raid|invasion|offensive)\b',
               r'\b(?:frogs|virtual|video game|proposed|planned|cancell?ed|fictional|musical|philosoph\w*)\b'),
    ('religion', r'(?:catholic youth event|eucharistic miracle|marian apparition|biblical episode|pilgrimage|synod|ecumenical council|'
                 r'church council|papal conclave|canoni[sz]ation|beatification|ecclesiastical trial|'
                 r'event in the (?:new testament|old testament|christian faith)|title for the virgin mary|'
                 r'(?:papal )?encyclical)\b', None),
    ('violence', r'(?:execution|mass execution|public execution|witchcraft trial|witch trials?|witch-hunt|witch hunt|'
                 r'violence|violent event|gang rape|expulsions?|deportations?)\b',
                 r'\b(?:political violence|alleg\w+|case against|lawsuit)\b'),
    ('revolt', r'(?:revolt|uprising|rebellion|riots?|civil unrest|self-coup|coup(?: d.\u00e9tat)?|political upheavals?)\b',
               r'\b(?:art|arts|music|musical|film|literary|fashion|cancell?ed|fictional|video game)\b'),
    ('politics', r'(?:diplomatic relations|bilateral relations|describes the diplomatic relations|trial|show trial|'
                 r'staged trial|war crimes? trial|criminal trial|murder trial|treason trial|military trial|defamation trial|'
                 r'legal case|court case|lawsuit|(?:political |corruption |arms |royal |political-religious )?scandal|'
                 r'political event|political crisis|government crisis|constitutional crisis|(?:presidential )?impeachment'
                 r'(?: proceedings| inquiry| trial)?|arrest|mass arrest|martial law|vote of no confidence|legislation|'
                 r'marriage law|legal recognition|referendum|election|political conference|party congress|'
                 r'(?:security council|general assembly) resolution|(?:u\.s\. )?supreme court case|territorial dispute|'
                 r'border dispute|political controversy|political purges?|military tribunals?|(?:political|diplomatic) '
                 r'incident|crackdown|policy of|abolition of|proposed (?:legislative|legislation|law|bill)|'
                 r'(?:maritime |border |territorial )?dispute between)\b',
                 r'\b(?:sports?|match-fixing|football|f\.?c\.?|racing|formula one|gambling|baccarat|k-pop|tv show|'
                 r'television|overview|physics|mathematic\w*|esperanto|ufo)\b'),
    ('disaster', r'(?:plane crash|aviation accident|aviation incident|aircraft accident|aircraft fire|airliner crash|'
                 r'air disaster|helicopter crash|bus crash|bus accident|bus disaster|coach crash|road accident|road crash|'
                 r'traffic accident|transit accident|vehicle accident|car accident|level crossing disaster|crossing disaster|'
                 r'rail(?:way)? disaster|rail(?:way)? accident|train crash|ferry accident|ship accident|boat sinking|'
                 r'maritime disaster|lifeboat disaster|colliery disaster|mining disaster|mine disaster|mountaineering disaster|'
                 r'building collapse|bridge collapse|canopy collapse|tornado outbreak|wildfires?|wildfire season|'
                 r'fire season|forest fires?|cold wave|heat wave|sea flood|floods?|avalanche|gas leak accident|'
                 r'radiation accident|nuclear accident|launch disaster|engineering accident|civil disaster|disaster|'
                 r'deadliest accident|accident|fire|aircraft crash|airplane crash|crash of an?|avalanches)\b',
                 r'\b(?:ufo|investigation|inquiry|fire and marine|private jet|parade|purposeful|deliberate|intentional|'
                 r'experiment)\b'),
    ('culture', r'(?:film festival|music festival|song contest|festival edition|edition of the (?:festival|parisian salon)|'
                r'edition of the parisian salon|art exhibition|exhibition|exposition|world.s fair|literary award|'
                r'literary prizes?|(?:film|cinema|movie|music|poetry|journalism|photograph\w*|television|tv)(?: and '
                r'(?:film|television|tv|movie|music))? awards?|awards?|prizes?|dance competition|'
                r'music competition(?: edition)?|documenta edition|'
                r'period|historical period|historic period|time period|era|historical era|calendar era|'
                r'archaeological culture|cultural period|cultural movement|golden age|iron age|academic dispute|'
                r'first episode)\b',
                r'\b(?:solar|minimum|inflation|military rule|martial law|revolutionary|clash|hurricane|cyclone|typhoon|'
                r'draft|archery|vuelta|championships?|cold epoch|climat\w*|weather|temperatures?|volcanic|glacial|'
                r'warming|cancell?ed)\b'),
]
_OTHER_DESC = [(t, re.compile(_HEAD + '(?P<k>' + p + ')', re.I) if p else None, _R(x) if x else None)
               for t, p, x in _OTHER_DESC]
_OTHER_WAR = _R(r'^(?:(?:an?|the) )?(?:\d{3,4}(?:[–-]\d{2,4})? |\d+(?:st|nd|rd|th)(?:-century| century) )?'
                r'(?:guerrilla |internecine |civil )?(?:war|armed conflict)\b(?! (?:games?|crimes?|council|department))')
_OTHER_NOT_WAR = _R(r'\b(?:turf|trade|price|customs|economic)\b')
_OTHER_NAME = [
    ('disaster', _R(r'\b(?:hurricane|typhoon|cyclone) season\b|\bvolcanic winter\b|\b(?:cold|heat) wave\b')),
    ('economy', _R(r'\bgold rush\b|\b(?:hyper)?inflation\b|\beconomic miracle\b|^miracle on the\b|'
                   r'\b(?:financial|economic|debt|banking|oil|energy|currency|housing|fiscal|food price|supply chain|coffee|'
                   r'butter|fuel) crisis\b')),
    ('culture', _R(r'\b(?:film festival|music festival|song contest|world.s fair|expo \d{2,4}|exposition|salon of \d{4}|'
                   r'eurovision young (?:musicians|dancers))\b')),
    ('religion', _R(r'^world youth day\b')),
    ('state', _R(r'^(?:dissolution|partition|breakup|break-up) of\b(?!.*\b(?:monaster\w*|abbeys?|chantr\w*|religious|'
                 r'orders?|society|jesuits|templars?|church|parliament|assembly|duma|diet|congress|cortes|company|guilds?|'
                 r'band|marriage)\b)')),
    ('culture', _R(r'^[\w-]+ dynasty of egypt$|^history of (?!.*\b(?:radio|science|technology|medicine)\b)')),
    ('culture', _R(r'^golden age of\b')),
    ('politics', _R(r'^same-sex marriage in\b|^\d+(?:st|nd|rd|th) national congress of the chinese communist party\b|'
                    r'\bcongress of the league of communists\b')),
]
# a general event with no description at all (or only "event"), by its name where it says plainly what happened
_NO_DESC = _R(r'^(?:(?:an?|the) )?(?:\d{1,4}(?:st|nd|rd|th)?(?:-century| century)? )?(?:historical |historic )?event$')
_OTHER_BARE = [
    ('epidemic', _R(r'\boutbreak\b')),
    ('disaster', _R(r'\b(?:disaster|crash|oil spill|slurry spill|fire accident|explosion|poisonings|storm)\b|'
                    r'^sinking of\b|^loss of (?:the )?(?:MV|SS|HMS|RMS|USS|MS)\b|\bfire$')),
    ('war', _R(r'\bdeclaration of war\b')),
    ('treaty', _R(r'\b(?:agreement|treaty)\b|^convention (?:for|of|between)\b')),
    ('politics', _R(r'\btrial\b|\bnational convention\b|\baffair\b|\bdeclaration\b')),
    ('economy', _R(r'\beconomic reform\b')),
    ('culture', _R(r'\bexhibition\b|\bconcert\b|\b(?:award|prize)\b|\bsong festival\b|\besperanto congress\b')),
    ('religion', _R(r'\bmiracle of\b')),
]


# a creative work (its description starts with what kind of work it is), not an event of politics or war
_WORK = re.compile(_HEAD + r'(?:(?:japanese )?light novel|graphic novel|novel|comic book|comics?|manga|anime|short story|poem|'
                   r'painting|photograph|sculpture|film|movie|documentary|(?:reality )?television series|tv series|'
                   r'television film|song|album|video game|board game|opera|ballet|symphony|musical)'
                   r'(?: (?:series|limited series|magazine|convention|industry event))?\b', re.I)
_NOT_WORK = _R(r'\b(?:festival|awards?|prizes?|ceremony|cancell?ed|company|companies|studio|movement|style|school|theat(?:re|er)|'
               r'fire|cinema hall|ship|single-ship|war painting|dynasty|rebellion|revolt|uprising|war|battle|siege|controvers\w*)\b')


_PERIOD = [
    ('violence', _R(r'\bpolitical violence\b|\bstate terrorism\b|\bterror\b')),
    ('politics', _R(r'\b(?:political|politics|dictatorship|direct rule|democrati[sz]ation|liberali[sz]ation|destalini[sz]ation|'
                    r'repression|censorship|constitutional monarchy|reform period)\b')),
    ('religion', _R(r'\bchurch history\b|\bchristianity\b')),
    ('economy', _R(r'\beconomic growth\b|\bcurrency\b')),
]


_CRISIS = _R(r'\b(?:political|government|constitutional|succession|diplomatic|international relations|border|migrant|'
             r'refugee|standoff|conflict between|dispute|territorial)\b')


def other_type(e):
    """The type of a general event ("other") that its own name or description gives, or None."""
    name, desc = e['l'], ('' if e.get('wx') else (e.get('d') or '').strip())
    if re.search(r'\bcancell?ed\b', desc, re.I):
        return None               # it did not take place
    for t, rx in _OTHER_NAME:
        if rx.search(name):
            return t
    if not desc.strip() or _NO_DESC.search(desc):
        if not e.get('wx'):
            return next((t for t, rx in _OTHER_BARE if rx.search(name)), None)
    if _OTHER_WAR.search(desc) and not _OTHER_NOT_WAR.search(desc):
        return 'war'
    # the kind named first wins ("trial and execution" is a trial, "witchcraft trial" a witch trial)
    found = []
    for n, (t, rx, no) in enumerate(_OTHER_DESC):
        m = rx and rx.search(desc)
        if m and not (no and (no.search(desc) or no.search(name))):
            found.append((m.start('k'), n, t))
    t = min(found)[2] if found else None
    if t == 'battle' and re.search(r'\bwar\b', name, re.I):
        return 'war'              # a civil war described as a "military conflict"
    if t == 'culture':            # a period of political violence, of politics, of the church, of growth
        for t2, rx in _PERIOD:
            if rx.search(desc):
                return t2
    if t in ('culture', None) and re.search(r'\bcrisis\b', name, re.I) and _CRISIS.search(f'{name} | {desc}') \
            and not re.search(r'\bsocial conflict\b', desc, re.I):
        return 'politics'         # a political, diplomatic or border crisis
    return t
