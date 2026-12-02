---
name: "web-kinetic-typography"
description: "Animated text for websites - split-text reveals by line, word or letter, scramble and decode, typewriter, rotating words, count-up numbers, marquees, read-along text on scroll, drawn underlines, shimmer and variable-font effects, with GSAP SplitText or plain JS. Use whenever headings or text should move, or when split text breaks accessibility, wraps badly or jumps."
---

# Web kinetic typography

Moving type is the cheapest way to make a site feel designed, and the easiest to overdo. This skill holds tested recipes for text motion on static sites (plain HTML, CSS and JS, no build step, GitHub Pages). General motion rules, timing and the motion budget live in `web-motion-and-scroll` and `motion-principles-and-review`; type choice and scale live in `web-visual-system`. Read those for the overall plan and use this one for the text itself.

## 1. Decide what the text motion is for

Text motion has three honest jobs: set the tone on arrival (the hero heading), direct attention to one fact (a number, a key phrase), or pace reading (read-along on scroll). Anything else is decoration.

- Animate the hero heading and at most one or two other moments per page. Body text never animates in word by word.
- Total time from first to last unit in a reveal stays under about 1.2 seconds. Readers should never wait to read.
- Pick one unit per page and stick to it: lines for long headings, words for short headings and subheads, characters only for short display words (under about 20 characters).
- Line reveals look the most expensive and the least gimmicky. Character effects look playful or techy. Choose by tone, not novelty.

## 2. Splitting text without breaking it

Splitting replaces text with many spans. Done carelessly it breaks screen readers, emoji, kerning and wrapping. Rules:

- Screen readers must get the sentence once, in order. Put the original text in a visually hidden span and mark the split copy `aria-hidden="true"`. This works on any element, unlike `aria-label`, which is ignored on generic elements such as `span` and `p`.
- Split characters by grapheme with `Intl.Segmenter`, not `split('')` or `Array.from`, or emoji with joiners and some accented letters fall apart.
- Splitting into characters removes kerning between pairs. Prefer words when the font has visible kerning pairs (Ty, AV, quotes).
- Split after fonts load (`document.fonts.ready`), or line breaks are measured with the fallback font and come out wrong.
- Lines depend on width. Re-split lines when the element's width changes, and only then.
- Keep content visible without JavaScript: the hidden starting state applies only under a `.js` class added in the head.
- Never split inside links or inline markup unless the splitter preserves it. The splitter below handles plain text only; for mixed markup use GSAP SplitText.

### Option A: GSAP SplitText (preferred when GSAP is already on the page)

GSAP and every plugin, including SplitText, has been free for all use, including commercial, since version 3.13 in 2025. SplitText adds `aria-label` and `aria-hidden` itself, masks lines, and with `autoSplit` re-splits on resize and font load. Tested with 3.15:

```html
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15/dist/gsap.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15/dist/SplitText.min.js"></script>
<script>
gsap.registerPlugin(SplitText);
document.fonts.ready.then(() => {
  SplitText.create('.hero-title', {
    type: 'lines, words',
    mask: 'lines',          // wraps each line in an overflow-clip container
    autoSplit: true,        // re-splits on resize and font changes
    onSplit(self) {         // returning the tween lets SplitText revert and replay it cleanly
      return gsap.from(self.lines, { yPercent: 110, duration: 0.9, ease: 'expo.out', stagger: 0.08 });
    }
  });
});
</script>
```

Pin the version in the URL. Check gsap.com/docs for the current version before writing new code; the API above is from the 2025 rewrite and older tutorials use a different constructor style.

### Option B: no library

Tested in current Chrome, including emoji and resize:

```css
.sr-only { position: absolute; width: 1px; height: 1px; margin: -1px; padding: 0; overflow: hidden; clip-path: inset(50%); white-space: nowrap; border: 0; }
.split-word, .split-char { display: inline-block; }
/* padding keeps descenders from being clipped by the mask */
.split-mask { display: inline-block; overflow: clip; vertical-align: top; padding-block: 0.1em; margin-block: -0.1em; }
.split-line { display: block; overflow: clip; padding-block: 0.1em; margin-block: -0.1em; }
```

