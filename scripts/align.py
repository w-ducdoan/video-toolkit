"""Whisper helpers: word timings, and matching heard words to the known script."""
import difflib
import re
import subprocess
import unicodedata

import numpy as np

MODEL_NAME = "large-v3-turbo"


def load_whisper():
    from faster_whisper import WhisperModel

    return WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")


def normalize(word):
    text = unicodedata.normalize("NFC", word).lower()
    return re.sub(r"[^\w%]", "", text)


def decode_audio(path):
    """Decode any audio or video file to 16 kHz mono with FFmpeg.

    Done here rather than inside faster-whisper because its built-in decoder
    breaks against current PyAV releases.
    """
    pcm = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(pcm, dtype=np.float32)


def transcribe(model, path, language=None):
    """Return every heard word as {text, start, end}, in seconds."""
    segments, _ = model.transcribe(
        decode_audio(path), language=language, word_timestamps=True, vad_filter=False
    )
    return [
        {"text": w.word.strip(), "start": float(w.start), "end": float(w.end)}
        for seg in segments
        for w in (seg.words or [])
        if w.word.strip()
    ]


def best_window_ratio(target, heard):
    """How closely any stretch of the heard text matches the target, 0 to 1."""
    size = len(target)
    if not size or not heard:
        return 0.0
    starts = range(max(len(heard) - size, 0) + 1)
    return max(difflib.SequenceMatcher(None, target, heard[s : s + size]).ratio() for s in starts)


def score_take(model, path, spoken, focus, language="vi"):
    """Score one voice take: mostly the focus phrase, partly the whole line.

    The focus phrase is often English, so it is scored under both Vietnamese and
    English listening and the better result counts.
    """
    as_text = lambda words: "".join(normalize(w["text"]) for w in words)
    heard_native = as_text(transcribe(model, path, language))
    heard_english = as_text(transcribe(model, path, "en"))
    target = "".join(normalize(w) for w in focus.split())
    focus_score = max(best_window_ratio(target, heard_native), best_window_ratio(target, heard_english))
    full_target = "".join(normalize(w) for w in spoken.split())
    return 0.7 * focus_score + 0.3 * difflib.SequenceMatcher(None, full_target, heard_native).ratio()


def fill_gaps(words, duration):
    """Spread script words Whisper did not confirm evenly between their neighbours."""
    i = 0
    while i < len(words):
        if words[i]["start"] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and words[j]["start"] is None:
            j += 1
        left = words[i - 1]["end"] if i > 0 else 0.0
        right = words[j]["start"] if j < len(words) else duration
        step = max(right - left, 0.0) / (j - i)
        for k in range(i, j):
            words[k]["start"] = left + step * (k - i)
            words[k]["end"] = left + step * (k - i + 1)
        i = j
    return words


def match_script(script_text, heard, duration):
    """Map script words onto heard timings.

    The script's spelling always wins. Whisper often mishears proper nouns and
    English terms, so it is trusted only for when a word was said.
    """
    tokens = script_text.split()
    script_norm = [normalize(t) for t in tokens]
    heard_norm = [normalize(h["text"]) for h in heard]
    words = [{"text": t, "start": None, "end": None, "heard": False} for t in tokens]

    matcher = difflib.SequenceMatcher(a=script_norm, b=heard_norm, autojunk=False)
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            word = words[block.a + offset]
            source = heard[block.b + offset]
            word.update(start=source["start"], end=source["end"], heard=True)
    return fill_gaps(words, duration)


def align_words(model, path, script_text, duration, language=None):
    return match_script(script_text, transcribe(model, path, language), duration)
