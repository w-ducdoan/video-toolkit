"""Text-to-video step 1: speak each scene and record exact word timings.

Usage: python scripts/make_voice.py <project> [--force] [--jobs 4]

Reads <project>/scenes.json. Writes audio/voice.wav and timing.json.
Each scene's audio is cached by a hash of its text and voice, so editing one
scene re-speaks only that scene. --jobs speaks several lines at the same time.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

from align import align_words, load_whisper, score_take
from toolkit import KOKORO, free_memory_gb, project_dir

GAP_SECONDS = 0.28
TAIL_SECONDS = 0.6
GOOGLE_VOICE = "google"
ENGLISH_VOICE = "am_michael"
GOOGLE_MAX_CHARS = 190
GOOGLE_RATE = 24000


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate()
        pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return pcm, rate


def write_wav(path, pcm, rate):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.astype(np.int16).tobytes())


def chunks_for_google(text, limit=GOOGLE_MAX_CHARS):
    """Split on sentence and clause ends, since the endpoint takes about 200 characters at a time."""
    chunks, current = [], ""
    for piece in re.findall(r"[^.,:;?!]+[.,:;?!]*\s*", text):
        if current and len(current) + len(piece) > limit:
            chunks.append(current.strip())
            current = ""
        current += piece
    if current.strip():
        chunks.append(current.strip())
    return chunks


def google_speak(text, language, wav_path, speed=1.0):
    """Fetch the Google Translate voice ("giọng Google dịch") and save it as a WAV.

    This endpoint is unofficial and undocumented: it can change or block without
    notice, and the script text is sent to Google.
    """
    pieces = []
    for chunk in chunks_for_google(text):
        url = "https://translate.google.com/translate_tts?" + urllib.parse.urlencode(
            {"ie": "UTF-8", "client": "tw-ob", "tl": language, "q": chunk}
        )
        request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(request, timeout=30) as response:
            mp3 = response.read()
        pcm = subprocess.run(
            # atempo changes the pace without changing the pitch.
            ["ffmpeg", "-v", "error", "-i", "pipe:0", "-af", f"atempo={speed}", "-ac", "1", "-ar", str(GOOGLE_RATE), "-f", "s16le", "-"],
            input=mp3,
            capture_output=True,
            check=True,
        ).stdout
        pieces.append(np.frombuffer(pcm, dtype=np.int16))
    write_wav(wav_path, np.concatenate(pieces), GOOGLE_RATE)


def is_kokoro(voice):
    """Kokoro's US and British voices are named like am_michael or bf_emma."""
    return re.fullmatch(r"[ab][mf]_[a-z]+", voice) is not None


def load_kokoro():
    from kokoro_onnx import Kokoro

    model, voices = KOKORO / "kokoro-v1.0.onnx", KOKORO / "voices-v1.0.bin"
    if not model.exists() or not voices.exists():
        sys.exit(f"The English voice files are missing from {KOKORO}. Run setup.cmd to download them.")
    threads = os.environ.get("VIDEO_VOICE_THREADS")
    if not threads:
        return Kokoro(str(model), str(voices))
    # Several of these run at once, so each one keeps to its share of the processor.
    import onnxruntime

    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = int(threads)
    options.inter_op_num_threads = 1
    session = onnxruntime.InferenceSession(str(model), options, providers=["CPUExecutionProvider"])
    return Kokoro.from_session(session, str(voices))


