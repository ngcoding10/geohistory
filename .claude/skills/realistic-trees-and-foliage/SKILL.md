---
name: "realistic-trees-and-foliage"
description: "Deep guide to realistic trees, bushes and plants in Three.js games: sourcing or generating trees, bark, leaf cards, canopy normals, translucency, wind animation, LODs, impostors, forest placement and undergrowth. Use when building or improving trees and vegetation."
---

# Realistic trees and foliage

Detailed version of the tree section in realistic-nature-rendering. Uses the shared wind uniforms from that skill and grass from realistic-grass.

## 1. Get the tree

- Best: scanned or artist-made glTF trees with LODs. Check Poly Haven (CC0), Sketchfab and Fab licenses.
- Good: generate with a tree library such as ez-tree, or in Blender with the Sapling add-on, then export GLB.
- Never: cones, spheres and cylinders. No shader rescues that silhouette.
- A tree is three parts with separate materials: trunk and branches, leaf cards, and optional small twigs.

## 2. Trunk and bark

- PBR bark texture with a strong normal map, roughness 0.8 to 0.95.
- UVs wrap around the trunk and tile along its height. Real bark features are 2 to 10 cm across.
- Flare the base and add visible roots. Blend the base into the ground with a darker dirt tint and moss near the bottom on the shaded side.
- 8 to 12 sides on the trunk near the camera, 5 to 6 on small branches.

## 3. Leaves

- Each card is a small cluster of leaves from a photo texture with alpha, not a single leaf.
- Material: `alphaTest: 0.5`, `side: THREE.DoubleSide`, no alpha blending. Enable `alphaToCoverage` when MSAA is on for softer edges.
- Preserve coverage at distance. Alpha-tested textures thin out in mipmaps, so trees go bare far away. Scale the alpha up per mip or raise the cutoff tolerance with distance.
- Cards face many directions. Add a few cards that face outward at the silhouette.

## 4. Canopy shading

This part separates real-looking trees from card piles.

- Replace each leaf vertex normal with the direction from the canopy center to the vertex, blended with a little of the true normal. The crown then shades as a soft volume.
- Darken leaves toward the canopy center with vertex color or distance from center. The inside of a tree is dark.
- Translucency: add a warm bright term when the sun is behind the leaf, the same idea as backlit grass.
- Vary leaf hue slightly per card and per tree.
- Roughness about 0.5 with weak specular, so leaves glint a little in sun.

## 5. Wind

Three levels, all from the shared wind uniforms, in the vertex shader.

1. Trunk: bend the whole tree with height squared, slow and small.
2. Branches: each branch sways with its own phase. Store phase in vertex color red and distance from the trunk in green, painted or generated at export.
3. Leaves: fast flutter at card edges, stored in vertex color blue or from UV.

Gusts from the shared scrolling noise must hit grass and trees at the same moment. Bushes use levels 2 and 3 only.

## 6. LODs and impostors

- LOD0 near: full mesh, 10,000 to 30,000 triangles.
- LOD1 mid: fewer, larger leaf cards, 2,000 to 5,000 triangles.
- LOD2 far: billboard impostor. Render the tree from 8 angles into an atlas once and pick the nearest view, or use two crossed quads for cheap cases.
- Crossfade between LODs with dithering instead of popping.
- Draw each LOD of each species with InstancedMesh.

## 7. Forest placement

- 3 to 5 tree models per biome, each with random yaw, scale 0.8 to 1.3 and slight tint.
- Place with clustering: groves and clearings from low-frequency noise, minimum spacing between trunks, no trees on steep slopes or paths.
- Bigger trees in the middle of groves, saplings and bushes at the edges.
- Tree lines at the level boundary plus fog hide the end of the world.

## 8. Undergrowth and ground

- Layer the forest floor: bushes, ferns, tall grass, saplings, fallen logs, stumps, rocks, mushrooms.
- Leaf litter and twig decals or a forest floor texture under trees in place of grass. Grass thins out in deep shade.
- Dappled light: tree shadows on the ground sell the canopy. If real shadows are too costly, project a scrolling leaf-shadow texture from the sun.

## 9. Collision and gameplay

- Trunks get a simple capsule collider. Leaves have none.
- Bushes are concealment, not cover: they block AI sight partly but not bullets. Tag them for shooter-enemy-ai.
- Bullets hitting trunks spawn bark chips and a decal.

## Review checklist

- Does the silhouette read as a specific kind of tree?
- Does the crown shade as a soft volume with a dark interior?
- Do backlit leaves glow?
- Do trunk, branches and leaves move at different speeds in the same gust?
- Do distant trees keep their fullness?
- Is the ground under the trees layered, or bare?
- Are draw calls per species and LOD, not per tree?