"""Build a ranking (tier list) video: a board that fills in as you name each item, with you in the corner.

Usage: python scripts/build_ranking.py <project>

Needs transcript.json (from "vid transcribe") and ranking.json, which holds the title, the tiers and
your script split into sections. drop.json removes words, as in a talking-head edit. Writes render/,
ready for HyperFrames. docs/footage-editing.md explains the settings.
"""
import argparse
import shutil
import sys

from align import match_script
from build_video import caption_groups, esc
from cut_footage import rough_cut
from mix_audio import mix
from toolkit import project_dir, read_json, seconds

COLOURS = ["#ff7f7f", "#ffbf7f", "#ffdf7f", "#ffff7f", "#bfff7f", "#7fd8ff", "#c9a7ff"]
TOP, BOTTOM, GAP = 262, 24, 6
PERSON = (540, 1069, 540, 851)      # left, top, width, height of the speaker in the corner
TILE_W, TILE_H, SPACE = 160, 112, 10    # the smallest tile, and the gap between tiles
TILE_SIZES = (2, 1.5, 1)            # tried in this order, so a short list gets big tiles
MAX_WORDS, MAX_CHARS = 3, 16
LANDING = 0.22


def rows_for(tiers):
    height = (1920 - TOP - BOTTOM + GAP) / len(tiers)
    return {t["name"]: (round(TOP + i * height), round(height - GAP)) for i, t in enumerate(tiers)}


def places(top, height, size):
    """Where tiles of this size fit in one row of the board, leaving the speaker's corner free."""
    left, corner = PERSON[0] - 10, PERSON[1] - 4
    wide, tall = round(TILE_W * size), round(TILE_H * size)
    spots = []
    for y in range(top + 14, top + height - tall + 1, tall + SPACE):
        for x in range(170, 1050 - wide + 1, wide + SPACE):
            if x + wide <= left or y + tall <= corner:
                spots.append((x, y))
    return spots


def board(spec, rows):
    """Where every item goes, and the biggest tile size that fits them all."""
    items = [s for s in spec["sections"] if s.get("name")]
    counts = [(rows[t["name"]], sum(s.get("tier") == t["name"] for s in items)) for t in spec["tiers"]]
    size = next((z for z in TILE_SIZES if all(len(places(*row, z)) >= n for row, n in counts)), TILE_SIZES[-1])
    wanted = spec.get("board", {})
    found = {}
    for tier in spec["tiers"]:
        name = tier["name"]
        here = [s["name"] for s in items if s.get("tier") == name]
        order = [n for n in wanted.get(name, []) if n in here] + [n for n in here if n not in wanted.get(name, [])]
        spots = places(*rows[name], size)
        if len(order) > len(spots):
            sys.exit(f"Tier {name} has {len(order)} items but room for {len(spots)}. Use fewer tiers or move an item.")
        found.update(dict(zip(order, spots)))
    lost = [s["name"] for s in items if s["name"] not in found]
    if lost:
        sys.exit(f"These items need a tier that is in the tiers list: {', '.join(lost)}")
    return found, size


def landing_time(section, words):
    """When an item drops onto the board: on its name, or on the word in "lands_on"."""
    target = str(section.get("lands_on") or section["name"]).split()[0].lower().strip(".,")
    for word in words:
        if word["text"].lower().startswith(target):
            return word["start"]
    return words[0]["start"]


