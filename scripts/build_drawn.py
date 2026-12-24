"""Build a drawn video: put the project's drawings on the voice's clock.

Usage: python scripts/build_drawn.py <project> [--draft]

Reads scenes.json (script, look, brand line) and shots.js (the drawings), plus the word times from
timing-tight.json. With --draft the word times are guessed, so drawings can be checked before the
voice exists. Writes into render/:
  frames.html  the page the renderer draws every frame from
  sheet.html   the page the check sheet is made from
  cues.json    when each shot starts and which sounds play
"""
import argparse
import base64
import json
import subprocess
import sys

from toolkit import ENGINE, project_dir, read_json

LOOKS = ENGINE / "looks"
WORDS_PER_MINUTE = 182      # pace assumed by --draft
HOLD = 0.9                  # seconds the last picture stays after the last word
MAX_IMAGE = 4 * 1024 * 1024
IMAGE_TYPES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".webp": "webp"}


def embed(value):
    """JSON that is safe to put inside a <script> tag."""
    return json.dumps(value, ensure_ascii=False).replace("</", "<\\/")


def data_url(path, kind):
    return f"data:{kind};base64,{base64.b64encode(path.read_bytes()).decode()}"


def word_times(project, spec, draft):
    if draft:
        words, t = [], 0.0
        for scene in spec["scenes"]:
            for word in scene["text"].split():
                words.append([word, round(t, 3), round(t + 0.3, 3)])
                t += 60 / WORDS_PER_MINUTE
        return words, t
    timing = read_json(project / "timing-tight.json", "voice timing (run: vid voice <name>)")
    said = " ".join(w["text"] for s in timing["scenes"] for w in s["words"])
    if said.split() != " ".join(s["text"] for s in spec["scenes"]).split():
        sys.exit("The script changed after the voice was made. Run: vid voice " + project.name)
    return [[w["text"], w["start"], w["end"]] for s in timing["scenes"] for w in s["words"]], timing["duration"]


def pictures(project, spec):
    """Pictures in media/, by file name without the ending, plus the brand logo."""
    found = {}
    logo = spec.get("logo")
    brand = ENGINE / "assets" / "brand" / f"{logo}.png"
    if logo and brand.exists():
        found[logo] = data_url(brand, "image/png")
    folder = project / "media"
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        if path.suffix.lower() not in IMAGE_TYPES or path.name == "contact-sheet.jpg":
            continue
        if path.stat().st_size > MAX_IMAGE:
            print(f"skipped {path.name}: over 4 MB, make it smaller to use it")
            continue
        found[path.stem] = data_url(path, "image/" + IMAGE_TYPES[path.suffix.lower()])
    if logo and logo not in found:
        sys.exit(f'"logo" in scenes.json is "{logo}", but there is no media/{logo}.png')
    return found


def run_shots(project, script):
    """Run the drawings' timing in Node, which also catches typing mistakes."""
    check = subprocess.run(["node", "--check", str(project / "shots.js")], capture_output=True, text=True, encoding="utf-8")
    if check.returncode:
        sys.exit("shots.js has a typing mistake:\n" + "\n".join(check.stderr.splitlines()[:6]))
    report = (
        "\nconsole.log(JSON.stringify({END,shots:SH.map(q=>[+q.s.toFixed(2),q.h[0][1],q.tr]),"
        "cues:SH.flatMap(q=>q.C).sort((a,b)=>a[0]-b[0]).map(x=>[+x[0].toFixed(3),x[1]])}))"
    )
    temp = project / "render" / "cues.tmp.js"
    temp.write_text(script + report, encoding="utf-8")
    result = subprocess.run(["node", str(temp)], capture_output=True, text=True, encoding="utf-8")
    temp.unlink()
    if result.returncode:
        errors = [x for x in result.stderr.splitlines() if "Error" in x]
        sys.exit("shots.js: " + (errors[0].split("Error: ", 1)[-1] if errors else result.stderr[-900:]))
    return result.stdout


