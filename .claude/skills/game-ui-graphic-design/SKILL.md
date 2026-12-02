---
name: "game-ui-graphic-design"
description: "Graphic design for games: title screens, logos and wordmarks, menus, HUD layout, typography, pixel fonts, icons, dialog boxes, buttons, color and spacing, plus cover art, favicon and store or share images. Use whenever designing or restyling any screen, menu, text or branding in a game, or when UI looks cluttered, generic or unpolished."
---

# Game UI and graphic design

The title screen is the first thing a player sees and the HUD is on screen for the whole game, yet both are usually an afterthought: centered default text on black. This skill applies graphic design fundamentals to everything in a game that is not the world itself. `game-visual-design` owns the palette and pixel rules, and this skill works inside them. The default target is a 2D browser game drawn on Canvas, but the principles hold for HTML overlays and for engines.

## 1. Fundamentals that apply to every screen

- Hierarchy: decide the one most important thing on the screen and make it clearly dominant through size, contrast and position. Then a second level, then everything else. If everything is emphasized, nothing is.
- Alignment: put elements on a grid. For pixel games use a spacing unit (4 or 8 pixels) and make every margin and gap a multiple of it. Misaligned elements by one or two pixels are what make UI look sloppy.
- Proximity: group related items close together and separate groups with space. Space does this better than boxes and lines.
- Contrast: text and key UI need strong value contrast against whatever is behind them. Check in grayscale.
- Repetition: one style for buttons, one for panels, one for headings, reused everywhere.
- Restraint: two fonts at most, a handful of UI colors, generous empty space. Empty space is a design element, not wasted room.

## 2. Typography

- For pixel games use a bitmap font drawn from the sprite atlas, rendered at whole-number scales only. Scaling a pixel font by 1.5 destroys it. Vector fonts drawn with `fillText` blur at small sizes and clash with pixel art.
- One display style for titles and one for body text. Create emphasis with size, color and weight before reaching for another font.
- Sizes follow a simple scale (for example 1x, 2x, 4x of the base font). Avoid many near-identical sizes.
- Uppercase reads well for short labels and titles in pixel fonts. Longer text needs mixed case and line spacing of about 1.5 times the glyph height.
- Keep line length short. Dialog and instructions should wrap at around 30 to 40 characters.
- Text over the game world needs an outline, a drop shadow of 1 pixel, or a backing panel.
- Numbers that change (score, timer) should use fixed-width digits and a fixed anchor so they do not jitter. Pad or right-align.
- Write UI text short and consistent. Same verb for the same action everywhere.

## 3. Title screen and logo

- The game's name is the hero. Make it large, and give it a designed treatment: custom letter shapes or a modified pixel font, a two or three tone fill with highlight and shadow, an outline, and a drop shadow or extrusion in a palette color.
- A logo should work in one color and at small size, so it can become the favicon and share image.
- Compose the screen: logo in the upper third, a scene or character from the game behind or below it, the start prompt in the lower third. Avoid stacking everything dead center with equal spacing.
- Add life: a slow background scroll, a bobbing logo, a blinking start prompt, a character idling. Motion follows `game-sprite-animation`.
- Show the controls or how to start within the first screen. Keep credits and version small in a corner.
- Design original names, logos and title art. Do not imitate an existing game's logo or title screen layout.

## 4. HUD

- Show only what the player needs to decide their next action. Everything else goes to the pause screen.
- Place by importance and by where the eyes are: critical status (health, lives) top-left, score or currency top-right, contextual prompts near the thing they refer to. Keep the center and the player's path clear.
- Prefer icons and bars to words and numbers where the meaning is obvious. Hearts for lives, a bar for health, an icon plus a number for coins.
- Consistent margins from the screen edge, in multiples of the spacing unit, and inside device safe areas.
- Animate changes briefly: a counter pops when it increases, a heart flashes when lost. Changes that happen silently get missed.
- The HUD must survive the busiest background in the game. Test it there.

## 5. Menus, panels and buttons

- Panels: use a 9-slice frame (corners, edges, center) drawn from the atlas so one design fits any size. Give it a border in a palette color and inner padding of at least one spacing unit.
- Buttons and menu items have clearly different states: normal, focused or hovered, pressed, disabled. Focus should be unmistakable, using a cursor icon, a color change and a small movement together.
- Menus must work with keyboard, gamepad and touch. Always show which item is selected, wrap at the ends, and give instant response with a sound.
- Touch targets at least about 48 CSS pixels, with space between them.
- Order options by frequency of use. Put the most likely choice first and pre-selected. Destructive options go last and ask for confirmation.
- Pause, game over and win screens need a clear title, the key result (score, time), and obvious next actions. Dim the game behind them instead of cutting to black.
- Transitions between screens are short and consistent, as in `game-vfx-and-lighting`.

## 6. Icons

- One style for the whole set: same size grid, same outline weight, same level of detail, same light direction.
- Each icon is one simple object with a strong silhouette. Test by viewing it at actual size without its label.
- Use color to group meaning (the reserved danger and reward hues from the palette) but never rely on color alone. Shape must also differ, for players with color vision differences.
- Drawing technique follows `pixel-art-craft`.

## 7. Color in UI

- Draw UI colors from the game palette. Choose one neutral dark for panels, one light for text, one accent for selection and calls to action, plus the reserved danger and reward hues.
- The accent color appears on a small share of the screen. If it is everywhere it stops signalling anything.
- Keep UI saturation slightly below the game's most important sprites so the UI frames the action without competing.

## 8. Branding outside the game

When the game is being shipped or shared:

- Favicon: the simplest mark from the logo or the main character's head, legible at 16 pixels.
- Share or cover image: logo, main character and a hint of the world, composed for the host's aspect ratio, with the name readable at thumbnail size. Use real in-game art so it represents the game honestly.
- Page around the canvas: a background color from the palette, the canvas centered, controls listed below in the same type style. No default white page with a canvas in the corner.
- Screenshots for a page should show gameplay at its most readable moments, at integer scale.

## 9. Verify

Render each screen and look at it at the smallest and largest supported sizes. Check: one clear focal point, everything on the spacing grid, text crisp and readable, selected state obvious, nothing overlapping or clipped, safe margins respected, consistent style across screens. Navigate every menu with keyboard only and with touch only. If the screens cannot be rendered in the current environment, say so and ask the user to check these points.