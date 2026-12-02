---
name: "clothing-and-tactical-gear"
description: "Realistic clothing and military gear for game characters in Three.js: modular outfits on one skeleton, fabric materials, wrinkles, body masking, vests, pouches, helmets, straps, secondary motion, dirt and wear, and character variety. Use when dressing soldiers or characters so they look real and distinct."
---

# Clothing and tactical gear

Gear is what makes a shooter character read as a soldier, and it is easier to make convincing than a face. Uses threejs-skinned-characters for attaching and realistic-game-characters for sourcing. Fabric basics are in photoreal-materials-and-pipeline.

## Modular outfit system

- All clothing pieces are skinned to the same skeleton as the body, exported with the same bone names and bind pose.
- Slots: head (helmet, cap, headset), face (mask, goggles), torso under (shirt, combat shirt), torso over (plate carrier, chest rig, jacket), hands (gloves), belt, legs (trousers, knee pads), feet (boots), back (pack).
- Skinned pieces share the body's skeleton instance so one animation drives everything.
- Rigid items (helmet, holster, pouches, radio, knife) are not skinned. Attach them to a bone with an offset.
- Hide what is covered: remove or mask the body skin under clothing. Either split the body into sections toggled per outfit or use an alpha mask texture per garment. This is the standard fix for skin poking through cloth.

## Fabric materials

- Cotton and ripstop: roughness 0.8 to 0.95, fine weave detail normal tiled at high frequency, sheen for soft edge light.
- Nylon webbing and Cordura (vests, pouches, straps): coarser visible weave, roughness 0.6 to 0.75, slight sheen.
- Leather (boots, gloves, holsters): roughness 0.4 to 0.6, crease normals, worn lighter edges.
- Rubber and polymer (knee pads, buckles, helmet shell): matte, fine grain normal, scuffs in roughness.
- Metal bits (buckles, carabiners, zips): small, worn, metalness 1.
- Use a material ID or separate texture regions so each surface type gets its own roughness. One uniform roughness over a whole outfit looks like a plastic figure.

## Wrinkles and folds

- Bake large folds into the mesh and normal map at elbows, knees, crotch, armpits and where gear compresses cloth.
- Memory folds are permanent. Tension folds point toward where the cloth is pulled.
- Optional: blend a second wrinkle normal by joint angle, for example more elbow wrinkles when the arm bends.
- Cloth should bulge slightly around straps and belts. Gear pressing into flat cloth with no deformation looks glued on.

## Gear detail

- Plate carrier: front and back plates, cummerbund, MOLLE webbing rows as geometry or strong normal map, magazine pouches with visible magazine tops, admin pouch, radio with antenna, drag handle.
- Helmet: shell with paint chips, rails, night vision mount, chin strap that actually reaches the chin, headset under or over.
- Belt: holster with pistol, dump pouch, medical kit.
- Slung items: weapon sling on the rifle, backpack straps over the carrier.
- Asymmetry reads as real. Different pouches left and right, a patch on one arm, tape on a strap.
- Use fictional patches and unit marks. Avoid real unit insignia and brand logos.

## Secondary motion

Rigid gear on an animated body looks welded.

- Spring bones: give straps, pouches, antenna, holster, slung weapon and pack a simple damped spring that lags behind the parent bone and settles. A few degrees of motion is enough.
- Loose cloth (scarf, cape, poncho, long coat tails): a small Verlet chain or grid pinned at the top, colliding with a few capsules on the body. Affected by the shared wind.
- Do not simulate full garments. Shirts and trousers rely on skinning plus baked wrinkles.

## Wear and environment

- Dirt gathers at knees, elbows, boots and lower legs. Dust in the folds. Sweat darkening at the collar and under straps.
- Edge wear on helmet and hard gear, frayed strap ends, faded fabric on shoulders.
- Drive dirt, wetness and blood with shader parameters so characters can get muddy, rained on or wounded during a mission. Wet cloth darkens and gets a little glossier.
- Brand-new clean gear looks like a toy. Add some use to everything.

## Variety from few assets

- Mix and match slots to create many soldiers from a small kit.
- Tint fabric through a mask so camouflage and color can change without new textures.
- Vary body height by a few percent and swap heads and headgear.
- Factions need different silhouettes, not just colors: helmet shape, pack size, coat length. Players identify friend and foe by outline first.

## Budgets

- Hero character with full kit: 30,000 to 60,000 triangles, two or three 2K texture sets.
- Common enemies: 10,000 to 20,000 triangles, 1K sets, shared materials across the squad to limit draw calls.
- Merge an outfit's static combination into fewer meshes when it will not change at runtime.

## Review checklist

- Does any skin poke through clothing in a run, crouch and prone pose?
- Does each surface type have its own roughness and weave?
- Do straps and pouches lag and settle when the character stops?
- Is there wear and dirt where it would really collect?
- Can two factions be told apart by silhouette alone?
- Are chin straps, slings and backpack straps actually connected to something?