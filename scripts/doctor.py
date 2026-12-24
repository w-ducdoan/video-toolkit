"""Say in plain words what is installed and what is missing. Changes nothing.

Usage: vid doctor     (works before setup too)
"""
import importlib.metadata
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from toolkit import CACHE, ENGINE, KOKORO, find_browser, free_memory_gb, projects_root, settings

GOOD, BAD, NOTE = "[ok]     ", "[missing]", "[note]   "
missing = []


def say(good, name, detail, fix="", needed=True):
    print(f"{GOOD if good else BAD if needed else NOTE} {name}: {detail}")
    if not good:
        if needed:
            missing.append(name)
        if fix:
            print(f"{'':10}{fix}")


def version(program, *options):
    path = shutil.which(program)
    if not path:
        return None
    try:
        done = subprocess.run([path, *options], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"\d+(\.\d+)*", done.stdout + done.stderr)
    return found.group(0) if found else None


def packages(name):
    """Packages from a requirements file that are not here in the tested version."""
    wrong = []
    for line in (ENGINE / name).read_text(encoding="utf-8").splitlines():
        if "==" not in line or line.startswith("#"):
            continue
        package, wanted = line.strip().split("==")
        try:
            if importlib.metadata.version(package) != wanted:
                wrong.append(package)
        except importlib.metadata.PackageNotFoundError:
            wrong.append(package)
    return wrong


def hub_folder():
    home = Path(os.environ.get("HF_HOME") or Path.home() / ".cache" / "huggingface")
    return Path(os.environ.get("HF_HUB_CACHE") or home / "hub")


def downloaded(repo, file):
    folder = hub_folder() / ("models--" + repo.replace("/", "--")) / "snapshots"
    return any(folder.glob(f"*/{file}")) if folder.is_dir() else False


def main():
    print(f"Toolkit folder: {ENGINE}\nProjects folder: {projects_root()}\n")
    inside = Path(sys.prefix).resolve() == (ENGINE / ".venv").resolve()
    say(inside and sys.version_info[:2] == (3, 13), "Python 3.13 with its own package folder",
        f"running {sys.version.split()[0]}" + ("" if inside else ", but the .venv folder is not there yet"), "Run setup.cmd")
    if inside:
        wrong = packages("requirements.txt")
        say(not wrong, "Python packages", "all in the tested versions" if not wrong else f"{len(wrong)} missing or different: {', '.join(wrong[:6])}", "Run setup.cmd")

    found = version("ffmpeg", "-version")
    say(found and shutil.which("ffprobe"), "FFmpeg, which cuts and joins video", f"version {found}" if found else "not found",
        "Run setup.cmd, or: winget install --id Gyan.FFmpeg -e")
    if found:
        built = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
        lost = [f for f in ("subtitles", "loudnorm", "freezedetect") if f" {f} " not in built]
        if lost:
            say(False, "FFmpeg parts", f"this copy has no {', '.join(lost)}", "Install the full version: winget install --id Gyan.FFmpeg -e")
    found = version("node", "--version")
    say(found and int(found.split(".")[0]) >= 22, "Node.js 22 or newer, which runs the drawings", f"version {found}" if found else "not found",
        "Run setup.cmd, or: winget install --id OpenJS.NodeJS.LTS -e")
    browser = find_browser()
    say(browser, "Chrome or Edge, which draws the frames", str(browser) if browser else "not found", "Run setup.cmd, or: winget install --id Google.Chrome -e")
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    lost = [name for name, file in (("Georgia", "georgiaz.ttf"), ("Franklin Gothic", "framd.ttf")) if not (fonts / file).exists()]
    say(not lost, "Windows fonts for the Credit Cowboy look", "Georgia and Franklin Gothic are here" if not lost else f"no {' or '.join(lost)}",
        "The look still works, with a different font.", needed=False)

    voice = all((KOKORO / name).exists() for name in ("kokoro-v1.0.onnx", "voices-v1.0.bin"))
    say(voice, "English voice", "downloaded" if voice else "not downloaded", "Run setup.cmd")
    listening = downloaded("mobiuslabsgmbh/faster-whisper-large-v3-turbo", "model.bin")
    say(listening, "Listening model, which times every word", "downloaded" if listening else "not downloaded", "Run setup.cmd")

    print("\nExtras you may not need:")
    vietnamese = inside and not packages("requirements-vietnamese.txt") and downloaded("pnnbao-ump/VieNeu-TTS-v3-Turbo", "*")
    say(vietnamese, "Vietnamese voices", "ready" if vietnamese else "not installed", "Only if you want them: setup.cmd -Vietnamese", needed=False)
    concat = Path(os.environ.get("CONCAT_EXE") or Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Concat/concat.exe")
    say(concat.exists(), "Concat, the free video editor", "installed" if concat.exists() else "not installed",
        "For the cards template, and for footage edits you can change by hand. README.md says how to get it.", needed=False)
    keys = [name for name in ("PEXELS_API_KEY", "PIXABAY_API_KEY") if os.environ.get(name)]
    say(keys, "Keys for free stock video", ", ".join(keys) + " set" if keys else "none set", "Searching works without them, with fewer results.", needed=False)
    if not settings():
        print(f"{NOTE} local.json: not there, so projects go in the projects folder here. That is fine.")
    free = shutil.disk_usage(CACHE.parent).free / 1e9
    say(free > 5, "Disk space", f"{free:.0f} GB free", "Make room: each video can use up to 1 GB while it is made.", needed=False)
    memory = free_memory_gb()
    say(memory > 3, "Free memory", f"{memory:.1f} GB", "Close some programs before you make a voice; it needs about 3 GB.", needed=False)

    if missing:
        print(f"\nNot ready yet. Missing: {'; '.join(missing)}.\nRun setup.cmd to fix this.")
        sys.exit(1)
    print("\nReady to make videos.")


if __name__ == "__main__":
    main()
