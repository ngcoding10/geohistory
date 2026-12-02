---
name: "game-performance"
description: "Measure and fix performance in video games: frame rate, stutter, lag, input delay, memory growth, slow loading. Use whenever writing or reviewing a game loop, rendering, collision, particles or asset loading in a game repo, or when a game feels slow, janky or drains battery."
---

# Game performance

The default target is a 2D browser game on HTML5 Canvas with vanilla JavaScript, because that is what this user normally builds. Sections 1, 2, 4 and 5 apply to any engine. For WebGL or an engine, see section 7.

The goal is a steady frame time, not a high average. A game averaging 60 fps with a 50 ms hitch every second feels worse than a steady 30. Budget: 16.7 ms per frame at 60 fps, and aim to use under about 10 ms so slower devices have headroom.

## 1. Measure before changing anything

Guessing at bottlenecks wastes effort and often makes code worse for no gain. First find out which of these is the problem:

- Update (simulation, collision, AI)
- Render (draw calls, fill rate, state changes)
- Garbage collection (periodic hitches, sawtooth memory)
- Loading (decode and network)

How:

- Add a debug overlay, toggled by a key, showing average frame time, worst frame in the last second, update ms, render ms and entity count. Time sections with `performance.now()`. Keep this in the project permanently behind the debug flag.
- If a browser is available, record with the Performance panel and read the flame chart. Use the Memory panel for allocation hitches.
- Test on the weakest device the user cares about, or with CPU throttling at 4x. A desktop hides most problems.

Report numbers before and after every optimization. If measurement is not possible in the current environment, say so and label the changes as unmeasured.

## 2. The loop

- Drive rendering with `requestAnimationFrame`. Never `setInterval` or `setTimeout`.
- Run the simulation on a fixed timestep with an accumulator, so physics is identical at 60, 120 and 144 Hz. Render once per frame after the updates.
- Clamp the frame delta (for example to 100 ms) and cap update steps per frame. Otherwise a slow frame causes more updates, which causes a slower frame.
- Pause the loop and audio on `visibilitychange` when the tab is hidden.

## 3. Canvas 2D rendering

Roughly ordered by typical payoff:

- Pre-render anything static. Draw the tilemap, background layers and any code-drawn sprites once to offscreen canvases, then blit with `drawImage`. Redrawing hundreds of tiles per frame is the most common waste. For large levels, pre-render in chunks.
- Cull. Skip drawing and, where safe, updating anything outside the camera view plus a margin.
- Use one sprite atlas instead of many images, and draw from it with the 9-argument `drawImage`.
- Minimize state changes. Setting `fillStyle`, `font`, `globalAlpha` or transforms has a cost. Group draws that share state. Avoid `save` and `restore` inside hot loops.
- Avoid the expensive features per frame: `shadowBlur`, `filter`, `getImageData` and `putImageData`, large gradients, `clip` with complex paths, and stroked text. If an effect needs them, render it once to an offscreen canvas and reuse it.
- Cache text. `fillText` is slow. Draw a score or label to an offscreen canvas and redraw it only when the value changes.
- Draw at whole-pixel coordinates. Fractional positions force anti-aliasing work and blur pixel art.
- Create the context with `{ alpha: false }` when the canvas is opaque.
- Never set `canvas.width` or `canvas.height` per frame. It reallocates and clears state. Resize only on actual resize events.
- Cap the backing-store size. On phones with `devicePixelRatio` of 3, a full-resolution canvas is nine times the pixels. For pixel art, render at the internal resolution and let CSS scale it.
- A static background or HUD can live on its own stacked canvas so it is not redrawn every frame.

## 4. Allocation and garbage collection

Periodic stutter with a sawtooth memory graph means the hot loop is allocating.

- Pool short-lived objects: particles, bullets, effects. Preallocate, mark inactive, reuse.
- No allocation per frame in update or render: no object or array literals, no `map`, `filter`, `slice` or spread, no closures created inside the loop, no string building for keys.
- Reuse scratch objects for vectors and rectangles.
- Remove from arrays by swapping with the last element and popping, not `splice`, when order does not matter.
- Prefer typed arrays for large uniform data such as tile grids and particle fields.

## 5. Simulation and collision

- Tile collisions: look up only the tiles the entity overlaps by index. Never loop over the whole map.
- Entity against entity: avoid checking every pair. Use a uniform grid or spatial hash and test only neighbors. This matters from around a hundred entities up.
- Put distant entities to sleep. Update only what is near the camera unless the design needs otherwise.
- Do cheap rejection first (bounding box) before any precise test.
- Spread heavy work such as pathfinding over several frames or run it at a lower rate than the frame rate.

## 6. Loading and assets

- Preload and decode images before the first gameplay frame (`img.decode()`), so the first use does not hitch.
- Size art at the resolution it is displayed. Compress PNGs. Keep the atlas a power of two if WebGL may be used later.
- Decode audio once into buffers and reuse them. Do not create a new audio element per sound.
- Show a loading state instead of a blank page.

## 7. WebGL and engines

- The main cost is draw calls and texture switches. Batch with atlases and the engine's sprite batching or instancing.
- Watch overdraw from large transparent layers and full-screen effects, especially on mobile.
- Use the engine's own profiler (Phaser debug, PixiJS devtools, Three.js `renderer.info`, Godot or Unity profilers) before hand-optimizing.
- Dispose textures, geometries and buffers when scenes change. They are not garbage collected automatically.

## 8. Rules of engagement

- Fix the measured bottleneck first. Do not apply this whole list to code that is already fast, since several of these techniques make code harder to read.
- Do not change how the game looks or plays to gain speed without telling the user what was traded. Lowering particle counts or resolution is a design decision.
- Keep physics constants and behavior identical when refactoring the loop. Verify with a quick playthrough or an input replay if one exists.
- Summarize at the end: what was slow, the evidence, what changed, and before and after numbers. If nothing was measured, say that.