---
name: "game-assets-and-loading"
description: "Optimize game assets, loading and delivery: sprite atlases, image and audio compression, load time, download size, preloading, caching, mobile and low-end device scaling, GitHub Pages deployment, and deciding when to move from Canvas 2D to WebGL. Use whenever a game loads slowly, is too large, runs badly on phones, or is being prepared to ship."
---

# Game assets, loading and delivery

`game-performance` deals with frame time while the game runs. This skill deals with everything around it: what gets downloaded, how fast the game starts, how it adapts to weak devices, and how it is shipped. The default target is a browser game in vanilla JavaScript with no build step, hosted as static files (for example on GitHub Pages).

## 1. Measure first

Before optimizing, record: total download size and number of requests (browser Network panel, cache disabled), time from navigation to first playable frame, and the largest individual files. Throttle the network to a slow mobile profile to see what a phone on cellular gets. Report these numbers before and after. If they cannot be measured in the current environment, list file sizes from the repo and say that load time was not measured.

A reasonable target for a small 2D browser game is playable within about 3 seconds on a mid-range phone and a few megabytes at most.

## 2. Images

- Author pixel art at its native size (16 or 32 pixel sprites) and scale up in the game. Shipping pre-upscaled art multiplies file size and memory for nothing.
- PNG for pixel art, since it is lossless and small for flat colors. Reduce to an indexed palette and run a PNG optimizer. Do not use JPEG or lossy WebP for pixel art, since compression artifacts ruin hard edges. Lossy formats are fine for large painted backgrounds.
- Pack sprites into an atlas: one image plus a data table of frame rectangles. This cuts requests and speeds drawing. Keep atlases to 2048 by 2048 or smaller so they work on older phones, and add 1 pixel of padding or extrusion around frames to prevent bleeding.
- Memory, not file size, is what crashes phones. A decoded image costs width times height times 4 bytes regardless of how small the PNG is. A 4096 by 4096 atlas is 64 MB in memory.
- Art drawn in code needs no download at all, but must be pre-rendered once at startup, not redrawn every frame.
- Use an SVG or small PNG favicon and a proper share image, so the page does not request missing files.

## 3. Audio

- Synthesized audio (see `game-audio`) costs zero bytes and is the best choice for retro games.
- If audio files are used: short effects as small compressed files combined into one audio sprite, music as compressed streams at a modest bitrate. Mono is enough for effects.
- Decode effects once into buffers at load. Load music after the game is playable, since it is the largest asset and the game can start without it.

## 4. Loading

- Preload what the first screen needs, show a simple progress indicator, and start. Everything else (later levels, music, ending art) loads in the background or on demand.
- Wait for images with `img.decode()` before first use so the first draw does not hitch.
- Handle failures. A missing asset should show a clear error or a placeholder, not a permanent black screen. Add a timeout and retry.
- Keep the main script small and loaded with `type="module"` or `defer`, so the page renders its loading state immediately.
- Avoid third-party fonts and libraries on the critical path. A web font is a blocking download for a few characters of HUD text. A bitmap font drawn from the atlas is smaller and sharper.

## 5. Code size without a build step

- No frameworks or large libraries for things the platform already does.
- If a build step is acceptable to the user, a bundler with minification typically cuts script size substantially, and one file means one request. Ask before adding tooling to a project that has none.
- Remove dead code, unused assets and debug-only data from what gets deployed.

## 6. Adapting to devices

- Render at a fixed internal resolution and scale with CSS at whole-number multiples. This makes the cost of a frame the same on every screen.
- Cap the canvas backing store. Do not multiply a full-screen canvas by a `devicePixelRatio` of 3.
- Detect sustained slow frames at runtime and step down quality automatically: fewer particles, no lighting overlay, fewer parallax layers. Offer the same as a manual setting. Tell the user about any visual tradeoff, since that is a design decision.
- Handle resize and orientation change, respect safe areas on notched phones, and prevent page scroll and zoom gestures on the game surface.
- Pause the loop and audio when the tab is hidden to save battery.
- Test with CPU throttling and on a real phone when possible.

## 7. Shipping on GitHub Pages or other static hosts

- Use relative paths for every asset and module. Project sites are served from a subpath, and absolute paths starting with a slash will 404.
- File names are case sensitive on the server even if they are not on the developer's machine. Match case exactly.
- Static hosts usually compress text files automatically. Check that scripts and JSON are served compressed.
- For repeat visits, add a content hash or version query to asset URLs so updates are picked up while unchanged files stay cached. A service worker can make the game work offline, but adds complexity and stale-cache bugs, so add one only when asked.
- Do not commit source art files, large unused assets or generated build output alongside the deployed files unless the user wants them there. Keep repository size reasonable.
- Add a page title, viewport meta tag and a short description so the link previews properly.

## 8. When Canvas 2D is not enough

Stay on Canvas 2D by default. It is simpler, has no dependencies and is fast enough for most 2D games with good practice. Recommend moving to WebGL (directly or through a small renderer such as PixiJS) only when measurement shows the renderer is the limit after the fixes in `game-performance`, typically with several thousand moving sprites, heavy particle counts, many dynamic lights, or per-pixel effects such as distortion and color grading.

If proposing the move, be clear about the cost: it is a rewrite of the render layer, it adds either a dependency or a lot of low-level code, and debugging is harder. Keep game logic independent of the renderer so the switch only touches drawing code. Check current documentation for whichever library is chosen instead of relying on remembered APIs, since these libraries change between major versions.

## 9. Report

Summarize what was measured, what changed, and the before and after numbers for size, request count and load time. List anything not measured and anything the user needs to check on a real device.