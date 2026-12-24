"""Find, download and credit images and b-roll for a project.

  python scripts/fetch_media.py search <project> "<query>" --type image|video [--source openverse|wikimedia|pexels|pixabay]
      Lists licensed candidates, saves them to media/candidates.json and writes a
      numbered contact sheet to media/contact-sheet.jpg (left to right, top to bottom).
  python scripts/fetch_media.py get <project> <candidate number> [--name slug]
      Downloads one candidate, normalizes it and records its credit.
  python scripts/fetch_media.py add <project> <file> --name slug
      Adds a file you own (screenshot, chart, your own footage).

Only licenses allowing commercial use and edits with no share-alike terms are accepted.
A license clears the file itself. It does not clear recognizable people, logos or
trademarks in the picture, so a person still has to look at what gets used.
Pixabay and Pexels each need a free key, in PIXABAY_API_KEY or PEXELS_API_KEY.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so it also runs with python -I
from toolkit import project_dir, settings  # noqa: E402

USER_AGENT = "VideoPipeline/1.0 (personal video tool)"
MAX_BYTES = 300 * 1024 * 1024
MAX_CLIP_SECONDS = 30
FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920
PIXABAY_CACHE = Path(__file__).resolve().parents[1] / ".cache" / "pixabay"
PIXABAY_CACHE_SECONDS = 24 * 60 * 60
PIXABAY_LARGE_IMAGE_MAX = 1280
OPENVERSE_OK = {"cc0": "CC0", "pdm": "Public Domain Mark", "by": "CC BY"}


def http_get(url, headers=None):
    if not url.startswith(("https://", "http://")):
        sys.exit(f"Refusing non-web URL: {url}")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    return urllib.request.urlopen(request, timeout=60)


def get_json(url, headers=None):
    with http_get(url, headers) as response:
        return json.load(response)


def strip_tags(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text or "")).strip()


def search_openverse(query, kind):
    if kind != "image":
        sys.exit("Openverse has no video search. Use --source wikimedia or pexels.")
    params = urllib.parse.urlencode(
        {"q": query, "license_type": "commercial,modification", "page_size": 20, "mature": "false"}
    )
    data = get_json(f"https://api.openverse.org/v1/images/?{params}")
    results = []
    for item in data.get("results", []):
        license_code = (item.get("license") or "").lower()
        if license_code not in OPENVERSE_OK:
            continue
        results.append(
            {
                "kind": "image",
                "title": item.get("title") or "Untitled",
                "creator": item.get("creator") or "Unknown",
                "url": item["url"],
                "thumb": item.get("thumbnail") or item["url"],
                "page": item.get("foreign_landing_url") or item["url"],
                "license": f"{OPENVERSE_OK[license_code]} {item.get('license_version') or ''}".strip(),
                "license_url": item.get("license_url") or "",
                "width": item.get("width") or 0,
                "height": item.get("height") or 0,
                "source": "Openverse",
            }
        )
    return results


def wikimedia_license_ok(short_name):
    name = short_name.lower()
    if name.startswith("cc0") or name.startswith("public domain") or name == "pd":
        return True
    return name.startswith("cc by") and not any(term in name for term in ("-sa", " sa", "-nc", "-nd"))


def search_wikimedia(query, kind):
    term = f"{query} filetype:{'video' if kind == 'video' else 'bitmap'}"
    params = urllib.parse.urlencode(
        {
            "action": "query",
            "format": "json",
            "generator": "search",
            "gsrnamespace": 6,
            "gsrsearch": term,
            "gsrlimit": 30,
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size|mediatype",
            "iiurlwidth": 480,
        }
    )
    data = get_json(f"https://commons.wikimedia.org/w/api.php?{params}")
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    results = []
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        meta = info.get("extmetadata") or {}
        short = (meta.get("LicenseShortName") or {}).get("value", "")
        if not info.get("url") or not wikimedia_license_ok(short):
            continue
        results.append(
            {
                "kind": kind,
                "title": page.get("title", "").replace("File:", ""),
                "creator": strip_tags((meta.get("Artist") or {}).get("value", "")) or "Unknown",
                "url": info["url"],
                "thumb": info.get("thumburl") or info["url"],
                "page": info.get("descriptionurl") or info["url"],
                "license": short,
                "license_url": (meta.get("LicenseUrl") or {}).get("value", ""),
                "width": info.get("width") or 0,
                "height": info.get("height") or 0,
                "source": "Wikimedia Commons",
            }
        )
    return results


def search_pexels(query, kind):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        sys.exit("Pexels needs a free API key in the PEXELS_API_KEY environment variable.")
    headers = {"Authorization": key}
    params = urllib.parse.urlencode({"query": query, "orientation": "portrait", "per_page": 20})
    results = []
    if kind == "video":
        for item in get_json(f"https://api.pexels.com/videos/search?{params}", headers).get("videos", []):
            files = [f for f in item.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
            if not files:
                continue
            # Smallest file that still fills a 1080-wide frame, or else the largest.
            big = [f for f in files if f["width"] >= 1080]
            chosen = min(big, key=lambda f: f["width"]) if big else max(files, key=lambda f: f["width"])
            results.append(
                {
                    "kind": "video",
                    "title": item.get("url", "").rstrip("/").split("/")[-1],
                    "creator": (item.get("user") or {}).get("name", "Unknown"),
                    "url": chosen["link"],
                    "thumb": item.get("image", ""),
                    "page": item.get("url", ""),
                    "license": "Pexels License",
                    "license_url": "https://www.pexels.com/license/",
                    "width": chosen["width"],
                    "height": chosen.get("height") or 0,
                    "source": "Pexels",
                }
            )
    else:
        for item in get_json(f"https://api.pexels.com/v1/search?{params}", headers).get("photos", []):
            results.append(
                {
                    "kind": "image",
                    "title": item.get("alt") or "Untitled",
                    "creator": item.get("photographer", "Unknown"),
                    "url": item["src"]["original"],
                    "thumb": item["src"]["medium"],
                    "page": item.get("url", ""),
                    "license": "Pexels License",
                    "license_url": "https://www.pexels.com/license/",
                    "width": item.get("width") or 0,
                    "height": item.get("height") or 0,
                    "source": "Pexels",
                }
            )
    return results


def fills_frame(width, height):
    """True if a clip covers the 1080x1920 output without being upscaled."""
    return width >= FRAME_WIDTH and height >= FRAME_HEIGHT


def pixabay_json(endpoint, settings):
    """Pixabay's docs require requests to be cached for 24 hours. The key is left out of the cache."""
    fingerprint = hashlib.sha256(f"{endpoint}?{urllib.parse.urlencode(sorted(settings.items()))}".encode()).hexdigest()
    path = PIXABAY_CACHE / f"{fingerprint}.json"
    if path.exists() and time.time() - path.stat().st_mtime < PIXABAY_CACHE_SECONDS:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            print("Pixabay: using results cached in the last 24 hours")
            return data
        except ValueError:
            pass
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        sys.exit("Pixabay needs a free API key in the PIXABAY_API_KEY environment variable.")
    data = get_json(f"{endpoint}?{urllib.parse.urlencode({'key': key, **settings})}")
    PIXABAY_CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def pixabay_large_size(width, height):
    """largeImageURL delivers at most 1280 on the long side, whatever size the original lists."""
    scale = min(1, PIXABAY_LARGE_IMAGE_MAX / max(width, height, 1))
    return round(width * scale), round(height * scale)


