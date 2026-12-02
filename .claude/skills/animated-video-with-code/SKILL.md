---
name: "animated-video-with-code"
description: "Make animated videos from code: explainer and lesson videos, math and physics animations in the Manim style, game trailers, project promos, title sequences, animated charts and kinetic text, rendered to MP4 or GIF. Use whenever the user wants a video, animation clip, trailer, animated explanation or presentation video, including school video assignments."
---

# Animated video with code

A video made from code is reproducible, editable line by line and needs no editing software. This skill covers planning one, choosing the tool, building it and checking the result. Motion reasoning (timing, easing, staging) is in `motion-principles-and-review`. This skill is about producing a finished file.

## 1. Plan before any code

A video is judged on whether it communicates, so settle the content first. Confirm with the user if these are not clear from the request:

- Purpose and audience: who watches it and what they should understand or feel at the end.
- Length and format: duration, aspect ratio (16:9 for presentations and desktop video, 9:16 for phone video, 1:1 for some feeds), resolution and frame rate. For an assignment, follow the stated requirements exactly.
- Narration: voiced by the user, on-screen text only, or silent. If the user will record their own voice, the animation must be timed to their script, so get or write the script first.
- Style: colors, fonts and mood. Reuse a project's existing style guide when there is one.

Then write a short storyboard as a table: scene number, duration, what is on screen, what moves, and the narration or text for that scene. Keep one idea per scene. Show the storyboard to the user before building anything longer than about 30 seconds, since changing a plan is cheap and re-rendering is not.

## 2. Choose the tool

Check what is installed in the environment and what the user can run. Use the simplest tool that fits, and check its current documentation for installation and API details instead of relying on memory, since these tools change between versions.

- Manim (Python): mathematical and scientific explanation. Equations that transform step by step, graphs, vectors, geometry, coordinate systems, physics diagrams. Best for lessons and anything with formulas. Needs Python, a LaTeX install for typeset math, and ffmpeg.
- Remotion (React): designed, branded video with scenes, text, images, charts and UI. Trailers, promos, title sequences, captioned clips. Needs Node and a React project. Check its current licence terms for the user's situation.
- HTML and CSS or canvas, captured to video with a headless browser: good when the animation already exists as a web page or game, or when the user knows web code and wants no new framework. Drive time explicitly frame by frame instead of recording in real time, so the output is smooth and deterministic.
- ffmpeg alone: assembling image sequences, trimming, joining clips, adding audio, converting to GIF or other formats.

For a game trailer, capture real gameplay from the game itself with a scripted input run, and use the video tool for titles and cuts.

## 3. Build

- Structure the project as one file or function per scene, with shared constants for colors, fonts, sizes and timing. Scenes can then be rendered and fixed one at a time.
- Render low resolution and low frame rate while iterating, and render final quality once at the end.
- Make everything deterministic. Seed any randomness so each render is identical.
- Keep all text inside safe margins, large enough to read on a phone, and on screen long enough to read twice at normal speed.
- Time to the narration. If there is a voice track or script, derive scene durations from it. As a rough guide, spoken English runs around 140 to 160 words per minute, so estimate from word count and then adjust to the real recording.
- Leave a short hold at the start and end, and between ideas.

## 4. Explanation videos (math, physics, lessons)

These have their own rules, because the goal is understanding.

- Build up, do not dump. Show one new element at a time, in the order it is spoken. Never put a full derivation on screen at once.
- Transform, do not replace. When an equation changes, animate the terms that move so the viewer can follow what happened. Keep unchanged parts still.
- Define every symbol when it first appears, with a label on the diagram pointing at the thing it stands for. Keep notation, colors and names identical throughout. A color assigned to a quantity stays that quantity's color everywhere.
- Connect symbols to the picture. Show the physical situation, then the diagram, then the math, and link them visually, for example by highlighting a vector while its term in the equation is highlighted.
- Say why before how. Each step should be motivated by what is being looked for and what the result will mean physically.
- Pause after each result. Box or highlight it and hold.
- Keep diagrams honest: correct directions, sensible proportions, labeled axes with units.
- Check the content. Recompute every number, verify every algebra step and unit, and confirm the final answer independently, by running the calculation in code where possible. A polished animation of a wrong derivation is worse than none. If something in the user's own working looks wrong, say so before animating it.

For a school assignment, the user's own reasoning and voice are the point. Animate their explanation and check it. Do not replace their work with a different solution without telling them.

## 5. Promo, trailer and title videos

- Hook in the first two seconds. Lead with the most striking visual, not a logo.
- Cut on action and keep shots short, roughly one to three seconds each for a trailer.
- Use text sparingly: a few words per card, large, high contrast.
- If there is music, cut to its beat. Only use audio the user has the right to use. Do not add copyrighted music, footage or characters. Synthesized or user-supplied audio is fine.
- End on the name and one clear next step.
- Show real footage of the actual product or game, so the video represents it honestly.

## 6. Audio

- Add narration and music as separate tracks, with music well below voice.
- If the user will record narration later, deliver the video with timing notes per scene, or a script with timestamps.
- Add captions when there is speech. Burn them in or supply a subtitle file.
- Do not generate a voice imitating a real person.

## 7. Export

- MP4 with H.264 video and AAC audio plays almost everywhere. Use a standard pixel format for compatibility, and check current recommended ffmpeg settings if unsure.
- Match resolution and frame rate to where it will be shown. 1080p at 30 frames per second suits most uses, and 60 suits fast motion.
- GIF only for short silent loops, since files are large and colors limited. Prefer a looping MP4 or WebM where the destination allows.
- Keep file size reasonable for the destination's upload limits.

## 8. Verify by watching

A render that completes is not proof the video is right. After rendering:

- Confirm the file exists and check its duration, resolution, frame rate and audio track with ffprobe.
- Extract frames at regular intervals and at every scene change, and look at them. A contact sheet of thumbnails catches most problems quickly.
- Check: text inside the frame and readable, nothing overlapping, no blank or frozen stretches, elements not cut off, colors and labels consistent, equations rendered correctly, transitions landing on the right frames, total length within the requirement.
- For explanation videos, re-read every on-screen equation and number against the checked working.

Fix and re-render until the frames are right. Send the user the final file. Then say plainly what could not be checked from still frames, mainly pacing, how the motion feels and how it fits with audio, and ask them to watch it through once. If rendering is not possible in the current environment, deliver the project code with exact render instructions and say that the output is unverified.