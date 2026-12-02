---
name: "web-visual-system"
description: "Build the visual system of a website: type scale and font pairing, fluid sizing, spacing and grid, OKLCH color palettes, dark mode, design tokens, hierarchy and hero composition. Use whenever starting a site's look, when pages look amateur, inconsistent or cramped, or when choosing fonts and colors."
---

# Web visual system

Animation and texture cannot rescue a page with weak type, random spacing and unconsidered color. Most of what makes a site look expensive is a small set of decisions applied consistently. This skill sets those decisions up as CSS variables first, then builds pages from them.

## Order of work

1. Content and hierarchy: what is the one thing each screen says?
2. Type: fonts, scale, line length.
3. Spacing and grid.
4. Color.
5. Components built only from the tokens above.
6. Then texture, motion and 3D.

If a page looks wrong, debug in that same order. A color problem is often a hierarchy problem.

## Tokens

Put every design decision in one block of custom properties. Pages never use raw values.

```css
:root {
  /* type */
  --font-display: "Fraunces", Georgia, serif;
  --font-body: "Inter", system-ui, sans-serif;
  --font-mono: "JetBrains Mono", ui-monospace, monospace;
  --step--1: clamp(0.83rem, 0.8rem + 0.15vw, 0.9rem);
  --step-0: clamp(1rem, 0.95rem + 0.25vw, 1.125rem);
  --step-1: clamp(1.25rem, 1.15rem + 0.5vw, 1.5rem);
  --step-2: clamp(1.56rem, 1.35rem + 1vw, 2.1rem);
  --step-3: clamp(1.95rem, 1.55rem + 2vw, 3rem);
  --step-4: clamp(2.44rem, 1.7rem + 3.7vw, 4.5rem);
  --step-5: clamp(3.05rem, 1.6rem + 7vw, 7rem);
  /* space */
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem; --space-4: 1rem;
  --space-5: 1.5rem; --space-6: 2rem; --space-7: 3rem; --space-8: 4rem;
  --space-9: 6rem; --space-10: 8rem;
  --section: clamp(4rem, 10vw, 9rem);
  --gutter: clamp(1rem, 4vw, 3rem);
  --measure: 65ch;
  --max: 75rem;
  /* shape */
  --radius-s: 6px; --radius-m: 12px; --radius-l: 24px;
  /* color: see below */
}
```

The font names above are examples. Choose fonts for the project.

## Typography

Type is most of the design on most pages.

Choosing fonts:
- Two families at most: one with personality for headings, one quiet and readable for body. A third (mono) only for code or labels.
- Pair by contrast, not similarity. Serif display with sans body, or a wide heavy sans with a neutral sans. Two similar sans fonts look like a mistake.
- The display font carries the personality of the site. The default system or most common free sans in everything is the main reason sites look generic.
- Check that the font has the weights and characters needed (accents, other scripts) before committing.

Scale:
- Use a ratio so sizes relate. 1.2 for dense interfaces, 1.25 for general sites, 1.333 or more for dramatic editorial pages.
- Sizes scale with the viewport through `clamp()`, as in the tokens. No breakpoint font sizes.
- Be brave at the top. Hero headings at 4 to 7rem on desktop with tight leading look intentional. A 2rem hero heading looks timid.

Setting text:
- Body line height 1.5 to 1.7. Headings 1.0 to 1.2. Bigger text needs tighter leading.
- Line length 45 to 75 characters. Set `max-width: var(--measure)` on paragraphs. Full-width paragraphs are the most common amateur tell.
- Large headings get negative letter spacing (about -0.02em to -0.04em). Small uppercase labels get positive spacing (0.05em to 0.12em).
- `text-wrap: balance` on headings and `text-wrap: pretty` on paragraphs.
- Body text at least 16px. Never light grey on white.
- Left align long text. Center only short headings and brief intro lines.
- Use real typographic characters: curly quotes, proper apostrophes.
- Create hierarchy with size, weight and color together, using as few distinct styles as possible. Five or six text styles cover a whole site.

Loading:
- Self-host WOFF2 files, subset if possible. Variable fonts give every weight in one file.
- `font-display: swap`, and preload the one or two files used above the fold.
- Pick a fallback with similar proportions and adjust with `size-adjust` so the page does not jump when the font arrives.

## Spacing and layout

- Every margin, padding and gap comes from the spacing scale. Random values like 13px or 37px are what make a page look off without anyone knowing why.
- Proximity shows relationship. Space inside a group is smaller than space between groups. A heading sits closer to the text it introduces than to the text above it.
- Be generous between sections (`--section`). Cramped pages look cheap, and whitespace is the cheapest luxury signal there is.
- Use `gap` on flex and grid containers instead of margins on children.
- One content width and one gutter for the whole site:

