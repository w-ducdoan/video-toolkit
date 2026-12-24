"""Build a voiceover vlog: your clips cut to a voiceover, with captions and a clock label.

Usage: python scripts/build_vlog.py <project> [--voice-only]

Reads vlog.json; docs/footage-editing.md explains every setting. Your clips are only read, never
changed. The voiceover is either a recording of yours or one of the toolkit's voices. Writes out.mp4.
"""
import argparse
import subprocess
import sys

from align import align_words
from build_video import caption_groups
from mix_audio import find_asset
from toolkit import ENGINE, project_dir, read_json, run, seconds, write_json

W, H, FPS, RATE = 1080, 1920, 30, 44100
ENCODE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS)]
SOUND_FILES = (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".mp4", ".mov")


def ffmpeg(*options, cwd=None):
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *options], cwd=cwd)


def voiceover(project, plan, work):
    """The voice as render/voice.wav, and every script word with its time in it."""
    voice, speed = str(plan["voice"]), float(plan.get("speed", 1.0))
    text = " ".join(line["text"] for line in plan["lines"])
    if voice.lower().endswith(SOUND_FILES):
        source = project / voice
        if not source.exists():
            sys.exit(f'"voice" in vlog.json is {voice}, but that file is not in the project')
        ffmpeg("-i", source, "-vn", "-af", f"atempo={speed},apad=pad_dur=0.25", "-ar", RATE, "-ac", 2, work / "voice.wav")
        saved = work / "voice-words.json"
        length = seconds(work / "voice.wav")
        stamp = [voice, source.stat().st_size, speed, text]
        if saved.exists() and (old := read_json(saved))["for"] == stamp:
            return old["words"], length
        from align import load_whisper

        print("listening to the voiceover for word times", flush=True)
        words = align_words(load_whisper(), work / "voice.wav", text, length, plan.get("language"))
        write_json(saved, {"for": stamp, "words": words})
        missed = [w["text"] for w in words if not w["heard"]]
        if missed:
            print(f"not heard clearly, so their timing is a guess: {' '.join(missed[:20])}")
        return words, length

    # One of the toolkit's voices: hand the lines to make_voice.py in a folder of their own.
    job = work / "voice-job"
    job.mkdir(exist_ok=True)
    write_json(job / "scenes.json", {
        "language": plan.get("language", "en"), "voice": voice, "speed": speed,
        "scenes": [{k: line[k] for k in ("text", "speak", "pause") if k in line} for line in plan["lines"]]})
    done = subprocess.run([sys.executable, str(ENGINE / "scripts" / "make_voice.py"), str(job), "--jobs", "0"])
    if done.returncode:
        sys.exit("the voice step failed; its message is above")
    ffmpeg("-i", job / "audio" / "voice.wav", "-ar", RATE, "-ac", 2, work / "voice.wav")
    timing = read_json(job / "timing.json")
    return [w for scene in timing["scenes"] for w in scene["words"]], seconds(work / "voice.wav")


def fill_frame(crop):
    first = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
    return f"{first}scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"


