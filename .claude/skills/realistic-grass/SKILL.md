---
name: "realistic-grass"
description: "Deep guide to realistic 3D grass in Three.js, part by part: blade geometry, clumped placement, density masks, chunk LOD, color, blade shading and translucency, wind, player interaction, ground blending and performance. Use when building or improving grass fields in a 3D game."
---

# Realistic grass

This is the detailed version of the grass section in realistic-nature-rendering. Use the shared wind uniforms defined there and the terrain from game-3d-terrain-and-ground. Build grass in the order below. Each part fixes one specific way grass looks fake.

## 1. The blade

- Geometry only. No alpha-tested textures for near grass. A blade is a tapered strip ending in a single tip vertex.
- Segments: 5 for near blades, 3 for mid, 1 (a single triangle) for far.
- Real size: 20 to 60 cm tall. Real width is about 1 cm, but use 2.5 to 4 cm or the blades shimmer and vanish.
- Shape the bend in the vertex shader with a quadratic curve so each blade arcs forward. Flat straight blades look like spikes.
- UV: `uv.y` runs 0 at root to 1 at tip, `uv.x` runs 0 to 1 across the width. Everything else keys off these.

```glsl
// h = uv.y, lean and facing are per-instance
float curve = h * h * aLean;
vec3 p = vec3((uv.x - 0.5) * aWidth * (1.0 - h), h * aHeight, curve * aHeight);
```

## 2. Placement

Random uniform scatter is the main reason fields look artificial.

- Divide the ground into a grid of small cells. Place blades by hashing the cell coordinates, so placement is deterministic and chunks can be rebuilt at any time.
- Jitter each blade inside its cell.
- Group blades into clumps: scatter clump centers (a Voronoi pattern), and let every blade inherit some height, color and facing from its nearest clump center, then add its own small random offset. Blades in a clump lean outward from the center.
- Sample terrain height and normal for each blade. Tilt the root to the ground normal a little.

## 3. Density mask

- No grass on paths, roads, rock, steep slopes (over about 35 degrees), under water or inside buildings.
- Use the terrain splat map or a painted mask texture. Thin the density near mask edges and shorten blades there, so grass fades into dirt instead of ending in a line.
- Add worn patches and shorter grass where characters walk often.

## 4. Variety

- Vary height by a low-frequency noise so there are taller and shorter areas, plus per-blade variation of about 30%.
- Mix in 5 to 10% other plants: tall seed stalks, broad-leaf weeds, small flowers, dry dead blades. These can be extra instanced meshes placed by the same system.
- One blade type at one height reads as a mowed lawn or as carpet.

## 5. Color

- Root to tip gradient: dark, slightly desaturated green at the root to lighter yellow-green at the tip.
- Patch color from low-frequency world-space noise: lush, dry and yellowed areas several meters across.
- Per-blade tint variation of about 10%.
- Keep saturation down. Real grass is far less saturated than a default green. Pick colors from a photo.

## 6. Shading

- Normals: blend each blade's normal strongly toward the terrain normal (60 to 80%). The field then shades as one soft surface instead of noisy slivers.
- Rounded blade: tilt the normal left and right across `uv.x` so a flat strip catches light like a curved blade.
- Fake ambient occlusion: multiply color by a factor rising from about 0.4 at the root to 1 at the tip. Dense areas get darker roots.
- Translucency: when the view direction points toward the sun, add a warm bright term scaled by `uv.y`. Backlit grass glowing at the tips is the single biggest realism cue.
- Specular: low and broad, with roughness around 0.6. A slight sheen on gust waves reads as wind.
- Receive shadows always. Cast shadows only from blades near the camera, or not at all, and rely on the root darkening.

```glsl
float back = pow(max(dot(viewDir, -sunDir), 0.0), 4.0);
color += translucentColor * back * h * 0.6;
color *= mix(0.4, 1.0, h);
```

## 7. Edge-on blades

A flat blade seen edge-on disappears. Rotate each blade a little around its vertical axis toward the camera, or widen it in view space when it is nearly edge-on. Keep the effect subtle so blades do not visibly spin.

## 8. Wind

Use the three layers from realistic-nature-rendering: slow sway, traveling gusts from a scrolling noise texture in world space, and tip flutter. Additional grass rules:

- Bend with `h * h` weighting so the root stays planted.
- Pull the tip down as it bends so blade length stays constant.
- Tilt the normal with the bend, so gust waves show as moving bands of light. This is what makes wind visible from a distance.
- Each clump shares a phase so nearby blades move together.

## 9. Interaction

- Simple: pass up to 8 character positions as uniforms and push blades away within about 0.8 m, scaled by `h`, with extra downward flattening.
- Better: render character footprints into a small top-down render target that follows the camera, fade it over a few seconds, and sample it in the grass vertex shader. This leaves trails and handles many characters, vehicles and explosions.
- Explosions and helicopter downwash add a radial push on the same texture.

## 10. Distance and ground blend

- Chunks: tile grass in square chunks (for example 16 m) around the camera. Three rings: near with full blades, mid with fewer segments and half density, far with a quarter density and single-triangle blades.
- As density drops, widen the remaining blades so coverage stays the same and the field does not thin out.
- Fade the outermost ring by shrinking blade height to zero. Do not pop.
- Beyond grass range, the terrain texture carries on. Tint the terrain to the average grass color and patch noise, using the same noise function, so there is no visible border.

## 11. Performance

- One draw call per chunk and LOD using InstancedMesh or InstancedBufferGeometry.
- Set each chunk's bounding box by hand, including blade height and wind range, or frustum culling will remove visible chunks.
- Budgets: 100,000 to 200,000 blades in view on a desktop GPU, 30,000 to 60,000 on a phone. Expose density as a quality setting.
- All motion in the vertex shader. Never update instance matrices per frame on the CPU.
- Overdraw is low with geometry blades, so vertex count is the cost. Cut segments before cutting blade count.

## Review checklist

- Look toward the sun. Do the tips glow?
- Look from standing height across the field. Can gust waves be seen moving?
- Are there clumps, patches and other plants, or is it uniform?
- Is the transition to bare ground and to the far terrain invisible?
- Do blades vanish edge-on or shimmer at distance?
- Walk through it. Does it part and recover?
- What is the frame time with grass on and off?