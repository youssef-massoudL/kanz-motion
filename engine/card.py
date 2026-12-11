"""One card per video: projects/<slug>/video.json. It says what the video is, where its files are, and what still has to happen to it.

    python engine/card.py new <slug> --from <old project> --name "..."   copy the footage and voice of a project into a new paper-kit project
    python engine/card.py new <slug> --type motion --series story --name "..."   a video without his face; both get a blank scene.js to fill in (library/starters)
    python engine/card.py board <slug>      storyboard: open the scene, check it, and save the key frames -> out/storyboard.jpg
    python engine/card.py approve <slug>    the storyboard is right: allow the build (the user's word, never the agent's)
    python engine/card.py build <slug>      render the next version; stops without an approved storyboard or with an unchecked number (--test skips both)
    python engine/card.py set <slug> key=value ...   change a field, "theme=dark|light" and "series=<id>" (library/series.json) included; needs a new storyboard only when a number changes
    python engine/card.py list              every video with its stage and versions

The page (kanz-studio) and Claude read and write the same card, so nobody has to type a path.
"""
import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROJ = ROOT / "projects"
KEEP = ("assets/face", "assets/half", "assets/faces.json", "assets/face-points.json", "assets/freezes.json", "audio", "build", "transcript.json", "joins.json")
SERIES = json.loads((ROOT / "library/series.json").read_text(encoding="utf8"))["series"]
LOOK_BACK = 3           # a main move + object used in one of the last N paper videos is reported
INDEX = """<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8"><title>{name}</title>
<link rel="stylesheet" href="../../runtime/kanz.css"><link rel="stylesheet" href="../../runtime/kanz-look.css">
<link rel="stylesheet" href="../../runtime/kanz-motion.css"><link rel="stylesheet" href="../../runtime/kanz-paper.css"></head>
<body><div id="stage"><div id="world"></div><div id="headline"></div><div id="captions"></div><div id="overlay"></div><div id="vignette"></div><div id="grain"></div></div>
<svg width="0" height="0" style="position:absolute"><filter id="boil" x="-10%" y="-10%" width="120%" height="120%">
<feTurbulence class="boil" type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="1" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G"/></filter></svg>
<script src="../../node_modules/gsap/dist/gsap.min.js"></script><script src="build/timing.js"></script><script src="build/card.js"></script>
<script src="../../runtime/kanz.js"></script><script src="../../runtime/kanz-look.js"></script><script src="../../runtime/kanz-pace.js"></script><script src="../../runtime/kanz-3d.js"></script>
<script src="../../runtime/kanz-footage.js"></script><script src="../../runtime/kanz-split.js"></script><script src="../../runtime/kanz-workshop.js"></script><script src="../../runtime/kanz-snap.js"></script>
<script src="../../runtime/kanz-motion.js"></script><script src="../../library/paper/paper-assets.js"></script><script src="../../runtime/kanz-paper.js"></script><script src="../../runtime/kanz-paper-data.js"></script>
<script src="scene.js"></script></body></html>
"""
# visible text boxes at time t, in stage pixels
BOXES = """(t) => { K.seek(t); const vis = (e) => { for (; e && e.id !== 'stage'; e = e.parentElement) { const c = getComputedStyle(e); if (c.visibility === 'hidden' || +c.opacity < 0.5) return false; } return true; };
  const r = (e) => { const b = e.getBoundingClientRect(); return [b.left, b.top, b.right, b.bottom].map(Math.round); };
  const L = [...document.querySelectorAll('#PB .pt, #PB .ptag')].filter(vis).map((e) => ({ s: e.textContent, b: r(e) }));
  const c = document.querySelector('#captions .box'); if (c && vis(c) && c.textContent.trim()) L.push({ s: '(caption)', b: r(c) }); return L; }"""


def now():
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M")


def load(slug):
    p = PROJ / slug / "video.json"
    if not p.is_file():
        sys.exit(f"no card: {p}")
    return json.loads(p.read_text(encoding="utf8"))


