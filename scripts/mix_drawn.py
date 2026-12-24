"""Mix a drawn video's sound: the tightened voice, quiet music, and the sounds its shots ask for.

Usage: python scripts/mix_drawn.py <project>     (after build_drawn.py)

Music comes from "music" in scenes.json: {"track": "tense-pulse", "level": -20, "lift": 5}, or false
for none. Tracks are the files in assets/audio/music. Writes render/voice.wav.
"""
import argparse
import wave

from mix_audio import mix
from toolkit import project_dir, read_json

ROOM = 0.30       # seconds between small sounds, so they stay sparse
LAND_ROOM = 0.12  # a "land" may come sooner, and replaces the smaller sound before it


def sparse(cues):
    kept = []
    for t, name in sorted(cues):
        if kept and t - kept[-1][0] < (LAND_ROOM if name == "land" else ROOM):
            if name == "land":
                kept[-1] = (t, name)
            continue
        kept.append((t, name))
    return kept


def mix_drawn(project):
    plan = read_json(project / "render" / "cues.json", "shot plan (run: vid render <name>)")
    music = read_json(project / "scenes.json").get("music") or None
    # A soft whoosh on every other scene change.
    whooshes = [[s[0] + 0.12, "whoosh"] for i, s in enumerate(plan["shots"]) if i and s[2] == "pan" and i % 2 == 0]
    cues = sparse([(float(t), name) for t, name in plan["cues"] + whooshes])

    padded = project / "audio" / "padded.wav"
    with wave.open(str(project / "audio" / "voice-tight.wav")) as r:
        params, data = r.getparams(), r.readframes(r.getnframes())
    extra = int((plan["END"] - params.nframes / params.framerate) * params.framerate)
    with wave.open(str(padded), "wb") as w:
        w.setparams(params)
        w.writeframes(data + b"\0" * (max(extra, 0) * params.sampwidth * params.nchannels))
    print("sound:", mix(padded, project / "render" / "voice.wav", music, cues))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Mix the voice, music and sounds of a drawn video.")
    ap.add_argument("project")
    mix_drawn(project_dir(ap.parse_args().project))
