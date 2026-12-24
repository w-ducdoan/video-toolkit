"""Download the models: the English voice and the listening model, and on request the Vietnamese voice.

  python scripts/get_models.py [--vietnamese]

Safe to run again: anything already here is checked and skipped, and a broken download starts over.
The models come from their makers' own pages. They are too big for the repo, so git ignores them.
"""
import argparse
import hashlib
import os
import sys
import urllib.request

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")  # the newer download method stalled in testing
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HUB_VERBOSITY", "error")

from toolkit import KOKORO  # noqa: E402

RELEASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
VOICE_FILES = {  # name: (size in bytes, fingerprint of the tested file)
    "kokoro-v1.0.onnx": (325532387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (28214398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
VIETNAMESE = ("pnnbao-ump/VieNeu-TTS-v3-Turbo", "OpenMOSS-Team/MOSS-Audio-Tokenizer-Nano-ONNX")


def fingerprint(path):
    digest = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def voice_file(name, size, expected):
    target = KOKORO / name
    if target.exists() and target.stat().st_size == size:
        return print(f"  have {name}")
    KOKORO.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    print(f"  downloading {name}, {size / 1e6:.0f} MB", flush=True)
    done, shown = 0, 0
    with urllib.request.urlopen(RELEASE + name, timeout=60) as response, open(part, "wb") as f:
        while block := response.read(1 << 20):
            f.write(block)
            done += len(block)
            if done / size >= shown + 0.25:
                shown = int(done / size * 4) / 4
                print(f"    {shown:.0%}", flush=True)
    if fingerprint(part) != expected:
        part.unlink()
        sys.exit(f"{name} did not arrive in one piece. Run setup.cmd again.")
    part.replace(target)


def main():
    ap = argparse.ArgumentParser(description="Download the voice and listening models.")
    ap.add_argument("--vietnamese", action="store_true", help="also get the Vietnamese voice (about 0.4 GB more)")
    args = ap.parse_args()
    print("English voice (Kokoro):")
    for name, (size, expected) in VOICE_FILES.items():
        voice_file(name, size, expected)

    print("Listening model (Whisper large-v3-turbo, about 1.6 GB):", flush=True)
    from faster_whisper import download_model

    from align import MODEL_NAME

    try:
        download_model(MODEL_NAME, local_files_only=True)
        print("  have it")
    except Exception:  # not downloaded yet, or only partly
        print("  downloading; this can take 5 to 30 minutes", flush=True)
        download_model(MODEL_NAME)
    if args.vietnamese:
        print("Vietnamese voice (VieNeu):", flush=True)
        from huggingface_hub import snapshot_download

        for name in VIETNAMESE:
            snapshot_download(name)
            print(f"  have {name}")
    print("models ready")


if __name__ == "__main__":
    main()
