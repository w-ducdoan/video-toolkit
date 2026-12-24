---
type: claude-config
scope: video-toolkit
last_updated: 2026-12-24
---

# Video toolkit

Makes short vertical videos on this Windows computer. `README.md` is for people, and the steps for making a video are in `.claude/skills/make-video/SKILL.md`. Load that skill before any video work.

## Rules that always apply

1. **The script is approved before anything is made from it.** Show the full script, and wait for a clear yes before the voice or the render. For footage, show the exact words you will cut and wait for a yes.
2. **Every fact has a source.** Real names, numbers, dates and quotes need a source you opened yourself. List them with the script and put a short source line on screen. If you can't find a source, say so and leave the claim out.
3. **Made-up examples say so on screen.** Never put invented numbers next to a real company.
4. **A person listens before it is posted.** You can't hear. `vid check` compares words and loudness, which is not the same as sounding right. Name the lines most worth listening to.
5. **You never post, upload or send a video.** People do that.
6. **Nothing personal goes in the repo.** Videos, footage, voices, logos and notes stay in `projects/`, which git ignores. Never force-add an ignored file. Keys go in Windows settings, never in a file here.
7. **Report honestly.** Say what you measured, what you looked at and what nobody has checked.

## How to work

- Run everything through `vid`: `.\vid` in PowerShell, `./vid.sh` in Git Bash. Run it with no words to see every command.
- Voices and renders can take several minutes. Run them in the background.
- Look at the drawings with one `vid sheet` picture, fix them in one round, then render. After the render, look at one contact sheet. Don't read frames one by one.
- A change near the end of a drawn video needs only `vid end <name> --from <second>`.
- Write scripts to be heard. `docs/script-writing.md` has the rules.
- If a program is missing, run `vid doctor` and tell the person what it says. Don't install programs without asking.
- If a fix belongs to every video, change `scripts/` or `looks/`, then make both examples again to check them. If it belongs to one video, change that project only.

## Where to look

| Need | Read |
| :-- | :-- |
| People, buildings, charts and other drawing pieces | `docs/looks-and-drawing.md` |
| Choosing a voice, speed and hard words | `docs/voices.md` |
| Hooks, length and how lines should sound | `docs/script-writing.md` |
| Vlogs, talking heads, rankings and cards | `docs/footage-editing.md` |
| Music, fonts, pictures and voices you may use | `docs/licenses.md` |
| Something broke | `docs/troubleshooting.md` |
