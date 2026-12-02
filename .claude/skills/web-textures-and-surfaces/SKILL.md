---
name: "web-textures-and-surfaces"
description: "Textures and surface treatment for websites: film grain and noise, mesh and animated gradients, glass, layered shadows, glows, patterns, paper and print effects, blend modes. Use whenever a site looks flat, plastic or generic, or when adding depth, atmosphere or material feel."
---

# Web textures and surfaces

Flat fills and a single drop shadow are what make a site look like a template. Texture fixes that by giving surfaces a material: paper, glass, metal, film, ink, light. This skill covers how to build those surfaces in CSS and SVG with no build step, and how to keep them fast.

## Rules before any technique

1. Pick one material story per site. Paper and ink, or dark glass and glow, or retro print. Mixing three reads as a demo reel.
2. Texture should be felt before it is seen. Grain usually sits at 3 to 12 percent opacity. If a visitor would describe the page as "noisy", it is too strong.
3. Texture goes on surfaces, never on body text. Check contrast after adding it, since overlays lower contrast.
4. Every effect has a cost. Blur, filters and blend modes over large scrolling areas are the usual cause of janky pages. Measure on a phone.
5. Screenshot before and after. If the after is not clearly better, remove the effect.

## Grain and noise

The cheapest way to kill the digital flat look, and the fix for gradient banding.

Use a small tiled SVG as a background image. The browser rasterizes it once, so it is far cheaper than a live filter on a full-screen element.

```css
.grain::after {
  content: "";
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 9999;
  opacity: 0.08;
  mix-blend-mode: overlay;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='200' height='200'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.8' numOctaves='3' stitchTiles='stitch'/%3E%3CfeColorMatrix type='saturate' values='0'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E");
}
```

Tuning:
- `baseFrequency` 0.6 to 0.9 gives fine film grain. 0.02 to 0.1 gives clouds and blotches.
- `mix-blend-mode: overlay` or `soft-light` on mid-tone backgrounds. On pure black or pure white those modes do nothing, so use `normal` with low opacity or `screen` on dark and `multiply` on light.
- `stitchTiles='stitch'` hides tile seams.

Animated film grain: do not animate the filter. Shift the tile in steps.

```css
@keyframes grain-shift {
  0% { transform: translate(0, 0); }
  25% { transform: translate(-5%, 3%); }
  50% { transform: translate(4%, -6%); }
  75% { transform: translate(-3%, 5%); }
  100% { transform: translate(0, 0); }
}
.grain.animated::after {
  inset: -10%;
  animation: grain-shift 0.6s steps(4) infinite;
}
```

If the SVG tile shows visible repetition, bake a 256px noise PNG or WebP instead and tile that.

## Gradients that do not look like 2015

Interpolate in OKLCH. Default sRGB gradients go grey and muddy in the middle.

```css
background: linear-gradient(in oklch, oklch(70% 0.2 30), oklch(60% 0.25 290));
```

Mesh gradient: stack several soft radial gradients over a base color.

```css
.mesh {
  background-color: oklch(18% 0.04 270);
  background-image:
    radial-gradient(at 15% 20%, oklch(65% 0.25 300 / 0.7) 0, transparent 50%),
    radial-gradient(at 85% 10%, oklch(75% 0.18 200 / 0.6) 0, transparent 45%),
    radial-gradient(at 60% 90%, oklch(70% 0.22 30 / 0.5) 0, transparent 55%);
}
```

Animated gradient without repainting everything: put large blurred colored blobs on separate elements and animate only `transform`. Alternatively register a custom property and animate it.

```css
@property --angle { syntax: "<angle>"; inherits: false; initial-value: 0deg; }
.ring { background: conic-gradient(from var(--angle), #f0f, #0ff, #f0f); animation: spin 6s linear infinite; }
@keyframes spin { to { --angle: 360deg; } }
```

Banding (visible stripes in dark gradients) is fixed by adding grain on top, not by adding more color stops.

## Glass

Glass only works when there is something colorful and varied behind it. Over a flat background it is just a grey box.

```css
.glass {
  background: oklch(100% 0 0 / 0.08);
  backdrop-filter: blur(16px) saturate(160%);
  -webkit-backdrop-filter: blur(16px) saturate(160%);
  border: 1px solid oklch(100% 0 0 / 0.18);
  box-shadow:
    inset 0 1px 0 oklch(100% 0 0 / 0.25),
    0 10px 30px oklch(0% 0 0 / 0.25);
  border-radius: 16px;
}
@supports not (backdrop-filter: blur(1px)) {
  .glass { background: oklch(25% 0.02 270 / 0.92); }
}
```

The inset top highlight and the thin bright border are what sell it. Keep glass panels few and small. Each one forces the browser to blur what is behind it every frame while scrolling.

## Depth: shadows and light

One shadow looks fake. Real shadows are layered, tight and dark near the object, wide and faint further out.

```css
.card {
  box-shadow:
    0 1px 1px oklch(0% 0 0 / 0.08),
    0 2px 4px oklch(0% 0 0 / 0.08),
    0 8px 16px oklch(0% 0 0 / 0.08),
    0 24px 48px oklch(0% 0 0 / 0.08);
}
```