```js
function splitText(el, { by = 'words', mask = false } = {}) {
  if (el.dataset.splitDone) return el.querySelectorAll('.split-unit');
  const original = el.textContent.trim().replace(/\s+/g, ' ');
  const sr = document.createElement('span');
  sr.className = 'sr-only';
  sr.textContent = original;
  const visual = document.createElement('span');
  visual.setAttribute('aria-hidden', 'true');
  const graphemes = s => 'Segmenter' in Intl
    ? Array.from(new Intl.Segmenter(undefined, { granularity: 'grapheme' }).segment(s), x => x.segment)
    : Array.from(s);
  let i = 0;
  original.split(' ').forEach((word, w, words) => {
    const wordEl = document.createElement('span');
    wordEl.className = 'split-word';
    if (by === 'chars') {
      for (const ch of graphemes(word)) {
        const c = document.createElement('span');
        c.className = 'split-char split-unit';
        c.textContent = ch;
        c.style.setProperty('--i', i++);
        wordEl.append(c);
      }
    } else {
      wordEl.textContent = word;
      wordEl.classList.add('split-unit');
      wordEl.style.setProperty('--i', i++);
    }
    if (mask && by !== 'lines') {
      const m = document.createElement('span');
      m.className = 'split-mask';
      m.append(wordEl);
      visual.append(m);
    } else visual.append(wordEl);
    if (w < words.length - 1) visual.append(' ');
  });
  el.replaceChildren(sr, visual);
  el.style.setProperty('--n', i);
  el.dataset.splitDone = by;
  if (by === 'lines') groupLines(el);
  return el.querySelectorAll('.split-unit');
}

// Group split words into lines by their vertical position.
function groupLines(el) {
  const visual = el.querySelector('[aria-hidden]');
  const words = [...visual.querySelectorAll('.split-word')];
  words.forEach(w => w.classList.remove('split-unit'));
  const lines = [];
  let top = null;
  for (const w of words) {
    const t = w.offsetTop;
    if (top === null || Math.abs(t - top) > 2) { lines.push([]); top = t; }
    lines.at(-1).push(w);
  }
  visual.replaceChildren(...lines.map((ws, n) => {
    const line = document.createElement('span');
    line.className = 'split-line';
    const inner = document.createElement('span');
    inner.className = 'split-unit';
    inner.style.display = 'block';
    inner.style.setProperty('--i', n);
    ws.forEach((w, k) => { inner.append(w); if (k < ws.length - 1) inner.append(' '); });
    line.append(inner);
    return line;
  }));
  el.style.setProperty('--n', lines.length);
}

// Re-split lines only when the element's width actually changes.
function keepLinesOnResize(el) {
  let width = el.clientWidth;
  new ResizeObserver(() => {
    if (Math.abs(el.clientWidth - width) < 1) return;
    width = el.clientWidth;
    el.textContent = el.querySelector('.sr-only').textContent;
    delete el.dataset.splitDone;
    splitText(el, { by: 'lines' });
  }).observe(el);
}
```

Every unit gets `--i` (its index) and the element gets `--n` (the count), so CSS can stagger without more JavaScript.

## 3. Reveal recipes

Trigger once, on entry. Put this in the `<head>` so the hidden state never applies without JS:

```html
<script>document.documentElement.classList.add('js');</script>
```

```js
const revealObserver = new IntersectionObserver((entries) => {
  for (const e of entries) {
    if (!e.isIntersecting) continue;
    e.target.classList.add('is-in');
    revealObserver.unobserve(e.target);
  }
}, { threshold: 0.2 });

document.fonts.ready.then(() => {
  for (const el of document.querySelectorAll('[data-reveal]')) {
    const by = el.dataset.reveal;                     // "lines" | "words" | "chars"
    splitText(el, { by, mask: by === 'words' });
    if (by === 'lines') keepLinesOnResize(el);
    requestAnimationFrame(() => revealObserver.observe(el));
  }
});
```

Masked slide up, for lines and words. `min()` caps the stagger so long headings do not drag:

