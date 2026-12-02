---
name: "shooter-hud-and-menus"
description: "HUD and menu design for first-person shooters: crosshair, hit markers, ammo and health, damage direction, compass and objective markers, grenade warnings, interaction prompts, kill feed, scoreboards, loadout screens and settings for sensitivity, FOV and accessibility. Use when designing or fixing a shooter's on-screen interface."
---

# Shooter HUD and menus

General interface craft (type, spacing, icons, title screens) is in game-ui-graphic-design. This skill covers what a shooter specifically needs and how to keep it out of the way. Hit feedback rules come from gunplay-and-ballistics.

## Principles

- The center of the screen belongs to aiming. Keep it clear except for the crosshair and hit feedback.
- Show information when it changes or matters, then fade it. A realistic shooter has a quiet screen.
- Read in a glance: large numbers, simple icons, no decorative frames.
- Build the HUD as HTML and CSS over the canvas. It is sharp at any resolution and cheap. Use the 3D scene only for world-anchored markers.

## Layout

- Bottom right: weapon name, ammo in magazine (large) and reserve (small), fire mode, grenades.
- Bottom left: health or squad status, stance icon.
- Top center: compass strip with objective and enemy-fire markers.
- Top left or center left: current objective text when it changes.
- Top right: kill feed or mission notifications.
- Keep everything inside a safe margin of about 5% from the edges and scale with screen height.

## Crosshair

- Four lines and an optional center dot. Gap equals current hip-fire spread, so it opens when moving and firing.
- Hide it when aiming down sights. The weapon's own sight takes over.
- Hide or change it when sprinting, reloading or when the weapon is blocked.
- Color changes over enemies or allies if the game is casual. A tactical game leaves it neutral.
- Offer options: color, size, dot only, off.

## Hit and damage feedback

- Hit marker: a small X at the crosshair for 0.1 to 0.2 s. Different color or shape for headshots and for kills. Paired with a sound.
- Damage direction: an arc around the screen center pointing toward the attacker, fading over 1 to 2 s.
- Health: with regenerating health, show damage through screen-edge effects that deepen as health drops and clear as it returns. A health number is optional.
- Low health: desaturated image, heartbeat, heavier breathing.
- Flash and concussion effects replace the HUD briefly.

## Ammo

- Magazine count turns warning color under about 25% and shows a reload prompt when empty.
- Reload progress can be a thin ring or bar, or left to the animation alone.
- Weapon swap shows the weapon list briefly, then hides.

## Navigation

- Compass strip with bearings. Objective markers slide along it. Gunfire from unseen enemies shows as brief red ticks.
- Objective marker in the world: a small diamond with distance, clamped to the screen edge with an arrow when off screen. Fade it when the player aims near it so it does not cover targets.
- Minimap only if the game design wants it. Siege and campaign play usually work better without one.
- Squad mates get small markers above them, hidden when close and in view.

## Warnings and prompts

- Grenade indicator: icon with an arrow pointing to the grenade when it is within lethal range.
- Interaction prompt: key icon plus a verb, near the object or at lower center. Hold-to-confirm for important actions with a progress ring.
- Contextual hints for new mechanics, shown once.
- Subtitles at lower center with speaker name and a dark background, never overlapping the ammo block.

## Multiplayer elements

- Kill feed: killer, weapon icon, victim. Lines fade after about 5 s. Highlight the player's own lines.
- Scoreboard on hold: teams, score, kills, deaths, ping.
- Round state: timer, score, objective status at top center.
- Teammate outlines or name tags through walls if the mode allows.
- Death screen: who killed the player, from where, with what. Killcam is optional.

## Menus

- Main menu: continue, new game or play, loadout, settings, quit. The background is the game itself: a slow camera on a lit scene or the player's character.
- Pause: resume first, then settings, restart checkpoint, quit.
- Loadout: weapon on a 3D turntable with stat bars (damage, range, recoil, handling), attachment slots, and clear comparison when changing a part.
- Fast navigation. No long animated transitions between menu screens.
- Full keyboard, mouse and gamepad support with visible focus.

## Settings that shooters must have

- Mouse sensitivity, separate aim-down-sights multiplier, invert Y.
- Field of view slider, 60 to 110 degrees.
- Toggle or hold for crouch, sprint, aim and lean.
- Key rebinding.
- Head bob and camera shake strength.
- Graphics quality presets and a resolution scale.
- Master, music, effects and voice volume.
- Subtitles on by default, with size options.
- Colorblind-safe options for enemy and ally colors. Never rely on red versus green alone.
- Save settings in localStorage and apply them before the first frame.

## Style

- Thin lines, condensed sans-serif type, white or pale text with a soft shadow for contrast over any background.
- One accent color for the player's team or faction and one alert color.
- Slight transparency. Optional subtle curvature or parallax to feel like a visor display, kept minimal.
- Animate changes with short fades and small slides of 100 to 200 ms.

## Review checklist

- Is the area around the crosshair clear?
- Does every element either inform an immediate decision or hide itself?
- Is every hit, kill and incoming hit confirmed on screen and in sound?
- Can the game be played with the HUD scaled for a phone and for a large monitor?
- Are sensitivity, FOV and subtitles adjustable?
- Can the game be read without telling red from green?