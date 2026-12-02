---
name: "explosions-smoke-and-fire"
description: "Realistic 3D explosions, smoke, fire, sparks and dust for Three.js games: layered explosion recipe, flipbook and soft particles, lit smoke, fire and embers, shockwaves, debris, scorch marks, lights, camera shake and performance. Use when adding or improving combat effects in a 3D game."
---

# Explosions, smoke and fire

For 2D effects use game-vfx-and-lighting. This skill is the 3D shooter version. Timing principles come from motion-principles-and-review.

## Particle system basics

- One GPU-friendly system: instanced camera-facing quads with per-instance position, velocity, age, size, rotation and flipbook frame. Update in the vertex shader from spawn time where possible.
- Pool everything. Never create meshes or materials when an effect fires.
- Flipbook textures: real smoke and fire come from filmed or simulated sprite sheets (8 by 8 frames is common). Blend between adjacent frames to smooth playback. Source CC0 sheets or render them in Blender or EmberGen.
- Soft particles: fade a particle where it nears scene geometry by comparing with the depth texture. This removes the hard line where smoke cuts the ground.
- Sort alpha-blended particles back to front. Additive particles (fire, sparks) need no sorting.

## Lit smoke

Unlit gray sprites are the main reason smoke looks fake.

- Tint smoke by the sun color on the side facing the sun and by sky color in shadow. A simple version uses the sprite's UV as a fake sphere normal.
- Better: flipbooks with a matching normal or six-way lighting map.
- Light smoke from inside with the color of nearby fire or muzzle flashes.
- Smoke darkens and thins with age. It rises, slows, then drifts with the shared wind.

## Explosion recipe

An explosion is 8 layers on a timeline. Missing layers make it feel weak.

1. Flash: a white-yellow additive sprite and a strong point light for 2 to 3 frames.
2. Fireball: flipbook fire expanding fast, orange to dark red, gone in 0.3 to 0.6 s.
3. Shockwave: a quickly expanding ring on the ground or a screen distortion sphere, 0.2 s.
4. Sparks and burning bits: fast additive streaks with gravity, 0.5 to 1.5 s.
5. Debris: a few physics chunks and many small dirt particles thrown outward in a cone away from the surface.
6. Smoke column: dark smoke born inside the fireball, rising and spreading for 5 to 15 s.
7. Dust ring: low, fast, ground-hugging dust expanding outward, lingering.
8. Aftermath: scorch decal, small lingering flames, falling dust from ceilings, embers.

Plus the non-visual layers: camera shake scaled by distance, a brief bloom and exposure spike, sound delayed by distance at 343 m/s, a low rumble, and muffled hearing if very close.

Scale the recipe: a grenade is about 3 m across with a short column. A vehicle or airstrike is larger, slower and longer lasting. Bigger things move slower on screen.

## Fire

- Layers: flipbook flames (additive or premultiplied), a hot core that is brighter and whiter, rising embers, dark smoke above, heat distortion above the flames.
- A flickering point light with noise-driven intensity and slight position jitter. Warm color near 1900 K.
- Fire spreads its light onto nearby surfaces and smoke. Without the light it looks pasted on.
- Scorch and soot on surfaces around long-burning fires.

## Other combat effects

- Smoke grenade: dense white volume that builds over 2 s, holds for 15 to 20 s and drifts with wind. Blocks AI sight.
- Flashbang: white screen fading over 2 to 4 s with a ringing tone and an afterimage of the last frame.
- Dust from footsteps, vehicles, rotor wash and bullet impacts, colored by the ground.
- Tracers and bullet trails through smoke.
- Blood: brief dark mist and small decals, kept restrained.

## Lights

- Dynamic lights are expensive. Keep a small pool of 4 to 8 effect lights and assign them to the newest, nearest effects.
- No shadows from effect lights except hero moments.
- Decay light intensity fast, on a curve, not linearly.

## Performance

- The cost is overdraw: large transparent quads stacked near the camera. Use fewer, larger, better textured particles. Cut count and size when the camera is inside smoke.
- Render heavy smoke to a half-resolution target and composite, if the frame budget needs it.
- Cap total particles and cull effects out of view or far away.
- Test the worst case: several explosions at once near the camera on the target device.

## Review checklist

- Does the explosion have a flash, fireball, shockwave, debris, smoke, dust and aftermath?
- Is smoke lit by the sun and by fire?
- Do particles fade softly into the ground?
- Does the effect light the scene around it?
- Does sound arrive late for distant blasts?
- Does the frame rate survive three explosions at once?