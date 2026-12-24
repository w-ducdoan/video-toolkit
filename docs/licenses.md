---
type: guide
scope: video-toolkit
last_updated: 2026-12-24
---

# Licenses

What came from where, and what you may do with it. This is a summary, not legal advice. The toolkit's own code has no license yet, so ask its owner before you reuse or share it.

## In this folder

| What | From | Terms |
| :-- | :-- | :-- |
| Montserrat, Be Vietnam Pro, Fraunces, Anton fonts | Their makers, listed in the `LICENSE` file beside each | SIL Open Font License: free to use in videos and to share, with that file |
| `calm-keys`, `tense-pulse`, and the three sounds | Made by `scripts/generate_audio_assets.py` | Nobody else's work |
| Credit Cowboy name and logo | The Credit Cowboy page, which owns them | For Credit Cowboy videos only. Change `brand` and `logo` for anything else |

Georgia and Franklin Gothic, in the `cowboy` look, come with Windows. They are not in this folder, so don't add them.

## Downloaded by setup

| What | Terms |
| :-- | :-- |
| Kokoro, the English voice | Apache 2.0: videos you make with it are fine to post |
| `phonemizer` and eSpeak, which Kokoro uses | GPL version 3. Using them is fine. If you ever sell or hand out this toolkit as a product, get advice first |
| Whisper and `faster-whisper`, which listen | MIT |
| HyperFrames, which renders slides | Apache 2.0 |
| GSAP, which moves things in slides | Loaded from the internet at render time, under GreenSock's free license |
| VieNeu, the Vietnamese voice | **The license of the voice model is not confirmed.** The program is Apache 2.0, but that does not cover the voice. Check with its maker before you post or earn money with it |
| FFmpeg, Node.js, Chrome, Concat | Each has its own free license. Everyone installs their own copy |

## Music

Only add a track after reading its terms, and write it in `assets/audio/LICENSES.md`.

One song used before is not in this folder: "Moon Walk" by Eugenio Mininni, from [Mixkit](https://mixkit.co/free-stock-music/mood/suspenseful/). Its license lets you use it in videos, and does not clearly allow sharing the file itself. To use it, download it from that page, save it as `assets\audio\music\moon-walk-mixkit.mp3`, and set `"track": "moon-walk-mixkit"`. Git ignores it.

Songs from TikTok or Instagram are cleared inside those apps only. Add them there when you post, not here.

## Pictures and clips

`vid media search <project> "<words>"` finds pictures you may use and change, and `vid media get <project> <number>` saves one with its credit. If a `credits.txt` appears, paste it into your post. Small previews hide things: look at the saved file at full size for signs, logos and faces before you use it.

A free license covers the photo. It does not cover the person, brand or building in it. Don't suggest that someone in a stock photo has anything to do with your story, and use a company's logo only to name that company.

Better results need a free key from [Pixabay](https://pixabay.com/api/docs/) or [Pexels](https://www.pexels.com/api/). Save it as a Windows user variable named `PIXABAY_API_KEY` or `PEXELS_API_KEY`, never in a file here.
