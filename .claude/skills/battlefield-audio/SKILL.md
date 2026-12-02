---
name: "battlefield-audio"
description: "Realistic combat audio with the Web Audio API for shooters: layered gunshots, distance and environment tails, bullet cracks and whizzes, explosions, 3D positioning with HRTF, occlusion, reverb zones, mixing and ducking, voice barks, ambience and dynamic music. Use when a shooter sounds thin, flat or unconvincing."
---

# Battlefield audio

Sound is about half of how powerful and real a shooter feels. Basics of Web Audio setup, unlocking on mobile and synthesized sounds are in game-audio. Footsteps are in first-person-body-and-footsteps. This skill covers recorded, layered combat sound.

## Use recordings

Synthesized sound cannot reach realistic gunfire. Use recorded samples from CC0 libraries (Freesound with the CC0 filter, Sonniss free game audio bundles) and record licenses. Convert to Ogg or AAC, mono for anything positioned in 3D.

## Mixer structure

Build a bus graph once.

```
sources -> category bus (weapons, explosions, foley, voice, ambience, music)
        -> master bus -> compressor/limiter -> destination
```

- Each category has a GainNode for volume settings and ducking.
- A DynamicsCompressorNode on the master as a limiter stops clipping when many sounds overlap.
- Reverb is a send: category buses feed a ConvolverNode whose impulse response changes by environment.

## Gunshot layers

One gunshot is several sounds played together.

1. Transient: the sharp crack, very short and loud.
2. Body: the low punch that gives weight.
3. Mechanical: bolt, action and trigger sounds, heard mostly by the shooter.
4. Tail: the echo of the shot in the environment, 1 to 3 s.
5. Sub or sweetener: optional low thump for large calibers.

- The tail depends on where the shooter is: open field (long diffuse echo), urban street (slapback off buildings), small room (short boomy ring). Pick the tail set from the shooter's zone.
- For automatic fire, play transient and body per shot and one tail when firing stops, so tails do not pile up.
- Variation: 3 to 5 samples per layer, random choice without immediate repeat, pitch within about 3%, slight volume variation.
- The player's own weapon is mixed in stereo, unpositioned, with more mechanical detail and more low end.

## Distance

Gunfire changes character with distance. Volume alone is not enough.

- Use at least two sample sets per weapon: close and distant. Crossfade between them from about 30 to 100 m.
- Distant shots lose the transient and high frequencies and become a dull pop with a long tail.
- Sound travels at 343 m/s. Delay playback by distance divided by 343. A sniper's muzzle flash is seen before the shot is heard.
- Bullet crack: a supersonic bullet passing near the listener makes a sharp snap before the muzzle sound arrives. Play a crack or whizz when a bullet path passes within a few meters of the player, positioned at the closest point. This is what makes incoming fire frightening.
- Ricochets and impact sounds by surface near the player.

## 3D positioning

- Use PannerNode with `panningModel: 'HRTF'` for important positioned sounds (enemy fire, voices, footsteps). Use the cheaper equal-power model for minor sounds.
- Update the AudioListener position and orientation from the camera every frame.
- Distance model: inverse with a reference distance of a few meters for gunfire, shorter for foley. Set a maximum distance beyond which sounds are not started at all.
- Add a little of the sound to the reverb send as distance grows, so far sounds are more echo than direct.

## Occlusion

- Raycast from the listener to the sound source. If blocked, route the sound through a low-pass BiquadFilterNode and reduce gain.
- Scale by what blocks it: a thin wall muffles lightly, a floor or thick wall heavily.
- Smooth the filter cutoff over about 0.1 s to avoid clicks as sources move behind corners.
- Budget the raycasts. Update occlusion for each source a few times per second.

## Environment reverb

- Tag zones in the level: outdoor open, street, forest, small room, hall, tunnel, vehicle interior.
- Each zone has an impulse response and a send level. Crossfade between two convolvers when the player changes zone.
- The player's weapon, footsteps and voice all pick up the room. Stepping indoors should be heard at once.

## Explosions

- Layers: initial crack, deep boom, debris falling and scattering afterward, a long rumbling tail.
- Delay by distance. Far explosions are low rumbles only.
- Very close blasts: duck everything, apply a low-pass to the master for 2 to 4 s, add a ringing tone, then recover gradually.

## Voice

- Barks from shooter-enemy-ai are positioned in 3D and go through occlusion and reverb.
- Radio voices are unpositioned with a band-pass filter, light distortion and a click at start and end.
- Priority system: story dialogue over squad barks over enemy barks. Limit to one or two voices at once.
- Shouted lines for combat, quiet lines for stealth. Record or source both.

## Ambience and foley

- A looping bed per zone (wind, distant city, insects, room tone) plus random one-shots placed around the player (distant gunfire, dogs, creaks, birds, aircraft).
- Distant battle sounds make the world feel larger than the level.
- Weapon foley: handling rattles on movement, aim-in and aim-out sounds, magazine and bolt sounds synced to animation events.
- Shell casings landing on the correct surface type.

## Mix and dynamics

- Loudness hierarchy: explosions and the player's weapon on top, then enemy fire, voice, foley, ambience, music.
- Ducking: lower ambience and music while weapons fire, and lower everything except voice under important dialogue.
- Leave quiet moments. Constant loudness has no impact. Silence before an ambush makes it hit harder.
- Voice limit: cap simultaneous sources (about 32), dropping the quietest and farthest first.

## Music

- Layered stems that fade in with combat intensity: ambient pad for exploration, percussion for tension, full arrangement for combat.
- Transition on bar boundaries where possible, or with short stingers.
- No music at all in tense stealth or tactical multiplayer rounds is a valid choice.

## Review checklist

- Does each gunshot have a transient, body, mechanics and an environment tail?
- Do distant shots sound different, and arrive late?
- Do near misses crack past the player?
- Does walking indoors change the sound of everything?
- Are sounds muffled behind walls?
- With eyes closed, can enemy direction and distance be judged?
- Does the mix stay clean with a full firefight and an explosion?