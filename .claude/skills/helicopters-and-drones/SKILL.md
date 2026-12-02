---
name: "helicopters-and-drones"
description: "Realistic helicopters and drones for Three.js games: helicopter flight model with collective, cyclic and yaw, rotor blur, downwash on dust, grass and water, door guns and rockets, AI helicopters on paths, quadcopter and rover drones, drone camera feeds and rotor audio. Use when adding helicopters, gunships or recon drones."
---

# Helicopters and drones

Fixed-wing flight is in realistic-weapons-and-aircraft. Ground vehicles, damage states and seats are in ground-vehicles. Effects use explosions-smoke-and-fire.

## Helicopter model

- Separate nodes with correct pivots: main rotor hub, each blade if they droop or fold, tail rotor, doors, landing gear, guns and pods.
- Real scale: a utility helicopter is about 15 to 20 m long with a main rotor about 14 to 16 m across.
- Materials: matte military paint, panel lines and rivets in the normal map, exhaust soot streaks, oil stains near the rotor mast, scratched glass canopy with reflections.
- Interior visible through open doors needs seats, crew and equipment.

## Rotors

- Below about a quarter of flight speed, spin the real blade meshes.
- Above that, crossfade to a translucent disc with a radially blurred blade texture that rotates slowly, sometimes appearing to turn backward. Keep faint blade streaks so the disc is not a flat circle.
- Blades droop when stopped and cone upward slightly under load.
- The disc tilts a little in the direction of flight.
- Tail rotor gets the same treatment.
- Shadow: a flickering rotor shadow over the cockpit and ground sells it. Fake it with a rotating shadow texture if real shadows are costly.

## Helicopter flight model

A helicopter is one rigid body with thrust along its rotor axis.

- Collective: sets rotor thrust along the helicopter's local up axis. Hover happens when thrust equals weight.
- Cyclic: pitches and rolls the body. Because thrust follows local up, tilting forward sends part of the thrust forward and the helicopter accelerates that way.
- Pedals: yaw from the tail rotor.
- Drag slows it in proportion to speed squared, more sideways than forward.

Thrust needed to hover: T = m × g

- T is rotor thrust in newtons.
- m is the helicopter's mass in kilograms.
- g is gravitational acceleration, 9.81 m/s².

When the body is tilted by angle θ (theta) from vertical, the vertical part of thrust is T × cos θ and the horizontal part is T × sin θ. So a tilted helicopter must add collective to hold altitude, and it accelerates horizontally at about g × tan θ.

Feel details:

- Rotor speed and thrust respond with a lag of about half a second. The machine is heavy.
- Ground effect: extra lift within about one rotor diameter of the ground makes landings cushion.
- At speed, the tail acts as a fin and the nose aligns with travel direction.
- Slight constant drift and wobble that the pilot or assist must correct.

## Control assists

Raw helicopter controls are too hard for most players. Offer levels.

- Arcade: stick sets desired horizontal velocity, a key each for up and down, automatic leveling and altitude hold. The model tilts to match.
- Assisted: player controls tilt and collective, with auto-level when the stick is released and yaw coordinated in turns.
- Full: no assists.
- Limit maximum tilt to about 30 to 35 degrees in assisted modes.

## Downwash

The rotor's effect on the world is what makes a helicopter feel present.

- Raycast down from the rotor. Within about 15 to 20 m of the ground, spawn a ring of dust, sand, snow or water spray expanding outward, colored by the surface tag. Strength rises as height falls.
- Push grass, bushes and tree canopies outward from the point below the rotor through the shared wind and grass interaction systems.
- On water, a circular ripple pattern and mist.
- Loose props and smoke get pushed. Cloth and flags whip.
- Dust reduces visibility during landing, a real hazard that adds tension.

## Weapons and roles

- Door gun: a mounted machine gun with a limited arc, strong tracer stream and shell casings pouring out. The classic campaign turret section.
- Rockets: fired in pairs from pods with smoke trails, slight spread and a short arming distance.
- Chin gun slaved to where the gunner looks, with a limited turn rate.
- Flares: bright falling points with smoke trails that draw off missiles.
- Transport: rope or landing insertion and extraction sequences scripted through missions-and-scripted-moments.

## AI and scripted helicopters

- Most helicopters in a campaign are not physically simulated. Move them along authored spline paths with speed control, and add procedural tilt: bank into turns, nose down when accelerating, nose up when slowing.
- Hover with small drift and bob.
- Attack runs: approach, fire, break away, circle back.
- Shot down: tail rotor failure spin, smoke trail, descending spiral, crash explosion and wreck. A memorable set piece.

## Drones

- Quadcopter: small, fast, very responsive. Four rotors, tilt to move, strong auto-level. Top speed 15 to 20 m/s. High-pitched whine that enemies can hear and shoot at.
- Ground rover in the Siege style: tiny wheeled drone with a jump, low camera height, fits through vents and under furniture.
- Uses: scouting, marking enemies, carrying a small charge.
- Limited battery or signal range, shown as static building toward the edge.
- The operator's body stays behind and is vulnerable.

## Drone camera feed

- Render the drone's camera full screen or to a render target shown on a tablet or monitor mesh.
- Feed look: wide FOV with lens distortion, lower resolution, slight noise, scanlines, compression blockiness when signal is weak, an overlay with heading, altitude, battery and a recording dot.
- Thermal or night vision modes: grayscale or green image with characters brightened through an emissive override.
- Marked enemies appear to the team as outlines or map pings.

## Audio

- Helicopter: layered loops for blade chop, turbine whine, gearbox and tail rotor buzz. The chop rate follows rotor speed. Under load the chop deepens.
- Distance changes it strongly: far away only a low thump carries. Use distance sample sets and delay as in battlefield-audio.
- Flyovers have a pitch drop as they pass (Doppler). Compute it from relative velocity.
- Inside: loud, muffled, with radio voices filtered.
- Drones: thin electric whine with pitch following throttle.

## Cameras

- Chase camera with spring lag so tilt is visible, pulling back with speed.
- Cockpit view with instrument panel, frame and limited look.
- Door gunner view attached to the gun with body sway from the helicopter's motion.
- Shake rising with rotor load and damage.

## Review checklist

- Does the rotor read as a blurred spinning disc, not a solid plate or slow blades?
- Does the helicopter tilt to move and feel heavy?
- Is there dust, grass movement or spray under it near the ground?
- Can an average player fly it with assists on?
- Does it sound different near, far and inside?
- Does the drone feed look like a camera feed rather than the normal game view?