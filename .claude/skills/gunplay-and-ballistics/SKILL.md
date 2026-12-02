---
name: "gunplay-and-ballistics"
description: "Shooter gunplay systems for Three.js games: hitscan and projectile bullets, fire rate timing, recoil patterns, spread, aim down sights, damage zones and falloff, penetration, hitboxes, hit feedback, reloads, grenades and time-to-kill tuning. Use when building or tuning how weapons shoot and hit in a game."
---

# Gunplay and ballistics

This skill covers the game logic of shooting. Weapon models, viewmodel rendering, muzzle flash and the visual side of recoil are in realistic-weapons-and-aircraft. Movement rules such as sprint-out delay are in tactical-fps-movement.

## Data-driven weapons

Define each weapon as a data object. No weapon-specific code paths.

```js
const rifle = {
  fireMode: 'auto', rpm: 700, magSize: 30,
  damage: 34, headMult: 1.6, limbMult: 0.9,
  rangeStart: 25, rangeEnd: 50, minDamageFrac: 0.6,
  hipSpread: 3.0, adsSpread: 0.1, moveSpreadAdd: 1.5,
  recoilPattern: [[0,1.2],[0.1,1.1],[-0.15,1.0] /* yaw, pitch per shot */],
  recoilRecovery: 8, adsTime: 0.22, reloadTime: 2.1, emptyReloadTime: 2.6,
  muzzleVelocity: 0, // 0 = hitscan
  penetration: 1.0
};
```

## Hitscan or projectile

- Hitscan (instant ray): right for most rifles, SMGs and pistols at normal engagement ranges. Simple and responsive.
- Projectile (simulated bullet with travel time and drop): use for snipers at long range, launchers, grenades and arrows.
- Either way, the shot originates from the camera center, not the muzzle. The tracer and flash are drawn from the muzzle toward the hit point. Shooting from the muzzle makes close shots miss the crosshair.
- Fast projectiles need a swept test: raycast from the previous position to the new one each step, or they tunnel through thin targets.

## Fire rate timing

Shots per frame must not depend on frame rate.

```js
const interval = 60 / weapon.rpm;
fireTimer += dt;
while (triggerHeld && fireTimer >= interval && ammo > 0) {
  fireTimer -= interval;
  fireShot();
}
if (!triggerHeld) fireTimer = Math.min(fireTimer, interval);
```

Semi-auto fires once per press with a minimum interval, and buffers a press made slightly early.

## Recoil

- Use a fixed pattern per weapon for the first shots (mostly upward, with a learnable sideways drift) plus a small random part. Learnable recoil is what gives COD and Siege weapons a skill ceiling.
- Recoil moves the actual aim, and the player compensates by pulling down. After firing stops, recover only the part the player did not compensate for.
- Shot index resets after a short pause in firing (about 0.3 s).
- Aiming down sights, crouching and attachments multiply recoil down.

## Spread

- Spread is a cone angle around the aim direction. Pick a random direction inside it per shot.
- Hip fire has wide spread. Aiming down sights has almost none, so shots go where the sight points.
- Add spread for moving, jumping and sustained fire (bloom), and shrink it back over time.
- Crosshair size should show current hip spread exactly.
- First shot when aiming and still should be perfectly accurate.

## Aim down sights

- Time to aim is a weapon stat: about 0.15 s for pistols, 0.22 for rifles, 0.35 for snipers and LMGs.
- While transitioning, interpolate spread, FOV, move speed and sensitivity together.
- Scale look sensitivity by the FOV ratio so aiming feels consistent across zoom levels.

## Damage

- Zones: head, upper torso, lower torso, limbs, each with a multiplier.
- Range falloff: full damage up to `rangeStart`, linear drop to `minDamageFrac` at `rangeEnd`.
- Decide time-to-kill first, then derive damage. With 100 health, a COD-like feel is 3 to 5 body shots (about 0.2 to 0.35 s at rifle fire rates). A Siege-like feel is similar to the body with one-shot headshots.
- Campaign enemies can have lower health than the player for a power feel. Keep headshots lethal.

## Hit detection

- Raycast against simple hitbox shapes (capsules or boxes) attached to character bones, tagged by zone. Never raycast the skinned render mesh: it is slow and in Three.js does not follow animation without extra work.
- Update hitbox transforms from the bones after animation each frame.
- Use collision layers so shots ignore the shooter, triggers and cosmetic objects.
- For large levels, raycast the static world through the physics engine (Rapier) or a BVH (three-mesh-bvh), not through `Raycaster` on every mesh.

## Penetration

- Tag world surfaces with a material type and thickness cost: glass and thin wood cheap, drywall moderate, brick and concrete high, steel blocks.
- On hit, find the exit point by raycasting backward from a short distance beyond. If thickness times material cost is under the weapon's penetration budget, continue the shot with reduced damage.
- Cap at 2 or 3 surfaces.
- Spawn exit effects and decals on the far side.

## Hit feedback

Feedback is why shooting feels good, more than the damage math.

- Hitmarker on the crosshair within one frame, with a distinct version and sound for headshots and kills.
- Enemy flinch animation or additive hit reaction in the direction of the shot.
- Impact effect chosen by surface, as described in realistic-weapons-and-aircraft.
- Damage direction indicator and brief screen effect when the player is hit.
- Low health: desaturate, muffle audio, heartbeat. Regenerating health after a few seconds without damage is the COD campaign standard.

## Ammo and reload

- States: ready, firing, reloading, switching, sprint-out, melee. Only ready can fire.
- Tactical reload (round still chambered) is faster than empty reload and gives mag size plus one where realistic.
- Ammo is added at a specific point in the reload animation, not at the end. Cancelling before that point adds nothing.
- Reload cancels on sprint or weapon switch. Auto-reload on empty when the trigger is pressed.
- Weapon switch has holster and draw times per weapon.

## Grenades and melee

- Grenade: projectile with gravity, bounce with energy loss, and a fuse timer. Show a throw arc preview only if the game is casual. Cooking is optional.
- Explosion damage falls off with distance and is blocked by cover using a raycast from the blast center to the target.
- Melee: a short forward sweep test, a lunge of up to about 2 m, and a recovery time before firing again.

## Controller aim assist

Gamepad players need it: slow the look speed slightly when the crosshair is over a target, and add a small rotational pull while strafing near a target. Never snap. Mouse gets none.

## Review checklist

- Does the bullet land exactly where the sight points on the first aimed shot?
- Is fire rate identical at 30 and 144 fps?
- Can a player learn the recoil pattern?
- Does the crosshair reflect real spread?
- Do hits register on animated limbs in the right zone?
- Is every hit confirmed by marker, sound and enemy reaction?
- Was time-to-kill chosen on purpose and tested?