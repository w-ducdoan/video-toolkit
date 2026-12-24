"""Put cards, labels and cutaways on a clip you filmed, as a Concat project you can open and fix by hand.

  python scripts/build_cards.py <project> --plan      print when everything appears, build nothing
  python scripts/build_cards.py <project>             build concat/ and save check pictures
  python scripts/build_cards.py <project> --export    build it, then render out.mp4

Reads cards.json; docs/footage-editing.md explains every setting. All times there are seconds in your
original clip, so you can read them off while watching it. The footage plays at normal speed: dead
time is cut out, never sped up. Needs Concat, a free video editor (see README.md).
"""
import argparse
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from toolkit import project_dir, read_json, seconds

W, H = 1080, 1920
RED, BLACK = (214, 32, 42), (20, 20, 22)
SUITS = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
BOLD, SYMBOLS = "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguisym.ttf"
LABEL_SECONDS = 1.5
LABEL = {"fontSize": 0.034, "fontWeight": 800, "color": "#ffffff", "strokeWidth": 0.0035, "strokeColor": "#000000", "shadow": True}


# ---------- pictures ----------

def plate(width, height, radius):
    """A white card with a soft shadow, and the drawing pen for it."""
    pad = 14
    image = Image.new("RGBA", (width + 2 * pad, height + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 6, pad + width, pad + height + 6), radius, fill=(0, 0, 0, 150))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(8)))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((pad, pad, pad + width, pad + height), radius, fill=(255, 255, 255, 255))
    return image, pen, pad


def playing_card(name, scale):
    """One playing card from a short name such as "Jh", "10c" or "As"."""
    rank, suit = name[:-1].upper(), SUITS.get(name[-1:].lower())
    if not rank or not suit:
        sys.exit(f"cards.json: '{name}' is not a card. Write the rank and then s, h, d or c, such as 10c")
    w, h = int(150 * scale), int(206 * scale)
    image, pen, pad = plate(w, h, 18 * scale)
    colour = RED if suit in "♥♦" else BLACK
    pen.text((pad + w / 2, pad + h * 0.32), rank, font=ImageFont.truetype(BOLD, int(92 * scale * (0.82 if len(rank) > 1 else 1))), fill=colour, anchor="mm")
    pen.text((pad + w / 2, pad + h * 0.72), suit, font=ImageFont.truetype(SYMBOLS, int(84 * scale)), fill=colour, anchor="mm")
    return image


def text_card(title, sub, scale):
    """A name card: one bold line and an optional smaller one."""
    big, small = ImageFont.truetype(BOLD, int(64 * scale)), ImageFont.truetype(BOLD, int(40 * scale))
    width = int(max(big.getlength(title), small.getlength(sub or ""))) + int(80 * scale)
    if width > W - 80:
        return text_card(title, sub, scale * (W - 80) / width * 0.98)
    height = int((170 if sub else 116) * scale)
    image, pen, pad = plate(width, height, 22 * scale)
    pen.text((pad + width / 2, pad + height * (0.36 if sub else 0.5)), title, font=big, fill=BLACK, anchor="mm")
    if sub:
        pen.text((pad + width / 2, pad + height * 0.75), sub, font=small, fill=(110, 110, 116), anchor="mm")
    return image


