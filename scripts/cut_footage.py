"""Talking-head edit: transcribe, cut silences and bad takes, build a captioned reel.

  python scripts/cut_footage.py transcribe <project> --video raw.mp4 [--language en]
      Writes transcript.json: every heard word, numbered, with timings.
  python scripts/cut_footage.py cut <project> [--script script.txt]
      Reads optional drop.json, a list of [first, last] word numbers to remove
      (false starts and retakes). Cuts silences too, then writes render/ ready for
      HyperFrames. With --script, captions use your spelling instead of Whisper's.

Cuts err on the safe side: padding is kept around words, because leaving a short
pause in is better than clipping a syllable.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

from align import decode_audio, load_whisper, match_script, transcribe
from build_video import caption_tags, esc, media_seconds, scene_image, use_media, write_credits
from mix_audio import mix
from toolkit import project_dir, settings

ENGINE = Path(__file__).resolve().parent.parent
MAX_PAUSE = 0.30
PAD = 0.10
SNAP = 0.06
AUDIO_RATE = 16000  # what align.decode_audio returns


def run(cmd):
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        sys.exit(f"Command failed: {cmd[0]}\n{result.stderr[-1500:]}")
    return result.stdout


def probe_duration(path):
    return float(
        run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).strip()
    )


def cmd_transcribe(args):
    project = project_dir(args.project, must_exist=False)
    project.mkdir(parents=True, exist_ok=True)
    source = project / ("source" + Path(args.video).suffix.lower())
    if Path(args.video).resolve() != source.resolve():
        shutil.copy(args.video, source)
    words = transcribe(load_whisper(), source, args.language)
    for i, word in enumerate(words):
        word["n"] = i
    data = {"source": source.name, "language": args.language, "duration": probe_duration(source), "words": words}
    (project / "transcript.json").write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(words)} words heard in {data['duration']:.1f}s")
    print(" ".join(f"[{w['n']}]{w['text']}" for w in words))


def frame_filter(zoom, focus_y):
    """Fill the 1080x1920 frame, zoomed in around a height given as a fraction of it.

    Every other range is zoomed, so a jump cut reads as a deliberate punch-in.
    """
    fill = "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,crop=1080:1920"
    if zoom <= 1:
        return fill
    width, height = round(1080 * zoom / 2) * 2, round(1920 * zoom / 2) * 2
    return (
        f"{fill},scale={width}:{height}:flags=lanczos,"
        f"crop=1080:1920:{(width - 1080) // 2}:{round((height - 1920) * focus_y)}"
    )


def quietest(audio, around):
    """The quietest moment within SNAP seconds of a time, for placing a cut."""
    first = max(int((around - SNAP) * AUDIO_RATE), 0)
    last = min(int((around + SNAP) * AUDIO_RATE), len(audio))
    size = AUDIO_RATE // 100
    if last - first <= size:
        return around
    levels = [(np.mean(audio[i : i + size] ** 2), i) for i in range(first, last - size, size // 2)]
    return (min(levels)[1] + size // 2) / AUDIO_RATE


def keep_ranges(words, duration, all_words, audio):
    """Merge kept words into ranges, closing any pause longer than MAX_PAUSE.

    Next to a removed word there may be no silence to pad into, so the cut goes
    at the quietest point between the two words. Padding there would bring back
    a fragment of the removed word.
    """
    kept = {w["n"] for w in words}
    by_number = {w["n"]: w for w in all_words}
    ranges = []
    for word in words:
        start = max(word["start"] - PAD, 0.0)
        end = min(word["end"] + PAD, duration)
        before, after = by_number.get(word["n"] - 1), by_number.get(word["n"] + 1)
        if before and before["n"] not in kept:
            start = quietest(audio, (before["end"] + word["start"]) / 2)
        if after and after["n"] not in kept:
            end = quietest(audio, (word["end"] + after["start"]) / 2)
        if ranges and word["n"] == ranges[-1]["last_n"] + 1 and word["start"] - ranges[-1]["last_end"] <= MAX_PAUSE:
            ranges[-1]["end"] = end
        else:
            if ranges:
                # Never let padding overlap the previous range.
                start = max(start, ranges[-1]["end"])
            ranges.append({"start": start, "end": end})
        ranges[-1]["last_end"] = word["end"]
        ranges[-1]["last_n"] = word["n"]
    return [(r["start"], r["end"]) for r in ranges]


def retime(words, ranges):
    """Move word timings onto the cut timeline."""
    out, offset, index = [], 0.0, 0
    for word in words:
        while word["start"] >= ranges[index][1] and index < len(ranges) - 1:
            offset += ranges[index][1] - ranges[index][0]
            index += 1
        base = offset - ranges[index][0]
        out.append({**word, "start": max(word["start"] + base, 0.0), "end": word["end"] + base})
    return out


def build_overlays(project, render, word_starts, duration):
    """Read overlays.json: b-roll cutaways and image cards timed to spoken words.

    Each entry: {"word": n, "seconds": 3, "video": "media/x.mp4", "from": 0}
            or: {"word": n, "seconds": 3, "image": "media/x.jpg", "label": "..."}
    "word" is the number from transcript.json. Your voice keeps playing throughout.
    """
    path = project / "overlays.json"
    if not path.exists():
        return "", []
    tags, cues, used = [], [], set()
    for i, item in enumerate(json.loads(path.read_text(encoding="utf-8"))):
        if item["word"] not in word_starts:
            sys.exit(f"overlays.json entry {i + 1}: word {item['word']} was cut or does not exist")
        start = word_starts[item["word"]]
        span = min(float(item.get("seconds", 3)), duration - start)
        timing = f'data-start="{start:.3f}" data-duration="{span:.3f}"'
        if item.get("video"):
            source = use_media(project, render, item["video"], used)
            offset = float(item.get("from", 0))
            if media_seconds(source) - offset < span:
                sys.exit(f"{source.name} is too short for a {span:.1f}s cutaway from {offset}s")
            tags.append(
                f'<video class="clip bg cutaway" src="{esc(item["video"])}" {timing} '
                f'data-media-start="{offset}" muted data-track-index="1"></video>'
            )
        else:
            use_media(project, render, item["image"], used)
            card = scene_image({"image": item["image"], "label": item.get("label")})
            tags.append(f'<section id="o{i}" class="clip scene" {timing} data-track-index="1">{card}</section>')
            cues.append({"id": f"o{i}", "start": start, "end": start + span})
    write_credits(project, used)
    return "".join(tags), cues


def dropped_words(project):
    """Word numbers removed by drop.json, a list of [first, last] pairs."""
    path = project / "drop.json"
    dropped = set()
    if path.exists():
        for first, last in json.loads(path.read_text(encoding="utf-8")):
            dropped.update(range(first, last + 1))
    return dropped


def rough_cut(project, punch, focus_y):
    """Cut the clip to the kept words and write render/rough.mp4.

    Returns the file, the transcript, the kept words on the cut's own clock, the ranges and
    the removed word numbers.
    """
    data = json.loads((project / "transcript.json").read_text(encoding="utf-8"))
    source = project / data["source"]
    dropped = dropped_words(project)
    kept = [w for w in data["words"] if w["n"] not in dropped]
    if not kept:
        sys.exit("Nothing left to keep; check drop.json")

    ranges = keep_ranges(kept, data["duration"], data["words"], decode_audio(source))
    render = project / "render"
    render.mkdir(exist_ok=True)

    chains = []
    for i, (start, end) in enumerate(ranges):
        chains.append(
            f"[0:v]trim={start:.3f}:{end:.3f},setpts=PTS-STARTPTS,"
            f"{frame_filter(punch if i % 2 else 1.0, focus_y)},setsar=1[v{i}];"
        )
        # Short fades at each cut stop audible clicks.
        chains.append(
            f"[0:a]atrim={start:.3f}:{end:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.01,afade=t=out:st={max(end - start - 0.01, 0):.3f}:d=0.01[a{i}];"
        )
    joined = "".join(f"[v{i}][a{i}]" for i in range(len(ranges)))
    graph = (
        "".join(chains)
        + f"{joined}concat=n={len(ranges)}:v=1:a=1[v][a];"
        + "[v]fps=30[vout]"
    )
    graph_file = project / "cut.filter"
    graph_file.write_text(graph, encoding="utf-8")
    rough = render / "rough.mp4"
    run([
        "ffmpeg", "-y", "-v", "error", "-i", str(source), "-/filter_complex", str(graph_file),
        "-map", "[vout]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "fast",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(rough),
    ])
    return rough, data, retime(kept, ranges), ranges, dropped


def cmd_cut(args):
    project = project_dir(args.project)
    rough, data, timed, ranges, dropped = rough_cut(project, args.punch, args.focus_y)
    render = project / "render"
    duration = probe_duration(rough)

    word_starts = {w["n"]: w["start"] for w in timed}
    overlay_tags, cues = build_overlays(project, render, word_starts, duration)
    if args.script:
        script = Path(args.script)
        script_text = (script if script.exists() else project / args.script).read_text(encoding="utf-8")
        timed = match_script(script_text, timed, duration)

    captions = caption_tags(timed)

    shutil.copy(ENGINE / "assets" / "theme.css", render / "theme.css")
    shutil.copy(ENGINE / "assets" / "runtime.js", render / "runtime.js")
    fonts = render / "fonts"
    fonts.mkdir(exist_ok=True)
    for f in (ENGINE / "assets" / "fonts" / "fontsource-be-vietnam-pro" / "files").glob("*-[47]00-normal.woff2"):
        shutil.copy(f, fonts / f.name)

    # The rendered sound is always the mix, so phone audio gets normalized with or
    # without music. The footage itself plays muted.
    report = mix(rough, render / "voice.wav", music={"track": args.music} if args.music else None)
    print(f"mixed audio: {report}")
    footage_tags = (
        f'<video id="footage" class="clip" src="rough.mp4" data-start="0" data-duration="{duration:.3f}" '
        f'muted data-track-index="0"></video>'
        f'<audio id="voice" src="voice.wav" data-start="0" data-duration="{duration:.3f}" data-volume="1" '
        f'data-track-index="1"></audio>'
    )

    page = f"""<!doctype html>
