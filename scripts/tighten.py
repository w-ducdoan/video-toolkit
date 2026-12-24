"""Shorten the silences in a drawn video's voice, and move the word times to match.

Usage: python scripts/tighten.py <project>

Reads audio/voice.wav, timing.json and scenes.json. Writes audio/voice-tight.wav and
timing-tight.json. "vid voice" runs it after make_voice.py. Each line's "pause" in scenes.json
still decides how long the silence after it is, so change "pause" to let a point land.
"""
import argparse
import wave

import numpy as np

from toolkit import project_dir, read_json, write_json

QUIET = 150          # sound level counted as silence (the voice sits in the thousands)
INSIDE = 0.20        # seconds of silence kept inside a line
AFTER = 0.14         # seconds kept after a line, plus 0.7 of its "pause"
ENDING = 0.40        # seconds kept at the very end


def quiet_stretches(audio, rate):
    step = rate // 100
    count = len(audio) // step
    level = np.sqrt((audio[: count * step].reshape(count, step).astype(float) ** 2).mean(1)) < QUIET
    i = 0
    while i < count:
        if not level[i]:
            i += 1
            continue
        j = i
        while j < count and level[j]:
            j += 1
        yield i / 100, j / 100, j >= count
        i = j


def tighten(project):
    with wave.open(str(project / "audio" / "voice.wav")) as f:
        rate = f.getframerate()
        audio = np.frombuffer(f.readframes(f.getnframes()), np.int16)
    timing = read_json(project / "timing.json")
    lines = read_json(project / "scenes.json")["scenes"]

    cuts = []
    for begin, end, last in quiet_stretches(audio, rate):
        keep = INSIDE
        for spoken, line in zip(timing["scenes"], lines):
            if begin - 0.02 <= spoken["end"] <= end + 0.02:
                keep = AFTER + 0.7 * float(line.get("pause", 0))
        if last:
            keep = ENDING
        if end - begin > keep:
            # Cut from the middle, so the start and end of words stay whole.
            middle, half = (begin + end) / 2, (end - begin - keep) / 2
            cuts.append((middle - half, middle + half))

    fade = rate // 200  # 5 ms at each join, so there is no click
    pieces, start = [], 0
    for begin, end in cuts + [(len(audio) / rate, None)]:
        piece = audio[start : int(begin * rate)].astype(float)
        if len(piece) > 2 * fade:
            piece[:fade] *= np.linspace(0, 1, fade)
            piece[-fade:] *= np.linspace(1, 0, fade)
        pieces.append(piece)
        if end is not None:
            start = int(end * rate)
    result = np.concatenate(pieces).astype(np.int16)
    with wave.open(str(project / "audio" / "voice-tight.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(result.tobytes())

    def moved(t):
        return round(t - sum(min(t, end) - begin for begin, end in cuts if begin < t), 3)

    for line in timing["scenes"]:
        line["start"], line["end"] = moved(line["start"]), moved(line["end"])
        for word in line["words"]:
            word["start"], word["end"] = moved(word["start"]), moved(word["end"])
    timing["duration"] = round(len(result) / rate, 3)
    write_json(project / "timing-tight.json", timing)
    print(f"voice: {len(audio) / rate:.1f}s shortened to {len(result) / rate:.1f}s, {len(cuts)} silences trimmed")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Shorten the silences in a drawn video's voice.")
    ap.add_argument("project")
    tighten(project_dir(ap.parse_args().project))
