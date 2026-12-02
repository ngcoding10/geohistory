---
name: "game-3d-buildings-and-lighting"
description: "Make 3D buildings, props and scenes look good in browser games (Three.js): modular building construction, bevels and trim, PBR materials, texel density, sun and cascaded shadows, environment light, ambient occlusion, tone mapping, antialiasing. Use whenever adding buildings or structures to a 3D game, or when a 3D scene looks like plain boxes, flat, plastic, washed out or jagged."
---

# 3D buildings and lighting

A box with a brick texture looks like a box with a brick texture. Large games get good buildings from three things: geometry that has depth at the scale of windows and ledges, physically based materials at a consistent resolution, and lighting that gives every surface a shadow, a bounce and a contact with the ground. Lighting is the larger half. A plain scene with good light beats a detailed scene with bad light.

Check the installed three version and its docs before writing renderer, post-processing or shader code. The classic `EffectComposer` belongs to WebGLRenderer. WebGPURenderer has its own post-processing built on TSL nodes. Do not mix them.

## Renderer baseline

Set these before judging anything else. Most "ugly" scenes are missing two or three of them.

```js
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping; // or AgXToneMapping
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
```

- Antialiasing on (`antialias: true`, or SMAA or TAA when using post-processing). Jagged edges are a large part of the blocky look.
- Camera near plane 0.1, far plane only as far as needed. A huge near to far ratio causes flickering surfaces.

## Lighting recipe

1. Sun: one `DirectionalLight` with shadows. Warm and low for mood, never straight down.
2. Sky fill: an environment map from the sky (HDRI or generated sky through `PMREMGenerator`) set as `scene.environment`. This gives every material soft ambient light and reflections. A lone `AmbientLight` makes everything flat.
3. Shadows that hold up over distance: a single shadow map stretched across a big world is blurry. Use cascaded shadow maps (the CSM addon) or make the shadow camera follow the player and cover only about 60 to 100 metres. Tune `bias` and `normalBias` until there is no striping and no detached shadows.
4. Ambient occlusion: darkens corners, the join between wall and ground, under ledges. Use GTAO or SSAO as a post effect, or bake AO into the model. Without it buildings look like they float.
5. Atmosphere: fog matched to the horizon color so distant buildings fade toward the sky.
6. Light bloom on bright sky and emissive windows only. Low strength, high threshold.

Big engines add real-time global illumination (Lumen in Unreal 5) on top. In the browser, the environment map plus AO is the affordable stand-in.

## Building geometry

- Work in metres. Storey height about 3, door 2.1 by 0.9, window sill at 0.9. Wrong proportions read as fake faster than low detail does.
- Build from a modular kit on a grid (wall, wall with window, wall with door, corner, roof edge, roof), 3 or 4 metres wide per piece. Assemble buildings from pieces. This is how large games fill cities.
- Depth is what removes the box look:
  - windows and doors inset 10 to 20 cm with a frame
  - a base plinth and a cornice or roof overhang that stick out
  - ledges between storeys, pilasters at corners
  - roof clutter such as chimneys, vents, parapets
- Bevel hard edges slightly or use a normal map that rounds them. Perfectly sharp 90 degree edges do not catch light and look computer-made.
- Break the silhouette. Vary height, roof shape and setback between neighbours.
- Prefer real models when available. Load glTF (`.glb`) with `GLTFLoader`, compress with Meshopt or Draco, textures as KTX2. CC0 kits exist on Poly Haven, Kenney and Quaternius.

## Materials

- Use `MeshStandardMaterial` or `MeshPhysicalMaterial` with albedo, normal, roughness and AO maps. Albedo only looks like painted cardboard.
- Color maps are sRGB. Normal, roughness, metalness and AO are linear.
- Keep texel density consistent. A wall at 1024 pixels per 3 metres next to a door at 128 pixels per metre looks wrong. Pick one density and scale UVs to it.
- For procedural walls use world-space or triplanar UVs so textures do not stretch when a building is scaled.
- Set `anisotropy` to the max and keep mipmaps on.
- Roughness variation sells a surface more than color does. Nothing real is uniformly rough.
- Add grounding: a darker, dirtier gradient on the bottom half metre of walls, slight per-building tint, and decals (stains, cracks, posters) to break repetition.
- Emissive windows at dusk with a few `PointLight`s near doors, not one per window.

## Performance

- Same module repeated many times means `InstancedMesh`. Mixed geometry sharing a material means `BatchedMesh`. Target a few hundred draw calls at most.
- Merge static geometry per building or per block.
- LOD: full detail near, a simplified shell at mid distance, a single textured box far away. Fade or switch behind fog.
- Only the sun casts shadows. Small props do not need to cast them at distance.
- Dispose geometries, materials and textures when chunks unload.

## Symptoms

- Looks like plain boxes: no inset, no trim, no AO, sharp edges.
- Flat and grey: ambient light only, no environment map, no shadows.
- Washed out or too dark: color space or tone mapping wrong.
- Plastic: uniform roughness, no normal map.
- Jagged edges: antialiasing off or pixel ratio 1.
- Blurry or blocky shadows: shadow camera covers too large an area.
- Striped surfaces (shadow acne) or shadows detached from objects: bias values.
- Buildings float: no AO and no ground dirt at the base.
- Stretched bricks: UVs scaled with the mesh, use world-space UVs.

## Rules

- Fix lighting and renderer settings first, then geometry depth, then materials, then effects.
- Check the scene at player eye height at two times of day.
- Report draw calls, triangles and frame time from `renderer.info` after changes.
- Do not use real brand names, logos or recognisable real buildings as textures.