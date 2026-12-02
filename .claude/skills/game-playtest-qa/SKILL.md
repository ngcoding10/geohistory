---
name: "game-playtest-qa"
description: "Test and debug video games by actually running them. Use whenever finishing a change in a game repo, before calling game work done, when hunting a gameplay bug, crash or softlock, or when setting up automated tests, debug tools or CI for a game."
---

# Game playtest and QA

Game bugs rarely show up as failing unit tests. They show up as a blank canvas, a character falling through the floor, or a level that cannot be finished. Code that parses and runs without errors proves little. This skill is about getting evidence from a running game before saying a change works.

The default target is a browser game in vanilla JavaScript on Canvas. The approach (make the game testable, drive it, look at it) applies to any engine.

## 1. Make the game testable

Add these once per project, behind a debug flag so they cost nothing in normal play:

- A state hook: expose a read-only snapshot such as `window.__GAME__.state()` returning the current scene, player position and velocity, lives, score, entity count and level. Tests read this instead of guessing from pixels.
- Seeded randomness: route all gameplay randomness through one generator that accepts a seed (for example from `?seed=123`). Bugs that cannot be reproduced cannot be fixed with confidence.
- A step hook: a way to advance the simulation by an exact number of fixed steps without real time passing, such as `window.__GAME__.step(n)`. This makes tests fast and deterministic. It requires the fixed-timestep loop described in `game-performance`.
- An input hook: a way to set the action map directly (`press('jump')`, `release('jump')`) so tests do not depend on key event timing.
- A debug mode toggled by a key or `?debug=1`: hitbox outlines, frame time, the state snapshot on screen, level skip, invulnerability, and slow motion or frame-by-frame stepping.

If adding these hooks is more than the user asked for, propose them briefly and add the minimum needed to verify the change in hand.

## 2. Run it

Use what is available, in this order:

1. Browser automation already in the repo or environment (Playwright, Puppeteer, a browser tool). Serve the folder with a static server first, since ES modules do not load from `file://`.
2. A headless simulation in Node: import the update logic without the renderer and run it with scripted or random input.
3. If neither is possible, say so. Do not report the change as tested.

Minimum smoke test after any change:

- The page loads with no console errors or failed requests.
- The first screen appears and the game starts from it using real input.
- The player can move and perform the main actions, and the state hook reflects it.
- The game survives a few thousand steps of play, including dying, restarting, pausing and resuming.
- A screenshot of each main state (title, play, pause, game over) has been taken and actually looked at. For canvas games screenshots are required, because the DOM says nothing about what was drawn.

## 3. What to check

Functional:

- Every level can be completed, and every win and lose condition triggers. A scripted or recorded input run that finishes the level is the best regression test a game can have.
- No softlocks: no state where the player is alive and cannot progress or die.
- Restart fully resets state. Leftover timers, entities, listeners and score from the last run are a common bug.
- Pause stops everything, including timers and audio.

Robustness:

- Random-input soak: feed random actions for many thousands of steps with several seeds and assert invariants each step. Useful invariants: no NaN in positions or velocities, the player stays inside level bounds, entity count stays under a cap, score never decreases unexpectedly, lives stay in range.
- Edge inputs: all keys at once, rapid alternation, input during transitions, tab hidden and restored, window resized mid-game.
- Memory: entity and listener counts return to baseline after restarting several times.

Presentation:

- Compare screenshots against the rules in `game-visual-design`: crisp pixels, palette, HUD not covering play.
- Check at a phone-sized viewport and a large desktop viewport, and with touch input if the game supports it.

## 4. Debugging a reported bug

1. Reproduce first. Get the seed, level and inputs, and write the smallest script that triggers the bug. If it cannot be reproduced, say so and add logging or a replay recorder, instead of guessing at a fix.
2. Narrow it with the debug tools: slow motion, single-step, hitbox display, state snapshot before and after the bad frame.
3. Fix the cause, not the symptom. Clamping a position to hide a collision bug leaves the bug in place.
4. Keep the reproduction script as a regression test.
5. Re-run the smoke test, since game systems are tightly coupled and fixes often break something adjacent.

## 5. Automate what is stable

Once a game has the hooks, keep a small `tests/` folder: a smoke test, one completion run per level, and the soak test with fixed seeds. If the repo is on GitHub and the user wants it, add a GitHub Actions workflow that runs them on every push. Keep tests on the state hook and stepping hook and avoid real-time waits, which make tests slow and flaky. Ask before adding dependencies such as Playwright to a project that has none.

## 6. Report honestly

End with a short report: what was run, what passed, what failed, what was not tested and why. Order findings by severity with steps to reproduce. Things that need a human, such as whether the game is fun, whether the difficulty is right and how the audio sounds, should be listed as things for the user to try, not marked as passing.