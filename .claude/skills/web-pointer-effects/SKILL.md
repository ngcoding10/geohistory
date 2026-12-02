---
name: "web-pointer-effects"
description: "Cursor and touch driven effects for websites - spotlight and glowing-border cards, 3D tilt with glare, magnetic buttons, custom cursor followers, hover image reveals, interactive dot-grid and particle backgrounds, drag-to-scroll with momentum, click bursts. Covers smoothing, performance and touch fallbacks. Use whenever a site should react to the mouse, or when a pointer effect lags, jitters, drains battery or breaks on phones."
---

# Web pointer effects

Pointer effects are what make a site feel responsive to the person using it rather than a video playing at them. They are also where most amateur sites go wrong: laggy custom cursors, cards that tilt like a cheap screensaver, buttons that run away. This skill holds tested recipes and the plumbing that keeps them smooth. Overall motion budget lives in `web-motion-and-scroll`; heavy WebGL backgrounds live in `web-3d-and-shaders`; text-specific effects in `web-kinetic-typography`.

## 1. Rules before any effect

- One signature pointer effect per page. A spotlight grid or a magnetic CTA or a custom cursor, not all three. Small hover states on every link are a separate, required thing.
- Effects respond within one frame. Any visible lag between hand and screen reads as broken, except for deliberate trailing (a cursor ring, a floating image), which should still catch up in about 200 ms.
- Nothing important lives behind hover. Touch users and keyboard users never see it.
- Never remove the native cursor. A decorative follower sits on top of it; replacing it costs precision and confuses people on slow devices.
- Gate everything on real mice and on motion preference:

```js
const finePointer = matchMedia('(hover: hover) and (pointer: fine)');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const enhance = () => finePointer.matches && !reducedMotion.matches;
```

```css
@media not ((hover: hover) and (pointer: fine)) { .cursor { display: none; } }
```

## 2. Plumbing that keeps it smooth

- Use pointer events (`pointermove`, `pointerenter`), not mouse or touch events. One model for every input.
- Read the pointer in the event, write styles in `requestAnimationFrame`, at most once per frame.
- Write CSS custom properties or `transform`/`translate`, never `top`, `left`, `width` or `margin`.
- Measure rectangles once on enter, resize and scroll, not on every move when there are many elements.
- When an element moves itself (magnetic button), subtract its own offset before measuring, or it chases itself into a feedback loop.
- Stop animation loops when they settle, when the element is off screen (`IntersectionObserver`) and when the tab is hidden. An idle page should use zero CPU.
- Smooth with a frame-rate independent damp, or trailing effects move twice as fast on 120 Hz screens:

```js
const damp = (current, target, smoothing, dt) =>
  current + (target - current) * (1 - Math.pow(1 - smoothing, dt / 16.667));
```

`smoothing` near 0.1 trails lazily, 0.2 follows closely, 0.4 is nearly instant. `dt` is milliseconds since the last frame, clamped to about 50 so a background tab does not cause a jump.

## 3. Recipes

All tested in current Chrome with a real mouse emulated, including the settle and cleanup behavior.

### Spotlight cards with glowing borders

The card under the pointer gets a soft fill glow; every card near the pointer lights up the part of its border closest to it, so the glow flows across the gaps between cards.

```css
.spot { position: relative; isolation: isolate; border-radius: 16px; background: var(--surface); }
.spot::before, .spot::after { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; transition: opacity 0.4s; }
.spot::before {                       /* fill, hovered card only */
  z-index: -1; opacity: 0;
  background: radial-gradient(320px circle at var(--mx) var(--my), oklch(72% 0.17 260 / 0.14), transparent 60%);
}
.spot:hover::before { opacity: 1; }
.spot::after {                        /* border, every card near the pointer */
  opacity: var(--glow, 0);
  padding: 1px;
  background: radial-gradient(260px circle at var(--mx) var(--my), oklch(80% 0.15 260 / 0.9), transparent 60%);
  mask: linear-gradient(#000 0 0) content-box exclude, linear-gradient(#000 0 0);
}
.spot-grid:hover { --glow: 1; }
```