def build(project):
    spec = read_json(project / "ranking.json")
    cut, _, heard, ranges, _ = rough_cut(project, 1.0, 0.46)
    render, length = project / "render", seconds(cut)
    print("sound:", mix(cut, render / "voice.wav", music=spec.get("music") or None))

    text = " ".join(s["text"] for s in spec["sections"])
    words = match_script(text, heard, length)
    missed = [w["text"] for w in words if not w["heard"]]
    print(f"{len(words) - len(missed)} of {len(words)} script words found in the recording")
    if missed:
        print(f"timing is a guess for: {' '.join(missed[:20])}")

    rows = rows_for(spec["tiers"])
    spots, tile = board(spec, rows)
    tiles, moves, captions, index, count = [], [], [], 0, 0
    (render / "logos").mkdir(exist_ok=True)
    timed = []
    for number, section in enumerate(spec["sections"]):
        size = len(section["text"].split())
        mine, index = words[index : index + size], index + size
        timed += caption_groups_short(mine)
        if not section.get("name"):
            continue
        x, y = spots[section["name"]]
        logo = section.get("logo")
        if logo:
            if not (project / "logos" / logo).exists():
                sys.exit(f"ranking.json asks for logos/{logo}, which is not in the project")
            shutil.copy(project / "logos" / logo, render / "logos" / logo)
            inside = f'<img src="logos/{esc(logo)}" alt="" />'
        else:
            inside = f"<b>{esc(section['name'])}</b>"
        ground = f"background:{esc(section['background'])};" if section.get("background") else ""
        tiles.append(f'<div class="tile" id="t{number}" style="left:{x}px;top:{y}px;{ground}">{inside}</div>')
        at = landing_time(section, mine)
        moves.append(f'tl.from("#t{number}",{{scale:1.4,opacity:0,duration:{LANDING},ease:"back.out(2)"}},{at:.2f});')
    for i, group in enumerate(timed):
        start, end = group[0]["start"], group[-1]["end"]
        after = timed[i + 1][0]["start"] if i + 1 < len(timed) else length
        spans = []
        for word in group:
            count += 1
            spans.append(f'<span id="w{count}">{esc(word["text"])}</span>')
            moves.append(f'tl.set("#w{count}",{{color:"#ffe14d"}},{word["start"]:.2f});tl.set("#w{count}",{{color:"#ffffff"}},{word["end"]:.2f});')
        shown = max(min(end + 0.3, after) - start, 0.05)
        captions.append(f'<div class="clip cap" data-start="{start:.2f}" data-duration="{shown:.2f}" data-track-index="4">{" ".join(spans)}</div>')

    # A see-through cut-out of the speaker replaces the plain corner picture. It has to match render/rough.mp4 in length.
    person, style = "rough.mp4", "object-fit:cover;object-position:50% 30%;border-radius:18px 0 0 0;"
    if spec.get("cutout"):
        source = project / spec["cutout"]
        if not source.exists() or abs(seconds(source) - length) > 0.2:
            sys.exit(f"{spec['cutout']} is missing or is not the same length as render/rough.mp4 ({length:.1f}s)")
        person, style = "person" + source.suffix, "object-fit:contain;"
        shutil.copy(source, render / person)

    tiers = "".join(
        f'<div class="tier" style="top:{rows[t["name"]][0]}px;height:{rows[t["name"]][1]}px">'
        f'<div class="label" style="background:{esc(t.get("color", COLOURS[i % len(COLOURS)]))}">{esc(t["name"])}</div></div>'
        for i, t in enumerate(spec["tiers"]))
    title = "<br />".join(esc(line) for line in spec["title"].split("|"))
    full = f'data-start="0" data-duration="{length:.2f}"'
    x, y, w, h = PERSON
    (render / "index.html").write_text(f"""<!doctype html>
<html lang="{esc(spec.get('language', 'en'))}" data-resolution="portrait"><head><meta charset="UTF-8" />
<meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:1080px;height:1920px;overflow:hidden;background:#0b0c0f}}
#root{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#0b0c0f;font-family:Arial,Helvetica,sans-serif}}
.layer{{position:absolute;inset:0}}
#title{{position:absolute;left:24px;right:24px;top:40px;text-align:center;color:#fff;font-weight:900;font-size:84px;line-height:1.02;letter-spacing:-1px;text-transform:uppercase}}
.tier{{position:absolute;left:24px;width:1032px;background:#17181c;border-radius:10px;overflow:hidden}}
.label{{width:132px;height:100%;display:flex;align-items:center;justify-content:center;font-size:92px;font-weight:900;color:#111}}
.tile{{position:absolute;width:{TILE_W * tile:.0f}px;height:{TILE_H * tile:.0f}px;border-radius:10px;background:#fff;display:flex;align-items:center;justify-content:center;padding:10px;text-align:center}}
.tile img{{max-width:100%;max-height:100%;object-fit:contain;display:block}}
.tile b{{font-size:{27 * tile:.0f}px;line-height:1.05;color:#111}}
#person{{position:absolute;left:{x}px;top:{y}px;width:{w}px;height:{h}px;{style}}}
.cap{{position:absolute;left:556px;width:508px;top:1690px;text-align:center;font-weight:900;font-size:66px;line-height:1.05;color:#fff;-webkit-text-stroke:10px #000;paint-order:stroke fill}}
</style></head><body>
<div id="root" data-composition-id="main" {full} data-width="1080" data-height="1920">
<div id="bg" class="clip layer" {full} data-track-index="0"><div id="title">{title}</div>{tiers}</div>
<div id="tiles" class="clip layer" {full} data-track-index="1">{''.join(tiles)}</div>
<video id="person" class="clip" src="{person}" muted playsinline {full} data-track-index="2"></video>
{''.join(captions)}
<audio id="voice" src="voice.wav" {full} data-volume="1" data-track-index="3"></audio>
</div>
<script>
const tl=gsap.timeline({{paused:true}});
{chr(10).join(moves)}
tl.to({{}},{{duration:.01}},{length - 0.01:.2f});
window.__timelines=window.__timelines||{{}};window.__timelines["main"]=tl;
</script></body></html>
""", encoding="utf-8")
    print(f"{length:.1f}s, {len(tiles)} items on {len(rows)} tiers, {len(ranges)} pieces of footage")


def caption_groups_short(words):
    """Captions sit in half the frame here, so they hold fewer words than usual."""
    groups = []
    for group in caption_groups(words):
        current = []
        for word in group:
            if current and (len(current) >= MAX_WORDS or len(" ".join(w["text"] for w in current + [word])) > MAX_CHARS):
                groups.append(current)
                current = []
            current.append(word)
        groups.append(current)
    return groups


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Build a ranking video.")
    ap.add_argument("project")
    build(project_dir(ap.parse_args().project))
