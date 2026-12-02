---
name: "realistic-locomotion-animation"
description: "Realistic human locomotion animation for Three.js games: walk, jog, sprint, crouch walk, prone, strafing blend spaces, starts and stops, turn in place, foot IK, aim offsets and removing foot sliding. Use when a character's walking or running looks robotic, floaty or slides."
---

# Realistic locomotion animation

Use with animation-systems for architecture and threejs-animation for mixer code. This skill is the specific recipe for a soldier who walks, jogs, sprints, crouches and crawls believably. Movement rules and speeds come from tactical-fps-movement.

## Use motion capture

Realistic steps cannot be hand-keyed in code or built from sine waves on leg bones. Use motion-captured clips. Mixamo is the usual free source. Check its license terms for the project. Download clips "in place" on the same skeleton as the character.

## Clip list

Minimum set for a tactical shooter with a rifle:

- Standing: idle, walk forward, back, left, right, jog forward, back, left, right, sprint forward.
- Crouched: idle, walk forward, back, left, right.
- Prone: idle, crawl forward.
- Transitions: stand to crouch, crouch to stand, to prone and back, jump start, fall loop, land.
- Optional but valuable: jog start, jog stop, turn in place 90 left and right, vault, mantle, slide.
- Upper body: rifle aim pose up, level and down for aim offset, reload, fire additive.

Diagonals come from blending. Add dedicated diagonal clips only if the blend looks wrong.

## Strafing blend space

A shooter character faces where it aims and moves in any direction. Convert world velocity into the character's local space and blend by direction and speed.

```js
localVel.copy(velocity).applyQuaternion(invCharQuat);
const speed = Math.hypot(localVel.x, localVel.z);
const fwd = localVel.z / Math.max(speed, 0.001);
const side = localVel.x / Math.max(speed, 0.001);
// directional weights, then normalize so they sum to 1
w.forward = Math.max(0, fwd);
w.back = Math.max(0, -fwd);
w.right = Math.max(0, side);
w.left = Math.max(0, -side);
```

- Blend idle, walk and jog by speed, then split each gait by direction weights.
- Smooth the weights over about 0.1 to 0.15 s. Raw weights pop.
- Backward and forward clips blended at equal weight cancel into a shuffle. When the direction crosses sideways, switch hip orientation at about 100 degrees with some hysteresis.

## Keep feet in sync

Blending a walk and a jog that are at different points in their cycles produces mush.

- Make every looping locomotion clip start on the same foot contact, for example left foot down at time 0.
- Drive all active locomotion clips from one shared normalized phase from 0 to 1, and set each `action.time = phase * clip.duration`.
- Advance the phase by distance traveled, not by time.

## Remove foot sliding

Foot sliding is the main thing that makes movement look fake. The feet must cover ground at the same rate the capsule moves.

- Measure each clip's native speed (stride distance per cycle divided by duration) once, offline or from root motion.
- Advance phase by `actualSpeed * dt / strideLength`, where stride length is the blended distance covered in one full cycle.
- Let the rate stretch only between about 0.8 and 1.2 of native. Outside that range, blend to the next gait instead.
- Put gait speeds in the controller close to the clip native speeds. If the jog clip moves at 3.5 m/s and the controller jogs at 4.2, pick a different clip or retime it.

## Starts, stops and turns

- Starts and stops: without start and stop clips, at least lean the pelvis and spine a few degrees into acceleration and against deceleration. This alone adds a lot of weight.
- Stop on a foot plant: let the cycle finish to the next contact before blending to idle, within 0.2 s.
- Turn in place: when standing still and aim yaw drifts more than about 60 degrees from the hips, play a turn clip and rotate the hips to match. Below that, twist the spine only.
- Moving turns: bank the body slightly into the turn.

## Stances

- Crouch and prone are separate blend spaces, not the standing clips squashed.
- Blend between stance sets over the stance change time from the controller (0.25 s for crouch).
- Match the capsule height to the visible pose at every moment of the transition.

## Upper body layers

- Split the skeleton at the spine. Legs follow locomotion. Upper body follows the weapon state (aim, fire, reload).
- Aim offset: blend aim-up, level and aim-down poses by camera pitch, distributed over 3 spine bones so the back bends naturally.
- Add a small additive breathing motion and weapon sway so the idle never freezes.
- Sprint lowers the weapon. Blend the upper body fully back to the sprint clip.

## Foot IK and ground contact

- Raycast down from each foot. Offset the foot to the ground height and rotate it to the surface normal.
- Drop the pelvis by the larger of the two foot offsets so the lower leg can reach.
- Fade IK in only during the planted part of the step. Use the phase or a curve to know when a foot is planted.
- On stairs and slopes this is the difference between floating and standing.

## Airborne

- Jump start, fall loop and land are separate. Choose a soft or hard land clip by fall speed.
- Blend to the fall loop after about 0.15 s in the air, so small steps down do not trigger it.

## Review checklist

- Watch the feet from the side at every gait. Do they slide at all?
- Do walk and jog blend without a stutter step?
- Does the character lean into starts, stops and turns?
- Do the hips ever twist more than about 60 degrees from the feet while standing?
- Do feet meet the ground on slopes and stairs?
- Does the capsule match the pose in crouch and prone?
- Is there any moment where the character is perfectly still?