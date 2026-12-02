---
name: "tactical-fps-movement"
description: "Tactical shooter player movement for Three.js games in the style of a Call of Duty campaign or a faster Rainbow Six Siege: stances, walk, jog, sprint, crouch, prone, lean, slide, vault, mantle, speeds and acceleration. Use when building or tuning a realistic human player controller."
---

# Tactical FPS movement

Use with game-3d-movement-and-camera for the base controller (fixed timestep, kinematic capsule, slopes and stairs). This skill adds the rules that make a human soldier feel weighty but responsive. Pair it with first-person-body-and-footsteps for camera and sound, and realistic-locomotion-animation for the visible body.

## Design target

Siege is deliberate and grounded. A COD campaign is quicker and more fluid. The target here sits between them: grounded, no bunny hopping, no air strafing, but quick stance changes and a fast jog as the default pace.

## Movement states

Build one explicit state machine. Do not scatter booleans.

- Stance: stand, crouch, prone.
- Gait: idle, walk (slow or aiming), jog (default), sprint.
- Specials: jump, fall, land, slide, vault, mantle, ladder.
- Modifiers that layer on top: aiming down sights, leaning left or right.

Rules between states:

- Sprint only forward (within about 45 degrees of facing), only standing, and not while aiming or firing.
- Starting to aim or fire cancels sprint. Add a sprint-out delay of 0.2 to 0.25 s before the weapon can fire.
- Aiming forces walk speed.
- Crouch while sprinting starts a slide if speed is high enough, otherwise a normal crouch.
- Standing up requires a headroom check. Sweep the standing capsule upward and stay crouched if it hits.
- Prone cannot jump. Pressing jump from prone goes to crouch.

## Starting values

These are starting points in meters and seconds. Tune by playtest.

| State | Speed (m/s) |
|---|---|
| Walk or aiming, standing | 1.8 |
| Jog, standing | 4.2 |
| Sprint | 6.2 |
| Crouch walk | 2.0 |
| Crouch aiming | 1.2 |
| Prone crawl | 0.8 |

- Backward speed is 80% of forward. Strafe speed is 90%.
- Capsule height: stand 1.8, crouch 1.2, prone 0.5. Radius 0.3 to 0.35.
- Stance change time: stand to crouch 0.25 s, crouch to prone 0.6 s, prone to stand 0.9 s.
- Jump height 0.5 to 0.6 m. Gravity 18 to 22 m/s² feels better than real 9.8.
- Step-up height 0.3 m. Walkable slope up to 45 degrees.
- Heavier weapons can multiply all speeds by 0.9 to 0.95.

## Acceleration and weight

Instant velocity changes feel like a robot. Too much inertia feels like ice. Use separate rates.

- Ground acceleration 30 to 40 m/s² to reach jog speed in about 0.12 s.
- Ground deceleration 40 to 50 m/s² so stops are crisp.
- Sprint ramps up more slowly, about 0.3 to 0.4 s from jog to full sprint.
- Direction reversal passes through zero. Do not snap.
- Air control is 10 to 20% of ground acceleration. Keep takeoff momentum.
- Landing from more than 1.5 m applies a brief slowdown of 0.2 to 0.3 s. Higher falls add damage.
- Normalize diagonal input so diagonals are not faster.

```js
const accel = grounded ? (hasInput ? GROUND_ACCEL : GROUND_DECEL) : AIR_ACCEL;
const target = wishDir.clone().multiplyScalar(targetSpeed);
const delta = target.sub(horizontalVel);
const maxStep = accel * dt;
if (delta.length() > maxStep) delta.setLength(maxStep);
horizontalVel.add(delta);
```

## Lean

Lean is the Siege signature. Hold or toggle on Q and E.

- Roll the camera 12 to 15 degrees and shift it sideways 0.25 to 0.3 m, pivoting from the hips.
- Transition in 0.15 to 0.2 s.
- Sweep a small sphere from the centered head position to the leaned position. If blocked, lean only as far as the hit allows, so the camera never enters a wall.
- Lean works standing and crouched, not while sprinting or prone.
- The third-person body and hitbox must lean too.

## Slide

- Enter from sprint with crouch pressed. Start at sprint speed plus a small boost, then decay with friction over 0.6 to 0.8 s.
- Steering is limited during the slide. Downhill extends it, uphill shortens it.
- End in crouch. Apply a short cooldown so slides cannot be chained.
- Leave slides out if the game should feel closer to Siege.

## Vault and mantle

Detect with three casts in front of the player when moving toward an obstacle and pressing jump.

1. Forward ray at chest height finds a wall within about 0.6 m.
2. Downward ray from above and just past the wall face finds the top surface height.
3. Capsule check at the landing spot confirms there is room.

- Top between 0.5 and 1.1 m with clear space beyond: vault over, about 0.5 s.
- Top between 1.1 and 2.0 m: mantle up onto it, 0.7 to 1.0 s.
- During the move, disable normal input and drive the player along a short curve from start to end. Lower the weapon.
- Never auto-vault without input in a tactical game. It gets players killed.

## Stairs, slopes and edges

- Step the capsule up small ledges but smooth the camera height separately so stairs do not jolt the view.
- Snap to ground when walking down slopes and stairs so the player does not hop off each step.
- Slow slightly uphill and on steep downhill.
- Add 0.1 s of coyote time for jumps at ledges.

## Input details

- Offer both hold and toggle for crouch, sprint, aim and lean.
- Buffer jump and stance inputs for about 0.1 s.
- Gamepad stick magnitude maps to walk then jog, with sprint on stick click.

## Review checklist

- Is there one state machine with clear transition rules?
- Can the player ever stand up inside geometry or lean through a wall?
- Does stopping, starting and reversing feel weighty but never slippery?
- Is sprint-to-fire delay present?
- Do stairs feel smooth and do downhill slopes keep the player grounded?
- Were speeds tuned by playing an actual level, not just read from this table?