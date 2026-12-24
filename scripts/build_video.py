"""Text-to-video step 2: turn scenes.json + timing.json into a HyperFrames project.

Usage: python scripts/build_video.py <project>

Writes <project>/render/ (index.html plus copied assets). Scene templates and
the theme live in assets/; docs/looks-and-drawing.md says when to use each scene.
"""
import argparse
import html
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from mix_audio import mix, phrase_time, reveal_times, scene_cues
from toolkit import project_dir

ENGINE = Path(__file__).resolve().parent.parent
CAPTION_WORDS = 4
CAPTION_MAX_GAP = 0.45
# About what fits on one caption line; longer lines wrap and strand a word.
CAPTION_MAX_CHARS = 18


def esc(value):
    return html.escape(str(value), quote=True)


def at(scene, index):
    """The data-at attribute for an item that should land as it is spoken."""
    times = scene.get("reveal_at")
    return f' data-at="{times[index]:.3f}"' if times else ""


def scene_title(scene):
    return f'<h1 class="title" data-in="rise">{esc(scene["title"])}</h1>' + (
        f'<p class="kicker" data-in="fade">{esc(scene["kicker"])}</p>' if scene.get("kicker") else ""
    )


def scene_stat(scene):
    prefix = esc(scene.get("prefix", ""))
    suffix = esc(scene.get("suffix", ""))
    start = float(scene.get("from", 0))
    decimals = int(scene.get("decimals", 0))
    return (
        f'<p class="label" data-in="fade">{esc(scene.get("label", ""))}</p>'
        f'<div class="stat">{prefix}<span class="count" data-from="{start}" '
        f'data-to="{float(scene["value"])}" data-decimals="{decimals}">{start:.{decimals}f}</span>{suffix}</div>'
        f'<p class="note" data-in="rise">{esc(scene.get("note", ""))}</p>'
    )


def scene_list(scene):
    items = "".join(
        f'<li data-in="pop"{at(scene, i)}><span class="dot"></span>{esc(item)}</li>'
        for i, item in enumerate(scene["items"])
    )
    return f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2><ul class="items">{items}</ul>'


def scene_compare(scene):
    rows = scene["rows"]
    top = max(float(r["value"]) for r in rows) or 1
    out = []
    for i, r in enumerate(rows):
        pct = float(r["value"]) / top * 100
        tone = " accent" if r.get("accent") else ""
        out.append(
            f'<div class="row" data-in="fade"{at(scene, i)}><div class="row-label">{esc(r["label"])}</div>'
            f'<div class="track"><div class="fill{tone}" data-width="{pct:.1f}"></div></div>'
            f'<div class="row-value{tone}">{esc(r.get("display", r["value"]))}</div></div>'
        )
    return f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2><div class="rows">{"".join(out)}</div>'


def scene_flow(scene):
    # "join" is the word between steps. Use it for a choice; the default arrow means a sequence.
    joiner = esc(scene.get("join", "↓"))
    parts = []
    for i, step in enumerate(scene["steps"]):
        if i:
            parts.append(f'<div class="arrow" data-in="fade"{at(scene, i)}>{joiner}</div>')
        tone = " accent" if step.get("accent") else ""
        parts.append(f'<div class="box{tone}" data-in="pop"{at(scene, i)}>{esc(step["text"])}</div>')
    return f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2><div class="flow">{"".join(parts)}</div>'


def scene_image(scene):
    heading = f'<h2 class="heading" data-in="rise">{esc(scene["heading"])}</h2>' if scene.get("heading") else ""
    label = f'<figcaption>{esc(scene["label"])}</figcaption>' if scene.get("label") else ""
    # "fit": "contain" shows the whole picture with no crop or push-in, for screenshots of text.
    if scene.get("fit") == "contain":
        frame, img = "card-frame fit", ""
    else:
        frame, img = "card-frame", ' class="kb"'
    return (
        f'{heading}<figure class="card" data-in="pop"><div class="{frame}">'
        f'<img{img} src="{esc(scene["image"])}" alt="" /></div>{label}</figure>'
    )


def reveal(scene, index):
    """The time item `index` is spoken, or None to let runtime.js stagger it."""
    times = scene.get("reveal_at")
    return times[index] if times else None


