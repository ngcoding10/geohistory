---
name: "game-hud-and-feel"
description: "Use when adding or changing the HUD, menus, effects, animation, or screen layout of any browser game, so it reads clearly and feels responsive on desktop and phones."
---

# HUD, menus, and game feel

Apply this after the art direction is set (see `browser-game-style-brief`).

These are the baseline rules for every browser game. For the detailed craft, load one more skill by game type and let it fill in what is not written here: `shooter-hud-and-menus` for shooters, `game-ui-graphic-design` for title screens, logos, panels and icons, `game-visual-design` for 2D canvas games. Where one of them disagrees with this file, this file sets the baseline unless the project has its own documented UI rules.

## HUD

- Show only what changes a decision right now. Everything else goes in the pause menu.
- Anchor to corners and edges; keep the center third of the screen clear during play.
- Build the HUD in DOM/CSS layered over the canvas unless it must be in-world. DOM text is crisp at any resolution and cheaper to update. Update a HUD element only when its value changes.
- Numbers use tabular figures (`font-variant-numeric: tabular-nums`) so they do not jitter.
- Minimum text size 14px on phones, 16px on desktop. Text over gameplay gets a solid or blurred backing plate or a dark outline, never bare text on a moving scene.
- Text contrast at least 4.5:1 against its plate.
- Use SVG icons, not emoji.
- Respect notches: pad with `env(safe-area-inset-*)`.

## Menus and screens

- Every game has: title, how-to-play (controls shown as pictures of keys or touch zones), pause, and results. All share the game's palette and type.
- One primary action per screen, visually the loudest thing on it.
- Menus work with keyboard, mouse, and touch. Visible focus states.
- Multiplayer: show connection state, player names/colors, and who is the host in the lobby. Give each player a color and a shape or label.

## Layout and scaling

- Design to a reference resolution and scale the canvas to fit, preserving aspect ratio. Letterbox with a styled background, never stretch.
- Handle resize and orientation change. On phones in portrait for a landscape game, show a rotate prompt.
- Touch controls: targets at least 48px, placed in thumb reach at the bottom corners, semi-transparent, and never over the HUD. Set `touch-action: none` on the game surface.

## Feedback ("juice")

Every player action and every important event gets a response within one frame, on at least two channels (visual plus sound, or visual plus motion).

- **Hits and pickups**: brief flash or scale pop (80 to 150 ms), a few particles in the object's color, optional 2 to 4 frame hit-stop for heavy impacts.
- **Screen shake**: small, short, decaying, and scaled to the event. Trauma-based shake (shake = trauma squared) feels better than a fixed offset.
- **Motion**: ease everything. Use ease-out for things arriving, ease-in for things leaving. Squash and stretch on jumps and landings. No linear tweens on UI.
- **Speed**: convey it with camera FOV or zoom, motion lines, and trailing particles rather than only moving the background faster.
- **State changes** (low health, last lap, boost ready): change color and add a second cue such as a pulse or icon.
- Animate with time deltas, not frame counts, so feel is identical at 60 and 120 Hz.

## Restraint

- Effects must never hide the player or a threat. If an effect covers gameplay, shrink it or shorten it.
- Cap simultaneous particles and shake so a busy moment stays readable.
- Honor `prefers-reduced-motion`: disable shake, flashes, and large camera moves, and offer the same toggle in settings.
- No full-screen flashes faster than three per second.

## Before finishing

- Play on a phone-sized viewport and a wide desktop viewport.
- A new player can tell what to do within five seconds of the first screen.
- Screenshot mid-action: the player, the nearest threat, and the score are each findable at a glance.
- Run `game-render-performance` checks before committing.