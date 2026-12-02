---
name: "shooter-enemy-ai"
description: "Enemy and squad AI for campaign shooters in Three.js: sight and hearing, alert states, navmesh pathfinding, cover selection, flanking, suppression, attack tokens, fair accuracy, grenades, friendly squadmates and performance. Use when building or improving AI soldiers in a shooter."
---

# Shooter enemy AI

Campaign AI does not need to be smart. It needs to look smart, be readable and be fun to fight. Enemies that stand in the open, hit every shot or all rush at once are the usual failures. Animation comes from realistic-locomotion-animation and animation-systems. Shooting uses the same weapon data as gunplay-and-ballistics.

## Navigation

- Use a navmesh, not a grid or raw steering. In Three.js, recast-navigation-js generates and queries navmeshes, and three-pathfinding is a lighter option for a prebuilt mesh. Yuka offers general game AI helpers.
- Bake the navmesh from level collision geometry with the agent radius and step height matching the character capsule.
- Smooth paths (string pulling) and steer along them with acceleration, so soldiers do not turn instantly at corners.
- Add local avoidance between agents so they do not stack in doorways.
- Mark off-mesh links for vaults, drops and ladders.

## Perception

Enemies only know what they could plausibly sense.

- Sight: a cone of about 110 degrees with a range, plus a short 360 degree close range. Confirm with line-of-sight raycasts to the target's head and chest.
- Detection is a meter that fills over time, faster when the target is close, moving, standing or lit, slower when crouched, far or at the edge of vision. Acting on a full meter only gives stealth sections and avoids instant spotting.
- Hearing: gunshots, footsteps by gait, explosions and bodies falling emit sound events with a radius. Enemies inside the radius investigate the position.
- Memory: track the last known position of the target. When sight is lost, enemies act on that position, not the real one.
- Shared knowledge: a spotted player is reported to nearby squad members after a short delay, with a shout.

## Alert states

Use a state machine or behavior tree with these top-level states.

1. Idle or patrol: follow waypoints, play ambient animations, talk.
2. Suspicious: turn toward the stimulus, walk to check it, return if nothing is found.
3. Combat: fight using the tactics below.
4. Search: after losing the player, move to the last known position, check nearby cover points, then go back to a heightened patrol.

Add reaction time when entering combat, about 0.3 to 0.6 s with a visible surprise animation. Instant reactions feel like cheating.

## Cover

- Author or generate cover points along walls and objects, each with a facing direction and a type: low (crouch and pop up) or high (lean out the side).
- Score candidate points when an enemy needs cover: protected from the player's current position, has line of fire when leaning or standing, close to the enemy, not too close to the player, not already claimed, and not flanked.
- Claim a point so two soldiers do not pick the same one.
- Cover behavior loop: hide for a random 1 to 3 s, lean or stand, fire a burst, hide again. Reload only while hidden.
- Re-evaluate cover when the player moves to a position that exposes it.

## Squad tactics

A simple squad manager per group creates most of the perceived intelligence.

- Attack tokens: only 2 or 3 enemies may shoot at the player at once. The rest move, take cover or suppress. This keeps fights fair and readable.
- Roles assigned per fight: some hold and suppress from cover, one or two flank along a path that avoids the player's view, shotgun or melee types push.
- Advance when the player is reloading, hurt or hidden for a long time. Fall back when squad numbers drop.
- Grenades: throw one when the player has stayed in the same cover for several seconds. Limit frequency and warn with a shout and an indicator.
- Enemies react to player grenades by running or diving away.
- Suppression: sustained near misses on an enemy make it keep its head down longer.

## Fair shooting

AI accuracy is a design tool, not a simulation.

- The first shots of an engagement deliberately miss close to the player, with tracers and impact effects. This warns the player and gives direction.
- Accuracy ramps up over a second or two of exposure, and resets when the player breaks line of sight.
- Accuracy drops with distance, when the enemy is moving and when it is suppressed.
- Fire in bursts with pauses. Never continuous fire.
- Difficulty settings change accuracy ramp, reaction time, tokens and damage. They should not turn enemies into bullet sponges.

## Voice and tells

Players judge AI by what it announces.

- Barks for every decision: spotted, reloading, flanking, grenade out, man down, lost him, covering.
- Animations that telegraph: pointing, hand signals, blind fire from cover, stumbling when hit.
- A flanker who shouts that he is flanking seems clever. A silent one seems like a cheap spawn.

## Hit reactions and death

- Additive flinch in the direction of the hit, with a short interrupt of the enemy's firing.
- Heavier hits can stagger or knock down.
- Death: directional death clips blended into ragdoll if a physics engine is available, otherwise several death clips chosen by hit direction and stance.
- Bodies and dropped weapons stay briefly, then are pooled.

## Friendly squadmates

- Follow the player loosely, take nearby cover and never block doorways. If the player pushes into them, they step aside.
- They draw fire and hit rarely, so the player still does most of the work.
- They cannot die in normal gameplay or they recover, and they never steal scripted kills.
- They advance when the player advances and call out enemy positions.

## Spawning and encounters

- Place encounters by hand for a campaign: enemy count, entry points and reinforcement triggers.
- Never spawn enemies in the player's view or directly behind the player.
- Give each encounter a clear end.

## Performance

- Do not think every frame. Run decision logic at 5 to 10 Hz per agent, staggered across frames. Movement and animation still update every frame.
- Budget line-of-sight raycasts per frame and share results in the squad.
- Enemies far away or out of sight drop to a cheap update.
- 20 to 30 active soldiers is a sensible ceiling for a browser game.

## Debugging

Build debug drawing early: vision cones, detection meters, current state above each head, claimed cover points, paths and token holders. AI bugs are nearly impossible to fix without it. Pair with game-playtest-qa.

## Review checklist

- Do enemies ever stand in the open with cover nearby?
- Do the first shots miss and warn the player?
- Are at most 2 or 3 shooting at once?
- Does losing sight lead to a search of the last known position?
- Can the player hear what the squad is doing?
- Do enemies use the same doorway without jamming?
- Does the frame rate hold with the largest encounter?