---
name: "threejs-skinned-characters"
description: "Load, render and dress rigged glTF characters in three.js games on the newest three.js release, as ES modules with no build step: loader setup, cloning, mixers, materials, bone-attached cosmetics and many-player performance."
---

# Skinned glTF characters in three.js

Use with realistic-game-characters (making the assets) and threejs-animation (clip details). This skill covers getting rigged characters into a game and keeping it fast.

## 1. Use the newest three.js

Always build on the newest three.js release. Look up the current version number before starting (npm or the three.js releases page; r186 was current in September 2026) and pin that exact number everywhere. `LATEST_VERSION` below is a placeholder to replace.

No build step is needed. Load three as ES modules through an import map:

```html
<script type="importmap">
{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@LATEST_VERSION/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@LATEST_VERSION/examples/jsm/"
} }
</script>
<script type="module" src="game.js"></script>
```

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import * as SkeletonUtils from 'three/addons/utils/SkeletonUtils.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';
```

If the repo avoids outside scripts, copy the same files into the repo and point the import map at them. Every file must come from the same release.

Pages still on an old global build (for example `three.min.js` r128 with `examples/js` script tags): port the page to the newest release before adding character code. Never load two three versions on one page and never write new code against the old API. The renames that matter here:

- `renderer.outputEncoding = THREE.sRGBEncoding` became `renderer.outputColorSpace = THREE.SRGBColorSpace` (now the default).
- `texture.encoding` became `texture.colorSpace`.
- Add-ons are imports from `three/addons/`, not globals under `THREE.`. `THREE.GLTFLoader` is `GLTFLoader`, `THREE.SkeletonUtils.clone` is `SkeletonUtils.clone`.
- `renderer.physicallyCorrectLights` is gone. Lights use physical units by default, so old light intensities need retuning.
- `THREE.Clock` is deprecated. Use `THREE.Timer`.
- Colours are colour-managed by default. Remove any hand-written sRGB to linear conversion from the old code.

Read the three.js migration guide for the versions being skipped. A helper script that expected a global `THREE` (for example a resolution-scaling script) must be turned into a module that imports three.

## 2. Load once, clone per player

```js
const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);
// Only if the GLBs use KTX2 textures:
const ktx2 = new KTX2Loader()
  .setTranscoderPath('https://cdn.jsdelivr.net/npm/three@LATEST_VERSION/examples/jsm/libs/basis/')
  .detectSupport(renderer);
loader.setKTX2Loader(ktx2);

const [body, anims] = await Promise.all([
  loader.loadAsync('chars/runner.glb'),
  loader.loadAsync('chars/anims.glb')
]);
const clips = Object.fromEntries(anims.animations.map(c => [c.name, c]));

