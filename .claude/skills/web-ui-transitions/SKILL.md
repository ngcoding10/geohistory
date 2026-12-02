---
name: "web-ui-transitions"
description: "Motion for interface state changes on websites - dialogs, popovers and menus that animate in and out, accordions to height auto, sliding tab indicators, filterable grids that rearrange smoothly, shared-element card-to-detail transitions, page transitions between HTML pages, theme-toggle reveals, toasts, FLIP, springs and View Transitions. Use whenever elements appear, disappear, reorder or change size, or when UI changes snap instead of flowing."
---

# Web UI transitions

Scroll reveals make a site look good in a screenshot. State transitions make it feel good to use: a menu that grows from its button, a grid that rearranges instead of jumping, a page change that keeps your place. This skill covers motion for things that open, close, appear, disappear, move and resize. Overall motion budget and scroll work live in `web-motion-and-scroll`; timing theory in `motion-principles-and-review`. Default target is plain HTML, CSS and JS on a static site with no build step.

## 1. What good UI motion does

- Explains where things came from and went. A popover scales from its trigger; a deleted row collapses so the gap closes; a card grows into its detail page.
- Is fast. Small UI changes run 150 to 250 ms, panels and dialogs 200 to 350 ms, layout rearrangements and page transitions 300 to 450 ms. Anything slower than half a second feels like waiting.
- Exits faster than it enters (about 70 percent of the entry time) and eases in instead of out, so dismissed things get out of the way.
- Never blocks input. A user who clicks twice quickly should get the second state, not a queue.
- Can be interrupted. CSS transitions retarget smoothly from wherever they are; keyframe animations restart from the beginning. Prefer transitions for toggles.

Shared tokens keep everything consistent:

```css
:root {
  --ease-out: cubic-bezier(.16, 1, .3, 1);   /* entering, settling */
  --ease-in: cubic-bezier(.7, 0, .84, 0);    /* leaving */
  --ease-in-out: cubic-bezier(.65, 0, .35, 1);
  --dur-fast: 150ms; --dur: 250ms; --dur-slow: 400ms;
}
```

## 2. Choose the tool

1. CSS transitions with `@starting-style` and `transition-behavior: allow-discrete` for anything entering or leaving the page, including `display: none` and the top layer (dialogs, popovers). Supported in every current browser; the `overlay` property that keeps top-layer exits visible is Chromium-only, and other browsers simply cut the exit short.
2. Grid-row trick or `interpolate-size` for height to `auto`. `interpolate-size` and `::details-content` work in Chromium only (as of late 2026); the grid-row trick works everywhere.
3. Same-document View Transitions (`document.startViewTransition`) for rearranging layouts, filtering, shared-element morphs and theme changes. Baseline since Firefox 144 in October 2025, including `view-transition-class` and `view-transition-name: match-element`.
4. Cross-document View Transitions (`@view-transition { navigation: auto; }`) for page changes on a multi-page static site. Chrome 126+ and Safari 18.2+; Firefox support was still partial in late 2026 and is an Interop 2026 focus area. Without support, pages simply load normally, so it is safe to ship.
5. FLIP with the Web Animations API when View Transitions do not fit, for example animating only some elements while the rest of the page stays interactive.
6. GSAP Flip if GSAP is already loaded and the layout change is complex (nested, scaled, with counter-scaling of children).

Check current browser support on caniuse.com or MDN before telling the user something is unsupported; these features are moving fast.

## 3. Recipes

All recipes below were tested in current Chrome.

### Dialog that animates in and out

```css
dialog {
  opacity: 0; transform: translateY(12px) scale(.97);
  transition: opacity var(--dur) var(--ease-out), transform var(--dur) var(--ease-out),
              overlay var(--dur) allow-discrete, display var(--dur) allow-discrete;
}
dialog[open] { opacity: 1; transform: none; }
@starting-style { dialog[open] { opacity: 0; transform: translateY(12px) scale(.97); } }

dialog::backdrop {
  background: rgb(0 0 0 / 0);
  transition: background-color var(--dur), overlay var(--dur) allow-discrete, display var(--dur) allow-discrete;
}
dialog[open]::backdrop { background: rgb(0 0 0 / .45); }
@starting-style { dialog[open]::backdrop { background: rgb(0 0 0 / 0); } }
```

Open with `dialog.showModal()` and close with a `<form method="dialog">` button or `dialog.close()`. The `@starting-style` block is the "before" state for the first frame; the `display` and `overlay` transitions keep the dialog rendered while it fades out.

### Popover menu that grows from its button

```html
<button popovertarget="menu">Menu</button>
<div id="menu" class="menu" popover>...</div>
```