def card_picture(card, target):
    """A full-frame see-through picture, so it drops onto the video with nothing to place."""
    scale = float(card.get("size", 1))
    if card.get("playing"):
        pieces = [playing_card(name, scale) for name in card["playing"]]
    elif card.get("text"):
        pieces = [text_card(card["text"], card.get("sub"), scale)]
    else:
        sys.exit('cards.json: every card needs "playing" or "text"')
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    x = (W - sum(p.width for p in pieces) - 10 * (len(pieces) - 1)) // 2
    if x < 0:
        sys.exit(f"cards.json: {len(pieces)} cards are too wide for the frame; make \"size\" smaller")
    for piece in pieces:
        frame.alpha_composite(piece, (x, int(float(card.get("y", 0.4)) * H) - piece.height // 2))
        x += piece.width + 10
    frame.save(target)


def fire(target, centre, frames=42, fps=30):
    """Flames on black that burst out sideways, then die down. The black drops out with a screen blend."""
    rng = np.random.default_rng(7)
    lw, lh = 360, 640  # drawn small and scaled up; flames are soft anyway
    yy, xx = np.mgrid[0:lh, 0:lw].astype(np.float32)
    dx, dy = xx - lw / 2, yy - centre * lh
    r, side = np.sqrt(dx**2 + (dy * 1.9) ** 2), np.where(dx >= 0, 1.0, -1.0)
    theta = np.arctan2(dy, np.abs(dx) + 1e-3)

    def clouds(height, width, blur):
        noise = Image.fromarray((rng.random((height, width)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
        noise = np.asarray(noise, np.float32) / 255
        return (noise - noise.min()) / (noise.max() - noise.min())

    coarse, fine = clouds(256, 1024, 5), clouds(128, 512, 2)
    out = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
                            "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(target)], stdin=subprocess.PIPE)
    for f in range(frames):
        t = f / (frames - 1)
        reach = 40 + 150 * (1 - (1 - min(1, t / 0.35)) ** 3)
        fade = 1.0 if t < 0.55 else max(0, 1 - (t - 0.55) / 0.45) ** 1.5
        swirl = theta + 0.33 * np.sin(r / 22 - t * 7) * (r / (reach + 1)) * side
        wing = np.exp(-((swirl / (0.32 + 0.25 * (r / (reach + 1)))) ** 2))
        env = np.clip(1 - (r / reach) ** 2.2, 0, 1) * np.clip(r / 18, 0, 1)
        pick = lambda tex, slide, stretch, turn, shift: tex[  # noqa: E731
            (((swirl + side) * turn) + shift).astype(np.int32) % tex.shape[0], ((r - t * slide) * stretch).astype(np.int32) % tex.shape[1]]
        noise = 0.65 * pick(coarse, 160, 0.8, 260, 128) + 0.35 * pick(fine, 240, 1.2, 160, 64)
        i = np.clip(wing * env * (noise**1.3) * 2.1 * fade, 0, 1.4)
        rgb = np.stack([np.clip(i * 1.6, 0, 1), np.clip(i * 1.5 - 0.35, 0, 1) * 0.9, np.clip(i * 1.6 - 1.2, 0, 1) * 0.8], -1)
        image = Image.fromarray((rgb * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))
        out.stdin.write(image.tobytes())
    out.stdin.close()
    if out.wait():
        sys.exit("FFmpeg could not write the fire burst")


# ---------- timing ----------

class Clock:
    """Turns seconds in the original clip into seconds in the finished video."""

    def __init__(self, keep):
        self.keep = keep
        self.end = sum(b - a for a, b in keep)

    def at(self, second):
        done = 0.0
        for a, b in self.keep:
            if second < a:
                return done
            if second <= b:
                return done + second - a
            done += b - a
        return done


def schedule(spec, length):
    keep = [tuple(float(x) for x in pair) for pair in spec.get("keep") or [[0, length]]]
    for (a, b), later in zip(keep, keep[1:] + [(length + 1, 0)]):
        if not 0 <= a < b <= length + 0.05 or later[0] < b:
            sys.exit(f"cards.json: the kept piece [{a}, {b}] is out of order or outside the clip ({length:.1f}s)")
    clock = Clock(keep)
    problems = []
    for item in spec.get("labels", []) + spec.get("cards", []) + spec.get("cutaways", []) + spec.get("bursts", []):
        second = float(item.get("at", item.get("from", 0)))
        if not any(a <= second <= b for a, b in keep):
            problems.append(f"{item.get('text') or item.get('file') or item.get('playing') or 'an item'} starts at {second}s, which was cut out")

    labels = []
    for item in spec.get("labels", []):
        if item["seat"] not in spec.get("seats", {}):
            sys.exit(f"cards.json: the label '{item['text']}' uses the seat '{item['seat']}', which is not in \"seats\"")
        start = clock.at(float(item["at"]))
        later = [clock.at(float(o["at"])) for o in spec["labels"] if o["seat"] == item["seat"] and float(o["at"]) > float(item["at"])]
        labels.append({**item, "start": start, "length": min(float(item.get("seconds", LABEL_SECONDS)), min(later + [clock.end]) - start)})
    cutaways = sorted(({**item, "start": clock.at(float(item["at"])) + float(item.get("after", 0)), "length": float(item["seconds"])}
                       for item in spec.get("cutaways", [])), key=lambda c: c["start"])
    for one, two in zip(cutaways, cutaways[1:]):
        if one["start"] + one["length"] > two["start"] + 0.001:
            problems.append(f"the cutaway {one['file']} runs into {two['file']}")
    for label in labels:
        if any(c["start"] <= label["start"] + 0.5 < c["start"] + c["length"] for c in cutaways):
            problems.append(f"the label '{label['text']}' is hidden behind a cutaway")
    cards = [{**item, "start": clock.at(float(item.get("from", 0))),
              "stop": clock.at(float(item["to"])) if item.get("to") is not None else clock.end} for item in spec.get("cards", [])]
    return clock, labels, cutaways, cards, problems


# ---------- the Concat project ----------

def build(project, spec, plan, export, rebuild):
    from concat_client import Concat, export_video, fresh_project, save_project

    clock, labels, cutaways, cards, _ = plan
    clip, art, folder = project / spec["clip"], project / "render", project / "concat"
    art.mkdir(exist_ok=True)
    P = str(folder)
    with Concat() as cc:
        fresh_project(cc, folder, {"width": W, "height": H, "rateNum": 30, "rateDen": 1}, rebuild)
        media = {}

        def bring(file):
            if file not in media:
                got = cc.call("media_import", path=P, file=str(file))
                media[file] = got.get("createdId") or next(m["id"] for m in got["media"] if str(m["path"]).lower() == str(file).lower())
            return media[file]

        def on_lane(track):
            clips = cc.call("timeline_read", path=P)["timeline"]["clips"]
            return sorted((c for c in clips if c["track"] == track), key=lambda c: c["start"])

        # Footage at normal speed: split at every edge, take out the rest and close the gaps.
        cc.call("clip_add", path=P, mediaId=bring(clip), trackId="T1", start=0)
        for t in sorted({t for pair in clock.keep for t in pair} - {0.0}):
            cc.call("clips_split", path=P, clipIds=[c["id"] for c in on_lane("T1")], time=t)
        extra = [c["id"] for c in on_lane("T1") if not any(abs(c["sourceStart"] - a) < 0.01 for a, _ in clock.keep)]
        if extra:
            cc.call("clips_remove", path=P, clipIds=extra, ripple=True)
        pieces = on_lane("T1")
        if len(pieces) != len(clock.keep):
            sys.exit(f"expected {len(clock.keep)} pieces of footage, Concat has {len(pieces)}")
        dissolve = float(spec.get("dissolve", 0.35))
        for piece in pieces[1:] if dissolve else []:
            cc.call("clip_update", path=P, clipId=piece["id"], patch={"transitionIn": {"id": "concat.dissolve", "duration": dissolve}})

        lanes = {}

        def lane(name):
            if name not in lanes:
                lanes[name] = cc.call("track_add", path=P)["createdId"]
            return lanes[name]

        def place(file, track, start, length):
            added = cc.call("clip_add", path=P, mediaId=bring(file), trackId=track, start=round(start, 3))["createdId"]
            have = next(c for c in on_lane(track) if c["id"] == added)["duration"]
            if have + 0.01 < length and file.suffix.lower() != ".png":
                sys.exit(f"{file.name} is {have:.1f}s long, but cards.json asks for {length:.1f}s of it")
            if abs(have - length) > 0.01:
                cc.call("clip_trim", path=P, clipId=added, edge="end", delta=round(length - have, 3))
            return added

        def pop(added, time=0.2):
            cc.call("clip_update", path=P, clipId=added, patch={"motion": {"in": {"kind": "pop", "seconds": time}}})

        def words(track, start, length, text, x, y, **style):
            added = cc.call("title_add", path=P, start=round(start, 3), duration=round(length, 3), trackId=track,
                            offsetY=round(y - 0.5, 4), style={**LABEL, "content": text, **style})["createdId"]
            if abs(x - 0.5) > 0.001:
                cc.call("clip_transform", path=P, clipId=added, offsetX=round(x - 0.5, 4))
            pop(added)

        # Lanes from the bottom up: fire, cards, labels (one lane per seat), cutaways, closing line.
        for n, burst in enumerate(spec.get("bursts", [])):
            flames = art / f"fire-{n}.mp4"
            fire(flames, float(burst.get("y", 0.4)))
            start = clock.at(float(burst["at"]))
            added = place(flames, lane("fire"), start, min(1.4, clock.end - start))
            cc.call("clip_update", path=P, clipId=added, patch={"blend": "screen"})
        for n, card in enumerate(cards):
            picture = art / f"card-{n}.png"
            card_picture(card, picture)
            pop(place(picture, lane(f"card {card.get('lane', n)}"), card["start"], card["stop"] - card["start"]), 0.25)
        for label in labels:
            x, y = spec["seats"][label["seat"]]
            words(lane(f"label {label['seat']}"), label["start"], label["length"], label["text"], x, y, **({"color": label["color"]} if label.get("color") else {}))
        for cut in cutaways:
            added = place(project / cut["file"], lane("cutaways"), cut["start"], cut["length"])
            cc.call("clip_update", path=P, clipId=added, patch={"fadeIn": 0.12, "fadeOut": 0.12})
        closing = spec.get("closing")
        if closing:
            length = min(float(closing.get("seconds", 2.5)), clock.end)
            words(lane("closing"), clock.end - length, length, closing["text"], 0.5, float(closing.get("y", 0.28)),
                  fontSize=0.085, color=closing.get("color", "#36e06f"), strokeWidth=0.005)
        layer = cc.call("effect_layer_add", path=P, effectId="concat.loudness", name="Loudness", sound=True, start=0, duration=clock.end)["createdId"]
        cc.call("clip_update", path=P, clipId=layer, patch={"filters": [{"id": "concat.loudness", "params": {"target": -16}}]})
        save_project(cc, folder)

        check = project / "check"
        check.mkdir(exist_ok=True)
        moments = sorted({round(min(x["start"] + 0.5, clock.end - 0.1), 2) for x in labels + cards + cutaways} | {round(clock.end - 0.4, 2)})
        shots = []
        for n, t in enumerate(moments):
            shots.append(check / f"moment-{n:02d}.png")
            cc.call("preview_frame", path=P, time=t, width=270, height=480, output=str(shots[-1]))
        columns = min(8, len(shots))
        sheet = Image.new("RGB", (columns * 276, -(-len(shots) // columns) * 486), "gray")
        for n, shot in enumerate(shots):
            with Image.open(shot) as image:
                sheet.paste(image.convert("RGB"), (n % columns * 276 + 3, n // columns * 486 + 3))
            shot.unlink()
        sheet.save(check / "moments.jpg", quality=88)
        print(f"built {folder}; look at {check / 'moments.jpg'}, or open the folder in Concat")
        if export:
            export_video(cc, folder, project / "out.mp4")


def main():
    ap = argparse.ArgumentParser(description="Put cards, labels and cutaways on a clip.")
    ap.add_argument("project")
    ap.add_argument("--plan", action="store_true", help="only print when everything appears")
    ap.add_argument("--export", action="store_true", help="also render out.mp4")
    ap.add_argument("--rebuild", action="store_true", help="build again even if the project was edited by hand in Concat")
    args = ap.parse_args()
    project = project_dir(args.project)
    spec = read_json(project / "cards.json")
    if not (project / spec["clip"]).exists():
        sys.exit(f"cards.json names the clip {spec['clip']}, which is not in the project")
    plan = schedule(spec, seconds(project / spec["clip"]))
    clock, labels, cutaways, cards, problems = plan
    print(f"{clock.end:.1f}s after cutting")
    lines = [(x["start"], x["length"], f"label  {x['text']} ({x['seat']})") for x in labels]
    lines += [(x["start"], x["length"], f"cutaway  {x['file']}") for x in cutaways]
    lines += [(x["start"], x["stop"] - x["start"], f"card  {' '.join(x.get('playing', [])) or x.get('text')}") for x in cards]
    for start, length, name in sorted(lines):
        print(f"  {start:6.2f}s for {length:4.1f}s  {name}")
    for problem in problems:
        print("LOOK AT:", problem)
    if not args.plan:
        build(project, spec, plan, args.export, args.rebuild)


if __name__ == "__main__":
    main()
