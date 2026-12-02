---
name: "game-render-performance"
description: "Use before committing any browser game or graphics change to a browser game: a 60 fps and sharpness standard, shooter frame budget, adaptive quality and pre-commit checks. For finding and fixing a slow game in general, use game-performance."
---

# Rendering performance and sharpness standard

This skill is the standard a browser game should meet and the checks to run before committing. It does not repeat the general techniques. How to measure, the fixed-timestep loop, Canvas 2D optimisation, pooling and collision are in `game-performance`. Asset compression and loading are in `game-assets-and-loading`. Use those to fix a problem, and this skill to decide whether the result is good enough to commit.

Target: a steady 60 fps on a mid-range phone and a budget laptop, with crisp output. For shooters this is a hard requirement; for other games it is the goal, and visual quality gives way before frame rate does. If the project ships static files with no build step (GitHub Pages and similar), every optimization has to live in the shipped code. If the project documents its own targets, those win.

## Loop and lifecycle rules

- One `requestAnimationFrame` loop per game, paused when the tab is hidden or the game is not on screen.
- If games open inside a shared page (an arcade, launcher or portfolio) rather than their own page, then when a game is closed, stop its loop, remove its event listeners and dispose its GPU resources, or the next game inherits the cost.
- Online games: render remote players by interpolating between snapshots; never tie drawing to network message arrival.
- First playable frame fast: show the title screen with code-drawn art while anything heavy loads.

## Shooters and other fast-reaction games

- Frame budget is 16.6 ms, with headroom: aim for 12 ms or less in the busiest firefight.
- Frame rate outranks every visual feature. Drop shadows, post-processing, particle counts, and pixel ratio before allowing a dip below 60.
- Keep input latency minimal: read input at the start of each frame, apply the local player's aim and movement immediately (client-side prediction in online play), and never wait on the network to show the player's own actions.
- Use pointer lock with raw mouse movement for aiming; no smoothing on the camera.
- Muzzle flashes, tracers, and hit markers are pooled and cheap; they must never cause a frame spike.
- Start adaptive quality one step lower than other games and step up only when there is clear headroom.
- Allow frame rates above 60 on high-refresh displays; the fixed timestep keeps gameplay identical.

## Sharpness

- Size the canvas backing store to CSS size times `devicePixelRatio`, capped at 2. Recompute on resize.
- Pixel art: integer scale factors, `imageSmoothingEnabled = false`, `image-rendering: pixelated`, and snap draw positions to whole pixels.
- Draw text in DOM where possible; canvas text is redrawn only when it changes.

## WebGL / Three.js

- Use the newest three.js release, pinned to an exact version on the CDN; import only what is used.
- Keep draw calls low: merge static geometry, use `InstancedMesh` for repeated objects (blocks, trees, particles), share materials and textures.
- Voxel/block worlds: mesh per chunk with hidden faces removed; rebuild only the chunk that changed.
- Cap pixel ratio at 2. Offer a quality setting that lowers pixel ratio, shadow resolution, and draw distance.
- Shadows are expensive: one shadow-casting light, a tight shadow frustum, or baked/blob shadows.
- Realistic looks (physically based materials, environment maps, post-processing) each cost frame time. Add them one at a time, measure after each, and give every one a low-quality fallback.
- Use fog to hide a shorter draw distance.
- When realistic textures, models, or environment maps are used, size them to how close the camera gets, and load high-detail versions after the game is already playable.

## Adaptive quality

- Track a rolling average frame time. If it stays above ~20 ms for a couple of seconds (above ~17 ms in shooters), step quality down (pixel ratio, particles, shadows, post-processing, draw distance). Step back up cautiously.

## Check before committing

1. Open DevTools Performance, record 10 seconds of the busiest moment: no long frames, no steady memory climb.
2. Test with CPU throttled 4x and at a phone viewport.
3. Resize the window and rotate the device: no blur, no stretching.
4. Switch tabs and return: no jump or speed-up.
5. Open and close the game several times: frame rate and memory do not degrade.
6. Shooters: confirm 60 fps holds with the maximum number of players and effects on screen.

Report which checks were run and their results; do not claim a check that was not run.