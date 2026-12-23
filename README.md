# reel-effects

35 free effects for vertical videos (reels, shorts). Tell Claude what you want; it writes a small plan and this tool draws the effects onto your video. Your audio is kept.

## Install (with Claude Code)
Open Claude Code in any folder and paste:

> Please install my free video effects pack for Claude Code. Download it from https://github.com/akankshatembe-byte/reel-effects into the skills folder inside the .claude folder in my home folder, so it ends up in a folder called reel-effects. Then run its setup script, fix anything it says is missing, and tell me in one line when it is ready.

Restart Claude Code, then say: **Add effects to this video.**

Needs Python 3, FFmpeg, Pillow and numpy. The setup script checks all four. On Windows, use `python` instead of `python3` in every command below.

## Use it by hand
```
python3 scripts/fx.py list
python3 scripts/fx.py still plan.json video.mp4 check.png --at 4.5
python3 scripts/fx.py render plan.json video.mp4 out.mp4
```

## Effects
| Effect | What it does | What you give Claude |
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

Licence: MIT for the code (see LICENSE). Fonts: SIL OFL 1.1 (see FONTS-LICENSE.md).
