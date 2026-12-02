---
name: "game-3d-movement-and-camera"
description: "Smooth 3D player movement, physics, camera and character animation for browser games (Three.js with Rapier): fixed timestep with interpolation, kinematic character controller on slopes and stairs, acceleration curves, third-person and first-person cameras, animation blending without foot sliding. Use whenever writing or tuning 3D movement or camera, or when a 3D game feels jittery, stiff, floaty, slides or clips through things."
---

# 3D movement and camera

Smoothness in large games comes from four separate systems that are each simple: a simulation that runs at a fixed rate, a character controller that handles slopes and steps, a camera that follows with damping, and animation that blends instead of switching. Jitter or stiffness can almost always be traced to one of the four.

Check the installed Rapier and three versions before using their APIs. Method names below are from the Rapier JavaScript character controller. Confirm them against the installed package.

## 1. Fixed timestep with interpolation

Physics runs at a fixed 60 steps per second. Rendering runs as fast as the screen allows and draws a blend of the last two physics states. Without this, movement stutters on 120 Hz and 144 Hz screens.

```js
const STEP = 1 / 60;
let acc = 0, last = performance.now();
function frame(now) {
  acc += Math.min((now - last) / 1000, 0.1); // clamp long pauses
  last = now;
  while (acc >= STEP) {
    prevPos.copy(currPos);
    simulate(STEP);          // input, controller, physics
    acc -= STEP;
  }
  const alpha = acc / STEP;
  mesh.position.lerpVectors(prevPos, currPos, alpha);
  updateCamera(now);
  renderer.render(scene, camera);
}
renderer.setAnimationLoop(frame);
```

## 2. Character controller

Use a kinematic capsule, not a dynamic rigid body pushed by forces. Dynamic bodies feel floaty and catch on edges. Kinematic means the game decides the motion and the controller only resolves collisions.

```js
const controller = world.createCharacterController(0.01); // skin gap
controller.enableAutostep(0.4, 0.2, true);      // climb steps up to 0.4 m
controller.enableSnapToGround(0.4);             // stay glued going downhill
controller.setMaxSlopeClimbAngle(45 * Math.PI / 180);
controller.setMinSlopeSlideAngle(35 * Math.PI / 180);

// each physics step
controller.computeColliderMovement(collider, desiredMove);
const move = controller.computedMovement();
const grounded = controller.computedGrounded();
const p = body.translation();
body.setNextKinematicTranslation({ x: p.x + move.x, y: p.y + move.y, z: p.z + move.z });
```

- Terrain collider: a heightfield built from the same height function as the visible terrain. Buildings: boxes or simplified hulls, not the full render mesh.
- Snap to ground is what stops the character from bouncing down slopes and stairs.

## 3. Velocity and feel

Never set velocity straight from the keys. Move it toward a target.

```js
// frame-rate independent approach to target
const k = grounded ? 12 : 3; // higher = snappier; lower in air
vel.x += (target.x - vel.x) * (1 - Math.exp(-k * dt));
vel.z += (target.z - vel.z) * (1 - Math.exp(-k * dt));
```

- Input is camera-relative. Forward means away from the camera, projected onto the ground plane, normalised so diagonals are not faster.
- Starting values: walk 2 m/s, jog 4.5, sprint 7. Reach top speed in about 0.15 to 0.25 seconds, stop slightly faster.
- Turn the character toward its movement direction with a slerp or a max turn rate (about 600 to 720 degrees per second), never instantly.
- Jump: stronger gravity when falling than rising (about 1.5 to 2 times), cut the jump short when the button is released, 0.1 s coyote time after leaving a ledge, 0.1 s jump buffer before landing.
- Keep every constant in one tuning file.

## 4. Camera

Third person:
- A pivot at the character's shoulders, camera on an arm 3 to 5 metres behind. Mouse rotates the pivot, pitch clamped to about -60 and +70 degrees.
- Follow the interpolated character position with damping. Use the same exponential form as above with k around 10 to 15. Do not parent the camera rigidly to a physics body.
- Camera collision: cast a sphere from the pivot to the desired camera position and pull the camera in to the hit point. Pull in fast, ease back out slowly. This is what stops the camera clipping through walls and terrain.
- Small extras that read as polish: widen FOV by 5 to 8 degrees when sprinting, slight look-ahead in the movement direction, a small dip on landing.

First person:
- Pointer lock, raw mouse deltas times sensitivity, no smoothing on look rotation. Smoothed mouse look feels laggy.
- Head bob small or off, with an option.

Both: update the camera after interpolation, in the render frame, never inside the physics step. Camera updated at physics rate is the most common source of jitter.

## 5. Animation

- Rigged glTF character with idle, walk, run, jump, fall and land clips, driven by `AnimationMixer`.
- Never hard switch. Cross-fade over 0.15 to 0.25 seconds with `crossFadeTo`, or keep idle, walk and run all playing and set their weights from speed.
- Foot sliding happens when animation speed and ground speed disagree. Set the clip `timeScale` to actual speed divided by the speed the clip was authored for.
- Lean the body slightly into turns and acceleration.
- Optional: foot IK with a ray per foot so feet sit on slopes and steps.
- Large studios go further with motion matching, which searches a big motion-capture library every few frames for the best next pose. It needs hours of mocap and is out of scope for a browser game. Speed-based blending with matched time scale gets most of the smoothness.

## Symptoms

- Jitter while moving, worse on fast monitors: no interpolation, or camera updated in the physics step.
- Character vibrates on slopes or hops downhill: snap to ground off.
- Stuck on small ledges and kerbs: autostep off or too low.
- Floaty or slippery: dynamic body with forces, or acceleration constant too low.
- Stiff and robotic: velocity set directly, instant turning, hard animation switches.
- Feet skate: animation time scale not tied to speed.
- Camera inside walls or under the ground: no camera collision.
- Falls through terrain: collider does not match the visible heightfield, or movement per step is larger than the collider.
- Speed differs between machines: logic tied to frame rate instead of the fixed step.

## Rules

- After any change, actually run the game and move around on flat ground, up a slope, down stairs and into a wall before calling it done.
- Change one constant at a time and say what changed.
- Do not alter physics constants while refactoring structure.