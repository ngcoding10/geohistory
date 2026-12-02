---
name: "first-person-body-and-footsteps"
description: "First-person camera motion and footstep audio for realistic shooters in Three.js: step-driven head bob, stance camera heights, lean and landing motion, weapon bob, visible body, surface-based footsteps and gear sounds. Use when first-person movement feels like a floating camera or is silent."
---

# First-person body and footsteps

A realistic controller still feels like a floating camera until the view and the sound react to each step. This skill covers that layer. Movement rules come from tactical-fps-movement. Weapon recoil and sway come from realistic-weapons-and-aircraft. Synthesis and mixing basics come from game-audio.

## One step phase drives everything

Keep a single step phase that advances with distance traveled on the ground. Head bob, weapon bob and footstep sounds all read from it, so they always agree.

```js
if (grounded) stepPhase += horizontalSpeed * dt / strideLength;
// one full cycle = two steps (left and right)
const cycle = stepPhase % 1;
if (crossed(prevCycle, cycle, 0.0) || crossed(prevCycle, cycle, 0.5)) playFootstep();
```

Stride length for a full two-step cycle, as starting values in meters: walk 1.4, jog 2.2, sprint 3.2, crouch walk 1.1.

## Camera heights

- Eye height: standing 1.65 m, crouched 1.05 m, prone 0.3 m.
- Move between heights with an ease-in-out curve over the stance change time. Add a slight forward dip going down and a slight overshoot coming up.
- Smooth camera height separately from the capsule on stairs and step-ups, with a spring that settles in about 0.1 s.

## Head bob

Real heads stay fairly stable. Keep bob small or it causes motion sickness.

- Vertical: `sin(cycle * 4π)` so there are two dips per cycle, one per step. Amplitude about 1.5 cm walking, 3 cm jogging, 5 cm sprinting, 1 cm crouched.
- Sideways: `sin(cycle * 2π)` at about half the vertical amplitude, shifting weight from foot to foot.
- Roll: under 1 degree, following the sideways motion.
- Scale all bob toward zero while aiming down sights.
- Fade amplitude in and out with speed. Never cut it.
- Provide a settings slider from 0 to 100% for comfort.

## Other camera reactions

- Strafe tilt: roll 1 to 2 degrees toward the strafe direction.
- Sprint: widen FOV by 5 to 8 degrees over 0.3 s and add slightly stronger bob.
- Landing: dip the camera in proportion to fall speed, up to about 15 cm, and recover with a spring in 0.25 s.
- Jump: tiny upward kick at takeoff.
- Slide: drop to crouch height fast, roll 3 to 5 degrees, narrow recovery at the end.
- Lean: roll and offset as defined in tactical-fps-movement, eased, with the collision check.
- Idle breathing: a slow 1 to 2 mm rise and fall. Heavier and faster for a few seconds after a sprint.
- Apply all of these as offsets on a child of the aim transform. Never write them into the aim rotation itself, or aiming will drift.

## Weapon motion from movement

- Weapon bob uses the same step phase with a slightly larger amplitude than the camera and a small delay, so the gun feels carried.
- Jog lowers the weapon slightly. Sprint swings it across the body or lowers it fully.
- Crouch walking steadies it.
- Landing pushes the weapon down and it springs back.
- Moving into a wall at close range pulls the weapon up or in instead of clipping.

## Visible body

- Seeing legs and a shadow when looking down sells the body. Render the full third-person body for the local player with the head hidden or scaled to zero, driven by the same animation as other players.
- Keep arms and weapon in the separate viewmodel pass. Hide the body's arms in first person if they fight with the viewmodel arms.
- The player's shadow should come from the full body, including the weapon.

## Footstep audio

In a Siege-style game, sound is information. Players locate enemies by it.

- Detect the surface with a downward ray and a material tag on the hit mesh: concrete, wood, metal, tile, carpet, grass, gravel, dirt, water, glass debris.
- Each surface needs 4 to 6 recorded variations. Pick at random without repeating the last one. Randomize pitch by plus or minus 5% and volume by plus or minus 10%.
- Loudness and range by gait: sprint loudest, jog normal, walk quieter, crouch walk very quiet, slow crouch nearly silent.
- Separate sounds for jump takeoff, landing (scaled by fall height), slide, vault and prone crawl scrapes.
- Use positional audio (PannerNode with HRTF) for other players. Play the local player's own steps unpositioned and a little quieter.
- Muffle steps on other floors or behind walls with a low-pass filter chosen by a line-of-sight check.
- Source recordings from CC0 libraries such as Freesound with a CC0 filter, and record the license.

## Gear and body foley

- Layer a quiet cloth and gear rattle on each step, louder when sprinting.
- Stance changes get a cloth rustle. Aiming gets a small weapon handling sound.
- Breathing after a long sprint.
- These layers are quiet but remove the feeling of a silent floating camera.

## Review checklist

- Do footsteps land exactly on the bob dips at every speed?
- Is the bob small enough to play for 20 minutes comfortably, and is there a slider?
- Does aiming stay stable while moving?
- Can a listener tell surface, gait and direction of another player from sound alone?
- Does looking down show legs and a shadow?
- Do stairs, landings and stance changes move the camera smoothly with no snaps?