def blurred(boxes):
    """Soft-edged blur over private things, in the clip's own pixels: [[x, y, width, height], ...]."""
    chain = "[in]"
    for n, (x, y, w, h) in enumerate(boxes):
        feather, radius = max(min(14, w // 4, h // 4), 1), max(min(22, min(w, h) // 4 - 1), 1)
        alpha = f"255*min(1,min(min(X,W-1-X),min(Y,H-1-Y))/{feather})"
        chain += (f"split[a{n}][b{n}];[b{n}]crop={w}:{h}:{x}:{y},boxblur={radius}:3,format=rgba,"
                  f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='{alpha}'[c{n}];[a{n}][c{n}]overlay={x}:{y}[d{n}];[d{n}]")
    return chain


def make_shot(project, shot, length, out):
    """One shot of an exact length, filling the frame, with the clip's own sound if asked for."""
    silent = ["-f", "lavfi", "-i", f"anullsrc=r={RATE}:cl=stereo"]
    ending = ["-t", f"{length:.3f}", *ENCODE, "-c:a", "aac", "-ar", RATE, "-ac", 2, out]
    name = shot.get("photo") or shot.get("clip")
    source = project / "clips" / str(name)
    if not name or not source.exists():
        sys.exit(f"vlog.json asks for '{name}', which is not in {project / 'clips'}")
    if shot.get("photo"):
        crop = shot.get("crop")
        first = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
        frames = max(1, round(length * FPS))
        zoom = (f"{first}scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},"
                f"zoompan=z='min(1+0.0006*on,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},setsar=1")
        ffmpeg("-loop", 1, "-i", source, *silent, "-filter_complex", f"[0:v]{zoom}[v]", "-map", "[v]", "-map", "1:a", *ending)
        return
    start, squeeze, sound = float(shot.get("from", 0)), shot.get("timelapse"), float(shot.get("sound", 0))
    available = seconds(source) - start
    if available <= 0:
        sys.exit(f"{name} is only {available + start:.1f}s long, but a shot starts at {start}s")
    look = fill_frame(shot.get("crop")) + (",eq=brightness=0.06:gamma=1.25" if shot.get("brighten") else "")
    graph = "[0:v]" + (f"setpts=PTS*{length / min(float(squeeze), available):.5f},fps={FPS}" if squeeze else "null") + "[in];"
    graph += (blurred(shot["blur"]) if shot.get("blur") else "[in]") + look
    if not squeeze and length > available:  # hold the last frame rather than run out of footage
        print(f"  {name} runs out {length - available:.1f}s early, so its last frame is held")
        graph += f",tpad=stop_mode=clone:stop_duration={length - available + 0.2:.3f}"
    graph += "[v]"
    if sound and not squeeze:
        graph += f";[0:a]volume={sound},apad,aresample={RATE},aformat=channel_layouts=stereo[s]"
        extra, track = [], "[s]"
    else:
        extra, track = silent, "1:a"
    used = float(squeeze) if squeeze else min(length, available) + 0.3
    ffmpeg("-ss", f"{start:.3f}", "-t", f"{used:.3f}", "-i", source, *extra, "-filter_complex", graph, "-map", "[v]", "-map", track, *ending)


def ass_time(t):
    t = max(t, 0)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def ass_colour(value):
    return f"&H00{value[5:7]}{value[3:5]}{value[1:3]}&".upper()


def write_captions(path, plan, words, starts, total):
    """Subtitles with the spoken word lit up, plus each line's label at top right."""
    lit = ass_colour(plan.get("caption_color", "#ffe500"))
    clean = lambda s: s.replace("{", "(").replace("}", ")").replace("\\", "/")  # noqa: E731
    rows = []
    groups = caption_groups(words)
    order = [w for group in groups for w in group]
    index = 0
    for group in groups:
        for j in range(len(group)):
            begin = order[index]["start"]
            # Hold each word until the next one starts, so captions don't flicker off.
            end = max(order[index + 1]["start"] if index + 1 < len(order) else total, begin + 0.05)
            text = " ".join(f"{{\\c{lit}}}{clean(w['text'])}{{\\c&HFFFFFF&}}" if k == j else clean(w["text"]) for k, w in enumerate(group))
            rows.append(f"Dialogue: 0,{ass_time(begin)},{ass_time(end)},Cap,,0,0,0,,{text}")
            index += 1
    for i, line in enumerate(plan["lines"]):
        if line.get("tag"):
            end = starts[i + 1] if i + 1 < len(starts) else total
            rows.append(f"Dialogue: 1,{ass_time(starts[i])},{ass_time(end)},Tag,,0,0,0,,{clean(line['tag'])}")
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\n\n"
        "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n"
        "Style: Cap,Arial,80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,6,2,2,60,60,560,1\n"
        "Style: Tag,Arial,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,3,10,0,9,60,70,250,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    path.write_text(head + "\n".join(rows) + "\n", encoding="utf-8")


def shot_lengths(shots, length):
    """Seconds for each shot. "share" is a part of the line; shots without one split what is left."""
    given = sum(float(s.get("share", 0)) for s in shots)
    open_shots = sum(1 for s in shots if "share" not in s)
    rest = max(1 - given, 0) / open_shots if open_shots else 0
    parts = [float(s.get("share", rest)) for s in shots]
    lengths = [round(length * p / sum(parts), 3) for p in parts]
    lengths[-1] = round(length - sum(lengths[:-1]), 3)
    return lengths


def build(project, voice_only=False):
    plan = read_json(project / "vlog.json")
    for i, line in enumerate(plan["lines"], 1):
        if not line.get("shots"):
            sys.exit(f"vlog.json: line {i} has no shots")
    work = project / "render"
    (work / "shots").mkdir(parents=True, exist_ok=True)
    words, total = voiceover(project, plan, work)
    starts, index = [], 0
    for line in plan["lines"]:
        starts.append(words[index]["start"] if index else 0.0)
        index += len(line["text"].split())
    lengths = [b - a for a, b in zip(starts, starts[1:] + [total])]
    print(f"voiceover {total:.1f}s; lines start at {', '.join(f'{s:.1f}' for s in starts)}", flush=True)
    if voice_only:
        return

    pictures, sounds = [], []
    for i, (line, length) in enumerate(zip(plan["lines"], lengths), 1):
        for j, (shot, part) in enumerate(zip(line["shots"], shot_lengths(line["shots"], length)), 1):
            picture = work / "shots" / f"s{i:02d}_{j}.mp4"
            make_shot(project, shot, part, picture)
            # Exact-length plain sound per shot: joining compressed sound leaves holes in the mix.
            sound = picture.with_suffix(".wav")
            ffmpeg("-i", picture, "-vn", "-af", f"aresample={RATE},aformat=channel_layouts=stereo,apad,"
                   f"atrim=end_sample={round(part * RATE)},asetpts=PTS-STARTPTS", "-c:a", "pcm_s16le", sound)
            pictures.append(picture)
            sounds.append(sound)
            print(f"line {i} shot {j}: {part:.2f}s", flush=True)
    for name, files in (("pictures.txt", pictures), ("sounds.txt", sounds)):
        (work / name).write_text("".join(f"file 'shots/{f.name}'\n" for f in files), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", 0, "-i", "pictures.txt", "-an", "-c:v", "copy", "joined.mp4", cwd=work)
    ffmpeg("-f", "concat", "-safe", 0, "-i", "sounds.txt", "-c:a", "pcm_s16le", "ambient.wav", cwd=work)
    write_captions(work / "captions.ass", plan, words, starts, total)

    # Sound first, on its own. Mixing during the video encode left holes in the audio track.
    # The music runs under everything, so the gaps between words never drop to dead silence.
    music = plan.get("music")
    inputs, chain, count = ["-i", "voice.wav", "-i", "ambient.wav"], "", 2
    if music:
        inputs += ["-stream_loop", -1, "-i", find_asset("music", music["track"])]
        chain = (f"[2:a]volume={float(music.get('level', -30))}dB,afade=t=out:st={max(total - 1.5, 0):.2f}:d=1.5,"
                 f"aresample={RATE},aformat=channel_layouts=stereo[bed];")
        count = 3
    chain += (f"[0:a][1:a]{'[bed]' if music else ''}amix=inputs={count}:duration=first:normalize=0,alimiter=limit=0.85,"
              f"loudnorm=I=-16:TP=-1.5:LRA=11:linear=true:print_format=none,aresample={RATE},apad,atrim=end={total:.3f}[a]")
    ffmpeg(*inputs, "-filter_complex", chain, "-map", "[a]", "-c:a", "pcm_s16le", "mix.wav", cwd=work)
    ffmpeg("-i", "joined.mp4", "-i", "mix.wav", "-filter_complex", "[0:v]subtitles=captions.ass[v]", "-map", "[v]", "-map", "1:a",
           "-t", f"{total:.3f}", *ENCODE, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "../out.mp4", cwd=work)
    print(f"wrote {project / 'out.mp4'}: {seconds(project / 'out.mp4'):.1f}s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build a voiceover vlog.")
    ap.add_argument("project")
    ap.add_argument("--voice-only", action="store_true", help="stop after the voice and its word times")
    args = ap.parse_args()
    build(project_dir(args.project), args.voice_only)