def search_pixabay(query, kind):
    settings = {"q": query[:100], "safesearch": "true", "per_page": 30}
    results = []
    if kind == "video":
        # Videos have no orientation filter and few are vertical, so fetch the maximum page and sort here.
        settings["per_page"] = 200
        data = pixabay_json("https://pixabay.com/api/videos/", settings)
        for item in data.get("hits", []):
            sizes = [
                v for v in (item.get("videos") or {}).values()
                if v.get("url") and v.get("width") and v.get("height") and (v.get("size") or 0) <= MAX_BYTES
            ]
            if not sizes:
                continue
            # Smallest file that fills the frame, or else the tallest, since the crop scales to height.
            big = [v for v in sizes if fills_frame(v["width"], v["height"])]
            chosen = min(big, key=lambda v: v["width"]) if big else max(sizes, key=lambda v: v["height"])
            results.append(
                {
                    "kind": "video",
                    "title": item.get("tags") or "Untitled",
                    "creator": item.get("user") or "Unknown",
                    "url": chosen["url"],
                    "thumb": chosen.get("thumbnail") or "",
                    "page": item.get("pageURL") or "",
                    "license": "Pixabay Content License",
                    "license_url": "https://pixabay.com/service/license-summary/",
                    "width": chosen["width"],
                    "height": chosen.get("height") or 0,
                    "source": "Pixabay",
                }
            )
        # Vertical clips first, since landscape loses most of its frame when cropped; soft clips last in each group.
        results.sort(key=lambda r: (r["height"] <= r["width"], not fills_frame(r["width"], r["height"])))
    else:
        settings.update(orientation="vertical", image_type="photo")
        data = pixabay_json("https://pixabay.com/api/", settings)
        for item in data.get("hits", []):
            if item.get("largeImageURL"):
                width, height = pixabay_large_size(item.get("imageWidth") or 0, item.get("imageHeight") or 0)
            else:
                width, height = item.get("webformatWidth") or 0, item.get("webformatHeight") or 0
            results.append(
                {
                    "kind": "image",
                    "title": item.get("tags") or "Untitled",
                    "creator": item.get("user") or "Unknown",
                    "url": item.get("largeImageURL") or item["webformatURL"],
                    "thumb": item.get("webformatURL") or "",
                    "page": item.get("pageURL") or "",
                    "license": "Pixabay Content License",
                    "license_url": "https://pixabay.com/service/license-summary/",
                    "width": width,
                    "height": height,
                    "source": "Pixabay",
                }
            )
    return results


