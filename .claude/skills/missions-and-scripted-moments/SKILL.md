---
name: "missions-and-scripted-moments"
description: "Campaign mission scripting for shooters: objectives, triggers, checkpoints, scripted sequences and set pieces, in-engine cutscenes, companion dialogue and subtitles, breach moments, fail states and a mission timeline system in JavaScript. Use when building or structuring story missions in a game."
---

# Missions and scripted moments

A COD campaign is a sequence of authored moments stitched to systemic combat. This skill covers the stitching. Level layout comes from shooter-level-design, enemies from shooter-enemy-ai, cutscene lighting from cinematic-lighting-and-grading.

## Mission as data

Describe a mission as an ordered list of beats. Keep script logic out of the engine code.

```js
const mission = [
  { id: 'insert', type: 'sequence', run: introSequence },
  { id: 'reach_gate', type: 'objective', text: 'Reach the gate', trigger: 'vol_gate' },
  { id: 'clear_yard', type: 'objective', text: 'Clear the yard', until: () => squad('yard').allDead() },
  { id: 'breach', type: 'sequence', run: breachSequence, checkpoint: true },
  { id: 'extract', type: 'objective', text: 'Get to the helicopter', trigger: 'vol_lz', timer: 90 },
];
```

A small runner advances beat by beat. Each beat can start, update, complete and clean up.

## Triggers

- Trigger volumes: invisible boxes that fire once when the player enters. They start encounters, dialogue, events and checkpoints.
- Condition triggers: all enemies in a group dead, an object destroyed, a timer elapsed, the player looking at something.
- Look triggers are how set pieces happen in view: the event waits until the thing is on screen, with a timeout so it still happens.
- Draw trigger volumes in a debug view. Unfired or double-fired triggers are the most common mission bug.

## Objectives

- One clear current objective in plain words. Show it briefly on change and on request.
- World marker with distance for the current goal. Allow it to be turned off.
- Objective types to mix: reach, clear, defend for a time, destroy, plant and escape, escort, stealth without alarm, snipe targets, vehicle or turret section.
- Optional side objectives add replay value without blocking progress.

## Checkpoints

- Save at the start of each major beat and after each hard fight. Never right before a death that cannot be avoided.
- Store: beat index, player position and facing, health, weapons and ammo, and the state of anything persistent.
- On death, reload within 2 to 3 s to the checkpoint with enemies for the current beat reset.
- Dying should cost at most a minute or two of progress.

## Sequence system

Scripted moments are timelines of actions. Async functions read well for this.

```js
async function breachSequence(ctx) {
  ctx.lockPlayer({ look: 'limited' });
  await ctx.say('ally1', 'Stack up.');
  await ctx.playAnim('ally1', 'plant_charge');
  await ctx.wait(0.8);
  ctx.explode('door_3');
  ctx.setTimeScale(0.35);
  ctx.spawn('room_enemies');
  await ctx.until(() => ctx.group('room_enemies').allDead(), { timeout: 6 });
  ctx.setTimeScale(1);
  ctx.unlockPlayer();
}
```

- Provide helpers: wait, until, say, playAnim, moveTo, spawn, explode, camera shake, time scale, lock and unlock controls, fade, play sound, set objective.
- Every wait must be cancellable for skipping and checkpoint reloads.
- Drive waits from game time, not wall-clock time, so pausing works.

## Set pieces

The moments players remember. Each is a sequence with heavy feedback.

- Breach and clear with slow motion.
- Building collapse, bridge demolition or vehicle crash near the player.
- Helicopter arrival or airstrike on a marked target.
- Ambush that interrupts a calm walk.
- Chase or escape under a timer.
- Keep the player in control when possible, even if only to look around. Taking control away entirely should be brief.
- Build the event from parts already made: destruction swaps, explosions, camera shake, sound, ally shouts.

## In-engine cutscenes

- Animate cameras and characters in Blender and export them in one glTF. Play camera animation by copying the animated camera node's transform to the game camera.
- Letterbox bars, narrower FOV and depth of field mark cutscenes.
- Blend from the gameplay camera into the first shot and back out to gameplay facing the next goal.
- All cutscenes are skippable after a short hold. Skipping jumps the world to the end state.
- Keep them short. Under 30 s between gameplay sections is a good rule.

## Dialogue and companions

- Dialogue is a queue with priorities: story lines over combat barks. One speaker at a time.
- Subtitles always available, with speaker names, readable size and a background.
- Companions deliver direction in the world: they run ahead, point, wait at doors and call out threats. This replaces interface markers.
- Radio chatter fills travel time with story.
- Repeat reminders if the player idles, with a few variations and long gaps.

## Player freedom and failure

- Handle the player ignoring the script: going the wrong way, running ahead of allies, shooting during stealth.
- Soft boundaries first (ally calls the player back, warning), then fail the mission.
- Fail states: death, objective lost, timer expired, alarm in stealth. Say why in one line and reload fast.
- Never soft-lock. Every waiting condition has a timeout or fallback, and scripted allies teleport forward out of sight if they get stuck.

## Pacing a mission

- 10 to 20 minutes per mission with 4 to 7 beats.
- Open with atmosphere, build to the first contact, escalate, peak at the set piece, end with a short release.
- Chart intensity over time on paper before building.

## Review checklist

- Is the mission defined as data with a runner?
- Can every trigger be seen in a debug view?
- Is there a checkpoint before and after each hard section?
- Can every sequence be skipped and cancelled cleanly?
- What happens if the player runs past everything?
- Is there one memorable set piece?
- Are subtitles on and readable?