<html lang="{esc(data.get('language') or 'vi')}" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<link rel="stylesheet" href="theme.css" />
<style>#footage {{ position: absolute; inset: 0; width: 1080px; height: 1920px; object-fit: cover; }}</style>
</head>
<body class="theme-paper">
<div id="root" data-composition-id="main" data-start="0" data-duration="{duration:.3f}" data-width="1080" data-height="1920">
{footage_tags}
{overlay_tags}
<div id="captions">{''.join(captions)}</div>
</div>
<script>window.SCENE_CUES = {json.dumps(cues)};</script>
<script src="runtime.js"></script>
</body>
</html>
"""
    (render / "index.html").write_text(page, encoding="utf-8")
    print(
        f"cut {data['duration']:.1f}s down to {duration:.1f}s across {len(ranges)} ranges; "
        f"removed {len(dropped)} words"
    )


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    t = sub.add_parser("transcribe")
    t.add_argument("project")
    t.add_argument("--video", required=True)
    t.add_argument("--language", default=settings().get("language", "en"), help="language you speak in the clip, such as en or vi")
    t.set_defaults(func=cmd_transcribe)
    c = sub.add_parser("cut")
    c.add_argument("project")
    c.add_argument("--script")
    c.add_argument("--music", help="track name from assets/audio/music")
    c.add_argument("--punch", type=float, default=1.12, help="zoom on every other range; 1 turns it off")
    c.add_argument("--focus-y", type=float, default=0.46, help="height the zoom centers on, 0 top to 1 bottom; use eye level")
    c.set_defaults(func=cmd_cut)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
