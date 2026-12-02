---
name: "game-vfx-and-lighting"
description: "Visual effects, lighting and post-processing for 2D games: particles, glow, shadows, day and night, weather, water, explosions, trails, screen transitions, CRT or retro filters. Use whenever adding or tuning an effect in a game repo, or when a scene looks flat, static or lifeless."
---

# Game VFX and lighting

`game-visual-design` sets the base look (palette, sprites, crisp rendering, basic hit feedback). This skill is the layer above it: the effects that make a scene feel alive and lit. Every effect here costs frame time, so each section says how to keep it cheap. The default target is HTML5 Canvas 2D in vanilla JavaScript. In WebGL or an engine, do the same things with shaders or the engine's particle and light systems.

## 1. Rules for every effect

- An effect must communicate something: an impact, a danger, a reward, a mood. Decoration that hides gameplay is a net loss. The player, enemies and hazards must stay readable through any effect.
- Stay inside the game's palette and pixel grid. A smooth gradient glow on top of pixel art looks pasted on. Quantize effects to the same pixel size by drawing them at internal resolution.
- Layer order matters. Typical order from back to front: background, background effects, world, entities, foreground effects, lighting overlay, HUD, full-screen transitions. Keep the HUD outside lighting and shake.
- Put every effect's numbers (count, lifetime, speed, colors) in data, and give effects an intensity setting the player can lower. Flashing and strong shake need an off switch.

## 2. Particle system

Build one general emitter and describe each effect as data, instead of writing custom code per effect.

- Pool particles in preallocated arrays (typed arrays for large counts). Never allocate per particle per frame. Remove by swapping with the last live particle.
- Per particle: position, velocity, life, max life, size, color index. Per effect config: count, spread angle, speed range, gravity, drag, life range, size over life, color over life.
- Draw as `fillRect` squares or small pre-rendered sprites. Group by color so `fillStyle` changes rarely. Avoid `arc`, gradients and per-particle `globalAlpha` for large counts. For fading, step through a few palette colors over life instead of changing alpha.
- Set a global cap (a few hundred on Canvas 2D is a safe start) and drop the oldest when full.
- Small counts go a long way: 4 to 8 for dust, 8 to 16 for a hit, 20 to 40 for an explosion.

Recipes:

- Dust: few particles, low speed, slight upward drift, short life, on landing, turning and wall slides.
- Sparks: fast, narrow spread away from the impact, gravity, very short life.
- Explosion: one bright flash frame, a fast ring of sparks, slower smoke that rises and darkens, optional debris with gravity.
- Pickup: burst outward then a short pull toward the HUD counter.
- Trail: emit one or two particles per step behind a fast object, no velocity, short life.
- Ambient: slow drifting motes, falling leaves, embers. Spawn only inside the camera view.

## 3. Lighting on Canvas 2D

- Darkness with lights: render a dark overlay to an offscreen canvas at internal resolution, cut holes for lights with `globalCompositeOperation = 'destination-out'` using a pre-rendered radial light sprite, then draw the overlay over the world. Pre-render one light sprite per radius and reuse it. Do not create gradients every frame.
- Colored glow: draw a pre-rendered soft sprite with `'lighter'` (additive) under or over the light source. Additive blending saturates fast, so keep it subtle.
- For a retro look, build the light sprite in 3 or 4 hard bands instead of a smooth falloff, or dither the edge.
- Flicker torches by varying radius slightly with a slow noise, not random per frame.
- Day and night or mood: tint the whole scene with a full-screen color using `'multiply'`, or swap to a second palette. Palette swapping is cheaper and looks more authentic for pixel art.
- Shadows: a dark ellipse sprite under each character is cheap and grounds it in the world. Shrink it as the character rises in a jump.
- Avoid `shadowBlur` and `ctx.filter` in the frame loop. Both are slow. Bake blurred or glowing versions of sprites once to offscreen canvases.

## 4. Environment effects

- Rain and snow: a pooled particle layer with a slight wind slant, plus small splash particles on the ground line. Two depth layers at different speeds add parallax.
- Water: scroll a tile pattern, add a one-pixel animated highlight line at the surface, and offset rows by a sine wave for ripple. A reflection can be the scene above drawn flipped at reduced alpha with a row-by-row horizontal offset.
- Fog and clouds: large pre-rendered sprites scrolling slowly at low alpha. Large transparent draws are expensive in fill rate, so use few.
- Fire: a pooled upward emitter with color over life from light yellow to dark red, plus a flickering light from section 3.
- Palette cycling: rotating a few palette entries animates water, lava and lights with no extra draws if sprites are drawn from indexed data.

## 5. Screen-level effects

- Transitions between scenes: fade through a solid color, iris wipe closing on the player, tile or dither dissolve. Keep them under about half a second and never block input longer than the transition.
- Flash: one or two frames of a light overlay on big events. Keep it rare.
- Retro display filter (scanlines, slight vignette): pre-render the scanline pattern once and draw it as a single overlay at the end of the frame. Make it optional. Curvature and chromatic aberration need per-pixel work and belong in a WebGL shader, not Canvas 2D.
- Slow motion on key moments: scale the simulation step, not the render rate.

## 6. Cost control

Measure frame time before and after adding an effect, following `game-performance`. The usual offenders are full-screen composites every frame, many large transparent sprites, per-frame gradients, and uncapped particles. Render the lighting overlay at internal resolution and scale it up with the rest of the frame. Skip emitters and lights outside the camera. If effects need more than Canvas 2D can give (hundreds of lights, thousands of particles, per-pixel shaders), say so and propose WebGL instead of piling on workarounds.

## 7. Verify

Look at the result running, not only at screenshots, since effects are motion. Check: gameplay elements remain readable at the effect's peak, colors stay in palette, no effect leaks onto the HUD, particles stop spawning off screen, and frame time holds in the worst case (many effects at once). If the game cannot be run in the current environment, say so and list what to watch for.