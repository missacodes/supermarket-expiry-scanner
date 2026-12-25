# Supermarket Expiry Scanner: design system

This is for Claude Code. Read it before you build a screen or a part.

## What the app does

Shop staff point a phone at a shelf and take one photo. The app finds each pack in the photo, reads its use-by date, and draws a box round it.

| Box | Mark | Means | Staff |
| --- | --- | --- | --- |
| green | tick | the date is fine | leave it |
| red | cross | the date has passed | take it off the shelf |
| orange | question mark | the date isn't visible | check it by hand |

Staff use it on a phone, standing up and in a hurry. Other people see it on a laptop.

## The one idea

In a shop, a strip runs along the front of every shelf and tells you about the food above it. Here the photo is the shelf, and the blue strip under it is the shelf edge. Every screen about a shelf is that photo, that strip, and what to do.

## Rules that never bend

1. The photo is always the biggest thing on the screen. Keep everything round it quiet.
2. Green, red, orange, the tick, the cross and the question mark belong to the boxes, and to the small picture in a pack row. Use them nowhere else, not even for a mistake or a success.
3. No login, menu, settings or charts. Don't add a feature without asking.
4. No giant numbers. The biggest count is the line on the shelf edge, like "Remove 2, check 1".
5. No gradients, shadows, emoji, pill shapes, stock photos or rows of matching cards.
6. No company logos or brand colours.
7. Write in British English. Never make up a number: write `[X]` until it is known.
8. Always show today's date, written out: "Today: 14 March 2022". It is a pretend date, because the packs are a few years old. Keep it in one place in the code, so it can become the real date later.

## The files

| File | What it is |
| --- | --- |
| `system/tokens.css` | every colour, text size, space, size and time, by name |
| `system/parts.css` | every part, in every state |
| `system/photo.js` | works out where boxes, close-ups and small pictures go |
| `system/icons.svg` | the three marks and eight icons |
| `example.html` | the result screen, working at any size. Open it and resize the window |
| `screens/` | all six screens, each as a page and a picture to match |
| `pictures/` | the stand-in photos |

Copy the `system` folder into the app and load it as it is. Don't rewrite the styles in another way, and don't copy values out of it.

## Setting up

```html
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Sofia+Sans:wght@400..800&display=swap">
<link rel="stylesheet" href="system/tokens.css">
<link rel="stylesheet" href="system/parts.css">
<style>body { margin: 0; }</style>
```

Every screen has the same outside:

```html
<div class="app" data-theme="light">
  <main class="screen">
    <!-- photo, shelf edge, then a list or buttons -->
  </main>
</div>
```

Light or dark follows the phone. There is no switch for it, because there are no settings.

```js
const app = document.querySelector(".app");
const dark = matchMedia("(prefers-color-scheme: dark)");
const setTheme = () => { app.dataset.theme = dark.matches ? "dark" : "light"; };
dark.addEventListener("change", setTheme);
setTheme();
```

## Tokens

Use the names. Never type a colour, a text size or a time by hand. If a value you want has no name, you probably don't need it.

### Colours for boxes and photos

These are the same in light and dark, because they always sit on a photo.

| Name | Value | Use |
| --- | --- | --- |
| `--box-remove` | `#BE1019` | the date has passed. The darkest of the three |
| `--box-fine` | `#1FA254` | the date is fine. The middle one |
| `--box-check` | `#FFA31F` | the date isn't visible. The lightest |
| `--box-edge` | `#FFFFFF` | the 2px white edge round anything on a photo |
| `--box-mark` | `#FFFFFF` | tick and cross |
| `--box-mark-check` | `#0D1526` | question mark |
| `--photo-empty` | `#2F3945` | behind every photo |
| `--photo-dim` | `#0D1526` at 50% | the part the scan line hasn't reached |
| `--photo-pressed` | `#FFFFFF` at 40% | over a pack while it is pressed |
| `--photo-gone` | `#0D1526` at 92% | over a pack that has been removed |

The three box colours differ in lightness as well as colour, and red and orange have a heavier line and a bigger mark than green. Keep all three differences. Some people can't tell red from green.

### Colours for everything else

