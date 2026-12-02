---
name: "interiors-props-and-clutter"
description: "Realistic interiors and set dressing for Three.js games: modular room kits, trim and wall detail, furniture and props, clutter with instancing, decals for grime and wear, light fixtures, environmental storytelling and prop budgets. Use when rooms or streets look empty, clean, boxy or repeated."
---

# Interiors, props and clutter

Real places are full of small things and signs of use. Empty clean rooms are the clearest mark of a prototype. Building shells and lighting are in game-3d-buildings-and-lighting. Materials are in photoreal-materials-and-pipeline. Layout comes from shooter-level-design.

## Modular kit

- Build rooms from a kit on a grid, for example 0.5 m units with 3 m wall height: wall, wall with door, wall with window, corner, floor, ceiling, stairs, pillar, beam.
- Pieces snap edge to edge with consistent texel density so textures line up.
- Instance every kit piece. A whole building is then a few dozen draw calls.
- Hide the grid: vary with damaged versions, different window types, added pipes and trim, and decals across seams.

## Break the box

A room made of six flat planes looks fake however good the textures are. Add depth where surfaces meet.

- Skirting boards, door frames, window frames with sills, ceiling cornice or exposed beams.
- Recesses and protrusions: alcoves, columns, radiators, vents, pipes, conduit, fuse boxes.
- Ceilings get attention: lamps, ducts, cable trays, tiles with a few missing or stained.
- Floors change: thresholds between rooms, rugs, mats, drains, worn paths.
- Bevel the edges of everything.

## Three sizes of dressing

Dress every space in this order.

1. Large: furniture and structures that define the room's purpose and act as cover. Desks, shelves, beds, machines, vehicles, containers.
2. Medium: things on and around the large items. Chairs, boxes, monitors, lamps, bins, tools, barrels, ladders.
3. Small: clutter. Papers, cups, bottles, cables, books, cans, rubble, leaves, cigarette ends.

Rooms need all three. Most prototype rooms stop after the first.

## Placement rules

- Nothing is perfectly aligned. Rotate props a few degrees, push chairs out, leave a drawer open.
- Group items in clusters with empty space between. Even spacing looks artificial.
- Things gather at edges and corners: debris against walls, leaves in corners, stacks beside doors.
- Gravity and use: objects lean, sag, pile and fall where people would leave them.
- Keep walking routes and combat lines clear. Clutter belongs outside the paths set in the blockout.

## Decals

Decals remove the clean computer look for very little cost.

- Grime where surfaces meet: dark gradient along floor edges and in corners.
- Water: drip streaks under windows and pipes, ceiling stains, damp patches.
- Wear: scuffed floor paths, chipped paint on door edges and corners at hand and foot height, scratches around locks.
- Human marks: posters, notices, graffiti, signage, tape, footprints. Use original or CC0 art, never real brand logos.
- Combat damage: bullet holes, scorch marks, blood, broken plaster.
- Use instanced quads with `polygonOffset` and an atlas, as in destruction-and-bullet-damage.

## Light fixtures

- Every light in an interior has a visible source: ceiling lamp, strip light, desk lamp, window, screen, fire.
- The fixture has an emissive material bright enough to bloom slightly, and a matching light placed just below or in front.
- Mix states: some lights off, one flickering, one fallen and lighting the floor at a low angle.
- Windows cast shafts of daylight with dust. Night scenes use pools of light with darkness between.

## Storytelling

Props explain what happened here without text.

- Decide the story of each room in one line: abandoned in a hurry, lived in for weeks, used as a field hospital, ransacked.
- Then dress to it: overturned chair and a cold meal, sleeping bags and ration packs, stretchers and bandages, emptied drawers.
- Signs of a fight before the player arrives: barricades, shell casings, scorch marks.
- Hint at what is ahead: drag marks toward a door, lights on in one building.

## Exterior set dressing

- Streets: vehicles, bins, street lights, signs, fences, cables overhead, kerbs, drains, manhole covers, patched road surface.
- Edges between ground types are never straight lines: weeds through cracks, dirt spilling onto the road, puddles.
- Rubble piles as mesh plus scattered instanced pieces around them.
- Vegetation reclaiming things: grass along walls, ivy, saplings.

## Sources and budgets

- CC0 props from Poly Haven and similar libraries. Check licenses on Sketchfab and Fab.
- Hero props near the player path: 1,000 to 5,000 triangles. Background props: 100 to 500. Clutter: under 100 each.
- Share a few texture atlases across many props so they batch.
- Instance repeated props and merge static clutter per room into one mesh.
- Collision: boxes on large and medium props only. Small clutter has none, or is kicked aside as simple physics props in limited numbers.
- LOD or hide small clutter beyond 20 to 30 m.

## Review checklist

- Do walls meet floors and ceilings with trim, or as bare plane edges?
- Does each room have large, medium and small dressing?
- Is anything perfectly aligned or evenly spaced that should not be?
- Is there grime in corners and wear where people touch and walk?
- Does every light have a visible source?
- Can the room's story be told in one sentence from looking at it?
- Are paths and cover from the blockout still clear?