def speak_in_parallel(project, lines, jobs):
    """Fill the voice cache with several copies of this script, each taking every nth line."""
    cores = os.cpu_count() or 4
    # Each copy holds its own voice and listening models, about 2.5 GB.
    jobs = jobs or min(4, cores // 4, int(free_memory_gb() // 2.5), lines // 3)
    if jobs < 2:
        return
    threads = str(max(cores // jobs, 1))
    env = {**os.environ, "OMP_NUM_THREADS": threads, "VIDEO_VOICE_THREADS": threads}
    print(f"speaking with {jobs} workers", flush=True)
    workers = [subprocess.Popen([sys.executable, __file__, str(project), "--part", f"{k}/{jobs}"], env=env) for k in range(jobs)]
    if any([worker.wait() for worker in workers]):
        sys.exit("one of the voice workers failed; its message is above")


def kokoro_speak(engine, text, voice, speed, wav_path):
    audio, rate = engine.create(text, voice=voice, speed=speed, lang="en-gb" if voice[0] == "b" else "en-us")
    write_wav(wav_path, np.clip(audio, -1, 1) * 32767, rate)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--force", action="store_true", help="re-speak every scene")
    ap.add_argument("--jobs", type=int, default=1, help="lines to speak at once; 0 picks a number for this computer")
    ap.add_argument("--part", help=argparse.SUPPRESS)  # "k/n": fill the cache for every nth line, then stop
    args = ap.parse_args()

    project = project_dir(args.project)
    part = [int(x) for x in args.part.split("/")] if args.part else None
    spec = json.loads((project / "scenes.json").read_text(encoding="utf-8"))
    language = spec.get("language", "vi")
    voice = spec.get("voice", ENGLISH_VOICE if language == "en" else "Hải Đăng")
    speed = float(spec.get("speed", 1.0))
    if speed != 1.0 and voice != GOOGLE_VOICE and not is_kokoro(voice):
        sys.exit('"speed" only works with the Google and Kokoro voices so far')
    if language == "en" and voice != GOOGLE_VOICE and not is_kokoro(voice):
        print(f"warning: '{voice}' is a Vietnamese voice; English videos normally use {ENGLISH_VOICE}")
    if args.jobs != 1 and not part and not args.force and is_kokoro(voice):
        speak_in_parallel(project, len(spec["scenes"]), args.jobs)
    kokoro = None
    cache = project / "audio" / "scenes"
    cache.mkdir(parents=True, exist_ok=True)

    tts = None
    whisper = None
    pieces = []
    timing = []
    cursor = 0.0
    rate = None
    spoken_lines = []

    # First speak every line, then listen to them. The two models never need memory at the same time.
    for i, scene in enumerate(spec["scenes"]):
        if part and i % part[1] != part[0]:
            continue
        spoken = scene.get("speak", scene["text"])
        takes = int(scene.get("takes", 1))
        focus = scene.get("focus", spoken)
        # A scene may set its own "speed"; without one it uses the video's speed.
        scene_speed = float(scene.get("speed", speed))
        if scene_speed != 1.0 and voice != GOOGLE_VOICE and not is_kokoro(voice):
            sys.exit('"speed" only works with the Google and Kokoro voices so far')
        # Speed only joins the hash when set, so existing voice caches stay valid.
        pace = f"|{scene_speed}" if scene_speed != 1.0 else ""
        key = hashlib.sha1(f"{voice}|{spoken}|{takes}|{focus}{pace}".encode("utf-8")).hexdigest()[:12]
        wav_path = cache / f"{i:02d}-{key}.wav"
        words_path = cache / f"{i:02d}-{key}.json"

        # The voice reads all-caps words as letters: "PIK" becomes "phê i ca".
        for caps in re.findall(r"\b[A-ZĐ]{2,}\b", spoken) if voice != GOOGLE_VOICE and not is_kokoro(voice) else ():
            print(f"warning: scene {i + 1} '{caps}' will be read letter by letter; use lower case in 'speak' to say it as a word")

        if voice == GOOGLE_VOICE:
            if args.force or not wav_path.exists():
                print(f"fetching Google voice for scene {i + 1}/{len(spec['scenes'])}", flush=True)
                google_speak(spoken, language, wav_path, scene_speed)
        elif is_kokoro(voice):
            if args.force or not wav_path.exists():
                if kokoro is None:
                    kokoro = load_kokoro()
                print(f"speaking scene {i + 1}/{len(spec['scenes'])}", flush=True)
                kokoro_speak(kokoro, spoken, voice, scene_speed, wav_path)
        elif args.force or not wav_path.exists():
            if tts is None:
                from vieneu import Vieneu

                tts = Vieneu(precision="int8")
            print(f"speaking scene {i + 1}/{len(spec['scenes'])}", flush=True)
            if takes == 1:
                tts.save(tts.infer(spoken, voice=voice), str(wav_path))
            else:
                # Each take sounds a little different, so record several and keep
                # the one Whisper hears closest to the target. Whisper is only
                # indirect evidence, so every take stays on disk to compare by ear.
                if whisper is None:
                    whisper = load_whisper()
                best_score = -1.0
                for take in range(1, takes + 1):
                    take_path = cache / f"{i:02d}-{key}-take{take}.wav"
                    tts.save(tts.infer(spoken, voice=voice), str(take_path))
                    score = score_take(whisper, take_path, spoken, focus, language)
                    print(f"  take {take}: {score:.2f}", flush=True)
                    if score > best_score:
                        best_score = score
                        shutil.copy(take_path, wav_path)
                print(f"  kept the take scoring {best_score:.2f}", flush=True)

        spoken_lines.append((i, scene, wav_path, words_path))

    kokoro = tts = None
    for i, scene, wav_path, words_path in spoken_lines:
        pcm, scene_rate = read_wav(wav_path)
        if rate is None:
            rate = scene_rate
        elif scene_rate != rate:
            sys.exit(f"Scene {i} sample rate {scene_rate} differs from {rate}")
        duration = len(pcm) / rate

        if args.force or not words_path.exists():
            if whisper is None:
                whisper = load_whisper()
            print(f"timing scene {i + 1}/{len(spec['scenes'])}", flush=True)
            # Captions always show the script text; Whisper only supplies timing.
            words = align_words(whisper, wav_path, scene["text"], duration, language)
            words_path.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        words = json.loads(words_path.read_text(encoding="utf-8"))

        timing.append(
            {
                "index": i,
                "start": round(cursor, 3),
                "end": round(cursor + duration, 3),
                "words": [
                    {
                        "text": w["text"],
                        "start": round(cursor + w["start"], 3),
                        "end": round(cursor + w["end"], 3),
                        "heard": w["heard"],
                    }
                    for w in words
                ],
            }
        )
        pieces.append(pcm)
        cursor += duration
        if i < len(spec["scenes"]) - 1:
            # "pause" sets the silence after this scene, to let a point land.
            gap = float(scene.get("pause", GAP_SECONDS))
            pieces.append(np.zeros(int(gap * rate), dtype=np.int16))
            cursor += gap

    if part:
        return
    pieces.append(np.zeros(int(TAIL_SECONDS * rate), dtype=np.int16))
    cursor += TAIL_SECONDS
    write_wav(project / "audio" / "voice.wav", np.concatenate(pieces), rate)
    (project / "timing.json").write_text(
        json.dumps({"duration": round(cursor, 3), "scenes": timing}, ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    all_words = [w for s in timing for w in s["words"]]
    heard = sum(1 for w in all_words if w["heard"])
    print(f"voice ready: {cursor:.1f}s, {heard}/{len(all_words)} words confirmed by Whisper")


if __name__ == "__main__":
    main()
