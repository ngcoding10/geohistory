---
name: "game-sprite-animation"
description: "Sprite animation and tilemap graphics for 2D games: animation state machines, frame timing, sprite sheets, tweening, squash and stretch, autotiling, parallax and animated tiles. Use whenever characters, enemies or the world need to move or look less static, or when animations glitch, flicker, slide or snap."
---

# Game sprite animation and tilemaps

A character that slides around as one static frame, and a level built from one repeated tile, are the two clearest signs of a prototype. This skill covers the systems that fix both. Style decisions (palette, outline, sprite size) come from `game-visual-design`. The default target is HTML5 Canvas 2D in vanilla JavaScript. Engines have their own animation and tilemap tools, so use those and apply the design guidance here.

## 1. Animation as data

Describe animations in one data table, separate from game logic:

```
run: { frames: [4, 5, 6, 7], frameTime: 0.08, loop: true }
jump: { frames: [8], loop: false }
attack: { frames: [12, 13, 14, 15], frameTime: 0.05, loop: false, next: 'idle' }
```

- Advance animations with the simulation's delta time, never by counting rendered frames, or speed changes with the display's refresh rate.
- Frames may have individual durations. Holding a key pose longer than the in-between frames gives snap.
- Support events on frames (`at frame 2: spawn hitbox`, `at frame 1: play footstep`) so gameplay and sound stay in sync with the art.
- One sprite sheet per character on a fixed grid, with a consistent anchor point (usually bottom center) so frames do not jitter. Draw with the 9-argument `drawImage`.
- Flip for facing direction instead of drawing mirrored frames. Pre-render the flipped sheet once to an offscreen canvas, since flipping with `scale(-1, 1)` every draw adds state changes.

## 2. Animation state machine

Pick the animation from the character's state, in one place, with clear priority. For a platformer: hurt, then attack, then airborne (rising or falling), then run, then idle.

- Change animation only when the state changes. Restarting the same animation every frame freezes it on frame 0, which is the most common animation bug.
- Non-looping actions either lock until finished or define which states can interrupt them.
- Tie run animation speed to actual movement speed so feet do not slide.
- Gameplay must not wait on animation unless that is a deliberate design choice. Input response comes first, as in `game-controls-and-feel`.

## 3. What to animate, and how many frames

- Idle: 2 to 4 frames of breathing or bobbing. Never fully still.
- Run: 4 to 6 frames, with a clear contact pose and passing pose.
- Jump: separate rise, apex and fall poses. One frame each is enough.
- Land: 1 or 2 squashed frames.
- Attack: anticipation (1 or 2 frames), a fast strike, a longer recovery. Timing sells weight more than frame count.
- Hurt and death: a distinct pose, plus the flash from `game-visual-design`.
- Enemies need at least a 2-frame move cycle and a telegraph pose before attacking.

With few frames, exaggerate. Subtle motion disappears at 16 pixels.

## 4. Procedural animation

Code can add motion that costs no art:

- Squash and stretch: scale the sprite around its feet, wider and shorter on landing, taller and thinner at jump start, and ease back over about 0.1 seconds. Keep area roughly constant.
- Tweens: a small tween helper with easing functions (ease out for things arriving, ease in for leaving, back or elastic for playful pops) covers UI, pickups, doors and platforms. Linear motion looks mechanical.
- Bob and sway: sine offsets for floating pickups, hovering enemies and idle weapons. Vary phase per object so they are not in unison.
- Spring toward a target for followers, cameras and UI counters.
- Blink, look direction and other small overlays can be drawn on top of a base frame instead of multiplying frames.

Round final draw positions to whole pixels so procedural motion does not blur pixel art.

## 5. Tilemap graphics

- Autotiling: choose each tile's graphic from its neighbors so edges, corners and interiors are drawn correctly. A 4-neighbor bitmask (16 variants) is a good start, and 8-neighbor blob tiles (47 variants) handle inner corners. Compute it once at load or when a tile changes, not every frame.
- Break repetition: 2 to 4 variants of common tiles chosen by a hash of the tile position (stable, not random per frame), plus sparse decoration tiles such as grass tufts, cracks and stones on a separate non-colliding layer.
- Layers: background decoration, collision tiles, foreground decoration drawn in front of the player. Foreground tiles add depth cheaply.
- Animated tiles (water, lava, torches): a global frame counter selects the frame, so all tiles of a type stay in sync and cost nothing extra.
- Render static layers to offscreen canvases in chunks and redraw a chunk only when a tile in it changes, as described in `game-performance`. Draw only chunks that intersect the camera.
- Tile seams: gaps or lines between tiles come from fractional camera positions or scaled drawing. Round the camera, draw at integer scale, and if using an atlas with any scaling, add a 1-pixel extruded border around each tile.

## 6. Parallax and backgrounds

- Two to four layers scrolling at fractions of the camera speed. Distant layers move slower, have less contrast and shift toward the sky color.
- Tile each layer horizontally and wrap with modulo so it never runs out.
- Round each layer's offset to whole pixels separately, or layers shimmer against each other.
- Add slow independent motion to one layer (clouds, distant birds) so the world moves even when the player is still.

## 7. Verify

Run the game and watch each animation in motion and at slow speed using the debug tools from `game-playtest-qa`. Check: no animation restarting every frame, no foot sliding, no jitter between frames from inconsistent anchors, correct facing on every state, attack hitboxes matching the strike frame, no seams between tiles while the camera moves, and autotile corners correct at every junction. If the game cannot be run in the current environment, say so and list these for the user to check.