function makeCharacter() {
  // Plain .clone() makes every copy share one skeleton: they all move together or vanish.
  const root = SkeletonUtils.clone(body.scene);
  root.traverse(o => {
    if (!o.isSkinnedMesh) return;
    o.castShadow = true;
    // Culling uses the bind-pose bounds; animated limbs leave them and pop out at screen edges.
    o.geometry.computeBoundingSphere();
    o.geometry.boundingSphere.radius *= 1.6;
  });
  const mixer = new THREE.AnimationMixer(root);
  const actions = {};
  for (const n in clips) actions[n] = mixer.clipAction(clips[n]);
  actions.idle.play();
  return { root, mixer, actions, current: actions.idle };
}
```
Geometry and textures are shared between clones automatically; that is what keeps 12 players cheap. Show the old primitive figure until loading finishes, and keep it as the fallback if loading fails.

## 3. Playing and blending

```js
function play(c, name, fade = 0.2) {
  const next = c.actions[name];
  if (next === c.current) return;
  next.reset().setEffectiveWeight(1).fadeIn(fade).play();
  c.current.fadeOut(fade);
  c.current = next;
}
// Stop foot sliding: match clip speed to movement speed (clipSpeed measured once, in m/s).
c.actions.run.timeScale = groundSpeed / RUN_CLIP_SPEED;
```

Frame time comes from `THREE.Timer`:

```js
const timer = new THREE.Timer();
timer.connect(document); // stops time jumping after a tab switch
// each frame
timer.update();
const dt = timer.getDelta();
mixer.update(dt);
```

For far or off-screen remote players, update every second or third frame with the summed `dt`, so time keeps flowing but costs less.

## 4. Cosmetics

- Rigid items (hats, helmets, glasses, held items) attach to bones:
  ```js
  const head = c.root.getObjectByName('mixamorigHead'); // log bone names once; glTF strips the colon from "mixamorig:Head"
  const hat = hatTemplate.clone();
  hat.position.set(0, 0.12, 0.02);
  head.add(hat);
  ```
  If an attached item comes out 100 times too small or large, the armature still has Mixamo's 0.01 scale: apply scale in Blender rather than compensating in code.
- Items that bend (shirts, jackets, skirts) must be skinned to the same skeleton in Blender. Simplest robust approach: export every outfit inside the character's GLB as separate meshes and toggle `.visible`.
- Colours: clone a material only for the player whose colour differs and set `material.color` (it multiplies the base colour texture). Use a mask texture if only some parts should take the player colour.
- Keep the project's existing cosmetic id scheme (for example numbered items synced as one field); the renderer just maps ids to meshes, bone attachments and colours. Never renumber.

## 5. Making them look right

```js
renderer.outputColorSpace = THREE.SRGBColorSpace; // the default, stated for clarity
renderer.toneMapping = THREE.ACESFilmicToneMapping; // or AgXToneMapping
renderer.toneMappingExposure = 1.0;
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
```
- GLTFLoader sets the colour space on colour maps itself. For textures you load by hand onto glTF models: `tex.colorSpace = THREE.SRGBColorSpace; tex.flipY = false;`.
- Skin: MeshStandardMaterial or MeshPhysicalMaterial, roughness 0.45 to 0.65, metalness 0, normal map. WebGLRenderer has no built-in subsurface scattering; a HemisphereLight with a warm ground colour gives most of the soft look. Do not fake it with emissive, which flattens shading. On WebGPURenderer, check the current docs for the subsurface node material before settling for the fake.
- Cloth: fabric sheen exported from Blender loads through the glTF sheen extension with no extra code.
- Hair cards and eyelashes: `alphaTest = 0.5`, `transparent = false`, `side = THREE.DoubleSide`; add `alphaToCoverage = true` when the renderer has antialiasing on.
- Eyes: separate material with low roughness (about 0.05) for the catchlight.
- On low graphics settings, drop real shadows and keep a blob shadow under each character.

## 6. Performance with many players

- Each skinned mesh costs one draw call per material plus bone updates. 12 players with 1 to 2 materials each is fine; 6 materials each is not.
- Skinned meshes cannot be put in an `InstancedMesh` on WebGLRenderer. Past about 30 animated characters, use an LOD with fewer bones and triangles, or impostors. Check the newest release notes before assuming this limit still holds, especially on WebGPURenderer.
- Measure on the slowest target laptop: `renderer.info.render.calls`, `.triangles`, `renderer.info.memory`. Compare against the game's current numbers before and after.
- When a player leaves: remove `root`, `mixer.stopAllAction()`, `mixer.uncacheRoot(root)`. Do not dispose shared geometry or textures while other clones use them.
- Multiplayer: send state (speed, grounded, action id, cosmetic ids), never bone transforms. Each client picks clips locally.

## 7. Symptoms

| Symptom | Cause |
|---|---|
| Stuck in T-pose | Mixer not updated, or clip track names do not match bone names. Print `clip.tracks[0].name` and a bone name. |
| All copies move together, or only one shows | Used `.clone()` instead of `SkeletonUtils.clone` |
| Character vanishes near screen edges | Bind-pose bounding sphere; enlarge it (section 2) |
| Washed out or too dark | A hand-loaded colour texture without `colorSpace` set, or old manual colour conversion left in after a port |
| Model is black | MeshStandardMaterial with no lights and no environment |
| Lights far too bright or dim after a port | Old intensities tuned before physical light units became the default |
| Tiny or huge | Armature scale not applied in Blender |
| Faces backwards | Model faces -Z; rotate the model's child once, not the game logic |
| Feet slide | `timeScale` not matched to speed, or root motion left in the clip |
| Dark fringes or sorting flicker on hair | Hair set transparent instead of alpha-tested |
| "setMeshoptDecoder must be called" | File compressed with meshopt but decoder not set |
| `THREE.GLTFLoader is not a constructor` | Old global-style code on a module build; import the loader |