```css
.menu[popover] {
  transform-origin: top left;  /* match where the menu sits relative to its trigger */
  opacity: 0; transform: scale(.95) translateY(-4px);
  transition: opacity var(--dur-fast), transform var(--dur-fast) var(--ease-out),
              overlay var(--dur-fast) allow-discrete, display var(--dur-fast) allow-discrete;
}
.menu:popover-open { opacity: 1; transform: none; }
@starting-style { .menu:popover-open { opacity: 0; transform: scale(.95) translateY(-4px); } }
```

Position it next to the trigger with CSS anchor positioning (cross-browser since 2025: `anchor-name` on the button, `position-anchor` and `position-area` on the menu), and set `transform-origin` to the side facing the button. A menu that scales from its center looks detached.

### Accordion to height auto

Works everywhere, using grid rows from `0fr` to `1fr`:

```html
<button class="acc-trigger" aria-expanded="false" aria-controls="p1">Shipping</button>
<div class="acc-panel" id="p1"><div>Any amount of content.</div></div>
```

```css
.acc-panel { display: grid; grid-template-rows: 0fr; transition: grid-template-rows var(--dur-slow) var(--ease-out); }
.acc-panel > div { overflow: hidden; visibility: hidden; transition: visibility var(--dur-slow); }
.acc-trigger[aria-expanded="true"] + .acc-panel { grid-template-rows: 1fr; }
.acc-trigger[aria-expanded="true"] + .acc-panel > div { visibility: visible; }
```

```js
document.querySelectorAll('.acc-trigger').forEach(b => b.addEventListener('click', () =>
  b.setAttribute('aria-expanded', b.getAttribute('aria-expanded') !== 'true')));
```

`visibility` keeps collapsed content out of the tab order and the accessibility tree, and because it switches at the right end of the transition, content stays visible while collapsing.

Native `<details>` in Chromium, as progressive enhancement (other browsers open instantly, which is fine):

```css
:root { interpolate-size: allow-keywords; }
details::details-content {
  block-size: 0; overflow: clip;
  transition: block-size var(--dur-slow) var(--ease-out), content-visibility var(--dur-slow) allow-discrete;
}
details[open]::details-content { block-size: auto; }
```

### Tabs with a sliding indicator

```html
<div class="tabs" role="tablist">
  <span class="tabs__indicator" aria-hidden="true"></span>
  <button role="tab" aria-selected="true">All</button>
  <button role="tab" aria-selected="false">Breakfast</button>
</div>
```

```css
.tabs { position: relative; display: inline-flex; gap: .25rem; padding: .25rem; border-radius: 999px; background: #0001; }
.tabs button { position: relative; z-index: 1; border: 0; background: none; color: inherit; padding: .5rem 1rem; border-radius: 999px; }
.tabs__indicator {
  position: absolute; top: .25rem; bottom: .25rem; left: 0; border-radius: 999px; background: white;
  width: var(--w, 0px); transform: translateX(var(--x, 0px));
  transition: transform var(--dur) var(--ease-out), width var(--dur) var(--ease-out);
}
```

```js
function initTabs(list, onChange) {
  const indicator = list.querySelector('.tabs__indicator');
  const tabs = [...list.querySelectorAll('[role="tab"]')];
  const place = (tab) => {
    indicator.style.setProperty('--x', tab.offsetLeft + 'px');
    indicator.style.setProperty('--w', tab.offsetWidth + 'px');
  };
  const select = (tab) => {
    tabs.forEach(t => t.setAttribute('aria-selected', t === tab));
    place(tab);
    onChange?.(tab);
  };
  tabs.forEach(t => t.addEventListener('click', () => select(t)));
  indicator.style.transition = 'none';                 // first placement must not animate
  place(tabs.find(t => t.getAttribute('aria-selected') === 'true'));
  indicator.offsetWidth;                               // force a style flush
  indicator.style.transition = '';
  new ResizeObserver(() => place(tabs.find(t => t.getAttribute('aria-selected') === 'true'))).observe(list);
}
```

Animating `width` on one small absolutely positioned element is cheap enough. Add arrow-key navigation between tabs for a full tabs pattern.

### Filterable grid that rearranges itself

The best single upgrade for any site with filters (recipes, projects, games). Each card gets its own snapshot; survivors glide to their new spots, removed cards shrink out, added ones grow in.

```css
.card { view-transition-name: match-element; view-transition-class: card; }
::view-transition-group(.card) { animation-duration: var(--dur-slow); animation-timing-function: var(--ease-out); }
::view-transition-new(.card):only-child { animation: vt-in var(--dur-slow) var(--ease-out); }
::view-transition-old(.card):only-child { animation: vt-out var(--dur) var(--ease-in) forwards; }
@keyframes vt-in { from { opacity: 0; transform: scale(.9); } }
@keyframes vt-out { to { opacity: 0; transform: scale(.9); } }
```

