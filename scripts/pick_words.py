"""Choose what to keep from a recorded clip, by word number.

  python scripts/pick_words.py keep <project>      Reads keep.json, writes drop.json, prints the kept words and length.
  python scripts/pick_words.py fillers <project>   Lists every "um" and "uh", with the words around it.

Run "vid transcribe" first: it numbers every word. keep.json names each part and lists the first
and last word numbers to keep, for example {"Hook": [[1, 13], [24, 45]], "Ending": [[60, 71]]}.
"""
import argparse
import sys

from toolkit import project_dir, read_json, write_json

LONGEST_GAP = 0.22  # pause counted inside a kept piece, in seconds
JOIN = 0.12         # pause counted where two pieces meet
FILLERS = {"um", "uh", "uhm", "umm", "er", "ah", "hmm"}
PROMPT = "Um, uh, so, um, I mean, uh, like, um."  # nudges Whisper to write fillers down instead of skipping them


def keep(project):
    words = read_json(project / "transcript.json", "transcript (run: vid transcribe)")["words"]
    plan = read_json(project / "keep.json")
    kept = set()
    total = 0.0
    for part, ranges in plan.items():
        length, text = 0.0, []
        for first, last in ranges:
            if not 0 <= first <= last < len(words):
                sys.exit(f"keep.json, {part}: [{first}, {last}] is not a range inside 0 to {len(words) - 1}")
            kept.update(range(first, last + 1))
            for i in range(first, last + 1):
                length += words[i]["end"] - words[i]["start"]
                if i < last:
                    length += max(min(words[i + 1]["start"] - words[i]["end"], LONGEST_GAP), 0)
                text.append(words[i]["text"])
            length += JOIN
        total += length
        print(f"{part} ({length:.1f}s): {' '.join(text)}")
    drops, start = [], None
    for i in range(len(words) + 1):
        gone = i < len(words) and i not in kept
        if gone and start is None:
            start = i
        elif not gone and start is not None:
            drops.append([start, i - 1])
            start = None
    write_json(project / "drop.json", drops, indent=None)
    print(f"about {total:.1f}s, {len(kept)} of {len(words)} words. Wrote drop.json")


def fillers(project):
    from align import decode_audio, load_whisper

    data = read_json(project / "transcript.json", "transcript (run: vid transcribe)")
    segments, _ = load_whisper().transcribe(
        decode_audio(project / data["source"]), language=data.get("language"), word_timestamps=True,
        condition_on_previous_text=False, initial_prompt=PROMPT)
    found = [w for s in segments for w in s.words if w.word.strip(" ,.?!").lower() in FILLERS]
    for filler in found:
        same = [w for w in data["words"] if w["start"] < filler.end and w["end"] > filler.start]
        before = [w for w in data["words"] if w["end"] <= filler.start + 0.05][-3:]
        after = [w for w in data["words"] if w["start"] >= filler.end - 0.05][:3]
        show = lambda ws: " ".join(f"[{w['n']}]{w['text']}" for w in ws)  # noqa: E731
        print(f"{filler.start:7.2f}s  {show(before)}  <{filler.word.strip()}>  {show(after)}"
              + (f"   covers {show(same)}" if same else "   between words, so the pause cut removes it"))
    print(f"{len(found)} fillers. Whisper can miss some, so listen to the cut as well.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Choose what to keep from a recorded clip.")
    ap.add_argument("what", choices=("keep", "fillers"))
    ap.add_argument("project")
    args = ap.parse_args()
    {"keep": keep, "fillers": fillers}[args.what](project_dir(args.project))
