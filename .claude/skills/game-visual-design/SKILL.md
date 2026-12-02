---
name: "game-visual-design"
description: "Graphics quality for 2D browser games on HTML5 Canvas: sprites, palettes, tiles, crisp pixel rendering, sprite animation, particles, screen shake, 2D camera, HUD and menus. Use when changing what the player sees in a 2D canvas game, or when one looks basic, flat or like a prototype. Not for Three.js or 3D shooter work, which have their own skills."
---

# Game visual design

Games built by coding agents usually work but look like prototypes: mismatched colors, rectangles drawn inline, no animation, no feedback. This skill exists to close that gap. The default target is a 2D browser game on HTML5 Canvas with vanilla JavaScript and no build step, because that is what this user normally builds. The principles carry to Phaser, PixiJS, Godot or Unity; the canvas-specific code does not. For Three.js and 3D games, do not use this skill: use `game-3d-buildings-and-lighting`, `photoreal-materials-and-pipeline` and `cinematic-lighting-and-grading` instead.

## 1. Read the project first

Before drawing anything, find out:

- Which renderer is in use (Canvas 2D, WebGL, an engine). Stay inside it. Do not add a library, framework or build step for visuals unless the user asks.
- Whether an art direction already exists (a palette, a constants file, sprite sheets). If it does, extend it. Do not restyle a game that already has a look.
- The internal resolution and tile size.

## 2. Decide the art direction once, and write it down

Inconsistency is what makes a game look amateur, more than any single weak sprite. Put the decisions in one file (for example `style.js` or `constants.js`) and make every draw call read from it:

- Internal resolution and tile size (for example 320x180 with 16px tiles).
- The palette, as named colors. No hex literals anywhere else in the code.
- Outline rule: every sprite has a 1px dark outline, or none do.
- Light direction (top-left is conventional). Highlights and shadows follow it everywhere.
- One pixel size. Never mix art drawn at different scales, and never rotate or non-integer-scale pixel art.

## 3. Color

- Limit the palette: 8 to 16 colors for a retro look, up to 32 otherwise. A small palette forces cohesion.
- Design in value first. The game should stay readable in grayscale. Check this.
- Hierarchy by contrast: the player is the highest-contrast, most saturated thing on screen. Interactive objects come next. Backgrounds are lower in contrast and saturation so they recede.
- Reserve one hue for danger and one for reward, and use them for nothing else. Players learn the code fast.
- Shade by shifting hue, not only brightness. Shadows lean cooler and slightly more saturated, highlights lean warmer. Darkening with black makes colors muddy.
- Avoid pure black and pure white for large areas.

## 4. Crisp rendering (Canvas 2D)

Blurry or shimmering pixels are the most common visible defect.

- Render to a fixed internal resolution and scale up by a whole number only. Letterbox the remainder.
- `ctx.imageSmoothingEnabled = false` (reset it after any canvas resize, since resizing clears context state) and CSS `image-rendering: pixelated` on the canvas.
- Round every draw position to a whole pixel at draw time (`Math.round`), including the camera offset. Keep the fractional position in the simulation.
- Account for `devicePixelRatio` when sizing the backing store, or the game is blurry on phones and high-density laptops.

## 5. Sprites and animation

- Silhouette test: filled solid black, each character and enemy should still be identifiable and distinct from the others.
- Keep sprites on a consistent grid (16x16, 16x32, and so on) with a consistent ground line.
- If art is drawn in code, define each sprite as data (rows of palette indices) and pre-render it once to an offscreen canvas. Do not scatter `fillRect` calls through the render loop. Data sprites are easier to edit, animate and flip, and faster to draw.
- Minimum animation set for a character: idle (2 to 4 frames), move (4 to 6), plus distinct jump, fall and hurt poses. A single static frame sliding around is the clearest sign of a prototype.
- Use squash and stretch on jump and landing, and a frame or two of anticipation before big actions.
- Animate the world a little: flickering lights, swaying plants, blinking pickups. Two-frame loops are enough.

Design original characters, art and logos. Do not reproduce existing games' characters or sprites, even when the game is a homage to one.

## 6. Feedback and game feel

Every player action and every important event needs a visible response. Add these when they are missing:

- Hit flash: draw the sprite solid white for 1 to 3 frames when damaged.
- Hit-stop: freeze the simulation for about 50 to 100 ms on heavy impacts.
- Screen shake: use a trauma value that decays over time, with offset proportional to trauma squared. Keep it small (2 to 6 px at internal resolution) and short.
- Particles: dust on landing and turning, sparks on hits, a burst on pickups. A few pixels with gravity and a short life is enough.
- Telegraphs: hazards show a warning (shadow, flash, wind-up pose) before they can hurt the player, so deaths feel fair.
- Camera: follow with smoothing, look slightly ahead in the direction of travel, and clamp to level bounds.
- Easing: UI and tweened motion ease in and out. Linear motion reads as mechanical.

Put tunables (shake strength, hit-stop length, particle counts) in the constants file, and give shake and flashes an off switch for players who are sensitive to them.

## 7. Depth and background

- Two or three parallax layers scrolling at different speeds give depth cheaply.
- Distant layers move toward the sky color and lose contrast.
- Keep the play layer free of background detail that could be mistaken for a platform or a hazard.

## 8. HUD and menus

- Use one pixel font at a whole-number scale, drawn from the palette.
- Keep HUD elements at screen edges with consistent margins, readable at the smallest supported scale, never covering the area the player needs to watch.
- Text over gameplay needs an outline or a backing panel.
- On touch devices, controls must be large, placed under the thumbs, and must not hide the character.

## 9. Verify by looking

Visual work that has not been seen is unfinished. If a browser or headless screenshot tool is available, run the game and inspect screenshots at 1x and at the scaled size. Check: blurry edges, sub-pixel shimmer when the camera moves, colors outside the palette, sprites off the ground line, HUD overlap, and grayscale readability.

If the game cannot be rendered in the current environment, say so plainly in the summary and list what the user should look at. Do not describe the result as looking good without having seen it.

## Working with the performance skill

Visual polish costs frame time. Particles, shake and layered backgrounds should follow the `game-performance` skill: pool particles, pre-render static layers, and check frame time after adding effects.