def save(c):
    d = PROJ / c["id"]
    tmp = d / "video.json.tmp"
    tmp.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf8")
    tmp.replace(d / "video.json")
    (d / "build").mkdir(exist_ok=True)
    pub = {k: c.get(k) for k in ("id", "theme", "edit", "series")}
    look = SERIES.get(c.get("series") or "")
    if look:
        pub["look"] = {k: look[k] for k in ("tag", "title", "sheet", "strip", "accent", "ink", "until", "extra", "sounds", "page", "size") if k in look}
    pts = d / "assets/face-points.json"
    if not pts.is_file() and (d / "assets/face").is_dir():                   # his exact eyes and chin, once per video
        import face_points
        face_points.make(d)
    if pts.is_file():
        pub["face"] = json.loads(pts.read_text(encoding="utf8"))
    (d / "build/card.js").write_text("window.KCARD=" + json.dumps(pub, ensure_ascii=False) + ";\n", encoding="utf8")


def cards():
    return [json.loads(p.read_text(encoding="utf8")) for p in sorted(PROJ.glob("*/video.json"), key=lambda p: p.stat().st_mtime, reverse=True)]


def scene_hash(c):
    d = PROJ / c["id"]
    return hashlib.sha256((d / "scene.js").read_bytes() + json.dumps([c.get("edit")] + ([c["series"]] if c.get("series") else []), sort_keys=True).encode()).hexdigest()[:16]


def art():
    """The paper art is made on this computer, once (about 20 seconds); it is never in the repo."""
    if not (ROOT / "library/paper/paper-assets.js").is_file():
        print("making the paper art, once (about 20 seconds)...", flush=True)
        subprocess.run([sys.executable, str(ROOT / "engine/paper_art.py")], check=True)


def blank(d, series, name, face):
    own = ROOT / f"library/starters/{series}.js"
    src = ROOT / "library/starters/face.js" if face else own if own.is_file() else ROOT / "library/starters/story.js"
    (d / "scene.js").write_text(src.read_text(encoding="utf8").replace("__NAME__", name.replace("*/", "")).replace("__FRAMES__", str(face)), encoding="utf8")


def starter(d, a):
    """A blank scene for the series, so nobody starts from an empty file. Without his face also the text lines and a silent voice track."""
    face = a.type.startswith("reel")
    blank(d, a.series, a.name, len(list((d / "assets/face").glob("*.jpg"))) if face else 0)
    if face or (d / "build/timing.js").is_file():
        return
    first = 1.8 if a.series == "radar" else 2.1 if a.series == "word" else 3
    lines = [] if a.series == "radar" else [(first, 6, "اكتب أول جملة *هنا*"), (6, 10, "وتاني جملة *هنا*")]
    caps = [{"start": s, "end": e, "words": [{"w": w.strip("*"), "key": "*" in w} for w in t.split()]} for s, e, t in lines]
    (d / "build").mkdir(exist_ok=True)
    (d / "build/timing.js").write_text("window.DURATION=10;window.TOKENS=[];window.CAPTIONS=" + json.dumps(caps, ensure_ascii=False) + ";\n", encoding="utf8")
    if not (d / "audio/voice.wav").is_file():
        (d / "audio").mkdir(exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "10", str(d / "audio/voice.wav")], check=True)


def dress(d, series="", theme="", app=""):
    """Put a project of make.py in the paper look, or change its style. The scene is replaced only when it is not a paper scene (the old one stays as scene-old.js)."""
    scene, f = d / "scene.js", d / "video.json"
    c = json.loads(f.read_text(encoding="utf8")) if f.is_file() else {
        "schema": "kanz-video-1", "id": d.name, "name": d.name, "kit": "paper", "theme": "light", "series": "any", "stage": "storyboard", "made": now(),
        "source": {"project": ""}, "recipe": "", "audience": "", "facts": [], "edit": {}, "versions": [], "notes": []}
    if series and series not in SERIES:
        sys.exit(f"no style «{series}». Styles: {', '.join(SERIES)}, old")
    if theme not in ("", "light", "dark"):
        sys.exit("light or dark")
    face = len(list((d / "assets/face").glob("*.jpg")))
    c.update(type="reel-face" if face else "motion", series=series or c["series"], theme=theme or c["theme"])
    if app:
        frames(d, app)
    art()
    (d / "index.html").write_text(INDEX.format(name=c["name"]), encoding="utf8")
    save(c)
    old = scene.read_text(encoding="utf8") if scene.is_file() else ""
    if "K.paper(" in old and "اكتب العنوان" not in old:
        return c
    if old and "K.paper(" not in old and old != (ROOT / "projects/_template/scene.js").read_text(encoding="utf8"):
        scene.replace(d / "scene-old.js")
    blank(d, c["series"], c["name"], face)
    return c


