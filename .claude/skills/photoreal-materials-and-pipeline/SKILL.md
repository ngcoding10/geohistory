---
name: "photoreal-materials-and-pipeline"
description: "Photoreal rendering setup and PBR materials for Three.js games: brick, concrete, wood, metal, skin, cloth. Use when a 3D game should look realistic like a AAA shooter, or surfaces look flat, plastic, tiled or fake."
---

# Photoreal materials and pipeline

## Where realism comes from

AAA realism is about 40% scanned assets, 40% lighting, 20% post-processing. Clever shader code on primitive shapes with flat colors never gets there. Before writing material code, check these in order and fix the first one that is missing.

1. Scanned or authored PBR texture sets on every surface (albedo, normal, roughness, AO).
2. HDRI environment lighting plus one shadow-casting sun.
3. Filmic tone mapping and correct color spaces.
4. Ambient occlusion, antialiasing, light bloom and grading.

State the honest ceiling to the user: a browser game can reach roughly previous-generation console quality in a small scene. It cannot match a current Call of Duty map, which relies on baked global illumination and hundreds of artists.

## Asset sources

- Poly Haven and ambientCG: CC0 scanned textures, HDRIs and some models. Default choice.
- Sketchfab and Fab: check each license. CC-BY needs credit in the game.
- Never ship textures taken from commercial games.

Use 2K textures on hero surfaces near the camera and 1K elsewhere. Compress to KTX2 (Basis) when the build allows, otherwise WebP or JPEG. Pack AO, roughness and metalness into one ORM texture.

## Renderer setup

Use the newest three.js release. If the page still loads an old build such as r128, port it first instead of writing old-style code: `outputEncoding` became `outputColorSpace`, `texture.encoding` became `texture.colorSpace`, and `physicallyCorrectLights` is gone because lights use physical units by default.

```js
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.outputColorSpace = THREE.SRGBColorSpace; // the default in current three.js

new RGBELoader().load('sky_1k.hdr', (hdr) => {
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromEquirectangular(hdr).texture;
  hdr.dispose();
});
```

- Albedo and emissive textures are sRGB. Normal, roughness, metalness and AO are linear data. Wrong color space is the most common cause of a washed-out look.
- Set `texture.anisotropy = renderer.capabilities.getMaxAnisotropy()` on ground and wall textures.
- Align the directional sun with the sun in the HDRI.
- Post stack in order: ambient occlusion (SAO, SSAO or GTAO), subtle bloom, color grade, SMAA or FXAA, faint film grain.

## Rules for every material

- Use MeshStandardMaterial or MeshPhysicalMaterial only.
- Albedo is never pure black or pure white. Keep it between about 0.04 (charcoal) and 0.9 (snow).
- Metalness is 0 or 1. Values in between are only for transitions like rust over steel.
- Roughness variation is the strongest realism cue. A constant roughness value reads as plastic. Always use a roughness map.
- Keep texel density consistent. A wall at 512 px per meter next to a floor at 128 px per meter looks wrong.
- Break tiling with a large-scale variation texture multiplied over the albedo, vertex color tint, a second detail normal at a different scale, and decals.
- Add wear where it happens physically: dirt in crevices and near the ground, worn edges on corners, drip stains under ledges.
- Bevel hard edges on geometry. Real objects have no perfectly sharp corners, and bevels catch highlights.

## Brick

- Use a scanned set with normal and AO. Mortar must be rougher and lighter than brick faces.
- Size UVs so bricks are real size, about 21 cm by 6.5 cm.
- Wrap bricks around building corners. A texture seam at a corner gives it away.
- Add a grime gradient on the bottom meter, darker staining under window sills, and occasional mismatched bricks through a variation mask.
- Use displacement or parallax only on hero walls near the camera.

## Concrete

- Low-contrast gray albedo, roughness 0.7 to 0.95.
- Sell it with formwork panel lines, tie holes in a grid, hairline cracks and water stains as decals.
- Wet concrete: darken albedo to roughly 60% and drop roughness to 0.2 to 0.4 in puddle masks.

## Wood

- Grain runs along the board. Rotate UVs per plank and offset them so no two planks match.
- Raw wood roughness 0.6 to 0.85. Varnished wood uses MeshPhysicalMaterial with `clearcoat: 1` and `clearcoatRoughness: 0.1` to `0.3`.
- Model gaps between planks as geometry or strong AO. Show end grain on cut ends.

## Metal

- Metalness 1, albedo carries the color (steel about 0.56 gray, gold and copper tinted).
- Metal with no environment map renders black. Always confirm `scene.environment` is set.
- Roughness map with fine scratches and fingerprints. Painted metal is non-metal paint with metal showing only on worn edges.

## Skin

- Three.js has no built-in subsurface scattering. Start from a scanned head or body texture set. Do not paint skin as one flat color.
- Roughness 0.35 to 0.6, lower on the forehead, nose and lips, from a map.
- Add a tiling micro-detail normal for pores at close range.
- Fake scattering by warming the shadow terminator through `onBeforeCompile` wrap lighting, or use the SubsurfaceScatteringShader from the Three.js examples for ears and thin areas.
- Eyes carry the face. Use a separate clear cornea mesh with high gloss so the eye gets a sharp highlight, and add a soft AO ring where the eyelid meets the eye.
- Hair uses alpha-tested cards. Sort them or use alpha-to-coverage with MSAA.

## Cloth

- MeshPhysicalMaterial with sheen for cotton, wool and velvet. `sheen` is a number from 0 to 1, with `sheenColor` and `sheenRoughness` beside it.
- Roughness 0.7 to 1. Tile a weave detail normal at high frequency over a baked wrinkle normal.
- Leather: roughness 0.4 to 0.6 with crease normals and worn lighter edges.
- Do not simulate full clothing in real time. Bake folds into the mesh and animation. Use a small Verlet simulation only for capes, flags and straps.

## Review checklist

- Does every surface have a roughness map and a normal map?
- Is the HDRI loaded, and does the sun match it?
- Are color spaces and tone mapping correct?
- Can any texture repeat be spotted from normal play distance?
- Are edges beveled and is there contact shadow or AO where objects meet?
- Does it hold 60 fps on the target device? If not, cut texture size and post effects before cutting lighting.