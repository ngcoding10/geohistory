---
name: "static-site-builder"
description: "Plan, structure and ship static websites on GitHub Pages: site architecture, reusable layout without a build step, content as data, search and filtering, multi-page navigation, custom domains, deployment and common Pages failures. Use whenever starting a new website, adding pages or features to one, deciding between plain HTML and a framework like Astro, or when a GitHub Pages site will not deploy or shows 404s."
---

# Static site builder

This skill covers the structure and delivery of a website: how the files are organized, how content is managed, and how it gets online and stays working. Look and feel belongs to `frontend-design`, animation to `web-motion-and-scroll`, and the pre-launch check to `web-quality-audit`. The default target is a static site on GitHub Pages built with Claude Code, because that is what this user normally builds.

## 1. Plan before building

For a new site, settle these first and confirm with the user if they are not obvious from the request:

- Purpose and audience: what a visitor should understand or do within ten seconds of arriving.
- Pages: list them. Most small sites need three to six. Draw the navigation from that list.
- Content: what exists already (text, images, data) and what must be written. Use the user's real content. Do not fill a site with invented facts, people, testimonials or statistics. Mark anything that is a placeholder clearly so it cannot ship by accident.
- What will change over time, and who will update it. This decides the structure in section 3.

For an existing site, read the repository first and follow its conventions. Do not restructure or change stack unasked.

## 2. Choose the stack by need

Start with the simplest option that fits and say why.

- Plain HTML, CSS and JavaScript with no build step: best for sites of a few pages, single-page projects, and anything the user wants to edit directly. Nothing to install, nothing to break, works on GitHub Pages as is.
- Plain files plus content in JSON: best when there is a list of similar items (recipes, projects, events, team members) that needs filtering or search. Pages render from the data file with a small script.
- A static site generator such as Astro or Eleventy: worth it when there are many pages sharing layouts, content written in Markdown, or a blog. It needs Node, a build step and a deploy workflow. Recommend it when repeated hand-edited pages are becoming a burden, not before.
- A JavaScript app framework: only when the site is really an application with heavy client-side state.

When using any framework or generator, check its current documentation for setup and deploy steps instead of relying on memory, since these change between versions.

## 3. Structure for a no-build site

```
index.html
about.html
css/styles.css
js/main.js
data/items.json
assets/images/
assets/fonts/
404.html
favicon.svg
```

- One stylesheet with design tokens (colors, type scale, spacing, radii, motion timings) as CSS custom properties at the top. Every page uses the tokens, so the site stays consistent and a restyle is one edit.
- Shared header and footer: with no build step, either keep them as small duplicated blocks and update all pages together, or define them once as a custom element in JavaScript. Use the custom element approach when there are more than about four pages. Keep the navigation links in real HTML where possible so they work without JavaScript and are visible to search engines.
- Mark the current page in the navigation with `aria-current="page"`.
- JavaScript as ES modules with `type="module"`. Remember that modules do not load from `file://`, so preview with a local static server.
- Lowercase file and folder names with hyphens, no spaces.

## 4. Content as data

When a site shows a collection:

- Keep the items in one JSON file with a consistent set of fields. Adding an item is then one edit in one place, which the user can do without touching layout code.
- Render cards and detail views from the data. Build DOM nodes or use `textContent` for anything that comes from data, and avoid inserting raw strings as HTML.
- Filtering and search run in the browser over the loaded data. Reflect the current filters in the URL query string so views can be linked and the back button works.
- Show a clear empty state when nothing matches and a clear error if the data fails to load.
- For detail pages on a static host, either generate one HTML file per item or use a single page that reads an id from the query string. The second is simpler, and the first is better for search engines and link previews. Say which was chosen and why.
- For larger collections, load images lazily and render in batches.

## 5. Forms and dynamic needs on a static site

A static site has no server. Options, simplest first: a `mailto:` link, an embedded form from a service the user already uses, or a third-party form endpoint. Never put private API keys in client-side code or in the repository, since everything on GitHub Pages is public. If a feature truly needs a server or a secret, say so and explain the options instead of working around it insecurely.

## 6. Git and GitHub workflow

- Commit in small steps with clear messages. Work on a branch for larger changes when the user wants review before publishing.
- Do not commit secrets, large source files or dependency folders. Add a `.gitignore`.
- Include a short README: what the site is, how to preview it locally, how to add content, how it deploys.
- Only commit and push when the user asks, and confirm before any push that publishes to the live site.

## 7. Deploying on GitHub Pages

- Pages can serve from a branch (root or `/docs`) or from a GitHub Actions workflow. Plain sites use the branch option. Sites with a build step use an Actions workflow that builds and publishes the output folder. Check the current GitHub documentation for exact settings and workflow syntax.
- A project site lives at `username.github.io/repo-name/`. Use relative paths for every link, script, stylesheet, image and fetch. Absolute paths starting with a slash point at the domain root and will 404. This is the most common Pages failure.
- File names are case sensitive on the server. `Logo.PNG` and `logo.png` are different files even if the local machine treats them as the same.
- Add an empty `.nojekyll` file if any folder or file starts with an underscore, or if Jekyll processing causes problems.
- Provide a `404.html`.
- A custom domain needs a `CNAME` file in the published root and DNS records at the registrar. After setting it up, enable HTTPS enforcement. When switching to a custom domain, paths change from the project subpath to the root, so recheck links.
- Changes can take a minute or two to appear, and browsers cache. Verify with a hard refresh or a private window before debugging further.

## 8. When it does not deploy

Work through this in order:

1. Is Pages enabled in the repository settings and pointed at the right branch and folder?
2. Did the Actions run or Pages build fail? Read the log.
3. Is there an `index.html` at the root of the published folder?
4. Is the page blank with console errors? Check for absolute paths, wrong case and module loading errors.
5. Styles or images missing? Same causes: paths and case.
6. Old version showing? Caching or the build has not finished.

Report the actual cause found, not a list of possibilities.

## 9. Finish

Before calling a site done, run the checks in `web-quality-audit`, preview at phone and desktop widths, and tell the user what was verified in a browser and what was not. Summarize the structure, how to add content, and how to publish updates.