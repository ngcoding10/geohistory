---
name: "realistic-faces-skin-and-hair"
description: "Realistic human heads for Three.js games: skin shading and texture maps, pores and micro detail, eyes, teeth, hair cards, facial hair, facial animation with morph targets, blinking, eye movement and avoiding the uncanny valley. Use when character faces look like plastic, dolls or dead-eyed."
---

# Realistic faces, skin and hair

Deeper version of the skin section in photoreal-materials-and-pipeline. Use realistic-game-characters for sourcing and budgets and threejs-skinned-characters for loading.

## Be honest about the target

Faces are the hardest thing in real-time graphics. People spot small errors at once. Choose deliberately:

- Helmets, masks, goggles and balaclavas hide most of the face. Tactical shooters use them partly for this reason. It is the most reliable way to look good.
- Visible faces need scanned or professionally sculpted heads. A generic head with a painted texture lands in the uncanny valley.
- Good sources: scanned heads on Sketchfab or Fab (check licenses), MakeHuman and similar open character generators for a base.

## Skin maps

- Albedo: from scans, with color zones. Redder cheeks, nose and ears. Yellower forehead. Bluer or grayer around the eyes and jaw stubble area. No baked shadows or highlights.
- Normal: sculpted forms and wrinkles, plus a second tiling micro-normal for pores, visible only within a couple of meters.
- Roughness: 0.35 to 0.6, lower on forehead, nose and lips (oilier), higher on cheeks. Never constant.
- Specular is weak. Skin is not metal and not glossy plastic.
- Optional: thickness map for ears and nostrils to drive translucency.

## Skin shading

Three.js has no built-in subsurface scattering. Approximate it.

- Soften and warm the shadow edge: inject wrap lighting with a red tint at the terminator through `onBeforeCompile`.
- Backlit ears and fingers: add a red translucency term using the thickness map when light comes from behind.
- Two specular lobes if writing a custom shader: a broad soft one and a tighter oily one.
- Sweat or rain: lower roughness and add small droplet normals.
- Without good lighting none of this shows. Faces need a key light, soft fill and a rim light.

## Eyes

Eyes decide whether a face is alive.

- Two meshes per eye: the eyeball with iris texture, and a clear cornea shell bulging over the iris with very low roughness so it carries a sharp highlight.
- A soft dark gradient at the top of the eyeball where the lid shadows it. A fully lit white eyeball looks like a toy.
- A thin wet line mesh along the lower lid.
- Eyeballs are not pure white. Use a slightly gray, pinkish white with faint veins.
- Always keep a highlight in each eye. In cutscenes add a small light for it.

## Eye and lid motion

- Blink every 2 to 6 s at random, 0.1 to 0.15 s closed, sometimes double. Blink on large gaze shifts.
- Eyes move in fast jumps (saccades) every half second or so by a degree or two. They never glide and never stay frozen.
- Look-at: eyes lead, then the head follows, then the torso. Limit eye rotation to about 30 degrees.
- Upper lids follow the vertical gaze.

## Mouth and teeth

- Teeth and tongue are separate meshes, darker than expected because the mouth is in shadow. Bright teeth glow unnaturally.
- Lips are smoother and slightly glossier than surrounding skin.

## Hair

- Hair cards: strips with alpha textures of many strands, layered from scalp outward. `alphaTest` with `alphaToCoverage` when MSAA is on, or dithered alpha.
- A base cap mesh under the cards painted with hair color hides the scalp.
- Shading: anisotropic highlight along the strand direction if writing a shader, otherwise roughness about 0.5 with the normal map following strand flow. Darker at the roots, lighter at tips.
- Short military haircuts, shaved heads and hats are much easier than long hair. Prefer them.
- Beards and stubble: a stubble texture and normal for short growth, cards for longer beards. Eyebrows and lashes are small cards and matter a lot.

## Facial animation

- Use morph targets (blend shapes). The ARKit set of 52 shapes is a common standard that many characters ship with.
- Speech: map audio phonemes to about 10 to 15 mouth shapes (visemes) and blend between them. Include jaw bone motion.
- Expressions are asymmetric and involve the whole face. A smile that does not reach the eyes looks false.
- Layer subtle idle motion at all times: breathing, small brow and lid shifts, swallowing.
- In gameplay, a few states are enough: neutral, alert, aiming strain, pain, shouting, dead (slack jaw, half-closed lids).

## LOD

- Near (cutscenes, close allies): full maps, micro detail, eye meshes, morph targets.
- Mid (combat range): one material, no micro normal, simple eyes, a few morphs.
- Far: no facial animation at all.

## Review checklist

- Is there a highlight in each eye and shadow under the lids?
- Do the eyes blink and make small jumps?
- Does roughness vary across the face?
- Are the shadow edges on skin warm and soft?
- Is the hairline believable with no visible card edges?
- Would a helmet or mask look better than the current face? If yes, use one.