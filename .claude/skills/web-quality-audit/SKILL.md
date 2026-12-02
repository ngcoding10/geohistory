---
name: "web-quality-audit"
description: "Audit and fix a website's quality before publishing: loading speed and Core Web Vitals, accessibility, SEO and link previews, mobile layout, broken links and browser errors. Use whenever a site is about to go live or be shared, when it is slow, fails on phones, does not show up or preview well in search and social, or when asked to review or polish a site."
---

# Web quality audit

A site can look good on the author's laptop and still be slow on a phone, unusable with a keyboard, invisible to search engines and ugly when its link is pasted into a chat. This skill is the check that catches those before other people see the site. The default target is a static site hosted on GitHub Pages. The checks apply to any site.

## 1. How to run an audit

1. Find out what can be measured. In order of preference: a real browser with Lighthouse or performance tooling, browser automation that can load the page and take screenshots, or reading the source only.
2. Run the checks below across the main page types, not only the home page.
3. Report findings in priority order, separating what was measured from what was inferred by reading code. Never present a guess as a measurement, and never quote a score that was not actually obtained.
4. Fix the highest-impact items first, then re-check.

Thresholds and best practices in this area change. When exact current numbers or tag requirements matter, look them up instead of relying on memory.

## 2. Does it work at all

- No errors in the browser console and no failed network requests.
- No broken internal links, images or anchor links. On GitHub Pages project sites, absolute paths starting with a slash and wrong letter case in file names are the usual causes.
- A custom 404 page exists.
- The site is served over HTTPS with no mixed-content warnings.
- Forms, buttons, filters and menus all do something, and show a clear state when loading, empty or failed.

## 3. Mobile layout

Check at roughly 360, 768 and 1280 pixels wide, by screenshot when possible.

- The viewport meta tag is present.
- No horizontal scrolling at any width. One overflowing element (a wide image, table, code block or long word) is usually the cause.
- Body text is at least 16 pixels and lines are a comfortable length.
- Tap targets are at least about 44 pixels and not crowded.
- The navigation is usable on a phone.
- Nothing important depends on hover.
- The first screen on mobile shows what the site is, not only a giant image or header.

## 4. Speed

The three Core Web Vitals describe what matters to a visitor: how soon the main content appears, how quickly the page responds to input, and whether the layout jumps around while loading.

Main content appears quickly:

- Images are the usual problem. Serve them at the size they are displayed, in a modern compressed format, with `width` and `height` attributes. Lazy-load images below the fold, and do not lazy-load the main hero image.
- Preload the hero image and the main font if they are critical.
- Remove render-blocking resources from the head. Scripts use `defer` or `type="module"`.
- Limit web fonts to one or two families and a few weights, use `font-display: swap`, and prefer self-hosting or system fonts.
- Remove unused libraries, CSS and third-party embeds. Each third-party script costs speed and privacy.

Page responds quickly:

- Avoid long-running JavaScript on load. Defer non-essential work.
- Keep event handlers light, and avoid work in scroll handlers.

Layout stays stable:

- Give images, video, embeds and ad or widget slots reserved dimensions.
- Avoid inserting content above existing content after load.
- Font swaps should not change line heights noticeably.

Record total page weight and request count before and after changes.

## 5. Accessibility

These are the checks that catch most real problems:

- Every page has one `h1` and headings descend in order without skipping levels for styling.
- Use real elements for their purpose: `button` for actions, `a` for navigation, `nav`, `main`, `header`, `footer` for structure, `label` for every form field. Clickable `div` elements are a defect.
- Every meaningful image has descriptive `alt` text, and decorative images have empty `alt`.
- Text contrast meets the WCAG AA ratios, 4.5 to 1 for body text and 3 to 1 for large text. Check light gray text and text over images in particular.
- The whole site works with the keyboard alone: Tab reaches everything in a sensible order, focus is always visible, menus and dialogs can be opened and closed, and nothing traps focus.
- The `html` element has a `lang` attribute.
- Link text describes its destination. Avoid bare click here.
- Information is never conveyed by color alone.
- Motion respects `prefers-reduced-motion`, as in `web-motion-and-scroll`.
- The page remains usable at 200 percent zoom.

Automated tools find only part of accessibility problems. Do the keyboard pass by hand, or tell the user it was not done.

## 6. Search and sharing

- Each page has a unique, specific `title` and a meta description written for a human deciding whether to click.
- Open Graph and Twitter card tags are present: title, description, an absolute URL to a share image of suitable size, and page URL. Without these, a pasted link shows as bare text.
- A favicon exists, and a touch icon for phones.
- A canonical URL is set where the same content is reachable at more than one address.
- `sitemap.xml` and `robots.txt` exist and the sitemap lists real, current pages.
- URLs are readable and stable.
- Content is in the HTML, not only drawn by JavaScript after load, where search matters.
- Structured data is worth adding only where it fits the content, such as recipes, articles, events or organizations. Validate it.
- Headings and copy use the words a person would actually search for. Do not stuff keywords.

## 7. Trust and housekeeping

- No secrets, API keys or private data in the repository or page source. On a public GitHub repo everything is visible, including history.
- External links that open new tabs use `rel="noopener"`.
- The footer says who made the site and how to reach them, where appropriate.
- Any analytics or embedded third parties are disclosed if the audience expects it.
- Dates, names and facts on the site are current.

## 8. Report format

Give a short report:

- What was checked and how (measured in a browser, screenshots, or source only).
- Blocking problems: things that are broken or exclude people.
- Important problems: slow loading, poor mobile layout, missing previews.
- Minor polish.
- What was not checked and why.

For each item give the page, the problem, and the fix. Then offer to apply the fixes in priority order. Do not inflate the result. If the site has serious problems, say so plainly.