```js
function spotlightGrid(grid) {
  const cards = [...grid.children];
  let rects = [], frame = 0, px = 0, py = 0;
  const measure = () => { rects = cards.map(c => c.getBoundingClientRect()); };
  grid.addEventListener('pointermove', (e) => {
    px = e.clientX; py = e.clientY;
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = 0;
      cards.forEach((c, i) => {
        c.style.setProperty('--mx', `${px - rects[i].left}px`);
        c.style.setProperty('--my', `${py - rects[i].top}px`);
      });
    });
  });
  grid.addEventListener('pointerenter', measure);
  addEventListener('resize', measure);
  addEventListener('scroll', measure, { passive: true });
}
```

The mask with `exclude` cuts out the middle of the `::after` layer, leaving a 1 px ring that is lit only where the gradient is. This works on dark designs; on light backgrounds use a darker or saturated glow and lower opacity. Nothing happens on touch, and the cards still look complete.

### 3D tilt with glare

```html
<div class="tilt"><span class="tilt__glare"></span>...</div>
```

```css
.tilt { position: relative; border-radius: 18px; transform-style: preserve-3d; will-change: transform; }
.tilt__glare {
  position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  background: radial-gradient(circle at var(--gx, 50%) var(--gy, 50%), rgb(255 255 255 / 0.18), transparent 55%);
  opacity: var(--go, 0); transition: opacity 0.3s;
}
```

```js
function tilt(el, { max = 10, perspective = 800 } = {}) {
  const glare = el.querySelector('.tilt__glare');
  let frame = 0, rx = 0, ry = 0;
  const apply = () => { frame = 0; el.style.transform = `perspective(${perspective}px) rotateX(${rx}deg) rotateY(${ry}deg)`; };
  el.addEventListener('pointerenter', () => { el.style.transition = 'transform 0.15s ease-out'; glare?.style.setProperty('--go', 1); });
  el.addEventListener('pointermove', (e) => {
    const r = el.getBoundingClientRect();
    const px = (e.clientX - r.left) / r.width, py = (e.clientY - r.top) / r.height;
    ry = (px - 0.5) * 2 * max;
    rx = -(py - 0.5) * 2 * max;
    glare?.style.setProperty('--gx', `${px * 100}%`);
    glare?.style.setProperty('--gy', `${py * 100}%`);
    if (!frame) frame = requestAnimationFrame(apply);
  });
  el.addEventListener('pointerleave', () => {
    rx = ry = 0;
    el.style.transition = 'transform 0.6s cubic-bezier(.16, 1, .3, 1)';
    glare?.style.setProperty('--go', 0);
    apply();
  });
}
```

Keep `max` between 4 and 10 degrees. Above that it looks like a toy. A short transition while moving hides the step between events; a long, soft one on leave lets the card settle. Use on one hero object or a few product cards, never on cards full of text.

### Magnetic button

```js
function magnetic(el, { strength = 0.35, radius = 60, smoothing = 0.2 } = {}) {
  let x = 0, y = 0, tx = 0, ty = 0, frame = 0, last = 0;
  const loop = (now) => {
    const dt = Math.min(now - (last || now), 50) || 16.667; last = now;
    x = damp(x, tx, smoothing, dt); y = damp(y, ty, smoothing, dt);
    el.style.translate = `${x.toFixed(2)}px ${y.toFixed(2)}px`;
    if (Math.abs(tx - x) > 0.05 || Math.abs(ty - y) > 0.05) frame = requestAnimationFrame(loop);
    else { x = tx; y = ty; el.style.translate = `${x}px ${y}px`; frame = 0; last = 0; }
  };
  addEventListener('pointermove', (e) => {
    const r = el.getBoundingClientRect();
    const cx = r.left - x + r.width / 2, cy = r.top - y + r.height / 2;   // remove our own offset
    const dx = e.clientX - cx, dy = e.clientY - cy;
    const near = Math.abs(dx) < r.width / 2 + radius && Math.abs(dy) < r.height / 2 + radius;
    tx = near ? dx * strength : 0;
    ty = near ? dy * strength : 0;
    if (!frame) frame = requestAnimationFrame(loop);
  }, { passive: true });
}
```

Using the `translate` property leaves `transform` free for hover scale or press feedback. For a richer version, move the button's label by an extra 30 to 50 percent of the button's offset so the text floats inside it. Strength above 0.5 makes the button hard to click; only use this on the primary call to action.

### Cursor follower that keeps the native cursor

