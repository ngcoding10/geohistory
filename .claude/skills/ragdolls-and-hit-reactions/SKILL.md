---
name: "ragdolls-and-hit-reactions"
description: "Hit reactions, deaths and ragdoll physics for characters in Three.js games with Rapier: additive flinches, staggers, directional death animations, ragdoll setup, joint limits, blending from animation and cleanup. Use when enemies react weakly to being shot or die stiffly."
---

# Ragdolls and hit reactions

How a character reacts to a hit is most of what makes shooting feel powerful. Works with gunplay-and-ballistics (hit zones), animation-systems (layers), threejs-skinned-characters (bones) and shooter-enemy-ai.

## Levels of reaction

Pick by damage and state.

1. Flinch: light hit, character keeps doing what it was doing.
2. Stagger: heavy hit, the character's action is interrupted for 0.4 to 0.8 s.
3. Knockdown: explosion or very heavy hit, falls and gets up.
4. Death: animation, ragdoll or a blend.

## Flinch

- Additive animation on the upper body, 0.2 to 0.3 s, chosen by hit zone and direction: head snaps back, shoulder twists away, torso folds.
- Cheap procedural version: rotate the spine and hit bone a few degrees away from the shot direction and spring back. Apply after the mixer update each frame.
- Add a small recoil of the whole body opposite the shot.
- Brief aim disruption for AI so hits matter tactically.

## Stagger and knockdown

- Full-body clips in four directions: hit from front, back, left, right.
- Convert the shot direction into the character's local space to pick the clip.
- Knockdowns from explosions throw the character along the blast direction, then play a get-up clip that matches face-up or face-down.

## Death animations

Use when no physics engine is available or for distant characters.

- Several clips per stance and direction: standing front and back, running forward tumble, crouched, headshot drop.
- A dead body collapses straight down fast. Avoid theatrical spins and long stumbles.
- Check the end pose against the ground with raycasts so bodies do not float on slopes or hang off ledges.

## Ragdoll setup with Rapier

- One rigid body per major segment, about 11 to 15: pelvis, lower spine, chest, head, two upper arms, two forearms, two thighs, two shins, optionally hands and feet.
- Colliders are capsules along each bone, sized to the mesh. Boxes for chest and pelvis are fine.
- Mass roughly by real proportions: torso heaviest, head about 5 kg, limbs lighter.
- Joints between parent and child with limits:
  - Knees and elbows: hinge (revolute) joints that bend one way only, 0 to about 140 degrees.
  - Shoulders and hips: spherical joints with a limited cone.
  - Spine and neck: spherical with small limits, about 20 to 30 degrees.
- Without limits the body folds into impossible shapes. Limits are the difference between a body and a rope.
- Disable collisions between directly connected segments.
- Add angular damping so limbs settle instead of twitching.

## Activating a ragdoll

1. Read the current world transform of each bone and place the matching rigid body there.
2. Give each body the velocity the bone had from animation, computed from its position last frame. This carries momentum from running into the fall.
3. Apply an impulse at the hit bone along the shot direction. Keep it modest: bullets knock people down, they do not throw them. Explosions apply larger radial impulses.
4. Stop the animation mixer for that character.
5. Each frame, copy body transforms back to the bones: convert each body's world transform into the parent bone's local space, including the offset between the body center and the bone origin captured at setup.

## Blending animation and physics

- Start with a short death animation (0.1 to 0.3 s) for the initial reaction, then switch to ragdoll. This gives a directed start and a physical finish.
- For knockdowns that get up again, record the ragdoll's final pose, blend from that pose into the get-up clip over 0.3 s, and move the character root to the pelvis position first.

## Settling and cleanup

- When all bodies fall below a small speed for half a second, put them to sleep, remove them from the physics world and leave the mesh in its final pose.
- Cap active ragdolls at about 5 to 8. Extra deaths use animation clips or freeze the oldest ragdoll early.
- Dropped weapons become simple physics props.
- Remove or fade bodies after a time or when out of view, according to the game's needs.

## Common failures

- Exploding on activation: colliders overlap or initial velocities are huge. Check body placement and clamp velocities.
- Stretching limbs: joint anchors do not match the bone pivots.
- Jitter on the ground: raise damping, increase solver iterations, sleep sooner.
- Mesh offset from bodies: missing the bind offset when copying transforms back.
- Bodies falling through thin floors: enable continuous collision detection on the pelvis and chest.

## Review checklist

- Can the direction of the shot be read from the reaction?
- Do different hit zones give different reactions?
- Do knees and elbows bend only the right way?
- Does a running enemy keep forward momentum when killed?
- Do bodies rest on the ground on slopes and stairs?
- Does the frame rate hold with the maximum number of ragdolls?