```css
:root { --ease-out: cubic-bezier(.16, 1, .3, 1); }
.js [data-reveal] .split-unit { transform: translateY(110%); }
[data-reveal].is-in .split-unit {
  transform: none;
  transition: transform 0.9s var(--ease-out);
  transition-delay: min(calc(var(--i) * 45ms), 700ms);
}
```

Character wave, for short display words. No mask, so rotation and fade read:

```css
.js [data-reveal="chars"] .split-unit { transform: translateY(0.6em) rotate(8deg); opacity: 0; }
[data-reveal="chars"].is-in .split-unit {
  transform: none; opacity: 1;
  transition: transform 0.7s var(--ease-out), opacity 0.4s;
  transition-delay: min(calc(var(--i) * 25ms), 600ms);
}
```

Variations that stay tasteful: blur 8px to 0 on words (only on small headings, since `filter` is expensive), letter-spacing from 0.2em to normal on an uppercase label, clip-path `inset(0 100% 0 0)` to `inset(0)` for a wipe on a single line.

## 4. Effect recipes

### Read-along on scroll (CSS only)

Each word brightens as the paragraph moves through the viewport. Scroll-driven animations became Baseline in October 2026 (Chrome 115, Safari 26, Firefox 159), so this needs no fallback beyond full opacity. Split the paragraph into words with `splitText(el, { by: 'words' })`.

```css
@supports (animation-timeline: view()) {
  .read-along { view-timeline-name: --read; }
  .read-along .split-unit {
    opacity: 0.15;
    animation: read-in linear both;
    animation-timeline: --read;
    animation-range: cover calc(25% + var(--i) / var(--n) * 30%) cover calc(28% + var(--i) / var(--n) * 30%);
  }
  @keyframes read-in { to { opacity: 1; } }
}
```

The 25% and 30% control where filling starts and how much scroll it takes. Use it on one statement paragraph, never on running copy.

### Scramble or decode

Good for short labels, codes and tech-flavored headings in a monospace font (proportional fonts jitter in width). Animate a hidden copy and keep the real text in `.sr-only`, or a screen reader announces garbage.

```js
function scramble(el, finalText, { duration = 1000, glyphs = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ#%&*+<>/' } = {}) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { el.textContent = finalText; return Promise.resolve(); }
  const chars = [...finalText];
  const settleAt = chars.map((_, i) => (i / chars.length) * duration * 0.6 + Math.random() * duration * 0.4);
  const start = performance.now();
  return new Promise(resolve => {
    requestAnimationFrame(function frame(now) {
      const t = now - start;
      let done = true;
      el.textContent = chars.map((c, i) => {
        if (c === ' ' || t >= settleAt[i]) return c;
        done = false;
        return glyphs[(Math.random() * glyphs.length) | 0];
      }).join('');
      done ? resolve() : requestAnimationFrame(frame);
    });
  });
}
```

```html
<p class="mono"><span class="sr-only">Access granted</span><span id="code" aria-hidden="true">Access granted</span></p>
```

### Typewriter

Only for monospace and short text. Reserve the full width first so nothing reflows: render the full string invisibly and type over it.

```css
.type { display: inline-grid; font-family: ui-monospace, monospace; }
.type > * { grid-area: 1 / 1; }
.type__ghost { visibility: hidden; }
.type__ghost::after, .type__live::after { content: "▍"; }   /* caret in both, or the line grows at the end */
.type__live::after { animation: caret 1s steps(1) infinite; }
@keyframes caret { 50% { opacity: 0; } }
```

```html
<span class="type"><span class="type__ghost">Hello, I build websites.</span><span class="type__live" aria-hidden="true"></span></span>
```

```js
async function typeOut(el, text, { cps = 28 } = {}) {
  for (let i = 1; i <= text.length; i++) {
    el.textContent = text.slice(0, i);
    await new Promise(r => setTimeout(r, 1000 / cps * (text[i - 1] === ',' || text[i - 1] === '.' ? 6 : 1)));
  }
}
```

The pause on punctuation is what makes it read as typing instead of a progress bar. The ghost text is invisible but still read by screen readers, so the live copy is hidden from them.

### Rotating words

