---
name: "rain-and-night-missions"
description: "Rain and night-mission atmosphere for Three.js games: camera-wrapped rain streaks lit by lamps, puddle ripples, wet surfaces, splashes, drips, overcast night lighting, practical lights, lightning and thunder, rain audio and gameplay effects. Use when adding rain, storms or a dark rainy mission to a 3D game."
---

# Rain and night missions

Detailed version of the rain section in weather-sky-and-atmosphere. The streaks, lamp lighting on rain, puddle ripples, night settings and lightning below were run in a test scene (brick building, concrete yard, one door lamp) and work in current Three.js.

## Order of importance

1. Wet surfaces. A dry-looking world with rain falling looks wrong at once.
2. Lights reflecting in the wet ground.
3. Rain visible in light beams.
4. Sound.
5. The drops themselves.

## One weather state

Keep targets per mode and ease a live state toward them every frame, so everything changes together.

```js
const MODES = { rain: { rain: 1, wet: 1, fog: [0.011, 0.015, 0.023], fogD: 0.03, exposure: 0.6, sun: 0, hemi: 1.3, env: 0.004 } };
live[key] += (target[key] - live[key]) * (1 - Math.exp(-dt * 1.2));
```

## Night lighting

- Overcast night has no visible sky. Hide the sky and set the background to the fog color. Fog near black with a blue tint, density about 0.03.
- Turn the sun off. Keep a dim cool hemisphere light so shapes stay readable. Night in games is dark blue, never black.
- Raise exposure a little to compensate, so lamp-lit areas look bright and warm.
- Drop environment map intensity to nearly zero. In the test, a sunset environment at 4% still put a bright orange sun reflection in puddles, because the sun in an HDR environment is thousands of times brighter than the sky. Use a night environment or turn it off.
- Practical lights carry the scene: door lamps, windows, street lights, vehicle headlights, flashlights. Warm lamps against the cold blue night.
- Pools of light with darkness between them create routes, hiding places and tension.
- A weapon flashlight or night vision gives the player agency in the dark.

## Rain streaks

Draw rain only near the camera, in a box that wraps.

- 3,000 to 8,000 line segments (or thin instanced quads). Each drop has a random seed position in a unit cube.
- Box about 26 by 16 by 26 m. Position is seed times box plus velocity times time, then wrapped around the camera with `mod`. No CPU updates.
- Velocity about 9 to 12 m/s downward, varied per drop, slanted by the shared wind.
- Streak length is speed times exposure time: 0.3 m looked right. At 0.42 m the rain read as white needles.
- Additive blending, depth test on, depth write off, fade with fog and very close to the camera.

```glsl
vec3 vel = vec3(1.6, -9.5 - position.x * 2.5, 0.7);
vec3 p = position * B + vel * uTime;
p = mod(p - cameraPosition + 0.5 * B, B) - 0.5 * B + cameraPosition;
p += normalize(vel) * aEnd * 0.3;   // aEnd is 0 for the head vertex and 1 for the tail
```

- Rain intensity: hide drops whose seed is above the current intensity, so light rain is the same system with fewer drops.
- Keep rain out of interiors: discard drops inside building volumes, or test against a top-down height map of roofs.

## Rain lit by lamps

This is the effect that sells night rain. Drops are nearly invisible in the dark (base alpha about 0.07 with a dim blue color) and flare brightly inside light cones.

- For each streak vertex compute a glow from distance and angle to nearby lamps, add lamp color times glow to the streak color, and raise its alpha.
- Do the same for headlights and flashlights.
- During lightning, briefly brighten all streaks.

## Wet surfaces and puddles

- Global wetness darkens porous albedo toward about half and lowers roughness.
- Puddles: a world-space noise mask. Inside it roughness drops to about 0.03 and the normal map flattens to the geometry normal. Keep coverage well under half the ground. In the test a threshold that was too generous turned the whole yard into a mirror.
- A darker damp ring around each puddle.
- Vertical damp streaks on walls under ledges.
- Lamps then produce long bright highlights on the ground. Place puddles between the player and lights on purpose.
- True reflections of buildings need planar or screen-space reflections. Light highlights alone already do most of the work.

## Puddle ripples

Perturb the puddle normal with expanding rings, one drop per grid cell, two grid scales layered.

```glsl
vec2 ripple(vec2 p, float t) {
  vec2 cell = floor(p), f = fract(p) - 0.5;
  float r = fract(sin(dot(cell, vec2(12.9898, 78.233))) * 43758.5453);
  float ph = fract(t * 1.4 + r * 7.0);
  vec2 d = f - (vec2(fract(r * 13.1), fract(r * 27.7)) - 0.5) * 0.5; float dist = length(d);
  float ring = sin((dist - ph * 0.45) * 45.0) * smoothstep(0.06, 0.0, abs(dist - ph * 0.45)) * (1.0 - ph);
  return normalize(d + 1e-5) * ring;
}
```

In a material patched with `onBeforeCompile`, the normal is in view space, so convert the world-space offset first: `normal += (viewMatrix * vec4(rp.x, 0.0, rp.y, 0.0)).xyz * strength * wet * uRain`.

## Splashes, drips and runoff

- Small splash sprites or crown flipbooks on hard ground near the camera, a few hundred, short-lived.
- A fine mist layer hugging the ground in heavy rain.
- Drip lines from roof edges, sills and gutters: heavier, slower drops at fixed places, with a splash below each.
- Water pouring from downpipes and running along kerbs as a scrolling normal strip.
- Drops and streaks on glass: scrolling droplet normal map on windows.
- Rain on the camera lens only when looking up, and subtle.

## Lightning and thunder

- Every 10 to 20 s: a double flicker. Full brightness for about 70 ms, a gap, a second weaker flash, then a short fade.
- Implement as a spike on the hemisphere light and fog or background color, cool white-blue. For hero strikes add a directional light with shadows for a few frames.
- Thunder follows after distance divided by 343 m/s: a sharp crack if close, a long low rumble if far.
- Flashes reveal silhouettes. Use them to show enemies or a landmark for an instant.

## Audio

Sound from battlefield-audio and game-audio.

- Layered recorded rain beds: general hiss, patter on the nearest surface type (concrete, metal roof, leaves, water).
- Indoors: muffled rain on the roof and windows, drips, a low-pass on the outdoor bed.
- Wet footsteps and splashes when crossing puddles.
- Gunshots in rain have shorter, duller tails.

## Gameplay effects

- Rain masks sound: shorten AI hearing range for footsteps.
- Darkness and rain shorten AI sight range. Lit areas expose the player.
- Shooting out lamps creates darkness to move through.
- Muzzle flashes light the rain and reveal the shooter's position.
- Keep the player's path readable with practical lights and lightning.

## Performance

- Rain is one draw call with all motion in the vertex shader.
- Halve the drop count on phones.
- Shadow-casting lamps are the real cost at night. Allow one or two near the player and fake the rest.

## Review checklist

- Is every outdoor surface dark and shiny?
- Do lamps streak across the wet ground?
- Does rain appear mainly inside light cones?
- Do puddles show rings?
- Is the night dark blue with warm lights, not black or gray?
- Is it dry indoors, with the sound changing at the door?
- Does lightning come with delayed thunder?