def data_at(seconds):
    return f' data-at="{seconds:.3f}"' if seconds is not None else ""


def placeholder_logo(name):
    """A labeled stand-in where a company logo would go; real logos are added by hand."""
    initials = "".join(w[0] for w in str(name).split()[:2]).upper()
    return f"<b>{esc(initials)}</b><span>{esc(name)} logo</span>"


def scene_headline(scene):
    # A "breaking" opener: tag and date, a stack of documents, then the headline.
    date = f'<span class="tag">{esc(scene["date"])}</span>' if scene.get("date") else ""
    logo = scene.get("logo")
    if isinstance(logo, dict) and logo.get("image"):
        chip = f'<div class="doc-logo has-img"><img src="{esc(logo["image"])}" alt="{esc(logo["name"])}" /></div>'
    elif logo:
        chip = f'<div class="logo doc-logo">{placeholder_logo(logo["name"] if isinstance(logo, dict) else logo)}</div>'
    else:
        chip = ""
    # Optional row of the parties involved: a real logo card with its short role printed inside.
    parties = "".join(
        f'<div class="party"><div class="party-mark">'
        + (f'<img src="{esc(x["image"])}" alt="{esc(x["name"])}" />' if x.get("image") else f'<b>{esc(x["name"])}</b>')
        + (f'<span>{esc(x["role"])}</span>' if x.get("role") else "")
        + '</div></div>'
        for x in scene.get("parties", [])
    )
    parties = f'<div class="parties" data-in="rise">{parties}</div>' if parties else ""
    stamp = f'<div class="stamp">{esc(scene["stamp"])}</div>' if scene.get("stamp") else ""
    lines = "<i></i>" * 5
    return (
        f'<div class="tagrow" data-in="fade"><span class="tag solid">{esc(scene.get("tag", "Breaking"))}</span>{date}</div>'
        f'<div class="docs" data-in="pop"><div class="doc d1">{lines}</div><div class="doc d2">{lines}</div>'
        f'<div class="doc d3"><div class="doc-label">{esc(scene.get("doc_label", ""))}</div>{lines}{chip}{stamp}</div></div>'
        f'<h1 class="title" data-in="rise">{esc(scene["title"])}</h1>{parties}'
    )


def scene_pricepath(scene):
    # Chart box matches the scene width (1080 - 90 - 130) so SVG units are pixels.
    width, height = 860, 640
    left, right, top, bottom = 110, 750, 230, 560
    points = scene["points"]
    values = [float(p["value"]) for p in points]
    spread = (max(values) - min(values)) or 1
    low, high = min(values) - spread * 0.25, max(values) + spread * 0.15
    step = (right - left) / max(len(points) - 1, 1)
    xy = [(left + i * step, bottom - (v - low) / (high - low) * (bottom - top)) for i, v in enumerate(values)]

    grid = "".join(f'<line class="gridline" x1="0" x2="{width}" y1="{y}" y2="{y}" />' for y in (top, (top + bottom) / 2, bottom))
    segments, marks = [], []
    for i, (p, (x, y)) in enumerate(zip(points, xy)):
        spoken = reveal(scene, i)
        # Each segment draws toward its point; the point and price land as it arrives.
        if i:
            (x0, y0) = xy[i - 1]
            segments.append(
                f'<path class="seg" d="M{x0:.1f},{y0:.1f} L{x:.1f},{y:.1f}" pathLength="1" '
                f'stroke-dasharray="1" stroke-dashoffset="1" data-draw{data_at(spoken)} />'
            )
        land = None if spoken is None else spoken + (0.4 if i else 0)
        sub = f'<div class="pt-sub">{esc(p["sub"])}</div>' if p.get("sub") else ""
        # Lift the price above a neighbouring segment that rises toward it, so the line never
        # runs through the label (falling line from the left, rising line to the right).
        climb = 0.0
        if i:
            climb = max(climb, (y - xy[i - 1][1]) / step)
        if i + 1 < len(xy):
            climb = max(climb, (y - xy[i + 1][1]) / step)
        lift = 34 + climb * 170
        marks.append(
            f'<div class="pt" style="left:{x:.1f}px;top:{y:.1f}px"><div class="dot2" data-in="pop"{data_at(land)}></div></div>'
            f'<div class="pt-price" style="left:{x:.1f}px;top:{y - lift:.1f}px"><div data-in="pop"{data_at(land)}>'
            f'<span class="num">{esc(p.get("display", p["value"]))}</span>{sub}</div></div>'
            f'<div class="pt-date" style="left:{x:.1f}px;top:{bottom + 34}px"><div data-in="fade"{data_at(land)}>{esc(p.get("label", ""))}</div></div>'
        )
    return (
        f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2>'
        f'<div class="chart" style="width:{width}px;height:{height}px"><svg viewBox="0 0 {width} {height}">{grid}{"".join(segments)}</svg>{"".join(marks)}</div>'
        + (f'<p class="note" data-in="fade">{esc(scene["note"])}</p>' if scene.get("note") else "")
    )


