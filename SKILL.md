---
name: reel-effects
description: Adds animated effects (checklists, comment pop-ups, counters, timeline, zooms, colour looks and more) to a vertical reel or short video. Use when the user asks to add effects, graphics or motion to a video they have recorded.
---

# reel-effects

35 original effects for vertical videos. They are drawn with Python (Pillow and numpy) and put into the video with FFmpeg. The original sound is kept.

## Before you start
1. Run `python3 scripts/setup.py` once. On Windows use `python` instead of `python3` in every command in this skill. It checks Python, Pillow, numpy and FFmpeg. Fix anything it says is missing, then run it again until it prints READY.
2. Find the video. Make sure it is vertical. Frames are rendered at 30 fps.

## How to use
1. Decide which effects fit the spoken words. Run `python3 scripts/fx.py list` to see every effect, and `python3 scripts/fx.py describe NAME` for its options.
2. Write a plan file `plan.json`: a list, one item per effect.
```json
[
  {"fx": "tick-list", "start": 3.0, "end": 9.0, "title": "3 things", "items": [{"text": "Sleep first", "at": 4.0}, {"text": "Train 4x a week", "at": 5.5}]},
  {"fx": "count-up", "start": 12.0, "end": 15.0, "to": 12500, "label": "steps a day", "format": "indian"}
]
```
   `start` and `end` are seconds in the video. Times called `at` are also seconds in the video, not inside the effect.
3. Check a few moments before rendering: `python3 scripts/fx.py still plan.json video.mp4 check.png --at 4.5 --at 13` and look at the pictures. Fix text that is too long, or anything that covers the face.
4. Render: `python3 scripts/fx.py render plan.json video.mp4 output.mp4`. Add `--preview` for a small quick version first.

## Rules
- 3 to 5 effects in a 30 to 45 second reel. Never two heavy effects at the same time.
- Never cover the face. Cards sit in the lower third or the top; if the face is there, move it with the `y` option or change the effect.
- Only use real numbers and words the person said. Do not invent statistics.
- Keep text short. Words per line stay under about 25 characters.
- Safe zone for Instagram: keep text between 8% and 85% of the height.
- For `timeline`, pass `words` with start and end times from the transcript.
- Do not call the effects the user's own invention unless they made them.

## Effects
| Effect | What it does | What you need from the user |
|---|---|---|
| `tick-list` | A card with a checklist. Each item ticks at the moment you say it. | The items, and when to tick each |
| `comment-pop` | A comment types itself into a comment box, posts, and lands as a comment with a heart. | The comment and your handle |
| `follow-flip` | A Follow button gets tapped and flips to Following. | Nothing (optional: when to tap) |
| `count-up` | A big number counts up to your figure. | The number and a short label |
| `bar-climb` | A card where bars climb one by one and a big number counts up. | Real numbers and labels |
| `name-tag` | A lower-third name tag slides in from the side. | Name and role |
| `headline-card` | A headline card drops in at the top with one phrase highlighted. | Your headline |
| `message-stack` | Message notifications slide in from the top and stack up. | The messages (and a sender name) |
| `pull-quote` | A quote card with a big quotation mark. | The quote (and who said it) |
| `step-badges` | Numbered badges pop in one by one down the side, each with a short label. | The steps, and when each appears |
| `price-tag` | A price tag swings in on a string. | The price (and a short label) |
| `star-rating` | Five stars fill up to your rating. | The rating and a label |
| `pill-tags` | Rounded tags pop in one after another. | A few short words |
| `sticky-note` | A yellow sticky note drops onto the screen with your words on it. | A short note |
| `ring-percent` | A ring fills up to a percentage while the number counts. | The percentage and a label |
| `punch-in` | A smooth zoom into the shot that holds, then eases back out. | Nothing |
| `pulse-zoom` | A quick zoom pulse that lands on a beat. Good on a key word. | When the beat or word lands |
| `shake` | A short camera shake for impact. | When it should hit |
| `colour-grade` | Changes the colour mood of the shot: warm, cool, film, punchy, mono, faded or night. | The mood you want |
| `before-after` | A divider sweeps across the shot: left shows the original, right shows a colour look. | The look for the 'after' side |
| `film-grain` | Soft film grain and a gentle vignette over the whole shot. | Nothing |
| `letterbox` | Cinematic black bars slide in at the top and bottom. | Nothing |
| `flash-cut` | A quick white flash, like a camera, to mark a change of moment. | When the change happens |
| `spotlight` | Dims the shot except a soft circle that glides to where you want attention. | Where to look (x, y from 0 to 1) |
| `cross-out` | A big word on a dimmed shot gets a red line drawn through it. Great for 'stop doing this'. | The word or phrase, and when to cross it |
| `stamp` | A word slams onto the screen like a stamp, with a small shake. | The word |
| `countdown` | Numbers pop one by one inside a ring: 3, 2, 1. | How many to count down from |
| `big-word` | One huge word fills the screen on a dimmed shot. Use it on the single word that matters. | The word |
| `highlight-swipe` | A marker swipe highlights a phrase of text, then the text settles. | The phrase |
| `arrow-point` | A hand-drawn style arrow draws itself and points at something. | Where it points (x, y from 0 to 1) |
| `confetti` | A burst of confetti for a win, a launch or a good number. | When to celebrate |
| `wipe-title` | A title wipes in from the left over a colour bar, then wipes out. | The title (and a small line) |
| `progress-bar` | A progress bar fills across the bottom for the length of the effect. | Nothing |
| `voice-bars` | Little sound bars that bounce with your voice. | Nothing (uses the audio) |
| `timeline` | The shot shrinks to the top and a video-editor timeline scrolls underneath: words, sound wave, frames. | The words said in these seconds, with their times (Claude gets these from the transcript) |

## Options common to most effects
`start`, `end` (required). `color` (hex like "#FFC83D"). `y` (0 to 1, vertical position). `at` (second a moment lands).

## Errors
fx.py prints a line starting "Problem:" in plain words. Fix the plan and run again.