```css
.cursor { position: fixed; left: 0; top: 0; pointer-events: none; z-index: 1000; border-radius: 50%; translate: -50% -50%; }
.cursor--dot { width: 6px; height: 6px; background: var(--fg); }
.cursor--ring { width: 34px; height: 34px; border: 1.5px solid var(--fg); mix-blend-mode: difference; transition: width 0.25s, height 0.25s, opacity 0.25s, background-color 0.25s; }
.cursor--ring.is-hover { width: 64px; height: 64px; background: var(--fg); }
.cursor.is-hidden { opacity: 0; }
@media (prefers-reduced-motion: reduce) { .cursor { display: none; } }
```

```js
function cursorFollower() {
  const dot = Object.assign(document.createElement('div'), { className: 'cursor cursor--dot is-hidden' });
  const ring = Object.assign(document.createElement('div'), { className: 'cursor cursor--ring is-hidden' });
  dot.setAttribute('aria-hidden', 'true'); ring.setAttribute('aria-hidden', 'true');
  document.body.append(dot, ring);
  let mx = 0, my = 0, rx = 0, ry = 0, last = 0, running = false;
  const loop = (now) => {
    const dt = Math.min(now - (last || now), 50) || 16.667; last = now;
    rx = damp(rx, mx, 0.18, dt); ry = damp(ry, my, 0.18, dt);
    ring.style.transform = `translate(${rx}px, ${ry}px)`;
    if (Math.abs(mx - rx) + Math.abs(my - ry) > 0.1) requestAnimationFrame(loop); else running = false;
  };
  addEventListener('pointermove', (e) => {
    if (e.pointerType !== 'mouse') return;
    mx = e.clientX; my = e.clientY;
    dot.style.transform = `translate(${mx}px, ${my}px)`;          // the dot never lags
    dot.classList.remove('is-hidden'); ring.classList.remove('is-hidden');
    if (!running) { running = true; last = 0; requestAnimationFrame(loop); }
  }, { passive: true });
  document.addEventListener('pointerover', (e) =>
    ring.classList.toggle('is-hover', !!e.target.closest('a, button, [data-cursor]')));
  document.documentElement.addEventListener('pointerleave', () => { dot.classList.add('is-hidden'); ring.classList.add('is-hidden'); });
}
```

Event delegation with `pointerover` means links added later still trigger the hover state. It starts hidden so it never sits at the top-left corner before the first move. Animating the ring's `width` is fine for one small element; for many, scale instead.

### Hover image reveal on a list

A project or recipe list where a preview image floats beside the cursor and tilts slightly in the direction of travel.

```css
.reveal-img { position: fixed; left: 0; top: 0; width: 220px; aspect-ratio: 4 / 3; object-fit: cover; border-radius: 10px;
  pointer-events: none; opacity: 0; scale: 0.9; transition: opacity 0.3s, scale 0.3s; z-index: 5; }
.reveal-img.is-on { opacity: 1; scale: 1; }
```

```js
function hoverReveal(list) {   // links carry data-img="path/to/preview.jpg"
  const img = Object.assign(document.createElement('img'), { className: 'reveal-img', alt: '' });
  document.body.append(img);
  const links = [...list.querySelectorAll('a[data-img]')];
  links.forEach(a => { new Image().src = a.dataset.img; });   // preload so swaps never flash
  let x = 0, y = 0, tx = 0, ty = 0, last = 0, frame = 0;
  const loop = (now) => {
    const dt = Math.min(now - (last || now), 50) || 16.667; last = now;
    x = damp(x, tx, 0.15, dt); y = damp(y, ty, 0.15, dt);
    const lean = Math.max(-8, Math.min(8, (tx - x) * 0.1));
    img.style.transform = `translate(${x + 24}px, ${y - img.offsetHeight / 2}px) rotate(${lean}deg)`;
    frame = Math.abs(tx - x) + Math.abs(ty - y) > 0.1 ? requestAnimationFrame(loop) : (last = 0, 0);
  };
  list.addEventListener('pointermove', (e) => { tx = e.clientX; ty = e.clientY; if (!frame) frame = requestAnimationFrame(loop); });
  links.forEach(a => a.addEventListener('pointerenter', (e) => {
    if (!img.classList.contains('is-on')) { x = tx = e.clientX; y = ty = e.clientY; }  // appear at the cursor, not fly in
    img.src = a.dataset.img;
    img.classList.add('is-on');
  }));
  list.addEventListener('pointerleave', () => img.classList.remove('is-on'));
}
```