def scene_quote(scene):
    # The source document drawn as a page, with one pull-quote highlighted as it is read.
    # Keep "quote" short (under 15 words) and word for word from the source.
    tone = " bad" if scene.get("tone") == "bad" else ""
    heading = f'<h2 class="heading" data-in="rise">{esc(scene["heading"])}</h2>' if scene.get("heading") else ""
    mark_at = f' data-at="{float(scene["mark_at"]):.3f}"' if scene.get("mark_at") is not None else ""
    head = (
        f'<div class="qdoc-head"><b>{esc(scene.get("source", ""))}</b><span>{esc(scene.get("date", ""))}</span></div>'
    )
    cite = f'<p class="cite" data-in="fade">{esc(scene["citation"])}</p>' if scene.get("citation") else ""
    return (
        f'{heading}<figure class="qdoc" data-in="pop"><div class="qdoc-page kb">{head}<i></i><i class="short"></i>'
        f'<blockquote class="qline"><span class="mark{tone}" data-mark{mark_at}>“{esc(scene["quote"])}”</span></blockquote>'
        f'<i class="short"></i></div></figure>{cite}'
    )


def scene_moneyflow(scene):
    # Boxes joined by dotted paths that draw in as each box is spoken, then keep flowing.
    # Node x, y are box centres and link "points" are corners, both in chart pixels.
    width, height = int(scene.get("width", 860)), int(scene.get("height", 780))
    nodes = {n["id"]: (i, n) for i, n in enumerate(scene["nodes"])}
    uid = scene.get("_id", "s")  # ids must be unique across scenes, or masks resolve to another scene's paths
    svg, over = [], []
    for k, link in enumerate(scene.get("links", [])):
        land = max(reveal(scene, nodes[link["from"]][0]) or 0, reveal(scene, nodes[link["to"]][0]) or 0) or None
        d = "M" + " L".join(f"{x:.0f},{y:.0f}" for x, y in link["points"])
        tone = " accent" if link.get("accent") else ""
        # "break_say": the path stops, turns red and gets an X (at "break_at") when that phrase is spoken.
        broken = phrase_time(scene.get("_words", []), link["break_say"]) if link.get("break_say") else None
        stop = f' data-stop="{broken:.3f}"' if broken is not None else ""
        if broken is not None:
            bx, by = link.get("break_at", link["points"][len(link["points"]) // 2])
            over.append(f'<div class="mf-x" style="left:{bx}px;top:{by}px"><div data-in="pop" data-at="{broken + 0.15:.3f}"></div></div>')
        svg.append(
            f'<mask id="{uid}-mf{k}" maskUnits="userSpaceOnUse" x="-40" y="-40" width="{width + 80}" height="{height + 80}">'
            f'<path d="{d}" fill="none" stroke="#fff" stroke-width="40" stroke-linecap="round" pathLength="1" '
            f'stroke-dasharray="1" stroke-dashoffset="1" data-draw data-dur="0.7"{data_at(land)} /></mask>'
            f'<path id="{uid}-mfp{k}" class="ant{tone}" d="{d}" mask="url(#{uid}-mf{k})"{stop} />'
            f'<circle class="packet{tone}" r="13" data-path="{uid}-mfp{k}"{data_at(None if land is None else land + 0.7)}{stop} />'
        )
        if link.get("label"):
            lx, ly = link.get("label_at", link["points"][len(link["points"]) // 2])
            over.append(
                f'<div class="mf-label{tone}" style="left:{lx}px;top:{ly}px"><div data-in="pop"{data_at(None if land is None else land + 0.5)}{stop}>'
                f'{esc(link["label"])}</div></div>'
            )
    for i, node in enumerate(scene["nodes"]):
        w, h = int(node.get("w", 360)), int(node.get("h", 180))
        tone = " accent" if node.get("accent") else ""
        spoken = reveal(scene, i)
        sub = f'<span class="mf-sub">{esc(node["sub"])}</span>' if node.get("sub") else ""
        dots = ""
        if node.get("dots"):
            dots = '<div class="mf-dots">' + "".join(
                f'<b class="{"on" if j == 0 else ""}" data-in="pop"{data_at(None if spoken is None else spoken + 0.25 + j * 0.07)}></b>'
                for j in range(int(node["dots"]))
            ) + "</div>"
        extra = ""
        for key in ("tag", "stamp"):
            mark = node.get(key)
            if mark:
                when = phrase_time(scene.get("_words", []), mark.get("say", mark["text"]))
                extra += f'<div class="mf-{key}" data-in="pop"{data_at(when)}>{esc(mark["text"])}</div>'
        over.append(
            f'<div class="mf-node" style="left:{node["x"] - w / 2:.0f}px;top:{node["y"] - h / 2:.0f}px;width:{w}px;height:{h}px">'
            f'<div class="mf-box{tone}" data-in="pop"{data_at(spoken)}>{sub}<strong>{esc(node["text"])}</strong>{dots}</div>{extra}</div>'
        )
    heading = f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2>' if scene.get("heading") else ""
    note = f'<p class="note small" data-in="fade">{esc(scene["note"])}</p>' if scene.get("note") else ""
    return (
        f'{heading}<div class="mflow" style="width:{width}px;height:{height}px">'
        f'<svg viewBox="0 0 {width} {height}">{"".join(svg)}</svg>{"".join(over)}</div>{note}'
    )


def scene_logogrid(scene):
    logos = scene["logos"][:12]
    cols = 3 if len(logos) <= 9 else 4
    tiles = "".join(
        f'<div class="logo" data-in="pop"{at(scene, i)}>'
        + (f'<img src="{esc(logo["image"])}" alt="" /><span>{esc(logo["name"])}</span>' if logo.get("image") else placeholder_logo(logo["name"]))
        + "</div>"
        for i, logo in enumerate(logos)
    )
    return f'<h2 class="heading" data-in="rise">{esc(scene.get("heading", ""))}</h2><div class="logos" style="--cols:{cols}">{tiles}</div>'


def scene_poll(scene):
    options = scene["options"][:3]
    rows = []
    for i, option in enumerate(options):
        value = option.get("value")
        tone = " accent" if option.get("accent") else ""
        pct = f'<span class="opt-pct num">{float(value):.0f}%</span>' if value is not None else ""
        rows.append(
            f'<div class="opt row" data-in="pop"{at(scene, i)}><div class="fill{tone}" data-width="{float(value or 0):.1f}"></div>'
            f'<div class="opt-text"><span class="opt-key">{"ABC"[i]}</span>{esc(option["text"])}{pct}</div></div>'
        )
    note = f'<p class="poll-note" data-in="fade">{esc(scene["note"])}</p>' if scene.get("note") else ""
    return f'<h2 class="heading" data-in="rise">{esc(scene["question"])}</h2><div class="poll">{"".join(rows)}</div>{note}'


TEMPLATES = {
    "title": scene_title,
    "stat": scene_stat,
    "list": scene_list,
    "compare": scene_compare,
    "flow": scene_flow,
    "image": scene_image,
    "headline": scene_headline,
    "pricepath": scene_pricepath,
    "logogrid": scene_logogrid,
    "poll": scene_poll,
    "quote": scene_quote,
    "moneyflow": scene_moneyflow,
}

# Corner mark for themes that carry one. Credit Cowboy uses its real logo (white cut-outs in
# assets/brand/). HAT is the older drawn stand-in, kept for any theme without a logo file.
HAT = (
    '<svg viewBox="0 0 120 70" fill="currentColor"><path d="M38 42 C36 14 50 6 60 15 C70 6 84 14 82 42 Z" />'
    '<path d="M4 40 C26 56 94 56 116 40 C108 56 86 66 60 66 C34 66 12 56 4 40 Z" /></svg>'
)
BRANDS = {
    "creditcowboy": '<div class="brand logo-lockup"><img class="brand-icon" src="brand/cc-icon.png" alt="" />'
    '<img class="brand-word" src="brand/cc-wordmark.png" alt="Credit Cowboy" /></div>'
}


def media_seconds(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True,
        text=True,
    )
    return float(out.stdout.strip() or 0)


def use_media(project, render, relative, used):
    """Copy one media file into the render folder and remember it for the credits."""
    source = project / relative
    if not source.exists():
        sys.exit(f"Media file not found: {source}")
    target = render / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy(source, target)
    used.add(Path(relative).name)
    return source


def background_tags(scene, element_id, start, span, project, render, used):
    """Full-screen image or b-roll behind a scene, with a scrim keeping text readable."""
    background = scene.get("background")
    if not background:
        return ""
    dim = float(background.get("dim", 0.55))
    timing = f'data-start="{start}" data-duration="{span:.3f}"'
    if background.get("video"):
        source = use_media(project, render, background["video"], used)
        offset = float(background.get("from", 0))
        available = media_seconds(source) - offset
        if available < span:
            sys.exit(f"{source.name} has {available:.1f}s from {offset}s but the scene needs {span:.1f}s")
        media = (
            f'<video id="{element_id}-bg" class="clip bg" src="{esc(background["video"])}" {timing} '
            f'data-media-start="{offset}" muted data-track-index="0"></video>'
        )
    else:
        use_media(project, render, background["image"], used)
        media = f'<img id="{element_id}-bg" class="clip bg kb" src="{esc(background["image"])}" {timing} data-track-index="0" alt="" />'
    return media + f'<div class="clip scrim" style="opacity:{dim}" {timing} data-track-index="0"></div>'


def write_credits(project, used):
    """Write credits.txt for the post description, and flag anything without a record."""
    if not used:
        return
    path = project / "media" / "credits.json"
    credits = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    lines = []
    for name in sorted(used):
        record = credits.get(name)
        if not record:
            print(f"warning: no license record for {name}; add it with \"vid media add\" before posting")
            continue
        if record.get("license") == "Own":
            continue
        lines.append(f'"{record["title"]}" by {record["creator"]}, {record["license"]}, {record["page"]}')
    if lines:
        (project / "credits.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"credits for the post description: {project / 'credits.txt'}")


def caption_groups(words):
    """Group words into short caption lines, breaking on pauses and punctuation."""
    groups, current = [], []
    for word in words:
        line = " ".join(w["text"] for w in current + [word])
        if current and (
            len(current) >= CAPTION_WORDS
            or len(line) > CAPTION_MAX_CHARS
            or word["start"] - current[-1]["end"] > CAPTION_MAX_GAP
        ):
            groups.append(current)
            current = []
        current.append(word)
        if word["text"][-1] in ".,:;?!":
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def plain(word):
    return re.sub(r"[^0-9a-z]", "", str(word).lower())


def caption_tags(words, hot=(), bad=()):
    """HTML for the caption lines. Numbers and the scene's "hot" words stand out; "bad" words are for bad news."""
    hot, bad = {plain(w) for w in hot}, {plain(w) for w in bad}

    def tone(text):
        if plain(text) in bad:
            return " bad"
        return " hot" if re.search(r"[0-9]", text) or plain(text) in hot else ""

    tags = []
    groups = caption_groups(words)
    for g, group in enumerate(groups):
        start = group[0]["start"]
        end = groups[g + 1][0]["start"] if g + 1 < len(groups) else group[-1]["end"] + 0.15
        spans = "".join(
            f'<span class="w{tone(w["text"])}" data-t="{w["start"]:.3f}">{esc(w["text"])}</span>'
            for w in group
        )
        tags.append(
            f'<div class="clip cap" data-start="{start:.3f}" data-duration="{end - start:.3f}" data-track-index="2">{spans}</div>'
        )
    return tags


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    args = ap.parse_args()

    project = project_dir(args.project)
    spec = json.loads((project / "scenes.json").read_text(encoding="utf-8"))
    timing = json.loads((project / "timing.json").read_text(encoding="utf-8"))
    if len(spec["scenes"]) != len(timing["scenes"]):
        sys.exit("scenes.json changed since timing.json was made; run \"vid voice\" again")

    render = project / "render"
    render.mkdir(exist_ok=True)
    # With music or effects requested the rendered track is the mix, not the bare voice.
    music = spec.get("music")
    wants_sfx = spec.get("sfx", False)
    if music or wants_sfx:
        report = mix(
            project / "audio" / "voice.wav",
            render / "voice.wav",
            music=music,
            cues=scene_cues(spec, timing) if wants_sfx else (),
        )
        print(f"mixed audio: {report}")
    else:
        shutil.copy(project / "audio" / "voice.wav", render / "voice.wav")
    shutil.copy(ENGINE / "assets" / "theme.css", render / "theme.css")
    shutil.copy(ENGINE / "assets" / "runtime.js", render / "runtime.js")
    shutil.copytree(ENGINE / "assets" / "brand", render / "brand", dirs_exist_ok=True)
    fonts = render / "fonts"
    fonts.mkdir(exist_ok=True)
    for family in ("fontsource-be-vietnam-pro", "fontsource-fraunces", "fontsource-anton"):
        for f in (ENGINE / "assets" / "fonts" / family / "files").glob("*-[47]00-normal.woff2"):
            shutil.copy(f, fonts / f.name)

    duration = timing["duration"]
    scenes_html, captions_html, cues = [], [], []
    used_media = set()
    last = len(spec["scenes"]) - 1
    for i, (scene, t) in enumerate(zip(spec["scenes"], timing["scenes"])):
        kind = scene.get("type", "title")
        if kind not in TEMPLATES:
            sys.exit(f"Scene {i + 1}: unknown type '{kind}'. Use one of {sorted(TEMPLATES)}")
        start = t["start"]
        end = duration if i == last else timing["scenes"][i + 1]["start"]
        if kind == "image":
            use_media(project, render, scene["image"], used_media)
        if kind == "headline":
            logo = scene.get("logo")
            for item in ([logo] if isinstance(logo, dict) else []) + scene.get("parties", []):
                if item.get("image"):
                    use_media(project, render, item["image"], used_media)
        if kind == "logogrid":
            for logo in scene["logos"][:12]:
                if logo.get("image"):
                    use_media(project, render, logo["image"], used_media)
        scene = {**scene, "reveal_at": reveal_times(scene, t["words"], start, end - start), "_words": t["words"], "_id": f"s{i}"}
        eyebrow = (
            f'<p class="eyebrow" data-in="fade">{esc(scene["kicker"])}</p>' if scene.get("kicker") and kind != "title" else ""
        )
        behind = background_tags(scene, f"s{i}", start, end - start, project, render, used_media)
        has_bg = " has-bg" if behind else ""
        scenes_html.append(
            f'{behind}<section id="s{i}" class="clip scene scene-{kind}{has_bg}" data-start="{start}" '
            f'data-duration="{end - start:.3f}" data-track-index="1">{eyebrow}{TEMPLATES[kind](scene)}</section>'
        )
        cues.append({"id": f"s{i}", "start": start, "end": end, "beats": True, "wipe": i > 0})
        captions_html += caption_tags(t["words"], scene.get("hot", ()), scene.get("bad", ()))

    theme = spec.get("theme", "paper")
    page = f"""<!doctype html>
<html lang="{esc(spec.get('language', 'vi'))}" data-resolution="portrait">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<link rel="stylesheet" href="theme.css" />
</head>
<body class="theme-{esc(theme)}">
<div id="root" data-composition-id="main" data-start="0" data-duration="{duration}" data-width="1080" data-height="1920">
{''.join(scenes_html)}
{BRANDS.get(theme, "")}
<div id="wipe"></div>
<div id="captions">{''.join(captions_html)}</div>
<audio id="voice" src="voice.wav" data-start="0" data-duration="{duration}" data-volume="1" data-track-index="0"></audio>
</div>
<script>window.SCENE_CUES = {json.dumps(cues)};</script>
<script src="runtime.js"></script>
</body>
</html>
"""
    (render / "index.html").write_text(page, encoding="utf-8")
    write_credits(project, used_media)
    print(f"built {render / 'index.html'} ({duration:.1f}s, {len(cues)} scenes)")


if __name__ == "__main__":
    main()