```js
const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
function withTransition(update) {
  if (!document.startViewTransition || reduced()) { update(); return Promise.resolve(); }
  return document.startViewTransition(update).finished;
}
const cards = [...document.querySelectorAll('.card')];
function filterGrid(tag) {
  return withTransition(() => {
    for (const c of cards) c.hidden = tag !== 'all' && !c.dataset.tags.split(' ').includes(tag);
  });
}
```

`:only-child` targets cards that exist on only one side of the change, which is how entering and leaving cards get their own animation. Mid-transition, outgoing cards briefly overlap moving ones; a shorter exit than entry keeps that tidy. If `match-element` is missing in an older browser, give each card a unique inline name such as `style="view-transition-name: card-12"`. Names must be unique on the page at the moment of the snapshot or the whole transition is skipped.

### Shared element: card grows into a detail view

Same document (for example a modal or an in-page detail panel):

```js
async function openDetail(card) {
  const thumb = card.querySelector('img');
  thumb.style.viewTransitionName = 'hero';
  await withTransition(() => {
    thumb.style.viewTransitionName = '';
    renderDetail(card);   // the detail image has view-transition-name: hero in CSS
  });
}
```

Across pages (multi-page static site), opt in on both pages and give matching elements the same name on both:

```css
@view-transition { navigation: auto; }
.recipe-card img { view-transition-name: var(--vt-name, none); }  /* set inline per card: style="--vt-name: recipe-42" */
.recipe-hero img { view-transition-name: recipe-42; }              /* on the detail page, generated per page */
::view-transition-group(*) { animation-duration: 350ms; animation-timing-function: var(--ease-out); }
```

Only same-origin navigations transition, which suits a GitHub Pages site. When names depend on which card was clicked, set them in the `pageswap` event on the old page and the `pagereveal` event on the new one, and clear them afterwards. Keep cross-page transitions short and simple (a 250 ms cross-fade plus one shared element), because a slow page change makes the whole site feel slow.

### Theme toggle with a circular reveal

```css
::view-transition-old(root), ::view-transition-new(root) { animation: none; mix-blend-mode: normal; }
```

```js
document.getElementById('theme').addEventListener('click', (e) => {
  const toggle = () => document.documentElement.classList.toggle('dark');
  if (!document.startViewTransition || reduced()) return toggle();
  let x = e.clientX, y = e.clientY;
  if (e.detail === 0) {   // keyboard activation reports 0,0; start from the button instead
    const r = e.currentTarget.getBoundingClientRect();
    x = r.left + r.width / 2; y = r.top + r.height / 2;
  }
  const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  document.startViewTransition(toggle).ready.then(() => {
    document.documentElement.animate(
      { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
      { duration: 550, easing: 'cubic-bezier(.65, 0, .35, 1)', pseudoElement: '::view-transition-new(root)' }
    );
  });
});
```

Save the choice in `localStorage` (inside try/catch) and apply it in the `<head>` before first paint to avoid a flash of the wrong theme.

### Toasts: enter, leave, and let the stack close up

CSS handles the entrance, the Web Animations API the exit, and FLIP slides the remaining toasts into the gap.

```css
.toasts { position: fixed; right: 1rem; bottom: 1rem; display: flex; flex-direction: column; gap: .5rem; }
.toast { transition: opacity var(--dur) var(--ease-out), transform var(--dur) var(--ease-out); }
@starting-style { .toast { opacity: 0; transform: translateY(16px) scale(.96); } }
```

```js
function flip(elements, mutate, { duration = 300, easing = 'cubic-bezier(.16, 1, .3, 1)' } = {}) {
  const first = new Map([...elements].map(el => [el, el.getBoundingClientRect()]));
  mutate();
  if (reduced()) return;
  for (const [el, f] of first) {
    if (!el.isConnected) continue;
    const l = el.getBoundingClientRect();
    const dx = f.left - l.left, dy = f.top - l.top;
    const sx = f.width / l.width || 1, sy = f.height / l.height || 1;
    if (!dx && !dy && sx === 1 && sy === 1) continue;
    el.animate([
      { transformOrigin: 'top left', transform: `translate(${dx}px, ${dy}px) scale(${sx}, ${sy})` },
      { transformOrigin: 'top left', transform: 'none' }
    ], { duration, easing });
  }
}

function toast(message, { timeout = 3000 } = {}) {
  const host = document.getElementById('toasts');   // <div id="toasts" class="toasts" role="status" aria-live="polite">
  const el = document.createElement('div');
  el.className = 'toast';
  el.textContent = message;
  host.append(el);
  setTimeout(async () => {
    if (!reduced()) {
      await el.animate({ opacity: [1, 0], transform: ['none', 'translateX(24px)'] },
        { duration: 200, easing: 'cubic-bezier(.7, 0, .84, 0)', fill: 'forwards' }).finished;
    }
    flip(host.children, () => el.remove());
  }, timeout);
}
```

