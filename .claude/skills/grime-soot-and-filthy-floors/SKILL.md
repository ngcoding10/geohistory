---
name: "grime-soot-and-filthy-floors"
description: "Make 3D game surfaces in Three.js dirty in a believable way: grime layers, soot and scorch marks, dirt, stains, spills, tracked-in mud and boot prints, floors that get filthier as the game goes on, debris and trash, with shader layers and a persistent dirt texture. Use when floors, walls or props should look gross, used, burnt or lived-in rather than clean."
---

# Grime, soot and filthy floors

Companion to dusty-weathered-surfaces (dry dust and age), mud-and-splashes (mud and liquid) and destruction-and-bullet-damage (holes and debris). This skill is about dirt as layers and about floors that keep a record of what happened on them. The soot marks, crater scorch, bullet pocks, muddy boot prints carried onto concrete and the persistent track texture below were run in a test scene (damaged brick building on a concrete yard with mud) and work in current Three.js. Spills, trash, mold and blood are written from knowledge.

## A pitfall that cost a real bug

When several materials get different `onBeforeCompile` code from the same function, Three.js can reuse one compiled shader for all of them, because the program cache does not see the difference. In the test scene every wall silently ran the ground shader until this was added:

```js
mat.customProgramCacheKey = () => mode;   // any string that differs per shader variant
```

Set it on every material patched with `onBeforeCompile`. If a dirt effect shows no change at all, check this first.

## Think in layers

Real dirt is several different things stacked. Build each as its own mask so they can be mixed and driven separately.

1. Base wear: scuffs, scratches, faded paint. Changes roughness more than color.
2. Ingrained grime: dark, low-contrast, in crevices and where surfaces meet.
3. Stains: water marks, rust runs, oil, spills. Each has its own color and gloss.
4. Loose dirt: dust, soil, sand, mud. Hides the surface under it.
5. Soot and scorch: black, matte, radiating from where fire was.
6. Debris: rubble, trash, leaves, broken glass. Geometry or decals on top.
7. Fresh marks: footprints, drag marks, splatter. Added during play.

Each layer changes color, roughness and often the normal. Dirt that only changes color looks painted on.

## Where dirt goes

- Gravity and water: streaks run down from sills, pipes, bolts and cracks. Stains pool at the bottom of walls.
- Contact: corners, the line where wall meets floor, around door handles and light switches, along handrails.
- Traffic: floors are cleanest and most polished on the walked path, dirtiest along the edges and under furniture. Doorways collect the most tracked-in dirt on the inside.
- Shelter: places the rain and cleaners do not reach stay dirty.
- Never uniform. Use at least two noise scales, and keep some areas nearly clean for contrast.

## Grime

- Darken and slightly desaturate, about 30 to 60%, with a warm brown-black tint.
- Rising from the ground on walls, fading by 1.5 to 2 m, broken with noise.
- Under ledges and rooflines, with vertical streak noise (stretch the noise lookup strongly along the vertical axis).
- Raise roughness a little. Greasy grime (kitchens, workshops, hand contact) lowers roughness instead and looks smeared.
- Use ambient occlusion or a curvature mask where available so grime finds the crevices by itself.

## Soot and scorch

- Color near black (multiply albedo down to about 5%), roughness to 1.
- Shape: fire rises. Around a burnt window or doorway the mark is narrow below the opening and tall above it. Squash the distance field: scale vertical distance by about 0.4 above the source and 1.7 below.
- Break the edge with two noise scales so it feathers and streaks.
- Explosion scorch on the ground: a dark disc with radial streaks, darkest in a ring just outside the crater, with pale ash and bare chipped surface in the center.
- Drive from a small uniform array of sources (position and radius) so new scorch marks can be added during play.

```glsl
vec3 sd = vWp - uScorch[i].xyz; sd.y *= sd.y > 0.0 ? 0.42 : 1.7;
float sc = 1.0 - smoothstep(0.15, 1.0, length(sd) / uScorch[i].w + (n1 - 0.5) * 0.7);
diffuseColor.rgb *= mix(1.0, 0.05, sc * 0.93);
```

- Soot gets everywhere near a fire: on glass, frames and the ceiling above. Apply it to all materials nearby, not only the wall.
- Smoke staining indoors gathers on ceilings and the top of walls.

## Bullet and blast marks as dirt

- Procedural pocks: divide the wall into cells, give a random share of cells a hole with a dark core and a paler chipped ring, and cluster them with low-frequency noise so they come in bursts.
- Size matters. At 2 to 5 cm the pocks were invisible from a few meters in the test. 4 to 11 cm for bullet strikes and 13 to 36 cm for blast chips read correctly.
- Apply damage after the dust layer, or dust hides it.

