---
name: "browser-game-style-brief"
description: "Use when creating or restyling a browser game: sets a distinct visual identity (palette, shapes, type, lighting, realism level) in a six-line style brief before any drawing code is written, with readability and asset-licence checks. For colour scripts per level, character briefs and environments, also use game-art-direction."
---

# Browser game style brief

Every game should look like it was designed on purpose, and if you make several games, no two should look alike. Do this pass before writing rendering code, and revisit it whenever a game gets new content.

The style lives in a six-line brief at the top of the game's main file, so it travels with the code. Use `game-art-direction` alongside this for what it does not cover: colour scripts per level, character and enemy briefs, and environment themes. If the project already has its own style guide or `STYLE.md`, follow that and use this skill to fill gaps.

## Constraints to check first

- Find out how the game is built and hosted. If it ships as static files with no build step (GitHub Pages, itch.io HTML upload, a plain web host), art has to be made in code (Canvas 2D, WebGL/Three.js, SVG, CSS) or shipped as static assets, and nothing can depend on a bundler.
- Art can be made in code (shapes, gradients, noise, shaders) or use existing images, textures and models, as long as they are free to use: public domain, CC0, or an open licence that allows reuse in this project. Record each asset's source and licence in a `CREDITS.md` and follow any attribution the licence requires.
- Screenshots and art from any game may be studied as reference for style, lighting and composition. Reference is for learning the look, not for copying the file into the project.
- Do not ship copyrighted material: no characters, logos, sprites, textures, fonts or UI ripped from a commercial game. Art in a released game is copyrighted by default unless its licence says otherwise, so check the licence before using a file; if it cannot be confirmed, do not use it.

## Step 1: Write a six-line style brief

Put it as a comment at the top of the game's main file, and follow it:

1. **Mood** in three words (e.g. "damp, fluorescent, uneasy").
2. **Palette**: 1 background family, 1 dominant, 1 accent, 1 danger colour, plus neutrals. Define them once as named constants or CSS variables. Never hard-code a hex value elsewhere.
3. **Shape language**: round, angular or blocky. Pick one and apply it to characters, pickups, UI corners and particles.
4. **Lighting model**: flat, cel-shaded, gradient-lit, fogged or physically based. One per game.
5. **Realism level**: stylized, polished-stylized or realistic (see Step 5).
6. **Type**: one display face for titles and scores, one readable face for body. Load at most two fonts.

## Step 2: Build the palette properly

- Work in HSL or OKLCH. Shift hue as well as lightness between light and shadow (shadows cooler, highlights warmer) instead of adding black or white.
- Keep saturation highest on things the player must notice: the player, pickups, threats. Backgrounds are lower in saturation and contrast.
- The accent colour covers no more than about 10% of the screen.
- Never rely on hue alone to separate teams, enemies or states. Pair colour with shape, pattern or an outline. Check the palette in grayscale: player, threat and pickup must still be distinguishable.

## Step 3: Readability hierarchy

In order of visual loudness: player, immediate threats, interactables, HUD, world, background. Enforce it with:

- **Value contrast**: gameplay objects sit at least ~30% lightness away from what is behind them.
- **Silhouette**: each object type is recognizable as a solid black shape at its smallest on-screen size.
- **Outline or rim light** on gameplay objects when the background is busy.
- **Depth cues** in 3D or layered 2D: fog, desaturation and lower contrast with distance.

## Step 4: Consistency checks

- One line weight, one corner radius scale, one shadow direction per game.
- Pixel art: a single pixel scale for everything, integer scaling, `image-rendering: pixelated`, smoothing off.
- Vector and 3D: consistent level of detail. A highly detailed car next to a flat-colour track looks broken.
- Outside assets from different sources are adjusted (colour, scale, detail) so they look like one set.
- Menus, pause screen and results screen use the same palette and type as gameplay.

## Step 5: Raise realism when the game suits it

Decide the realism level in the style brief. Racing, sports, shooter and sandbox games usually benefit from a more realistic look; puzzle, trivia and arcade games usually do not. A game that already reads well in a stylized look keeps its style and gets polish instead: better lighting, cleaner materials, sharper textures.

When going more realistic:

- **Materials**: physically based materials with roughness and metalness, plus normal maps for surface detail. Vary roughness; uniform shininess looks plastic.
- **Lighting**: one key light with shadows, soft ambient fill, and an environment map for reflections. Use tone mapping and correct colour space so highlights do not blow out.
- **Grounding**: contact shadows or ambient occlusion under every object so nothing floats.
- **Textures**: higher resolution where the camera gets close, with mipmaps and anisotropic filtering. Free-to-use texture and HDRI libraries are fine sources (see the asset rule above).
- **Atmosphere**: distance fog, subtle bloom on bright lights, slight colour grading. Keep post-processing light.
- **Motion**: smooth camera, weight in animation, particles for dust, smoke and sparks.
- **Proportion and scale**: real-world sizes and consistent units.

Realism never outranks frame rate or readability. Every upgrade is gated by `game-render-performance` and must have a lower-quality fallback. In shooters, frame rate wins over every visual upgrade.

## Step 6: Fit the surrounding site, if there is one

If the game is launched from a portfolio, arcade page or other site, its launch card and thumbnail should match that site's look so the collection feels like one place. Inside the game, the game's own style brief wins.

## Before finishing

- Style brief comment exists and the code matches it.
- All colours come from the named palette.
- Grayscale and smallest-size silhouette checks pass.
- The game does not look like another game in the same collection, and contains no copyrighted assets.
- Every outside asset is listed in `CREDITS.md` with source and licence.
- The realism level matches the style brief and holds the frame-rate target.
- Pair with `game-hud-and-feel` for interface and feedback, and `game-render-performance` before committing.