| Name | Light | Dark | Use |
| --- | --- | --- | --- |
| `--blue` | `#0A3FB5` | `#2A60E4` | the one thing to press, and the shelf edge |
| `--blue-pressed` | `#072F8A` | `#1B49BE` | the same, while it is pressed |
| `--blue-text` | `#0A3FB5` | `#A3BCFF` | blue words, lines and arrows |
| `--on-blue` | `#FFFFFF` | `#FFFFFF` | words on blue |
| `--page` | `#FFFFFF` | `#0D1526` | behind everything |
| `--tray` | `#EAF0F8` | `#1C2842` | off, loading, or a pressed row |
| `--ink` | `#0D1526` | `#F3F6FB` | words |
| `--ink-quiet` | `#445066` | `#B3BDD0` | words that matter less |
| `--line` | `#D3DAE6` | `#2E3B58` | between rows |
| `--line-strong` | `#6F7C93` | `#8A97B0` | round a text box or a switch |
| `--block` | `#0D1526` | `#F3F6FB` | messages, and anything that has gone wrong |
| `--on-block` | `#FFFFFF` | `#0D1526` | words on a block |
| `--photo-done` | `#FFFFFF` at 62% | `#0D1526` at 62% | over a shelf that is done |
| `--veil` | `#0D1526` at 60% | `#000000` at 70% | behind a pop-up |

### Text

One typeface, Sofia Sans, in two weights: 500 and 750. Use a size as `font: var(--text-title)`.

| Name | Size and line | Weight | Use |
| --- | --- | --- | --- |
| `--text-scan` | 44px / 44px | 750 | the word Scan |
| `--text-title` | 36px / 40px | 750 | the shelf edge, a big button |
| `--text-button` | 30px / 34px | 750 | buttons, shelf names, pop-up titles |
| `--text-strong` | 24px / 28px | 750 | a date in a row, a reason, a label |
| `--text-body` | 20px / 26px | 500 | what to do, and other sentences |
| `--text-small` | 18px / 24px | 500 | today's date, and help. Nothing is smaller |

### Space, sizes and corners

| Name | Value | Use |
| --- | --- | --- |
| `--space-4` to `--space-32` | 4, 8, 12, 16, 24, 32px | every gap. `--space-16` is the gap from the side of the screen |
| `--photo-shape` | 3 / 4 | the shape a phone's photo is: 390 by 520 on a 390px phone |
| `--edge` | 86px | the shelf edge |
| `--tap` | 76px | every button, row, tab and text box |
| `--tap-big` | 100px | the main button on a screen with one job |
| `--tap-min` | 48px | the small link. Nothing you press is smaller |
| `--corner` | 5px | every corner |
| `--corner-close` | 8px | the box in a close-up |
| `--safe-top`, `--safe-bottom` | from the phone | room for its clock and its bottom bar |

The box has its own sizes, like `--mark-work` and `--box-line-fine`. `photo.js` uses the same numbers, so change both together.

### Movement

Only three things move. With reduced movement set on the phone, nothing does.

| Name | Value | Use |
| --- | --- | --- |
| `--sweep` | 3000ms, steady | the scan line crosses the photo once |
| `--snap` | 130ms | a box lands on its pack |
| `--slide` | 240ms | the shelf edge and list, or a pop-up, come up from below |
| `--ease` | `cubic-bezier(0.2, 0.8, 0.2, 1)` | for `--snap` and `--slide` |

Add `data-new` to a `.box`, `.edge`, `.list` or `.popup` to play its movement once, when it first appears.

## The parts

`data-state` says what a thing is. Pressed, keyboard and off come from the browser: `:active`, `:focus-visible` and `disabled`. To draw one without pressing anything, use `data-show="pressed"` or `data-show="focus"`.

No screen uses the second button, text box, tabs, switch, pop-up, message, table or steps yet. They are here for when a feature needs them. Having the part is not a reason to add the feature.

### Shelf photo

```html
<div class="photo">
  <img src="shelf.jpg" alt="Shelf 1">
  <!-- boxes -->
</div>
```

| On | It does |
| --- | --- |
| nothing | 3 by 4, across the screen. Shows all of the picture, never cropped, so no pack goes missing |
| `data-live` | fills the screen, for the camera and the scan. Holds a `<video>` or an `<img>` |
| `data-fill` | takes all the room that is left, for the done screen |
| `data-state="done"` | pale, for a shelf that is done |

Only boxes, one label and the Scan button go on a photo. Words on a photo always sit on a solid label:

```html
<div class="photo-label"><b>Shelf 1</b>Today: 14 March 2022</div>
```

