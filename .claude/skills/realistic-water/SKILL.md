---
name: "realistic-water"
description: "Deep guide to realistic water in Three.js games, part by part: Gerstner waves, ripple normals, Fresnel reflection, depth color, shoreline foam, sun glint, rivers, underwater view, splashes and buoyancy. Use when building or improving lakes, oceans, rivers or puddles."
---

# Realistic water

Detailed version of the water section in realistic-nature-rendering. The approach below was run in a test scene (lake with terrain, fog and sky) and the shader pieces compile and render in current Three.js.

## 1. Choose the type

- Lake or pond: small Gerstner waves (2 to 15 cm), strong reflection, clear shallows.
- Ocean: larger waves (0.3 to 2 m), foam on crests, horizon fading into fog.
- River: flow direction from a flow map or mesh UVs, foam around rocks.
- Puddles: not a water mesh. Lower roughness and darken albedo in a mask on the ground material.

## 2. Waves

Sum 4 Gerstner waves with different directions and wavelengths in the vertex shader. Accumulate the normal analytically in the same function.

```glsl
// d: unit direction, L: wavelength, a: amplitude, q: steepness 0..1
void gerstner(vec2 d, float L, float a, float q, vec2 xz, inout vec3 p, inout vec3 n) {
  float k = 6.2831853 / L, c = sqrt(9.8 / k), f = k * (dot(d, xz) - c * uTime);
  p.x += q * a * d.x * cos(f); p.z += q * a * d.y * cos(f); p.y += a * sin(f);
  n.x -= d.x * k * a * cos(f); n.z -= d.y * k * a * cos(f); n.y -= q * k * a * sin(f);
}
```

- Start `n` at (0, 1, 0), normalize after the last wave.
- Keep the sum of `q * k * a` under 1 or crests fold over.
- Align the biggest wave roughly with the shared wind direction.
- The mesh needs about one vertex per quarter of the shortest wavelength near the camera. Use a denser grid near the camera and a coarse one far out.

## 3. Ripple detail

Add two scrolling detail normals at different scales and directions on top of the wave normal. If no normal map is available, derive one from a tiling noise texture by finite differences. In testing, ripple strength above about 1.5 made the surface look like static. Keep it subtle and let the reflection do the work.

## 4. Reflection and Fresnel

```glsl
float fres = 0.02 + 0.98 * pow(1.0 - max(dot(N, V), 0.0), 5.0);
vec3 col = mix(bodyColor, reflection, fres);
```

- Reflection sources from cheapest to best: a sky color function, the scene environment map, a planar reflection render (the `Water` and `Reflector` examples).
- Clamp the reflected ray to point upward so waves never reflect the underside of the world.
- Sun glint: `pow(max(dot(R, sunDir), 0.0), 500 to 1000)` times a large value. With tone mapping this gives the sparkling path toward the sun.

## 5. Depth color and transparency

Water thickness drives color, transparency and foam. Two ways to get it:

- Terrain height texture: bake the terrain height into a HalfFloat texture and sample it in the water shader. `depth = waterY - groundY`. No extra render pass, works on phones. Tested and recommended for heightfield terrain.
- Depth texture: render the scene depth to a target and compare with the water fragment depth. Needed when arbitrary objects sit in the water.

Then: `body = mix(deepColor, shallowColor, exp(-depth * k))`, and fade alpha to 0 at zero depth so the shoreline is soft. Deep color is a dark blue-green, never bright blue.

## 6. Foam

- Shore foam where depth is under about 20 cm, broken up with noise and moved in and out with a slow sine so it laps.
- Crest foam on oceans where wave height or steepness is high.
- Foam around rocks and moving objects from the same depth test.
- Foam is bright and rough: no reflection on it.

## 7. Fog and tone mapping in custom shaders

A ShaderMaterial does not get scene fog or tone mapping for free. Apply the same fog formula as the scene and end the fragment shader with `#include <tonemapping_fragment>` and `#include <colorspace_fragment>` (older builds use `encodings_fragment`). Without this, water looks pasted on.

## 8. Rivers

- Scroll the detail normals along a flow direction stored in vertex color or a flow map. Blend two phases half a cycle apart to hide the reset.
- Faster flow in the middle, slower at the banks. White water where the slope is steep.

## 9. Underwater and interaction

- Camera under the surface: switch to dense blue-green fog, lower saturation, add a slight wobble distortion and muffled audio.
- Caustics: project a scrolling caustic texture on geometry below the water, fading with depth.
- Splashes and ring ripples where characters, bullets and debris enter.
- Buoyancy: evaluate the same Gerstner function on the CPU at the object's position and spring the object toward that height and tilt.
- Wading slows the player and changes footsteps to splashes.

## Review checklist

- Looking straight down, can the bed be seen? Looking across, does it mirror the sky?
- Is the shoreline soft with moving foam?
- Is there a sun glint path?
- Does the far water fade into fog like the terrain does?
- Do floating objects move with the same waves the eye sees?
- Is the surface calm enough to read as water rather than noise?