The image is decorative here (`alt=""`) because the link text says the same thing. On touch, show the images inline in the list instead.

### Interactive dot grid background

A canvas of dots that the pointer pushes aside and that springs back. Cheap enough for a hero section, and it sleeps when nothing moves.

```js
function dotGrid(canvas, { gap = 22, radius = 120, push = 28, color = 'rgba(233, 233, 238, 0.55)' } = {}) {
  const ctx = canvas.getContext('2d');
  let dots = [], w = 0, h = 0, px = -9999, py = -9999, running = false, visible = true, last = 0;
  const resize = () => {
    const dpr = Math.min(devicePixelRatio || 1, 2);              // cap: 3x screens cost 2.25x more for no visible gain
    w = canvas.clientWidth; h = canvas.clientHeight;
    canvas.width = w * dpr; canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    dots = [];
    for (let y = gap / 2; y < h; y += gap) for (let x = gap / 2; x < w; x += gap) dots.push({ ox: x, oy: y, x, y });
    draw();
  };
  const draw = () => {
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = color;
    ctx.beginPath();                                            // one path, one fill call for every dot
    for (const d of dots) { ctx.moveTo(d.x + 1.5, d.y); ctx.arc(d.x, d.y, 1.5, 0, Math.PI * 2); }
    ctx.fill();
  };
  const step = (now) => {
    const dt = Math.min(now - (last || now), 50) || 16.667; last = now;
    let moving = false;
    for (const d of dots) {
      const dx = d.ox - px, dy = d.oy - py, dist = Math.hypot(dx, dy);
      const f = dist < radius ? (1 - dist / radius) ** 2 * push : 0;
      const tx = d.ox + (dist ? dx / dist : 0) * f, ty = d.oy + (dist ? dy / dist : 0) * f;
      d.x = damp(d.x, tx, 0.15, dt); d.y = damp(d.y, ty, 0.15, dt);
      if (Math.abs(d.x - tx) + Math.abs(d.y - ty) > 0.05) moving = true;
    }
    draw();
    if (moving && visible) requestAnimationFrame(step); else { running = false; last = 0; }
  };
  const kick = () => { if (!running && visible && !reducedMotion.matches) { running = true; requestAnimationFrame(step); } };
  canvas.addEventListener('pointermove', (e) => { const r = canvas.getBoundingClientRect(); px = e.clientX - r.left; py = e.clientY - r.top; kick(); });
  canvas.addEventListener('pointerleave', () => { px = py = -9999; kick(); });
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([e]) => { visible = e.isIntersecting; }).observe(canvas);
}
```

```html
<canvas class="dots" aria-hidden="true" style="width:100%;height:320px;display:block"></canvas>
```

Under about 3,000 dots this stays well within a frame on a laptop. Variations: lines connecting nearby dots (cost grows with the square of the count, so cap at a few hundred), color by distance, dots that brighten instead of moving. If the background sits behind content, attach the listener to the hero section rather than the canvas, and give the canvas `pointer-events: none`. Past a few thousand particles, or for glow and blur, move to WebGL (`web-3d-and-shaders`).

### Drag to scroll with momentum

Start from a native scroller with `scroll-snap`, which already works with touch, trackpads and keyboards. Then add mouse dragging on top; touch keeps native scrolling untouched.

```css
.rail { display: flex; gap: 1rem; overflow-x: auto; scroll-snap-type: x mandatory; cursor: grab; }
.rail > * { flex: 0 0 240px; scroll-snap-align: start; }
.rail.is-dragging { cursor: grabbing; scroll-snap-type: none; user-select: none; }
```

