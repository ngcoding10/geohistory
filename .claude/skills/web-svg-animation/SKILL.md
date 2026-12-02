---
name: "web-svg-animation"
description: "Animate SVG and vector graphics on websites: logos that draw themselves, animated icons, path morphing, motion along a path, animated illustrations, gradients and masks, loaders, and choosing between hand-coded SVG, Lottie and Rive. Use whenever a logo, icon, illustration or diagram should move, or when an SVG animation is broken, blurry or janky."
---

# Web SVG animation

SVG is the best format for animated logos, icons, diagrams and simple illustrations: it is sharp at any size, small, styleable with CSS and can be written entirely in code with no asset files. This skill covers making and animating it. Page-level motion (scroll, load sequences) is in `web-motion-and-scroll`, and the reasoning about timing and easing is in `motion-principles-and-review`. The default target is a static site with no build step.

## 1. Choose the approach

- Hand-coded inline SVG with CSS: logos, icons, loaders, line drawings, simple diagrams. No dependencies. Start here.
- Inline SVG with a little JavaScript (Web Animations API, or GSAP if already on the page): sequenced or interactive pieces, motion along paths, anything needing a timeline. GSAP has plugins for drawing and morphing, so check its current documentation and licence terms before using them.
- Lottie: an animation exported by a designer from a motion tool, or a complex character or illustration loop that would be painful to hand-code. It needs a player script and a JSON file. Good for decorative loops such as empty states and success checks.
- Rive: interactive vector animation with states that respond to hover, click or data, such as an animated toggle or a mascot that follows the cursor. It needs a runtime and a file made in the Rive editor.

Do not reach for Lottie or Rive when twenty lines of SVG and CSS would do. Both need assets that are normally authored in separate design tools. If the user has no such file, either hand-code the animation or tell them what tool the asset would come from. When using either runtime, check current documentation for the right package and loading method.

## 2. Prepare the SVG

Most SVG animation problems come from the file, not the animation.

- The SVG must be inline in the HTML for CSS and JavaScript to reach its parts. An SVG loaded through an `img` tag or as a CSS background cannot be animated from the page, though animation written inside the file still plays.
- Always set a `viewBox`, and let CSS control the rendered size.
- Give every part that will animate its own element with a clear class or id. Group related parts in `g` elements.
- Clean exported files: remove editor metadata, empty groups, inline styles that will fight CSS, and excessive decimal precision. Keep ids unique across the page, since gradients and masks reference them.
- Use `currentColor` for fills and strokes on icons so they inherit text color and theme changes.
- Add `role="img"` with a `title` or `aria-label` for meaningful graphics, and `aria-hidden="true"` for decorative ones.

## 3. Transforms on SVG elements

This is the most common source of bugs. By default, SVG elements rotate and scale around the top-left of the SVG canvas, not their own center. Set:

```
transform-box: fill-box;
transform-origin: center;
```

on any element that should rotate or scale around itself. Animate with CSS `transform` rather than the SVG `transform` attribute, so the two do not overwrite each other. If an element already has a transform attribute from the export, wrap it in a group and animate the group.

## 4. Techniques

Line drawing (a logo or signature that draws itself):

- Works on strokes, not fills. Set `stroke-dasharray` and `stroke-dashoffset` to the path length, then animate the offset to zero.
- Setting `pathLength="1"` on the path normalizes the length, so the dash values are simply 1 and no measuring script is needed.
- For a filled logo, draw the outline first, then fade the fill in.
- Stagger multiple paths, and ease out so the line decelerates at the end.

Morphing between shapes:

- Animating the `d` attribute directly only works cleanly when both paths have the same number and type of commands. Design both shapes with matching points, or use a morphing library when shapes differ.
- Simple icon changes (menu to close, play to pause) are usually better done by moving and rotating separate lines than by morphing.

Motion along a path:

- CSS `offset-path` with `offset-distance` moves an element along a path and can rotate it to follow the direction. Check current browser support, and fall back to a static position.

Animated icons:

- Keep them short, 200 to 400 ms, triggered by hover, focus or state change, and play once.
- Animate one idea per icon: the bell swings, the arrow nudges, the heart pops.
- Toggle with a class or `aria-pressed` so the animation reflects real state.

Reveals and masks:

- `clipPath` gives hard-edged reveals and is cheap. `mask` gives soft edges and costs more.
- Animate the mask shape's transform to wipe an illustration into view.

Gradients, color and filters:

- Color and opacity transitions on fills and strokes are cheap.
- Moving a gradient is done by animating its transform or stop offsets.
- SVG filters such as blur, turbulence and displacement produce striking effects (glow, liquid, grain) but are expensive to animate. Use them on small areas, test on a phone, and prefer animating a static filtered element's opacity or transform over animating the filter values.

Loaders and loops:

- Rotate, pulse or draw in a loop with CSS keyframes. Make the loop seamless by matching first and last frames.
- Pause loops that are off screen.

Illustrations:

- Bring a static illustration to life with a few small independent loops: a float, a blink, a sway, drifting clouds. Give each a different duration so they do not move in unison.

## 5. Performance

- Transform and opacity are the cheap properties. Animating path data, stroke dashes, filters and masks repaints the graphic every frame, which is fine for small icons and costly for large detailed artwork.
- Reduce path complexity before animating. Fewer points means faster painting.
- Avoid animating many elements with filters or large blurred shadows.
- For hundreds of moving shapes, use canvas instead of SVG.
- Keep decorative SVG animation off the main content's loading path.

## 6. Accessibility

- Respect `prefers-reduced-motion`: show the final state of a draw-on, stop loops, and keep any state-change feedback as a simple fade.
- Never put essential information only in an animation. The static end state must carry the meaning.
- Avoid fast flashing.
- Animated icons that act as buttons still need a text label for screen readers.

## 7. Originality

Draw original logos, icons and illustrations. Do not recreate an existing company's logo, a known character or a recognizable artwork as SVG, including altered versions. A person's own logo or artwork that they supply is fine to animate.

## 8. Verify

Render the page and watch the animation at small and large sizes and at phone width. Check: elements rotate and scale around the right point, lines draw fully with no leftover gap or dash, nothing jumps on the first frame, loops are seamless, colors follow the theme, the reduced-motion state is complete, and it runs smoothly with CPU throttling. If the page cannot be rendered in the current environment, say so and list these checks. SVG coordinates written without viewing them are often wrong, so ask the user to look.