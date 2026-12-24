"""Mix voice, music and sound effects into one track.

Music drops under speech and lifts in the gaps. The mix is normalized to about
-16 LUFS. Imported by build_video.py and cut_footage.py.
"""
import difflib
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

from align import normalize as normalize_word

REVEAL_MATCH = 0.55
RATE = 48000
BLOCK = 480  # 10 ms
ENGINE = Path(__file__).resolve().parent.parent
AUDIO = ENGINE / "assets" / "audio"
AUDIO_TYPES = (".wav", ".mp3", ".m4a", ".flac", ".ogg")

# Sound effect level in dB relative to speech.
SFX_LEVEL = {"whoosh": -17.0, "pop": -15.0, "land": -13.0}
# Effects start slightly early so their peak lands on the visual.
SFX_LEAD = {"whoosh": 0.26, "pop": 0.0, "land": 0.0}


def decode(path):
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "2", "-ar", str(RATE), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(pcm, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def find_asset(folder, name):
    for ext in AUDIO_TYPES:
        path = AUDIO / folder / f"{name}{ext}"
        if path.exists():
            return path
    available = sorted(p.stem for p in (AUDIO / folder).iterdir() if p.suffix.lower() in AUDIO_TYPES)
    sys.exit(f"No {folder} file named '{name}'. Available: {available}")


def to_db(value):
    return 20 * np.log10(max(value, 1e-9))


def rms(signal):
    return float(np.sqrt(np.mean(np.square(signal)))) if signal.size else 0.0


def speech_blocks(voice):
    """Return one True or False per 10 ms block: is someone speaking?"""
    mono = voice.mean(axis=1)
    count = len(mono) // BLOCK
    levels = np.sqrt(np.mean(mono[: count * BLOCK].reshape(count, BLOCK) ** 2, axis=1))
    threshold = max(levels.max() * 0.08, 1e-4)
    active = levels > threshold
    # Hold through the short dips between words so music doesn't pump.
    hold = 25
    held = np.convolve(active.astype(int), np.ones(hold), mode="full")[: count] > 0
    return held


def duck_curve(active, length, lift_db):
    """Music gain per sample: 0 dB under speech, lifted in pauses, smoothly."""
    gain = np.zeros(len(active))
    level = 0.0
    fall = np.exp(-0.01 / 0.06)
    rise = np.exp(-0.01 / 0.35)
    for i, speaking in enumerate(active):
        target = 0.0 if speaking else lift_db
        coefficient = fall if target < level else rise
        level = target + (level - target) * coefficient
        gain[i] = level
    curve_db = np.interp(np.arange(length), (np.arange(len(gain)) + 0.5) * BLOCK, gain)
    return 10 ** (curve_db / 20)


def fit_length(track, length):
    """Loop or trim a track to the needed length."""
    repeats = int(np.ceil(length / len(track)))
    return np.tile(track, (repeats, 1))[:length]


def normalize(input_path, output_path):
    """Two-pass loudness normalization that keeps the mix balance intact."""
    target = "I=-16:TP=-1.5:LRA=11"
    first = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(input_path), "-af", f"loudnorm={target}:print_format=json", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stderr
    stats = json.loads(first[first.rindex("{") : first.rindex("}") + 1])
    second = (
        f"loudnorm={target}:linear=true:measured_I={stats['input_i']}:measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:measured_thresh={stats['input_thresh']}:offset={stats['target_offset']}"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(input_path), "-af", second, "-ar", str(RATE), "-c:a", "pcm_s16le", str(output_path)],
        check=True,
    )


