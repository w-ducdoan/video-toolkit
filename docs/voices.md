---
type: guide
scope: video-toolkit
last_updated: 2026-12-24
---

# Voices

Set the voice at the top of `scenes.json` or `vlog.json`. English and Vietnamese voices run on your computer, and nothing is sent anywhere.

| Voice | Setting | Notes |
| :-- | :-- | :-- |
| English | `"language": "en", "voice": "am_michael"` | The usual one. Others: `am_puck`, `am_adam`, `af_heart`, `af_bella`, `bm_george`, `bf_emma`. The first letter is American or British, the second is male or female |
| Vietnamese | `"language": "vi", "voice": "Hải Đăng"` | Needs `setup.cmd -Vietnamese`. Read `licenses.md` before you post with it |
| Google Translate | `"voice": "google"` | Sends your script to Google through a page that is not an official service. It can stop working, and you have to check Google's terms yourself. Never use it for private text |
| Your own recording | in `vlog.json`, `"voice": "audio/my-voice.m4a"` | For vlogs. Ask before you use anyone else's voice, and never copy a real person's voice without their clear yes |

## Speed and pauses

- `speed`: 1.0 is slow for a short video. Try 1.15 to 1.25. One line can have its own `speed`: quick on easy lines, slower on the number that matters. Speed works for the English and Google voices.
- `pause`: seconds of quiet after a line. Use about 0.15 between ordinary lines, and 0.3 to 0.4 after a point you want people to feel.

## Words it gets wrong

- `text` is what people read, and `speak` is what the voice says. Write numbers out in `speak`: `"speak": "six hundred thousand dollars"`.
- Spell a name the way it sounds in `speak`, and leave `text` correct.
- The Vietnamese voice reads words in capitals letter by letter. Write "PIK" as "pick" in `speak`.
- For a hard word in the Vietnamese voice, add `"takes": 8` and `"focus": "the word"`. It records eight, keeps the clearest, and leaves the others in `audio\scenes` for you to compare.

Only lines you change are spoken again. `vid voice` prints how many words the listening model recognised. A word it missed is where to listen first, not proof of a mistake.
