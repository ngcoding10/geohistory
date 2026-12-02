---
name: "destruction-and-bullet-damage"
description: "Destruction and surface damage for Three.js shooters: bullet hole decals, per-material impacts, breaking glass, pre-fractured props, breachable walls in the Rainbow Six Siege style, debris physics and damage states. Use when the world should react to bullets and explosions."
---

# Destruction and bullet damage

A world that does not react to gunfire feels like a painted set. Hit logic and penetration come from gunplay-and-ballistics. Effects come from explosions-smoke-and-fire. Physics uses Rapier as in game-3d-movement-and-camera.

## Surface material tags

Every collidable surface carries a material tag: concrete, brick, wood, metal, glass, drywall, dirt, grass, water, flesh, cloth. One tag drives the decal, particle effect, sound, penetration cost and debris type. Store it in `mesh.userData` or the collider's user data.

## Bullet holes

- Draw holes as small quads placed at the hit point, aligned to the surface normal, offset about 1 mm, with random rotation.
- Use one instanced mesh per material type with a texture atlas of 4 to 8 hole variations. `polygonOffset` avoids z-fighting.
- Each hole texture has albedo with alpha plus a normal map so the hole looks dented, not printed.
- For curved or uneven surfaces, `DecalGeometry` from the Three.js examples projects onto the mesh. It is slower, so reserve it for large marks like scorch decals.
- Ring buffer of 200 to 500 decals. The oldest fades out.
- Decals on moving objects must be parented to them.

## Impact by material

- Concrete and brick: gray dust puff, small chips falling, crater decal.
- Wood: splinters, lighter exposed wood in the hole.
- Metal: sparks, a sharp ping, shiny dent. Thin metal shows a hole with torn edges.
- Drywall: white powder burst, clean hole, and a matching exit hole.
- Dirt and grass: dirt clod spray, no decal on grass.
- Water: splash column and ring ripple.
- Direct particles along the reflection of the shot around the surface normal, not straight back.

## Glass

1. First hit: crack decal with a hole and radial lines. The pane stays.
2. More hits or a strong hit: swap the pane for pre-fractured shards as physics bodies, with a burst of small glitter particles and a shatter sound.
3. Leave jagged remnants in the frame and shards on the floor that crunch underfoot.

Bulletproof glass only accumulates crack decals and turns cloudy.

## Pre-fractured props

Real-time fracturing is too costly in a browser. Fracture ahead of time.

- In Blender, use Cell Fracture to split a prop into 8 to 30 pieces. Export the intact mesh and the pieces in one GLB.
- At runtime show the intact mesh. On enough damage, hide it, show the pieces as Rapier rigid bodies with convex hull or box colliders, and apply an impulse away from the hit.
- Inner faces of pieces need their own material (raw wood, concrete core, rebar).
- Good candidates: crates, barrels, furniture, vases, monitors, fences, concrete barriers that chip in stages.

## Breachable walls

Siege-style soft walls, kept feasible:

- Build breachable walls from a grid of panels (for example 0.5 m squares) over a stud frame mesh. Bullets punch small holes as decals with penetration. Explosives and repeated damage remove whole panels and spawn panel debris.
- A removed panel updates collision, AI sight and the navmesh link if the opening is large enough to pass.
- Mark clearly which walls are breachable through material and visible construction. Players need to read it.
- Reinforced walls and floors are simply not in the breachable set.
- Doors: wooden doors splinter panel by panel, can be kicked open, or blown off hinges as a single physics body.

## Damage states

For large objects use staged swaps instead of physics simulation.

- Vehicles: clean, damaged (dents, broken glass, smoke), burning, wreck.
- Walls and pillars: intact, chipped with exposed rebar, broken.
- Blend states with decals and vertex-color dirt so swaps are not obvious.

## Debris rules

- Small debris is particles with fake bounce, not physics bodies.
- Cap physics debris at about 50 to 100 active bodies. Put bodies to sleep quickly, then merge them into static scenery or fade them after 10 to 20 s.
- Debris must never block the player. Use a collision layer that pushes aside or does not collide with characters.
- Keep gameplay-critical cover indestructible, or make its destruction a deliberate design choice.

## Explosive reactions

- Explosions apply radial impulse to loose props and debris, break glass in range, scorch surfaces and shake hanging lights.
- Chain reactions (barrels, vehicles) need a short random delay so they do not all fire in one frame.

## Review checklist

- Does every surface type answer a bullet with the right mark, particles and sound?
- Do holes look dented under changing light?
- Does glass crack before it shatters?
- Are breakable and unbreakable things visually distinct?
- Is debris capped and cleaned up?
- Do AI and navigation know when a wall has opened?