---
name: "realistic-game-characters"
description: "Plan and produce more realistic 3D characters for browser games: realism tiers, sourcing, rigging, animation, GLB optimization, budgets and licensing. Use when characters look like toys or primitives and should look more human."
---

# Realistic characters for browser games

The hard part of realistic characters is the art pipeline, not the code. Loading and animating a rigged model is about 50 lines of three.js (see threejs-skinned-characters). Getting a consistent, well-animated, light cast of characters is where the time goes. Settle the tier and the pipeline before writing code.

## 1. Pick the tier

| Tier | Looks like | Feasible in a browser game? | Effort for one person |
|---|---|---|---|
| Stylized-real | Fortnite / Overwatch: believable proportions, PBR materials, mocap, slightly exaggerated shapes | Yes, even with 12 players on school laptops | Days for the first character, then faster |
| Semi-real | Correct anatomy, painted or scanned skin, hair cards, mocap | Yes for a few characters seen at a distance | Weeks; faces need real care |
| Photoreal | MetaHuman class: strand hair, subsurface skin, 100+ facial blendshapes | No. WebGL on school hardware cannot run it at playable frame rates, and file sizes are hundreds of MB | Studio budget |

Default to stylized-real unless the user asks otherwise, and say why: a half-finished semi-real character falls into the uncanny valley and looks worse than a good toy.

## 2. What actually makes a character read as realistic (highest payoff first)

1. Animation. Mocap with weight shifts and no foot sliding. A realistic mesh with stiff or sliding animation looks worse than a toy figure.
2. Proportions and silhouette. Real adults are about 7 to 7.5 heads tall; toy figures are 3 to 4. Necks, shoulders and hands sell it.
3. Lighting. Environment map, ACES tone mapping, sRGB output (game-3d-buildings-and-lighting).
4. Materials. Normal maps and roughness variation. Skin roughness 0.45 to 0.65, metalness 0; shiny skin reads as plastic.
5. Eyes and hair. Eyes get their own glossy material for a catchlight. Hair is either a sculpted solid mesh or alpha-tested hair cards, never fully transparent.
6. A world that matches. Realistic people in a candy-coloured primitive world look pasted in. Change both or neither (game-art-direction).

## 3. Sources (status checked November 2026; recheck before relying on any)

- MPFB 2 (MakeHuman for Blender): free parametric realistic humans with clothes and hair. MakeHuman states that models exported with its official assets are CC0; confirm on its licence page, and note third-party assets carry their own licences.
- Reallusion AccuRIG: free auto-rigger (Windows, free ActorCore account).
- Mixamo: free with an Adobe ID, auto-rig plus a large mocap library. Unmaintained, and its backend has been intermittently unreliable since mid-2025. Download every clip you need and keep copies in the project's asset sources.
- Quaternius Universal Animation Library: CC0, retargetable clips. Its characters are stylized low-poly.
- AI image or text to 3D (Meshy, Tripo, Hunyuan3D and similar): fast for props and bodies, but faces, hands and the topology around joints usually need cleanup before they deform well. Check the free tier's licence for commercial use if the site shows ads.
- Ready Player Me: shut down on January 31, 2026 after Netflix bought it. Do not build on it.
- MetaHuman: far too heavy for the web, and reports on its use outside Unreal conflict; read Epic's current EULA before considering it at all.
- Sketchfab, Fab and similar: licence is per model. CC-BY means visible credit in the game.

## 4. Pipeline (Blender is the hub)

1. Base mesh from one source for the whole cast, so proportions, texel density and style match.
2. Rig. Humanoid in T- or A-pose: AccuRIG or Mixamo. Anything else: Rigify. Use one skeleton for every character in the game, so every animation and every bone-attached cosmetic works on all of them.
3. Animation. Download clips without skin on that shared skeleton (Mixamo: In Place for locomotion). Keep all clips in one `anims.glb`, separate from character meshes.
4. Clean up. Apply all transforms (Mixamo armatures often carry a 0.01 scale), 1 unit = 1 metre, feet at the origin, delete hidden and interior faces. One mesh and one material per character where possible, using a texture atlas.
5. Reduce to budget (section 5). Keep edge loops at shoulders, elbows, knees, fingers and, if the face animates, mouth and eyes.
6. Textures: base colour (sRGB), normal, ORM packed (occlusion R, roughness G, metalness B). 1024 px for players, 512 for crowds.
7. Export glTF Binary (.glb), +Y up, selected objects only, no cameras or lights.
8. Optimize, then check deformation again:
   ```
   npx @gltf-transform/cli optimize in.glb out.glb --compress meshopt --texture-compress webp --texture-size 1024 --simplify false
   ```
   Meshopt and WebP load in current three.js with one decoder import and no wasm build. When texture memory on phones is the limit, use KTX2 textures instead (`--texture-compress ktx2`), loaded with `KTX2Loader` from `three/addons`. Simplify skinned meshes in Blender where you can see the joints, not blind in the CLI.
9. Check in a glTF viewer (gltf-viewer.donmccurdy.com): play every clip, look at elbows, shoulders, hips and fingers at the extremes of each pose.

## 5. Budgets (school laptops, multiplayer)

| | Own player | Other players / NPCs | Crowd |
|---|---|---|---|
| Triangles | 10k to 20k | 4k to 8k | under 2k, or an LOD |
| Bones | up to about 65 | drop finger bones if unseen | 20 to 30 |
| Materials | 1 to 2 | 1 | 1 shared |
| Textures | 1024 | 512 to 1024 | shared 512 atlas |
| File | under 2 MB | under 1 MB | |

Aim for under about 10 MB of character downloads per game, and load them while the menu is up.

## 6. Licensing and likeness

Keep a credits list (source, author, licence, link) in the README. Never use models ripped from commercial games. Do not model real people (classmates, teachers, celebrities) as game characters.

## 7. Honest effort estimates to give the user

- Replace primitive figures with one rigged GLB that idles, runs and jumps: 1 to 3 days, mostly learning Blender export.
- A consistent cast of 6 to 10 characters with cosmetics that fit all of them: 2 to 6 weeks part-time.
- Photoreal: not achievable in a browser game; say so rather than half-attempting it.

## Common mistakes

- Characters from several sources with different proportions and texture detail, so the cast looks like an asset flip.
- A different skeleton per character, so every clip and every hat has to be redone.
- 4K textures and 30 MB uncompressed GLBs.
- Root motion left in locomotion clips, causing foot sliding or rubber-banding (game-3d-movement-and-camera).
- Spending weeks on mesh detail while animation stays stock and stiff.