---
name: make-video
description: Make or edit a short vertical video (TikTok, Reels, Shorts) with this toolkit. Use for turning a topic, text or link into a voiced video with drawings or text cards, for a voiceover vlog, a ranking video, a talking-head edit, or cards and labels on footage, and for changing or checking a video already in projects/.
type: skill
scope: video-toolkit
last_updated: 2026-12-24
---

# Make a video

Every command below starts with `vid`. In PowerShell that is `.\vid`, and in Git Bash `./vid.sh`, run from the toolkit folder.

## 1. Understand the job

Work these out from the request, and ask about the rest in one short message: what it is about, who it is for, how long (30 to 60 seconds unless they say), which language, and whether it will be posted.

Pick the template:

| They have | Template |
| :-- | :-- |
| A story or an idea to explain | `cowboy` or `night` |
| A few facts or steps, wanted quickly | `slides` |
| Clips of a day or a place, and a voiceover | `vlog` |
| A list to rank, filmed talking | `ranking` |
| A clip of someone talking | `talking-head` |
| A clip that needs names, cards or cutaways | `cards` |

Then run `vid new <name> --template <template>`. If `vid` says setup is not done, show them the setup part of `README.md`.

## 2. Script, then stop

Read `docs/script-writing.md`, then write the script. Show them:

- every line as it will be heard, with a guess at the length (about 170 words a minute)
- the source for each fact, with a link you opened
- anything that is an example or a guess

**Stop here until they say yes.** A change after the voice and render costs far more than a change now.

For footage, transcribe first with `vid transcribe <name> --video <file>`, then show the exact words you would cut and how the rest reads. Never cut in a way that changes what the person meant. **Stop here too.**

## 3. Build it

**Drawn videos (`cowboy`, `night`).** Put the approved script in `scenes.json`: `text` is what the viewer reads, `speak` is what the voice says when that differs. Write one shot for each idea in `shots.js`, using the pieces in `docs/looks-and-drawing.md`. Then:

1. `vid sheet <name> --draft`, look at the picture, and fix what is wrong in one round.
2. `vid voice <name>`
3. `vid render <name>`

**Slides.** Fill in `scenes.json`, then `vid voice` and `vid render`. `docs/looks-and-drawing.md` lists the scene types.

**Footage (`vlog`, `ranking`, `talking-head`, `cards`).** Follow the matching part of `docs/footage-editing.md`.

Run voices and renders in the background.

## 4. Check it

1. `vid check <name>` and read every line it prints.
2. Look at `check/sheet.jpg` once. Text fits, nothing overlaps, names and numbers match the script, and no picture says something the script does not.
3. Fix real problems in one round. For a drawn video changed near the end, use `vid end <name> --from <second>`.

If the second try is still wrong, stop and explain the problem instead of trying more fixes.

## 5. Hand it over

Give them the path to `out.mp4`, the length and loudness, and a short list of lines to listen to: names, numbers, and anything `vid check` heard differently. Say plainly that you have not heard it.

Before they post, remind them of what applies:

- They have listened to the whole video.
- `credits.txt`, if there is one, goes in the post description.
- Logos and pictures of real people need a reason to be there. A free license covers the picture, not the brand or the person in it.
- Some platforms ask you to label computer voices.
- Music and voice terms are in `docs/licenses.md`.
