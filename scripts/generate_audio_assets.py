"""Synthesize the starter music beds and sound effects from code.

Usage: python scripts/generate_audio_assets.py

Everything is generated here, so there is no third-party license to track. Tracks
loop seamlessly. They are starter material: drop licensed tracks into
assets/audio/music/ and log them in assets/audio/LICENSES.md to widen the library.
"""
import wave
from pathlib import Path

import numpy as np

RATE = 48000
OUT = Path(__file__).resolve().parent.parent / "assets" / "audio"
A4 = 440.0


def freq(semitones_from_a4):
    return A4 * 2 ** (semitones_from_a4 / 12)


def write(path, signal):
    path.parent.mkdir(parents=True, exist_ok=True)
    signal = signal / max(np.max(np.abs(signal)), 1e-9) * 0.89
    if signal.ndim == 1:
        signal = np.stack([signal, signal], axis=1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((signal * 32767).astype(np.int16).tobytes())


def add_wrapped(buffer, start, note):
    """Add a note, wrapping its tail to the start so the track loops cleanly."""
    index = (start + np.arange(len(note))) % len(buffer)
    np.add.at(buffer, index, note)


def tone(f, seconds, decay, harmonics=((1, 1.0), (2, 0.25), (3, 0.08))):
    t = np.arange(int(seconds * RATE)) / RATE
    wave_sum = sum(amp * np.sin(2 * np.pi * f * h * t) for h, amp in harmonics)
    attack = np.minimum(t / 0.006, 1.0)
    return wave_sum * attack * np.exp(-t / decay)


def pad(f, seconds):
    t = np.arange(int(seconds * RATE)) / RATE
    swell = np.sin(np.pi * t / seconds) ** 0.7
    return swell * (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t))


def smooth(signal, width):
    kernel = np.ones(width) / width
    return np.convolve(signal, kernel, mode="same")


def build_track(bpm, chords, arp_pattern, bass_every, pulse_gain, seed):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = beat * 4
    bars_per_chord = 2
    length = int(round(bar * bars_per_chord * len(chords) * RATE))
    left = np.zeros(length)
    right = np.zeros(length)

    for c, chord in enumerate(chords):
        chord_start = int(round(c * bars_per_chord * bar * RATE))
        chord_seconds = bars_per_chord * bar
        for n, note in enumerate(chord):
            sound = pad(freq(note), chord_seconds * 1.15) * 0.16
            add_wrapped(left, chord_start, sound * (1.0 if n % 2 else 0.8))
            add_wrapped(right, chord_start, sound * (0.8 if n % 2 else 1.0))

        steps = int(bars_per_chord * 8)
        for step in range(steps):
            slot = chord_start + int(round(step * beat / 2 * RATE))
            if step % bass_every == 0:
                add_wrapped(left, slot, tone(freq(chord[0] - 12), 1.1, 0.35, ((1, 1.0), (2, 0.1))) * pulse_gain)
                add_wrapped(right, slot, tone(freq(chord[0] - 12), 1.1, 0.35, ((1, 1.0), (2, 0.1))) * pulse_gain)
            choice = arp_pattern[step % len(arp_pattern)]
            if choice is None:
                continue
            note = chord[choice % len(chord)] + 12
            pluck = tone(freq(note), 1.4, 0.42) * (0.22 + rng.uniform(-0.02, 0.02))
            pan = 0.5 + 0.28 * np.sin(step * 1.3)
            add_wrapped(left, slot, pluck * (1 - pan))
            add_wrapped(right, slot, pluck * pan)

    # Soft off-beat air, kept well below the notes.
    noise = rng.normal(0, 1, int(0.07 * RATE))
    hat = (noise - smooth(noise, 12)) * np.exp(-np.arange(len(noise)) / (0.018 * RATE)) * 0.018
    total_steps = int(bars_per_chord * len(chords) * 4)
    for b in range(total_steps):
        slot = int(round((b + 0.5) * beat * RATE))
        add_wrapped(left, slot, hat)
        add_wrapped(right, slot, hat)

    return np.stack([left, right], axis=1)


def whoosh():
    rng = np.random.default_rng(11)
    n = int(0.55 * RATE)
    t = np.linspace(0, 1, n)
    noise = rng.normal(0, 1, n)
    low = np.zeros(n)
    state = 0.0
    sweep = 0.02 + 0.2 * np.sin(np.pi * t) ** 2
    for i in range(n):
        state += sweep[i] * (noise[i] - state)
        low[i] = state
    return low * np.sin(np.pi * t) ** 2.2


def pop():
    n = int(0.11 * RATE)
    t = np.arange(n) / RATE
    phase = 2 * np.pi * (260 * t + (820 - 260) * 0.018 * (1 - np.exp(-t / 0.018)))
    return np.sin(phase) * np.exp(-t / 0.028) * np.minimum(t / 0.001, 1)


def land():
    first = tone(freq(3), 0.5, 0.15, ((1, 1.0), (3, 0.14)))
    second = tone(freq(10), 0.5, 0.2, ((1, 1.0), (3, 0.14)))
    out = np.zeros(int(0.65 * RATE))
    out[: len(first)] += first
    offset = int(0.09 * RATE)
    out[offset : offset + len(second)] += second
    return out


def main():
    # Semitones from A4. calm-keys: C, Am, F, G. tense-pulse: Am, F, Dm, E.
    calm = [[-9, -5, -2, 3], [-12, -9, -5, 0], [-16, -12, -9, -4], [-14, -10, -7, -2]]
    tense = [[-12, -9, -5, 0], [-16, -12, -9, -4], [-19, -14, -10, -7], [-17, -13, -10, -5]]
    write(OUT / "music" / "calm-keys.wav", build_track(76, calm, [0, None, 2, None, 1, None, 3, None], 8, 0.3, 3))
    write(OUT / "music" / "tense-pulse.wav", build_track(96, tense, [None, 2, None, 3, None, 2, None, 1], 2, 0.34, 5))
    write(OUT / "sfx" / "whoosh.wav", whoosh())
    write(OUT / "sfx" / "pop.wav", pop())
    write(OUT / "sfx" / "land.wav", land())
    print("wrote", sorted(p.name for p in OUT.rglob("*.wav")))


if __name__ == "__main__":
    main()
