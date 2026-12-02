---
name: "mud-and-splashes"
description: "Realistic mud, wet dirt and liquid splashes for Three.js games: mud materials by wetness, deforming footprints and tire ruts, puddles in mud, water and mud splash particles from steps, vehicles, bullets and explosions, spatter on characters, vehicles and the camera, and squelching audio. Use when adding mud, dirty water or splash effects."
---

# Mud and splashes

This skill is written from knowledge and has not been run in a test scene yet. It builds on realistic-water (clean water), rain-and-night-missions (wetness and ripples), explosions-smoke-and-fire (particle system) and game-3d-terrain-and-ground (terrain blending).

## Mud as a range, not one material

Drive ground from two values per point: how much soil, and how wet.

| State | Color | Roughness | Surface |
|---|---|---|---|
| Dry dirt | light tan-brown | 0.9 to 1.0 | cracked, dusty, sharp detail |
| Damp soil | darker brown | 0.7 to 0.85 | clumpy, firm |
| Wet mud | dark brown, slightly saturated | 0.25 to 0.45 | smooth lumps, glossy highlights |
| Slop | dark, thin film of water on top | 0.05 to 0.15 | nearly flat, mirror-like in patches |
| Standing muddy water | opaque brown | 0.03 | flat, see realistic-water with a murky body color |

- Blend between states with a wetness mask from rain, proximity to water and low spots.
- Wet mud is glossy but lumpy: keep a strong low-frequency normal map and remove the fine grain. The shine with bumps is what reads as mud instead of chocolate or plastic.
- Metalness is always 0.
- Puddles form in the lowest parts of the height detail. Use the height map itself as the puddle mask so water sits inside ruts and footprints.
- Mix in stones, straw, leaves and twigs so it is not a uniform paste.

## Blending with other ground

- Height-based blending at borders: mud fills the low parts of grass, gravel or cobbles first, so stones poke through.
- Grass thins and yellows before it meets mud, with trampled blades at the edge.
- Paths and vehicle routes are muddier than their surroundings. Paint a wear mask along them.
- Mud dries lighter at the edges of a patch and stays dark in the middle.

## Footprints and ruts

Mud must remember what crossed it.

- Deformation texture: a top-down render target (for example 1024 pixels covering 40 m) that follows the player, storing depth pressed into the mud. Each step stamps a boot-shaped depression. Tires draw continuous strips.
- The ground shader reads it to lower the surface (vertex displacement if the mesh is dense enough, otherwise normal and parallax only), darken the pressed area, and raise the rim slightly where mud is pushed aside.
- When the texture scrolls with the player, shift its contents so marks stay fixed in the world.
- Pressed areas fill with water when wetness is high: lower roughness inside deep marks.
- Marks fade slowly in heavy rain and persist when dry.
- Cheap fallback: footprint and tire decals with a normal map, in a ring buffer.
- Characters sink a few centimeters. Lower the foot IK target by mud depth and slow movement by 10 to 30%.

## Splash anatomy

A splash is layered like an explosion, small and fast. Build one recipe and scale it.

1. Crown or sheet: a short flipbook sprite or a ring of stretched particles thrown up and outward at the moment of impact.
2. Droplets: 10 to 40 small particles on ballistic arcs with gravity, stretched along their velocity.
3. Ring ripple on the surface, expanding and fading (water and slop only).
4. Mist: a faint short puff for hard impacts.
5. Secondary drops landing with tiny splashes or leaving dark spots.

- Direction: droplets leave along the reflection of the impact direction about the surface normal, spread into a cone. A boot throws mud mostly backward and sideways. A wheel throws a rooster tail back and up along its rotation.
- Scale by impact energy: a footstep is 20 to 40 cm across, a bullet makes a narrow tall column, a grenade or shell throws a wide fan several meters high with clods.

## Water versus mud particles

- Water: bright, partly transparent, picks up sky and lamp highlights. Lit like smoke with strong specular sparkle. Additive or premultiplied blending. Fast, fine, short-lived.
- Mud: opaque dark brown blobs with a small glossy highlight. Alpha-tested or solid, never additive. Heavier, slower, lower arcs, fewer and larger pieces, some thick clods.
- Muddy water: in between, brownish translucent with darker drops.
- Where mud lands it leaves a spatter decal. Water leaves a dark wet spot that dries.

## What triggers splashes

- Footsteps: read the surface tag and wetness under the foot from first-person-body-and-footsteps. Size by gait: walking barely disturbs, sprinting throws mud. Landing from a jump is the biggest.
- Sliding and going prone: a long smear in the deformation texture and a spray along the slide.
- Vehicles: continuous spray from each wheel scaled by speed and wheel slip, heavy ruts, mud flung when wheels spin in place. See ground-vehicles.
- Bullets: tall thin splash in water, short dark spurt and a small crater in mud. See destruction-and-bullet-damage.
- Explosions: a fan of mud and clods, a crater stamped into the deformation texture that fills with water, and mud raining down for a second afterward.
- Rain: tiny splashes everywhere on slop and puddles.
- Bodies and dropped objects falling in.

## Spatter that sticks

Mud on things is as important as mud on the ground.

- Characters: a mud mask on clothing and gear that grows from the boots upward with time spent in mud, jumps up after going prone or sliding, and covers the front or back accordingly. In the mask, color goes to mud brown and roughness follows the wet-to-dry range. See clothing-and-tactical-gear.
- Mud dries: over a minute or two it lightens and roughness rises to 1. Rain or wading washes it off from the top down.
- Vehicles: mud builds up behind wheels and along the lower body, with spray patterns streaking backward.
- Weapons and hands in first person: a few spots and smears after going prone.
- Camera: after a close splash or explosion, a few dark drops on the lens that slide down and fade within 2 to 3 s. Use rarely.
- Walls and props near the action receive spatter decals.

## Wading

- In shallow water or deep mud, movement slows with depth and the step sound changes.
- A wake of ripples follows the legs in water. Mud closes in behind slowly.
- Legs come out darker and wet up to the depth reached.

## Audio

- Mud footsteps: a squelch on contact and a suck on lift, deeper and longer with depth. Several variations.
- Water steps: splash and slosh, scaled by depth and speed.
- Wheels: wet hiss on shallow water, heavy churning in mud.
- Impacts into mud are dull thuds, into water sharp plops.

## Performance

- Pool splash particles and cap the total. Footstep splashes for distant characters can be skipped.
- One deformation target around the player is enough. Characters outside it use decals.
- Cap spatter decals with a ring buffer.
- Avoid stacking large transparent water sprites near the camera.

## Review checklist

- Does mud show a range from dry to slop, with gloss on lumps where wet?
- Do puddles sit in the low spots, ruts and footprints?
- Do feet and wheels leave marks that stay?
- Do splashes have a crown, droplets and a ring, thrown in a believable direction?
- Do mud particles look heavy and opaque, and water bright and fine?
- Does mud end up on boots, clothes, vehicles and walls, then dry or wash off?
- Does stepping in mud sound and feel different from concrete?