---
type: guide
scope: video-toolkit
last_updated: 2026-12-24
---

# Looks and drawing pieces

A drawn video is a set of small scenes, called shots. Each shot starts on the first words of a line, and every movement waits for a spoken word. The computer draws 30 pictures a second from your instructions.

## The two looks

| | `cowboy` | `night` |
| :-- | :-- | :-- |
| Feel | Flat navy figures on white, between two navy bands | Glowing outlines on dark navy, one lit thing at a time |
| Headline | One line in the middle. `"Growing Fast, *Can't Pay*"` turns the words between stars red | Two short lines at top left. `"Lenders get\|~gpaid first"`: the bar starts a new line; `~r ~g ~n ~b ~w` turn the rest of it red, gold, green, blue or white |
| Lime or gold (`G`) | The loan and the lenders | The loan and the lenders |
| Red (`RD`) | Bad news | Bad news |
| Navy or blue | The company and people (`N`) | The owners (`BL`) |

Keep one meaning for each colour through the whole video. Write shots with the same colour names in both looks: `N` for ink, `WH` for paper, `G` for the loan. Each look decides how they appear.

The page around the drawing comes from the top of `scenes.json`: `brand`, `logo` (a picture name), `footer` (`cowboy`), `tag` (`night`), `sources` (the small line shown when a shot has no `note`) and `company` (the name on building signs).

## A shot

```js
shot({ say: "But the shops", head: [[null, "What the Shops Make"], ["$500,000", "$500,000 a Year"]],
  note: "Company report, 2025",
  draw(s, w, e) {
    street();
    bar(180, 300, 475, { name: "SHOPS EARN", value: "$500K", k: p(w("$500,000", -.3), .5) });
  },
  sounds: (s, w) => [[w("$500,000"), "land"]] });
```

- `say`: the first words of the line, copied from `text`. Shots go in script order.
- `head`: the headline, or a list that changes it when a word is spoken.
- `note`: the source line for this shot.
- `s` and `e`: when the shot starts and ends. `w("word")` is the second a word is spoken, `w("word", -.1)` a little before it, and `w("word", 0, 2)` its second use in the shot.
- `join: "cut"`: stay in the same scene as the shot before. Left out, the scene changes.
- `small: .93`: shrink a tall drawing so it clears the headline.
- `sounds`: `pop` for something appearing, `land` for something heavy, `whoosh` for speed.

## Movement

`p(start, length)` goes from 0 to 1. Add a style: `eo` (fast, then soft; the usual), `eio` (soft at both ends), `ei` (falling), `back` (a little bounce), `bnc` (a big bounce), `lin` (steady). `lerp(a, b, k)` gives the point between two numbers. `T` is the time now.

`g(x, y, scale, angle, draw, opacity)` moves, sizes and turns whatever is drawn inside it.

## The space you draw in

The frame is 1080 wide. The ground is the line `Y` (1360), and things stand on it, so most pieces take their bottom middle as `x, y`. Keep the top of a drawing below 600, where the headline ends.

## The pieces