### The box

```html
<button type="button" class="box" data-state="remove" data-size="normal" data-corner="top-left"
        aria-label="Take it off the shelf. Use by 12 March"
        style="left: 20px; top: 66px; width: 100px; height: 194px">
  <svg class="mark" aria-hidden="true"><use href="system/icons.svg#cross"></use></svg>
</button>
```

| `data-state` | Inside it | `aria-label` starts |
| --- | --- | --- |
| `fine` | `#tick` | Fine. |
| `remove` | `#cross` | Take it off the shelf. |
| `check` | `#question` | Check it by hand. |
| `removed` | the word "Removed", no mark. On small packs the word hides itself | Removed. |

Pressing a box opens that pack's close-up. Every box works the same way, green ones too.

Never place a box by hand. `photo.js` gives you `data-size`, `data-corner` and the four numbers. The mark sits inside the box, in the top left, and moves to another corner when the printed date is there. When packs touch, the line moves inside the edge of the pack, so two boxes never cross. When packs are small, the lines and marks shrink together.

### Scan button

```html
<button type="button" class="button" data-size="scan">Scan</button>
```

It goes inside the `.photo`, which puts it at the bottom, near the thumb. While the app reads the photo, add `aria-busy="true"` and change the words to "Reading the dates". When there is no camera, add `disabled` and write "No camera".

### Shelf edge

```html
<div class="edge">
  <h1>Remove 2, check 1</h1>
  <p>Today: 14 March 2022</p>
</div>
```

Straight under the photo, every time. It holds the one line that matters, as the screen's heading. Add `data-tone="broken"` when the app can't do its job. That turns it to ink, never red.

### Pack row

```html
<div class="list">
  <button type="button" class="row" data-state="remove">
    <span class="thumb">
      <svg class="mark" aria-hidden="true"><use href="system/icons.svg#cross"></use></svg>
      <span class="crop"><img src="shelf.jpg" alt=""></span>
    </span>
    <span class="words"><b>Use by 12 March</b><span>Take it off the shelf</span></span>
    <svg class="icon" aria-hidden="true"><use href="system/icons.svg#go"></use></svg>
  </button>
</div>
```

One row for each pack to remove or check. Green packs get no row. Red rows come first, oldest date at the top, then orange. The list scrolls under the shelf edge.

`smallPicture()` in `photo.js` gives the `left`, `top`, `width` and `height` for the picture. Once a pack is dealt with, the row stays where it is with `data-state="removed"`, a `<div>` in place of the `<button>`, no mark, no arrow, and the word "Removed".

### Shelf band

```html
<a class="band" data-state="late" href="...">
  <span class="photo"><img src="shelf-1.jpg" alt=""></span>
  <span class="name"><span>Shelf 1</span><span>Late</span>
    <svg class="icon" aria-hidden="true"><use href="system/icons.svg#go"></use></svg></span>
</a>
```

`data-state` is `late`, `todo` or `done`. A done band is a `<div>` with no arrow, and its photo has `data-state="done"`. Late comes first, then To do, then Done.

### Pack close-up

A shelf photo with one box in it, the shelf edge, then the reason and what to do in a `.pad`. `closeUp()` in `photo.js` gives the picture's place and the box's place.

| Pack | Shelf edge | Reason | Buttons |
| --- | --- | --- | --- |
| red | Use by 12 March | This date passed 2 days ago. | "I removed it" |
| orange | Date not visible | The camera can't see its date. | "It's fine" and "It's out of date", side by side in a `.pair` |
| green | Use by 19 March | 5 days left. | none |

Every pack has the small link "This is wrong" underneath, in the middle.

### Buttons

```html
<button type="button" class="button">I removed it</button>
<button type="button" class="button" data-size="big">Next: shelf 2</button>
<button type="button" class="button" data-kind="second">Scan again</button>
<button type="button" class="button" data-kind="link">This is wrong</button>
```

One solid blue button on a screen, for the one thing to press. Everything else is `second`. The one exception is a fair choice, like "It's fine" and "It's out of date": both solid, so neither is a nudge. While a button is working, add `aria-busy="true"` and write "One moment".

### Text box

```html
<label class="field">
  <span class="name">Shelf name</span>
  <input type="text">
  <span class="help">Staff see this name</span>
</label>
```