`flip` is general: wrap any DOM change (sorting a list, removing a row, moving an item to another column) in it. Scaling distorts text inside the element, so use it for position changes, or for size changes where content is an image or a solid block.

### Springs without a library

Springs feel physical because they can overshoot and settle. CSS `linear()` (supported everywhere since 2023) can encode one. This generator turns spring settings into an easing and the matching duration:

```js
function springEasing({ stiffness = 180, damping = 14, mass = 1, samples = 48 } = {}) {
  const w0 = Math.sqrt(stiffness / mass);
  const zeta = damping / (2 * Math.sqrt(stiffness * mass));
  const wd = w0 * Math.sqrt(Math.max(1 - zeta * zeta, 0));
  const pos = t => zeta < 1
    ? 1 - Math.exp(-zeta * w0 * t) * (Math.cos(wd * t) + (zeta * w0 / wd) * Math.sin(wd * t))
    : 1 - Math.exp(-w0 * t) * (1 + w0 * t);
  const settle = zeta < 1 ? Math.log(1000) / (zeta * w0) : 10 / w0;   // seconds until within 0.1%
  const pts = Array.from({ length: samples + 1 }, (_, i) => +pos((i / samples) * settle).toFixed(4));
  pts[pts.length - 1] = 1;
  return { easing: `linear(${pts.join(', ')})`, duration: Math.round(settle * 1000) };
}
const s = springEasing();                    // about 1 s with a visible overshoot
document.documentElement.style.setProperty('--spring', s.easing);
document.documentElement.style.setProperty('--spring-duration', s.duration + 'ms');
```

Then `transition: transform var(--spring-duration) var(--spring);`. Lower damping means more bounce; higher stiffness means faster. Generate once, paste the values into CSS if you prefer no runtime JS. Use springs for things the user drags, toggles or drops. A bouncing dialog looks unserious; a toggle knob or a dropped card that settles looks right.

### Small feedback states

```css
.btn { transition: transform var(--dur-fast) var(--ease-out), filter var(--dur-fast); }
.btn:hover { filter: brightness(1.08); }
.btn:active { transform: scale(.97); transition-duration: 60ms; }

.skeleton { position: relative; overflow: hidden; background: #0000000f; border-radius: 8px; }
.skeleton::after {
  content: ""; position: absolute; inset: 0; transform: translateX(-100%);
  background: linear-gradient(90deg, transparent, #ffffff80, transparent);
  animation: shimmer 1.4s infinite;
}
@keyframes shimmer { to { transform: translateX(100%); } }
```

The skeleton moves a pseudo-element with `transform` instead of animating `background-position`, so it stays on the compositor. For button success states (spinner to check mark), use the `web-svg-animation` skill.

## 4. View Transition pitfalls

- During a view transition the page is a set of screenshots; clicks are not delivered to the live page. Keep UI transitions under about 400 ms.
- Calling `startViewTransition` while one is running skips the first one to its end. That is usually what you want for rapid filter clicks.
- Snapshots are images. When the old and new boxes have different aspect ratios, the default cross-fade stretches text. Fix with `::view-transition-old(name), ::view-transition-new(name) { height: 100%; object-fit: none; overflow: clip; }` or keep text out of morphing elements.
- Elements with `display: none` are not captured, which is what makes the enter and exit trick work.
- Large `view-transition-name` counts (hundreds) cost memory and time; for long lists, name only what is in view.
- Fixed headers should get their own `view-transition-name` so they do not slide with the page.

## 5. Accessibility

```css
@media (prefers-reduced-motion: reduce) {
  ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; }
  *, *::before, *::after { transition-duration: 1ms !important; animation-duration: 1ms !important; animation-iteration-count: 1 !important; }
}
```

- Using 1 ms instead of 0 keeps `transitionend` and `animationend` events firing, so scripts that wait for them still work.
- Move focus with the change: into a dialog when it opens, back to the trigger when it closes (native `<dialog>` and `popover` do this), to the new heading after an in-page view change.
- Announce results that change silently, for example "6 recipes shown" in a polite live region after filtering.
- Collapsed content must be hidden from assistive tech (`visibility: hidden`, `hidden`, or `inert`), not only clipped.

## 6. Verify

Click through every state in a real browser, fast and slow, with mouse and keyboard:

1. Open and close each dialog, menu and accordion quickly several times in a row: no stuck states, no flashes, exits play where supported.
2. Filter or sort repeatedly while a transition is running: the final state always matches the last click.
3. Emulate reduced motion: every state change still happens, instantly.
4. Tab through: focus is visible, lands in the right place after each change, and never reaches collapsed content.
5. Test in Firefox and Safari as well as Chrome, or at least confirm that unsupported features fall back to an instant change rather than a broken one.

If the page cannot be rendered in the current environment, say so and give the user this list.