```css
.wrap { width: min(100% - 2 * var(--gutter), var(--max)); margin-inline: auto; }
```

- A 12-column grid for page layout, with content spanning columns:

```css
.grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: var(--gutter); }
```

- Responsive card grids without media queries:

```css
.cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr)); gap: var(--space-6); }
```

- Align everything to something. Count the distinct left edges on a screen. Fewer is better.
- Break the grid deliberately once or twice (an image bleeding off the edge, an oversized heading overlapping a picture). Symmetric centered stacks on every section are the template look.
- Design the phone layout as its own composition, not a squeezed desktop.

## Color

Work in OKLCH. Lightness in OKLCH matches what the eye sees, so palettes stay even and contrast is predictable.

`oklch(L C H)`: L is lightness from 0 to 100 percent, C is chroma (colorfulness, roughly 0 to 0.37), H is hue angle in degrees.

Building a palette:
1. Neutrals: 8 to 10 steps of one hue with very low chroma (0.005 to 0.03). Tinted neutrals look designed. Pure grey looks default. Avoid pure #000 and #fff for large areas.
2. One brand color with a few lightness steps.
3. At most one accent, used rarely, for the thing that must be noticed.
4. Status colors (success, warning, error) only if the site needs them.

The 60/30/10 rule: about 60 percent neutral background, 30 percent secondary surfaces and text, 10 percent brand and accent. Color loses force when it is everywhere.

Name tokens by role, not by color, so themes can swap them:

```css
:root {
  --bg: oklch(98% 0.01 85);
  --surface: oklch(100% 0 0);
  --text: oklch(22% 0.02 270);
  --text-muted: oklch(48% 0.02 270);
  --border: oklch(90% 0.01 85);
  --brand: oklch(55% 0.2 265);
  --brand-contrast: oklch(98% 0.01 265);
  --accent: oklch(72% 0.19 45);
  color-scheme: light dark;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: oklch(16% 0.02 270);
    --surface: oklch(21% 0.02 270);
    --text: oklch(94% 0.01 270);
    --text-muted: oklch(70% 0.02 270);
    --border: oklch(30% 0.02 270);
    --brand: oklch(72% 0.16 265);
    --brand-contrast: oklch(16% 0.02 265);
  }
}
```

Dark mode is not an inversion:
- Background is a dark tinted color, not black. Text is off-white, not white.
- Elevated surfaces get lighter, since shadows barely show.
- Lower the chroma and raise the lightness of brand colors so they do not vibrate.
- If there is a manual toggle, set a `data-theme` attribute on the root, store the choice, and apply it in an inline script in the head to avoid a flash.

Contrast: 4.5 to 1 for body text, 3 to 1 for large text and interface elements. Check muted text and text on brand color buttons specifically, since those fail most often.

Derive states instead of inventing colors: `color-mix(in oklch, var(--brand), black 12%)` for hover.

## Hierarchy and composition

- Each screen has one primary element, a few secondary ones and everything else quiet. Squint at the page. If nothing stands out, or everything does, hierarchy is broken.
- One primary button per view. Other actions are secondary or text links.
- Make important things bigger, heavier, higher contrast or surrounded by more space. Use one or two of those, not all four.
- De-emphasize instead of emphasizing. Muting secondary text often works better than making the heading louder.
- Hero section: one clear statement, one supporting line, one action, one strong visual. The visitor should know what the site is within about three seconds.
- Vary section rhythm down the page: full-bleed image, narrow text column, wide grid, big quote. Repeating the same block layout reads as a template.
- Images: one consistent treatment across the site (same crop ratio, same color grade, same corner radius). Mixed stock photo styles break a site faster than anything else.
- Consistent radius, border weight and icon style everywhere. Pick one icon set with one stroke width.

## Details that separate finished from unfinished

- Every interactive element has hover, focus-visible, active and disabled states.
- Focus rings are visible and styled, not removed.
- Empty, loading and error states are designed.
- Favicon, page titles and link preview image exist.
- No orphaned single words on the last line of headings.
- Optical alignment: icons next to text and text inside buttons usually need a 1px nudge.
- Touch targets at least 44px.

## Why it looks cheap: diagnosis list

1. Default font everywhere and a timid type scale.
2. Paragraphs running the full width of the screen.
3. Inconsistent spacing with no scale.
4. Too many colors, or pure black on pure white with a saturated primary.
5. Everything centered and every section built the same way.
6. No clear primary element per screen.
7. Cramped sections with no breathing room.
8. Mixed image styles, icon sets or corner radii.
9. One heavy generic drop shadow on every card.
10. Missing states and details.

Fix from the top of the list down. The first three account for most of the problem on most sites.