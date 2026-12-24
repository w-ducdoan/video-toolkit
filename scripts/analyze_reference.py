"""Measure a reference video and start a recipe note for the library.

  python scripts/analyze_reference.py <video> --slug name [--language en]
      [--why "what you like about it"] [--source "creator or link"] [--threshold 0.2]

Writes the source copy, frames, analysis.json and a recipe note to _references/<slug>/ in
your projects folder. local.json can send the media and the note somewhere else, with
"reference_media" and "reference_notes".
The numbers are measured. Everything visual is left for a person or Claude to fill in
after reading the frames, because this script can't judge how a video feels.
"""
import argparse
import json
import re
import shutil
import statistics
import subprocess
import sys
from datetime import date
from pathlib import Path

from toolkit import projects_root, setting_path, settings

MAX_SHOT_FRAMES = 24
HOOK_TIMES = (0.0, 0.5, 1.0, 1.5, 2.0, 3.0)
NEIGHBOURS = 12  # frames either side used to judge what counts as normal motion
SPIKE_RATIO = 4.0
MIN_SHOT = 0.25


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def probe(path):
    out = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,avg_frame_rate,color_transfer:stream_side_data=rotation",
        "-of", "json", str(path),
    ])
    data = json.loads(out.stdout)
    video = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    if video is None:
        sys.exit("No video stream found")
    num, _, den = video.get("avg_frame_rate", "0/1").partition("/")
    rotation = next((d.get("rotation", 0) for d in video.get("side_data_list", []) if "rotation" in d), 0)
    width, height = video["width"], video["height"]
    if abs(int(rotation)) == 90:
        width, height = height, width
    return {
        "duration": round(float(data["format"]["duration"]), 2),
        "width": width,
        "height": height,
        "fps": round(float(num) / float(den or 1), 2),
        "hdr": video.get("color_transfer") in ("arib-std-b67", "smpte2084"),
        "audio": any(s["codec_type"] == "audio" for s in data["streams"]),
    }


def find_cuts(path, floor, spike=SPIKE_RATIO):
    """Hard cuts and punch-ins: a frame change that stands out from the motion around it.

    A fixed scene-score threshold misses punch-ins, which change a talking-head
    frame far less than a hard cut does. Comparing each frame to its neighbours
    finds both, and a moving hand or fan doesn't count as a cut. Only the top 60
    percent of the frame is compared, since word-by-word captions in the lower part
    otherwise read as a cut every half second. Tested on our own renders with known
    cut times; captions high in the frame can still add false cuts.
    """
    out = run([
        "ffmpeg", "-hide_banner", "-i", str(path), "-an", "-vf",
        "crop=iw:ih*0.6:0:0,scale=320:-2,select='gte(scene,0)',metadata=print:key=lavfi.scene_score:file=-",
        "-f", "null", "-",
    ])
    times = [float(t) for t in re.findall(r"pts_time:([\d.]+)", out.stdout)]
    scores = [float(s) for s in re.findall(r"scene_score=([\d.]+)", out.stdout)]
    cuts = []
    for i, (when, score) in enumerate(zip(times, scores)):
        around = scores[max(i - NEIGHBOURS, 0) : i] + scores[i + 1 : i + 1 + NEIGHBOURS]
        if when < MIN_SHOT or not around or score < floor or score != max(score, *around):
            continue
        if score >= statistics.median(around) * spike and (not cuts or when - cuts[-1] >= MIN_SHOT):
            cuts.append(round(when, 2))
    return cuts


def shot_stats(cuts, duration):
    edges = [0.0, *cuts, duration]
    shots = [round(b - a, 2) for a, b in zip(edges, edges[1:]) if b - a > 0.01]
    return {
        "count": len(shots),
        "per_minute": round(len(shots) / max(duration, 0.01) * 60, 1),
        "median_seconds": round(statistics.median(shots), 2),
        "longest_seconds": max(shots),
        "first_change_seconds": cuts[0] if cuts else None,
    }, edges