def download(url, path):
    with http_get(url) as response, open(path, "wb") as out:
        total = 0
        while chunk := response.read(1024 * 256):
            total += len(chunk)
            if total > MAX_BYTES:
                out.close()
                path.unlink()
                sys.exit(f"File is over {MAX_BYTES // (1024 * 1024)} MB; pick another.")
            out.write(chunk)


def contact_sheet(candidates, media):
    """A numbered grid has to be read in order: the cells are unlabeled thumbnails."""
    thumbs = media / ".thumbs"
    thumbs.mkdir(parents=True, exist_ok=True)
    inputs = []
    for i, candidate in enumerate(candidates):
        target = thumbs / f"{i + 1:02d}.img"
        try:
            download(candidate["thumb"], target)
            subprocess.run(["ffmpeg", "-v", "error", "-i", str(target), "-frames:v", "1", "-f", "null", "-"], check=True, capture_output=True)
            inputs.append(target)
        except Exception as error:
            print(f"  thumbnail {i + 1} failed: {error}")
            inputs.append(None)
    cols = 5
    cell = 300
    rows = math.ceil(len(inputs) / cols)
    command = ["ffmpeg", "-y", "-v", "error"]
    for item in inputs:
        if item:
            command += ["-i", str(item)]
        else:
            command += ["-f", "lavfi", "-i", f"color=c=gray:s={cell}x{cell}:d=1"]
    parts, layout = [], []
    for i in range(len(inputs)):
        parts.append(
            f"[{i}:v]scale={cell - 8}:{cell - 8}:force_original_aspect_ratio=decrease,"
            f"pad={cell}:{cell}:(ow-iw)/2:(oh-ih)/2:white,setsar=1[t{i}];"
        )
        layout.append(f"{(i % cols) * cell}_{(i // cols) * cell}")
    labels = "".join(f"[t{i}]" for i in range(len(inputs)))
    graph = "".join(parts) + f"{labels}xstack=inputs={len(inputs)}:layout={'|'.join(layout)}:fill=white[out]"
    command += ["-filter_complex", graph, "-map", "[out]", "-frames:v", "1", "-update", "1", str(media / "contact-sheet.jpg")]
    subprocess.run(command, check=True, capture_output=True)
    print(f"contact sheet: {media / 'contact-sheet.jpg'} ({cols} across, {rows} down)")