- Tint shadows with the background hue instead of pure black. A shadow on a blue page is dark blue.
- Keep one light direction across the whole site. Light from above means highlights on top edges and shadows below.
- On dark themes shadows barely show. Use lighter surface colors for elevation and a 1px top highlight (`inset 0 1px 0 rgb(255 255 255 / 0.06)`).
- Define three or four elevation levels as variables and reuse them.

Glow: a blurred copy behind the element, not a huge box-shadow spread.

```css
.glow { position: relative; }
.glow::before {
  content: ""; position: absolute; inset: 0; z-index: -1;
  background: inherit; filter: blur(24px); opacity: 0.6; border-radius: inherit;
}
```

Gradient border:

```css
.gborder {
  border: 1px solid transparent;
  background:
    linear-gradient(var(--surface), var(--surface)) padding-box,
    linear-gradient(135deg, #ff7a59, #7a5cff) border-box;
}
```

## Patterns

Dot grid and line grid from gradients, faded at the edges with a mask so they do not look like graph paper.

```css
.dots {
  background-image: radial-gradient(oklch(100% 0 0 / 0.15) 1px, transparent 1px);
  background-size: 24px 24px;
  mask-image: radial-gradient(ellipse at center, black 30%, transparent 75%);
}
.lines {
  background-image:
    linear-gradient(oklch(100% 0 0 / 0.06) 1px, transparent 1px),
    linear-gradient(90deg, oklch(100% 0 0 / 0.06) 1px, transparent 1px);
  background-size: 48px 48px;
}
```

Spotlight that follows the cursor: set `--x` and `--y` from a `pointermove` listener and use `radial-gradient(600px at var(--x) var(--y), rgb(255 255 255 / 0.06), transparent 60%)`.

## Paper, print and material

Paper with real surface relief, using SVG lighting:

```html
<svg width="0" height="0" aria-hidden="true">
  <filter id="paper" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="5" result="noise"/>
    <feDiffuseLighting in="noise" lighting-color="#fff" surfaceScale="2">
      <feDistantLight azimuth="45" elevation="60"/>
    </feDiffuseLighting>
  </filter>
</svg>
```

Apply it to a fixed-size decorative element, or better, render it once, screenshot it and ship it as a compressed image. Live lighting filters on a full page are slow.

Print effects:
- Misregistration: duplicate text in a second color offset by 1 to 2px with `mix-blend-mode: multiply`.
- Halftone: `radial-gradient` dots at a small `background-size` with `mix-blend-mode: multiply` over an image, plus `filter: contrast()` on the parent.
- Duotone image: greyscale the image, then overlay a color layer with `mix-blend-mode: multiply` and another with `screen`.
- Rough edges: an `feTurbulence` plus `feDisplacementMap` filter with a small scale (2 to 4) on headings or shapes.

Textured text:

```css
.textured-text {
  background: url(texture.webp) center / cover, linear-gradient(#fff, #bbb);
  -webkit-background-clip: text; background-clip: text; color: transparent;
}
```

## Blend modes

- `multiply` darkens. Ink on paper, shadows, texture on light backgrounds.
- `screen` lightens. Light leaks and glows on dark backgrounds.
- `overlay` and `soft-light` add contrast. Grain on mid-tones.
- `difference` inverts against what is behind. Cursor followers and nav text that must stay visible over anything.
- `color-dodge` gives intense highlights. Use sparingly.

Put `isolation: isolate` on the container so a blend mode only affects that section and not the whole page.

## Performance and accessibility

- Prefer baked images and tiled backgrounds over live `filter` and `backdrop-filter`.
- Never put `filter: blur()` on an element larger than it needs to be. Blur cost scales with area and radius.
- Animate `transform` and `opacity` only. Animating `background-position`, `filter` or `box-shadow` repaints.
- Fixed full-screen overlays need `pointer-events: none`.
- Respect `prefers-reduced-motion` (stop animated grain and moving gradients) and `prefers-reduced-transparency` (make glass opaque).
- Re-check text contrast (4.5 to 1 for body text) after every overlay.
- Test on a mid-range phone, in Safari as well as Chrome. `backdrop-filter` and blend modes behave differently there.

## Recipes by mood

- Editorial paper: off-white background (not #fff), multiply grain at 10 percent, serif headings, hairline rules, no shadows, one ink accent color.
- Dark tech: near-black with a slight hue, mesh gradient glow behind the hero, faded line grid, gradient borders, fine grain to remove banding.
- Soft glass: saturated mesh background, two or three glass panels, layered soft shadows, large radii.
- Retro print: limited three-color palette, halftone images, misregistered headings, heavy grain, hard offset shadows (`4px 4px 0 #000`).
- Luxury: deep color, very fine grain, thin metallic gradient lines, lots of empty space, slow motion.

## Review checklist

1. Is there one clear material story?
2. Would the page still read well with every texture removed? Texture should not be hiding weak layout.
3. Does body text pass contrast?
4. Does scrolling stay smooth on a phone?
5. Do reduced motion and reduced transparency settings work?
6. Is any gradient banding or tile seam visible?
7. Is there one consistent light direction?