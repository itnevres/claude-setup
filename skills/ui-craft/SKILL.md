---
name: ui-craft
description: Use when building, restyling or reviewing web or app UI - pages, forms, lists, menus, dialogs, landing pages - or when the user says it looks AI-made, generic, janky, sluggish or unpolished, or asks for animation, transitions, micro-interactions or UX fixes.
---

# UI craft

Usable first, then distinct, then animated. The project's own design system wins over any default here.

## Order of work

1. **Pick a direction.** In one line, name the subject's own visual world: its materials, colors and type. Take the palette, font and hero from that. Hero shows the product or subject itself.
2. **Build the usable version** (Usability).
3. **Add motion** where it explains a change (Motion). At most one signature effect per page.
4. **Audit** (Before you finish) and report the result.

## Usability

- Visible label above every input. A placeholder is an example, never the label.
- Errors sit by the field and say how to fix it: "Use 8 or more characters", not "Invalid".
- Multi-step flows show "Step 2 of 3" as text. Back keeps what was typed.
- Main action stays in the same place across steps and screens.
- Destructive actions sit apart from the main action, and are recoverable: Undo for small deletes (each one, not only the latest), hold-to-confirm or a dialog naming the item for big ones.
- Keep submit buttons enabled and show errors on submit. If a button must be disabled, say next to it what is missing.
- Empty and no-result states offer the next step.
- Selected state uses a border or check as well as color.
- Returning to a list or page restores its scroll position.
- Body text is 45-75 characters wide (`max-width: 65ch`).
- Hit area is at least 44x44 px on touch and 24x24 px with a mouse, even when the visible control is smaller.
- Respond within 400 ms: show a pending state at once if the work takes longer.
- Fewer choices at each step; the common one first.

## Motion

| Change | Do this |
|---|---|
| Button press | `scale: .97` on `:active`, ~150 ms |
| Dropdown, popover | From `scale(.95)` + fade, 150-250 ms, `transform-origin` at the trigger |
| Dialog | From `scale(.97)` + fade, ~250 ms, page behind dims |
| Any exit | Same path, about 30% shorter than its entrance |
| List first load | 50 ms stagger, capped at ~6 rows. Later updates animate only the changed row |
| Row deleted | Row fades and folds its height; neighbors close the gap |
| Steps | Next slides in from the right, Back from the left |
| Icon swap | Short crossfade |
| Loading to content | Skeleton in the final layout, then crossfade |
| Drag or swipe | Follow the finger, keep its velocity on release, resist past the edge |
| Tooltip | Delay the first (~300 ms); neighbors open at once |
| Theme switch | Transitions off while colors change |

- Animate `transform` and `opacity`, not `top`, `left` or `width`. Folding a row's height is the exception.
- Ease-out to enter, ease-in-out to move on screen. `cubic-bezier(.32,.72,0,1)` is a good default. Linear is for progress and spinners.
- The more often an action happens, the less it animates. Keyboard shortcuts, and menus opened by keyboard: no animation.
- Bounce is for rare moments of delight.
- `prefers-reduced-motion: reduce` removes movement (including row folds and slides, which snap) and keeps short fades. It overrides the table above. Removal logic must not depend on `transitionend` firing.
- `interpolate-size: allow-keywords` (animating to `height: auto`) works in Chrome and Edge only as of 2026-12. Use `grid-template-rows: 0fr` to `1fr` for all browsers.

Folding a deleted row, all browsers:

```css
.row { display: grid; grid-template-rows: 1fr; transition: grid-template-rows 180ms ease-out, opacity 120ms; }
.row > * { overflow: hidden; min-height: 0; }
.row.leaving { grid-template-rows: 0fr; opacity: 0; }
```

Put padding, border and margin on an element inside the clipped child, or the row will not fold to zero.

Signature effects to ask for by name: number odometer, checkmark draw, drag lift, toast stack, button-to-progress, tab pill glide, dark-mode wipe, text decode, avatar fan-out, magnetic button.

## AI-made tells

One is fine. Three or more on a page reads as generated; replace them until at most two remain.

Arrows on every button; dots between words (a · b · c); small eyebrow label over headings; pill tag above the headline; cream background; one italic word in the headline; Instrument Serif; sparkle or emoji icons; everything in a card; three or four icon cards in a row; colored left borders; numbered sections (01, 02); pulsing green dot; blurry glow or blob behind the hero; every section fading in on scroll; dithering; the words "quiet" and "real"; two-word sentences; made-up stats or testimonials.

Made-up stats and testimonials are never fine. Leave a marked placeholder and tell the user.

Replace icon cards with the thing itself: a real screen, a worked example, or plain text with good hierarchy.

## Words that get exact edits

| Vague | Say |
|---|---|
| Easier to tap | Increase the hit area |
| Looks clickable | Affordance |
| Feels slow or robotic | Duration; easing |
| Items appear one by one | Stagger |
| Pulls back at the edge | Rubber-banding |
| Too cramped or loose text | Leading (lines), tracking (letters), measure (width) |
| Eye goes to the wrong thing | Visual hierarchy |

When the user is vague, restate the request in these terms in one line, then do it.

## Before you finish

Report these four lines with the work:

- **Tells:** which remain (at most two).
- **Delete/undo:** how each destructive action is recovered.
- **Keyboard and reduced motion:** checked in a browser, or not checked.
- **Placeholders:** any invented content the user must replace.

For accessibility, privacy and launch checks, use the `ship-check` skill.
