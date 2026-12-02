---
name: "dusty-weathered-surfaces"
description: "Make 3D scenes in Three.js look rustic, dusty, aged and lived-in: dust layers on surfaces, sun fading, rust, peeling paint, grime, dry dirt, airborne dust motes and haze, with a world-space shader layer over existing materials. Use when a scene looks too clean or new and should feel old, dry, abandoned or worn."
---

# Dusty and weathered surfaces

Adds age and dust on top of the base materials from photoreal-materials-and-pipeline. The dust layer, haze and lamp-lit motes below were run in a test scene (brick building on a concrete yard) and work in current Three.js. Rust, peeling paint and the rest are written from knowledge.

## One weathering layer over every material

Do not author a dusty version of each texture. Add a shared shader layer to existing MeshStandardMaterials with `onBeforeCompile`, driven by world position and a few global uniforms (`uDust`, `uWet`). Then the whole scene can go from clean to dusty with one value, and dust lines up across different objects.

```js
mat.onBeforeCompile = (sh) => {
  sh.uniforms.uNoise = uNoise; sh.uniforms.uDust = uDust;
  sh.vertexShader = 'varying vec3 vWp;\n' + sh.vertexShader.replace('#include <begin_vertex>',
    '#include <begin_vertex>\n vWp = (modelMatrix * vec4(transformed, 1.0)).xyz;');
  sh.fragmentShader = 'varying vec3 vWp; uniform sampler2D uNoise; uniform float uDust;\n' + sh.fragmentShader
    .replace('#include <map_fragment>', '#include <map_fragment>\n' + DUST_COLOR_CODE)
    .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = mix(roughnessFactor, 1.0, dustAmt);')
    .replace('#include <normal_fragment_maps>', 'vec3 geoN = normal;\n#include <normal_fragment_maps>\n normal = normalize(mix(normal, geoN, dustAmt * 0.6));');
};
```

Declare `dustAmt` in the color hook, since it runs first. The three hooks change color, roughness and normal, which is what dust does physically.

## What dust does to a surface

- Color moves toward a light warm tan. In linear color about (0.30, 0.235, 0.155), varied by noise.
- Roughness goes to 1. Dust kills all shine. A dusty scene has almost no specular highlights.
- Normal detail flattens. Dust fills pits and mortar lines, so blend the normal back toward the geometry normal.
- Never a uniform coat. Use two noise scales to make patches and thin areas.

## Where dust collects

- Upward-facing surfaces: scale by the world normal's Y. Sills, ledges, tops of crates and vehicles get the most.
- Against walls and in corners: drifts 0.5 to 2 m out from wall bases. Use distance to the building footprint or a baked mask.
- Low on walls: kicked-up dust fades out by about 2.5 m height.
- Sheltered spots stay dusty. Paths where people walk and things they touch are cleaner. Wiped streaks and footprints in dust are strong storytelling.
- Glass: a dusty film raises roughness so reflections go milky, with cleaner wiper or hand marks.

## Sun fading

Old outdoor surfaces lose saturation. Blend the albedo toward its own gray value with a slight warm tint, about 25%. In the test, 40% turned brick into flat beige, so keep it modest and let the dust layer do the rest.

## Other signs of age

- Rust: on metal, a mask from noise plus edges and places water sits. Inside the mask set metalness to 0, roughness to 0.9, color to dark orange-brown. Add orange streaks running down from bolts, pipes and railings onto the wall below.
- Peeling paint: a hard-edged noise mask reveals the material underneath. The paint edge gets a small normal step so it reads as a layer.
- Grime: dark gradient rising from the ground, stains under ledges and the roofline, vertical water streaks from sills.
- Cracks and chips: decals on walls and broken corners on geometry.
- Bleached wood: gray, rough, with raised grain and split ends.
- Dry dirt ground: cracked mud pattern, scattered stones, tire tracks and footprints as decals.
- Sagging and crooked geometry: nothing old is perfectly straight. Tilt posts, shutters and signs by a few degrees.

## Dust in the air

Surfaces alone do not read as dusty. The air must carry it.

- Fog: warm tan-brown, denser than a clear day (density 0.03 worked in the test against 0.016 for clear dusk). Match the fog color to the dusty horizon.
- Motes: one or two thousand points in a box that wraps around the camera, drifting slowly with the shared wind and a little sine wobble. Additive blending.
- Motes should be nearly invisible in open air and bright only where a light catches them. Compute a glow term per point from distance and angle to each lamp or sun shaft. This is what makes light beams visible and was the most convincing part of the test.
- Kicked-up dust: puffs from footsteps, bullet impacts, vehicles and doors. See explosions-smoke-and-fire for particles.
- Wind gusts carry low streaks of dust along the ground.

```glsl
float lampGlow(vec3 p) {  // 0 in darkness, high inside the lamp's cone near the lamp
  vec3 d = p - uLamp; float dist = length(d);
  return smoothstep(0.25, 0.75, dot(d / max(dist, 1e-3), uLampDir)) / (1.0 + dist * dist * 0.35);
}
```

## Lighting for a rustic look

- Warm low sun, long shadows, hazy sky. Dust scatters light, so shadows are slightly lifted and soft.
- Light shafts through windows and gaps, made visible by the motes.
- Muted palette: tans, ochres, rust orange, faded greens and blues. One or two colors that stay saturated draw the eye.
- Grade slightly warm and low contrast, as in cinematic-lighting-and-grading.

## Rustic set dressing

Materials need matching props, from interiors-props-and-clutter: weathered timber, corrugated metal sheets, oil drums, sacks, rope, hand tools, clay pots, broken furniture, dry weeds along walls, tumbled rubble.

## Dust and water

Dust and wetness are opposites. When it rains, fade dust out and turn it to mud where it was thick (see mud-and-splashes). Never show dry dust on a wet surface.

## Review checklist

- Is dust patchy, heavier on top faces, in corners and at wall bases?
- Did shine disappear where dust lies?
- Are colors faded but still distinct from each other?
- Is there rust, peeling or staining where water would run?
- Does the air have haze, and do light sources show beams of motes?
- Are there clean marks where people walk and touch?
- Can one uniform move the whole scene between clean and dusty?