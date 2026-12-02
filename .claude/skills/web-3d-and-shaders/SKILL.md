---
name: "web-3d-and-shaders"
description: "WebGL, Three.js and GLSL shaders for websites: shader backgrounds, 3D hero scenes, glTF models, particles, scroll and mouse driven 3D, post-processing, performance and fallbacks. Use whenever a site needs 3D, a shader effect or a canvas background, or when a WebGL scene is black, slow or blurry."
---

# Web 3D and shaders

How to add real-time 3D and shader effects to a website without a build step, and without wrecking load time or phone battery.

## Decide whether WebGL is needed

WebGL is the most expensive way to make a page look good. Check the cheaper options first.

- Tilting cards, flipping panels, simple depth: CSS 3D transforms (`perspective`, `rotateX`, `translateZ`).
- A fixed cinematic visual that does not react to input: a compressed looping video or image sequence.
- Soft moving color: CSS gradients with blurred blobs.
- Use WebGL when the visual must react to the pointer or scroll in ways video cannot, when it needs thousands of moving elements, or when it needs a real 3D model the visitor can turn.

One strong WebGL moment per page is the right amount, normally the hero.

## Setup without a build step

Load Three.js as an ES module through an import map. Always use the newest three.js release. Look up the current version number before starting (npm or the three.js releases page) and pin that exact number in both import map lines, since addon paths and defaults change between releases. `LATEST_VERSION` below is a placeholder to replace, never ship it as written.

```html
<script type="importmap">
{ "imports": {
  "three": "https://cdn.jsdelivr.net/npm/three@LATEST_VERSION/build/three.module.js",
  "three/addons/": "https://cdn.jsdelivr.net/npm/three@LATEST_VERSION/examples/jsm/"
} }
</script>
<canvas id="gl" aria-hidden="true"></canvas>
<script type="module" src="scene.js"></script>
```

```css
#gl { position: fixed; inset: 0; width: 100%; height: 100%; z-index: -1; display: block; }
```

Base scene with the things people forget (pixel ratio cap, resize, pausing):

```js
import * as THREE from "three";

const canvas = document.querySelector("#gl");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
camera.position.set(0, 0, 5);

function resize() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", resize);
resize();

const clock = new THREE.Clock();
function frame() {
  const t = clock.getElapsedTime();
  // update things here
  renderer.render(scene, camera);
}

let visible = true;
new IntersectionObserver(([e]) => { visible = e.isIntersecting; toggle(); }).observe(canvas);
document.addEventListener("visibilitychange", toggle);
function toggle() {
  renderer.setAnimationLoop(visible && !document.hidden ? frame : null);
}
toggle();
```

## Shader background

A full-screen plane with a fragment shader is the highest value effect per line of code: flowing gradients, liquid, aurora, smoke.

```js
const uniforms = {
  uTime: { value: 0 },
  uResolution: { value: new THREE.Vector2(1, 1) },
  uMouse: { value: new THREE.Vector2(0.5, 0.5) },
};
const material = new THREE.ShaderMaterial({
  uniforms,
  vertexShader: `
    varying vec2 vUv;
    void main() { vUv = uv; gl_Position = vec4(position, 1.0); }
  `,
  fragmentShader: `
    uniform float uTime; uniform vec2 uResolution; uniform vec2 uMouse;
    varying vec2 vUv;
    float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p);
      vec2 u = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
                 mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
    }
    float fbm(vec2 p) {
      float v = 0.0, a = 0.5;
      for (int i = 0; i < 5; i++) { v += a * noise(p); p *= 2.0; a *= 0.5; }
      return v;
    }
    void main() {
      vec2 p = vUv;
      p.x *= uResolution.x / uResolution.y;
      vec2 q = vec2(fbm(p * 1.5 + uTime * 0.05), fbm(p * 1.5 + 5.2 - uTime * 0.04));
      float n = fbm(p * 2.0 + q * 1.5 + (uMouse - 0.5) * 0.3);
      vec3 a = vec3(0.05, 0.06, 0.12);
      vec3 b = vec3(0.25, 0.15, 0.55);
      vec3 c = vec3(0.95, 0.45, 0.35);
      vec3 col = mix(a, b, smoothstep(0.2, 0.7, n));
      col = mix(col, c, smoothstep(0.6, 0.95, n) * 0.6);
      col += (hash(gl_FragCoord.xy + uTime) - 0.5) * 0.03;
      gl_FragColor = vec4(col, 1.0);
    }
  `,
  depthTest: false,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
quad.frustumCulled = false;
scene.add(quad);
// in frame(): uniforms.uTime.value = t;
// in resize(): uniforms.uResolution.value.set(w, h);
```

The last color line adds per-pixel grain, which removes banding in dark gradients.

## Shader vocabulary

Most good-looking shaders are combinations of a few tools.

- `vUv`: position on the surface from 0 to 1. Correct for aspect ratio before drawing circles.
- `mix(a, b, t)`: blend. `smoothstep(lo, hi, x)`: soft threshold, the basis of every soft edge.
- `fract`, `floor`, `mod`: repetition and grids.
- `sin(x * freq + uTime)`: waves and pulsing.
- Noise: organic variation. `fbm` (several octaves of noise added together) gives clouds and terrain.
- Domain warping: feed noise into the coordinates of more noise (`fbm(p + fbm(p))`). This is where the liquid, marble look comes from.
- Signed distance functions: `length(p) - r` is a circle. Combine with `min`, `max` and `smoothstep` for shapes with perfect edges and glows (`0.01 / abs(d)`).
- Cosine palette: `a + b * cos(6.28318 * (c * t + d))` turns one number into a smooth color ramp.
- In vertex shaders, move `position` along `normal` by noise to get blobs and waves on real geometry.

