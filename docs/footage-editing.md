---
type: guide
scope: video-toolkit
last_updated: 2026-12-24
---

# Footage editing

Your own clips are copied or read, never changed. Film upright, in good light, close to the microphone, with your shoulders inside the frame.

Good habits for every edit: play footage at normal speed and cut the dead time out, let a real reaction finish, and put a label next to the person it is about.

## Talking to the camera: `talking-head`

1. `vid new my-talk --template talking-head`
2. `vid transcribe my-talk --video C:\path\clip.mp4 --language en` prints every word with a number.
3. Decide what stays, and get a yes from the person in the clip or whoever approves the video. Write it in `keep.json`, by first and last word number:

   ```json
   { "Hook": [[1, 13]], "The story": [[24, 45], [52, 80]] }
   ```

4. `vid keep my-talk` prints how it will read and how long it is. `vid fillers my-talk` lists each "um".
5. Paste the kept words into `script.txt`, spelled correctly. Captions use it.
6. `vid render my-talk`

In `project.json`: `eye_level` is how far down your eyes are (0 is the top, 1 the bottom), and `zoom` is how much every other piece moves in, which hides the cuts (1 turns it off). `"editor": "concat"` makes a project you can open in Concat and fix by hand; the folder is `concat`. `"editor": "direct"` needs no extra program, adds a box behind the captions, and can add music (`"music": "calm-keys"`).

With `direct`, `overlays.json` puts a picture or clip over your voice. `word` is a word number:

```json
[{ "word": 56, "seconds": 2.8, "video": "media/city.mp4", "from": 0 }]
```

## Vlog: `vlog`

Put clips and photos in `clips`. Each line in `vlog.json` has its `text`, an optional `tag` (the label at top right) and its `shots`.

| Shot setting | Meaning |
| :-- | :-- |
| `clip` or `photo` | File name in `clips` |
| `from` | Second to start at |
| `share` | Part of the line this shot fills. Shots without one split the rest |
| `sound` | How loud the clip's own sound is: 0 is silent, 0.12 is soft |
| `crop` | `[x, y, width, height]` in the clip's own pixels |
| `blur` | A list of boxes like `crop`, to hide names, screens and house numbers |
| `timelapse` | Seconds of footage to squeeze into the shot |
| `brighten` | `true` lifts a dark clip |

`voice` is a voice name (see `voices.md`) or a recording in the project, such as `audio/me.m4a`. Then `vid voice` and `vid render`.

## Ranking: `ranking`

1. Film yourself going through the list. Then `vid transcribe <name> --video <file>`.
2. Fill in `ranking.json`: `title` (a bar starts a new line), `tiers`, and one section for each part of what you said. `text` is what the captions show. `lands_on` is the word that drops the item on the board. `logo` is a file in `logos`; without one, the name is written on the tile.
3. To remove words, use `keep.json` and `vid keep`, as above.
4. `vid render <name>`

You appear in the bottom right corner. To show only you, without the room, render once, then make a cut-out from inside the `render` folder and name it in `ranking.json` as `"cutout": "render/cutout.webm"`. It keeps whatever you touch, such as a chair back, so film without one. It is slow, around 15 minutes for a 40-second clip on a laptop:

```powershell
npx --yes hyperframes@0.9.10 remove-background rough.mp4 -o cutout.webm --quality best --device cpu
```

## Cards and labels: `cards`

Needs Concat. Put the clip in `clips` and fill in `cards.json`. Every time is a second in the original clip, so you can read it off while you watch.

- `keep`: the pieces to keep, in order.
- `seats`: where each person's labels go, as parts of the frame. `[0.28, 0.6]` is left of the middle and a little low.
- `labels`: `at`, `seat`, `text`, and optional `seconds` and `color`.
- `cards`: `from`, optional `to`, `y`, `size`, and either `text` with `sub`, or `playing` cards such as `["Ah", "10c"]`. Cards with the same `lane` replace each other.
- `cutaways`: `at`, `after`, `seconds`, and a `file` such as `cutaways/laugh.mp4`. Leave them without a caption.
- `bursts`: `at` and `y`, for a burst of fire.
- `closing`: the last words on screen.

`vid render <name> --plan` prints when everything appears and warns about clashes. `vid render <name>` builds and saves the video, with `check\moments.jpg` to look at.

If you change the project in Concat, export it from there. Rendering again stops, so your changes are safe; `--rebuild` throws them away and starts over.

## Learning from a video you like

`vid study <file> --slug <name>` measures the cuts, pace and loudness, and saves frames to look at. Learn the method. Don't reuse the footage, the music or the exact design.