| Piece | What it draws |
| :-- | :-- |
| `man(x, y, size, pose, {hat, tie, hair: "bob", skirt, lh, rh, tip})` | A person. `lh` and `rh` draw something in a hand |
| Poses | `STAND HIPS SHRUG SCR POINT LEFTP REACH CROSS POCK HOLD TIRED STOP TIP UP`, plus `walk(t * 13)` and `run(t * 17)` |
| `mx(poseA, poseB, k)` | Moves between two poses |
| `inWalk(start, from, to, seconds)` | A person walking in: `const [x, step] = inWalk(...)`, then `man(x, Y, 1, step \|\| STAND)` |
| `pockets(k, x, y, size)`, `jump(t)`, `sweat(x, y)`, `speed(x, y)` | Empty pockets, a hop, sweat drops, speed lines |
| `street()`, `slope(angle, y, scroll, draw)` | The street, flat or tilted. `street(0, 0)` hides the lamps |
| `bld(x, y, {w, rows, cols, lit, name, from})`, `sign(name, x, y)` | A building with lights and a name sign |
| `door(x, y, w, h, line1, line2, on)`, `ghost(x, y, w, h)` | A door with words; a dashed outline of what used to be there |
| `ball(x, y, radius, label, turn, small)`, `lump`, `coin`, `stack`, `bag`, `note` | Money: a rolling loan ball, lumps, coins, coin stacks, bags, bank notes |
| `bucket(x, y, height, filled, colour, name)` | Who gets paid, filling up |
| `bill(x, y, height, unrolled, {title, sub, total})` | A paper bill |
| `bar(x, width, height, {col, name, value, k})`, `redline(height, k)`, `dial(...)` | Charts |
| `bubble(x, y, words, k)`, `arrow(x0, y0, x1, y1, k)`, `tag`, `card`, `pill`, `stamp`, `under` | Words and pointers |
| `phone`, `tv`, `appwin`, `plastic`, `bell`, `star`, `glass`, `key`, `box`, `drawer`, `kase`, `can` | Everyday things |
| `flyNotes(x, y, t)`, `confetti(x, t)`, `moth(x, y, t)` | Money flying off, confetti, a moth leaving something empty |
| `im(name, x, y, w, h)` | A picture from the project's `media` folder |
| `tx(x, y, words, size, colour)`, `re`, `ci`, `pa`, `ln` | Plain text, box, circle, shape and line |

The exact settings are in the notes inside `looks/shared/` and each look's `pieces.js`. A piece you need for one video goes in that project's `shots.js`. If a second video needs it, move it to `looks/shared/props.js`.

## Rules that keep it honest and clear

- Draw amounts to scale. Pick pixels per dollar once, and use it for every bar in the video.
- One idea in each shot. A shot longer than about 5 seconds needs something new to happen in it.
- Write amounts the way the script says them.
- For a real logo, put a PNG in `media` (and a white one named `name-w.png` for `night`), and read `licenses.md` first. Without a picture, the name is written in plain letters.

## Slides

`slides` videos have no `shots.js`. Each line in `scenes.json` picks a `type`:

| Type | Settings |
| :-- | :-- |
| `title` | `title`, `kicker` |
| `stat` | `label`, `value`, `prefix`, `suffix`, `decimals`, `note` |
| `list` | `heading`, `items` |
| `compare` | `heading`, `rows` with `label`, `value`, `display`, `accent` |
| `flow` | `heading`, `steps` with `text`, `accent`; `join` is the word or arrow between them |
| `image` | `image`, `heading`, `label` |
| `headline` | `title`, `tag`, `date`, `doc_label`, `stamp` |
| `pricepath` | `heading`, `points` with `label`, `value`, `display`; `note` |
| `logogrid` | `heading`, `logos` with `name`, `image` |
| `poll` | `question`, `options` with `text`, `value`; `note` |
| `quote` | `source`, `date`, `quote`, `citation` |
| `moneyflow` | boxes and arrows: `nodes` with `id`, `text`, `x`, `y`, `w`, `h`; `links` with `points` |

`theme` is `paper`, `ink` or `creditcowboy`. Any scene can take a `background`: `{ "image": "media/x.jpg", "dim": 0.6 }` or `{ "video": "media/x.mp4", "from": 0, "dim": 0.6 }`. Items appear when they are spoken, so write them close to the spoken words. In a `flow`, set `join` to a word such as "or" for a choice, because the arrow means one step leads to the next.

Any slide can also take `kicker` (a small line above the heading), `hot` and `bad` (lists of caption words to colour, or turn red) and `"sfx": "none"`.

## Music and sounds

At the top of `scenes.json`: `"music": { "track": "calm-keys", "level": -18 }`. The track is a file name in `assets/audio/music`, and `level` is how far it sits under the voice, so -24 is quieter. `tense-pulse` suits risk and stress. `"music": false` turns it off. After changing only music, sounds or pictures, `vid render` is enough; the voice stays.
