"""Talking-head edit as a Concat project you can open and fix by hand.

  python scripts/concat_edit.py <project> [--script script.txt] [--export]

Uses the same transcript.json and drop.json as cut_footage.py, and the same cut
rules (silences closed, cuts at the quietest point next to removed words, a punch-in
on every other range). Instead of rendering, it builds <project>/concat/, a Concat
project with every cut, caption and audio setting as its own editable piece:

  - footage on lane 1, cut into ranges, every other one punched in around eye level
  - captions from the script (Whisper only gives timing), up to 4 words or
    18 characters a line, the spoken word in gold and numbers in the accent colour
  - one sound layer: Enhance Voice, then Normalize Loudness to -16 LUFS

With --export it also renders <project>/out.mp4 (takes about as long as the video plays).
Open the folder in Concat (File > Open) to change anything by hand.
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

from align import decode_audio, match_script
from build_video import caption_groups
from concat_client import Concat, export_video, fresh_project, save_project
from cut_footage import keep_ranges, retime
from toolkit import project_dir

FONT_DIRS = [Path("C:/Windows/Fonts"), Path.home() / "AppData/Local/Microsoft/Windows/Fonts"]
CAPTION = {  # house style colours from assets/theme.css (paper theme)
    "plate": "#1d1a16e6", "ink": "#f4efe4", "on": "#ffc24b", "number": "#ff8a5c",
}


def house_font():
    """Be Vietnam Pro when Windows has it, else Concat's built-in face."""
    for folder in FONT_DIRS:
        if folder.exists() and any("bevietnampro" in f.name.lower().replace(" ", "").replace("-", "")
                                   for f in folder.iterdir()):
            return "Be Vietnam Pro"
    return None


