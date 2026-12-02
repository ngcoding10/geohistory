---
name: "game-audio"
description: "Sound effects and music for video games, synthesized in code. Use whenever adding or fixing audio in a game repo: jump, hit and pickup sounds, chiptune or looping music, volume and mute controls, sound that will not play on mobile, or a game that is silent."
---

# Game audio

A silent game feels unfinished no matter how good it looks, and sound is the cheapest feedback channel there is. The default target is a browser game in vanilla JavaScript using the Web Audio API with no audio files and no libraries, because that is what this user normally builds. If the project already uses an engine's sound system (Phaser, Howler, Godot, Unity), use that system and apply only the design sections (1, 4, 5, 6).

## 1. Plan the sound list first

Read the game code and list every event that deserves a sound. Typical set: jump, land, footstep or move, attack, hit dealt, hit taken, pickup, power-up, enemy defeated, UI move, UI confirm, pause, level clear, game over. Each player action and each important change of state gets one. Then decide music: usually one loop per game state (title, play, game over).

Show the user the list before building if it is more than a handful, since taste varies.

## 2. Architecture (Web Audio)

- One `AudioContext` for the whole game, created lazily.
- Browsers block audio until a user gesture. Create or `resume()` the context inside the first keydown, pointerdown or touchend handler, and resume again on `visibilitychange` back to visible. This is the usual cause of sound that works on desktop and not on a phone.
- Routing: each sound goes to an `sfx` gain or a `music` gain, both into a `master` gain, then a `DynamicsCompressorNode`, then the destination. The compressor stops clipping when many sounds overlap.
- Keep audio in its own module with a small interface such as `audio.play('jump')`, `audio.music('level1')`, `audio.setVolume(kind, value)`, `audio.mute(bool)`. Game code should never touch oscillators directly.
- Save mute and volume to `localStorage` inside try/catch, and give the player a visible mute control and a key for it.
- Pause music when the game pauses or the tab is hidden.

## 3. Synthesizing effects

Build each effect from an oscillator or a noise buffer, a gain envelope, and optionally a pitch sweep or filter.

- Always shape volume with an envelope. Ramp up over a few milliseconds and ramp down to near zero before stopping. Starting or stopping an oscillator at full volume makes a click.
- Use `exponentialRampToValueAtTime` for decays and pitch sweeps (it cannot ramp to exactly 0, so end at 0.0001). Schedule with `ctx.currentTime`, never with `setTimeout`.
- Call `stop()` on every oscillator at the end of its envelope so nodes are freed.
- Generate one white-noise buffer at startup and reuse it for every noise-based sound.

Starting recipes, to be tuned by ear:

- Jump: square wave, pitch sweep upward (about 300 to 600 Hz) over 120 ms.
- Coin or pickup: square or triangle, two quick notes a fourth or fifth apart, about 80 ms each.
- Hit or damage: short noise burst through a lowpass filter plus a falling square, about 150 ms.
- Explosion: noise with a lowpass sweeping downward, 300 to 500 ms decay.
- Power-up: rising arpeggio of three to five notes.
- UI move and confirm: very short, quiet blips at two different pitches.
- Game over: slow descending notes.

For a retro sound, stick to square, triangle and noise. Square for leads, triangle for bass, noise for percussion.

## 4. Make it sound good, not just present

- Vary repeated sounds. Randomize pitch by a few percent and volume slightly on each play, or footsteps and shots become irritating within seconds.
- Limit overlap. Cap how many copies of one sound can play at once and enforce a minimum gap (about 30 to 50 ms) so ten simultaneous pickups do not turn into a loud buzz.
- Balance loudness. Frequent sounds are quiet, rare and important sounds are louder. Music sits clearly below effects. Lower the music briefly under big events.
- Sounds should match their visual. Trigger them on the same frame as the hit flash or particle burst.
- Keep effects short. Most should be under 300 ms.

## 5. Music

- Write music as data: tempo, and per track an array of notes with durations. Keep the sequencer generic.
- Schedule notes ahead of time on the audio clock. Use a lookahead scheduler: a timer that fires every 25 ms or so and schedules any notes falling in the next 100 ms using `ctx.currentTime`. Timing notes directly with `setInterval` or the game loop drifts and stutters when the frame rate dips.
- Loops should be at least 8 to 16 bars with some variation, and must loop without a gap or click.
- Compose original music. Do not transcribe or imitate the melody of an existing game's soundtrack, even for a homage.

## 6. Verify honestly

Audio cannot be heard from a coding session. Check what can be checked: no console errors, the context reaches the `running` state after a gesture, every event in the plan has a call site, no nodes left running. Then tell the user plainly that the sounds are untested by ear and list which ones most need a listen (loudness balance and the music loop especially). Put every tunable (pitches, durations, volumes) in one data table so adjusting by ear is a quick edit.