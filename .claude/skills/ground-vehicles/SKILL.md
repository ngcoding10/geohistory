---
name: "ground-vehicles"
description: "Realistic drivable ground vehicles for Three.js games with Rapier: raycast wheel physics, suspension, engine and gears, tire grip, steering, tanks and tracked vehicles, turrets, enter and exit, chase and cockpit cameras, vehicle materials, damage, dust and engine audio. Use when adding cars, trucks, armored vehicles or tanks."
---

# Ground vehicles

Aircraft are in realistic-weapons-and-aircraft and helicopters in helicopters-and-drones. Materials follow photoreal-materials-and-pipeline. Physics uses Rapier with a fixed timestep as in game-3d-movement-and-camera.

## Model

- Source or author a real model. Wheels, steering wheel, doors, turret and gun barrel must be separate nodes with correct pivots.
- Real scale in meters: a 4x4 is about 4.8 long and 1.9 wide. A main battle tank is about 7 long without the gun and 3.6 wide.
- Budget 30,000 to 60,000 triangles for a drivable vehicle, 5,000 to 10,000 for background ones.
- Collider: a few boxes or a convex hull for the chassis. Never the render mesh.

## Raycast vehicle

Do not simulate wheels as rolling rigid bodies. Use a raycast vehicle: one rigid body for the chassis, and each wheel is a ray cast downward that applies suspension and tire forces. Rapier provides a vehicle controller for this (`world.createVehicleController(chassisBody)`), with wheels added by position, direction, axle, suspension rest length and radius. Check the current Rapier documentation for exact method names.

Per wheel, each physics step:

1. Cast a ray from the mount point down by rest length plus wheel radius.
2. Suspension force along the ray: spring stiffness times compression, minus damping times compression speed.
3. Forward force from engine or brakes along the wheel's heading.
4. Sideways grip force opposing the sideways slip velocity at the contact point.
5. Limit the combined forward and sideways force by grip times load. When exceeded, the tire slides.

## Tuning for weight

- Set real mass: about 2,000 kg for a 4x4, 10,000 for a truck, 60,000 for a tank.
- Center of mass low and slightly forward. A high center of mass rolls the vehicle over in turns.
- Suspension: soft enough to show travel (10 to 25 cm), damped enough to settle in one or two bounces.
- Anti-roll: transfer some force between left and right wheels of an axle to reduce body roll.
- Steering angle shrinks as speed rises, from about 35 degrees when slow to under 10 at top speed.
- Steering and throttle inputs ramp over 0.1 to 0.3 s. Instant inputs feel like a toy.

## Engine and gears

- Torque curve: low at idle, peak in the middle of the rev range, falling near the limit.
- Wheel torque equals engine torque times gear ratio times final drive. Shift up near the top of the range and down when revs fall.
- Brief torque cut on each shift gives the surge and pause that sounds and feels real.
- Engine braking when off the throttle. Brakes on all wheels, handbrake on the rear only.
- Reverse is a separate gear with a lower top speed.

## Surfaces

- Read the surface tag under each wheel: tarmac (high grip), dirt and grass (medium, more slide), mud and sand (low grip, extra drag), water (drag, stall if deep).
- Change dust color, tire sound and skid marks by surface.

## Tracked vehicles

- Model a tank as a raycast vehicle with 5 to 7 ray wheels per side and very stiff sideways grip.
- Steer by driving the two sides at different speeds. Opposite directions spin it on the spot.
- Scroll the track texture UVs by each side's speed. Move the visible road wheels up and down with their rays.
- Slow acceleration, large momentum, and a heavy pitch forward under braking and back when firing.
- Turret: rotates toward the aim point at a limited rate (20 to 40 degrees per second). Gun elevation has limits. The crosshair shows where the gun currently points, separate from where the player is looking.
- Main gun: long reload (4 to 8 s), big recoil rocking the hull, large muzzle blast with dust kicked up around the tank.

## Visual motion

- Wheel meshes spin by distance traveled and move with suspension rays. Front wheels turn with steering.
- Body pitches under acceleration and braking and rolls in turns, from the physics.
- Extras that add life: steering wheel rotation, driver hands, antenna and mirrors with spring wobble, exhaust shake at idle.

## Effects

- Dust or spray from each wheel scaled by speed and slip, colored by surface.
- Skid marks and tire tracks as decal strips on soft ground.
- Exhaust smoke, heavier on acceleration. Diesel is dark.
- Headlights and brake lights with emissive lenses. Headlights as two spot lights with one shadow at most.
- Grass flattening through the interaction texture in realistic-grass.

## Damage

- Health per vehicle with states: intact, damaged (smoke, reduced power), critical (fire, warning), destroyed (explosion, wreck mesh swap, occupants ejected or killed).
- Component damage where it adds play: tires flatten and drag, engine loses power, tracks break and immobilize.
- Armor facing for tanks: front strong, sides and rear weak.
- Wrecks remain as cover.
- Collisions damage the vehicle and whatever it hits, scaled by impact speed.

## Enter, exit and seats

- Interaction prompt near doors. A short enter animation or quick fade.
- Seats: driver, gunner, passengers. Switch seats with a key.
- Hide the on-foot body, attach the player to the seat, change input mapping.
- Exit places the player beside the door after checking the spot is free. Fall back to other sides or the roof.
- Passengers can be shot unless armored.

## Cameras

- Chase: behind and above, following with spring lag, looking slightly ahead of travel direction. Pull back and widen FOV a little with speed. Raycast to avoid clipping into walls.
- Cockpit or driver view: limited look range, body roll visible against the horizon, dashboard and hands in view.
- Gunner view: follows the turret with a sight overlay and zoom.
- Shake from engine, rough ground and impacts.

## Audio

- Engine: crossfade between looped recordings at several rev points and pitch-shift by revs. Separate on-load and off-load loops if available.
- Layers: exhaust, intake, transmission whine, tire roll by surface, wind at speed, suspension thumps, skids.
- Tanks: heavy diesel, track clatter, turret motor whine, gun breech clank.
- Interior view muffles the outside and adds cabin rattles.

## Review checklist

- Does the body squat, dive and roll with inputs?
- Do all wheels touch the ground over bumps?
- Can it be driven hard without flipping in ordinary turns?
- Does grip change by surface?
- Does engine sound follow revs and shifts?
- Is there dust, tracks and a damage progression?
- Can the player always exit to a safe spot?