def caption_entries(words):
    """One caption per spoken word, each showing its whole line, so that word can be lit."""
    entries = []
    groups = caption_groups(words)
    for g, group in enumerate(groups):
        line_end = groups[g + 1][0]["start"] if g + 1 < len(groups) else group[-1]["end"] + 0.15
        text = " ".join(w["text"] for w in group)
        numbers, pos = [], 0
        for w in group:
            if re.search(r"[0-9]", w["text"]):
                numbers.append((pos, pos + len(w["text"])))
            w["_pos"] = pos
            pos += len(w["text"]) + 1
        for j, w in enumerate(group):
            start = group[0]["start"] if j == 0 else w["start"]
            end = group[j + 1]["start"] if j + 1 < len(group) else line_end
            if end - start < 0.02:
                continue
            entries.append({"start": round(start, 3), "end": round(end, 3), "text": text,
                            "lit": (w["_pos"], w["_pos"] + len(w["text"])), "numbers": numbers})
    return entries


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--script", help="captions use this spelling; Whisper only gives timing")
    ap.add_argument("--punch", type=float, default=1.12, help="zoom on every other range; 1 turns it off")
    ap.add_argument("--focus-y", type=float, default=0.46, help="eye level, 0 top to 1 bottom")
    ap.add_argument("--enhance", type=float, default=60, help="Enhance Voice amount, 0 turns it off")
    ap.add_argument("--loudness", type=float, default=-16, help="target LUFS")
    ap.add_argument("--caption-y", type=float, default=0.24, help="caption centre, fraction of height below the middle")
    ap.add_argument("--export", action="store_true", help="also render out.mp4")
    ap.add_argument("--rebuild", action="store_true", help="build again even if the project was edited by hand in Concat")
    args = ap.parse_args()

    project = project_dir(args.project)
    data = json.loads((project / "transcript.json").read_text(encoding="utf-8"))
    source = project / data["source"]
    dropped = set()
    if (project / "drop.json").exists():
        for first, last in json.loads((project / "drop.json").read_text(encoding="utf-8")):
            dropped.update(range(first, last + 1))
    kept = [w for w in data["words"] if w["n"] not in dropped]
    if not kept:
        sys.exit("Nothing left to keep; check drop.json")
    ranges = keep_ranges(kept, data["duration"], data["words"], decode_audio(source))
    total = sum(b - a for a, b in ranges)
    words = retime(kept, ranges)
    if args.script:
        script = Path(args.script)
        if not script.is_absolute():
            script = project / script
        words = match_script(script.read_text(encoding="utf-8"), words, total)
        missing = [w["text"] for w in words if not w.get("heard", True)]
        if missing:
            print(f"script words not heard (timing estimated): {' '.join(missing[:20])}")
    else:
        print("no --script: captions use Whisper's spelling; check names before handing over")

    folder = project / "concat"
    t0 = time.time()
    with Concat() as cc:
        P = str(folder)
        fresh_project(cc, folder, {"width": 1080, "height": 1920, "rateNum": 30, "rateDen": 1}, args.rebuild)
        media = cc.call("media_import", path=P, file=str(source))
        media_id = media.get("createdId") or next(m["id"] for m in media["media"] if Path(m["path"]) == source)

        # Footage: the whole take, split at every range edge, the rest ripple-deleted
        def lane():
            clips = cc.call("timeline_read", path=P)["timeline"]["clips"]
            return sorted([c for c in clips if c["track"] == "T1"], key=lambda c: c["start"])

        cc.call("clip_add", path=P, mediaId=media_id, trackId="T1", start=0)
        for t in sorted({t for ab in ranges for t in ab} - {0.0}):
            cc.call("clips_split", path=P, clipIds=[c["id"] for c in lane()], time=t)
        drop = [c["id"] for c in lane() if not any(abs(c["sourceStart"] - a) < 0.005 for a, _ in ranges)]
        if drop:
            cc.call("clips_remove", path=P, clipIds=drop, ripple=True)
        pieces = lane()
        if len(pieces) != len(ranges):
            sys.exit(f"expected {len(ranges)} pieces, Concat has {len(pieces)}")
        eye = args.focus_y - 0.5
        for i, clip in enumerate(pieces):
            zoom = args.punch if i % 2 else 1.0
            cc.call("clip_transform", path=P, clipId=clip["id"], scale=zoom, offsetY=eye * (1 - zoom))
        out_at = pieces[-1]["start"] + pieces[-1]["duration"]

        # Audio: one sound layer over the whole cut
        if args.enhance > 0 or args.loudness:
            chain = []
            if args.enhance > 0:
                chain.append({"id": "concat.enhance-voice", "params": {"amount": args.enhance}})
            chain.append({"id": "concat.loudness", "params": {"target": args.loudness}})
            layer = cc.call("effect_layer_add", path=P, effectId=chain[0]["id"], name="Voice",
                            sound=True, start=0, duration=out_at)["createdId"]
            cc.call("clip_update", path=P, clipId=layer, patch={"filters": chain})

        # Captions
        entries = caption_entries(words)
        style = {"fontSize": 0.034, "fontWeight": 700, "color": CAPTION["ink"], "background": CAPTION["plate"],
                 "backgroundPaddingX": 0.02, "backgroundPaddingY": 0.012, "backgroundRadius": 0.01, "shadow": False}
        font = house_font()
        if font:
            style["fontFamily"] = font
        before = {c["id"] for c in cc.call("timeline_read", path=P)["timeline"]["clips"]}
        cc.call("captions_add", path=P, captions=[{k: e[k] for k in ("start", "end", "text")} for e in entries],
                offsetY=args.caption_y, style=style)
        new = [c for c in cc.call("timeline_read", path=P)["timeline"]["clips"] if c["id"] not in before]
        by_start = {}
        for c in new:
            by_start.setdefault(round(c["start"], 3), c["id"])
        for e in entries:
            clip = by_start.get(e["start"])
            if not clip:
                continue
            for a, b in e["numbers"]:
                cc.call("title_style_words", path=P, clipId=clip, start=a, end=b, patch={"color": CAPTION["number"]})
            cc.call("title_style_words", path=P, clipId=clip, start=e["lit"][0], end=e["lit"][1],
                    patch={"color": CAPTION["on"]})

        save_project(cc, folder)
        check = folder / "check"
        check.mkdir(exist_ok=True)
        for t in [0.5] + [sum(b - a for a, b in ranges[: i + 1]) - 0.3 for i in range(len(ranges))]:
            cc.call("preview_frame", path=P, time=round(t, 2), width=540, height=960, output=str(check / f"{t:06.2f}.png"))
        print(f"built {folder} in {time.time() - t0:.0f}s: {len(ranges)} ranges, {out_at:.1f}s, "
              f"{len(entries)} caption states, font {font or 'Concat default (install Be Vietnam Pro)'}")

        if args.export:
            export_video(cc, folder, project / "out.mp4")


if __name__ == "__main__":
    main()
