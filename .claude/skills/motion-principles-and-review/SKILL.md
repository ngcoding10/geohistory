---
name: "motion-principles-and-review"
description: "Animation fundamentals for any medium (websites, games, video): timing, easing, spacing, anticipation, follow-through, staging and choreography, plus a review mode that audits existing animation and says what makes it feel cheap, robotic or generic. Use whenever designing, critiquing or fixing motion, or when asked why an animation feels off."
---

# Motion principles and review

This skill is tool-independent. It holds the reasoning behind good animation, so it applies whether the motion is CSS, GSAP, a game sprite, a canvas effect or a rendered video. Implementation details live in the other skills: `web-motion-and-scroll` and `web-svg-animation` for sites, `game-sprite-animation` and `game-vfx-and-lighting` for games, `animated-video-with-code` for video. Use this one to decide what the motion should be, and to judge motion that already exists.

It has two modes. If the user is making something, use Design. If they show existing animation or ask why something feels wrong, use Review.

## Design mode

### 1. Purpose first

Every animation should do at least one of these jobs. If it does none, cut it.

- Orient: show where something came from or went, so the change is understood.
- Feedback: confirm that an action registered.
- Direct attention: point the eye at the one thing that matters now.
- Express character: give the product, game or story a personality.
- Explain: show how something works over time.

State the job in a few words before choosing any values. The job decides the style: feedback is fast and small, explanation is slower and clear, character can be exaggerated.

### 2. How often will it be seen

Frequency sets the budget. Something seen a hundred times a day (a menu opening, a jump in a game) must be very fast and subtle, or it becomes an irritation. Something seen once (an intro, a level-clear, a hero section) can be long and elaborate. Most bad interface motion is a once-only animation applied to an every-time event.

### 3. Timing and spacing

- Timing is how long. Spacing is how the distance is distributed across that time, which is what easing controls.
- Real objects do not start or stop instantly and do not move at constant speed. Constant-speed motion is the main reason animation looks robotic.
- Entering: decelerate into place (ease out). The object arrives with energy and settles.
- Leaving: accelerate away (ease in), and make exits quicker than entrances, since the viewer has already moved on.
- Moving between two on-screen positions: accelerate then decelerate (ease in-out).
- Size and distance scale duration. Small things and short moves are quick. Large things and long moves take longer, but less than proportionally.
- Springs suit things the user touches directly (drag, press, toggle), since they respond to interruption naturally. Keep bounce low for serious contexts and higher for playful ones.
- Hold still. Pauses give the eye time to read. Constant motion is as tiring as none is dull.

### 4. The classic principles, adapted

The traditional animation principles still apply. The ones that matter most outside character animation:

- Anticipation: a small move in the opposite direction before a big action. A button dips before it springs, a character crouches before a jump. It prepares the viewer and adds weight.
- Follow-through and overlap: parts do not all stop at once. The main body settles, then secondary parts catch up. In interfaces this is a slight overshoot and settle, or child elements arriving a beat after their container.
- Squash and stretch: shape change that conveys weight and flexibility while keeping volume constant. Strong for games and playful brands, minimal elsewhere.
- Arcs: natural motion follows curves. Straight diagonal moves look mechanical. Curve the path for anything meant to feel organic.
- Staging: one clear idea at a time. If two things move at once, the viewer sees neither. Dim, still or delay everything except the subject.
- Secondary action: a small supporting motion that reinforces the main one without competing, such as a shadow that tightens as an object lands.
- Exaggeration: push poses and timing further than feels natural, especially at small sizes or fast speeds, or the motion will not read.
- Appeal: clear silhouettes and confident, simple movement beat busy detail.

### 5. Choreography

- Order tells the viewer what matters. Lead with the most important element.
- Stagger related items with a short, consistent offset, and cap the total duration of the group.
- Elements that belong together move together, in the same direction and with the same easing. Unrelated directions imply unrelated things.
- Motion should respect the spatial model. If a panel came from the right, it leaves to the right. If a page is deeper in a hierarchy, moving to it goes one consistent way and back goes the other.
- Establish a small vocabulary for the whole project: two or three durations, two or three easings, one stagger interval. Reuse them everywhere. Consistency is what makes motion feel designed.

### 6. Restraint and inclusion

- One signature moment per screen or scene. Everything else supports it.
- Never make people wait for an animation to finish before they can act.
- Provide a reduced-motion alternative that keeps the meaning without large movement, and avoid rapid flashing.

## Review mode

When auditing existing motion, watch it running if the environment allows. If only code is available, say so, since timing values on paper do not show how motion feels.

Go through this list and report what applies, most damaging first:

1. No purpose: animation that does none of the five jobs.
2. Linear easing or default easing on everything.
3. Too slow: interface transitions above about 400 ms, or anything frequent that takes noticeable time.
4. Everything animates: every section fades and slides in the same way, so nothing has emphasis.
5. Uniform values: the same duration, distance and easing on every element regardless of size or role.
6. Simultaneous motion with no staging, or stagger so long the last item arrives late.
7. Large travel distances that feel floaty.
8. Entrances with no matching exits, or exits slower than entrances.
9. Bounce and overshoot used where the tone is serious, or used on everything.
10. Motion that contradicts the spatial model or changes direction arbitrarily.
11. Repeats that should play once, and loops that never rest.
12. Blocking: input ignored during animation.
13. Stutter from animating expensive properties or from frame-rate dependence.
14. No weight: no anticipation, settle or overlap on things that should feel physical.
15. Missing reduced-motion handling.

Items 2, 4 and 5 together are the signature of generic generated animation. Call that out specifically when present.

For each finding give: where it is, what is wrong in one sentence, and a concrete fix with values. Then give an overall verdict in plain terms. Do not soften it. If the motion is weak, say so, and say which two or three changes would improve it most. If it is already good, say that and do not invent problems.