```js
function dragScroll(rail) {
  let startX = 0, startLeft = 0, lastX = 0, lastT = 0, v = 0, moved = 0, id = null;
  rail.addEventListener('pointerdown', (e) => {
    if (e.pointerType !== 'mouse' || e.button !== 0) return;
    id = e.pointerId; startX = lastX = e.clientX; startLeft = rail.scrollLeft; lastT = performance.now(); v = 0; moved = 0;
  });
  rail.addEventListener('pointermove', (e) => {
    if (e.pointerId !== id) return;
    const dx = e.clientX - startX;
    if (!rail.classList.contains('is-dragging') && Math.abs(dx) > 4) { rail.classList.add('is-dragging'); rail.setPointerCapture(id); }
    if (!rail.classList.contains('is-dragging')) return;
    const now = performance.now();
    v = (e.clientX - lastX) / Math.max(now - lastT, 1); lastX = e.clientX; lastT = now;
    moved = Math.max(moved, Math.abs(dx));
    rail.scrollLeft = startLeft - dx;
  });
  const end = (e) => {
    if (e.pointerId !== id) return;
    id = null;
    if (!rail.classList.contains('is-dragging')) return;
    let vel = v * 16;
    const glide = () => {
      rail.scrollLeft -= vel; vel *= 0.92;
      if (Math.abs(vel) > 0.5 && !reducedMotion.matches) requestAnimationFrame(glide);
      else rail.classList.remove('is-dragging');   // snapping returns and settles the rail
    };
    requestAnimationFrame(glide);
  };
  rail.addEventListener('pointerup', end);
  rail.addEventListener('pointercancel', end);
  rail.addEventListener('click', (e) => { if (moved > 4) { e.preventDefault(); e.stopPropagation(); moved = 0; } }, true);
}
```

The 4 px threshold and the click guard mean links inside the rail still work with a normal click but do not fire after a drag. Pointer capture starts only once dragging begins, so plain clicks are untouched. Add visible previous and next buttons for keyboard users.

### Click burst

Small celebratory particles from the Web Animations API, no canvas, and each particle removes itself.

```css
.burst-dot { position: fixed; left: 0; top: 0; width: 8px; height: 8px; border-radius: 2px; pointer-events: none; }
```

```js
function burst(x, y, { count = 18, colors = ['#f2c14e', '#e4572e', '#3d5afe', '#76b041'] } = {}) {
  if (reducedMotion.matches) return;
  for (let i = 0; i < count; i++) {
    const p = document.createElement('span');
    p.className = 'burst-dot';
    p.style.background = colors[i % colors.length];
    document.body.append(p);
    const angle = (i / count) * Math.PI * 2 + Math.random() * 0.4;
    const dist = 60 + Math.random() * 70;
    const dx = Math.cos(angle) * dist, dy = Math.sin(angle) * dist;
    p.animate([
      { transform: `translate(${x}px, ${y}px) rotate(0deg) scale(1)`, opacity: 1 },
      { transform: `translate(${x + dx}px, ${y + dy + 40}px) rotate(${Math.random() * 540}deg) scale(0.6)`, opacity: 0 }
    ], { duration: 700 + Math.random() * 300, easing: 'cubic-bezier(.2, .7, .3, 1)' }).finished.then(() => p.remove());
  }
}
```

The `+ 40` on the end position fakes gravity. Fire it from the element's center, not the click point, so keyboard activation looks the same. Use it for real moments (form sent, game won), not every click.

## 4. Choosing well

| Site type | Good fit | Avoid |
|---|---|---|
| Portfolio, club or project site | hover image reveal list, one magnetic CTA, dot grid hero | custom cursor plus tilt plus magnet together |
| Product or tool landing page | spotlight cards, subtle tilt on one hero visual | anything on form fields |
| Content or recipe site | drawn link underlines, card lift on hover | trailing cursors, large canvas backgrounds |
| Games site | click bursts, tilt on game cards, drag rails | effects that compete with game previews |

## 5. Touch and keyboard

- Every effect above must leave a complete, usable page when it does not run.
- Do not fake hover on touch with tap-to-preview unless the content would be lost otherwise. If it would, show it inline on small screens.
- Give keyboard focus a clear visible state on everything that has a hover effect. Tilt or glow on `:focus-visible` is fine as long as it is not the only indicator.
- Device orientation (gyroscope) effects need a permission prompt on iOS and rarely justify it.

## 6. Verify

1. Move the mouse fast and slow over every effect: no lag on the primary response, trailing effects catch up, nothing jitters or overshoots wildly.
2. Leave the pointer still for a few seconds and check the Performance panel or a CPU meter: idle CPU should drop to nearly zero, meaning loops stopped.
3. Emulate a touch device and reduced motion: the page is complete and still.
4. Resize and scroll, then hover again: spotlight positions and tilt angles still line up with the pointer.
5. Drag rails, then click a link in them: drags never navigate, clicks always do.
6. Test on a 120 Hz screen if available, or check that every trailing effect uses the frame-rate independent damp.

If the page cannot be rendered in the current environment, say so and give the user this list.