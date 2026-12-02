---
name: "cinematic-lighting-and-grading"
description: "Cinematic lighting and post-processing for Three.js games: key, fill and rim light, motivated sources, baked lightmaps, light probes, shadow budgets, volumetric looks, exposure, LUT color grading, bloom, depth of field, grain and per-level color scripts. Use when a scene is technically lit but looks flat, gamey or not like a film."
---

# Cinematic lighting and grading

The base setup (HDRI, sun, tone mapping, shadows, ambient occlusion) is in photoreal-materials-and-pipeline and game-3d-buildings-and-lighting. This skill is about making that setup look directed. Sky and weather are in weather-sky-and-atmosphere.

## Think in contrast

Flat lighting has the same brightness everywhere. Cinematic lighting has pools of light, real darkness and a clear subject.

- Squint at a screenshot or view it in grayscale. The important thing (path, enemy, objective) should be the area of highest contrast.
- Aim for a full range: some true darks, some bright highlights, most of the image in the middle.
- Light less. Remove fill until shapes have a light side and a shadow side.

## Light roles

- Key: the main source that defines form and casts the main shadows. Sun, a window, a strong lamp.
- Fill: soft low light that keeps shadows readable. Sky light, bounce, environment map.
- Rim: light from behind that separates characters from the background. Vital for dark uniforms against dark walls.
- Practical: visible sources in the scene such as lamps, screens and fires.
- Every light should be motivated. The viewer should be able to point to where it comes from.

## Color contrast

- Warm against cool is the most reliable look: warm sun with blue shadow fill, orange lamps in a blue night, fire against cold moonlight.
- Keep one dominant temperature and use the opposite as an accent.
- Colored light is stronger than colored textures for mood. Keep albedos fairly neutral and let lights carry color.
- Reserve one saturated color for gameplay meaning, such as red for danger or the accent that marks the way.

## Baked lighting

Bounced light is what makes interiors look real, and real-time engines in the browser cannot compute it live.

- Bake lightmaps in Blender (Cycles) for static geometry: unwrap a second UV set without overlaps, bake diffuse lighting including bounces to a texture, export, and assign it as `lightMap` on the material. In old Three.js builds the lightmap reads the `uv2` attribute. In newer builds set the texture's `channel`.
- Baked ambient occlusion in `aoMap` is a cheaper step that already helps a lot.
- Dynamic objects and characters moving through baked scenes need matching light: place light probes or sample a few probe colors along the path and apply them as ambient light.
- Keep one or two real-time shadow-casting lights for moving shadows and combine with the bake.

## Shadow budget

- One sun with cascaded shadow maps outdoors.
- Indoors, one or two spot lights with shadows near the player. All other lights cast none.
- Fake the rest: baked shadows, blob or capsule shadows under characters, dark decals under furniture.
- Soft shadow edges that widen with distance from the caster look more real than uniformly sharp ones.

## Volumetric look

- Light visible in air gives depth: fog near lamps, shafts through windows, haze in large rooms.
- Cheap version: additive cone meshes on spotlights with soft falloff and noise, plus dust particles.
- Depth fog tinted toward the key light color separates foreground from background.

## Exposure

- Set exposure per area. Interiors need higher exposure than sunlit exteriors.
- Eye adaptation: when the player moves between dark and bright areas, interpolate exposure over 1 to 2 s. Stepping out of a dark building into blinding light that settles is a strong cinematic cue.
- Let bright windows blow out a little when inside, and interiors fall dark when outside.

## Post-processing chain

Order matters. Using EffectComposer or the pmndrs postprocessing library:

1. Scene render in linear HDR.
2. Ambient occlusion.
3. Bloom, with a high threshold so only bright sources glow. Low intensity.
4. Tone mapping (ACES or AgX).
5. Color grading with a LUT.
6. Vignette, light.
7. Film grain, very light, animated.
8. Antialiasing if not already handled.

Optional, used with restraint: chromatic aberration at the frame edges only, lens dirt on bloom, motion blur. Depth of field belongs in cutscenes, aiming down sights and menus, not general gameplay.

## Color grading

- Grade with a 3D LUT. Author it by taking a screenshot into an image editor, adjusting it with a neutral LUT strip attached, and exporting the strip. Three.js examples include LUT loaders and a LUT pass.
- Common film looks: lifted cool shadows with warm highlights, slightly reduced saturation, gentle contrast curve.
- Military shooters lean desaturated with one warm accent. Avoid crushing everything to brown and gray.
- Grade after lighting is right. A LUT cannot fix flat light.

## Color script

- Give each level or act its own palette and time of day, and plan them as a sequence: cold blue dawn insertion, harsh white midday assault, orange dusk, green-tinted night vision.
- Change the grade at story beats. A fade into a different LUT marks a shift in mood.
- Write the palette in the art guide from game-art-direction so assets and lights follow it.

## Cutscene lighting

- Add lights just for the shot: a soft key at 45 degrees to the face, a rim from behind, an eye light.
- Narrower FOV (35 to 50 mm equivalent), shallow depth of field, letterbox bars.
- Remove them when gameplay resumes.

## Review checklist

- In grayscale, does the eye go to the right place?
- Is there real darkness and a clear key direction?
- Do characters separate from the background?
- Is there a warm and cool contrast?
- Does bounce light exist indoors, by bake or probes?
- Does exposure adapt between inside and outside?
- Is every post effect subtle enough that turning it off is only just noticeable?