def loudness(path):
    out = run(["ffmpeg", "-hide_banner", "-i", str(path), "-vn", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    try:
        stats = json.loads(out.stderr[out.stderr.rindex("{") : out.stderr.rindex("}") + 1])
        return {"lufs": float(stats["input_i"]), "true_peak": float(stats["input_tp"]), "range": float(stats["input_lra"])}
    except (ValueError, KeyError):
        return None


def speech(path, language):
    """Word rate, hook text and how much of the video has speech."""
    from align import load_whisper, transcribe

    words = transcribe(load_whisper(), path, language)
    if not words:
        return {"words": 0, "words_per_second": 0, "hook_text": "", "full_text": ""}, []
    spoken = words[-1]["end"] - words[0]["start"]
    return {
        "words": len(words),
        "words_per_second": round(len(words) / max(spoken, 0.01), 2),
        "first_word_seconds": round(words[0]["start"], 2),
        "hook_text": " ".join(w["text"] for w in words if w["start"] < 3.0),
        "full_text": " ".join(w["text"] for w in words),
    }, words


def sheet(path, times, target, columns, width):
    """Pull frames at the given times into one image."""
    temp = target.parent / f"_{target.stem}"
    temp.mkdir(exist_ok=True)
    for i, t in enumerate(times):
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1", "-vf", f"scale={width}:-2", str(temp / f"{i:03d}.png")])
    rows = max(1, -(-len(times) // columns))
    run(["ffmpeg", "-y", "-v", "error", "-framerate", "1", "-i", str(temp / "%03d.png"), "-vf", f"tile={columns}x{rows}", "-frames:v", "1", str(target)])
    shutil.rmtree(temp)


def write_note(note, slug, args, info, shots, audio, talk, folder):
    def show(value, unit=""):
        return "not measured" if value is None else f"{value}{unit}"

    lines = [
        "---",
        "type: reference-recipe",
        f"workstation: {settings()['workstation']}" if settings().get("workstation") else "scope: video-toolkit",
        f"last_updated: {date.today().isoformat()}",
        "status: measured",
        f'source: "{args.source or "not given"}"',
        "---",
        "",
        f"# {slug}",
        "",
        f"**Why it is worth learning from:** {args.why or 'Ask the person who picked it.'}",
        "",
        "## Measured",
        "",
        "| Measure | Value |",
        "| :-- | :-- |",
        f"| Length | {info['duration']}s |",
        f"| Format | {info['width']}x{info['height']} at {info['fps']} fps{', HDR' if info['hdr'] else ''} |",
        f"| Shot changes | {shots['count']} shots, {shots['per_minute']} per minute |",
        f"| Median shot | {shots['median_seconds']}s |",
        f"| Longest shot | {shots['longest_seconds']}s |",
        f"| First change | {show(shots['first_change_seconds'], 's')} |",
        f"| Speech rate | {talk['words_per_second']} words per second |",
        f"| Loudness | {show(audio and audio['lufs'], ' LUFS')} |",
        "",
        "Scene detection counts visible changes, so soft fades can be missed and fast motion can be counted as a cut. Check the frames.",
        "",
        "## Hook, first 3 seconds",
        "",
        f"> {talk['hook_text'] or 'No speech detected.'}",
        "",
        "Whisper's wording; check names and terms.",
        "",
        "## Observed from frames",
        "",
        "*Claude fills this in after reading the frames, and marks anything uncertain.*",
        "",
        "- **Hook visual:**",
        "- **Captions:** size, position, words at once, highlight",
        "- **Layout:** speaker, overlays, text",
        "- **Pacing pattern:** where it speeds up or holds",
        "- **Structure:** sections and ending",
        "",
        "## Only a person can judge",
        "",
        "- Sound, music fit and how the motion feels.",
        "",
        "## Recipe for us",
        "",
        "*The technique to reuse, as settings for our tools. Don't reuse the footage, music or exact designs.*",
        "",
        "- **Use when:**",
        "- **Settings:**",
        "- **What we can't do yet:**",
        "",
        "## Files",
        "",
        f"In `{folder.parent.name}/{folder.name}/`: `hook.jpg`, `shots.jpg`, `analysis.json` and the source copy. Private study copy; don't post or share it.",
    ]
    note.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--slug", required=True)
    ap.add_argument("--language", default=None, help="speech language; omit to let Whisper detect it")
    ap.add_argument("--why", default="")
    ap.add_argument("--source", default="")
    ap.add_argument("--threshold", type=float, default=0.04, help="smallest frame change that can count as a cut")
    ap.add_argument("--force", action="store_true", help="replace an existing recipe note")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", args.slug):
        sys.exit("Slug must be lower-case letters, digits and hyphens")
    source = Path(args.video)
    if not source.exists():
        sys.exit(f"File not found: {source}")
    library = projects_root() / "_references"
    folder = setting_path("reference_media", library) / args.slug
    notes = setting_path("reference_notes", folder)
    note = notes / f"{args.slug}.md"
    if note.exists() and not args.force:
        sys.exit(f"{note} already exists; pass --force to replace it")
    folder.mkdir(parents=True, exist_ok=True)
    note.parent.mkdir(parents=True, exist_ok=True)
    copy = folder / ("source" + source.suffix.lower())
    if source.resolve() != copy.resolve():
        shutil.copy(source, copy)

    info = probe(copy)
    cuts = find_cuts(copy, args.threshold)
    shots, edges = shot_stats(cuts, info["duration"])
    audio = loudness(copy) if info["audio"] else None
    talk, words = speech(copy, args.language) if info["audio"] else ({"words": 0, "words_per_second": 0, "hook_text": "", "full_text": ""}, [])

    sheet(copy, [t for t in HOOK_TIMES if t < info["duration"]], folder / "hook.jpg", 6, 240)
    middles = [round((a + b) / 2, 2) for a, b in zip(edges, edges[1:]) if b - a > 0.01]
    if len(middles) > MAX_SHOT_FRAMES:
        step = len(middles) / MAX_SHOT_FRAMES
        middles = [middles[int(i * step)] for i in range(MAX_SHOT_FRAMES)]
    sheet(copy, middles, folder / "shots.jpg", 6, 240)

    analysis = {"file": source.name, "video": info, "cuts": cuts, "shots": shots, "audio": audio, "speech": talk, "words": words, "threshold": args.threshold}
    (folder / "analysis.json").write_text(json.dumps(analysis, ensure_ascii=False, indent=1), encoding="utf-8")
    write_note(note, args.slug, args, info, shots, audio, talk, folder)

    # A notes folder with an index.md gets a link to the new note.
    index = notes / "index.md"
    if index.exists():
        text = index.read_text(encoding="utf-8")
        link = settings().get("reference_link", "[{slug}]({slug}.md)").replace("{slug}", args.slug)
        if link not in text:
            index.write_text(text.rstrip() + f"\n- {link}\n", encoding="utf-8")

    print(json.dumps({k: analysis[k] for k in ("video", "cuts", "shots", "audio")}))
    print("hook:", talk["hook_text"])
    print("note:", note)
    print("frames:", folder)


if __name__ == "__main__":
    main()