Stack all words in one grid cell so the slot is always as wide as the longest word. That prevents layout shift but leaves a gap after shorter words, so place the rotator at the end of a line or right-align it. Screen readers get the full list once.

```html
<h2>We <span class="sr-only">design, build and ship</span><span class="rotator" aria-hidden="true"><span class="is-active">design</span><span>build</span><span>ship</span></span> websites.</h2>
```

```css
.rotator { display: inline-grid; vertical-align: bottom; overflow: clip; }
.rotator > span { grid-area: 1 / 1; transform: translateY(100%); opacity: 0; transition: transform 0.6s var(--ease-out), opacity 0.3s; }
.rotator > span.is-active { transform: none; opacity: 1; }
.rotator > span.is-leaving { transform: translateY(-100%); opacity: 0; }
```

```js
function rotateWords(container, interval = 2200) {
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const items = [...container.children];
  let i = 0;
  setInterval(() => {
    const cur = items[i];
    const next = items[(i = (i + 1) % items.length)];
    cur.classList.replace('is-active', 'is-leaving');
    next.classList.remove('is-leaving');
    next.classList.add('is-active');
    setTimeout(() => cur.classList.remove('is-leaving'), 600);
  }, interval);
}
```

### Count-up numbers

Ship the real number in the HTML so it is correct without JS. Use tabular figures so digits do not jitter, and locale formatting so separators are right.

```html
<span class="counter" data-count-to="12840">12,840</span>
```

```css
.counter { font-variant-numeric: tabular-nums; }
```

```js
function countUp(el, { duration = 1600, decimals = 0 } = {}) {
  const to = parseFloat(el.dataset.countTo);
  const fmt = new Intl.NumberFormat(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) { el.textContent = fmt.format(to); return; }
  el.setAttribute('aria-label', fmt.format(to));
  const start = performance.now();
  const ease = t => 1 - Math.pow(1 - t, 4);
  requestAnimationFrame(function tick(now) {
    const p = Math.min((now - start) / duration, 1);
    el.textContent = fmt.format(to * ease(p));
    if (p < 1) requestAnimationFrame(tick);
  });
}
new IntersectionObserver((entries, obs) => {
  for (const e of entries) if (e.isIntersecting) { countUp(e.target); obs.unobserve(e.target); }
}, { threshold: 0.6 }).observe(document.querySelector('.counter'));
```

Strong ease-out matters: linear counting looks like a loading bar. Only count numbers that mean something; counting "3 projects" up from 0 is silly.

### Marquee

The track holds two identical halves and slides by -50%, so the loop is seamless. Each half must be at least as wide as the container, so the script clones groups until it is. Auto-moving content longer than five seconds needs a real pause control (WCAG 2.2.2); hover-to-pause alone does not help keyboard or touch users.

```html
<div class="marquee" id="logos">
  <div class="marquee__track">
    <ul class="marquee__group"><li>Design</li><li>Build</li><li>Ship</li></ul>
    <ul class="marquee__group" aria-hidden="true"><li>Design</li><li>Build</li><li>Ship</li></ul>
  </div>
</div>
<button type="button" id="logos-toggle" aria-pressed="false">Pause scrolling text</button>
```

```css
.marquee { --gap: 3rem; --speed: 30s; overflow: clip; mask-image: linear-gradient(90deg, transparent, #000 10%, #000 90%, transparent); }
.marquee__track { display: flex; width: max-content; animation: marquee var(--speed) linear infinite; }
.marquee__group { display: flex; gap: var(--gap); padding-inline: 0 var(--gap); margin: 0; list-style: none; white-space: nowrap; }
.marquee:hover .marquee__track, .marquee:focus-within .marquee__track, .marquee.is-paused .marquee__track { animation-play-state: paused; }
@keyframes marquee { to { transform: translateX(-50%); } }
@media (prefers-reduced-motion: reduce) {
  .marquee__track { animation: none; }
  .marquee { overflow-x: auto; mask-image: none; }
  .marquee__group[aria-hidden] { display: none; }
}
```

