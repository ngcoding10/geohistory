---
name: "game-art-direction"
description: "Define and keep a cohesive art style for a game: visual concept, mood, shape language, color scripts per level, character and enemy design, environment themes, a written style guide and consistency audits. Use at the start of any new game, when adding a new character, enemy, level or biome, or when a game's art feels mismatched, generic or lacking identity. For a quick six-line brief on a browser game, pair with browser-game-style-brief."
---

# Game art direction

Good individual sprites do not add up to a good-looking game. What players remember is a consistent identity: a mood, a world, a set of shapes and colors that belong together. This skill is the planning layer that sits above the others. It decides what the game should look like and why. `game-visual-design` turns those decisions into rendering rules, `pixel-art-craft` draws the assets, and `game-ui-graphic-design` applies them to screens.

Use this before drawing anything for a new game, and again whenever new content is added. For a browser game, `browser-game-style-brief` gives a short in-code version of the brief; use this skill for the fuller style guide, color scripts, character briefs and environments.

## 1. Start from the game, not from a style

Ask what the game is about and how it should feel to play: tense, cozy, silly, eerie, heroic. Write it as three adjectives. Every later choice is tested against them. If the user has not said, propose a direction in a few sentences and confirm before building, since art direction is a matter of taste and expensive to redo.

Then fix the constraints, because constraints create style:

- Resolution and sprite size.
- Palette size.
- What can be drawn in code versus what needs image files.
- How much art is realistic to make. A small consistent set beats an ambitious inconsistent one. Count the assets needed and cut scope before lowering quality.

## 2. Visual concept

Write one or two sentences that describe the look in concrete terms, specific enough that two people would draw similar things from it. For example: a rain-soaked rooftop city at dusk, chunky 16-pixel characters with oversized heads, cool blue-purple world with warm orange lights as the only saturated color.

Give it a hook, which is one distinctive visual idea the game owns: an unusual palette, a strong lighting idea, a signature shape, a recurring motif. Generic retro platformer is not a concept.

Draw on real-world references (architecture, weather, eras, materials, cultures, nature) more than on other games. Influence from a genre is fine. Copying a specific game's characters, sprites, logo or distinctive look is not. Homages get original characters and art.

## 3. Shape language

Shapes carry meaning before detail does. Decide them deliberately and use them consistently:

- Round shapes read as friendly, soft, safe.
- Square shapes read as sturdy, stable, heavy.
- Triangular and spiky shapes read as dangerous, fast, aggressive.

Apply this across the cast: the player and allies share one family of shapes, enemies another, so friend and foe are distinguishable by silhouette alone, without relying on color. Hazards are pointed. Pickups are simple and rounded. Bosses exaggerate the enemy shape language at larger scale.

Keep proportions consistent across characters (head-to-body ratio, limb thickness, eye style) so they look like they come from the same world.

## 4. Color script

Plan color across the whole game, not per sprite:

- Assign roles in the palette: world neutrals, the player's colors, the enemy family's colors, the reserved danger hue, the reserved reward hue, UI colors.
- The player's main color appears nowhere in the environment, so the player is always findable.
- Give each level or area a dominant hue and mood, and sequence them to support pacing: calm areas cooler and lower contrast, climactic areas warmer or higher contrast. List them in order as a short table of area, dominant colors, mood and time of day.
- Vary areas by changing background and lighting colors while keeping character colors constant. This gives variety cheaply and keeps the cast recognizable.
- Check each area's combination in grayscale so gameplay elements still separate from the background.

## 5. Characters and enemies

For each one, write a short brief before drawing: role in the game, one-line personality, dominant shape, key feature, colors, and what it must be distinguishable from.

- The player character needs the strongest, simplest silhouette and the highest contrast in the game.
- An enemy's appearance should tell the player what it does. A charging enemy leans forward and has a pointed front. A shooter has a visible barrel or mouth. A stompable enemy has a flat top, and one that hurts from above has spikes there.
- Variants (tougher versions) change color and add one visible feature, keeping the base shape so players transfer what they learned.
- Line the whole cast up side by side at game scale. Each silhouette should be distinct, and they should look like one family.

## 6. Environments

- Each area has a theme with a few signature props and a material (stone, wood, metal, cloud). Three to five distinctive props per area are enough to give it identity.
- Separate the planes clearly: gameplay surfaces highest in contrast and cleanest in shape, background decoration lower in contrast, far background lowest. The player must never have to guess what is solid.
- Tell a little story with placement: a broken bridge, lights in windows, a trail of clues toward a secret. The world should look like it exists for a reason.
- Use repetition with variation, with tile variants and prop placement following `game-sprite-animation`.

## 7. Write the style guide

Put the decisions in a short file in the repo (for example `STYLE.md`) so they survive between sessions and every future change follows them. Keep it to a page:

- The three mood adjectives and the visual concept.
- Resolution, tile and sprite sizes.
- The palette with named colors and their roles.
- Outline rule, light direction, shading tone count.
- Shape language for player, enemies, hazards and pickups.
- Proportion rules for characters.
- The color script table per area.
- Font and UI rules.
- A short list of things to avoid.

If a `STYLE.md` or equivalent already exists, read it first and follow it. Update it when the user approves a change in direction. Do not let the code and the guide drift apart.

## 8. Consistency audit

When asked to improve a game's look, or after adding content, review the whole game against the guide before touching individual assets:

- Do all sprites share pixel size, outline rule, light direction and shading depth?
- Are any colors outside the palette or used against their role?
- Does every character fit the shape language and proportions?
- Does any asset look like it came from a different game?
- Do UI, effects and world share one style?

Report the findings ranked by how much each hurts the overall impression, and fix the most damaging inconsistencies first. Bringing the weakest asset up to the standard of the rest usually improves a game more than polishing the best one.

## 9. Be honest about limits

Art direction is subjective, so present choices as proposals with reasons and let the user decide. Art produced as code or data cannot be judged without being seen. Render and look when the environment allows, and otherwise say plainly that the result is unreviewed and ask the user for their reaction.