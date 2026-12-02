---
name: "realistic-war-game-series"
description: "Build or extend a series of realistic browser war games (infantry, tank, aircraft and naval entries) on the newest three.js release, with one shared architecture, render standard, asset pipeline, content rules and licence-checked asset list. Use when starting a new realistic war game or adding a game to an existing series."
---

# Realistic war-game series

Use this when building several realistic war games that should feel like one series: an infantry campaign first, then tank, dogfight or naval entries, or more missions for an existing game. The first finished game becomes the reference game. Every later entry shares its quality tiers, gameplay and art separation, and asset and content rules.

If the project already has a `CLAUDE.md`, a README or a copy of a skill like this one, read it first. Where it is more specific than this file, follow it, except on the three.js version (below).

## three.js version

- **New games** start on the newest three.js release, loaded as ES modules through an import map with no build step (or through the project's bundler if it has one). Look up the current version number first and pin it exactly. Add-ons (GLTFLoader, SkeletonUtils, meshopt decoder, Water, Sky) come from `three/addons/` of the same release, or are copied unchanged from that release's `examples/jsm/` into a local `lib/` folder.
- **An existing game on an old release** (for example the r128 global build) is ported to the newest release as its own task before more features are added. Do not write new old-style code, do not mix old and current APIs in one file, and never load two three.js versions on one page.
- **What a port from r1xx global builds usually changes:** `outputEncoding = sRGBEncoding` becomes `outputColorSpace = SRGBColorSpace`; add-on globals become imports; colour management is on by default, so any manual sRGB conversion helpers are removed; `physicallyCorrectLights` is gone and light intensities need retuning; `Clock` becomes `Timer`; helper scripts that expect a global `THREE` have to become modules that import it. Re-check exposure, colour grades and lights by eye after the port, because the same numbers will not look the same.
- If the project's own docs say to stay on an old release, tell the user this skill disagrees, so they can update one or the other.

## Core rules

- Use `game-performance`, `game-render-performance` and the relevant realism skills (`gunplay-and-ballistics`, `ground-vehicles`, `realistic-weapons-and-aircraft`, `realistic-water` and so on) alongside this one.
- **Architecture:** one namespace per game with one `TUNING` object (units in comments); a fixed 60 Hz simulation step with interpolated rendering (max 6 substeps, dt capped at 0.1 s); colliders, navigation and stealth computed from game data and never from rendered output; content such as missions registered as data (for example `Game.missions.register({...})`); heavy art behind an interface with a code-made stand-in, so the game runs before final models exist; versioned saves; `?test` URL hooks for automated bots; a preview or loading gate until the game opens.
- **Render:** Low, Medium and High presets (pixel ratio about 0.85/1/1.5, shadow maps off/1024/2048, pooled point lights 3/5/6, post-processing on Medium and High only); ACES tone mapping with exposure tuned by eye; a single draw and tone-map path; a bloom, grade, vignette and grain composite with named grades (night, dawn, rain, day); a fixed pool of lights rather than creating them at runtime; shaders compiled behind the loading screen (`renderer.compileAsync`); streamed world generation within about 1.5 ms a frame. Put the shared environment and render setup in one module that every game in the series imports, rather than copying it into each game.
- **Assets:** GLB with meshopt compression and WebP textures. Named empties in each model are the contract between art and code (`_body`, `_turret`, `_gun`, `_muzzle`, `_prop`, `_wakeStern`, ...), so a model can be swapped without code changes. Hero vehicles under about 40k triangles, far LOD under 5k. A scripted Blender pipeline for building vehicles gives the most control; otherwise adapt a downloaded model.
- **Content:** no national, political or hate symbols anywhere, textures included (strip roundels, stars, crosses, ensigns); invented, plain faction markings; no manufacturer marks; a content note on the title screen and a Blood setting; no gore; no slow-motion bullet cam.
- **Licences:** CC0 and public domain freely; CC BY 4.0 with a row in `CREDITS.md`; MIT for code. CC BY-NC only if the project is truly non-commercial (no ads, no sales, no paid access); mark each NC asset "NC" in `CREDITS.md` so it can be swapped if that changes, and prefer CC0 or CC BY when an equal option exists. Skip Sketchfab models tagged "NoAI" (their terms forbid AI processing). Never use editorial-only, ripped or extracted game models, or anything without a visible licence.

## Licence-checked starting points (checked Nov 2026; re-check the licence before every use)

- Textures, skies, code: Poly Haven (CC0), ambientCG (CC0, good painted and rusted metal), three.js Water and Sky add-ons (MIT).
- Armour: Dezryelle's Low Poly M4 Early, M4A1(76) and M4A3(76) HVSS on Sketchfab (CC BY 4.0, 27k to 35k triangles); britdawgmasterfunk's Military Landvehicle Kit 1.2 (CC0 per the author, kitbash parts).
- Aircraft: manilov.ap's Spitfire on Sketchfab (CC BY 4.0, about 28k triangles); britdawgmasterfunk's Aircraft_kit_1.1 (CC0 per the author, kitbash parts). This is the weakest category, so plan to build the player's plane.
- Naval: everlasting17th's Bismarck battleship on Sketchfab (CC BY 4.0, about 258k triangles, needs heavy reduction and removal of markings); winyunq's WW2 RTS & SLG Naval Fleet Pack on Fab (CC BY 4.0, stylized, for distant fleets).
- Stylized only (keep out of a realistic series): Quaternius, Kenney, voxel packs.
- Sketchfab and Fab downloads need the user to download the file and attach it, since they require a sign-in. Commit only the processed GLB, not the source download.