def frames(d, app):
    """The screen recording of a Radar how-to, as frames."""
    (d / "assets/app").mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-i", app, "-vf", "fps=24,scale=720:-2", "-q:v", "3", str(d / "assets/app/%06d.jpg")], check=True)


def new(a):
    d, src = PROJ / a.slug, PROJ / a.src
    if d.exists():
        sys.exit(f"{d} exists already")
    if a.series and a.series not in SERIES:
        sys.exit(f"no series «{a.series}». Series: {', '.join(SERIES)}")
    if a.type.startswith("reel") and not (src / "assets/face").is_dir():
        sys.exit(f"a reel with his face needs --from <a project that has the footage> (no frames in {src / 'assets/face'}). Without his face: --type motion")
    if a.series == "radar" and not a.type.startswith("reel") and not a.app:
        sys.exit("a Radar how-to needs the screen recording: --app recording.mp4")
    d.mkdir()
    for k in KEEP:
        s = src / k
        if s.is_dir():
            shutil.copytree(s, d / k)
        elif s.is_file():
            (d / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(s, d / k)
    if a.app:
        frames(d, a.app)
    (d / "index.html").write_text(INDEX.format(name=a.name), encoding="utf8")
    save({"schema": "kanz-video-1", "id": a.slug, "name": a.name, "type": a.type, "kit": "paper", "theme": a.theme, "series": a.series, "stage": "storyboard", "made": now(),
          "source": {"project": a.src}, "recipe": a.recipe, "audience": a.audience, "facts": [], "edit": {}, "versions": [], "notes": []})
    starter(d, a)
    print("new card:", d / "video.json", "- now fill in scene.js (docs/PAPER-KIT.md)")


def layout_check(page, rep):
    """Text that rests off the frame, on other text or on the caption. Moving text is skipped (same box 0.1 s later = resting)."""
    out, seen = [], set()
    for a, b in [x[1:3] for x in rep["layout"] if x[0] != "face"]:
        t = a + 0.05
        while t < b - 0.1:
            A, B = page.evaluate(BOXES, t), page.evaluate(BOXES, t + 0.1)
            still = [x for x in A if any(x["s"] == y["s"] and max(abs(i - j) for i, j in zip(x["b"], y["b"])) < 3 for y in B)]
            bad = [(x["s"], "is cut by the frame edge") for x in still if x["b"][0] < 20 or x["b"][2] > 1060]
            bad += [(x["s"], "is above the top safe line (y 270)") for x in still if (x["b"][1] + (x["b"][3] - x["b"][1]) * .18) < 268]
            bad += [(x["s"], "is under the platform's own text (below y 1440)") for x in still if (x["b"][3] - (x["b"][3] - x["b"][1]) * .18) > 1442]
            for i, x in enumerate(still):
                for y in still[i + 1:]:
                    (l, t0, r, b0), (l2, t2, r2, b2) = x["b"], y["b"]
                    m = .2 * min(b0 - t0, b2 - t2)          # line boxes are taller than the letters
                    if min(r, r2) - max(l, l2) > 8 and min(b0, b2) - max(t0, t2) > m:
                        bad.append((x["s"], f"overlaps «{y['s']}»"))
            for s, w in bad:
                if (s, w) not in seen:
                    seen.add((s, w))
                    out.append({"t": round(t, 2), "kind": "layout", "text": f"«{s}» {w}"})
            t += 0.25
    return out


def content_check(c, rep):
    out, facts = [], {f["id"]: f for f in c.get("facts", [])}
    if any("اكتب العنوان" in str(f.get("value", "")) for f in rep["fields"]):
        out.append({"t": 0, "kind": "fact", "text": "the title is still the blank one from the starter"})
    out += [{"t": 0, "kind": "fact", "text": f"the {SERIES[c['series']]['name']} title needs «{m}»"} for m in rep.get("missing", [])]
    for n in rep["numbers"]:
        f = facts.get(n["fact"]) if n["fact"] else None
        if n["fact"] and not f:
            out.append({"t": n["at"], "kind": "fact", "text": f"{n['text']}: no row «{n['fact']}» in the facts list"})
        elif f and not (f.get("source") and f.get("date") and f.get("status") == "checked"):
            out.append({"t": n["at"], "kind": "fact", "text": f"{n['text']}: needs a source, a date and status \"checked\""})
        elif not f and not n["said"] and not n["example"]:
            out.append({"t": n["at"], "kind": "fact", "text": f"{n['text']}: not marked as a checked fact, as said by him, or as an example"})
    for x in rep["layout"]:
        if c["type"].startswith("reel") and x[0] == "alone" and x[2] - x[1] > 3.01:
            out.append({"t": x[1], "kind": "face", "text": f"graphic alone for {x[2] - x[1]:.1f} s (3 s at most)"})
    end = max(x[2] for x in rep["layout"])
    face = sum(x[2] - x[1] for x in rep["layout"] if x[0] != "alone") / end
    if c["type"].startswith("reel") and (face < .5 or rep["layout"][0][0] != "face" or rep["layout"][-1][0] != "face"):
        out.append({"t": 0, "kind": "face", "text": f"his face: on screen {face:.0%}, must open and close the reel and be there half of it"})
    mine = {(m["move"], m["what"]) for m in rep["moves"] if m["what"]}
    prev = [o for o in cards() if o["id"] != c["id"] and o.get("kit") == "paper" and o.get("uses")][:LOOK_BACK]
    for o in prev:
        for mv, wh in sorted(mine & {tuple(x) for x in o["uses"]["moves"]}):
            out.append({"t": None, "kind": "variety", "text": f"«{mv} {wh}» was also used in {o['name']}"})
    return out


def board(a):
    from PIL import Image, ImageDraw, ImageFont
    from playwright.sync_api import sync_playwright
    import slot
    art()
    c = load(a.slug)
    save(c)
    d = PROJ / a.slug
    out = d / "out" / "storyboard"
    out.mkdir(parents=True, exist_ok=True)
    [p.unlink() for p in out.glob("*.jpg")]
    slot.hold("storyboard")
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--allow-file-access-from-files"])
        pg = br.new_page(viewport={"width": 1080, "height": 1920})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto((d / "index.html").as_uri())
        if errs:
            sys.exit("PAGE ERRORS:\n" + "\n".join(errs))
        pg.wait_for_function("document.fonts && document.fonts.status === 'loaded' && window.K && K.P")
        pg.wait_for_function("Array.from(document.images).every(i => i.complete && i.naturalWidth > 0)")
        rep = pg.evaluate("K.P.report()")
        times = sorted({m["t"]: m["label"] for m in rep["marks"]}.items()) if not a.at else [(float(x), "") for x in a.at.split(",")]
        for t, _ in times:
            pg.evaluate(f"K.seek({t})")
            pg.screenshot(path=str(out / f"{t:06.2f}.jpg"), type="jpeg", quality=88)
        found = layout_check(pg, rep) + content_check(c, rep)
        br.close()
    cols = min(6, len(times))
    W, H, cap = 360, 640, 44
    S = Image.new("RGB", (cols * (W + 12) + 12, -(-len(times) // cols) * (H + cap + 12) + 12), "#ece3f3")
    dr = ImageDraw.Draw(S)
    font = ImageFont.truetype("arial.ttf", 22) if sys.platform == "win32" else ImageFont.load_default()
    for i, (t, label) in enumerate(times):
        x, y = 12 + i % cols * (W + 12), 12 + i // cols * (H + cap + 12)
        S.paste(Image.open(out / f"{t:06.2f}.jpg").resize((W, H), Image.LANCZOS), (x, y))
        dr.text((x + 4, y + H + 8), f"{t:.1f} s   {label}", fill="#1c0b29", font=font)
    S.save(d / "out" / "storyboard.jpg", quality=90)
    if not a.at:
        seen, c = scene_hash(c), load(a.slug)           # notes may have been added on the page while the frames were made
        c["fields"], c["marks"], c["findings"] = rep["fields"], rep["marks"], found
        c["uses"] = {"moves": sorted({(m["move"], m["what"]) for m in rep["moves"] if m["what"]}), "objects": sorted(rep["objects"])}
        c["storyboard"] = {"made": now(), "scene": seen, "approved": (c.get("storyboard") or {}).get("approved") if (c.get("storyboard") or {}).get("scene") == seen else None}
        save(c)
    print("storyboard:", d / "out" / "storyboard.jpg", f"({len(times)} frames)")
    print("\n".join(f"  [{f['kind']}] {'' if f['t'] is None else str(f['t']) + ' s '}{f['text']}" for f in found) or "  nothing to fix")


def approve(a):
    c = load(a.slug)
    b = c.get("storyboard")
    if not b or b["scene"] != scene_hash(c):
        sys.exit("the scene changed since the last storyboard: run board again first")
    b["approved"] = now()
    c["stage"] = "build"
    save(c)
    print("storyboard approved:", c["name"])


def build(a):
    c = load(a.slug)
    b = c.get("storyboard") or {}
    facts = [f for f in c.get("findings", []) if f["kind"] == "fact"]
    if not a.test and (b.get("scene") != scene_hash(c) or not b.get("approved")):
        sys.exit("no approved storyboard for this scene: run board, show it, then approve")
    if not a.test and facts:
        sys.exit("numbers to check first:\n  " + "\n  ".join(f["text"] for f in facts))
    art()
    save(c)
    n = len(c["versions"]) + 1
    name = f"{c['id']}-v{n}"
    subprocess.run([sys.executable, str(ROOT / "engine/render.py"), str(PROJ / c["id"]), "--name", name], check=True)
    c = load(a.slug)
    c["versions"].append({"v": n, "file": f"out/{name}.mp4", "theme": c["theme"], "made": now(), "test": bool(a.test)})
    c["stage"] = "review"
    save(c)
    print("version", n, "->", PROJ / c["id"] / "out" / f"{name}.mp4")


def setv(a):
    c = load(a.slug)
    kinds = {f["key"]: f["kind"] for f in c.get("fields", [])}
    for kv in a.pairs:
        k, v = kv.split("=", 1)
        if k == "theme":
            c["theme"] = v if v in ("light", "dark") else sys.exit("theme is light or dark")
        elif k == "series":
            c["series"] = v if v in SERIES or not v else sys.exit(f"no series «{v}». Series: {', '.join(SERIES)}")
        elif k not in kinds:
            sys.exit(f"no field «{k}». Fields: {', '.join(kinds) or 'run board first'}")
        else:
            c["edit"][k] = float(v) if kinds[k] == "number" else v.replace("\\n", "\n")
    save(c)
    print("saved:", c["theme"], c["edit"])


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    n = s.add_parser("new")
    n.add_argument("slug")
    n.add_argument("--from", dest="src", default="_none", help="project with the footage and voice; leave out for a video without his face")
    n.add_argument("--name", required=True)
    n.add_argument("--app", help="a screen recording for P.app (Radar how-to)")
    for k, v in (("type", "reel-face"), ("theme", "dark"), ("series", ""), ("recipe", ""), ("audience", "")):
        n.add_argument("--" + k, default=v)
    for k in ("board", "approve", "build", "set"):
        q = s.add_parser(k)
        q.add_argument("slug")
        if k == "board":
            q.add_argument("--at", help="stills at these seconds instead of the marked frames (a look, nothing is saved on the card)")
        if k == "build":
            q.add_argument("--test", action="store_true", help="a trial render: skips the approval and the number check")
        if k == "set":
            q.add_argument("pairs", nargs="+")
    s.add_parser("list")
    a = ap.parse_args()
    if a.cmd == "list":
        for c in cards():
            print(f"{c['stage']:<11} {c['theme']:<6} v{len(c['versions'])}  {c['id']:<28} {c['name']}")
        return
    {"new": new, "board": board, "approve": approve, "build": build, "set": setv}[a.cmd](a)


if __name__ == "__main__":
    main()