def mix(voice_path, output_path, music=None, cues=()):
    """Write the final mix.

    music: {"track": name, "level": dB below speech (default -18), "lift": dB up in pauses (default 5)}
    cues: list of (seconds, sfx name)
    Returns measured levels for the report.
    """
    voice = decode(voice_path)
    length = len(voice)
    active = speech_blocks(voice)
    mask = np.repeat(active, BLOCK)[:length]
    mask = np.pad(mask, (0, length - len(mask)))
    voice_level = rms(voice[mask])
    result = voice.copy()
    report = {}

    if music:
        track = decode(find_asset("music", music["track"]))
        bed = fit_length(track, length)
        level_db = float(music.get("level", -18.0))
        bed *= (voice_level * 10 ** (level_db / 20)) / max(rms(bed), 1e-9)
        bed *= duck_curve(active, length, float(music.get("lift", 5.0)))[:, None]
        # Fade in briefly and out at the end.
        fade_in = min(int(0.4 * RATE), length // 4)
        fade_out = min(int(1.5 * RATE), length // 3)
        envelope = np.ones(length)
        envelope[:fade_in] = np.linspace(0, 1, fade_in)
        envelope[-fade_out:] = np.linspace(1, 0, fade_out)
        bed *= envelope[:, None]
        result += bed
        report["music_vs_speech_db"] = round(float(to_db(rms(bed[mask])) - to_db(voice_level)), 1)

    used = 0
    for seconds, name in cues:
        sound = decode(find_asset("sfx", name))
        sound *= (voice_level * 10 ** (SFX_LEVEL.get(name, -15.0) / 20)) / max(rms(sound), 1e-9)
        start = max(int((seconds - SFX_LEAD.get(name, 0.0)) * RATE), 0)
        end = min(start + len(sound), length)
        if start >= length:
            continue
        result[start:end] += sound[: end - start]
        used += 1
    report["sfx_count"] = used

    peak = np.max(np.abs(result))
    if peak > 0.99:
        result *= 0.99 / peak

    raw = Path(output_path).with_suffix(".raw.wav")
    with wave.open(str(raw), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((result * 32767).astype(np.int16).tobytes())
    normalize(raw, output_path)
    raw.unlink()
    return report


def phrase_time(words, phrase):
    """When a phrase is spoken (a beat before its first word), or None if the voice doesn't say it."""
    parts = str(phrase).split()
    target = "".join(normalize_word(p) for p in parts)
    heard = [normalize_word(w["text"]) for w in words]
    best_score, best_index = REVEAL_MATCH, None
    for index in range(len(heard)):
        score = difflib.SequenceMatcher(None, target, "".join(heard[index : index + len(parts)])).ratio()
        if score > best_score:
            best_score, best_index = score, index
    return None if best_index is None else words[best_index]["start"] - 0.12


def reveal_times(scene, words, start, span):
    """When each list item, flow step or compare row should appear: as it is spoken.

    Items the voice doesn't say closely enough are spaced evenly instead. Shared
    with build_video.py, so animations and sound effects land together.
    """
    kind = scene.get("type", "title")
    if kind == "list":
        candidates = [[item] for item in scene["items"]]
    elif kind == "flow":
        candidates = [[step["text"]] for step in scene["steps"]]
    elif kind == "compare":
        candidates = [[row["label"], str(row.get("display", ""))] for row in scene["rows"]]
    elif kind == "pricepath":
        candidates = [[str(p.get("display", p["value"])), str(p.get("label", ""))] for p in scene["points"]]
    elif kind == "logogrid":
        candidates = [[logo["name"]] for logo in scene["logos"][:12]]
    elif kind == "poll":
        candidates = [[option["text"]] for option in scene["options"][:3]]
    elif kind == "moneyflow":
        candidates = [[node.get("say", node["text"])] for node in scene["nodes"]]
    else:
        return []
    heard = [normalize_word(w["text"]) for w in words]
    times, cursor = [], 0
    for texts in candidates:
        best_score, best_index = REVEAL_MATCH, None
        for text in texts:
            parts = text.split()
            target = "".join(normalize_word(p) for p in parts)
            for index in range(cursor, len(heard)):
                score = difflib.SequenceMatcher(None, target, "".join(heard[index : index + len(parts)])).ratio()
                if score > best_score:
                    best_score, best_index = score, index
        if best_index is None:
            times.append(None)
        else:
            times.append(words[best_index]["start"] - 0.12)
            cursor = best_index + 1
    earliest = start + 0.3
    for i, value in enumerate(times):
        fallback = start + span * 0.8 * (i + 0.5) / len(times)
        times[i] = max(fallback if value is None else value, earliest)
        earliest = times[i] + 0.2
    return times


def scene_cues(spec, timing):
    """Choose sound effects from the same timing the animations use (see runtime.js)."""
    cues = []
    scenes = timing["scenes"]
    for i, (scene, t) in enumerate(zip(spec["scenes"], scenes)):
        override = scene.get("sfx")
        if override == "none":
            continue
        start = t["start"]
        end = timing["duration"] if i == len(scenes) - 1 else scenes[i + 1]["start"]
        span = end - start
        kind = scene.get("type", "title")
        if i > 0:
            cues.append((start, override or "whoosh"))
        if kind in ("list", "flow", "pricepath", "logogrid", "poll", "moneyflow"):
            cues += [(at, "pop") for at in reveal_times(scene, t["words"], start, span)]
        if kind == "moneyflow":
            # Tags pop, a stamp lands, as their words are spoken.
            for node in scene["nodes"]:
                for key, sound in (("tag", "pop"), ("stamp", "land")):
                    if node.get(key):
                        at = phrase_time(t["words"], node[key].get("say", node[key]["text"]))
                        if at is not None:
                            cues.append((at, sound))
        elif kind == "stat":
            cues.append((start + 0.2 + min(1.6, span * 0.6), "land"))
    return cues
