---
type: guide
scope: video-toolkit
last_updated: 2026-12-24
---

# Troubleshooting

Run `.\vid doctor` first. It names what is missing and how to fix it.

| What you see | What to do |
| :-- | :-- |
| `vid` is not recognized | In PowerShell, type `.\vid` from inside the toolkit folder. In Git Bash, type `./vid.sh` |
| Setup installed a program, but it "can't be found" | Open a new PowerShell window and run `setup.cmd` again |
| `winget` is missing | Install "App Installer" from the Microsoft Store |
| A download stops halfway | Run `setup.cmd` again. It carries on with what is missing |
| The voice step is very slow, or stops with a memory error | It needs about 3 GB of free memory. Close browser tabs, then try `vid voice <name> --jobs 1` |
| "the script does not say ..." | The `say` words in `shots.js` must match `text` in `scenes.json` exactly, in order |
| "the word ... is not spoken in this shot" | The message lists the words that shot has. Use one of them, or move the shot |
| "The script changed after the voice was made" | Run `vid voice <name>`. Only the changed lines are spoken again |
| A drawing is missing or half drawn | `vid sheet <name>` prints the shot and the mistake |
| The render stops with "Nothing was drawn for 90 seconds" | Close some programs, then `vid render <name> --sections 2` |
| `vid end` says the voice changed before that point | The first part is different now, so use `vid render` |
| HyperFrames fails, for slides or rankings | It needs the internet, even after setup. Check the connection and try again |
| "Concat has it open" or the project is locked | Close the project in Concat and run the command again |
| Captions show the wrong spelling | Put the right words in `script.txt`, or in `text` for made voices |
| `vid check` lists odd differences | The listening model mishears names and numbers. Listen to that spot before changing anything |
| A name or number is said wrong | Spell it the way it sounds in `speak`. See `voices.md` |

## Starting fresh

Delete the project's `render` folder to build it again from nothing. Deleting `audio` makes every line again. Delete `.venv` and run `setup.cmd` to reinstall the packages.

## Still stuck

Open the folder in Claude Code, paste the message you got, and say what you were doing.
