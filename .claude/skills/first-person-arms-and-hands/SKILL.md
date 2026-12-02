---
name: "first-person-arms-and-hands"
description: "First-person arms, hands and gloves for Three.js shooters: arm rig and mesh, hand poses and grips per weapon, two-hand IK, reload and interaction animation, gloves and sleeves materials, lighting and clipping fixes. Use when the first-person view shows a floating gun or stiff, fake hands."
---

# First-person arms and hands

The arms and weapon are on screen for the whole game and sit closest to the camera, so they get the highest detail in the project. Viewmodel rendering and weapon feel are in realistic-weapons-and-aircraft. Camera motion is in first-person-body-and-footsteps.

## The asset

- A dedicated first-person arm mesh from the elbow or shoulder forward, separate from the third-person body. It is built to look right from the eye, not from outside.
- Budget 15,000 to 30,000 triangles for both arms with 2K textures. Hands need real finger geometry with knuckles and nails or glove seams.
- Rig: full finger bones (three per finger), thumb with correct base rotation, wrist twist bones in the forearm so the wrist does not collapse when it rotates.
- Gloves hide skin shading problems and suit the genre. Prefer gloved hands, with bare fingertips at most.
- Sources: first-person arm rigs on Sketchfab or Fab with animations, or rig a hand model in Blender.

## Scene structure

```
viewmodelRoot (child of camera, receives sway, bob and recoil offsets)
  arms (skinned mesh + skeleton)
    rightHand bone
      weaponSocket (weapon mesh attached here)
```

- The weapon follows the right hand bone. Animations move the hands and the weapon comes along.
- The left hand is placed by IK onto a grip socket on the weapon.
- Magazines, bolts and other moving weapon parts are separate nodes that animation clips or events can move and re-parent.

## Grips and hand poses

- Each weapon defines sockets: right-hand grip, left-hand support position, magazine well, charging handle.
- Author one finger pose per weapon for each hand: fingers wrapped to the actual grip thickness, trigger finger resting straight along the frame and moving to the trigger only when firing.
- Fingers that pass through the weapon or hover off it are the most common flaw. Check each weapon from the game camera.
- The trigger finger pulls on each shot. Semi-auto shots show a visible squeeze.

## Left-hand IK

- Two-bone IK on the left arm: solve shoulder to elbow to wrist so the wrist reaches the weapon's support socket, with a pole target that keeps the elbow down and out.
- Run IK after the animation mixer updates each frame.
- Blend IK weight to 0 during reloads and other clips where the left hand leaves the weapon, then back to 1.
- With IK in place, one set of right-hand animations can serve several weapons of similar shape.

## Animation set per weapon class

- Idle with breathing, walk and sprint poses, aim down sights pose.
- Fire: handled mostly by procedural recoil, plus slide or bolt motion and shell ejection.
- Reload (tactical and empty), draw, holster, inspect.
- Melee, grenade throw, interact (open door, pick up, press button).
- Reloads carry the personality of a weapon. Give each step weight: pull magazine, stow, grab new one, insert with a visible push, slap or rack. Fire animation events for each sound.
- Hands should brace and react: recoil travels into the wrists and forearms, not only the gun.

## Interaction with the world

- For doors, switches and pickups, play a short reach animation with the left hand while the right keeps the weapon, or lower the weapon briefly.
- Use IK to place the hand on the actual handle position.
- Climbing, vaulting and mantling show hands planting on the ledge. Lower the weapon during these.
- Lowered weapon pose near friendly characters and when sprinting.

## Materials

- Gloves: mixed materials with leather palm, fabric back, rubber knuckle guard, stitched seams in the normal map, wear on fingertips and palm.
- Sleeves: fabric weave with wrinkles at the elbow and wrist, a rolled cuff or a watch for detail.
- Bare skin: knuckle wrinkles, veins and tendons in the normal map, nails slightly glossy, hair on the forearm via texture. Follow the skin guidance in realistic-faces-skin-and-hair.
- Dirt, scratches and a little dried mud keep them from looking like mannequin hands.

## Rendering details

- Render arms and weapon in the viewmodel pass with their own FOV of 50 to 60 degrees.
- Light them with the world's environment map and sun. Sample the light level where the player stands so arms darken in shadow and indoors.
- Self-shadowing between weapon and arms adds depth. A dedicated small shadow map for the viewmodel is worth it on desktop.
- Near plane about 0.01 and keep the arms far enough forward that the elbow ends are never visible, including at maximum FOV setting and while leaning or looking down.
- Depth of field or slight blur on the weapon when aiming down sights is optional and should be subtle.

## Review checklist

- Do fingers wrap every weapon without clipping or gaps?
- Does the left hand stay locked to the weapon during sway and recoil?
- Does the trigger finger move when firing?
- Do reloads show each step with matching sound?
- Do the arms darken when the player walks into shadow?
- Can the cut end of the arms ever be seen at any FOV?