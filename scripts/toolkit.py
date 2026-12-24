"""Shared by the other scripts: where things live, your settings, and the programs we need.

Projects can live in two places. In a fresh clone they go in projects/ inside this folder, which
git ignores. To keep them somewhere else, copy local.example.json to local.json and set "projects".
Uses only what comes with Python, so the check command works before setup is done.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parent.parent
CACHE = ENGINE / ".cache"
KOKORO = CACHE / "kokoro"
HYPERFRAMES = "hyperframes@0.9.10"
FFMPEG_PLACES = [
    "%LOCALAPPDATA%/Microsoft/WinGet/Links",
    "%LOCALAPPDATA%/Microsoft/WinGet/Packages/Gyan.FFmpeg*/ffmpeg-*/bin",
    "%ProgramFiles%/ffmpeg/bin",
    "%ProgramData%/chocolatey/bin",
    "%USERPROFILE%/scoop/shims",
    "C:/ffmpeg/bin",
]
BROWSERS = [
    "%ProgramFiles%/Google/Chrome/Application/chrome.exe",
    "%ProgramFiles(x86)%/Google/Chrome/Application/chrome.exe",
    "%LOCALAPPDATA%/Google/Chrome/Application/chrome.exe",
    "%ProgramFiles(x86)%/Microsoft/Edge/Application/msedge.exe",
    "%ProgramFiles%/Microsoft/Edge/Application/msedge.exe",
]


def settings():
    """Your own settings from local.json (git ignores that file), or an empty set."""
    path = ENGINE / "local.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        sys.exit(f"local.json has a typing mistake on line {error.lineno}: {error.msg}")


def setting_path(name, default):
    """A folder named in local.json, read from this folder when it is not a full path."""
    value = settings().get(name)
    return (ENGINE / os.path.expandvars(value)).resolve() if value else Path(default)


def projects_root():
    if os.environ.get("VIDEO_PROJECTS"):
        return Path(os.environ["VIDEO_PROJECTS"]).resolve()
    return setting_path("projects", ENGINE / "projects")


def project_dir(name, must_exist=True):
    """Turn a project name, or a path to its folder, into the folder."""
    given = Path(name)
    named = projects_root() / name
    if given.is_absolute() or len(given.parts) > 1 or (given / "project.json").exists():
        folder = given
    else:
        folder = named
    if must_exist and not folder.is_dir():
        known = sorted(p.name for p in projects_root().iterdir() if p.is_dir()) if projects_root().is_dir() else []
        sys.exit(f"No project called '{name}' in {projects_root()}\nProjects there: {', '.join(known) or 'none yet'}")
    return folder.resolve()


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def matches(pattern):
    """Folders or files matching a path with %NAMES% and * in it, newest name first."""
    path = os.path.expandvars(pattern).replace("\\", "/")
    if "%" in path:
        return []
    if "*" not in path:
        return [Path(path)] if Path(path).exists() else []
    base, _, rest = path.partition("*")
    top = Path(base).parent if not base.endswith("/") else Path(base)
    if not top.is_dir():
        return []
    return sorted(top.glob(path[len(str(top)) + 1:]), reverse=True)


def add_tools_to_path():
    """Make ffmpeg and node findable even when the window was opened before they were installed."""
    for program, places in (("ffmpeg", FFMPEG_PLACES), ("node", ["%ProgramFiles%/nodejs"])):
        if shutil.which(program):
            continue
        for folder in (f for pattern in places for f in matches(pattern)):
            if (folder / f"{program}.exe").exists():
                os.environ["PATH"] = str(folder) + os.pathsep + os.environ["PATH"]
                break


def find_browser():
    """Chrome, or Edge when Chrome is not there. Both can draw the frames."""
    chosen = settings().get("browser")
    if chosen and Path(os.path.expandvars(chosen)).exists():
        return Path(os.path.expandvars(chosen))
    for pattern in BROWSERS:
        found = matches(pattern)
        if found:
            return found[0]
    return None


def need_browser():
    browser = find_browser()
    if not browser:
        sys.exit("Google Chrome is not installed. Run setup.cmd, or install Chrome and try again.")
    return browser


def run(command, **options):
    """Run a program and stop with its own error message if it fails."""
    result = subprocess.run([str(x) for x in command], capture_output=True, text=True,
                            encoding="utf-8", errors="replace", **options)
    if result.returncode:
        sys.exit(f"{Path(str(command[0])).name} failed:\n{(result.stderr or result.stdout)[-1800:]}")
    return result.stdout


def seconds(path):
    """Length of a sound or video file."""
    out = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(out.strip() or 0)


def free_memory_gb():
    """Memory not in use right now, or 8 when Windows doesn't say."""
    try:
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [("size", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                (name, ctypes.c_ulonglong) for name in ("total", "free", "a", "b", "c", "d", "e")]

        status = Status(size=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return status.free / 1024**3
    except (AttributeError, OSError):
        return 8.0


def read_json(path, what="file"):
    path = Path(path)
    if not path.exists():
        sys.exit(f"Missing {what}: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as error:
        sys.exit(f"{path.name} has a typing mistake on line {error.lineno}, column {error.colno}: {error.msg}")


def write_json(path, data, indent=1):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")


add_tools_to_path()
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")
