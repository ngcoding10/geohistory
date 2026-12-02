---
name: "pixel-art-craft"
description: "The craft of drawing pixel art in code or data: characters, enemies, items, tiles and icons at 8 to 64 pixels. Covers shapes, shading, outlines, dithering, clean lines and readable faces. Use whenever creating, redrawing or improving a sprite, tile or icon, or when art looks blobby, noisy, flat or amateur."
---

# Pixel art craft

`game-visual-design` sets the rules a game's art must follow (palette, sizes, outline policy). This skill is about drawing well inside those rules. At 16 pixels every pixel is a decision, and the difference between amateur and good pixel art is mostly a small set of habits. Sprites here are assumed to be defined as data (rows of palette indices) and pre-rendered, but the craft is the same in any tool.

## 1. Process

Work from big to small. Do not start with details.

1. Silhouette: block the whole shape in one flat color. If it is not recognizable as a solid shape, no amount of shading will save it. Fix it here.
2. Flat colors: fill the main regions (skin, clothes, hair) with base colors. Three to five regions at most on a small sprite.
3. Shading: add one shadow tone and one highlight tone per region, following the light direction.
4. Outline and cleanup: apply the outline rule, then remove stray pixels and fix jagged lines.
5. Check at 1x and at the game's display scale, on the actual background it will sit on, and in grayscale.

When revising existing art, find which step it failed at. Most weak sprites fail at step 1.

## 2. Shape and proportion

- Design with big simple shapes. A character is a few blocks: head, body, limbs. Give each character one dominant shape (round, square, triangular) and make it different from other characters.
- Exaggerate. Small sprites need large heads (a third to a half of the height), large hands and feet, and oversized key features such as a hat, weapon or tail. Realistic proportions turn into mush.
- One or two identifying features per character, visible in the silhouette.
- Faces at small sizes: eyes are 1 or 2 pixels, usually with no mouth or nose. Eye placement carries the whole expression. Leave a pixel of space between features.
- Limbs need at least 2 pixels of width to be shaded and to stay visible in motion.
- Leave negative space. Gaps between an arm and the body, or between legs, make the pose readable.
- Use the full canvas, with the feet on a consistent ground line and a pixel of margin where the outline needs it.

## 3. Lines

- Clean lines follow consistent step patterns: runs of 1, or 2, or 3 pixels. A run sequence like 3, 1, 2, 1, 3 looks jagged. Curves change run length gradually (4, 3, 2, 1, 1, 2, 3, 4).
- Avoid doubles: an outline corner should not have an extra pixel making an L that thickens the line.
- Outline lines are 1 pixel wide everywhere.

## 4. Color and shading

- Few colors. Three tones per material (shadow, base, highlight) is enough at 16 pixels, four or five at 32. Share tones between materials where possible so the sprite uses 6 to 12 colors total.
- Build ramps by shifting hue as well as brightness: shadows toward blue or purple and more saturated, highlights toward yellow and less saturated. A ramp made by only adding black and white looks dull.
- Keep enough contrast between adjacent tones to be visible at 1x. Tones that are nearly identical waste a color.
- One light direction for the whole game, normally top-left. Light the top and left faces, shade the bottom and right.
- Shade the form, not the outline. Avoid pillow shading, which is dark edges all the way around with a light center. It makes everything look like a puffy blob.
- Avoid banding, which is rows of tones hugging each other in parallel stripes. Vary the shape of each tone's area.
- Highlights are small and placed where the light hits a curved or shiny surface. One or two pixels is often enough.
- Material shows through contrast: metal has high contrast and sharp highlights, cloth has low contrast, skin is in between.

## 5. Outlines

Follow the project's outline rule. Within it:

- A dark outline in a tinted color (dark purple, dark blue, dark brown) looks better than pure black.
- Selective outlining, where the outline takes a darker version of the adjacent fill color and is lighter on the lit side, makes sprites look more polished at no cost.
- Inner lines separating regions should be lighter than the outer outline, or be replaced by a change of color.
- Sprites must read against both the lightest and darkest backgrounds in the game. An outline is the simplest guarantee.

## 6. Clusters, dithering and anti-aliasing

- Think in clusters, which are groups of same-colored pixels. Avoid orphan pixels (single pixels of a color surrounded by other colors) unless they are deliberate, such as an eye or a glint. Orphans read as noise.
- Dithering (checkerboard blending of two colors) is for large areas or deliberate texture. On small sprites it mostly adds noise. Use it sparingly or not at all below 32 pixels.
- Manual anti-aliasing, which is placing an in-between tone on a jagged step, smooths interior curves. Do not anti-alias the outer edge of a sprite, since it will halo against changing backgrounds.
- Texture comes from a few well-placed pixels (two or three for a brick crack, a short row for grass), not from filling an area with speckle.

## 7. Tiles and items

- Tiles must repeat without visible seams or an obvious grid. Check by drawing a 3 by 3 block of the same tile. Avoid a strong feature in one corner that creates a pattern when repeated.
- Tile contrast is lower than character contrast so the level recedes behind the action. Edges that matter for gameplay (platform tops) get a clear highlight line.
- Items and pickups: one strong shape, a bright highlight, and higher saturation than the environment. They should be identifiable in under a second.
- Icons at 8 to 16 pixels depict one object from its most recognizable angle.

## 8. Animation frames

When drawing frames for the systems in `game-sprite-animation`: draw key poses first, keep volumes consistent between frames, move whole clusters instead of redrawing from scratch so the sprite does not shimmer, and exaggerate motion by at least a pixel or two or it will not be seen.

## 9. Originality and review

Design original characters and art. Do not recreate characters or sprites from existing games, including close variations of them.

Before finishing, render the sprite to an image and look at it if the environment allows. Review against this list: silhouette reads, no orphan pixels, no jagged runs, no pillow shading or banding, light direction consistent, palette respected, readable on the game's backgrounds. If it cannot be rendered and viewed, say so. Art written as data without being seen often has errors, so ask the user to look and report back.