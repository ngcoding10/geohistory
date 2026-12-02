---
name: "web-motion-and-scroll"
description: "Animation and interaction for websites: page-load sequences, scroll reveals, parallax, pinned scroll storytelling, hover and micro-interactions, page transitions, animated backgrounds. Use whenever a site should feel alive, cinematic or polished, when adding GSAP or CSS animation, or when animations stutter or feel cheap."
---

# Web motion and scroll

Motion is what separates a site that feels designed from one that feels like a template, and it is also the fastest way to make a site feel cheap, slow or annoying. This skill covers when to animate, how, and how to keep it smooth. Visual direction (type, color, layout) belongs to the `frontend-design` skill. The default target is a static site in plain HTML, CSS and JavaScript with no build step, hosted on GitHub Pages, because that is what this user normally builds. The same principles apply in React or Astro.

## 1. Decide the motion budget first

Before writing any animation, decide what role motion plays on this site and say it in a sentence. Three levels:

- Quiet: content sites, tools, anything people read or use repeatedly. Fast fades and small movements on load and hover. Nothing scroll-driven.
- Expressive: portfolios, club and project sites, landing pages. A composed load sequence, scroll reveals, one or two signature moments.
- Cinematic: a single story or showcase page. Pinned sections, scroll-scrubbed sequences, layered parallax.

Pick the lowest level that serves the page. One or two memorable moments beat motion on everything. If every element animates, nothing stands out and the page feels slow.

## 2. Choose the tool

Use the simplest tool that does the job, in this order:

1. CSS transitions and keyframes for hover states, simple entrances and loops. No JavaScript needed.
2. `IntersectionObserver` adding a class when an element enters the viewport, for scroll reveals. A few lines, no library.
3. Native CSS scroll-driven animations (`animation-timeline`) for progress bars and simple parallax, as a progressive enhancement, since support varies by browser. Check current support before relying on it.
4. GSAP with ScrollTrigger when the page needs timelines, pinning, scrubbing or sequenced choreography. Load it from a CDN with a pinned version on a no-build site. Check the current documentation for API and licence details instead of relying on memory, since both have changed over time.

Do not add a library for something CSS can do. Do not add smooth-scroll libraries that replace native scrolling unless the user asks, since they often break accessibility, anchor links and trackpads.

## 3. Rules that make motion look good

- Easing: never linear for interface motion. Ease out for things entering (fast start, gentle stop), ease in for things leaving, ease in-out for things moving between two points. Use a slightly stronger curve than the CSS default for a more deliberate feel.
- Duration: 150 to 250 ms for hover and small feedback, 300 to 600 ms for entrances, up to about a second for large hero moments. Longer than that feels sluggish.
- Distance: small. Entrances move 12 to 40 pixels, not across the screen.
- Stagger: reveal groups of items one after another with 40 to 100 ms between them, and cap the total so a long list does not take seconds.
- Sequence the page load: background, then heading, then supporting text, then call to action. A composed order reads as intentional.
- Consistency: define a small set of durations and easings as CSS custom properties and use only those.
- Animate once. Scroll reveals should not replay every time the element re-enters the viewport.

## 4. Patterns

- Load sequence: set the hidden state in CSS under a class that JavaScript adds to the root element, so content is visible if scripts fail, then stagger elements in.
- Scroll reveal: fade and rise as sections enter, triggered when about 15 to 20 percent visible.
- Text reveal: split a heading into lines or words wrapped in overflow-hidden containers and slide each up. Keep the original text available to screen readers with an `aria-label` on the heading.
- Parallax: move background layers slower than content by a small factor using transforms. Subtle works better than dramatic. Disable on small screens.
- Pinned storytelling: pin a section while scroll progress drives a timeline (GSAP ScrollTrigger with scrub). Keep each pin short, show progress, and never trap the reader for more than a couple of screen heights.
- Horizontal scroll sections: only for content that is naturally a sequence, and with a clear cue.
- Hover and focus: every interactive element responds within 100 ms through color, underline, lift or scale. Give keyboard focus the same treatment as hover.
- Magnetic buttons, cursor followers and tilt cards: use at most one of these on a site, and only on pointer devices.
- Page transitions: the View Transitions API can cross-fade between pages on a multi-page static site with a few lines. Treat it as an enhancement and check current browser support.
- Ambient backgrounds: slow gradients, grain or a small canvas piece. Pause them when off screen or when the tab is hidden.

## 5. Performance

- Animate only `transform` and `opacity`. Animating width, height, top, left, margin or box-shadow forces layout or paint every frame and causes stutter.
- Avoid animating `filter: blur` and large shadows on big elements.
- Use `will-change` sparingly, only on elements about to animate, and remove it afterwards.
- Never run work in a raw scroll event listener. Use `IntersectionObserver`, ScrollTrigger, or `requestAnimationFrame` with passive listeners.
- Reserve space for anything that loads or animates in so the layout does not shift.
- Lazy-load heavy media below the fold, and do not autoplay large video on mobile data.
- Test with CPU throttling and on a phone. Smooth on a laptop proves little.

## 6. Accessibility and respect for the reader

- Honor `prefers-reduced-motion`. Under it, remove parallax, pinning, large movement and autoplay, and keep simple fades or no animation. This is required, not optional, since motion can make some people ill.
- Never hijack scroll speed or direction. The reader stays in control.
- Content must be readable without waiting for an animation and must be present if JavaScript fails.
- Nothing flashes more than three times per second.
- Autoplaying or looping motion longer than five seconds needs a way to pause.
- Keep focus order and keyboard navigation working through pinned and animated sections.

## 7. Verify

Load the page and watch it, at desktop and phone widths, with a fresh load and while scrolling fast and slow in both directions. Check: no flash of unstyled or hidden content, no layout shift, no stutter, reveals fire once, pinned sections release cleanly, anchor links still land correctly, and the reduced-motion version is complete and usable. If the page cannot be rendered in the current environment, say so and list these checks for the user. Motion cannot be judged from code alone.