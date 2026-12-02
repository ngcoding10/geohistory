---
name: "realistic-nature-rendering"
description: "Overview for a whole outdoor nature scene in a Three.js game: one shared wind system driving grass, trees, water and particles, and how they fit together. Use when setting up nature across a scene or when wind is out of sync. For one element in depth, use realistic-grass, realistic-trees-and-foliage or realistic-water instead."
---

# Realistic nature rendering

This is the overview. It owns two things only: the shared wind system and how the parts of an outdoor scene fit together. How to build each part lives in its own skill, and this file does not repeat it. When the task is only grass, only trees or only water, load `realistic-grass`, `realistic-trees-and-foliage` or `realistic-water` instead of this skill, not as well as it. Apply the renderer setup from photoreal-materials-and-pipeline first. Nature without HDRI light, tone mapping and fog will not look real however good the shaders are.

## One wind system for everything

Create a single wind object and share its uniforms with grass, trees, cloth, flags, water ripples and particles. Separate wind code per object makes them move out of sync and reads as fake.

```js
const wind = {
  uTime: { value: 0 },
  uWindDir: { value: new THREE.Vector2(1, 0.3).normalize() },
  uWindStrength: { value: 0.6 },
  uGustTex: { value: noiseTexture } // tiling noise, RepeatWrapping
};
```

Wind has three layers. Use all three.

1. Main sway: slow, large bend of the whole plant in the wind direction.
2. Gusts: a noise texture sampled in world XZ and scrolled along the wind direction, so visible waves travel across fields and tree lines.
3. Flutter: fast, small motion on leaf and blade tips only.

Weight motion by height above the root. Roots and trunks at ground level never move.

How a consumer reads the shared uniforms, shown for a grass blade where `h` is 0 at the root and 1 at the tip. Trees, cloth and particles sample the same gust texture with the same direction and time:

```glsl
vec3 wp = (modelMatrix * instanceMatrix * vec4(position, 1.0)).xyz;
float h = uv.y;
float gust = texture2D(uGustTex, wp.xz * 0.02 - uWindDir * uTime * 0.05).r;
float sway = sin(uTime * 1.5 + aPhase) * 0.1;
float flutter = sin(uTime * 9.0 + aPhase * 7.0) * 0.02;
float bend = (gust * uWindStrength + sway + flutter) * h * h;
wp.xz += uWindDir * bend;
wp.y -= bend * bend * 0.5; // keep blade length roughly constant
```

Tree wind uses the same uniforms: the trunk bends by height squared, branches sway with a phase stored in vertex color, and leaves flutter at the edges.

## The parts, and which skill builds each

- Grass: `realistic-grass`. Feed it the shared wind uniforms and the player position for interaction.
- Trees, bushes and undergrowth: `realistic-trees-and-foliage`. Trunk, branch and leaf motion all read the shared wind uniforms.
- Lakes, oceans, rivers and puddles: `realistic-water`. Ripple scroll direction follows the shared wind direction.
- Terrain under all of it: `game-3d-terrain-and-ground`. Tint the ground to the average grass color so the far field blends.
- Sky, fog and weather: `weather-sky-and-atmosphere`.

Build in this order: renderer setup, terrain, sky and fog, trees, grass, water, then drifting particles.

## Atmosphere ties it together

- Fog color must match the sky at the horizon. Distance haze is what makes outdoor scale believable.
- Add drifting particles driven by the shared wind: pollen, dust, leaves, mist over water.
- Cloud shadows: scroll a soft noise texture across the sun light as a cookie or multiply it in the ground and grass shaders.

## Review checklist

- Do grass, trees and cloth all react to the same gust at the same moment?
- Is there variation in height, color and species, in patches rather than uniform noise?
- Does foliage have translucency and soft normals?
- Does water have Fresnel, depth color and shoreline foam?
- Is the far field blended with fog and matching ground color?
- Is everything instanced, and what is the frame time on a phone?