```js
function initMarquee(root, toggle) {
  const track = root.querySelector('.marquee__track');
  const group = track.querySelector('.marquee__group');
  while (group.offsetWidth * (track.children.length / 2) < root.offsetWidth) {
    const a = group.cloneNode(true), b = group.cloneNode(true);
    a.setAttribute('aria-hidden', 'true'); b.setAttribute('aria-hidden', 'true');
    group.after(a);
    track.append(b);
  }
  toggle?.addEventListener('click', () => {
    const paused = root.classList.toggle('is-paused');
    toggle.setAttribute('aria-pressed', paused);
    toggle.textContent = paused ? 'Play scrolling text' : 'Pause scrolling text';
  });
}
```

Speed is set in seconds per loop, so longer content moves faster. If speed should feel constant across marquees, set `--speed` from the group width (about 60 to 100 px per second reads comfortably).

### Drawn underline on links

```css
.link-draw {
  color: inherit; text-decoration: none; padding-bottom: 2px;
  background: linear-gradient(currentColor 0 0) right 100% / 0 2px no-repeat;
  transition: background-size 0.35s var(--ease-out);
}
.link-draw:hover, .link-draw:focus-visible { background-size: 100% 2px; background-position-x: left; }
```

It draws in from the left and leaves to the right, because the anchor point flips on hover. Works across wrapped lines, unlike a pseudo-element.

### Shimmer text

```css
.shimmer {
  background: linear-gradient(110deg, var(--fg) 40%, var(--accent) 50%, var(--fg) 60%) 0 0 / 250% 100%;
  -webkit-background-clip: text; background-clip: text; color: transparent;
  animation: shimmer 3.5s linear infinite;
}
@keyframes shimmer { from { background-position: 100% 0; } to { background-position: -150% 0; } }
```

`background-position` repaints every frame, so use it on one short phrase only, and stop it under reduced motion. Check contrast at the darkest and lightest point of the sweep.

### Variable-font motion

With a variable font (for example a Google Fonts URL that requests a range such as `wght@100..900`), weight and width animate smoothly:

```css
.vf { font-weight: 400; transition: font-weight 0.4s var(--ease-out); }
.vf:hover { font-weight: 800; }
```

For a proximity effect where letters near the pointer grow bolder, split into characters, then on `pointermove` set each character's weight from its distance, throttled with `requestAnimationFrame` and only on fine pointers. Weight changes reflow text, so keep it to a single display word and give its container a fixed width. Use the `web-pointer-effects` skill for the pointer plumbing.

## 5. Accessibility and reduced motion

- Under `prefers-reduced-motion: reduce`: show text in its final state immediately, stop marquees and shimmer, and turn read-along into plain text. Fades of 150 ms or less are acceptable.

```css
@media (prefers-reduced-motion: reduce) {
  .js [data-reveal] .split-unit { transform: none !important; opacity: 1 !important; transition: none !important; }
  .shimmer { animation: none; }
  .read-along .split-unit { animation: none !important; opacity: 1 !important; }
}
```

- Screen readers hear each sentence once. Check by reading the accessibility tree or running a screen reader, not by guessing.
- Text that changes on its own (rotators, scramble loops) must not be in a live region.
- Nothing flashes more than three times per second.
- Text stays selectable and copyable. Splitting by words keeps copy-paste sane; characters can paste with odd spacing in some browsers, which is another reason to reserve them for display words.

## 6. Performance

- Animate `transform` and `opacity` on split units. Avoid animating `filter`, `letter-spacing` or `font-weight` on many units at once, since each forces paint or layout.
- Hundreds of split spans are fine; thousands are not. Never split long copy.
- Set the hidden state in CSS, not by JavaScript after load, or the text flashes visible and then disappears.
- Re-split lines on width change only, not on every resize event.

## 7. Verify

Run the page in a real browser (headless Chrome with Playwright works) and check:

1. Fresh load with throttled CPU: no flash of text before the reveal, no layout shift, heading readable within about a second.
2. Resize from desktop to phone width: lines re-split, no clipped descenders, no overlapping words.
3. Reduced motion emulated: everything is visible and still.
4. JavaScript disabled: all text present and readable.
5. Accessibility tree: each split heading exposes its text once, in order.
6. Emoji and accented characters in character splits stay intact.

If the page cannot be rendered in the current environment, say so and give the user this list.