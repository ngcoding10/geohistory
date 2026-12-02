---
name: "realistic-weapons-and-aircraft"
description: "Realistic game weapons and aircraft in Three.js: sourcing models, worn metal and polymer materials, first-person viewmodel rendering, recoil and sway, muzzle flash and impacts, plane materials, moving parts and flight physics. Use when adding or improving guns, melee weapons or planes in a game."
---

# Realistic weapons and aircraft

This skill covers game art and game feel only. Apply the renderer setup from photoreal-materials-and-pipeline first.

## Models: source or author, never primitives

A weapon or plane built from boxes and cylinders in code will not look realistic. Say so plainly and choose one of these.

- Source a glTF model from Sketchfab, Fab or Poly Haven. Check the license and credit CC-BY authors in the game.
- Author it in Blender from reference photos and real dimensions, then export GLB.
- Fictional designs avoid trademark issues with real manufacturers and still look real if the materials are right.

Budgets for browser games:

- First-person weapon: 15,000 to 40,000 triangles, 2K textures. It fills a quarter of the screen, so it deserves the budget.
- Third-person or dropped weapon: 2,000 to 5,000 triangles, 512 to 1K textures.
- Player aircraft: 20,000 to 50,000 triangles. Distant aircraft: 1,000 to 3,000.

Work in meters at real scale. A rifle is about 0.9 m long. A small fighter is about 15 m long.

## Weapon materials

- Steel parts: metalness 1, roughness 0.35 to 0.6 with a scratch and smudge roughness map.
- Polymer grips and stocks: metalness 0, roughness 0.5 to 0.7, fine grain normal map.
- Anodized aluminum: metal, slightly rough, with silver wear on edges.
- Wood furniture: oiled wood with clearcoat, dents in the normal map.
- Wear tells the story: bright edges on corners, rubbed areas where hands go, dust in recesses, oil sheen near moving parts.
- Blades: polished metal with roughness 0.15 to 0.3, a visible edge bevel, fine directional scratches.
- Optics: lens with a tinted reflective coating. Scopes use a second camera render or a simple zoomed FOV with a mask.

## First-person viewmodel

- Render the weapon and arms in a separate pass with its own camera, after clearing depth. This stops the gun clipping into walls and lets it use its own field of view (50 to 60 degrees) while the world uses 75 to 90.
- Light the viewmodel with the same environment map and sun as the world, or it will look pasted on.
- Near plane about 0.01.

## Weapon feel

Drive everything with damped springs, not linear tweens.

- Sway: the weapon lags slightly behind camera rotation and catches up.
- Bob: tied to footstep timing and speed, small figure-eight motion. Reduce it while aiming.
- Recoil: each shot kicks the weapon back and up with a small random sideways twist, then a spring returns it. Add a smaller camera kick that partly recovers.
- Aim down sights: interpolate the weapon to the sight-aligned pose over 0.15 to 0.25 s and narrow the FOV.
- Reload, draw and inspect: author as animation clips in Blender and play them through an AnimationMixer. Fire events at clip times for magazine sounds.
- Idle: slow breathing motion so the weapon is never frozen.

## Firing effects

- Muzzle flash: a bright additive sprite shown for 1 to 2 frames with random rotation and scale, plus a point light flash lasting about 50 ms, plus a thin smoke puff.
- Shell casings: instanced meshes ejected with spin, bouncing once or twice, removed after a few seconds.
- Tracers: stretched emissive streaks on some shots, not all.
- Impacts depend on the surface: dust and chips on concrete, sparks on metal, splinters on wood, splashes on water. Add a decal at the hit point and cap the decal count.
- Sound is half the realism: layered shot, mechanical click, distant tail and casing tinkle.
- Small camera shake and brief bloom spike on each shot.

## Aircraft materials

- Painted metal skin: MeshPhysicalMaterial, paint color with `clearcoat` 0.5 to 1 for gloss finishes, matte roughness 0.6 to 0.8 for military paint.
- Panel lines and rivets live in the normal and AO maps. Without them a plane looks like a toy.
- Weathering follows airflow: exhaust soot streaks behind engines, oil streaks trailing from hinges, chipped paint on leading edges, sun-faded upper surfaces.
- Canopy: thin glass with `transmission` near 1, low roughness and strong reflections. Model the frame and a detailed cockpit if the camera can see in.
- Bare metal aircraft need a good environment map more than anything else.

## Aircraft moving parts and effects

- Rig control surfaces as separate nodes and rotate them from input: ailerons opposite each other for roll, elevator for pitch, rudder for yaw, flaps and landing gear on toggles.
- Propeller: spin the mesh at low speed, then swap to a translucent blurred disc at high speed.
- Jets: emissive exhaust glow, an additive afterburner cone that scales with throttle, heat haze as a distortion pass if affordable.
- Wingtip vapor trails in hard turns, contrails at altitude, dust kicked up near the ground.

## Flight physics

A simple force model feels far better than moving the plane along its nose. Each frame sum four forces: thrust along the nose, gravity down, lift perpendicular to the airflow, drag against it.

Lift force: L = 0.5 × ρ × v² × S × C_L

- L is the lift force in newtons.
- ρ (rho) is air density, about 1.225 kg/m³ at sea level.
- v is airspeed in m/s.
- S is wing area in m².
- C_L is the lift coefficient, which rises with angle of attack (the angle between the wing and the oncoming air) up to about 15 degrees, then drops sharply. That drop is a stall.

Drag uses the same form with a drag coefficient C_D in place of C_L, and C_D grows with angle of attack.

- Turns come from banking: rolling tilts the lift vector sideways. Do not yaw the plane like a car.
- Scale control authority with airspeed so controls feel soft when slow.
- Use a fixed physics timestep and interpolate rendering.

## Flight camera

- Chase camera follows with spring lag in position and rotation, so the plane visibly banks and pitches within the frame.
- Widen FOV slightly with speed and add fine shake at high speed and during stalls.
- Cockpit view: add small head lag opposite to acceleration.

## Review checklist

- Is the model sourced or authored at real scale with a clear license?
- Do materials show wear, roughness variation and panel or part detail?
- Is the viewmodel in its own pass and lit by the world?
- Are sway, bob and recoil spring-driven?
- Do control surfaces move and does the plane turn by banking?
- Do effects and audio fire on every shot and impact without dropping frames?