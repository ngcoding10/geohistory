---
name: "game-controls-and-feel"
description: "Make game controls and movement feel responsive and fair. Use whenever writing or tuning input handling, player movement, jumping, physics constants, collision response, touch or gamepad controls in a game repo, or when a game feels floaty, stiff, slippery, laggy or unfair."
---

# Game controls and feel

Players judge a game in the first ten seconds by how the character responds. Most generated games get the rules right and the feel wrong: the jump is a plain parabola, input is missed by a frame, and the player dies in ways that feel like the game's fault. This skill covers how the game responds to the player. Visual feedback such as shake and particles belongs to `game-visual-design`, and frame timing belongs to `game-performance`.

The default target is a 2D browser game in vanilla JavaScript. The ideas apply in any engine.

## 1. Ground rules

- Run movement on a fixed timestep so the feel is identical on every display refresh rate. If the project uses a variable delta, multiply every velocity and acceleration by it, and never tune constants at one frame rate and ship at another.
- Put every tunable in one constants file with units in the comments (pixels per second, seconds). Feel is found by iteration, and the user will want to adjust numbers without reading physics code.
- Add a debug overlay that shows velocity, grounded state and the input state. Tuning without it is guesswork.
- When matching a known game's feel, change one constant at a time and say which.

## 2. Input handling

- Track input as state, not events. Listen to keydown and keyup, keep a map of held keys, and derive `pressed this frame` and `released this frame` once per update. Acting directly inside key event handlers ties game speed to key repeat and drops inputs.
- Use `event.code` (physical key) and not `event.key`, so controls work on other keyboard layouts. Support both WASD and arrows.
- Call `preventDefault` on game keys so the page does not scroll.
- Clear all held keys on window blur, or the character keeps running after the player switches tabs.
- When left and right are both held, the most recently pressed direction wins.
- Read input at the start of the update, before simulation, to avoid a frame of lag.

## 3. Horizontal movement

- Use acceleration and deceleration, not instant velocity changes, but keep them fast. Reaching top speed should take roughly 0.1 to 0.2 seconds. Longer feels slippery, instant feels stiff.
- Turning around should be quicker than starting from rest. Apply extra deceleration when input opposes current velocity.
- Air control is usually a little lower than ground control, not zero.

## 4. Jumping (platformers)

These are small and each one removes a common complaint. Use them by default in any platformer:

- Variable jump height: releasing the button early cuts upward velocity, so a tap is a hop and a hold is a full jump.
- Heavier fall: apply more gravity while falling than while rising (about 1.5 to 2 times). The symmetric parabola is what makes a jump feel floaty.
- Terminal velocity: cap fall speed so long drops stay controllable and collisions stay reliable.
- Coyote time: allow a jump for about 0.08 to 0.1 seconds after walking off a ledge.
- Jump buffering: if jump is pressed up to about 0.1 seconds before landing, jump on landing.
- Apex hang: slightly reduce gravity near the top of the jump for more control. Optional.
- Corner correction: if the head clips a ceiling corner by a few pixels, nudge the player sideways instead of stopping the jump.

Derive jump velocity and gravity from the design values people can reason about, which are jump height and time to apex. With height `h` and time to apex `t`, gravity is `2h / t^2` and initial jump velocity is `2h / t`. Store `h` and `t` in the constants and compute the rest.

## 5. Collision that feels fair

- Resolve movement one axis at a time (move on x and resolve, then move on y and resolve). This prevents sticking on walls and seams between tiles.
- Fast objects can pass through thin walls. Cap speed below the tile size per step, or sweep the movement in sub-steps.
- Be generous to the player: the player's hurtbox is a little smaller than the sprite, enemy and hazard hitboxes are a little smaller than they look, and pickups are a little larger.
- After taking damage, give a short invulnerability window with a visible blink, and knock the player away from the source.
- Keep sub-pixel positions in the simulation and round only when drawing.

## 6. Touch and gamepad

- Touch: use Pointer Events, track each pointer by id so multi-touch works, set `touch-action: none` on the game surface, and make targets at least about 48 CSS pixels. Place movement under the left thumb and actions under the right. Buttons should respond on pointer down, not on release.
- Gamepad: poll `navigator.getGamepads()` every frame, apply a dead zone of about 0.15 to 0.25 to sticks, and map both the stick and the d-pad to movement.
- All input sources feed the same action map (left, right, jump, action, pause), so game code never asks which device was used.

## 7. Camera as part of control

A camera that lags or jerks makes good controls feel bad. Follow with smoothing, lead slightly in the direction of travel, avoid moving vertically on every small hop (follow vertically when the player lands or leaves a dead zone), and clamp to level bounds.

## 8. Verify

Run the game and check, with the overlay on: tap versus hold jump give different heights, a jump just after leaving a ledge works, a jump pressed just before landing works, no sticking on walls or tile seams, direction changes feel immediate, and holding a key while switching tabs does not leave the character running. If the game cannot be run in the current environment, say so and list these checks for the user to try. Feel cannot be confirmed from reading code, so do not claim it.