Keep speeds low. Background motion should read as drifting, with time multipliers around 0.03 to 0.1.

## Models

- Format is glTF binary (`.glb`). Convert anything else in Blender.
- Budget for a hero model: under about 2 MB after compression, under about 100k triangles, textures at 1024 or 2048 at most.
- Compress geometry with Draco or Meshopt and textures with WebP or KTX2. The `gltf-transform` command line tool does all of it in one command.
- Load with `GLTFLoader` from `three/addons/loaders/GLTFLoader.js`. Draco files also need `DRACOLoader` with a decoder path.
- After loading, compute the bounding box, center the model and scale it to a known size so the camera always frames it.
- Lighting: an environment map does most of the work for realistic materials. Add one key directional light for shape. Set `renderer.toneMapping = THREE.ACESFilmicToneMapping` and keep the output color space sRGB.
- Show a poster image until the model has loaded, then fade the canvas in.

## Interaction

Never set values directly from input. Ease toward a target each frame so motion has weight.

```js
const target = { x: 0, y: 0 }, current = { x: 0, y: 0 };
window.addEventListener("pointermove", (e) => {
  target.x = (e.clientX / innerWidth) * 2 - 1;
  target.y = -((e.clientY / innerHeight) * 2 - 1);
});
// in frame():
current.x += (target.x - current.x) * 0.06;
current.y += (target.y - current.y) * 0.06;
mesh.rotation.y = current.x * 0.4;
mesh.rotation.x = -current.y * 0.25;
```

Scroll-driven: compute progress from 0 to 1 for a section, ease it the same way, then map it to camera position, rotation or a shader uniform. If the site already uses GSAP ScrollTrigger, let it drive a plain object and read that object in the render loop.

Keep rotation ranges small (under about 25 degrees) for parallax. Full orbit controls belong on product viewers, not hero backgrounds.

On touch devices there is no hover. Drive the same targets from scroll or a slow automatic drift.

## Particles

- Use `THREE.Points` with a `BufferGeometry`, never thousands of separate meshes.
- Animate in the vertex shader using a per-particle random attribute and `uTime`. Updating positions in JavaScript every frame stops scaling at around 10 to 20 thousand points.
- Budgets: roughly 20 to 50 thousand points on desktop, 5 to 10 thousand on phones.
- Soft round points: in the fragment shader, discard or fade by `length(gl_PointCoord - 0.5)`. Use additive blending with `depthWrite: false` for glow.
- For many identical meshes use `InstancedMesh`.

## Post-processing

`EffectComposer` with bloom, vignette or chromatic aberration can make a scene look finished, and each pass costs a full-screen render. Use at most one or two passes, keep bloom strength low with a high threshold so only bright parts glow, and turn passes off on phones. Vignette and grain are cheaper done in CSS on top of the canvas.

## Performance

- Cap pixel ratio at 2, and at 1.5 or 1 on phones for full-screen shaders. This is the biggest single win.
- Stop rendering when the canvas is offscreen or the tab is hidden (already in the base scene).
- For a static scene that only changes on input, render on demand instead of every frame.
- Fewer draw calls: merge static geometry, share materials, use instancing.
- Shadows are expensive. Bake them into a texture or fake them with a soft blob under the object.
- Lower `fbm` octaves and loop counts on mobile. Fragment shader cost is per pixel per frame.
- Dispose geometries, materials and textures when removing things, or memory grows.
- Target 60 fps on a mid-range phone. If it cannot hold, cut resolution first, effects second.
- Lazy load the 3D code after the main content has painted so it does not hurt first load.

## Fallbacks and accessibility

- All real content stays in HTML. The canvas is decoration and gets `aria-hidden="true"`.
- If WebGL context creation fails, show a static image or CSS gradient of the same look.
- With `prefers-reduced-motion`, render one still frame or freeze time.
- Text over a moving background needs a contrast guarantee: a dark scrim, or keep the shader palette within a narrow brightness range.
- Handle `webglcontextlost` by showing the fallback.

## Common failures

- Black screen: camera inside or facing away from the object, no lights with a lit material, shader compile error (read the console), or canvas has zero size.
- Model invisible: scale is off by 100x, or it is far from the origin. Fit to bounding box.
- Blurry: `setSize` never called after layout, or pixel ratio left at 1 on a high-density screen.
- Stretched: camera aspect not updated on resize.
- Washed out or too dark: color space mismatch. Color textures should be sRGB, data textures linear. Custom shaders write raw values, so pick colors by eye or add the color space conversion include.
- Works on desktop, crashes on phone: textures too large, too many points, or pixel ratio 3.
- Flickering surfaces: two faces at the same depth, or camera near plane too small relative to far plane.
- Scroll feels disconnected: values set directly instead of eased.

## WebGPU

Three.js also has a WebGPU renderer with its own shading language. Browser support is still uneven, so default to WebGL2 for public sites and only reach for WebGPU when a specific effect needs it and a WebGL fallback exists.