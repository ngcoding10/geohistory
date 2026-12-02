---
name: "shooter-level-design"
description: "Level design for campaign and tactical shooters: blockout with real metrics, cover placement, sightlines, lanes and flanks, pacing, guiding the player, encounter spaces, Siege-style interiors, multiplayer map layout and performance sectors. Use when planning, building or critiquing a shooter map or mission level."
---

# Shooter level design

A level that plays well in gray boxes will play well with art. A level that plays badly cannot be fixed with art. Movement values come from tactical-fps-movement, AI needs from shooter-enemy-ai, and visuals from game-3d-buildings-and-lighting and interiors-props-and-clutter.

## Process

1. Write one paragraph: where is this, what is the player doing, what is the memorable moment.
2. Sketch a top-down map with the route, encounters and landmarks.
3. Blockout in gray boxes at real scale. No textures.
4. Play it with real movement, weapons and enemies. Fix layout.
5. Only then build art on top, keeping collision close to the blockout.

## Metrics

Build to the character, in meters. Wrong scale is the top reason levels feel off.

| Element | Size |
|---|---|
| Door | 1.0 to 1.2 wide, 2.1 to 2.2 high |
| Corridor | 1.8 to 3.0 wide |
| Ceiling | 2.7 to 3.2 indoors |
| Low cover (crouch behind, shoot over) | 1.0 to 1.1 high |
| High cover (stand behind) | 1.9 or more |
| Stair step | 0.18 rise, 0.28 run |
| Vault height | 0.5 to 1.1 |
| Mantle height | 1.1 to 2.0 |
| Window sill | 0.9 to 1.0 |

Games run slightly larger than reality because the camera has a wide FOV. Doors and corridors at the upper end of real sizes feel right.

## Cover

- In a combat space, the player should reach new cover within 4 to 6 m of anywhere.
- Mix low and high cover. Low cover lets players and AI shoot over. High cover creates lean and peek play.
- Place cover at angles and staggered depth, not in rows, so there are diagonal moves forward.
- Every strong position has a weakness: a flank route, a grenade angle or an exposed side.
- Cover must look like cover. Solid, thick objects stop bullets. Thin wood and sheet metal do not. Be consistent.

## Sightlines

- Decide engagement range per space: close (under 10 m) for interiors, medium (10 to 30 m) for streets and yards, long (over 40 m) for open ground with sniping.
- Break long sightlines with corners, height changes, vehicles and foliage unless a long one is intended.
- Let the player see an area before fighting in it: an overlook or a doorway view to plan from.
- Limit the number of angles a player can be shot from at once to two or three.

## Routes

- Campaign spaces feel open but channel the player: a main path and one or two flank options that rejoin.
- Wide then narrow: arenas joined by tighter connectors. Connectors give rest and hide loading and performance boundaries.
- Use height: stairs, balconies and rooftops create interesting fights. The high ground should have less cover as a trade.
- One-way drops prevent backtracking and let earlier areas unload.

## Guiding the player

- Light: people walk toward brighter areas. Light the exit.
- Landmarks: a tower, fire or large structure visible from many places gives direction.
- Lines: roads, pipes, cables and walls point where to go.
- Motion: a running ally, a flare, birds or a helicopter pulls the eye.
- Color: one accent color reserved for the way forward and interactable things.
- If playtesters get lost, fix the layout before adding an objective marker.

## Pacing

- Alternate intensity: quiet approach, build-up, fight, release, reward, then a different kind of fight.
- Vary encounter types through the level: ambush, defend a position, push uphill, room clearing, sniping, stealth, chase, vehicle section.
- Introduce a new enemy or mechanic in a safe simple setup, then combine it with others.
- A campaign level has one set piece people will remember. Put it at about two thirds through.

## Encounter spaces

- Enemies need their own cover, at least two entry routes for reinforcements and a flank path to use.
- Give AI obvious positions to hold: windows, balconies, barricades.
- Leave room for the fight to move. A fight in a corridor is a shooting gallery.
- Place ammo and a breather after hard fights.

## Siege-style interiors

- Rooms connect by more than one door, plus windows, hatches and breachable walls.
- Every room has at least two ways in. Defenders cannot watch them all.
- Vertical play: floors above and below with stairs at both ends and breachable hatches.
- Furniture is the cover. Arrange it so each doorway has a risky angle.
- Sound matters: different floor materials tell players where others are.

## Multiplayer maps

- Three-lane layout is the reliable base: left, middle, right, with connectors between lanes.
- Symmetry or carefully balanced asymmetry between team sides.
- Spawns out of sight of enemy positions with at least two exits.
- A full loop of the map takes 30 to 45 s of sprinting for small team modes.

## Performance and collision

- Corners, doors and height changes block views so the engine can skip what is hidden. Plan them at regular intervals.
- Keep collision simple and smooth. Small ledges and gaps that snag the player are bugs.
- Block every place the player can leave the map or get stuck. Test by trying to break out.

## Review checklist

- Was it played as a blockout before art?
- Are doors, cover and stairs at the metric sizes?
- Can a first-time player find the way without a marker?
- Does every strong position have a counter?
- Does intensity rise and fall?
- Do enemies have cover, entries and flank routes?
- Does the player ever snag on collision or escape the level?