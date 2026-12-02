---
name: "weather-sky-and-atmosphere"
description: "Sky, time of day and general weather for Three.js games: sun and sky models, clouds, fog and haze, light shafts, snow, dust storms and a single weather state. Use when a scene needs a believable sky, daylight mood or changing weather. For rain, storms, lightning, wet ground or night scenes, use rain-and-night-missions instead."
---

# Weather, sky and atmosphere

Atmosphere is the cheapest large gain in realism. A plain scene with good haze, a real sky and matching light looks better than a detailed scene under a flat blue background. Works with photoreal-materials-and-pipeline and the shared wind in realistic-nature-rendering. The rain section here is a short summary; for any real rain, storm or night work, load `rain-and-night-missions` instead of this skill.

## One weather state

Keep a single weather object and derive everything from it, so sky, light, fog, rain, wetness, wind and audio always agree.

```js
const weather = { timeOfDay: 17.5, cloudCover: 0.6, rain: 0.0, fog: 0.3, wind: 0.6, wetness: 0.0 };
```

Change weather by interpolating these values over 30 to 120 seconds. Wetness rises while it rains and dries slowly afterward.

## Sky

- HDRI sky: most realistic, fixed time of day. Use it for both background and `scene.environment`.
- Procedural sky: the `Sky` object from the Three.js examples gives a physically based gradient and sun for any time of day. Lower renderer exposure to about 0.5 with it. Regenerate the environment map from it through PMREMGenerator when the time changes, not every frame.
- The directional light must match the sky sun in direction and color.

## Time of day

- Noon: white light, short shadows, flat. Least cinematic.
- Golden hour (sun 5 to 15 degrees up): warm low light, long shadows, glowing backlit grass and leaves. The default choice for a good-looking level.
- Overcast: no sun shadows, soft bright sky light, low contrast, saturated greens.
- Night: never pure black. Blue-tinted moonlight at low intensity plus practical lights and stronger fog near lights.
- Sun color shifts from deep orange at the horizon to near white overhead. Sky fill light is the complement: bluer when the sun is warm.

## Fog and haze

- Fog color must match the sky color at the horizon in the view direction. A mismatch is visible instantly.
- Use exponential fog. Density around 0.005 to 0.015 for a clear day at human scale, higher for mist.
- Height fog: denser in valleys and over water. Add it in a custom shader chunk by scaling density with world height.
- Tint fog toward the sun color when looking toward the sun.
- Any custom ShaderMaterial must apply the same fog formula itself.

## Clouds

- Cheapest: clouds in the HDRI.
- Moving: one or two large dome or plane layers with scrolling noise textures, lit brighter toward the sun and with darker bases.
- Cloud shadows: scroll a soft noise mask over the sun contribution of terrain and grass. Moving patches of light across a field add a lot of life.

## Light shafts

- Screen-space god rays as a post effect when the sun is in view.
- Fake shafts through windows and trees with additive cone or plane meshes using a soft gradient and dust noise, fading by view angle.
- Add drifting dust particles inside shafts.

## Rain and wet surfaces

This skill only owns the `rain` and `wetness` values in the weather state. Rain streaks, splashes, puddles, wet materials, lightning and rain audio are built with `rain-and-night-missions`, which reads those two values.

## Snow, dust and storms

- Snow: slow drifting flakes with sideways noise, white buildup on upward-facing surfaces by blending toward snow where the world normal points up, footprints as decals.
- Dust and sand: horizontal particle streaks, strong warm fog, reduced visibility.
- Lightning: a bright directional flash for 2 or 3 frames with a quick double flicker, a visible bolt sprite far away, thunder delayed by distance at 343 m/s.
- Strong weather raises the shared wind strength, so grass, trees and cloth respond.

## Gameplay ties

- Fog and rain shorten AI sight range and footstep hearing range.
- Wet floors change footstep sounds.
- Keep the player's view readable. Atmosphere should hide the far distance, not the fight.

## Review checklist

- Does the horizon blend into the sky with no visible line?
- Do sun direction, shadow direction and sky agree?
- When it rains, do surfaces get dark and shiny?
- Is rain absent indoors?
- Do wind, clouds and rain all move the same way?
- Is the level lit at a flattering time of day?