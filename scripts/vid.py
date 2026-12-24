"""The one command for making videos. Run "vid" on its own for help.

  vid new <name> --template cowboy     start a video (vid list shows every template)
  vid voice <name>                     make the voice and word times
  vid sheet <name> [--draft]           one picture showing every shot of a drawn video
  vid render <name>                    make out.mp4
  vid end <name> --from 42             after a change near the end, redraw only from that second
  vid check <name>                     measure the finished video and compare its words with the script
  vid transcribe <name> --video <file> write down every word of a clip you recorded
  vid keep <name>, vid fillers <name>  choose which recorded words stay, and find the ums
  vid media search|get|add <name> ...  find free pictures and clips, and keep their credits
  vid study <video> --slug <name>      measure a video you want to learn from
  vid list                             templates, examples and your projects
  vid doctor                           what is installed and what is missing
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlencode

from toolkit import ENGINE, HYPERFRAMES, need_browser, project_dir, projects_root, read_json, run, slugify, write_json

SCRIPTS = ENGINE / "scripts"
NEXT = {
    "drawn": ["Write the script in scenes.json and get it approved.", "vid sheet {name} --draft", "vid voice {name}", "vid render {name}", "vid check {name}"],
    "slides": ["Write the script in scenes.json and get it approved.", "vid voice {name}", "vid render {name}", "vid check {name}"],
    "vlog": ["Put your clips in clips/ and fill in vlog.json.", "vid voice {name}", "vid render {name}", "vid check {name}"],
    "ranking": ["vid transcribe {name} --video <your clip>", "Fill in ranking.json, then: vid render {name}", "vid check {name}"],
    "talking": ["vid transcribe {name} --video <your clip>", "Agree on what to cut, then: vid keep {name}", "vid render {name}", "vid check {name}"],
    "cards": ["Put your clip in clips/ and fill in cards.json.", "vid render {name} --plan", "vid render {name}", "vid check {name}"],
}


def script(name, *options):
    """Run another script of the toolkit and stop here if it fails."""
    done = subprocess.run([sys.executable, str(SCRIPTS / name), *map(str, options)])
    if done.returncode:
        sys.exit(done.returncode)


def info(project):
    """What kind of video this is, from project.json, or worked out from its files."""
    path = project / "project.json"
    if path.exists():
        return read_json(path)
    if (project / "scenes.json").exists():
        return {"kind": "drawn" if read_json(project / "scenes.json").get("look") else "slides"}
    for file, kind in (("vlog.json", "vlog"), ("ranking.json", "ranking"), ("cards.json", "cards"), ("transcript.json", "talking")):
        if (project / file).exists():
            return {"kind": kind}
    sys.exit(f"{project} is not a video project. Start one with: vid new <name> --template cowboy")


def folders(path):
    return sorted(p for p in path.iterdir() if (p / "project.json").exists()) if path.is_dir() else []


def cmd_list(_):
    print("Templates (vid new <name> --template ...):")
    for p in folders(ENGINE / "templates"):
        print(f"  {p.name:13}{read_json(p / 'project.json')['about']}")
    print("Finished examples to copy and play with (vid new <name> --example ...):")
    for p in folders(ENGINE / "examples"):
        print(f"  {p.name:13}{read_json(p / 'project.json')['about']}")
    root = projects_root()
    mine = [p.name for p in sorted(root.iterdir()) if p.is_dir() and not p.name.startswith("_")] if root.is_dir() else []
    print(f"Your projects, in {root}:\n  {', '.join(mine) or 'none yet'}")


def cmd_new(args):
    name = slugify(args.name)
    if not name:
        sys.exit("Give the project a name made of letters and numbers, such as coffee-loan")
    source = ENGINE / ("examples" if args.example else "templates") / (args.example or args.template)
    if not (source / "project.json").exists():
        known = ", ".join(p.name for p in folders(source.parent))
        sys.exit(f"There is no '{source.name}'. Choose one of: {known}")
    target = projects_root() / name
    if target.exists():
        sys.exit(f"{target} already exists. Pick another name.")
    shutil.copytree(source, target)
    about = read_json(target / "project.json")
    about.pop("about", None)
    write_json(target / "project.json", {"name": name, **about, "started": date.today().isoformat()})
    for folder in about.get("folders", []):
        (target / folder).mkdir(exist_ok=True)
    print(f"Started {target}\nNext:")
    for step in NEXT[about["kind"]]:
        print("  " + step.format(name=name))


def cmd_voice(args):
    project = project_dir(args.name)
    kind = info(project)["kind"]
    if kind == "vlog":
        return script("build_vlog.py", project, "--voice-only")
    if kind not in ("drawn", "slides"):
        sys.exit("This kind of video uses the voice in your recording. Run: vid transcribe")
    script("make_voice.py", project, "--jobs", args.jobs, *(["--force"] if args.force else []))
    if kind == "drawn":
        script("tighten.py", project)


def browser_page(browser, address, *options):
    with tempfile.TemporaryDirectory(prefix="vid-", ignore_cleanup_errors=True) as profile:
        done = subprocess.run(
            [str(browser), "--headless=new", "--disable-gpu", "--no-first-run", "--disable-extensions", "--allow-file-access-from-files",
             f"--user-data-dir={profile}", "--hide-scrollbars", "--virtual-time-budget=6000", *options, address],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        time.sleep(0.3)
    return done.stdout


def cmd_sheet(args):
    project = project_dir(args.name)
    if info(project)["kind"] != "drawn":
        sys.exit("vid sheet is for drawn videos. Use vid render, then vid check, for this one.")
    from build_drawn import build

    build(project, args.draft)
    query = {}
    if args.shots:
        first, _, last = args.shots.partition("-")
        query.update(a=first, b=last or first)
    if args.times:
        query["t"] = args.times
    if args.full:
        query["full"] = 1
    browser = need_browser()
    address = (project / "render" / "sheet.html").as_uri() + ("?" + urlencode(query) if query else "")
    page = browser_page(browser, address, "--dump-dom")
    size = re.search(r"<title>(\d+)x(\d+)</title>", page)
    if not size:
        sys.exit("The browser could not draw the sheet. Run vid doctor, and check shots.js.")
    errors = re.search(r'<pre id="errors">(.*?)</pre>', page, re.S).group(1).strip()
    (project / "check").mkdir(exist_ok=True)
    picture = project / "check" / "drawings.png"
    picture.unlink(missing_ok=True)
    browser_page(browser, address, f"--window-size={size.group(1)},{size.group(2)}", f"--screenshot={picture}")
    if not picture.exists():
        sys.exit("The browser did not save the picture. Close other windows and try again.")
    print(f"look at {picture}")
    if errors:
        sys.exit("These drawings failed:\n" + errors.replace("&gt;", ">").replace("&lt;", "<").replace("&amp;", "&"))


def hyperframes(project, out):
    """Render the page in render/ with HyperFrames."""
    npx = shutil.which("npx")
    if not npx:
        sys.exit("Node.js is not installed. Run setup.cmd.")
    (project / "render" / "hyperframes.json").write_text('{ "paths": { "assets": "assets" }, "media": { "autoProxy": true } }\n')
    print("rendering with HyperFrames; this takes a few minutes for a one-minute video", flush=True)
    done = subprocess.run([npx, "--yes", HYPERFRAMES, "render", "-o", str(out), "--quiet"], cwd=project / "render",
                          env={**os.environ, "DO_NOT_TRACK": "1"})
    if done.returncode or not out.exists():
        sys.exit("HyperFrames could not render the video; its message is above. docs/troubleshooting.md may help.")


def words_before(project, second):
    """Everything about the picture before this second that comes from the script and the voice."""
    timing = read_json(project / "timing-tight.json")
    return [w for s in timing["scenes"] for w in s["words"] if w["start"] < second]


def draw(project, sections, first=0, old=None):
    out = project / "out.mp4"
    fresh = project / "render" / "new.mp4"
    fresh.unlink(missing_ok=True)
    command = ["node", SCRIPTS / "render_drawn.mjs", "--project", project, "--out", fresh, "--browser", need_browser()]
    command += ["--sections", sections] if sections else []
    command += ["--from", first, "--old", old] if first else []
    if subprocess.run([str(x) for x in command]).returncode or not fresh.exists():
        sys.exit("the render stopped; the message is above")
    if out.exists():
        os.replace(out, project / "out-previous.mp4")
    os.replace(fresh, out)
    shutil.copy(project / "timing-tight.json", project / "render" / "rendered-timing.json")
    print(f"done: {out}")


def cmd_render(args):
    project = project_dir(args.name)
    about = info(project)
    kind = about["kind"]
    if args.plan and kind != "cards":
        sys.exit("--plan is only for the cards template")
    again = ["--rebuild"] if args.rebuild else []
    if kind == "drawn":
        from build_drawn import build
        from mix_drawn import mix_drawn

        build(project)
        mix_drawn(project)
        return draw(project, args.sections)
    if kind == "vlog":
        return script("build_vlog.py", project)
    if kind == "cards":
        return script("build_cards.py", project, "--plan" if args.plan else "--export", *again)
    if kind == "talking" and about.get("editor", "concat") == "concat":
        return script("concat_edit.py", project, *talking_options(project, about), "--export", *again)
    if kind == "slides":
        script("build_video.py", project)
    elif kind == "ranking":
        script("build_ranking.py", project)
    else:
        music = about.get("music")
        script("cut_footage.py", "cut", project, *talking_options(project, about), *(["--music", music] if music else []))
    hyperframes(project, project / "out.mp4")
    print(f"done: {project / 'out.mp4'}")


def talking_options(project, about):
    options = ["--focus-y", about.get("eye_level", 0.46), "--punch", about.get("zoom", 1.12)]
    text = project / "script.txt"
    if text.exists() and text.read_text(encoding="utf-8").strip():
        options += ["--script", text]
    return options


def cmd_end(args):
    project = project_dir(args.name)
    if info(project)["kind"] != "drawn":
        sys.exit("vid end is for drawn videos. Use vid render.")
    old = project / "out.mp4"
    before = project / "render" / "rendered-timing.json"
    if not old.exists() or not before.exists():
        sys.exit("There is no earlier render to build on. Run: vid render " + project.name)
    from build_drawn import build
    from mix_drawn import mix_drawn

    shots = build(project)["shots"]
    n = max(i for i, s in enumerate(shots) if s[0] <= args.start)
    while n and shots[n][2] == "cut":  # shots joined by "cut" share one camera move, so redraw them together
        n -= 1
    second = max(shots[n][0] - 0.25, 0)
    was = [w for s in read_json(before)["scenes"] for w in s["words"] if w["start"] < second]
    if was != words_before(project, second):
        sys.exit(f"The voice changed before {second:.1f}s, so the old pictures no longer fit. Run: vid render {project.name}")
    marks = run(["ffprobe", "-v", "error", "-select_streams", "v", "-skip_frame", "nokey", "-show_entries", "frame=pts_time", "-of", "csv=p=0", old])
    first = max((round(float(x.strip(",")) * 30) for x in marks.split() if float(x.strip(",")) <= second), default=0)
    print(f"keeping the first {first / 30:.1f}s of the old video. If you also changed a drawing before that, run vid render instead.")
    mix_drawn(project)
    draw(project, args.sections, first, old)


def cmd_transcribe(args):
    project = project_dir(args.name)
    language = args.language or info(project).get("language")
    script("cut_footage.py", "transcribe", project, "--video", args.video, *(["--language", language] if language else []))


def main():
    # These hand everything after the word to another script.
    passed_on = {"media": ("fetch_media.py", None), "study": ("analyze_reference.py", None), "doctor": ("doctor.py", None),
                 "check": ("check_video.py", None), "keep": ("pick_words.py", "keep"), "fillers": ("pick_words.py", "fillers")}
    if len(sys.argv) > 1 and sys.argv[1] in passed_on:
        file, word = passed_on[sys.argv[1]]
        return script(file, *([word] if word else []), *sys.argv[2:])
    if len(sys.argv) < 2 or sys.argv[1] in ("help", "-h", "--help"):
        return print(__doc__.strip())

    ap = argparse.ArgumentParser(prog="vid", usage="run vid on its own to see every command")
    sub = ap.add_subparsers(dest="command", required=True)

    def command(name, function, project=True):
        parser = sub.add_parser(name, prog=f"vid {name}")
        parser.set_defaults(run=function)
        if project:
            parser.add_argument("name", help="your project's name")
        return parser

    command("list", cmd_list, project=False)
    new = command("new", cmd_new)
    kind = new.add_mutually_exclusive_group(required=True)
    kind.add_argument("--template")
    kind.add_argument("--example")
    voice = command("voice", cmd_voice)
    voice.add_argument("--jobs", type=int, default=0, help="lines to speak at once; left out, it picks a number for this computer")
    voice.add_argument("--force", action="store_true", help="speak every line again")
    sheet = command("sheet", cmd_sheet)
    sheet.add_argument("--draft", action="store_true", help="guess the timing, before the voice is made")
    sheet.add_argument("--shots", help="only these shots, such as 3-6")
    sheet.add_argument("--times", help="exact seconds, such as 1.5,2,2.5")
    sheet.add_argument("--full", action="store_true", help="the whole page, not only the drawing area")
    render = command("render", cmd_render)
    render.add_argument("--sections", type=int, help="drawn videos: how many parts to draw at once")
    render.add_argument("--plan", action="store_true", help="cards: only print when everything appears")
    render.add_argument("--rebuild", action="store_true", help="Concat projects: build again and lose changes made by hand in Concat")
    end = command("end", cmd_end)
    end.add_argument("--from", dest="start", type=float, required=True, help="the second where your change starts")
    end.add_argument("--sections", type=int)
    transcribe = command("transcribe", cmd_transcribe)
    transcribe.add_argument("--video", required=True)
    transcribe.add_argument("--language", help="en, vi and so on")
    args = ap.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