## Stains and spills

- Water stains: a darker ring with a paler center, since minerals collect at the drying edge.
- Oil and fuel: dark, very low roughness, with a faint rainbow sheen if writing a custom term. Spreads in smooth blobs and soaks into porous floors as a matte dark patch with a glossy middle.
- Rust runs: orange-brown streaks below metal fixtures.
- Mold and damp: dark green-black speckled patches in corners and low on walls, matte, fuzzy edges.
- Blood, used with restraint: dark red-brown when dry and matte, darker and glossy when fresh. Drag marks and handprints tell a story better than pools.
- Food and drink spills, paint, chemical leaks: each with its own gloss.
- Build stains as decals from an atlas for hand placement, plus a low-density procedural layer for background variation.

## Floors that get filthier

This is what makes a floor feel real over a mission.

- Keep a persistent top-down dirt texture for the play area (a render target, 1024 pixels covering 30 to 40 m gave about 3.5 cm per pixel, enough for boot prints).
- Stamp marks into it with a small orthographic scene. Use different channels for different things: one for pressed footprints in soft ground, one for dirt deposited on hard ground, others for wetness or soot.
- Use max blending for the stamp so repeated steps do not burn out the texture.

```js
new THREE.MeshBasicMaterial({ map: bootTex, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation,
  blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, toneMapped: false });
```

- Carried dirt: when a character leaves mud, set a carry value to 1. Each following step on hard ground stamps a boot print with that strength, then multiplies it by about 0.78, so prints fade out over a dozen steps. Stepping in a puddle washes it off faster.
- The same idea works for blood, water, snow, soot and paint.
- The floor shader reads the texture and blends toward the dirt color, raises or lowers roughness to match the substance, and can use the gradient of the texture as a normal for pressed marks.
- Other things that write to it: explosions (scorch disc), dragged bodies and objects (smears), vehicles (tire lines), dripping wounds or leaks (dots along a path), shell casings and debris landing.
- Traffic wear over time: a slow accumulation channel along common routes darkens and smooths the path.
- Decide what cleans it: rain fades dry dirt and spreads mud, or nothing does and the level ends filthy.

## Debris and trash

Flat dirt needs physical clutter on top to look truly gross.

- Rubble: a mound mesh with loose bricks and chunks instanced over and around it, thinning with distance. Instances rotate freely on the pile and lie flat when alone. Vary size and tint.
- Broken glass: small glittering shards under broken windows, low roughness.
- Trash: paper, cans, bottles, plastic, cardboard, rags. Gathers against walls and in corners, blown by wind.
- Organic: leaves, twigs, mud clods, puddles.
- War and industrial: shell casings, spent magazines, sandbags, wire, oil drums, burnt wood.
- Put a dark contact stain decal under piles so they sit in the scene.
- Place props from interiors-props-and-clutter with the same rules: clusters, edges, nothing aligned.

## Dirt on characters and objects

- A dirt mask on clothing, skin, weapons and vehicles that grows with what they touch: mud from the ground up, soot near fires, dust in dry areas. See clothing-and-tactical-gear and mud-and-splashes.
- Hands and knees get dirty first.
- Props that sit in dirt have a tide line at the bottom.

## Lighting dirty scenes

- Dirt lives in roughness. Light the floor from a low angle so glossy spills, wet prints and matte soot separate. Under flat top light everything dirty turns the same brown.
- Keep some clean reference in frame, such as fresh paint, a new object or bright cloth. Filth reads by contrast.
- Do not crush the scene to black. Dark dirt on a dark surface in dark light is just an unreadable image. Check a grayscale screenshot.

## Restraint and readability

- The player's path, cover and interactable objects must stay readable under the dirt.
- Too many decal types at once looks like noise. Pick two or three kinds of dirt per area that fit its story: mud and rain outside, soot and rubble at the blast site, oil and grime in the garage.
- Budget: decals in a ring buffer, instanced debris, one dirt texture for the area. Dirt layers in the shader cost a few texture lookups each, so share the same noise texture between them.

## Review checklist

- Does each dirty surface change in color, roughness and relief, not color alone?
- Is dirt heavier in corners, at wall bases and under ledges, and lighter on walked paths?
- Do soot marks rise above their source with feathered edges?
- Do characters leave prints that fade over a dozen steps after leaving mud or a spill?
- Is the floor visibly dirtier after a fight than before it?
- Is there physical debris on top of the flat dirt?
- Can the route and the cover still be read in a grayscale screenshot?
- Does every patched material have its own program cache key?