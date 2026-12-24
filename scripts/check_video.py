"""Check a finished video: picture size, length, loudness, frozen or black stretches, and the words.

Usage: python scripts/check_video.py <project> [--video out.mp4] [--no-words]

Saves one contact sheet to check/sheet.jpg. It listens with Whisper and prints every place where
the words differ from the script. It cannot tell you if a video sounds good: a person has to
watch and listen before it is posted.
"""
import argparse
import difflib
import json
import re
import subprocess
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from toolkit import ENGINE, project_dir, read_json, run


def ffmpeg_report(video, *options):
    return subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), *options, "-f", "null", "-"],
                          capture_output=True, text=True, encoding="utf-8", errors="replace").stderr


def shape(video):
    data = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                           "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,duration", "-of", "json", video]))
    lines, problems = [], []
    streams = {s["codec_type"]: s for s in data["streams"]}
    length = float(data["format"]["duration"])
    picture, sound = streams.get("video"), streams.get("audio")
    lines.append(f"{length:.1f}s, {int(data['format']['size']) / 1e6:.1f} MB, {picture['width']}x{picture['height']}, "
                 f"{picture['codec_name']} and {sound['codec_name'] if sound else 'no sound'}")
    if (picture["width"], picture["height"]) != (1080, 1920):
        problems.append("the picture is not 1080x1920")
    if not sound:
        problems.append("there is no sound")
    elif abs(float(picture.get("duration", length)) - float(sound.get("duration", length))) > 0.2:
        problems.append("the picture and the sound have different lengths")
    return lines, problems


def loudness(video):
    text = ffmpeg_report(video, "-vn", "-af", "loudnorm=print_format=json")
    if "{" not in text:
        return [], []
    data = json.loads(text[text.rindex("{") : text.rindex("}") + 1])
    level, peak = float(data["input_i"]), float(data["input_tp"])
    problems = []
    if not -18 <= level <= -13:
        problems.append(f"loudness is {level:.1f} LUFS; aim for about -16")
    if peak > -0.5:
        problems.append(f"the loudest moment is {peak:.1f} dB, so it may crackle")
    return [f"loudness {level:.1f} LUFS, loudest moment {peak:.1f} dB"], problems


def still(video, area):
    crop = f"crop=1080:{area[1]}:0:{area[0]}," if area else ""
    text = ffmpeg_report(video, "-an", "-vf", f"{crop}scale=360:-2,freezedetect=n=0.0005:d=0.9,blackdetect=d=0.1")
    frozen = list(zip(re.findall(r"freeze_start: ([\d.]+)", text), re.findall(r"freeze_duration: ([\d.]+)", text)))
    black = re.findall(r"black_start:([\d.]+)", text)
    problems = [f"nothing moves for {float(d):.1f}s from {float(s):.1f}s" for s, d in frozen]
    problems += [f"the screen is black at {float(s):.1f}s" for s in black]
    return [] if problems else ["no frozen or black stretches"], problems


def words_of(text):
    text = unicodedata.normalize("NFC", text).lower().replace("-", " ").replace("’", "'")
    return [w.strip(".") for w in re.sub(r"[^\w$%. ]", "", text).split() if w.strip(".")]


def script_of(project):
    if (project / "scenes.json").exists():
        spec = read_json(project / "scenes.json")
        return " ".join(s["text"] for s in spec["scenes"]), spec.get("language")
    if (project / "ranking.json").exists():
        spec = read_json(project / "ranking.json")
        return " ".join(s["text"] for s in spec["sections"]), spec.get("language")
    if (project / "script.txt").exists():
        return (project / "script.txt").read_text(encoding="utf-8"), None
    return "", None


def hear(video, project):
    script, language = script_of(project)
    if not script.strip():
        return ["no script to compare the words with"], []
    from align import decode_audio, load_whisper

    segments, _ = load_whisper().transcribe(decode_audio(video), language=language, beam_size=1)
    wanted, heard = words_of(script), words_of(" ".join(s.text for s in segments))
    match = difflib.SequenceMatcher(None, wanted, heard, autojunk=False)
    lines = [f"words: {len(wanted)} in the script, {len(heard)} heard, {match.ratio() * 100:.0f}% the same. Differences to listen to:"]
    for kind, a, b, x, y in match.get_opcodes():
        if kind != "equal":
            lines.append(f"  script: {' '.join(wanted[max(a - 1, 0) : b + 1])}  |  heard: {' '.join(heard[max(x - 1, 0) : y + 1])}")
    if len(lines) == 1:
        lines[0] = f"words: all {len(wanted)} script words heard"
    return lines, []


def contact_sheet(video, target):
    length = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video]))
    count = max(12, min(40, round(length)))
    columns = 8 if count > 12 else 6
    rows = -(-count // columns)
    run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf",
         f"fps={count / length:.5f},scale=216:-2,tile={columns}x{rows}:padding=6:color=gray", "-frames:v", "1", "-q:v", "3", target])
    return [f"contact sheet: {target}"], []


def check(project, video, listen=True):
    area = None
    if (project / "shots.js").exists():
        look = read_json(project / "scenes.json").get("look", "")
        area = read_json(ENGINE / "looks" / look / "look.json")["area"]
    (project / "check").mkdir(exist_ok=True)
    jobs = [(shape, video), (loudness, video), (still, video, area), (contact_sheet, video, project / "check" / "sheet.jpg")]
    if listen:
        jobs.append((hear, video, project))
    problems = []
    with ThreadPoolExecutor() as pool:
        for lines, found in pool.map(lambda job: job[0](*job[1:]), jobs):
            print("\n".join(lines)) if lines else None
            problems += found
    for problem in problems:
        print("LOOK AT:", problem)
    print("Now watch and listen to the whole video yourself. This check can't hear if it sounds right.")
    return problems


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Check a finished video.")
    ap.add_argument("project")
    ap.add_argument("--video", help="another file to check instead of out.mp4")
    ap.add_argument("--no-words", action="store_true", help="skip listening to the words")
    args = ap.parse_args()
    folder = project_dir(args.project)
    file = folder / (args.video or "out.mp4")
    if not file.exists():
        raise SystemExit(f"No video at {file}. Run: vid render {folder.name}")
    check(folder, file, not args.no_words)