When something is missing, put `data-state="broken"` on the label, `aria-invalid="true"` on the input, and write what to do in the help: "Give the shelf a name", with the `alert` icon before it.

### Tabs

```html
<div class="tabs" role="tablist">
  <button type="button" class="tab" role="tab" aria-selected="true">Late</button>
  <button type="button" class="tab" role="tab" aria-selected="false">To do</button>
</div>
```

Four at most, one or two words each.

### Switch

```html
<button type="button" class="switch" role="switch" aria-checked="false">
  <span>[Setting]</span><span class="track"></span>
</button>
```

The words On and Off come from the style, so change only `aria-checked`.

### Pop-up

```html
<div class="veil">
  <div class="popup" data-new role="dialog" aria-modal="true" aria-labelledby="leave">
    <h2 id="leave">Leave shelf 1?</h2>
    <p>You still have 2 packs to remove and 1 to check.</p>
    <div class="pair">
      <button type="button" class="button">Keep going</button>
      <button type="button" class="button" data-kind="second">Leave</button>
    </div>
  </div>
</div>
```

It goes last inside `.screen`. Use it only to stop somebody losing work. The safe choice is the solid button. Move the keyboard into it when it opens, and back when it closes. Escape means the safe choice.

### Message

```html
<div class="message" role="status">
  <p>Marked as removed.</p>
  <button type="button" class="button" data-kind="link">Hide</button>
</div>
```

One line that says what just happened. Inside `.screen` it sits at the bottom. For something wrong, put the `alert` icon first and "Try again" last. For something slow, use the `clock` icon.

### Table

```html
<table class="table">
  <thead><tr><th scope="col">Shelf</th><th scope="col">Done at</th><th scope="col" class="number">Removed</th></tr></thead>
  <tbody><tr><th scope="row">Shelf 1</th><td>10:42</td><td class="number">2</td></tr></tbody>
</table>
```

For a laptop only. On a phone, use rows.

### Steps

```html
<ol class="steps">
  <li data-state="past"><b>1</b>Scan</li>
  <li aria-current="step"><b>2</b>Remove and check</li>
  <li><b>3</b>Done</li>
</ol>
```

Numbers, because ticks belong to boxes.

### Loading, empty and broken

| | Shelf edge | Under it |
| --- | --- | --- |
| Loading | "Opening shelf 1" | three rows with `.wait` blocks where the picture and words will be. They stand still |
| Empty | "All fine" | a `.notice`: "Nothing to remove or check on this shelf.", then "Next: shelf 2" |
| Broken | "Can't read this photo", with `data-tone="broken"` | a `.notice`: "It's too dark or blurred. Hold the phone still and try again.", then "Scan again" |

```html
<div class="notice">
  <p>Nothing to remove or check on this shelf.</p>
  <button type="button" class="button">Next: shelf 2</button>
</div>
```

### Icons

`go`, `back`, `camera`, `clock`, `alert`, `add`, `search` and `edit`, with `class="icon"`. Each sits next to a word, never alone. Draw a new one on a 24 by 24 grid with a 3px line and square ends.

## Placing boxes with photo.js

Give it what the reader found, in the picture's own pixels. It gives back px for the screen.

```js
import { placeBoxes, closeUp, smallPicture } from "./system/photo.js";

const packs = [
  { state: "remove", left: 84, top: 222, right: 336, bottom: 756,
    date: { left: 105, top: 630, right: 315, bottom: 696 } }, // the printed date
  { state: "check", left: 438, top: 1112, right: 732, bottom: 1422 }, // no date in view
];
const picture = { width: 1170, height: 1560 };
const photo = document.querySelector(".photo");

function draw() {
  const space = { width: photo.clientWidth, height: photo.clientHeight };
  placeBoxes(packs, picture, space).forEach((place, i) => {
    const box = boxes[i]; // the button for that pack
    box.hidden = place.hidden;
    box.dataset.size = place.size;
    box.dataset.corner = place.corner;
    for (const side of ["left", "top", "width", "height"]) box.style[side] = `${place[side]}px`;
  });
}
new ResizeObserver(draw).observe(photo);
```

On the camera and the scan, the photo has `data-live`, so add `true` at the end: `placeBoxes(packs, picture, space, true)`.

A close-up and a row's small picture work the same way. Put the four numbers on the `<img>`, in px.