def normalize_media(raw, kind, target_stem):
    """Re-encode everything: this validates the file and strips embedded metadata."""
    if kind == "video":
        output = target_stem.with_suffix(".mp4")
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-i", str(raw), "-t", str(MAX_CLIP_SECONDS), "-an",
                "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1",
                "-c:v", "libx264", "-crf", "18", "-preset", "fast", "-pix_fmt", "yuv420p", str(output),
            ],
            check=True,
        )
    else:
        output = target_stem.with_suffix(".jpg")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(raw), "-frames:v", "1", "-update", "1", "-map_metadata", "-1",
             "-vf", "scale='min(2160,iw)':-2", "-q:v", "3", str(output)],
            check=True,
        )
    return output


def save_credit(media, record):
    path = media / "credits.json"
    credits = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    credits[record.pop("file")] = record
    path.write_text(json.dumps(credits, ensure_ascii=False, indent=1), encoding="utf-8")


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "media"


def cmd_search(args):
    source = args.source or ("wikimedia" if args.type == "video" else "openverse")
    if not args.source and os.environ.get("PIXABAY_API_KEY"):
        source = "pixabay"
    elif args.type == "video" and not args.source and os.environ.get("PEXELS_API_KEY"):
        source = "pexels"
    finder = {
        "openverse": search_openverse,
        "wikimedia": search_wikimedia,
        "pexels": search_pexels,
        "pixabay": search_pixabay,
    }[source]
    results = finder(args.query, args.type)[: args.limit]
    if not results:
        sys.exit(f"No licensed results for '{args.query}' on {source}.")
    media = project_dir(args.project) / "media"
    media.mkdir(parents=True, exist_ok=True)
    (media / "candidates.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    for i, item in enumerate(results, 1):
        print(f"{i:2d}. {item['title'][:60]} | {item['creator'][:30]} | {item['license']} | {item['width']}x{item['height']} | {item['page']}")
    contact_sheet(results, media)


def cmd_get(args):
    media = project_dir(args.project) / "media"
    candidates = json.loads((media / "candidates.json").read_text(encoding="utf-8"))
    if not 1 <= args.number <= len(candidates):
        sys.exit(f"Pick a number from 1 to {len(candidates)}.")
    item = candidates[args.number - 1]
    stem = media / slugify(args.name or item["title"])
    raw = media / f".download-{stem.name}"
    download(item["url"], raw)
    output = normalize_media(raw, item["kind"], stem)
    raw.unlink()
    save_credit(
        media,
        {
            "file": output.name,
            "title": item["title"],
            "creator": item["creator"],
            "source": item["source"],
            "page": item["page"],
            "license": item["license"],
            "license_url": item["license_url"],
            "fetched": date.today().isoformat(),
        },
    )
    print(f"saved {output} ({output.stat().st_size // 1024} KB) | {item['license']} | {item['creator']}")
    if item["kind"] == "image":
        # Check the delivered file: listings can state a size far above what gets served.
        probe = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "stream=height", "-of", "csv=p=0", str(output)],
            capture_output=True,
            text=True,
        )
        height = int(probe.stdout.strip() or 0)
        if height < 1920:
            print(f"note: only {height}px tall, so it will look soft used full screen; prefer a card or a heavy scrim.")


def cmd_add(args):
    media = project_dir(args.project) / "media"
    media.mkdir(parents=True, exist_ok=True)
    source = Path(args.file)
    kind = "video" if source.suffix.lower() in (".mp4", ".mov", ".m4v", ".webm", ".mkv") else "image"
    output = normalize_media(source, kind, media / slugify(args.name))
    save_credit(media, {"file": output.name, "title": args.name, "creator": settings().get("your_name", "Own work"), "source": "Own file", "license": "Own", "fetched": date.today().isoformat()})
    print(f"saved {output}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("search")
    s.add_argument("project")
    s.add_argument("query")
    s.add_argument("--type", choices=("image", "video"), default="image")
    s.add_argument("--source", choices=("openverse", "wikimedia", "pexels", "pixabay"))
    s.add_argument("--limit", type=int, default=15)
    s.set_defaults(func=cmd_search)
    g = sub.add_parser("get")
    g.add_argument("project")
    g.add_argument("number", type=int)
    g.add_argument("--name")
    g.set_defaults(func=cmd_get)
    a = sub.add_parser("add")
    a.add_argument("project")
    a.add_argument("file")
    a.add_argument("--name", required=True)
    a.set_defaults(func=cmd_add)
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
