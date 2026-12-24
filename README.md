---
type: readme
scope: video-toolkit
last_updated: 2026-12-24
---

# Video toolkit

This makes short vertical videos (1080x1920, for TikTok, Reels and Shorts) on your own Windows computer. You write a script. It speaks the script with a computer voice, draws pictures that move with the words, adds quiet music, and saves an MP4. It can also cut a clip you filmed.

It is built to be used with Claude Code: you say what you want, and Claude does the steps below. You can run every step by hand too.

## What it can make

| Template | What you get |
| :-- | :-- |
| `cowboy` | A story told with drawings, in the Credit Cowboy look: white page, navy figures |
| `night` | The same kind of story as glowing outlines on dark navy |
| `slides` | Text cards, numbers, bars and lists that appear as they are spoken. The fastest to make |
| `vlog` | Your clips cut to a voiceover, with captions and a clock label |
| `ranking` | A tier list that fills in as you name each item |
| `talking-head` | You talking to the camera, with silences and bad takes cut out and captions added |
| `cards` | Cards, labels and cutaways on top of a clip you filmed |

## What you need

- Windows 10 or 11, about 5 GB of free disk space, and 8 GB of memory (16 is better).
- [Git](https://git-scm.com/download/win), to get the toolkit and its updates.
- [Claude Code](https://claude.com/claude-code), if you want Claude to do the work.

Setup checks for these and offers to install them: Python 3.13, FFmpeg (cuts and joins video), Node.js (runs the drawings) and Google Chrome (draws the frames).

## Set it up

1. Open PowerShell in the folder where you want the toolkit, and copy it from GitHub. The person who invited you has the address.

   ```powershell
   git clone <address> video-toolkit
   ```

2. Go into the folder and run setup. It asks before it installs any program, and it is safe to run again.

   ```powershell
   cd video-toolkit
   ```

   ```powershell
   .\setup.cmd
   ```

   The first time, it downloads about 2.3 GB, which can take 10 to 40 minutes. If it installs a program and then can't find it, open a new PowerShell window and run it again.

3. Check that everything is there. This changes nothing, and it tells you in plain words what is missing.

   ```powershell
   .\vid doctor
   ```

## Make your first video

Start with a finished example. It is about a made-up coffee company, and everything in it is there for you to look at and change.

```powershell
.\vid new my-first --example cowboy
```

```powershell
.\vid voice my-first
```

```powershell
.\vid render my-first
```

```powershell
.\vid check my-first
```

The video is `projects\my-first\out.mp4`. Watch it with the sound on. Swap `cowboy` for `night` to see the other look.

## Make your own

Open the toolkit folder in Claude Code and say what you want, for example:

> Make a 40-second video in the cowboy look about how a loan can sink a good company.

Claude writes the script and stops. Read it, check the facts, and say yes before it makes the voice. When the video is done, listen to all of it before you post it: Claude can't hear.

To do it by hand:

1. `.\vid new coffee-loan --template cowboy`
2. Write your script in `projects\coffee-loan\scenes.json`, and your drawings in `shots.js` beside it.
3. `.\vid sheet coffee-loan --draft` saves one picture of every shot, before there is a voice.
4. `.\vid voice coffee-loan`, then `.\vid render coffee-loan`, then `.\vid check coffee-loan`.

Type `.\vid` for every command and `.\vid list` for every template.

## Where files go

| Folder | What is in it |
| :-- | :-- |
| `projects\` | Your videos, one folder each. Git ignores it, so nothing in it is ever uploaded |
| `templates\` | Blank starting points. `vid new` copies one into `projects\` |
| `examples\` | The two finished examples |
| `looks\` | The drawing pieces: people, buildings, coins, charts, and the page around them |
| `docs\` | Short guides, listed below |
| `scripts\`, `assets\` | The programs, fonts, music and sounds |

To keep your videos in another folder, copy `local.example.json` to `local.json` and change `projects`.

## Get updates

```powershell
git pull
```

```powershell
.\setup.cmd
```

Your `projects` folder and `local.json` are left alone.

## An editor for footage

The `cards` template needs Concat, a free video editor, and `talking-head` uses it unless you choose otherwise. It lets you open the finished edit and fix a cut or a caption by hand. Download the installer from [its releases page](https://github.com/jub0t/Concat/releases) and install it for yourself. It is young software, so check every video it exports.

## Guides

- [Looks and drawing pieces](docs/looks-and-drawing.md)
- [Voices](docs/voices.md)
- [Script writing](docs/script-writing.md)
- [Footage editing](docs/footage-editing.md)
- [Licenses: what you may post and share](docs/licenses.md)
- [Troubleshooting](docs/troubleshooting.md)