```js
const space = { width: photo.clientWidth, height: photo.clientHeight };
const { picture: image, box } = closeUp(packs[0], picture, space); // image goes on the <img>, box on the .box
const small = smallPicture(packs[0], picture);                     // goes on the <img> inside .crop
```

`example.html` has the boxes and the rows working.

A pack's state comes from its date. No date in view is `check`. A date before today is `remove`. Anything else is `fine`.

## The camera and the scan

- Hold the phone upright. Sideways isn't designed.
- Ask the camera for an upright 3 by 4 picture and keep all of it. The live view fills the screen, so its sides are cut off there. The result shows the whole picture, so every pack staff saw is in it.
- Pressing Scan stops the picture. The `.sweep` line crosses it and everything below the line stays dim: `<div class="sweep"></div>`.
- Each box lands when the line has passed its pack. Its delay is the bottom of the pack, divided by the height of the photo, times `--sweep`.
- If the dates aren't back when the line reaches the bottom, send it round again. After `[X]` seconds, show the message "Taking longer than usual."

## The six screens

| Screen | Made from | Goes to |
| --- | --- | --- |
| 1. Today's shelves | `.title`, then a `.list` of bands | 2 |
| 2. The camera | `.photo` with `data-live`, label, Scan button | 3 |
| 3. Scanning | the same photo, stopped, with `.sweep` and boxes landing | 4 |
| 4. The result | photo with boxes, shelf edge, list of rows | 5, from a box or a row |
| 5. One pack | close-up, shelf edge, reason, buttons | back to 4, or 6 when nothing is left |
| 6. Done | photo with `data-fill`, shelf edge, one big button | 1 |

Screen 1 has no shelf edge, so its heading is a title:

```html
<div class="title"><h1>Today's shelves</h1><p>14 March 2022</p></div>
```

On a short phone the photo gives up height, so two and a half rows always show. From 900px wide, the photo goes on the left and everything about it goes on the right. `parts.css` does both.

## Words

Say what to do, first, in words you would say out loud. No full stop on a heading, a button or a row. A full stop on a sentence.

| Write | Not |
| --- | --- |
| Take it off the shelf | Action required |
| Use by 12 March | EXP 12/03/22 |
| Remove 2, check 1 | 3 issues found |
| The camera can't see its date. | Error: no date detected |
| I removed it | Submit |

The shelf edge on screen 4 counts what is left to do:

| Left | It says |
| --- | --- |
| 2 red, 1 orange | Remove 2, check 1 |
| 2 red | Remove 2 |
| 1 orange | Check 1 |
| nothing, straight after the scan | All fine |
| nothing, once staff have dealt with them | Shelf 1 is done, then the date and time |

Reasons: "This date passed 2 days ago.", "This date passed yesterday.", "5 days left.", "1 day left."

## For everyone

- Every box, row and button works from a keyboard and shows a ring. Don't take the ring away.
- Words have a contrast of at least 4.5 to 1. The marks, and the lines round things you press, have at least 3 to 1. That holds in light and dark. Check any new pair of colours.
- The mark and the words say what the colour says. Never rely on colour alone.
- When the scan ends, move the screen reader to the shelf edge, so it says "Remove 2, check 1".

## Making a new part

1. Start with the job. Write what staff should do as one line, starting with the doing word.
2. Put it under the photo, on the shelf edge or below it.
3. Look here first. Try a row, an edge, a button or a band. Draw something new only when none of them fits.
4. Use the names. Every colour, size and space comes from `tokens.css`.
5. Leave the box colours and marks in the boxes. Write the word.
6. One solid blue button. The rest get a line round them.
7. Make it big: 76px to press, 18px or more to read, 16px from the side, 5px corners.

Before it is finished, check it:

- ready, pressed, keyboard and off
- loading, empty and broken
- light and dark
- readable at arm's length
- still clear without colour
- fine with nothing moving
- works with one thumb
- fits a small phone and a laptop
- no number you made up
- sounds like a colleague said it

## Swapping in the real photo

The packs in `pictures/` are drawn and the brands are made up. Put a real shelf photo in their place, upright and 3 by 4, and give `photo.js` its real pack outlines. Nothing in the styles needs to change.

## Not decided yet

Ask before you build any of these.

- What "This is wrong" opens
- What happens after "It's out of date"
- Whether a pack dated today should be flagged. For now it is fine, because its date hasn't passed
- What makes a shelf Late
- Where the list of shelves comes from
- What the app saves, and for how long
