---
name: "game-3d-terrain-and-ground"
description: "Build good-looking 3D terrain and ground in browser games (Three.js): heightfields, smooth normals, texture blending without tiling or stretching, LOD chunks, grass and rock scattering, fog and sky. Use whenever a 3D game needs a world or landscape, or when ground looks flat, blocky, tiled, stretched or low-resolution."
---

# 3D terrain and ground

Big open-world games (Far Cry, Horizon, Red Dead, anything on Unreal 5) all build ground the same way. A heightfield gives the shape, several tiling materials are blended on top by rules, detail meshes are scattered over it, and distance is handled with LOD and fog. Their engines are C++ and cannot be copied, but every one of those ideas fits in a Three.js game. This skill is the browser-sized version.

Before writing shader code, check the installed three version in package.json or the import map and read that version's docs. The material and shader APIs changed a lot between releases (WebGLRenderer with GLSL, WebGPURenderer with TSL). Pin the version. The GLSL below shows the math, port it to TSL if the project uses WebGPURenderer.

## Order of work

1. Shape: heightfield with believable large forms.
2. Normals and lighting: smooth, with a sun and shadows.
3. Materials: three or four ground types blended by slope and height.
4. Kill tiling and stretching.
5. Scatter: grass, rocks, trees.
6. Distance: LOD, fog, sky.

Do not start scattering grass on terrain whose shape and lighting are still wrong.

## Shape

- Use 1 unit = 1 metre everywhere. Player capsule about 1.8 tall.
- Height comes from a function `height(x, z)` so terrain, physics and object placement all agree.
- Layer noise: fbm (5 to 6 octaves of simplex noise) for hills, ridged noise for mountains, domain warping (`fbm(p + fbm(p))`) to break the regular look. Multiply by a low-frequency mask so there are flat playable areas and dramatic areas. Pure fbm everywhere looks like lumpy porridge.
- Flatten the ground under buildings and roads, then blend back to the natural height over a few metres.
- Vertex spacing of 1 to 2 metres near the player is enough. Smoothness comes from normals and textures, not from more triangles.

## Normals

Blocky terrain is almost always a normals problem.

- Never use `flatShading` on terrain unless low-poly is the art style.
- Compute normals from the height function with central differences, not per-triangle, so chunk borders match:

```js
const e = 0.5;
const nx = height(x - e, z) - height(x + e, z);
const nz = height(x, z - e) - height(x, z + e);
normal.set(nx, 2 * e, nz).normalize();
```

- Add a detail normal map in the material for close-up bumps.

## Material blending

Three or four materials (grass, dirt, rock, sand or snow), each with albedo, normal and roughness, tiling in world space.

- Blend weights come from rules, not a painted map: rock where slope is steep, grass on flat mid heights, sand near water, snow high up. Add low-frequency noise to each threshold so borders wander.
- Use height-based blending, not a plain linear mix. A linear mix gives a blurry smear. Height blending lets grass sit in the cracks of rock, which is what reads as real:

```glsl
// c = color, h = height from the texture (0..1), w = blend weight
vec3 heightBlend(vec3 c1, float h1, float w1, vec3 c2, float h2, float w2) {
  float depth = 0.2;
  float a = h1 + w1;
  float b = h2 + w2;
  float m = max(a, b) - depth;
  float b1 = max(a - m, 0.0);
  float b2 = max(b - m, 0.0);
  return (c1 * b1 + c2 * b2) / (b1 + b2);
}
```

- Steep slopes stretch top-down textures. Use triplanar mapping on the rock layer:

```glsl
vec4 triplanar(sampler2D t, vec3 p, vec3 n, float scale) {
  vec3 w = pow(abs(n), vec3(4.0));
  w /= (w.x + w.y + w.z);
  return texture2D(t, p.zy * scale) * w.x
       + texture2D(t, p.xz * scale) * w.y
       + texture2D(t, p.xy * scale) * w.z;
}
```

## Killing the tiled look

A repeating grid pattern in the distance is the most common giveaway.

- Sample each texture at two unrelated scales and mix them with low-frequency noise:

```glsl
vec4 untile(sampler2D t, vec2 uv, float n) { // n = slow noise, 0..1
  vec4 a = texture2D(t, uv);
  vec4 b = texture2D(t, uv * 0.37 + vec2(0.31, 0.73));
  return mix(a, b, smoothstep(0.35, 0.65, n));
}
```

- Multiply albedo by a very large-scale color variation (tens of metres) so fields are not one flat green.
- Fade to a larger texture scale with distance.
- For the best result use stochastic or hex-tiling sampling. It costs about three samples per texture.

## Texture settings

- Color textures `SRGBColorSpace`. Normal, roughness and height maps stay linear.
- `wrapS = wrapT = RepeatWrapping`, mipmaps on, `anisotropy = renderer.capabilities.getMaxAnisotropy()`. Missing anisotropy is why ground turns to blur at shallow angles.
- Never `NearestFilter` unless pixel art is the intended style.
- Real photo-scanned textures matter more than any shader trick. Use CC0 sets from Poly Haven or ambientCG at 1K or 2K and compress to KTX2 when shipping.

## Scatter

- Grass, rocks and trees are `InstancedMesh` (or `BatchedMesh` for mixed geometry). One draw call per type, not one mesh per blade.
- Place with a jittered grid, then reject by slope, height and a density noise. Random rotation and scale from 0.8 to 1.3. Tint each instance slightly.
- Grass: only within about 40 to 60 metres, shrinking to zero at the edge so it does not pop. Bend vertices by a sine wave times height for wind. Take the grass color from the ground color under it so the base blends in.
- Sink rocks slightly into the ground and align big ones to the terrain normal.

## Distance

- Split terrain into chunks. Full resolution near the camera, half and quarter further out. Hide cracks between LOD levels with skirts (a strip of triangles hanging down at chunk edges).
- Fog color must match the horizon color of the sky. Exponential fog reads as atmosphere, linear fog reads as a wall.
- A gradient sky or HDRI plus a visible sun direction that matches the directional light.

## Symptoms

- Faceted hills: flat shading or per-triangle normals.
- Checker or grid pattern far away: tiling, apply the untile and macro variation steps.
- Smeared streaks on cliffs: no triplanar.
- Blurry ground at distance: anisotropy off.
- Shimmering ground: mipmaps off, or normal map too strong.
- Muddy transitions: linear blend instead of height blend.
- Seams between chunks: normals computed per chunk instead of from the height function.
- Frame drops when adding grass: individual meshes instead of instancing, or grass drawn too far.

## Rules

- Measure with `renderer.info` before and after. Report draw calls and triangles.
- Look at the result from player eye height, not only from above. Screenshot and check before calling it done.
- Tell the user when a quality step was skipped for performance.