def build(project, draft=False):
    spec = read_json(project / "scenes.json")
    folder = LOOKS / spec.get("look", "")
    if not spec.get("look") or not (folder / "look.json").exists():
        known = ", ".join(p.name for p in LOOKS.iterdir() if (p / "look.json").exists())
        sys.exit(f'"look" in scenes.json must be one of: {known}')
    look = read_json(folder / "look.json")
    (project / "render").mkdir(exist_ok=True)

    words, spoken = word_times(project, spec, draft)
    end = round(spoken + HOLD, 2)
    images = pictures(project, spec)
    settings = {
        "company": spec.get("company", "COMPANY"), "brand": spec.get("brand", ""), "logo": spec.get("logo", ""),
        "footer": spec.get("footer", ""), "tag": spec.get("tag", ""), "sources": spec.get("sources", ""),
    }
    order = [LOOKS / "shared/core.js", folder / "pieces.js", LOOKS / "shared/props.js",
             project / "shots.js", LOOKS / "shared/clock.js", folder / "frame.js"]
    script = f"const WORDS={embed(words)};const END={end};const CFG={embed(settings)};\n" + "\n".join(
        path.read_text(encoding="utf-8") for path in order)
    report = run_shots(project, script)
    (project / "render" / "cues.json").write_text(report, encoding="utf-8")

    fonts = "".join(
        f"@font-face{{font-family:{f['family']};font-weight:{f['weight']};src:url({data_url(ENGINE / f['file'], 'font/woff2')})}}"
        for f in look["fonts"])
    wait = "".join(f"await document.fonts.load(\"{f['weight']} 20px {f['family']}\");" for f in look["fonts"])
    tags = "".join(f'<img id="i-{i}" style="display:none" src="{url}">' for i, url in enumerate(images.values()))
    load = f"{embed(list(images))}.forEach((n,i)=>IMG[n]=document.getElementById('i-'+i));"
    top, height = look["area"]
    head = f'<!doctype html><meta charset="utf-8"><style>{fonts}*{{margin:0}}body{{background:#d9dbe3}}</style>'
    start = f"<script>window.onload=async()=>{{{wait}{script}\n{load}const q=new URLSearchParams(location.search),cv=document.getElementById('cv');"

    # Check sheet. In the address: t=1.5,3 times | a,b shots from and to | f=.55,.95 how far into each shot
    # | cols | k size | full=1 whole page
    (project / "render" / "sheet.html").write_text(
        f"""{head}<canvas id="cv"></canvas><pre id="errors"></pre>{tags}{start}
const cols=+(q.get("cols")||6),k=+(q.get("k")||.25),full=q.get("full"),tp=full?0:{top},hh=full?1920:{height};
const ts=q.get("t")?q.get("t").split(",").map(Number):SH.slice(+(q.get("a")||1)-1,+(q.get("b")||999)).flatMap(x=>(q.get("f")||".55,.95").split(",").map(f=>x.s+(x.e-x.s)*f));
const cw=1080*k+8,ch=hh*k+22,err=[];cv.width=cw*Math.min(cols,ts.length);cv.height=ch*Math.ceil(ts.length/cols);c=cv.getContext("2d");
ts.forEach((t,i)=>{{const x=(i%cols)*cw,y=Math.floor(i/cols)*ch;SC=k;OX=x;OY=y-tp*k;c.setTransform(1,0,0,1,0,0);c.save();c.beginPath();c.rect(x,y,1080*k,hh*k);c.clip();
const n=shotAt(t)+1;try{{frame(t)}}catch(e){{err.push(`shot ${{n}} at ${{t.toFixed(1)}}s: ${{e.message}}`)}}c.restore();c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.setLineDash([]);c.textAlign="left";c.font="700 15px Arial";c.fillStyle="#1e2140";c.fillText(Math.floor(t/60)+":"+(t%60).toFixed(1).padStart(4,"0")+"  shot "+n,x+3,y+hh*k+16)}});
document.getElementById("errors").textContent=err.join("\\n");document.title=cv.width+"x"+cv.height}}</script>""",
        encoding="utf-8")
    # The renderer opens this page once per section and collects the frames it draws.
    (project / "render" / "frames.html").write_text(
        f"""{head}<canvas id="cv" width="1080" height="1920"></canvas>{tags}{start}
const k=q.get("k"),send=(p,b)=>fetch(p+k,{{method:"POST",body:b}});c=cv.getContext("2d");let last=Promise.resolve();
try{{for(let f=+q.get("a");f<+q.get("b");f++){{frame(f/30);const b=await new Promise(r=>cv.toBlob(r,"image/png"));await last;last=send("/f/",b)}}await last;await send("/done/")}}
catch(e){{await send("/err/",String(e.stack||e))}}}}</script>""",
        encoding="utf-8")

    result = json.loads(report)
    starts = [s[0] for s in result["shots"]] + [end]
    lengths = [b - a for a, b in zip(starts, starts[1:])]
    print(f"{len(lengths)} shots, {len(result['cues'])} sounds, {end}s{' (guessed timing)' if draft else ''} | "
          f"average shot {sum(lengths) / len(lengths):.1f}s, longest {max(lengths):.1f}s, shortest {min(lengths):.1f}s")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Put the drawings on the voice's clock.")
    ap.add_argument("project")
    ap.add_argument("--draft", action="store_true", help="guess the word times, before the voice is made")
    args = ap.parse_args()
    build(project_dir(args.project), args.draft)
